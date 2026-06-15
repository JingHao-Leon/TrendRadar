"""跨模块共享的数据模型。"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class HotItem:
    """单条原始热点条目（一个平台、一条榜单记录）。"""

    platform: str                # weibo / zhihu / bilibili
    rank: int                    # 平台内排名（1-based）
    title: str                   # 标题
    url: str                     # 原文链接
    score: float = 0.0           # 热度值（各平台口径不同，已归一化到 0-100）
    timestamp: Optional[str] = None  # ISO 字符串，便于序列化
    extra: dict = field(default_factory=dict)  # 平台特有字段（评论数、标签等）

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SentimentScore:
    """情感打分结果。"""

    positive: float = 0.0   # 正向概率 [0,1]
    neutral: float = 0.0    # 中性概率 [0,1]
    negative: float = 0.0   # 负向概率 [0,1]

    @property
    def label(self) -> str:
        """离散化标签。"""
        if self.positive >= 0.55:
            return "positive"
        if self.negative >= 0.55:
            return "negative"
        return "neutral"


@dataclass
class ClusterEvent:
    """一个聚合事件（跨平台同一件事）。"""

    event_id: str                           # 聚合 ID（基于代表标题 hash）
    canonical_title: str                    # 代表标题（最长的）
    keywords: list[str]                     # 核心关键词
    items: list[HotItem] = field(default_factory=list)
    avg_sentiment: float = 0.0              # 平均情感分 [-1, 1]
    sentiment_distribution: dict = field(default_factory=dict)  # {pos: n, neu: n, neg: n}
    total_score: float = 0.0                # 跨平台声量总和
    platform_coverage: list[str] = field(default_factory=list)   # 涉及哪些平台

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "canonical_title": self.canonical_title,
            "keywords": self.keywords,
            "items": [it.to_dict() for it in self.items],
            "avg_sentiment": round(self.avg_sentiment, 3),
            "sentiment_distribution": self.sentiment_distribution,
            "total_score": round(self.total_score, 2),
            "platform_coverage": self.platform_coverage,
        }
