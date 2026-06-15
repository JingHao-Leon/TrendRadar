# 示例输出

## 📊 真实报告截图

`examples/screenshot-report.png` —— 用 Chrome headless 截的真实运行报告

- 130 条原始数据 → 126 个聚合事件
- 真实热点 TOP 5：2026 世界杯德国 vs 库拉索、陕西地震、蒸馒头问题、凡人修仙传、张雪机车
- 4 张图表全部由 matplotlib 服务端渲染为 PNG，零 JS 依赖

## 📄 完整 HTML 报告

- `examples/report-real.html` —— 真实数据运行生成的报告（270 KB，含 4 张图 base64）
- `examples/report-demo.html` —— mock 数据演示报告（24 KB，无需外网）

## 🖥️ 终端运行日志

`examples/terminal-output.txt` —— `python -m trendradar run` 完整输出

## 截图使用建议

把 `screenshot-report.png` 放进项目根目录，然后 README 里加一行：

```markdown
![TrendRadar 真实运行报告](examples/screenshot-report.png)
```

课程作业提交时贴这张图就够了 —— 4 张图 + TOP 5 事件 + 真实时间戳，比单写文字有说服力。
