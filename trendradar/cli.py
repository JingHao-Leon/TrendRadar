"""TrendRadar CLI 入口。

用法：
  python -m trendradar run                              # 全量跑（按 config.yaml）
  python -m trendradar run --platforms weibo_hot        # 只跑某个平台
  python -m trendradar run --keywords 比亚迪,618         # 临时关键词
  python -m trendradar run --export-csv data/raw.csv    # 同时导出原始数据
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable

from trendradar.analyzers.forum import Forum
from trendradar.config import load_config
from trendradar.crawlers import CRAWLER_REGISTRY
from trendradar.logger import setup_logging
from trendradar.models import HotItem
from trendradar.reporters import build_ir, render_html


def _run_crawlers(
    enabled_platforms: dict[str, bool],
    timeout: int,
    retry: int,
    max_items: int,
) -> list[HotItem]:
    """并发调用各平台爬虫（这里简化为顺序调用，足够用）。"""
    all_items: list[HotItem] = []
    for platform_key, enabled in enabled_platforms.items():
        if not enabled:
            continue
        if platform_key not in CRAWLER_REGISTRY:
            print(f"[WARN] 未知平台：{platform_key}，跳过")
            continue
        crawler_cls = CRAWLER_REGISTRY[platform_key]
        crawler = crawler_cls(timeout=timeout, retry=retry, max_items=max_items)
        result = crawler.run()
        all_items.extend(result.items)
    return all_items


def _export_csv(items: list[HotItem], path: str | os.PathLike) -> None:
    """导出原始数据到 CSV。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["platform", "rank", "title", "score", "url"])
        for it in items:
            writer.writerow([it.platform, it.rank, it.title, it.score, it.url])


def _print_summary(items: list[HotItem]) -> None:
    if not items:
        print("⚠️  未抓取到任何数据")
        return
    by_platform = {}
    for it in items:
        by_platform.setdefault(it.platform, 0)
        by_platform[it.platform] += 1
    print("📥 抓取汇总：")
    for p, n in by_platform.items():
        label = {"weibo": "微博", "zhihu": "知乎", "bilibili": "B 站"}.get(p, p)
        print(f"   · {label}: {n} 条")


def cmd_run(args, cfg: dict) -> int:
    """执行 run 子命令。"""
    # 覆盖配置：CLI 参数 > config.yaml
    platforms = dict(cfg["platforms"])
    if args.platforms:
        for k in list(platforms.keys()):
            platforms[k] = False
        for k in args.platforms:
            if k in platforms:
                platforms[k] = True
            else:
                print(f"[WARN] 未知平台：{k}")

    keywords: list[str] = list(cfg.get("keywords") or [])
    if args.keywords:
        keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]

    print(f"🚀 TrendRadar 启动 · 配置：{platforms} · 关键词：{keywords or '（全部）'}")

    # 抓
    items = _run_crawlers(
        platforms,
        timeout=cfg["request_timeout_sec"],
        retry=cfg["retry_times"],
        max_items=cfg["max_items_per_platform"],
    )
    _print_summary(items)

    if not items:
        print("❌ 无数据，退出")
        return 1

    # 同时导出原始 CSV
    if args.export_csv:
        _export_csv(items, args.export_csv)
        print(f"💾 原始数据已导出：{args.export_csv}")

    # 分析
    backend_kwargs = cfg.get("ollama", {}) if cfg["sentiment_backend"] == "ollama" else {}
    forum = Forum(sentiment_backend=cfg["sentiment_backend"], sentiment_kwargs=backend_kwargs)
    result = forum.run(items, keyword_filter=keywords or None)

    if not result.events:
        print("⚠️  无聚合事件，跳过报告生成")
        return 0

    # 报告
    ir = build_ir(result, title=cfg["report_title"])
    output_dir = Path(cfg["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    report_path = render_html(ir, output_dir / f"report-{timestamp}.html")

    # 同时输出一份 latest.html（方便外链）
    latest = output_dir / "latest.html"
    latest.write_text(Path(report_path).read_text(encoding="utf-8"), encoding="utf-8")

    print(f"📊 报告已生成：{report_path}")
    print(f"🔗 最新链接：{latest}")

    # 终端简表：TOP 5 事件
    print("\n🏆 TOP 5 事件：")
    for rank, item in enumerate(result.trend_ranking[:5], 1):
        ev = item["event"]
        platforms_cn = ",".join(
            {"weibo": "微博", "zhihu": "知乎", "bilibili": "B 站"}.get(p, p)
            for p in ev.platform_coverage
        )
        print(f"   #{rank} [{item['tag']}] {ev.canonical_title}")
        print(f"        平台：{platforms_cn} · 声量：{ev.total_score:.1f} · 情感：{ev.avg_sentiment:+.2f}")

    if cfg.get("open_report_after_run"):
        import webbrowser
        webbrowser.open(f"file://{report_path}")

    return 0


def cmd_demo(args, cfg: dict) -> int:
    """演示模式：使用 mock 数据生成报告（避免依赖外网）。"""
    from trendradar.tests.mock_data import MOCK_ITEMS
    print("🧪 演示模式：使用 mock 数据（不连外网）")

    forum = Forum(sentiment_backend=cfg["sentiment_backend"])
    result = forum.run(MOCK_ITEMS, keyword_filter=None)

    if not result.events:
        print("⚠️  无聚合事件")
        return 1

    ir = build_ir(result, title=f"{cfg['report_title']} · 演示")
    output_dir = Path(cfg["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = render_html(ir, output_dir / "report-demo.html")
    print(f"📊 演示报告已生成：{report_path}")
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="trendradar",
        description="跨平台热点聚合 + 情感趋势分析工具",
    )
    parser.add_argument("--config", "-c", default=None, help="配置文件路径")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # run 子命令
    run_p = subparsers.add_parser("run", help="抓取 + 分析 + 生成报告")
    run_p.add_argument("--platforms", "-p", nargs="+", help="指定平台（weibo_hot zhihu_hot bilibili_hot）")
    run_p.add_argument("--keywords", "-k", help="逗号分隔的关键词列表")
    run_p.add_argument("--export-csv", help="同时导出原始数据到 CSV")
    run_p.set_defaults(func=cmd_run)

    # demo 子命令
    demo_p = subparsers.add_parser("demo", help="用 mock 数据演示（不连外网）")
    demo_p.set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    setup_logging(cfg["log_level"], cfg["log_file"])
    return args.func(args, cfg)


if __name__ == "__main__":
    sys.exit(main())
