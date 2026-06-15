"""情感分析 Agent —— 借鉴 BettaFish 的"可插拔后端"设计。

默认后端：SnowNLP（离线，零费用，对短文本约 70-75% 准确率）
可选后端：基于 Ollama 的本地 LLM（qwen2:7b 等），准确率更高。

接口一致：score(text) -> SentimentScore
"""

from __future__ import annotations

from trendradar.analyzers.backends.base import BaseSentimentBackend
from trendradar.analyzers.backends.snownlp import SnowNLPBackend
from trendradar.analyzers.backends.ollama import OllamaBackend
from trendradar.logger import get_logger
from trendradar.models import ClusterEvent, HotItem, SentimentScore


# 后端注册表（借 BettaFish 多情感模型并存的设计）
BACKEND_REGISTRY: dict[str, type[BaseSentimentBackend]] = {
    "snownlp": SnowNLPBackend,
    "ollama": OllamaBackend,
}


class SentimentAgent:
    """情感分析 Agent —— 给每个条目打分，然后聚合到事件级别。"""

    def __init__(self, backend_name: str = "snownlp", **backend_kwargs):
        if backend_name not in BACKEND_REGISTRY:
            raise ValueError(
                f"不支持的情感后端：{backend_name}。"
                f"可选：{list(BACKEND_REGISTRY.keys())}"
            )
        self.backend: BaseSentimentBackend = BACKEND_REGISTRY[backend_name](**backend_kwargs)
        self.log = get_logger("analyzers.sentiment")

    def score_items(self, items: list[HotItem]) -> dict[str, SentimentScore]:
        """给每个条目打分，返回 {item_id: score}。"""
        scores: dict[str, SentimentScore] = {}
        for idx, it in enumerate(items):
            try:
                scores[str(idx)] = self.backend.score(it.title)
            except Exception as e:
                self.log.warning(f"情感打分失败：{it.title[:30]}... → {e!r}")
                scores[str(idx)] = SentimentScore(0.0, 1.0, 0.0)  # 兜底中性
        return scores

    def annotate_events(self, events: list[ClusterEvent]) -> list[ClusterEvent]:
        """给聚合事件列表打情感标签 + 统计分布。"""
        for ev in events:
            scores = self.score_items(ev.items)
            # 平均情感分 (-1 ~ 1)
            signed = [
                (s.positive - s.negative)
                for s in scores.values()
            ]
            ev.avg_sentiment = round(sum(signed) / max(len(signed), 1), 3)
            # 分布
            dist = {"positive": 0, "neutral": 0, "negative": 0}
            for s in scores.values():
                dist[s.label] += 1
            ev.sentiment_distribution = dist
        self.log.info(f"情感分析完成：{len(events)} 个事件")
        return events
