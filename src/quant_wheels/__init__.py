"""quant_wheels —— 量化研究的基础零件（数据/质检/指标/报告）

设计原则：
  1. 一份数据只有一个入口（catalog + read）
  2. 数据默认是完整的（每次读取自动质检）
  3. 指标只有一个口径（日历折年、开仓计数）
  4. 结果是可比的（固定列、固定排序）
"""
from . import data, metrics, qa, report, eval as qeval, combo, validate

__all__ = ["data", "metrics", "qa", "report", "qeval", "combo", "validate"]
__version__ = "0.1.0"
