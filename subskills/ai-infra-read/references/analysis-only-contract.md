# `analysis-only` 输出契约（ai-infra-read → ai-infra-visual）

阅读阶段仍应真实阅读论文/技术报告/源码。此契约不是自动从文件推断事实的程序，也不是全量机器可验证的架构 IR。

当父 Skill `ai-infra-visual` 请求 `analysis-only` 时，只生成 `paper-analysis/` 下的以下文件，不要生成文章或成品图：

```text
paper-analysis/
├── mechanism.md               # 必须：研究范围、机制、物理对象、公式和限定
├── claim-ledger.csv           # 必须：主张与来源/等级/验证状态
├── figure-requirements.md     # 必须：每幅图要回答什么、什么不能画错
└── execution-trace.json       # 可选：只在确有可说明的离散事件时生成
```

## 1. mechanism.md

按原文实际内容记载：问题、所用术语、运算/数据/状态/资源关系、关键公式及单位、模型/框架/硬件假设、没有确认的细节。区分 `[PAPER]`、`[SOURCE]`、`[DERIVED]`、`[SIMULATION]`、`[MEASURED]`；保持原始出处（论文 §/图/式/页，或固定源码 commit+文件路径）。没有出处的不当成论文结论。

## 2. claim-ledger.csv

沿用 `templates/claim-ledger.csv` 的表头 `id,claim,source_type,source_locator,assumptions,verification_status,artifact_location,notes`。每个图中关键因果箭头、数字或假设必须能回指台账。无证据填 `unverified`，不要构造 URL/commit。

## 3. figure-requirements.md

每幅候选图记录：`figure_id`、章节、唯一认知问题、结构类型（flow/timeline/memory/comparison/interaction）、关键节点与身份、必须标明的公式/shape/资源/单位、证据台账 ID、是否示意、不可表现为实测的部分、推荐位置。可使用 `templates/figure-requirements.md`，不强制每节配图。

## 4. execution-trace.json（可选）

遵循 `references/figure-event-contract.md`：

```json
{
  "description": "仅用于演示的执行事件；非实测",
  "events": [
    {"id":"F_m0_s0", "resource":"GPU0", "start":0, "end":1,
     "op":"F", "object":"m0", "depends_on":[]}
  ]
}
```

有事件表时先运行 `python scripts/check_trace.py <path>`。父 Skill 可再用 `python scripts/trace_to_diagram.py <path> --out <path>` 转换为自身的 timeline JSON。脚本只校验显式依赖和资源互斥，**不自动推断 missing dependencies、真实通信时长、业务语义或实验来源**。缺少足够信息时不要生成 `execution-trace.json`，在图形需求中声明需要哪些证据。

## 模式分离

- `analysis-only` 终点是可复核的分析数据，不输出完整技术文章、不调用五个外部绘图 Skill。
- `full-article` 仍按 ai-infra-read 主文件的原 v1.7 深度写作规范输出完整中文长文/HTML，图和公式同样需要验证。

## `article-draft` 后续阶段

`article-draft` 不是重跑 `analysis-only`：它以已建立的 `paper-analysis/`、父 Skill 的 `figure-plan.md` 和有来源的原文为事实底座，撰写 `article.draft.html`，对每张计划图只放置一次 `<!-- ai-infra-visual:fig-XX -->`；没有图的地方不要插入空占位符。此时不绘制成品图、不写第二套互相矛盾的论文解读，也不把工作流/评分记录写入可发表正文。参阅父 Skill 的 `references/FULL_ARTICLE_VISUAL.md`。
