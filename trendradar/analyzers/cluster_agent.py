"""聚合 Agent —— 把跨平台"同一件事"的条目合并为一个聚合事件。

策略：
1. 中文标题做关键词提取（jieba 切词）
2. 用关键词集合的 Jaccard 相似度判断两个标题是否指向同一事件
3. 阈值 0.35 以上 → 合并到同一个聚合事件
4. 关键词过滤（config 里指定）只保留命中的事件
"""

from __future__ import annotations

import hashlib
from typing import Iterable

import jieba

from trendradar.logger import get_logger
from trendradar.models import ClusterEvent, HotItem


class ClusterAgent:
    """聚合去重 Agent。"""

    def __init__(self, jaccard_threshold: float = 0.35, stop_words: Iterable[str] | None = None):
        self.threshold = jaccard_threshold
        # 中文停用词（精简版，够用就行）
        self.stop_words = set(stop_words or [
            "的", "是", "在", "了", "和", "与", "或", "及", "等", "中",
            "为", "对", "从", "到", "把", "被", "让", "给", "用", "以",
            "一", "个", "这", "那", "什么", "怎么", "如何", "为什么",
            "上", "下", "里", "外", "前", "后", "内", "中",
            "你", "我", "他", "她", "它", "我们", "他们",
        ])
        self.log = get_logger("analyzers.cluster")

    def _extract_keywords(self, title: str) -> set[str]:
        """jieba 分词 → 去停用词 → 去单字 → 去纯数字。"""
        words = set()
        for w in jieba.cut(title):
            w = w.strip().lower()
            if len(w) < 2:           # 过滤单字
                continue
            if w in self.stop_words: # 过滤停用词
                continue
            if w.isdigit():          # 过滤纯数字
                continue
            words.add(w)
        return words

    def _jaccard(self, a: set[str], b: set[str]) -> float:
        if not a or not b:
            return 0.0
        inter = len(a & b)
        union = len(a | b)
        return inter / union if union else 0.0

    def _event_id(self, title: str) -> str:
        """基于代表标题生成稳定 ID。"""
        return hashlib.md5(title.encode("utf-8")).hexdigest()[:12]

    def cluster(self, items: list[HotItem], keyword_filter: list[str] | None = None) -> list[ClusterEvent]:
        """聚合事件列表。"""
        if not items:
            return []

        # 第一步：每个条目提取关键词
        item_kws: list[tuple[HotItem, set[str]]] = [
            (it, self._extract_keywords(it.title)) for it in items
        ]

        # 关键词过滤：只保留标题命中至少一个过滤词的事件
        if keyword_filter:
            kw_filter = set(keyword_filter)
            filtered = [
                (it, kws) for it, kws in item_kws
                if kws & kw_filter  # 交集非空
            ]
            if not filtered:
                self.log.info("关键词过滤后无命中事件，跳过聚合")
                return []
            item_kws = filtered

        # 第二步：贪心聚合
        events: list[ClusterEvent] = []
        used = [False] * len(item_kws)

        for i, (it_i, kws_i) in enumerate(item_kws):
            if used[i]:
                continue
            used[i] = True

            # 找所有跟 i 聚合的 j
            members = [(it_i, kws_i)]
            for j in range(i + 1, len(item_kws)):
                if used[j]:
                    continue
                it_j, kws_j = item_kws[j]
                sim = self._jaccard(kws_i, kws_j)
                if sim >= self.threshold:
                    used[j] = True
                    members.append((it_j, kws_j))

            # 用最长的标题当代表
            canonical = max((m[0].title for m in members), key=len)
            all_items = [m[0] for m in members]
            all_kws = set().union(*(m[1] for m in members))

            events.append(ClusterEvent(
                event_id=self._event_id(canonical),
                canonical_title=canonical,
                keywords=sorted(all_kws)[:10],
                items=all_items,
                total_score=sum(it.score for it in all_items),
                platform_coverage=sorted({it.platform for it in all_items}),
            ))

        # 按跨平台声量排序
        events.sort(key=lambda e: e.total_score, reverse=True)
        self.log.info(f"聚合完成：{len(items)} 条 → {len(events)} 个事件")
        return events
