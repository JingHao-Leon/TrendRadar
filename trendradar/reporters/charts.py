"""图表渲染 —— 用 matplotlib 生成 PNG → base64 嵌入 HTML。

为什么不用 ECharts？
- pyecharts 输出依赖 JS，Chrome headless 截图时图表加载不出来
- 用户在浏览器里打开报告是 OK 的，但截图/邮件分享会丢图
- matplotlib 一次画完，纯静态，截图/分享/邮件全场景可用
"""

from __future__ import annotations

import base64
import io
from collections import Counter
from typing import Iterable

import matplotlib
matplotlib.use("Agg")  # 无 GUI
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
from wordcloud import WordCloud

from trendradar.logger import get_logger


# 中文字体（macOS 自带 Songti SC）
def _find_chinese_font() -> str:
    """找一个系统能用的中文字体文件。"""
    import os
    candidates = [
        "/Users/ahs/.fonts/Songti.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/Library/Fonts/Songti.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            # 直接用 FT2Font 打开验证
            from matplotlib.ft2font import FT2Font
            FT2Font(path)
            return path
        except Exception:
            continue
    return ""


_FONT_PATH = _find_chinese_font()
if _FONT_PATH:
    # 同时设置 family name 和 fname，兼容不同 matplotlib 版本
    font_prop = fm.FontProperties(fname=_FONT_PATH)
    plt.rcParams["font.family"] = font_prop.get_name()
    plt.rcParams["font.sans-serif"] = [font_prop.get_name(), "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _fig_to_base64(fig) -> str:
    """把 matplotlib figure 转成 base64 PNG（嵌入 HTML）。"""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return "data:image/png;base64," + base64.b64encode(buf.read()).decode("ascii")


def render_pie(labels: Iterable[str], values: Iterable[float], title: str = "") -> str:
    """情感饼图 → base64 PNG。"""
    labels = [str(l).replace("🟢", "").replace("⚪", "").replace("🔴", "").strip() for l in labels]
    values = list(values)
    if not labels or sum(values) == 0:
        return ""
    fig, ax = plt.subplots(figsize=(4.5, 3.2))
    colors = ["#10b981", "#9ca3af", "#ef4444"]
    wedges, texts, autotexts = ax.pie(
        values, labels=labels, autopct="%1.1f%%",
        colors=colors[:len(labels)], startangle=90,
        wedgeprops={"linewidth": 1, "edgecolor": "white"},
        textprops={"fontsize": 11},
    )
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    return _fig_to_base64(fig)


def render_bar_h(labels: Iterable[str], values: Iterable[float], title: str = "") -> str:
    """横向柱图（TOP 10 用） → base64 PNG。"""
    labels = list(labels)
    values = list(values)
    if not labels:
        return ""
    # 反转顺序，让最高在最上面
    labels = labels[::-1]
    values = values[::-1]

    fig, ax = plt.subplots(figsize=(7, max(3.0, 0.35 * len(labels) + 1)))
    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, values, color="#4f46e5", edgecolor="white")
    ax.set_yticks(y_pos)
    ax.set_yticklabels([l[:18] + ("…" if len(l) > 18 else "") for l in labels], fontsize=10)
    ax.set_xlabel("热度", fontsize=10)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", alpha=0.3, linestyle="--")
    # 数值标签
    for bar, v in zip(bars, values):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height()/2,
                f" {v:.0f}", va="center", fontsize=9, color="#374151")
    return _fig_to_base64(fig)


def render_bar_v(labels: Iterable[str], values: Iterable[float], title: str = "") -> str:
    """纵向柱图（平台分布用） → base64 PNG。"""
    labels = list(labels)
    values = list(values)
    if not labels:
        return ""
    fig, ax = plt.subplots(figsize=(4.5, 3.2))
    x_pos = np.arange(len(labels))
    bars = ax.bar(x_pos, values, color="#4f46e5", edgecolor="white", width=0.6)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylabel("条目数", fontsize=10)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                f"{int(v)}", ha="center", va="bottom", fontsize=10, color="#374151")
    return _fig_to_base64(fig)


def render_wordcloud(words: Iterable[tuple[str, int]], title: str = "") -> str:
    """关键词云 → base64 PNG。"""
    words = list(words)
    if not words:
        return ""
    word_dict = {w: max(1, int(c)) for w, c in words}

    # wordcloud 自带中文字体支持
    font_path = _FONT_PATH if _FONT_PATH else None
    try:
        wc = WordCloud(
            width=800, height=400,
            background_color="white",
            font_path=font_path,
            max_words=80,
            max_font_size=80,
            random_state=42,
            colormap="viridis",
        ).generate_from_frequencies(word_dict)
    except Exception as e:
        get_logger("charts").warning(f"词云生成失败：{e!r}，用纯文本 fallback")
        return _render_wordcloud_fallback(word_dict, title)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    return _fig_to_base64(fig)


def _render_wordcloud_fallback(word_dict: dict, title: str) -> str:
    """词云 fallback：直接画横向条形图。"""
    items = sorted(word_dict.items(), key=lambda x: -x[1])[:20]
    if not items:
        return ""
    labels = [w for w, _ in items][::-1]
    values = [c for _, c in items][::-1]
    fig, ax = plt.subplots(figsize=(7, max(3.0, 0.3 * len(labels) + 1)))
    y_pos = np.arange(len(labels))
    ax.barh(y_pos, values, color="#10b981")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=10)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return _fig_to_base64(fig)
