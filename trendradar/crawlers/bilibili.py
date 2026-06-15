"""B 站热门视频抓取器。

数据源：https://api.bilibili.com/x/web-interface/popular
端点不需要鉴权，公开 20 条热门视频。
"""

from __future__ import annotations

import json

from trendradar.crawlers.base import BaseCrawler
from trendradar.models import HotItem


class BilibiliHotCrawler(BaseCrawler):
    platform_name = "bilibili"
    source_url = "https://api.bilibili.com/x/web-interface/popular"

    # popular 端点需要带 Referer（避免被风控 -352）
    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Referer": "https://www.bilibili.com/",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }

    def fetch(self) -> list[HotItem]:
        # popular 默认只给 20 条，多页要换 pn 循环；这里保持简单，每平台 20 条
        resp = self._http_get(self.source_url, params={"ps": 50, "pn": 1})
        data = json.loads(resp.text)

        if data.get("code") != 0:
            raise RuntimeError(f"B 站接口返回错误：code={data.get('code')}, msg={data.get('message')}")

        items: list[HotItem] = []
        for idx, entry in enumerate(data.get("data", {}).get("list", []), 1):
            try:
                title = entry.get("title", "").strip()
                if not title:
                    continue
                bvid = entry.get("bvid", "")
                url = f"https://www.bilibili.com/video/{bvid}"

                stat = entry.get("stat", {})
                # 综合得分 = 播放 + 弹幕 + 点赞 + 投币 + 收藏 + 分享
                score = sum([
                    stat.get("view", 0),
                    stat.get("danmaku", 0) * 10,
                    stat.get("like", 0) * 5,
                    stat.get("coin", 0) * 10,
                    stat.get("favorite", 0) * 8,
                    stat.get("share", 0) * 6,
                ])

                items.append(HotItem(
                    platform="bilibili",
                    rank=idx,
                    title=title,
                    url=url,
                    score=float(score),
                    extra={
                        "author": entry.get("owner", {}).get("name", ""),
                        "play": stat.get("view", 0),
                        "danmaku": stat.get("danmaku", 0),
                        "like": stat.get("like", 0),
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
