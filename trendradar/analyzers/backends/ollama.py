"""Ollama 本地 LLM 情感后端（可选，准确率更高但需要本地算力）。

需要先装 ollama + 拉模型：ollama pull qwen2:7b
"""

from __future__ import annotations

import json

from trendradar.analyzers.backends.base import BaseSentimentBackend
from trendradar.logger import get_logger
from trendradar.models import SentimentScore


class OllamaBackend(BaseSentimentBackend):
    """通过 Ollama HTTP API 调用本地 LLM 做情感打分。"""

    name = "ollama"

    PROMPT = (
        "你是一个中文舆情情感分析助手。请阅读下面这条文本，"
        "以严格的 JSON 格式输出情感分布（正/中/负概率之和必须等于 1）。\n\n"
        "输出格式（只输出 JSON，不要任何解释）：\n"
        '{"positive": 0.0~1.0, "neutral": 0.0~1.0, "negative": 0.0~1.0}\n\n'
        "文本：{text}"
    )

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2:7b", timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.log = get_logger("analyzers.backends.ollama")

    def score(self, text: str) -> SentimentScore:
        text = (text or "").strip()
        if not text:
            return SentimentScore(0.0, 1.0, 0.0)

        prompt = self.PROMPT.format(text=text)
        try:
            import requests
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False, "format": "json"},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            payload = json.loads(resp.json().get("response", "{}"))
            pos = float(payload.get("positive", 0.0))
            neu = float(payload.get("neutral", 0.0))
            neg = float(payload.get("negative", 0.0))
            # 归一化
            total = pos + neu + neg or 1.0
            return SentimentScore(
                positive=round(pos / total, 3),
                neutral=round(neu / total, 3),
                negative=round(neg / total, 3),
            )
        except Exception as e:
            self.log.warning(f"Ollama 调用失败，回退到中性：{e!r}")
            return SentimentScore(0.0, 1.0, 0.0)
