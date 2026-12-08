# quant_wheels.metrics —— 统一口径的指标计算
"""
为什么需要统一：不同脚本各算各的，结果不可比。

口径（本包唯一定义）
--------------------
* 年化：按**日历跨度**折年（不是按观测数/365）
  非 7×24 市场按观测数折年会虚增（如黄金虚增 17%）
* 回撤：(峰值 - 当前) / 峰值 的最大值
* Calmar：年化 / 最大回撤
* 夏普：日收益均值 / 日收益标准差 × sqrt(365)
* 交易数：开仓次数（0→±1 或直接反手都算一次）
* 费率：按仓位变化收（abs(新-旧) × 费率），默认 5bp

用法
----
    from quant_wheels import metrics

    daily = metrics.daily_returns(K, positions)
    stats = metrics.stats(daily)
    print(metrics.format_stats(stats))
"""
from __future__ import annotations

import math
from datetime import date, datetime, timezone
from typing import Dict, Iterable, List, Sequence


def daily_returns(bars: Sequence[dict], positions: Sequence[float],
                  fee: float = 0.0005) -> Dict[date, float]:
    """逐根仓位 + K 线 → 按自然日聚合的收益字典。"""
    out: Dict[date, float] = {}
    for i in range(1, len(bars)):
        d = datetime.fromtimestamp(bars[i]["t"] / 1000, timezone.utc).date()
        pos = positions[i - 1]
        r = pos * (bars[i]["close"] / bars[i - 1]["close"] - 1)
        if i >= 2 and abs(positions[i - 1] - positions[i - 2]) > 1e-12:
            r -= fee * abs(positions[i - 1] - positions[i - 2])
        out[d] = out.get(d, 0.0) + r
    return out


def stats(daily: Dict[date, float] | Iterable[float]) -> dict:
    """日收益 → 指标字典。"""
    if isinstance(daily, dict):
        days = sorted(daily)
        rs = [daily[d] for d in days]
    else:
        rs = list(daily)
        days = list(range(len(rs)))
    if not rs:
        return {"annualized": 0.0, "max_drawdown": 0.0, "calmar": 0.0,
                "sharpe": 0.0, "final": 1.0, "days": 0, "years": 0.0, "by_year": {}}

    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    by_year: Dict[int, float] = {}
    for d, r in zip(days, rs):
        equity *= (1 + r)
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak if peak else 0.0)
        y = d.year if hasattr(d, "year") else 0
        by_year[y] = by_year.get(y, 1.0) * (1 + r)

    # 年数：日历跨度（关键：非 7×24 市场不能用观测数）
    if isinstance(daily, dict) and days:
        years = max((days[-1] - days[0]).days / 365.0, 1e-9)
    else:
        years = len(rs) / 365.0
    annualized = (equity ** (1 / years) - 1) * 100 if years > 0 else 0.0
    mean = sum(rs) / len(rs)
    std = (sum((x - mean) ** 2 for x in rs) / len(rs)) ** 0.5
    sharpe = (mean / std * math.sqrt(365)) if std else 0.0
    return {"annualized": annualized, "max_drawdown": max_dd * 100,
            "calmar": (annualized / (max_dd * 100)) if max_dd else 0.0,
            "sharpe": sharpe, "final": equity, "days": len(rs),
            "years": years, "by_year": by_year}


def segments(daily: Dict[date, float], ranges: Sequence[tuple]) -> List[tuple]:
    """按年份区间切段：[(2017, 2022), (2023, 2026)] → [("2017-2022", stats), ...]"""
    out = []
    for a, b in ranges:
        sub = {d: r for d, r in daily.items() if a <= d.year <= b}
        out.append((f"{a}-{b}", stats(sub) if sub else None))
    return out


def format_stats(s: dict, label: str = "") -> str:
    return (f"{label:<18} annual {s['annualized']:>6.1f}%  dd {s['max_drawdown']:>4.0f}%  "
            f"calmar {s['calmar']:>5.2f}  sharpe {s['sharpe']:>4.2f}  days {s['days']}")


def count_trades(positions: Sequence[float]) -> int:
    """开仓次数：0→±1 或直接反手各算一次。"""
    n = 0
    prev = 0.0
    for p in positions:
        if p != 0 and p != prev:
            n += 1
        prev = p
    return n
