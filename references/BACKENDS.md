# 外部 Skill 接入边界

ai-infra-visual 是编排流程，不依赖任何第三方 Skill 才能安装。

1. **academic-diagram-skill**：论文结构图、概念机制和构图参考。项目：https://github.com/plbbl/academic-diagram-skill 。它是指令集，不是默认内置的绘图 API；根据宿主可用工具输出 SVG/draw.io 等。
2. **ML Architecture Diagram**：模型代码/配置解析、Architecture IR 与模型架构出版级视图。项目：https://github.com/Ztsdut/ml-architecture-diagram-skill 。优先用于架构忠实度，不能由美化层改变拓扑。
3. **drawio-skill**：系统架构、通信与流程，支持可编辑 draw.io。项目：https://github.com/Agents365-ai/drawio-skill 。复杂图交给它，但不能凭图自动证明系统事实。
4. **visual-explainer**：完整 HTML 图解和浏览器逐步解释。项目：https://github.com/nicobailon/visual-explainer 。适合教学交互，外部依赖应按其仓库具体说明配置。
5. **PaperBanana**：学术插图规划和视觉表达。本地 Git 仓库采用作者维护的 https://github.com/dwzhu-pku/PaperBanana ，实际 Skill 在 `skill/SKILL.md`；其 README 也关联 https://github.com/google-research/papervizagent 。可能需要配置模型服务/API。

## 内部阅读模块（与外部绘图后端不同）

`ai-infra-read` 放在 `subskills/ai-infra-read/`，随总控打包。它不属于五个按 Git clone 管理的外部仓库。总控在 visual-only 场景只用 `analysis-only`；在 full-article-visual 场景先 `analysis-only`、后 `article-draft`（复用分析写正文草稿），最终 HTML 由总控统一集成。参考 `references/READ_BRIDGE.md`。

## 选择规则

- 优先选一个主要后端；若数据图需要可验证数值或绝对时序，先完成程序化正确表示，再做视觉改良。
- 发现本地已安装的相应 Skill 后，按其 `SKILL.md` 执行；若没有，则退回本地 SVG，不要虚构调用结果。
- 外部产物沿用统一的图编号、证据记录、源文件交付规范。
- 图像生成结果经人工核实所有公式、箭头、数量、顺序和标签，不能直接当成可信的机制证据。

## 完整 Git 仓库的本地路径（v1.1）

五个仓库**整个 clone** 到 `third_party/skills/`，并用 `third_party/skills/registry.json` 明确各自 `SKILL.md` 的位置。运行 `python scripts/check_backends.py` 只验证路径，不会调用第三方 API。完整命令见 [third_party/skills/README.md](../third_party/skills/README.md)。

Cursor 官方文档说明会递归发现其 Skills 根目录下的 `SKILL.md`；但是否发现完整克隆仓库中的深层 Skill 仍取决于宿主版本与实际安装位置。总控始终使用已登记的文件路径读取外部指令，避免依赖发现机制。仓库代码未经执行/兼容性测试时，不可宣称后端已能正常绘图。

## 全文图解的输出统一

第三方绘图后端的静态 SVG/PNG/JPEG/WebP 产物可被 `scripts/assemble_article.py` 经 manifest 嵌入离线单文件 HTML；`draw.io` 等源格式应额外保留，不能直接当作 `<img>`。`visual-explainer` 的交互 HTML 如有必要可作为第二份独立交付，须同时为离线文章提供静态全景图。不要仅因为图已渲染就声明技术机制验证通过。

[后端实跑案例](../examples/backend-smoke/README.md) 提供 draw.io 原生图、PNG 离线集成和 visual-explainer 独立网页的复现步骤。选择后端时查明编辑源文件、导出格式和外部依赖。
