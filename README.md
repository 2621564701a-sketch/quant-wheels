# quant-wheels

量化研究的基础零件。**不重写轮子，只组装。**

大多数量化项目的失败不是策略不够聪明，而是**基础设施在骗自己**：

- 读错数据文件（同一个品种三份 1h 数据）
- 用了有缺口的 CSV，回测结果凭空变好
- 年化按观测数折年，非 7×24 市场虚高 17%
- 每写一个策略就重写一遍指标函数，口径各不相同

这个包只做四件事，且只做一次：

| 零件 | 解决的问题 |
|---|---|
| `data` | 数据目录 + 唯一入口（不再猜路径）|
| `qa` | 每次读取自动质检（FAIL 直接拦下）|
| `metrics` | 指标只有一个口径（可横向比较）|
| `report` | 结果表格固定（换策略也长一样）|

## 快速开始

```bash
pip install -e .

# 跑示例（自带演示数据）
python examples/demo.py
```

输出：

```
✅ DEMO/1h PASS rows=2000 2023-01-01→2023-03-25 gaps=0 zero_vol=0.0%
DEMO MA20          annual  -80.8%  dd   42%  calmar -1.91  sharpe -1.32  days 84
```

## 用法

```python
from quant_wheels import data, metrics, qa, report

data.configure("/path/to/your/data")      # 目录文件所在处
rows = data.read("BTCUSDT", "1h")         # 自动质检，FAIL 抛错

daily = metrics.daily_returns(rows, positions, fee=0.0005)
s = metrics.stats(daily)
print(metrics.format_stats(s))
print(report.block_table([{"block": "my_strategy", **s}]))
```

## 可视化零件（web）

```html
<script src="https://unpkg.com/lightweight-charts/dist/lightweight-charts.standalone.production.js"></script>
<script src="web/curve.js"></script>
<div id="chart" style="height:320px"></div>
<script>
  const chart = Curve.create(document.getElementById('chart'));
  Curve.setData(chart, [{t: 1700000000000, v: 1.05}, ...]);
  // 盈亏模式：Curve.setData(chart, points, { mode: 'pnl', baseline: 1.0 });
</script>
```

已处理好的细节（每个项目都会重写的）：
- 北京时间（数据 UTC，库按 UTC 显示，差 8 小时）
- 十字光标浮窗：时间 + 数值（贴在数据点上，不跟鼠标）
- 盈亏模式：0 轴 + 正负配色
- 数据去重/排序

**完整示例**：打开 `web/dashboard/index.html`（本地起个静态服务即可）：

```
python -m http.server 8899
# 浏览器打开 http://127.0.0.1:8899/web/dashboard/
```

包含：K 线（十字光标）、净值曲线、机器人状态卡——60 行 JS 拼起来，没有框架。

在线看：打开 `web/demo.html`（需要联网加载图表库；国内可把 CDN 换成本地文件）。

## 数据目录格式

`catalog.json` 放在数据根目录：

```json
{
  "BTCUSDT": {
    "1h": {
      "path": "BTCUSDT_1h.csv",
      "rows": 80581,
      "start": "2017-08-17",
      "end": "2026-10-31",
      "version": 1
    }
  }
}
```

CSV 格式固定：`time(ms),open,high,low,close,volume`

## 设计原则

1. **一份数据只有一个入口**：`data.read(name, tf)`，不允许脚本自己拼路径
2. **数据默认是完整的**：每次读取跑 `qa`，不是假设
3. **指标只有一个口径**：年化 = 日历跨度折年；交易数 = 开仓次数
4. **结果可比**：`report` 的列、排序、分段固定

## 测试

```bash
python tests/test_core.py        # 或 python -m pytest
```

## 给 AI 的说明书

见 [AGENTS.md](AGENTS.md) —— 如果你是 AI，先读它，再用这些零件，不要重写。

## License

MIT
