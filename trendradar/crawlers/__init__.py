"""爬虫层 —— 借鉴 BettaFish MindSpider：每个平台一个独立模块，统一接口。

新增平台：继承 BaseCrawler，在 CRAWLER_REGISTRY 里注册一行即可。
"""

from trendradar.crawlers.base import BaseCrawler, FetchResult
from trendradar.crawlers.weibo import WeiboHotCrawler
from trendradar.crawlers.zhihu import ZhihuHotCrawler
from trendradar.crawlers.bilibili import BilibiliHotCrawler

__all__ = [
    "BaseCrawler",
    "FetchResult",
    "WeiboHotCrawler",
    "ZhihuHotCrawler",
    "BilibiliHotCrawler",
    "CRAWLER_REGISTRY",
]


# 平台名 → 抓取器类的映射
CRAWLER_REGISTRY: dict[str, type[BaseCrawler]] = {
    "weibo_hot": WeiboHotCrawler,
    "zhihu_hot": ZhihuHotCrawler,
    "bilibili_hot": BilibiliHotCrawler,
}
