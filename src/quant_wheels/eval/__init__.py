# quant_wheels.eval —— 块评估（信号 → 标准结果）
"""
把"一个块"（品种+级别+策略）变成标准结果 dict，直接喂给 report。

用法
----
    from quant_wheels import data, eval as qeval

    rows = data.read("BTCUSDT", "1h")
    block = qeval.evaluate(rows, signal_fn(rows), name="BTC_MA20_1h")
    print(block["calmar"])

约定
----
* 信号函数返回逐根仓位（-1/0/1 或带权重的浮点）
* 费率按仓位变化收（默认 5bp）
* 结果里的 lineage 记录数据版本，报告可追溯
"""
from __future__ import annotations

from typing import Callable, List, Sequence

from .. import data as _data
from .. import metrics as _metrics

DEFAULT_SEGMENTS = [(2000, 2016), (2017, 2022), (2023, 2026)]


def evaluate(rows: Sequence[dict], positions: Sequence[float], name: str = "",
             tf: str = "1h", symbol: str = "", fee: float = 0.0005,
             segments=None) -> dict:
    """仓位序列 → 标准块结果（含分段 Calmar、开仓次数、数据血缘）。"""
    segments = segments or DEFAULT_SEGMENTS
    daily = _metrics.daily_returns(rows, positions, fee=fee)
    s = _metrics.stats(daily)
    seg = []
    for a, b in segments:
        sub = {d: r for d, r in daily.items() if a <= d.year <= b}
        seg.append(_metrics.stats(sub)["calmar"] if sub else None)
    lineage = None
    if symbol:
        entry = _data.info(symbol, tf) or {}
        lineage = {"name": symbol, "tf": tf, "version": _data.version(symbol, tf),
                   "rows": len(rows), "start": entry.get("start"), "end": entry.get("end")}
    return {"block": name or f"{symbol}_{tf}", "annualized": s["annualized"],
            "max_drawdown": s["max_drawdown"], "calmar": s["calmar"],
            "sharpe": s["sharpe"], "segments": seg,
            "trades": _metrics.count_trades(positions), "days": s["days"],
            "daily": daily, "lineage": lineage}


def batch(rows_by_symbol: dict, signal_fn: Callable[[Sequence[dict]], Sequence[float]],
          segments=None) -> List[dict]:
    """对多个品种跑同一个信号函数，返回块列表。"""
    out = []
    for symbol, (rows, tf) in rows_by_symbol.items():
        positions = signal_fn(rows)
        out.append(evaluate(rows, positions, name=f"{symbol}_{tf}", tf=tf,
                            symbol=symbol, segments=segments))
    return out
