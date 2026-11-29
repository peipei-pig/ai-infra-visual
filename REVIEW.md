# ai-infra-visual v1.3.0：`full-article-visual` 模式 Review

## 结论

**模式定义、分工和可执行打包/测试已完成；仍不是一键无监督的论文理解系统。** 将 v1.2 的“阅读→画图”扩展为可显式触发的“新论文→深度中文长文→配图→离线单文件 HTML”。对应触发词保存在 `SKILL.md` 的元信息及工作模式表中，具体执行契约在 `references/FULL_ARTICLE_VISUAL.md`。

## 核心方案及消除的重复

- **同一套证据**：`ai-infra-read analysis-only` 先建 `mechanism.md/claim-ledger.csv/figure-requirements.md`；父 Skill 规划 `article-outline.md + figure-plan.md`；`ai-infra-read article-draft` 复用此结果撰写正文，不重新各写一篇文章；父 Skill 统一制图并集成。
- **保留原模式**：`ai-infra-read full-article` 仍可独立写文章；已有文章配图的 `visual-only`/单图 `figure-only` 不受新模式影响。
- **五个第三方后端**：主仓库用 Git 子模块记录 `third_party/skills/` 下的上游地址和固定提交。各后端依赖与工具调用需按上游文档配置和验证。
- **真正的图文文件契约**：使用 `figure-manifest.json` 将图源、章节锚点、技术问题、题注、证据和事实类型对应；`scripts/assemble_article.py` 对静态 SVG/PNG/JPEG/WebP 做 data URI 内联，输出一个没有外部资源引用的 `article.visual.html`。
- **错误即停止**：图缺失/多余、ID 重复、原文没有锚点、远程/相对静态资产依赖、危险 SVG/路径越界、覆盖源草稿都会被拒绝；不能静默丢图。

## 与 Agent Skills / Cursor 的一致性

- 父子 `SKILL.md` 独立并保留不同 `name`，符合标准 frontmatter 的渐进披露方式；详细模式与质量规则放到 `references/`，避免在元描述塞入大量流程。
- Cursor 官方文档明确支持递归发现 Skills 根目录中的嵌套 `SKILL.md`。这意味着安装总控后子 Skill 也可能独立出现在技能选择器中；避免再安装同名副本。

## 已完成的可复现检查

| 检查 | 结果 | 范围 |
|---|---|---|
| `python scripts/test_integration.py` | PASS | v1.2 既有 Skill 名称、阅读模块校验、事件转换、SVG/HTML 基础回归 |
| `python scripts/test_full_article.py` | PASS | 三张图端到端打包；源草稿保留；缺图、重复锚点、路径越界、非内联资源与覆盖源文件负例 |
| `python subskills/ai-infra-read/scripts/audit_skill.py` | PASS | 子 Skill metadata 与本地文件引用 |
| `python subskills/ai-infra-read/scripts/audit_html.py examples/full-article-visual/article.visual.html` | PASS | 示例 HTML 结构/引用/非空 alt；非科学事实校验 |
| Chromium 1280px / 390px 预览（通过 Playwright `set_content`） | PASS（示例） | 三张图片均加载；无整页横溢；390px 下三张图可在局部横向滚动 |
| `python scripts/check_backends.py` | 初始化全部子模块后应显示 5/5 | 验证本地 Skill 入口是否存在 |

注：当前执行环境禁止 Chromium 直接导航 `file://` 路径，因此浏览器审查使用页面原始内容 `set_content` 加载；因为示例图片已经 base64 内联，能检查实际渲染布局，但不能将其说成系统级的“所有环境文件双击测试”。

## 未完成的验证（必须诚实表述）

1. **成品回归覆盖 PagedAttention 和普通 1F1B**。两篇案例都能重建、核对图注证据和复算关键数字。独立会话按原始资料生成新文章的表现，由成品验收流程另行记录。 [跨主题验收](references/ACCEPTANCE.md)
2. **draw.io 和 visual-explainer 已验证代表交付路径**。其余后端的运行结果以具体环境和产物为准。 [后端实跑](examples/backend-smoke/README.md)
3. **结构检查不等于领域科学正确性**。事件校验只覆盖输入标注的显式依赖与资源冲突；模型 Shape、Attention 数学、调度/通信/实测性能仍需论文、固定版本源码或 Profiler 复核。
4. **单文件仅内嵌静态配图**。draw.io 等保留原生可编辑源文件；visual-explainer 的交互页面需另存交付。不能在最终静态文章中自动保留这些外部页面的交互行为。
5. **视觉审查仅样例**。真实文章的长标题、公式、跨表格、图片 label 遮挡仍需逐篇检查。移动端的复杂技术图选择局部横向滚动而不是强行缩小。

## 下一轮推荐真实验收

以一篇能定位官方代码的公开论文为样例，确认：完整主图→机制图的因果链、逐 token / microbatch 执行对象跟踪、无凭空数字、公式可复算、图注来源与正文对应、长文自然无模板套话；重新生成时图 ID 和可编辑源文件保持稳定。
