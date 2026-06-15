"""趋势 Agent —— 分析每个聚合事件的"热度-情感"二维特征。

借鉴 BettaFish 的"论坛协作"思路简化版：
- 每个事件产出一个 trend_score 综合分 = 热度 × |情感强度|
- 输出"值得关注的 TOP 事件"列表
"""

from __future__ import annotations

from trendradar.logger import get_logger
from trendradar.models import ClusterEvent


class TrendAgent:
    """趋势分析 Agent。"""

    def __init__(self):
        self.log = get_logger("analyzers.trend")

    def analyze(self, events: list[ClusterEvent]) -> list[dict]:
        """给每个事件打 trend_score，返回带元数据的列表。"""
        if not events:
            return []

        # 归一化热度到 0-1
        max_total = max(e.total_score for e in events) or 1.0

        results = []
        for ev in events:
            heat_norm = ev.total_score / max_total
            sentiment_intensity = abs(ev.avg_sentiment)   # 越极端越值得关注
            # 平台覆盖越多，越可能是真正的大事件
            coverage_bonus = 0.1 * (len(ev.platform_coverage) - 1)

            trend_score = round(heat_norm * (0.6 + 0.4 * sentiment_intensity) + coverage_bonus, 3)

            # 风险标签
            if ev.avg_sentiment <= -0.3 and len(ev.platform_coverage) >= 2:
                tag = "🔴 负面预警"
            elif ev.avg_sentiment >= 0.5 and len(ev.platform_coverage) >= 2:
                tag = "🟢 全网好评"
            elif len(ev.platform_coverage) >= 3:
                tag = "🟡 全网热议"
            else:
                tag = "⚪ 一般热点"

            results.append({
                "event": ev,
                "trend_score": trend_score,
                "heat_norm": round(heat_norm, 3),
                "tag": tag,
            })

        results.sort(key=lambda r: r["trend_score"], reverse=True)
        self.log.info(f"趋势分析完成：{len(results)} 个事件")
        return results
