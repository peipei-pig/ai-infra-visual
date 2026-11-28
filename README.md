# ai-infra-visual v1.3.0

面向 LLM **训练 / 推理论文、源码和技术文章**的 Agent Skill。内置 `ai-infra-read` 论文认知模块和 `flow` / `timeline` / `memory` SVG 绘图工具，并通过 Git 子模块提供五个可选的绘图后端。

## 直接使用（推荐）

在项目根目录运行下面的命令，将 Skill 安装到 Cursor 的项目技能目录：

```bash
git clone https://github.com/peipei-pig/ai-infra-visual.git .cursor/skills/ai-infra-visual
```

在 Cursor Agent 输入：

> **使用 ai-infra-visual 的 full-article-visual 模式，深度解读 @papers/你的论文.pdf，输出完整中文 HTML 技术文章及全篇图解。**

该模式已写进 `SKILL.md`，其分阶段执行约定见 [references/FULL_ARTICLE_VISUAL.md](references/FULL_ARTICLE_VISUAL.md)。它包含：

1. **analysis-only**：`ai-infra-read` 提取机制、证据、公式和图需求。
2. **全文与配图共规划**：输出正文大纲和 figure-plan；图的角色、证据与正文位置一致。
3. **article-draft**：同一个 `ai-infra-read` 基于前述分析生成连续中文 HTML 草稿，只预留图锚点，不另画图。
4. **全篇绘图**：总控选择本地 SVG 或相应第三方绘图 Skill，保留 SVG/draw.io/其他源文件。
5. **离线集成、技术与视觉审查**：图统一嵌入 `article.visual.html`，不覆盖原稿；证据、假设与已验证/未验证状态分开。

**Agent mode，不是一个 PDF→文章的自动化 Python CLI。** 需要 Agent 实际阅读提供的材料、使用工具撰写内容并生成图文件。脚本只检验与打包产物，不会自动推断论文算法细节。

## 其他调用方法

| 需求 | 说法 |
|---|---|
| 已有 HTML 只需配图 | “使用 ai-infra-visual 的 visual-only 模式，为 @article.html 配图，不改写正文。” |
| 只需要一张图 | “使用 ai-infra-visual 的 figure-only 模式，绘制 PP 时序图，先核对事件依赖。” |
| 仅论文分析 | “使用 ai-infra-read 的 analysis-only 模式，提取机制、证据与配图需求。” |
| 独立论文精读与中文文章 | “使用 ai-infra-read 的 full-article 模式，阅读这篇论文并写中文技术长文。” |

## 本地目录

```text
ai-infra-visual/
├── SKILL.md
├── README.md
├── REVIEW.md
├── subskills/ai-infra-read/           # 已内置：analysis-only、article-draft、full-article
├── third_party/skills/               # 五个可选 Git 子模块
│   ├── README.md
│   └── registry.json
├── references/
│   ├── FULL_ARTICLE_VISUAL.md         # 新：全篇图文生成契约
│   ├── READ_BRIDGE.md
│   ├── IR.md
│   ├── QUALITY.md
│   └── BACKENDS.md
├── scripts/
│   ├── render.py                      # 内置 SVG（flow/timeline/memory）
│   ├── trace_to_diagram.py            # 事件格式衔接
│   ├── assemble_article.py            # 新：多后端静态图片→离线单文件 HTML
│   ├── check_backends.py
│   ├── test_integration.py
│   └── test_full_article.py
└── examples/
    ├── demo.json
    └── full-article-visual/            # 新：可运行打包示例（教学示意）
```

## 运行示例与检查

在 `ai-infra-visual/` 根目录下执行（Python 3.9+，无需安装依赖）：

```bash
# 先把示例 IR 转成 SVG
python scripts/render.py examples/full-article-visual/diagrams.json \
  --out examples/full-article-visual/figures

# 再将全部 SVG 打进独立离线 HTML（不覆盖草稿）
python scripts/assemble_article.py \
  --article examples/full-article-visual/article.draft.html \
  --manifest examples/full-article-visual/figure-manifest.json \
  --out examples/full-article-visual/article.visual.html

# 自动结构验收（不是论文事实验收）
python scripts/test_integration.py
python scripts/test_full_article.py
python subskills/ai-infra-read/scripts/audit_skill.py
python scripts/check_backends.py
```

生成文件包含 data URI 图片，因此单独移动 `article.visual.html` 也能展示图。实际文章应额外运行 `subskills/ai-infra-read/scripts/audit_html.py` 并由 Agent / 用户审查图形布局和技术事实。

## 五个绘图仓库（可选）

在仓库根目录运行 `git submodule update --init --recursive`，即可下载主仓库记录的五个后端版本。只下载其中一个的命令见 [子模块说明](third_party/skills/README.md)。

- academic-diagram-skill：方法机制图。
- ML Architecture Diagram：模型拓扑、Tensor Flow。
- drawio-skill：系统架构、通信流。
- visual-explainer：交互图解与 HTML。
- PaperBanana：高质量学术配图。

各后端的用法和依赖见其 `SKILL.md`。普通 `git clone` 只下载主仓库，内置 SVG 工具可独立使用。

## 主要约束

- 来源不可核实的细节不推测为事实；时间线模拟不可冒充 GPU 实测。
- 全文按主题选图，不强制每节一张图；先完整主图再局部机制。
- `article.visual.html` 只保证结构及静态图片离线完整；**不保证浏览器视觉已通过、学术内容自动验证、交互 HTML 自动转静态图**。
- 图片与公式、文章使用一致的版本、单位、假设和证据来源。

## 许可证

本项目采用 [Apache License 2.0](LICENSE)。各 Git 子模块沿用其上游许可证。
