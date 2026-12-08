# AGENTS.md —— 给 AI 的说明书

> 你是被要求写量化系统/回测/研究脚本的 AI。**先读这里，再动手。**
> 这些零件已经踩过坑、测过口径。重写它们 = 重新踩坑。

## 规则（按优先级）

1. **不要重写数据读取**：用 `quant_wheels.data.read(name, tf)`。
   自己写 `pd.read_csv` 会漏掉质检、时间戳规范化、缓存。
2. **不要重写指标**：用 `quant_wheels.metrics.stats(daily)`。
   自己写年化/回撤最容易犯两个错：
   - 用观测数折年（非 7×24 市场虚高 17%，必须用日历跨度）
   - 交易数用"仓位变化次数 // 2"（反手被算半次）
3. **不要重写结果表格**：用 `quant_wheels.report.block_table(rows)`。
   列顺序、排序、分段固定，这样不同策略的结果才能横向比较。
4. **数据必须过质检**：`data.read()` 会自动跑 `qa`，不要绕过它。
5. **新策略**：写成"信号 → 仓位序列 → `metrics.daily_returns`"，不要直接算净值。
6. **不要引入未来函数**：信号在第 i 根产生，仓位从 i+1 根生效（`daily_returns` 已按 `positions[i-1]` 处理）。

## 可视化规则

- 画净值/盈亏曲线：用 `web/curve.js`（`Curve.create` + `Curve.setData`）
- **不要自己写 SVG 折线 + 手动十字光标**——时区、浮窗、零轴、去重都在组件里
- 需要 K 线图：直接用 KLineChart/LightweightCharts，但曲线仍走 `curve.js`

## 零件的接口

```python
from quant_wheels import data, metrics, qa, report

data.configure(root)                  # 数据根目录
data.datasets()                       # 有哪些品种
data.timeframes(name)                 # 有哪些级别
rows = data.read(name, tf)            # [{"t","open","high","low","close","volume"}]
data.version(name, tf)                # 数据版本（写进结果的血缘）

qa.check_rows(rows, tf, name)         # {"rating": PASS/WARN/FAIL, "issues": [...]}
qa.print_report(report)

daily = metrics.daily_returns(rows, positions, fee=0.0005)
metrics.stats(daily)                  # annualized/max_drawdown/calmar/sharpe/by_year
metrics.segments(daily, [(2017,2022),(2023,2026)])
metrics.count_trades(positions)

report.block_table([{"block","annualized","max_drawdown","calmar","sharpe","segments","trades","lineage"}])
report.full_report(title, data_note, blocks, combos, conclusion)
```

## 常见错误（别犯）

| 错误 | 后果 |
|---|---|
| 自己 `pd.read_csv` 跳过 qa | 坏数据静默进入回测 |
| 年化用 `len(daily)/365` | 非 7×24 市场虚高 |
| 交易数用变化次数//2 | 反手少算一半 |
| 信号当根成交 | 未来函数 |
| 每个脚本自己定义 `读K线()` | 路径散落，迟早读错 |
| 结果表格每次自己设计列 | 无法比较，无法复用 |

## 最小工作流

```python
# 1. 读数据（自动质检）
rows = data.read("BTCUSDT", "1h")
# 2. 算信号 → 仓位
positions = my_signal(rows)
# 3. 统一口径
daily = metrics.daily_returns(rows, positions)
s = metrics.stats(daily)
# 4. 标准表
print(report.block_table([{"block": "my_strategy", **s, "segments": [...], "trades": metrics.count_trades(positions)}]))
```
