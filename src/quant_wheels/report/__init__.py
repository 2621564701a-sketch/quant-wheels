# quant_wheels.report —— 标准结果表格（列/排序/分段固定，换策略也长一样）
from __future__ import annotations

from datetime import date
from typing import List, Sequence

DEFAULT_SEGMENTS = [(2000, 2016), (2017, 2022), (2023, 2026)]


def _fmt(v, digits=1, suffix=""):
    if v is None:
        return "-"
    return f"{v:,.{digits}f}{suffix}"


def verdict(calmar):
    if calmar is None:
        return "—"
    if calmar >= 1.0:
        return "✅ keep"
    if calmar >= 0.5:
        return "🟡 watch"
    if calmar >= 0:
        return "🔻 drop"
    return "❌ reject"


def block_table(rows: List[dict], segments=None, title: str = "Blocks") -> str:
    """rows = [{"block","annualized","max_drawdown","calmar","sharpe","segments":[3 floats],"trades"}]"""
    segments = segments or DEFAULT_SEGMENTS
    head = ["#", "block", "annual", "dd", "calmar", "sharpe"]
    head += [f"{a}-{b}" for a, b in segments]
    head += ["trades", "verdict"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for i, r in enumerate(sorted(rows, key=lambda x: -(x.get("calmar") or -999)), 1):
        seg = r.get("segments") or []
        seg_cols = [_fmt(seg[j], 2) if j < len(seg) else "-" for j in range(len(segments))]
        lines.append("| " + " | ".join(
            [str(i), str(r.get("block", "")), _fmt(r.get("annualized"), 1, "%"),
             _fmt(r.get("max_drawdown"), 0, "%"), _fmt(r.get("calmar"), 2),
             _fmt(r.get("sharpe"), 2)] + seg_cols +
            [str(r.get("trades", "-")), verdict(r.get("calmar"))]) + " |")
    return f"### {title}\n\n" + "\n".join(lines)


def combo_table(rows: List[dict], segments=None, title: str = "Combos") -> str:
    segments = segments or DEFAULT_SEGMENTS
    head = ["#", "combo", "annual", "dd", "calmar"] + [f"{a}-{b}" for a, b in segments]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for i, r in enumerate(sorted(rows, key=lambda x: -(x.get("calmar") or -999)), 1):
        seg = r.get("segments") or []
        seg_cols = [_fmt(seg[j], 2) if j < len(seg) else "-" for j in range(len(segments))]
        lines.append("| " + " | ".join(
            [str(i), str(r.get("combo", "")), _fmt(r.get("annualized"), 1, "%"),
             _fmt(r.get("max_drawdown"), 0, "%"), _fmt(r.get("calmar"), 2)] + seg_cols) + " |")
    return f"### {title}\n\n" + "\n".join(lines)


def full_report(title: str, data_note: str, blocks: List[dict], combos: List[dict] | None = None,
                conclusion: str = "", segments=None) -> str:
    segments = segments or DEFAULT_SEGMENTS
    seg_label = " / ".join(f"{a}-{b}" for a, b in segments)
    out = [f"# {title}", "",
           f"> generated {date.today().isoformat()} | segments: {seg_label}", "",
           "## Data", "", data_note, ""]
    lineage, seen = [], set()
    for r in blocks:
        lin = r.get("lineage")
        if lin and (lin.get("name"), lin.get("tf")) not in seen:
            seen.add((lin.get("name"), lin.get("tf")))
            lineage.append(f"- {lin['name']} {lin['tf']} **v{lin.get('version')}** "
                           f"({lin.get('rows'):,} rows, {lin.get('start')} → {lin.get('end')})")
    if lineage:
        out += ["### Data lineage", ""] + lineage + [""]
    if blocks:
        out += ["## Blocks", "", block_table(blocks, segments), ""]
    if combos:
        out += ["## Combos", "", combo_table(combos, segments), ""]
    if conclusion:
        out += ["## Conclusion", "", conclusion, ""]
    return "\n".join(out)
