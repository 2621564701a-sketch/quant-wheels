"""完整流水线示例：块评估 → 组合 → 验证 → 标准报告

运行：
    python examples/demo2_pipeline.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from quant_wheels import data, qa, qeval, combo, validate, report

data.configure(os.path.join(os.path.dirname(__file__), "data"))
rows = data.read("DEMO", "1h")


def ma_signal(window):
    closes = [r["close"] for r in rows]
    ma = [sum(closes[max(0, i - window + 1):i + 1]) / min(window, i + 1) for i in range(len(closes))]
    return [0] * len(rows) if window >= len(rows) else [1 if closes[i] > ma[i] else -1 for i in range(len(rows))]


# 1) 两个块（不同参数）
block_a = qeval.evaluate(rows, ma_signal(20), name="DEMO_MA20_1h", tf="1h", symbol="DEMO")
block_b = qeval.evaluate(rows, ma_signal(60), name="DEMO_MA60_1h", tf="1h", symbol="DEMO")
print(report.block_table([block_a, block_b]))

# 2) 组合
combo_result = combo.result([block_a, block_b], name="MA20 + MA60")
print()
print(report.combo_table([combo_result]))

# 3) 验证
checks = validate.all_checks(combo_result["daily"], trials=2)
print("\nwalk-forward:")
for seg in checks["walk_forward"]:
    print(f"  seg{seg['segment']} {seg['start']}→{seg['end']} annual {seg['annualized']:.1f}% dd {seg['max_drawdown']:.0f}% calmar {seg['calmar']:.2f}")
bb = checks["bootstrap"]
print(f"bootstrap dd: p50 {bb['p50']:.1f}%  p90 {bb['p90']:.1f}%  worst {bb['worst']:.1f}%")
print(f"DSR: sharpe {checks['dsr']['sharpe']:.2f} → {checks['dsr']['dsr']:.2f}")
