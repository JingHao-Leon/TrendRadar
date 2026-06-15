"""IR 中间表示（Intermediate Representation）—— 借鉴 BettaFish 报告层思路。

把分析结果转成"渲染指令"，渲染器只负责把 IR 变 HTML/PDF/Markdown。
图表字段直接是 base64 PNG，无 JS 依赖（确保邮件/截图场景可用）。
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from trendradar.analyzers.forum import ForumResult
from trendradar.logger import get_logger
from trendradar.models import ClusterEvent
from trendradar.reporters.charts import (
    render_bar_h,
    render_bar_v,
    render_pie,
    render_wordcloud,
)


def build_ir(forum_result: ForumResult, title: str = "TrendRadar 热点雷达") -> dict[str, Any]:
    """把 ForumResult 转成 IR（图表字段为 base64 PNG data URI）。"""
    log = get_logger("reporters.ir")

    platform_counts: Counter = Counter()
    sentiment_total = {"positive": 0, "neutral": 0, "negative": 0}
    for ev in forum_result.events:
        for it in ev.items:
            platform_counts[it.platform] += 1
        for k, v in ev.sentiment_distribution.items():
            sentiment_total[k] += v

    charts: list[dict] = []

    # 图表 1：情感分布饼图
    if sum(sentiment_total.values()) > 0:
        charts.append({
            "id": "sentiment-pie",
            "title": "全网情感分布",
            "image": render_pie(
                ["正面 🟢", "中性 ⚪", "负面 🔴"],
                [sentiment_total["positive"], sentiment_total["neutral"], sentiment_total["negative"]],
                title="全网情感分布",
            ),
        })

    # 图表 2：平台来源柱图
    if platform_counts:
        platforms_cn = {"weibo": "微博", "zhihu": "知乎", "bilibili": "B 站"}
        charts.append({
            "id": "platform-bar",
            "title": "平台来源分布",
            "image": render_bar_v(
                [platforms_cn.get(p, p) for p in platform_counts.keys()],
                list(platform_counts.values()),
                title="平台来源分布",
            ),
        })

    # 图表 3：TOP 10 事件热度横向柱图
    top10 = forum_result.events[:10]
    if top10:
        charts.append({
            "id": "top10-bar",
            "title": "TOP 10 事件热度",
            "image": render_bar_h(
                [ev.canonical_title for ev in top10],
                [round(ev.total_score, 2) for ev in top10],
                title="TOP 10 事件热度",
            ),
        })

    # 图表 4：关键词云
    kw_counter: Counter = Counter()
    for ev in forum_result.events:
        for kw in ev.keywords:
            kw_counter[kw] += 1
    if kw_counter:
        charts.append({
            "id": "keyword-cloud",
            "title": "热点关键词云",
            "image": render_wordcloud(kw_counter.most_common(60), title="热点关键词云"),
        })

    # 事件列表
    events_ir = []
    for rank_item in forum_result.trend_ranking:
        ev: ClusterEvent = rank_item["event"]
        events_ir.append({
            "rank": forum_result.trend_ranking.index(rank_item) + 1,
            "title": ev.canonical_title,
            "platform_coverage": [
                {"weibo": "微博", "zhihu": "知乎", "bilibili": "B 站"}.get(p, p)
                for p in ev.platform_coverage
            ],
            "total_score": round(ev.total_score, 2),
            "avg_sentiment": ev.avg_sentiment,
            "sentiment_distribution": ev.sentiment_distribution,
            "tag": rank_item["tag"],
            "trend_score": rank_item["trend_score"],
            "keywords": ev.keywords,
            "sources": [
                {
                    "platform": {"weibo": "微博", "zhihu": "知乎", "bilibili": "B 站"}.get(it.platform, it.platform),
                    "title": it.title,
                    "url": it.url,
                    "rank": it.rank,
                    "score": round(it.score, 2),
                }
                for it in ev.items
            ],
        })

    ir = {
        "title": title,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": forum_result.summary,
        "charts": charts,
        "events": events_ir,
        "events_count": len(events_ir),
        "platform_labels": {"weibo": "微博", "zhihu": "知乎", "bilibili": "B 站"},
    }
    log.info(f"IR 构建完成：{len(charts)} 张图表，{len(events_ir)} 个事件")
    return ir
