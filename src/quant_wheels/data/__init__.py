# quant_wheels.data —— 数据目录 + 读取 + 版本
"""
设计目标：让"读数据"这件事不再有歧义。

核心概念
--------
* Catalog（目录）：一个 JSON，登记每个数据集（品种/级别）的路径、行数、覆盖、版本。
* read(name, tf)：按目录读数据，返回统一的 K 线列表（时间毫秒 + OHLCV）。
* version(name, tf)：数据版本，用于结果血缘。

约定
----
* 时间戳：毫秒（UTC）
* 字段：t / open / high / low / close / volume
* 路径：相对数据根目录（QUANT_DATA_ROOT 环境变量或显式传入）
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List

_CACHE: Dict[tuple, List[dict]] = {}
_CATALOG_CACHE: dict | None = None
_DATA_ROOT: Path | None = None


def configure(root: str | os.PathLike) -> None:
    """设置数据根目录（目录文件所在处）。"""
    global _DATA_ROOT, _CATALOG_CACHE
    _DATA_ROOT = Path(root).expanduser().resolve()
    _CATALOG_CACHE = None
    _CACHE.clear()


def data_root() -> Path:
    """当前数据根目录：显式配置优先，否则读 QUANT_DATA_ROOT。"""
    global _DATA_ROOT
    if _DATA_ROOT is None:
        env = os.getenv("QUANT_DATA_ROOT")
        if not env:
            raise RuntimeError("未配置数据根目录：先调用 quant_wheels.data.configure(路径) 或设置 QUANT_DATA_ROOT")
        _DATA_ROOT = Path(env).expanduser().resolve()
    return _DATA_ROOT


def catalog() -> dict:
    """加载目录（每个数据集的元信息）。"""
    global _CATALOG_CACHE
    if _CATALOG_CACHE is None:
        path = data_root() / "catalog.json"
        if not path.exists():
            raise FileNotFoundError(f"找不到数据目录文件: {path}")
        with open(path, encoding="utf-8") as f:
            _CATALOG_CACHE = json.load(f)
    return _CATALOG_CACHE


def datasets() -> List[str]:
    return sorted(catalog().keys())


def timeframes(name: str) -> List[str]:
    return sorted(catalog().get(name, {}).keys())


def info(name: str, tf: str) -> dict | None:
    return catalog().get(name, {}).get(tf)


def version(name: str, tf: str) -> int:
    entry = info(name, tf)
    return int((entry or {}).get("version", 1))


def read(name: str, tf: str = "1h", qa: bool = True) -> List[dict]:
    """读 K 线。第一次读取时自动做质检（FAIL 抛错）。

    返回 [{"t": 毫秒, "open":..., "high":..., "low":..., "close":..., "volume":...}]
    """
    key = (name, tf)
    if key in _CACHE:
        return _CACHE[key]

    entry = info(name, tf)
    if entry is None:
        raise KeyError(f"目录里没有 {name}/{tf}；可用: {datasets()} / {timeframes(name)}")

    path = Path(entry["path"])
    if not path.is_absolute():
        path = data_root() / path
    rows: List[dict] = []
    with open(path, encoding="utf-8") as f:
        next(f, None)
        for line in f:
            p = line.strip().split(",")
            if len(p) < 6 or not p[0].isdigit():
                continue
            rows.append({"t": int(p[0]), "open": float(p[1]), "high": float(p[2]),
                         "low": float(p[3]), "close": float(p[4]), "volume": float(p[5])})

    if qa and key not in _QA_DONE:
        _QA_DONE.add(key)
        from ..qa import check_rows
        report = check_rows(rows, tf, name)
        if report["rating"] == "FAIL":
            raise ValueError(f"数据质检不合格 {name}/{tf}: {'; '.join(report['issues'])}")

    _CACHE[key] = rows
    return rows


_QA_DONE: set = set()


def clear_cache() -> None:
    _CACHE.clear()
