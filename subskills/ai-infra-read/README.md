# ai-infra-read v1.9.0

基于原 Cognitive Paper Lab v1.7 迁移并重命名，面向大模型训练与推理 AI Infra 的论文、技术报告、源码与系统调研。保留 v1.7 的完整 1F1B 长文为参考，强化统一单位、全局静态执行图、动态事件追踪和可验证的证据闭环；不会自动把任何简化模型或文章评分当作 GPU 真实性能证明。

## 与 ai-infra-visual 集成

已随总控打包在 `ai-infra-visual/subskills/ai-infra-read/`：在总控下通过 `analysis-only` 输出机制、证据、图需求及可选事件表。此模式不会生成第二份文章。总控的 `scripts/trace_to_diagram.py` 能把校验通过的 `execution-trace.json` 转换为其 Timeline IR。

`full-article` 模式保持此前论文精读和 HTML 长文的独立用法。新增 `article-draft` 模式只供父 Skill 的 `full-article-visual` 流程使用：复用 analysis-only 结果和配图计划，撰写含唯一图锚点的 HTML 草稿，不二次绘图或分析；最终 HTML 由总控完成。

## Cursor 单独安装（可选）

当需要脱离总控单独安装时，将 `ai-infra-read` 文件夹复制到项目的 `.cursor/skills/` 目录；如果已经安装整个 `ai-infra-visual`，无需再复制，否则可能出现重复发现：

```
my-project/
└── .cursor/
    └── skills/
        └── ai-infra-read/
            ├── SKILL.md
            ├── references/
            ├── templates/
            ├── scripts/
            └── examples/
```

也可以放在 `~/.cursor/skills/` 作为本机个人 Skill。Cursor 支持通过 `/ai-infra-read` 显式调用，或在与描述匹配的任务中自动加载。其他兼容 Agent Skills 的环境可按其目录规则安装。

## 推荐调用指令

> 请使用 ai-infra-read 深入分析 [论文名称或 URL]，中文离线 HTML。重点解释 [机制/问题]；先给静态端到端全局图，再沿同一 Token/Microbatch 做完整状态/数据/时间推导，最后归纳关键约束。证据区分论文、源码、推演、模拟和实测；附独立验证报告，不写 AI 式导语。

## 目录与作用

- `SKILL.md`：主流程与写作规则；支持 `full-article`、`analysis-only` 和内部 `article-draft`。
- `references/`：按需读取的指标、事件、证据、选题、质量门槛。
- `templates/`：内部知识单元记录与论断证据 CSV；**不在文章正文展示**。
- `scripts/check_trace.py`：检验 JSON 时间轴显式依赖和资源互斥。
- `scripts/audit_html.py`：静态 HTML 锚点、重复 ID、图片 alt、外部依赖、元话术提示。
- `scripts/audit_skill.py`：检验 Skill 文件结构及本地引用。
- `examples/small-trace.json`：极小教学事件表。
- `examples/pipeline-schedules-v1.6.html`：一篇既有 HTML 的结构参考，不是固定的通用模板。

## 本地检查（Python 标准库，无第三方依赖）

```
python scripts/audit_skill.py
python scripts/check_trace.py examples/small-trace.json
python scripts/audit_html.py examples/pipeline-schedules-v1.6.html
```

脚本 PASS 表示**它们能检测的结构和显式事件关系**通过；公式、图像的语义正确性、真实源码行为和硬件实测仍需单独审核。

## 依据

- Agent Skills 标准：https://agentskills.io/specification
- Cursor 官方 Skills 文档：https://prod.cursor.com/help/customization/skills
- Megatron Core 0.18.0 Pipeline API：https://docs.nvidia.com/megatron-core/developer-guide/0.18.0/apidocs/core/core.pipeline_parallel.schedules.html
