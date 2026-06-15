"""爬虫基类 —— 定义统一的抓取接口。"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Optional

import requests

from trendradar.logger import get_logger
from trendradar.models import HotItem


@dataclass
class FetchResult:
    """单平台抓取结果（成功条目 + 错误信息）。"""

    platform: str
    items: list[HotItem]
    success: bool
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "platform": self.platform,
            "success": self.success,
            "error": self.error,
            "item_count": len(self.items),
        }


class BaseCrawler:
    """所有平台抓取器的基类。子类只需实现 `fetch()`。"""

    platform_name: str = "base"
    source_url: str = ""

    def __init__(self, timeout: int = 10, retry: int = 2, max_items: int = 50):
        self.timeout = timeout
        self.retry = retry
        self.max_items = max_items
        self.log = get_logger(f"crawlers.{self.platform_name}")

    # 子类可重写：自定义请求头（反爬）
    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    def _http_get(self, url: str, **kwargs) -> requests.Response:
        """带重试的 GET。反爬策略：随机 sleep + 指数退避。"""
        headers = {**self.DEFAULT_HEADERS, **kwargs.pop("headers", {})}
        last_err: Optional[Exception] = None
        for attempt in range(1, self.retry + 2):
            try:
                resp = requests.get(url, headers=headers, timeout=self.timeout, **kwargs)
                resp.raise_for_status()
                time.sleep(random.uniform(0.5, 1.5))
                return resp
            except Exception as e:
                last_err = e
                self.log.warning(
                    f"[{self.platform_name}] 第 {attempt} 次请求失败：{e!r}，url={url}"
                )
                if attempt <= self.retry:
                    time.sleep(2 ** attempt)
        raise RuntimeError(f"[{self.platform_name}] 重试 {self.retry + 1} 次仍失败：{last_err!r}")

    def fetch(self) -> list[HotItem]:
        """子类实现：返回该平台的热点条目列表。"""
        raise NotImplementedError

    def run(self) -> FetchResult:
        """带异常捕获的统一入口（单平台失败不影响整体）。"""
        try:
            items = self.fetch()
            items = items[: self.max_items]
            self.log.info(f"[{self.platform_name}] 抓取成功，共 {len(items)} 条")
            return FetchResult(platform=self.platform_name, items=items, success=True)
        except Exception as e:
            self.log.error(f"[{self.platform_name}] 抓取失败：{e!r}")
            return FetchResult(platform=self.platform_name, items=[], success=False, error=str(e))


def _parse_heat(raw: str) -> float:
    """把 '123.4万' / '5678' 解析成数字。"""
    raw = raw.strip().replace(",", "")
    if not raw:
        return 0.0
    try:
        if raw.endswith("万"):
            return float(raw[:-1]) * 10_000
        if raw.endswith("亿"):
            return float(raw[:-1]) * 100_000_000
        return float(raw)
    except ValueError:
        return 0.0
