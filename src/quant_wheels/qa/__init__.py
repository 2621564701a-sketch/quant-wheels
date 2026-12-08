# quant_wheels.qa —— 数据质检
"""
默认"数据是完整的"——因为每份数据都过这里，不是假设。

检查项
------
1. 时间戳：严格递增、无重复
2. 价格：正数、高≥低、高≥开/收、低≤开/收
3. 成交量：全 0 告警（tick 量缺失）
4. 跳空：单根 >50% 跳变
5. 长间隔：真实数据洞（周末休市品种 >24h，7×24 品种 >6h）

评级
----
PASS  没问题
WARN  有问题但可接受（无量/跳变/长间隔）
FAIL  不可用（重复时间戳/价格倒挂/非正价格）
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List

_TF_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "30m": 1800,
               "1h": 3600, "2h": 7200, "4h": 14400, "1d": 86400}


def check_rows(rows: List[dict], tf: str = "1h", name: str = "") -> dict:
    """对 K 线列表做质检，返回 {rating, issues, stats}。"""
    report = {"name": name, "tf": tf, "rating": "PASS", "issues": [], "stats": {}}
    if not rows:
        report["rating"] = "FAIL"
        report["issues"].append("没有数据行")
        return report

    times = [r["t"] for r in rows]
    report["stats"]["rows"] = len(rows)
    report["stats"]["start"] = datetime.fromtimestamp(times[0] / 1000, timezone.utc).strftime("%Y-%m-%d")
    report["stats"]["end"] = datetime.fromtimestamp(times[-1] / 1000, timezone.utc).strftime("%Y-%m-%d")

    # 时间戳
    if any(times[i] <= times[i - 1] for i in range(1, len(times))):
        report["issues"].append("时间戳非严格递增")
        report["rating"] = "FAIL"
    dup = len(times) - len(set(times))
    if dup:
        report["issues"].append(f"重复时间戳 {dup} 个")
        report["rating"] = "FAIL"

    # 价格
    inverted = sum(1 for r in rows
                   if r["high"] < r["low"] or r["high"] < r["open"] or r["high"] < r["close"]
                   or r["low"] > r["open"] or r["low"] > r["close"])
    nonpositive = sum(1 for r in rows if min(r["open"], r["high"], r["low"], r["close"]) <= 0)
    if inverted:
        report["issues"].append(f"价格倒挂 {inverted} 根")
        report["rating"] = "FAIL"
    if nonpositive:
        report["issues"].append(f"非正价格 {nonpositive} 根")
        report["rating"] = "FAIL"

    # 跳变
    jumps = sum(1 for i in range(1, len(rows))
                if rows[i - 1]["close"] > 0 and abs(rows[i]["close"] / rows[i - 1]["close"] - 1) > 0.5)
    if jumps:
        report["issues"].append(f"单根跳变>50% {jumps} 次")
        if report["rating"] == "PASS":
            report["rating"] = "WARN"

    # 成交量
    zero_ratio = sum(1 for r in rows if r["volume"] == 0) / len(rows)
    report["stats"]["zero_volume_pct"] = round(zero_ratio * 100, 2)
    if zero_ratio > 0.99:
        report["issues"].append("成交量全为 0（tick 量缺失）")
        if report["rating"] == "PASS":
            report["rating"] = "WARN"

    # 长间隔（真实数据洞）
    weekend_closed = "USDT" not in name.upper() and "USDC" not in name.upper()
    step = _TF_SECONDS.get(tf, 60) * 1000
    threshold = max(2 * step, 24 * 3600 * 1000 if weekend_closed else 6 * 3600 * 1000)
    holes = 0
    for i in range(1, len(rows)):
        if rows[i]["t"] - rows[i - 1]["t"] <= threshold:
            continue
        if weekend_closed:
            prev = datetime.fromtimestamp(rows[i - 1]["t"] / 1000, timezone.utc)
            if prev.weekday() == 4:
                continue
        holes += 1
    report["stats"]["long_gaps"] = holes
    if holes:
        report["stats"]["note"] = f"长间隔 {holes} 处（多为节假日休市）"

    return report


def print_report(report: dict) -> None:
    icon = {"PASS": "✅", "WARN": "🟡", "FAIL": "❌"}.get(report["rating"], "?")
    s = report.get("stats", {})
    print(f"{icon} {report.get('name','?')}/{report.get('tf','?')} {report['rating']} "
          f"rows={s.get('rows','-')} {s.get('start','?')}→{s.get('end','?')} "
          f"gaps={s.get('long_gaps','-')} zero_vol={s.get('zero_volume_pct','-')}%")
    for issue in report.get("issues", []):
        print(f"    · {issue}")
