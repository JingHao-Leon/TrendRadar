"""报告层 —— 借鉴 BettaFish ReportEngine 的 IR 设计：

分析结果 → IR（中间表示） → 模板渲染

IR 阶段产出"渲染指令"，渲染阶段只负责把 IR 变 HTML。
这样模板可以换、输出格式可以换（HTML / PDF / Markdown），分析逻辑不用动。
"""

from trendradar.reporters.ir import build_ir
from trendradar.reporters.renderer import render_html

__all__ = ["build_ir", "render_html"]
