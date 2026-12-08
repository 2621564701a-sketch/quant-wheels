# quant_wheels.combo —— 组合搜索
from __future__ import annotations

import itertools
import random
from typing import List, Sequence

from .. import metrics as _metrics

DEFAULT_SEGMENTS = [(2000, 2016), (2017, 2022), (2023, 2026)]


def combine(blocks: Sequence[dict], weights: Sequence[float] | None = None) -> dict:
    weights = weights or [1.0 / len(blocks)] * len(blocks)
    days = set()
    for b in blocks:
        days |= set(b.get("daily", {}).keys())
    return {d: sum(w * b.get("daily", {}).get(d, 0.0) for b, w in zip(blocks, weights))
            for d in sorted(days)}


def result(blocks: Sequence[dict], weights=None, name: str = "", segments=None) -> dict:
    segments = segments or DEFAULT_SEGMENTS
    daily = combine(blocks, weights)
    s = _metrics.stats(daily)
    seg = []
    for a, b in segments:
        sub = {d: r for d, r in daily.items() if a <= d.year <= b}
        seg.append(_metrics.stats(sub)["calmar"] if sub else None)
    return {"combo": name or " + ".join(b.get("block", "?") for b in blocks),
            "annualized": s["annualized"], "max_drawdown": s["max_drawdown"],
            "calmar": s["calmar"], "sharpe": s["sharpe"], "segments": seg,
            "daily": daily, "n_blocks": len(blocks)}


def search(blocks: Sequence[dict], sizes=(2, 3, 4), max_enum: int = 200000,
           samples: int = 3000, seed: int = 42) -> List[dict]:
    blocks = [b for b in blocks if b.get("daily")]
    out = []
    for k in sizes:
        if k > len(blocks):
            continue
        total = len(list(itertools.combinations(range(len(blocks)), k)))
        if total <= max_enum:
            iterator = itertools.combinations(blocks, k)
        else:
            rng = random.Random(seed)
            iterator = (tuple(rng.sample(blocks, k)) for _ in range(samples))
        for group in iterator:
            out.append(result(list(group)))
    out.sort(key=lambda x: -(x.get("calmar") or -999))
    return out
