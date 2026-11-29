# `full-article-visual` 执行契约（v1.3）

> **定位**：一种 Agent 工作模式，而不是从 PDF 自动产出完整文章的 Python 命令。论文理解和写作仍须由具备文件阅读/搜索/编写能力的 Agent 执行；脚本只负责明确的数据格式、插图集成和部分静态验证。

## 模式入口与优先级

当用户说“使用 ai-infra-visual 的 full-article-visual 模式”或“从论文生成完整中文技术文章与全篇图解”，优先启用本模式。若只要配图，不改写文章：使用 `visual-only`；若只读论文，不画图：直接用 `ai-infra-read`。保留用户的任何篇幅、资料范围、文章风格、图数、已有章节、输出文件名等明确要求。

最短调用示例：

> 使用 ai-infra-visual 的 full-article-visual 模式，解读 @papers/<paper.pdf>，输出完整中文 HTML 文章及全篇技术图解。

## 一次研究、两个产物、一个事实来源

**第 1 阶段：读论文与证据固化（ai-infra-read / analysis-only）**

1. 确认论文确切版本、附录与代码版本（若用户有提供）；若需外部检索，优先论文原文、官方代码和可复现实验。来源打不开时不得伪造事实。
2. 将准确的机制、术语/公式/实现证据落到 `paper-analysis/`：`mechanism.md`、`claim-ledger.csv`、`figure-requirements.md`，必要时 `execution-trace.json`。没有证据时不造 GPU 时间、算子形状或性能数据。
3. **仅做一次事实抽取**。后续阅读 Skill 的文章写作阶段以这些文件和原文为依据，不重新独立解读、产生第二套结论。

**第 2 阶段：全篇叙事与图例共规划（ai-infra-visual）**

4. 根据原理主线构建文章大纲 `article-outline.md`，体现问题、执行全景、关键机制、公式/实例、实现与系统权衡，允许按具体论文增删。
5. 同时规划 `figure-plan.md`，每张图注明 `id`、正文位置、唯一认知目标、对象/状态/单位、对应的 claim ID、类型、后端以及是**论文原图重制/教学示意/推导/实测**中的哪一种。图不必多，但执行全貌和最难理解的机制不能缺。
6. **同一份图定义用于图、公式与正文**。可精确追踪的时序优先使用离散事件和内置渲染器；不能校验的复杂网络/架构图可选择外部绘图 Skill。图例编号必须稳定，例如 `fig-01`、`fig-02`。

**第 3 阶段：长文草稿（ai-infra-read / article-draft）**

7. 在阅读模块中启用 `article-draft`：复用上面的论文分析和配图计划，撰写连续中文技术长文，生成 `article.draft.html`。**不要再生成第二套分析台账；也不要画正式配图**。
8. 在正文应出现图的位置放置 `<!-- ai-infra-visual:fig-01 -->`。正文紧挨图讲清参数、假设和因果，不写“请看这张图/先让我们来看看”等元话术；图注只描述关键依据、变量及边界。
9. 避免强制模板化：不用固定小节数量、固定图数、无内容的“总结”和泛泛的 AI 套话；确保读者能沿一个 Microbatch/Token/Request 走完整链路。重要公式给可重算的步骤，系统数据注明条件，未实测不得称测试通过。

**第 4 阶段：绘图与图文对照（ai-infra-visual）**

10. 路由绘图后端。仅对确实需要的图调用相应外部 Skill：`academic-diagram`、`ML Architecture Diagram`、`drawio-skill`、`visual-explainer`、`PaperBanana`。不强制全部安装，不把“仓库在磁盘上”当成“可运行”。
11. 对 GPU Timeline/KV 状态图，尽可能使用 `scripts/trace_to_diagram.py` + `scripts/render.py` 生成有约束的 SVG。外部工具可输出 `.svg` / `.png` / `.jpg` / `.webp` 作为静态文章图；保存可编辑原生源文件如 `.drawio` 便于修改。
12. 将图的实际产物与描述列在 `figure-manifest.json`。图中关键方向/Shape/调度/缓存状态与正文、`claim-ledger.csv` 逐项核对。对需要交互的图，优先保留**静态全景图**进入离线 HTML；交互版单独交付，不以交互版替代可直接看到的主图。

**第 5 阶段：HTML 打包与两轮审查**

13. 运行 `python scripts/assemble_article.py --article article.draft.html --manifest figure-manifest.json --out article.visual.html`。图路径相对于 manifest 所在目录解析。脚本将 SVG/PNG/JPEG/WebP 作为 data URI 嵌入一个文件，检查锚点、重复 ID、非空 alt、证据字段、远程静态资源依赖，**不覆盖草稿**。
14. 再运行 `python subskills/ai-infra-read/scripts/audit_html.py article.visual.html`。有事件数据则还需运行 `check_trace.py`；不能把代码的 `PASS` 当成技术准确性证明。
15. 复读图文，至少抽查：公式可复算、图箭头和 Shape 与来源一致、性能/显存比较口径一致；真实浏览器检查桌面与移动端图形尺寸、标签无遮挡、目录跳转、代码/公式可见。没有浏览器测试必须在报告里说明，不能标成通过。
16. 任一**关键图**缺少可靠证据或未能绘制，则保留原理性文字并注明限制；不能伪造精确图。若缺图/坏锚点，禁止宣布完成全图解 HTML。

## 最终目录（建议）

```text
visual-output/
  article-outline.md              # 写作规划；最终正文不包含
  paper-analysis/
    mechanism.md
    claim-ledger.csv
    figure-requirements.md
    execution-trace.json          # 仅当有可靠离散事件
  figure-plan.md                  # 全文图清单、证据、后端
  article.draft.html              # 原始草稿，保留以便增量修改
  figure-manifest.json           # 图片清单 + 来源/题注/alt
  figures/
    fig-01.svg                    # 可编辑或可导出静态图
    fig-02.svg
    fig-03.png                    # 可选
    src/                          # .drawio 等原生源文件（可选）
  article.visual.html             # 最终一体化离线 HTML
  REVIEW.md                       # 客观审查/未验证事项；不进正文
```

## 打包器输入（必须真实文件存在）

`figure-manifest.json`：

```json
{
  "figures": [
    {
      "id": "fig-01",
      "path": "figures/fig-01.svg",
      "question": "输入 token 经过哪些主要算子？",
      "alt": "单 token 数据流：Embedding → Attention → MLP → 输出",
      "caption": "一次增量解码的数据依赖示意",
      "evidence": ["论文 Section 3 / 教学示意（按实际来源填写）"],
      "provenance": "simulation"
    }
  ]
}
```

- `id` 为 `fig-` 开头的小写连字符 ID，且在草稿中恰好出现一次对应 `<!-- ai-infra-visual:fig-01 -->`。
- 在正文中用独立 HTML 注释放置图锚点。代码示例、模板和正文之外的同名注释保留原样。
- `path` 相对于 manifest 目录，必须指向本地静态图片文件；不支持远程 URL。`evidence` 至少一项，必须真实。
- `provenance` 可选：`paper | source | derived | simulation | measured | official-doc | unknown`。
- 提供 `claim_ledger` 时，其值为 manifest 同目录下的 CSV 相对路径，每张图的 `claim_ids` 必须引用其中的真实条目。相关段落和表也可使用 `data-claim-ids="PAPER-01 DERIVED-02"`。打包时检查引用，图注可展开查看每条主张、定位、验证状态和适用条件。论文或固定源码的定位以 HTTP(S) 链接开头时可直接打开。
- 所有图都需在 manifest 中出现，所有占位符都需有图；否则停止。对于外部 Skill 的交互 HTML，不会偷偷把它伪装为离线单文件：应另交互版并在静态版提供可理解的完整图。
- 脚本只验证**文件结构与可离线引用**，不阅读论文，也不会替你验证事实；SVG 禁止脚本及远程依赖。

## 验收输出

- **必须**：整篇中文 `article.visual.html`、静态图/源文件、`figure-plan.md`、`claim-ledger.csv`，以及简明的未验证说明。
- **必须**：最终 HTML 能独立打开，图片均有内容、全文未留空图位，图片/正文与论文证据边界一致。
- **可选**：可编辑 `.drawio`、交互版 HTML、性能图重现脚本。
- **不宣称**：一键真实理解所有 PDF、自动判断 GPU 物理语义正确、自动调用所有第三方仓库、无人参与完成发表级核验。

[PagedAttention 案例](../examples/pagedattention/README.md) 提供固定论文版本、证据台账、图计划、图源和可复现的成品 HTML。

## 局部更新已有 HTML

用 `--update-figures` 更新 manifest 列出的图。已存在的图通过 `<figure id>` 定位，保留外层标签、属性和锚点。已有文档使用其他命名时，可在图条目里指定 `"target_id": "overview"`，用来对应原图的 ID。新增图使用正文中的图锚点。

~~~bash
python3 scripts/assemble_article.py --update-figures \
  --article article.html --manifest figure-update.json --out article.updated.html
~~~

局部更新只替换目标图的内容与图注，并在输出前检查现有锚点和 ARIA 引用是否还可解析。含外部资源引用的文章需要把新文件写在原稿旁边，保持相对路径。交付前抽查与目标图共用 DOM 的脚本，并用浏览器重试原有交互。
