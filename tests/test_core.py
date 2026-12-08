"""核心口径的回归测试：python -m pytest 或直接 python tests/test_core.py"""
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from quant_wheels import data, metrics, qa, report


def test_catalog_read():
    data.configure(os.path.join(os.path.dirname(__file__), "..", "examples", "data"))
    rows = data.read("DEMO", "1h")
    assert len(rows) == 2000
    assert rows[0]["t"] < rows[-1]["t"]
    assert data.version("DEMO", "1h") == 1


def test_qa_detects_duplicates():
    rows = [{"t": 1000, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1},
            {"t": 1000, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}]
    r = qa.check_rows(rows, "1h", "X")
    assert r["rating"] == "FAIL"


def test_qa_detects_negative_price():
    rows = [{"t": 1000, "open": -1, "high": -1, "low": -1, "close": -1, "volume": 1}]
    r = qa.check_rows(rows, "1h", "X")
    assert r["rating"] == "FAIL"


def test_annualized_uses_calendar_span():
    """365 个日观测横跨 364 天 → 年化按 364/365 年折。"""
    seq = {date(2020, 1, 1) + timedelta(days=i): 0.001 for i in range(365)}
    s = metrics.stats(seq)
    expected = (1.001 ** 365) ** (365 / 364) - 1
    assert abs(s["annualized"] / 100 - expected) < 1e-3


def test_drawdown():
    seq = {date(2020, 1, 1): 0.10, date(2020, 1, 2): -0.10}
    s = metrics.stats(seq)
    assert abs(s["max_drawdown"] - 10.0) < 0.5


def test_count_trades():
    assert metrics.count_trades([0, 1, 1, 0, -1, -1, 1]) == 3


def test_report_table_sorted():
    rows = [{"block": "a", "calmar": 0.2}, {"block": "b", "calmar": 1.5}]
    out = report.block_table(rows)
    assert out.index("b") < out.index("a")




def test_eval_pipeline():
    from quant_wheels import qeval, combo, validate
    data.configure(os.path.join(os.path.dirname(__file__), "..", "examples", "data"))
    rows = data.read("DEMO", "1h")
    pos = [0] + [1 if rows[i]["close"] > rows[i - 1]["close"] else -1 for i in range(1, len(rows))]
    block = qeval.evaluate(rows, pos, name="t", symbol="DEMO", tf="1h")
    assert "calmar" in block and block["lineage"]["version"] == 1
    c = combo.result([block])
    assert c["n_blocks"] == 1
    wf = validate.walk_forward(c["daily"], 2)
    assert len(wf) == 2
    bb = validate.bootstrap_dd(c["daily"], 20)
    assert 0 <= bb["p50"] <= 100


def test_combo_equal_weight():
    from quant_wheels import combo
    from datetime import date
    a = {"block": "a", "daily": {date(2023, 1, 1): 0.01, date(2023, 1, 2): 0.02}}
    b = {"block": "b", "daily": {date(2023, 1, 1): 0.03, date(2023, 1, 2): 0.00}}
    merged = combo.combine([a, b])
    assert abs(merged[date(2023, 1, 1)] - 0.02) < 1e-12
    assert abs(merged[date(2023, 1, 2)] - 0.01) < 1e-12


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
