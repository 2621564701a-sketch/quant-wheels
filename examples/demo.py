"""最小示例：读数据 → 算指标 → 出标准表

运行：
    cd quant-wheels
    pip install -e .
    python examples/demo.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from quant_wheels import data, metrics, qa, report

# 1) 指向示例数据
data.configure(os.path.join(os.path.dirname(__file__), "data"))

# 2) 质检（read() 内部自动跑，这里显式打印一次）
rows = data.read("DEMO", "1h")
qa.print_report(qa.check_rows(rows, "1h", "DEMO"))

# 3) 一个最朴素的策略：20 根均线上穿做多、下穿做空
closes = [r["close"] for r in rows]
ma = [sum(closes[max(0, i-19):i+1]) / min(20, i+1) for i in range(len(closes))]
positions = [0] * len(rows)
for i in range(20, len(rows)):
    positions[i] = 1 if closes[i] > ma[i] else -1

# 4) 指标（统一口径）
daily = metrics.daily_returns(rows, positions)
s = metrics.stats(daily)
print(metrics.format_stats(s, "DEMO MA20"))

# 5) 标准表
block = {
    "block": "DEMO_MA20_1h",
    "annualized": s["annualized"],
    "max_drawdown": s["max_drawdown"],
    "calmar": s["calmar"],
    "sharpe": s["sharpe"],
    "segments": [None, None, None],
    "trades": metrics.count_trades(positions),
    "lineage": {"name": "DEMO", "tf": "1h", "version": data.version("DEMO", "1h"),
                "rows": len(rows), "start": "2023-01-01", "end": "2023-04-23"},
}
print()
print(report.block_table([block]))
