"""微博热搜抓取器（AJAX 接口）。

数据源：https://weibo.com/ajax/side/hotSearch
公开 AJAX 接口，返回 JSON，无需登录。
"""

from __future__ import annotations

import json

from trendradar.crawlers.base import BaseCrawler
from trendradar.models import HotItem


class WeiboHotCrawler(BaseCrawler):
    platform_name = "weibo"
    source_url = "https://weibo.com/ajax/side/hotSearch"

    # AJAX 接口需要 Referer + JSON Accept
    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Referer": "https://weibo.com/",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }

    def fetch(self) -> list[HotItem]:
        resp = self._http_get(self.source_url)
        data = json.loads(resp.text)

        items: list[HotItem] = []
        # realtime 是实时热搜列表，每条包含 word（标题）、num（热度）、rank（排名）
        for entry in data.get("data", {}).get("realtime", []):
            try:
                title = (entry.get("word") or "").strip()
                if not title:
                    continue
                rank = entry.get("rank") or entry.get("realpos") or (len(items) + 1)
                score = float(entry.get("num") or 0)

                # 关键词搜索 URL（用 web 搜索，更稳定）
                word_scheme = entry.get("word_scheme", "")
                if word_scheme.startswith("#") and word_scheme.endswith("#"):
                    url = f"https://s.weibo.com/weibo?q={word_scheme}"
                else:
                    url = f"https://s.weibo.com/weibo?q=%23{title}%23"

                items.append(HotItem(
                    platform="weibo",
                    rank=int(rank),
                    title=title,
                    url=url,
                    score=score,
                    extra={
                        "label": entry.get("label_name", ""),
                        "icon_desc": entry.get("icon_desc", ""),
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
