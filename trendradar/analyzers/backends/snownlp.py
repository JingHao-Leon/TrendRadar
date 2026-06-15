"""SnowNLP 情感后端（默认后端，离线、零费用）。"""

from __future__ import annotations

from snownlp import SnowNLP

from trendradar.analyzers.backends.base import BaseSentimentBackend
from trendradar.models import SentimentScore


class SnowNLPBackend(BaseSentimentBackend):
    """基于 SnowNLP 的情感后端。

    SnowNLP 的 sentiment 返回 [0, 1]：越接近 1 越正向。
    经验阈值：
      - score >= 0.55 → positive
      - score <= 0.40 → negative
      - 中间 → neutral
    """

    name = "snownlp"

    def __init__(self, pos_threshold: float = 0.55, neg_threshold: float = 0.40):
        self.pos_threshold = pos_threshold
        self.neg_threshold = neg_threshold

    def score(self, text: str) -> SentimentScore:
        text = (text or "").strip()
        if not text:
            return SentimentScore(0.0, 1.0, 0.0)
        try:
            s = SnowNLP(text)
            # SnowNLP 0.12.3+ 用 sentiments（带 s）；老版本用 sentiment
            p = float(getattr(s, "sentiments", getattr(s, "sentiment", 0.5)))
        except Exception:
            return SentimentScore(0.0, 1.0, 0.0)

        # 离散化
        if p >= self.pos_threshold:
            return SentimentScore(p, 0.0, round(1 - p, 3))
        if p <= self.neg_threshold:
            return SentimentScore(0.0, 0.0, round(1 - p, 3))
        # 中性区间：soft distribution
        return SentimentScore(round(p, 3), round(1 - abs(p - 0.5) * 2, 3), round(1 - p, 3))
