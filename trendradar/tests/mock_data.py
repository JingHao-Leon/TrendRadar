"""Mock 数据：用于演示和离线测试，不连外网也能跑通。"""

from trendradar.models import HotItem


# 模拟三个平台、围绕三个热点事件的数据
MOCK_ITEMS = [
    # ──────── 事件 A：比亚迪新车发布 ────────
    HotItem(platform="weibo", rank=1, title="比亚迪全新秦 L EV 上市 售价 9.98 万起", url="https://weibo.com/mock/1", score=95.0),
    HotItem(platform="weibo", rank=5, title="比亚迪秦 L EV 订单破 5 万 产能告急", url="https://weibo.com/mock/2", score=78.0),
    HotItem(platform="zhihu", rank=2, title="如何看待比亚迪秦 L EV 上市？性价比如何？", url="https://zhihu.com/mock/1", score=88.0),
    HotItem(platform="bilibili", rank=3, title="【测评】比亚迪秦 L EV 实测续航 700km！", url="https://bilibili.com/mock/1", score=82.0),
    HotItem(platform="bilibili", rank=8, title="比亚迪秦 L 对比小米 SU7 谁更值得买", url="https://bilibili.com/mock/2", score=65.0),

    # ──────── 事件 B：高考 ────────
    HotItem(platform="weibo", rank=2, title="2026 高考首日 各地作文题汇总", url="https://weibo.com/mock/3", score=92.0),
    HotItem(platform="weibo", rank=7, title="高考数学难度创新高 考生哭晕", url="https://weibo.com/mock/4", score=70.0),
    HotItem(platform="zhihu", rank=1, title="2026 高考数学卷分析：难度跳跃式提升", url="https://zhihu.com/mock/2", score=95.0),
    HotItem(platform="zhihu", rank=5, title="高考作文题引争议 专家解读", url="https://zhihu.com/mock/3", score=72.0),
    HotItem(platform="bilibili", rank=10, title="高考加油！UP 主考前祝福合集", url="https://bilibili.com/mock/3", score=58.0),

    # ──────── 事件 C：618 电商 ────────
    HotItem(platform="weibo", rank=3, title="618 首日战报：京东淘宝天猫成交破纪录", url="https://weibo.com/mock/5", score=85.0),
    HotItem(platform="zhihu", rank=4, title="618 值得买清单：数码家电避坑指南", url="https://zhihu.com/mock/4", score=76.0),
    HotItem(platform="bilibili", rank=6, title="618 数码好物推荐 这 5 件闭眼买", url="https://bilibili.com/mock/4", score=68.0),

    # ──────── 事件 D：单平台孤立 ────────
    HotItem(platform="weibo", rank=10, title="某明星工作室发声明 否认恋情传闻", url="https://weibo.com/mock/6", score=60.0),
    HotItem(platform="bilibili", rank=15, title="游戏更新公告：新角色上线", url="https://bilibili.com/mock/5", score=50.0),
]
