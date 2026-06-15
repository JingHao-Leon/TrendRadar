"""情感后端基类。"""

from __future__ import annotations

from trendradar.models import SentimentScore


class BaseSentimentBackend:
    """所有情感后端的接口约定。"""

    name: str = "base"

    def score(self, text: str) -> SentimentScore:
        raise NotImplementedError

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name}>"
