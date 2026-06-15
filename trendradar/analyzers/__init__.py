"""分析层 —— 借鉴 BettaFish 多 Agent + Forum 协作架构。

三个独立 Agent：
- ClusterAgent：跨平台聚合去重（"同一件事"识别）
- SentimentAgent：情感分析（可插拔后端）
- TrendAgent：趋势分析（24h 走向）

Forum（核心调度器）：协调各 Agent 工作，传递中间结果。
"""

from trendradar.analyzers.cluster_agent import ClusterAgent
from trendradar.analyzers.sentiment_agent import SentimentAgent
from trendradar.analyzers.trend_agent import TrendAgent
from trendradar.analyzers.forum import Forum

__all__ = [
    "ClusterAgent",
    "SentimentAgent",
    "TrendAgent",
    "Forum",
]
