# quant_wheels.validate —— 验证（walk-forward / 自助回撤 / DSR）
from __future__ import annotations

import math
import random
from typing import Sequence

from .. import metrics as _metrics


def walk_forward(daily: dict, n: int = 5) -> list:
    days = sorted(daily)
    if len(days) < n * 30:
        return []
    per = len(days) // n
    out = []
    for i in range(n):
        a = i * per
        b = (i + 1) * per if i < n - 1 else len(days)
        sub = {d: daily[d] for d in days[a:b]}
        s = _metrics.stats(sub)
        out.append({"segment": i + 1, "start": str(days[a]), "end": str(days[b - 1]),
                    "annualized": s["annualized"], "max_drawdown": s["max_drawdown"],
                    "calmar": s["calmar"]})
    return out


def bootstrap_dd(daily: dict, n: int = 300, seed: int = 42) -> dict:
    rs = list(daily.values())
    if not rs:
        return {}
    rng = random.Random(seed)
    dds = []
    for _ in range(n):
        eq = 1.0
        peak = 1.0
        dd = 0.0
        for _ in range(len(rs)):
            eq *= 1 + rng.choice(rs)
            peak = max(peak, eq)
            dd = max(dd, (peak - eq) / peak if peak else 0.0)
        dds.append(dd * 100)
    dds.sort()
    return {"p50": dds[len(dds) // 2], "p90": dds[int(len(dds) * 0.9)], "worst": dds[-1]}


def segments(daily: dict, ranges: Sequence[tuple] | None = None) -> list:
    ranges = ranges or [(2000, 2016), (2017, 2022), (2023, 2026)]
    out = []
    for a, b in ranges:
        sub = {d: r for d, r in daily.items() if a <= d.year <= b}
        out.append((f"{a}-{b}", _metrics.stats(sub) if sub else None))
    return out


def dsr(daily: dict, trials: int) -> dict:
    s = _metrics.stats(daily)
    if trials <= 1:
        return {"sharpe": s["sharpe"], "dsr": s["sharpe"]}
    discount = 1.0 / math.sqrt(2 * math.log(max(trials, 2)))
    return {"sharpe": s["sharpe"], "dsr": s["sharpe"] * discount, "trials": trials}


def all_checks(daily: dict, trials: int = 50) -> dict:
    return {"walk_forward": walk_forward(daily), "bootstrap": bootstrap_dd(daily),
            "segments": segments(daily), "dsr": dsr(daily, trials)}
