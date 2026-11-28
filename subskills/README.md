# 内置论文阅读 Skill

- `ai-infra-read/` 随 `ai-infra-visual` 安装（来源为用户原 Cognitive Paper Lab v1.7；目前 v1.9.0）。保留独立 `SKILL.md`、references、scripts、templates 和实例。
- `analysis-only`：提供机制、证据和图需求，供总控规划。
- `article-draft`：仅 `full-article-visual` 使用，复用前面分析，写带唯一图锚点的 `article.draft.html`，不重复阅读/渲染成品图。
- `full-article`：独立调用阅读模块时使用，维持原中文技术长文能力。
- Cursor 可能会发现嵌套 `SKILL.md` 并把 `ai-infra-read` 作为独立 Skill 展示；不要重复安装同名 Skill。其他宿主若不递归发现，总控仍可读取本地相对路径。
