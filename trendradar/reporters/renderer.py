"""HTML 渲染器 —— IR → 单文件 HTML 报告。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from jinja2 import Template

from trendradar.logger import get_logger


# 模板（jinja2 内联，避免模板文件找不到）
REPORT_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{{ ir.title }} · {{ ir.generated_at }}</title>
<style>
  :root {
    --primary: #4f46e5; --green: #10b981; --red: #ef4444;
    --gray-bg: #f9fafb; --gray-text: #6b7280; --gray-border: #e5e7eb;
  }
  * { box-sizing: border-box; }
  body { font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
         margin: 0; padding: 24px; background: #f5f5f7; color: #111827; line-height: 1.6; }
  .container { max-width: 1200px; margin: 0 auto; background: #fff; padding: 32px; border-radius: 8px;
               box-shadow: 0 1px 3px rgba(0,0,0,.05); }
  h1 { margin: 0 0 8px 0; font-size: 28px; color: var(--primary); }
  .meta { color: var(--gray-text); font-size: 14px; margin-bottom: 24px; }
  .summary { background: var(--gray-bg); padding: 16px 20px; border-radius: 6px; margin-bottom: 24px;
             display: flex; gap: 24px; flex-wrap: wrap; }
  .summary-item { display: flex; flex-direction: column; }
  .summary-label { font-size: 12px; color: var(--gray-text); text-transform: uppercase; }
  .summary-value { font-size: 20px; font-weight: 600; color: var(--primary); }
  .charts { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-bottom: 32px; }
  .chart-card { background: var(--gray-bg); padding: 16px; border-radius: 6px; }
  .chart-card.full { grid-column: 1 / -1; }
  h2 { font-size: 20px; margin-top: 32px; border-left: 4px solid var(--primary); padding-left: 12px; }
  .event { border: 1px solid var(--gray-border); border-radius: 6px; padding: 16px; margin-bottom: 12px;
           background: #fff; transition: transform .15s; }
  .event:hover { transform: translateY(-1px); box-shadow: 0 2px 6px rgba(0,0,0,.08); }
  .event-head { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
  .rank { background: var(--primary); color: #fff; padding: 2px 8px; border-radius: 4px;
          font-size: 12px; font-weight: 600; }
  .tag { padding: 2px 8px; border-radius: 4px; font-size: 12px; }
  .tag.positive { background: #d1fae5; color: var(--green); }
  .tag.negative { background: #fee2e2; color: var(--red); }
  .tag.neutral { background: #f3f4f6; color: var(--gray-text); }
  .tag.warning { background: #fef3c7; color: #92400e; }
  .event-title { font-size: 16px; font-weight: 600; flex: 1; }
  .event-meta { font-size: 12px; color: var(--gray-text); margin-bottom: 8px; }
  .platform-chip { display: inline-block; padding: 2px 6px; margin-right: 4px;
                   background: #e0e7ff; color: var(--primary); border-radius: 3px; font-size: 11px; }
  .sentiment-bar { display: flex; height: 8px; border-radius: 4px; overflow: hidden;
                   background: #e5e7eb; margin: 8px 0; }
  .sentiment-bar .pos { background: var(--green); }
  .sentiment-bar .neu { background: #9ca3af; }
  .sentiment-bar .neg { background: var(--red); }
  .item-list { margin-top: 8px; padding-left: 0; list-style: none; }
  .item-list li { padding: 4px 0; font-size: 13px; color: #374151; }
  .item-list a { color: var(--primary); text-decoration: none; }
  .item-list a:hover { text-decoration: underline; }
  .keywords { margin-top: 8px; font-size: 12px; color: var(--gray-text); }
  .kw { display: inline-block; background: #f3f4f6; padding: 2px 6px; border-radius: 3px; margin: 2px; }
  footer { margin-top: 32px; text-align: center; color: var(--gray-text); font-size: 12px; }
</style>
</head>
<body>
<div class="container">
  <h1>{{ ir.title }}</h1>
  <div class="meta">生成时间：{{ ir.generated_at }} · 由 TrendRadar 自动生成</div>

  {% if ir.summary %}
  <div class="summary">
    <div class="summary-item"><span class="summary-label">聚合事件</span>
      <span class="summary-value">{{ ir.summary.total_events }}</span></div>
    <div class="summary-item"><span class="summary-label">跨平台事件</span>
      <span class="summary-value">{{ ir.summary.cross_platform_events }}</span></div>
    <div class="summary-item"><span class="summary-label">正面占比</span>
      <span class="summary-value" style="color:var(--green)">{{ round(ir.summary.positive_ratio * 100, 1) }}%</span></div>
    <div class="summary-item"><span class="summary-label">负面占比</span>
      <span class="summary-value" style="color:var(--red)">{{ round(ir.summary.negative_ratio * 100, 1) }}%</span></div>
  </div>
  {% endif %}

  <div class="charts">
    {% for chart in ir.charts %}
    <div class="chart-card {% if chart.id == 'top10-bar' or chart.id == 'keyword-cloud' %}full{% endif %}">
      <img src="{{ chart.image }}" alt="{{ chart.title }}" style="max-width:100%; height:auto; display:block;" />
    </div>
    {% endfor %}
  </div>

  <h2>聚合事件 TOP {{ ir.events_count }}</h2>
  {% for ev in ir.events %}
  <div class="event">
    <div class="event-head">
      <span class="rank">#{{ ev.rank }}</span>
      <span class="event-title">{{ ev.title }}</span>
      <span class="tag {% if '负面' in ev.tag %}negative{% elif '正面' in ev.tag or '好评' in ev.tag %}positive{% elif '预警' in ev.tag %}warning{% else %}neutral{% endif %}">{{ ev.tag }}</span>
    </div>
    <div class="event-meta">
      跨平台声量 {{ ev.total_score }} · 趋势分 {{ ev.trend_score }} ·
      {% for p in ev.platform_coverage %}<span class="platform-chip">{{ p }}</span>{% endfor %}
    </div>
    <div class="sentiment-bar">
      {% set total = ev.sentiment_distribution.positive + ev.sentiment_distribution.neutral + ev.sentiment_distribution.negative %}
      {% if total > 0 %}
        <div class="pos" style="width: {{ round(ev.sentiment_distribution.positive / total * 100, 1) }}%"></div>
        <div class="neu" style="width: {{ round(ev.sentiment_distribution.neutral / total * 100, 1) }}%"></div>
        <div class="neg" style="width: {{ round(ev.sentiment_distribution.negative / total * 100, 1) }}%"></div>
      {% endif %}
    </div>
    {% if ev.keywords %}
    <div class="keywords">
      {% for kw in ev.keywords %}<span class="kw">{{ kw }}</span>{% endfor %}
    </div>
    {% endif %}
    <ul class="item-list">
      {% for item in ev.sources %}
      <li>· <strong>[{{ item.platform }}]</strong>
        <a href="{{ item.url }}" target="_blank" rel="noopener">{{ item.title }}</a>
        <span style="color:#9ca3af;font-size:11px;">(热度 {{ item.score }})</span>
      </li>
      {% endfor %}
    </ul>
  </div>
  {% endfor %}

  <footer>
    TrendRadar · 由 Mavis + 你 共同构建 ·
    <a href="https://github.com/YOUR_USERNAME/TrendRadar" style="color:var(--primary)">GitHub</a>
  </footer>
</div>

<script>
// 图表已通过 matplotlib 服务端渲染为 base64 PNG 嵌入，零 JS 依赖。
// 这种方式确保：1) 离线打开 HTML 也能看到图 2) 邮件/截图场景 100% 可见 3) 无需联网加载 ECharts
</script>
</body>
</html>
"""


def render_html(ir: dict[str, Any], output_path: str | os.PathLike) -> str:
    """IR → 单文件 HTML 报告。返回生成的路径。"""
    log = get_logger("reporters.renderer")
    template = Template(REPORT_TEMPLATE)
    # Python 3.11+ jinja2 默认不暴露内置函数，需要显式 import
    template.globals["round"] = round
    template.globals["len"] = len
    html = template.render(ir=ir)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    log.info(f"报告已生成：{output} ({len(html) / 1024:.1f} KB)")
    return str(output)
