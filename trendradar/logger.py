"""日志工具。"""

from __future__ import annotations

import logging
import os
from pathlib import Path


def setup_logging(log_level: str = "INFO", log_file: str | os.PathLike | None = None) -> logging.Logger:
    """配置根 logger，输出到控制台 + 可选文件。"""
    root = logging.getLogger("trendradar")
    if root.handlers:  # 避免重复挂 handler
        return root

    root.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    fmt = logging.Formatter(
        "[%(asctime)s] %(levelname)-7s %(name)s · %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        root.addHandler(fh)

    return root


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"trendradar.{name}")
