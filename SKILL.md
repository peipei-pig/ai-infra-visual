---
name: ai-infra-visual
description: 将 AI 基础设施（LLM 训练与推理）的论文、技术文档、源码及已有文章转换为准确、统一、可编辑的整篇技术图解。支持 full-article-visual 论文→中文长文→图解→离线 HTML 模式。用于 KV Cache、Attention/MoE、TP/PP/EP、1F1B/Interleaved、vLLM、Mooncake、P/D 分离、通信与显存管理等场景；可规划全篇配图、选择外部绘图 Skill、生成 SVG/HTML、检查张量与时序，并按占位符集成 HTML。
compatibility: Works with Agent Skills hosts such as Cursor and Codex. Optional peer skills. Bundled renderer requires Python 3.9+ standard library only.
metadata:
  version: "1.3.0"
---

# ai-infra-visual

把 **原理理解 → 全篇配图规划 → 准确绘制 → 校验 → 文章集成** 作为一个工作流。目标是让读者形成可复述的计算、通信、时序与状态模型，而不是堆砌好看的图。

## 双 Skill 分工（v1.3）

- `ai-infra-read`：保留独立 `full-article`；在本总控的图解模式先调用 `analysis-only` 提供机制和证据；在 `full-article-visual` 模式的写作阶段再使用 `article-draft`，**复用已有分析**输出带配图锚点的 HTML 草稿，而非重复阅读或重复配图。
- `ai-infra-visual`：负责图例选择、专业绘图后端路由、技术/视觉校验和 HTML 集成；只绘图时可跳过阅读模块，使用现有文章/审查通过的定义。
- 不要宣称调用嵌套 Skill 就相当于程序 API。总控应读取子 Skill 指令并以清晰的文件契约衔接；子 Skill 也可以由 Cursor 独立发现。执行边界见 [阅读桥接](references/READ_BRIDGE.md)。

## 何时启用

- 用户提供论文 PDF/HTML/Markdown、Method、公式、源码，要求原理图、流程图、图文教程或全篇图例。
- 用户请求训练/推理架构、GPU 调度图、Token/KV 生命周期、MoE 路由、跨机通信、推理服务的可编辑图。
- 用户已有 HTML 文章，要求按章节新增或重绘配图并保持全文视觉一致。

## 工作模式（按用户意图选择）

| 模式 | 触发 | 主要交付 |
| --- | --- | --- |
| **`full-article-visual`** | “从新论文生成完整中文技术文章+全篇图解” / 明确指定模式 | 论文证据 → 文章结构与图计划 → 带图的**独立离线 HTML**及 SVG/原生源文件 |
| `visual-only`（当前默认配图场景） | 已有文章/机制分析，只配图或局部重画 | 规划、可编辑图、已有 HTML 的新版本；不重写正文 |
| `figure-only` | 只画一张技术图 | 一张可核验、可编辑的图 |
| `analysis-only` | 只要图相关机制和证据 | `paper-analysis/` 文件；不生成文章 |

**明确指定 `full-article-visual` 时，先读取 [完整模式执行契约](references/FULL_ARTICLE_VISUAL.md)，并按该契约走完阅读、共规划、写作、绘图、集成与验收。不要把它误处理为默认 `analysis-only`，也不要让 `ai-infra-read` 单独生成一篇互相矛盾的成品。** 短提示词示例：

> 使用 ai-infra-visual 的 full-article-visual 模式，深度解读 @论文.pdf，输出完整中文 HTML 技术文章及全篇图解。

## 基础工作流（默认直接执行，不因缺少外部 Skill 而阻塞）

### 1. 读懂来源，建立事实边界

1. 确定所读的论文/源码版本、章节范围和用户需要的最终形式。**先按需加载内置 `subskills/ai-infra-read/SKILL.md` 的 `analysis-only` 模式**提取证据与机制；若是 `full-article-visual`，后续按其专用契约使用 `article-draft` 补齐写作阶段。若用户已有可信的阅读结果，直接复用，不重复分析。
2. 抽取机制事实：操作与依赖、张量 shape/维度、输入输出、GPU/节点/阶段、通信方向、缓存状态、公式、假设、适用条件。
3. 明确“原文/代码证实”“解释性简化”“尚待验证”。不猜测模型 Shape、调度顺序、性能收益、通信路径。资料不足时将无法确认之处列为待验证，并画保守版本。
4. 要画 GPU 时间线时，先写成可审查的事件序列；要画 KV Cache 时，区分缓存逻辑位置与物理页、分配与有效 token 数、per-layer 与全模型。

### 2. 从阅读成果规划整篇图，而不是逐段随机出图

若启用内置 `ai-infra-read` 的 `analysis-only` 模式，读取 `mechanism.md`、`claim-ledger.csv`、`figure-requirements.md`（可选 `execution-trace.json`）再做图形规划。不要把论文作者的主张、解释性示意、自己推导和 GPU 实测混成同一证据等级。阅读结果的文件契约见 [阅读桥接](references/READ_BRIDGE.md)。

建立 `figure-plan.md`（或 `figure-plan.json`），一图一行，包含：`id / 章节 / 要回答的唯一问题 / 选择的图种 / 来源证据 / 应保留的约束 / 渲染后端 / 状态`。

- 用读者想解释的现象开篇，例如「为什么 batch size 受 KV 容量限制」或「反向何时才能开始」。选一个 token、请求或 microbatch，让它贯穿主图、正文和复算。全景图可以先定边界，也可以在局部机制讲清后汇总。
- 每张图要增加一种正文难以传达的信息，例如状态的前后差、并行关系或数据方向。相邻图如果回答同一个问题，优先合并。数值表负责口径和结果，正文负责解释因果。
- 一张图只负责一个主要认知目标；相邻图可以从全局 → 局部 → 执行 → 代价逐层深入。
- 先复用文章已有的准确图。图不能解释新增内容时再新增，不强制每节有图。
- 强制区分：`architecture/flow`（结构与依赖）、`timeline`（事件与并行）、`memory`（状态演化）、`comparison`（同口径对照）、`interaction`（逐步演示）。
- 如用户只要求一张图，跳过全篇规划，仍保留来源核验与质量检查。

### 3. 为每张图选最合适的工具（按需择一，不串行调用五个）

| 图类 | 优先工具 | 可选替代 |
| --- | --- | --- |
| Attention / Transformer / MoE 的计算拓扑 | `ml-architecture-diagram-skill` | 内置 flow SVG / 手写 SVG |
| 论文 Method、研究概念与机制对比 | `academic-diagram`（名称以本地安装为准） | SVG / draw.io |
| 系统架构、RDMA、EP All-to-All、跨机 P/D | `drawio-skill` | 内置 flow SVG |
| 分步解释、静态图切换、交互 HTML | `visual-explainer` | 内置 SVG + HTML |
| 投稿插图、复杂视觉表达/构图 | `PaperBanana` / `PaperVizAgent`（可选） | academic-diagram |
| PP/1F1B/Interleaved、KV 演化的**精确事件图** | **本 Skill 自带 `scripts/render.py`**，以已校验事件为输入 | 程序化 SVG，再用其他工具美化 |

**调用与本地发现：** 先检查 `third_party/skills/registry.json`，根据所选后端的 `directory` + `skill_entry` 定位 `SKILL.md`（执行 `python scripts/check_backends.py` 可检查可用性）；阅读对应的上游指令和依赖说明，按其真实入口运行或遵循其绘制流程。不要假定 Git 仓库根目录就是 Skill 根目录。Cursor 官方支持在 Skills 根目录下递归发现 `SKILL.md`，但其他宿主的发现规则可能不同；本总控可直接按 registry 文件路径读取，并不依赖自动注册。详细放置和更新命令见 [第三方目录说明](third_party/skills/README.md)。

**调用原则：** 外部 Skill 是可选协作者，不是本 Skill 内置代码、自动可运行 API，也不能因为仓库存在就宣称已安装。先确认本地可发现的 Skill/CLI、输入输出契约和访问权限；不具备时使用本 Skill 的标准库绘图后备能力。不要在未经用户同意时自动下载、执行网络脚本或传输未公开论文/源码给外部服务。

### 4. 使用统一的图定义和源文件

- 优先保留**源文件**（JSON IR / `.drawio` / SVG 源 / HTML 源）以及最终 SVG、HTML。
- 内置后备渲染器支持 `flow`（有向无环结构）、`timeline`（GPU/阶段事件）、`memory`（缓存状态行）。参数格式参见 [IR 说明](references/IR.md)。
- **可运行的阅读→绘图桥接**：若阅读阶段提供符合 `ai-infra-read` 事件格式的 `execution-trace.json`，先运行 `python scripts/trace_to_diagram.py <trace.json> --out <diagrams.json>`；脚本先校验显式依赖/资源互斥，再转为可直接渲染的 Timeline IR。该转换不会验证论文、业务语义或 GPU 实测。详见 [阅读桥接](references/READ_BRIDGE.md)。
- 通用 JSON：`python scripts/render.py examples/demo.json --out OUTPUT_DIR`
- 可在原文章内放置 `<!-- ai-infra-visual:fig-01 -->` 作为图锚点，再运行：
  `python scripts/render.py examples/demo.json --out OUTPUT_DIR --article article.html --article-out article.visual.html`
- 若使用 draw.io / 其他外部后端，仍沿用 `figure-plan` 的 ID、题注、证据与输出路径；手动检查是否保留了实际机制。不将外部后端的专属格式错误地当成此 JSON 格式。
- 内置 `render.py` 的 HTML 集成仅支持内置 SVG 的相对引用。**`full-article-visual` 模式请使用 `scripts/assemble_article.py`**，它基于 `figure-manifest.json` 将不同后端的 SVG/PNG/JPEG/WebP 嵌入**单文件离线 HTML**，严格检查缺失图、重复 ID 和图锚点；不覆盖草稿。参阅 [完整模式执行契约](references/FULL_ARTICLE_VISUAL.md)。
- 在已有 HTML 上仅增补或替换指定图时，用打包器的 `--update-figures`。已有图按 `<figure id>` 定位，新增图用图锚点。对照新旧文件，检查正文、目录链接与原有交互。 [局部更新说明](references/FULL_ARTICLE_VISUAL.md#局部更新已有-html)

### 5. 检查图是否真的准确且读得懂

读 [质量门禁](references/QUALITY.md)。至少检查：

- **技术：** 箭头方向、张量 shape、前后依赖、计算与通信区别、GPU 资源互斥、KV 状态变化，以及是否错误地把示意时长当成实测性能。
- **表达：** 先有读者问题再有图；字清楚、图例齐全、颜色语义一致；仅保留真正帮助理解的注释。
- **全文：** 图序连贯、缩写首次解释、同一个对象颜色和名称固定；避免重复图或“承接上文/下一节我们”等空话。
- **视觉：** 检查 SVG/HTML 渲染图，修正遮挡、断线、文字裁切、过密信息；**不要只看生成的源码**。

生成的图不等于已科学验证。内置脚本检查基本数据契约、部分事件依赖和同 GPU 时间冲突；不能自动证明与 Megatron/vLLM 源码完全一致。涉及精确训练调度时，应结合具体实现和配置审核事件表。

### 6. 交付与增量修改

建议目录：

```text
visual-output/
  figure-plan.md        # 每幅图要解决的问题和出处
  diagrams.json         # 本地绘图的源定义（如适用）
  fig-01.svg            # 可编辑矢量图
  fig-02.svg
  index.html            # 所有图的浏览页面
  article.visual.html   # 可选：原文章新版本
```

- 只改一张图时，保持原 ID 与已审核定义，避免重新生成整篇无关图。
- 对无法从原文确认的字段明确标记假设，不得虚构来源、测量指标或验证结论。
- 如果任务是完整文章，交付整篇 HTML；如果只是“配图规划”，只交付计划，不擅自重写正文。

## 单命令生成成品 HTML（在 Agent 已完成阅读/写作/配图之后）

```bash
python scripts/assemble_article.py \
  --article visual-output/article.draft.html \
  --manifest visual-output/figure-manifest.json \
  --out visual-output/article.visual.html
python subskills/ai-infra-read/scripts/audit_html.py visual-output/article.visual.html
```

注意：该命令**只做图文打包与结构检查，不自动阅读论文或调用五个第三方 Skill**。生成文章、图源与证据仍需要 Agent 完成。

## 示例和外部能力

- 完整写作+全图解模式：[references/FULL_ARTICLE_VISUAL.md](references/FULL_ARTICLE_VISUAL.md)
- 图文打包器：[scripts/assemble_article.py](scripts/assemble_article.py)
- 可运行示例：[examples/demo.json](examples/demo.json)
- 真实论文的证据台账、图源与离线成品：[PagedAttention 案例](examples/pagedattention/README.md)
- 跨主题验收：[推理与训练案例](references/ACCEPTANCE.md)
- 图形 IR：[references/IR.md](references/IR.md)
- 外部 Skill 的作用与核验方式：[references/BACKENDS.md](references/BACKENDS.md)
- 内置阅读模块与桥接：[subskills/ai-infra-read/SKILL.md](subskills/ai-infra-read/SKILL.md) · [references/READ_BRIDGE.md](references/READ_BRIDGE.md)
- Git 子模块、实际 `SKILL.md` 入口与更新方法：[third_party/skills/README.md](third_party/skills/README.md)
- 准确性和写作检查：[references/QUALITY.md](references/QUALITY.md)
- 运行与安装说明：[README.md](README.md)
