"""知乎热榜抓取器（V2 API，无需登录）。

数据源：https://api.zhihu.com/topstory/hot-lists/total?limit=50
API v3 已加 auth 鉴权（2024+），V2 仍开放。
"""

from __future__ import annotations

import json

from trendradar.crawlers.base import BaseCrawler
from trendradar.models import HotItem


class ZhihuHotCrawler(BaseCrawler):
    platform_name = "zhihu"
    source_url = "https://api.zhihu.com/topstory/hot-lists/total"

    def fetch(self) -> list[HotItem]:
        resp = self._http_get(self.source_url, params={"limit": 50})
        data = json.loads(resp.text)

        items: list[HotItem] = []
        for idx, entry in enumerate(data.get("data", []), 1):
            try:
                target = entry.get("target", {})
                title = (target.get("title") or "").strip()
                if not title:
                    continue
                item_id = target.get("id", "")
                url = f"https://www.zhihu.com/question/{item_id}"

                # 热度值：detail_text 形如 "585 万热度"
                detail = entry.get("detail_text", "")
                score = self._parse_heat_text(detail)

                items.append(HotItem(
                    platform="zhihu",
                    rank=idx,
                    title=title,
                    url=url,
                    score=float(score),
                    extra={
                        "answer_count": target.get("answer_count", 0),
                        "comment_count": target.get("comment_count", 0),
                        "follower_count": target.get("follower_count", 0),
                    },
                ))
            except Exception:
                continue

        # 热度归一化到 0-100
        if items:
            max_score = max(it.score for it in items) or 1
            for it in items:
                it.score = round(it.score / max_score * 100, 2)
        return items

    @staticmethod
    def _parse_heat_text(text: str) -> float:
        """解析 '585 万热度' / '1.2 亿热度' / '9876 热度'。"""
        text = (text or "").strip().replace(",", "")
        if not text:
            return 0.0
        # 去 "热度" 后缀
        text = text.replace("热度", "").strip()
        try:
            if "亿" in text:
                return float(text.replace("亿", "").strip()) * 100_000_000
            if "万" in text:
                return float(text.replace("万", "").strip()) * 10_000
            return float(text)
        except ValueError:
            return 0.0
