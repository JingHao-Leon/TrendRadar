# TrendRadar

> 跨平台热点聚合 + 情感趋势分析工具 —— 一行命令把微博、知乎、B 站的热点拉到一起看。

借鉴 [BettaFish（微舆）](https://github.com/666ghj/BettaFish) 与 [MiroFish](https://github.com/666ghj/MiroFish) 的多智能体架构思想实现。

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Platforms](https://img.shields.io/badge/平台-3%20sources-orange)](README.md)

![TrendRadar 真实运行报告](screenshot.png)
*(2026-06-15 03:03 真实运行：微博 50 + 知乎 30 + B 站 50 = 130 条，聚合为 126 个事件)*

## 这是什么

做自媒体 / 内容运营 / 品牌公关的同学经常遇到一个问题：
同一个热点在**微博、知乎、B 站**叫三个名字，三套评论，三个走向，
光切换平台就耗掉半小时。

`TrendRadar` 借鉴了 [BettaFish](https://github.com/666ghj/BettaFish) 的多 Agent + 论坛协作架构，
帮你一次性完成：

1. **抓** —— 同时拉微博热搜、知乎热榜、B 站热门三个平台的公开榜单
2. **聚** —— 用关键词把"同一件事"聚合在一起（`事件`取代`话题`）
3. **判** —— 给每条标题打情感分（正向/负向/中性），统计每个事件的舆论走向
4. **评** —— 计算每个事件的"趋势分"（热度 × 情感强度 + 平台覆盖加成）
5. **出** —— 生成一份**单文件 HTML 报告**（含热度柱图、情感饼图、关键词云、TOP 事件详情），
   浏览器打开就能看，发给同事直接能用

## 谁适合用

- 自媒体 / 内容运营：找选题、看竞品、看热点走向
- 品牌公关：监测自家品牌 / 行业突发事件
- 学生 / 研究者：写论文、做毕业设计、做课程作业的数据采集分析环节
- 任何对"今天大家在讨论什么"感兴趣的人

## 5 分钟上手

```bash
# 1. 装环境
pip install -r requirements.txt

# 2. 跑一次（默认配置：3 个平台、24 小时窗口）
python -m trendradar run

# 3. 看报告
open reports/latest.html   # macOS
# 或直接双击 reports/ 下最新生成的 .html 文件
```

**没外网？想先看效果？**

```bash
python -m trendradar demo    # 用 mock 数据生成演示报告
open reports/report-demo.html
```

跑完你会看到一份类似这样的报告：

```
┌────────────────────────────────────────┐
│  TrendRadar 热点雷达 · 2026-06-15      │
├────────────────────────────────────────┤
│  📊 聚合事件 12 · 跨平台 7 · 正面 50%  │
├────────────────────────────────────────┤
│  🥧 情感饼图   📊 平台分布   ☁ 词云   │
├────────────────────────────────────────┤
│  TOP 事件列表（按趋势分排序）           │
│  #1 🟢 全网热议 比亚迪秦 L EV 上市     │
│       [微博 知乎 B站]  情感:+0.42     │
│  #2 🔴 负面预警 2026 高考数学难度       │
│       [微博 知乎]      情感:-0.51     │
│  ...                                  │
└────────────────────────────────────────┘
```

## 进阶用法

### 改关键词 / 加平台

编辑 `config.yaml`：

```yaml
keywords:
  - 比亚迪
  - 高考
  - 618

platforms:
  weibo_hot: true
  zhihu_hot: true
  bilibili_hot: true
```

### CLI 参数覆盖

```bash
# 只跑某个平台
python -m trendradar run --platforms weibo_hot

# 临时关键词
python -m trendradar run --keywords 比亚迪,高考

# 导出原始数据 CSV
python -m trendradar run --export-csv data/raw-2026-06-15.csv
```

### 切换情感分析后端

默认用 `SnowNLP`（离线、零费用，对短文本约 70-75% 准确率）。

想用更强的模型？装 `ollama` 后：

```bash
ollama pull qwen2:7b
python -m trendradar run --config config.ollama.yaml
```

## 架构：借鉴 BettaFish / MiroFish

```
                    ┌─────────────────────────────────┐
                    │  TrendRadar · 多 Agent 协同     │
                    └─────────────────────────────────┘
                                     │
        ┌────────────────────────────┼────────────────────────────┐
        │                            │                            │
        ▼                            ▼                            ▼
  ┌──────────┐               ┌──────────────┐              ┌──────────────┐
  │ Crawlers │               │   Forum      │              │  Reporters   │
  │ (3 平台) │  ──原始条目──▶│  (协调器)    │ ── IR ──▶   │  (HTML 渲染) │
  └──────────┘               └──────────────┘              └──────────────┘
                                     │
                          ┌──────────┼──────────┐
                          ▼          ▼          ▼
                    ┌─────────┐ ┌─────────┐ ┌─────────┐
                    │ Cluster │ │Sentiment│ │  Trend  │
                    │  Agent  │ │  Agent  │ │  Agent  │
                    └─────────┘ └─────────┘ └─────────┘
```

**借鉴 BettaFish 的设计点**：

| BettaFish 模块 | TrendRadar 对应 | 说明 |
|---|---|---|
| `MindSpider/` 多平台爬虫 | `crawlers/` | 每个平台一个独立模块，统一 `BaseCrawler` 接口 |
| 5 个 Engine Agent | `analyzers/` 三 Agent | cluster / sentiment / trend，单一职责 |
| `ForumEngine/` 协调 | `analyzers/forum.py` | 调度先后 + 传递中间结果 |
| 多种情感后端并存 | `analyzers/backends/` | snownlp / ollama 可插拔 |
| ReportEngine IR 渲染 | `reporters/ir.py` + `renderer.py` | IR 中间表示 → 模板渲染 |

**降复杂度**：BettaFish 是产品级项目（1000+ commits、多 Agent 论坛辩论、流式 HTML 装订、PostgreSQL + Docker + Streamlit）。
TrendRadar 只保留核心架构思想，但控制到课程作业可交付的规模（< 1000 行 Python，单文件 HTML 报告）。

## 工作原理

1. **Crawler 层**：并发拉取 3 个平台的公开榜单
   - 微博：HTML 解析（GBK）
   - 知乎：JSON API（`/api/v3/feed/topstory/hot-lists/total`）
   - B 站：JSON API（`/x/web-interface/ranking/v2`）
   每个爬虫独立，单平台失败不影响整体。

2. **Cluster Agent**：用 jieba 切词 + Jaccard 相似度做跨平台聚合
   - 阈值 0.35：两个标题关键词集合相似度 ≥ 35% → 合并到同一事件
   - `config.yaml` 里指定关键词 → 只聚合相关事件

3. **Sentiment Agent**：给每个标题打情感分
   - 默认 SnowNLP（短文本约 70-75% 准确率）
   - 可选 Ollama + 本地 LLM（准确率更高，但需要本地算力）

4. **Trend Agent**：计算"趋势分" = 热度归一化 × (0.6 + 0.4 × |情感强度|) + 平台覆盖加成
   - 同时打风险标签：🔴 负面预警 / 🟢 全网好评 / 🟡 全网热议 / ⚪ 一般热点

5. **Reporters**：分析结果 → IR → 单文件 HTML
   - 含 4 个图表（情感饼、平台柱、TOP10 横向柱、关键词云）
   - 完整的事件卡片列表（每事件展示代表标题、跨平台声量、情感条、原始链接）

## 配置文件

完整配置见 [`config.yaml`](config.yaml)。可调项：

| 字段 | 默认 | 说明 |
|------|------|------|
| `keywords` | `[]` | 只聚合包含这些关键词的事件；留空则聚合所有 |
| `platforms` | 三平台全开 | 单个 platform 设 `false` 即跳过 |
| `time_window_hours` | `24` | 时间窗口（仅占位，当前版本未做时序过滤） |
| `max_items_per_platform` | `50` | 每平台最多抓多少条 |
| `sentiment_backend` | `snownlp` | `snownlp` / `ollama` |
| `report_title` | `TrendRadar 热点雷达` | 报告标题 |
| `output_dir` | `reports/` | 报告输出目录 |

## 常见问题

**Q: 抓取失败怎么办？**
A: 单平台失败不影响其他平台。失败的平台在日志里能看到，原始数据 CSV 仍会导出成功部分。

**Q: 情感分析准吗？**
A: SnowNLP 对短文本约 70-75%。需要更高准确率，把后端换成 `ollama` + qwen2:7b，本地跑、无费用。

**Q: 聚合怎么实现的？**
A: jieba 分词 + 关键词集合的 Jaccard 相似度。阈值 0.35 可调。两个标题关键词 ≥ 35% 重合 → 合并。

**Q: 能商用吗？**
A: MIT 协议，可以。但请遵守各平台的 `robots.txt` 和 ToS，本工具仅用于学习和研究。

**Q: 和 BettaFish / MiroFish 是什么关系？**
A: **借鉴架构思路，不抄代码**。BettaFish 是产品级项目（GPL-2.0，1000+ commits），
TrendRadar 是课程作业规模的开源复刻（MIT，~600 行 Python）。代码全部自己写，
但保留了"多 Agent + 论坛协作 + IR 报告"的核心架构思想。

## 致谢

- [BettaFish（微舆）](https://github.com/666ghj/BettaFish) —— 多 Agent 舆情分析系统，架构设计参考
- [MiroFish](https://github.com/666ghj/MiroFish) —— 群体智能预测引擎，Agent 协作思想参考
- 本项目基于"人工智能课程理论作业"中的**新闻文本情感分析**模块发展而来

## License

MIT
