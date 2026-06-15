"""Forum 协调器 —— 借鉴 BettaFish ForumEngine 的核心思想。

各 Agent 独立工作，Forum 负责：
1. 调度先后顺序（cluster → sentiment → trend）
2. 传递中间结果
3. 收集最终输出
"""

from __future__ import annotations

from dataclasses import dataclass

from trendradar.analyzers.cluster_agent import ClusterAgent
from trendradar.analyzers.sentiment_agent import SentimentAgent
from trendradar.analyzers.trend_agent import TrendAgent
from trendradar.logger import get_logger
from trendradar.models import HotItem


@dataclass
class ForumResult:
    """Forum 协调产出的最终结果。"""

    events: list          # ClusterEvent 列表（已打情感标签）
    trend_ranking: list   # TrendAgent 排序后的 [(event, score, tag), ...]
    summary: dict         # 总览统计


class Forum:
    """三 Agent 协调器。"""

    def __init__(self, sentiment_backend: str = "snownlp", sentiment_kwargs: dict | None = None):
        self.cluster = ClusterAgent()
        self.sentiment = SentimentAgent(sentiment_backend, **(sentiment_kwargs or {}))
        self.trend = TrendAgent()
        self.log = get_logger("analyzers.forum")

    def run(
        self,
        items: list[HotItem],
        keyword_filter: list[str] | None = None,
    ) -> ForumResult:
        """协调三个 Agent 工作。"""
        self.log.info(f"启动 Forum：输入 {len(items)} 条")

        # Step 1：聚合
        events = self.cluster.cluster(items, keyword_filter=keyword_filter)
        if not events:
            return ForumResult(events=[], trend_ranking=[], summary={})

        # Step 2：情感分析
        events = self.sentiment.annotate_events(events)

        # Step 3：趋势分析
        trend_ranking = self.trend.analyze(events)

        # 总览统计
        summary = self._build_summary(events)

        self.log.info(
            f"Forum 完成：{len(events)} 个事件，"
            f"跨平台 TOP1 = {trend_ranking[0]['event'].canonical_title[:20] if trend_ranking else 'N/A'}"
        )
        return ForumResult(events=events, trend_ranking=trend_ranking, summary=summary)

    def _build_summary(self, events: list) -> dict:
        total = len(events)
        if total == 0:
            return {}
        positive = sum(1 for e in events if e.sentiment_distribution.get("positive", 0) > e.sentiment_distribution.get("negative", 0))
        negative = sum(1 for e in events if e.sentiment_distribution.get("negative", 0) > e.sentiment_distribution.get("positive", 0))
        neutral = total - positive - negative
        cross_platform = sum(1 for e in events if len(e.platform_coverage) >= 2)
        return {
            "total_events": total,
            "positive_events": positive,
            "neutral_events": neutral,
            "negative_events": negative,
            "cross_platform_events": cross_platform,
            "positive_ratio": round(positive / total, 3),
            "negative_ratio": round(negative / total, 3),
            "neutral_ratio": round(neutral / total, 3),
        }
