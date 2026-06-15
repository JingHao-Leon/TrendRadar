"""配置加载。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


def load_config(path: str | os.PathLike | None = None) -> dict[str, Any]:
    """加载 YAML 配置。找不到就用默认 config.yaml。"""
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not config_path.exists():
        raise FileNotFoundError(
            f"配置文件不存在：{config_path}\n"
            f"提示：首次运行请先在项目根目录创建 config.yaml，可参考 config.example.yaml。"
        )
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}

    # 兜底默认值（即使配置文件里没写也不报错）
    cfg.setdefault("keywords", [])
    cfg.setdefault("platforms", {
        "weibo_hot": True,
        "zhihu_hot": True,
        "bilibili_hot": True,
    })
    cfg.setdefault("time_window_hours", 24)
    cfg.setdefault("max_items_per_platform", 50)
    cfg.setdefault("request_timeout_sec", 10)
    cfg.setdefault("retry_times", 2)
    cfg.setdefault("sentiment_backend", "snownlp")
    cfg.setdefault("ollama", {"base_url": "http://localhost:11434", "model": "qwen2:7b"})
    cfg.setdefault("report_title", "TrendRadar 热点雷达")
    cfg.setdefault("output_dir", "reports")
    cfg.setdefault("open_report_after_run", False)
    cfg.setdefault("log_level", "INFO")
    cfg.setdefault("log_file", "logs/trendradar.log")
    return cfg
