# ai-infra-visual

把 LLM 训练与推理的论文、源码和技术文章整理成**有出处的中文长文与可编辑图解**。内置 SVG 工具可绘制数据流、执行时间线和缓存状态，并将图文打包成一份可离线打开的 HTML。

![PagedAttention 并行采样示例。P7 始终共享，A 写时分配 P9，B 在 P2 原地追加。](examples/pagedattention/figures/fig-02.svg)

[PagedAttention 论文案例](examples/pagedattention/README.md) · [证据台账](examples/pagedattention/paper-analysis/claim-ledger.csv) · [离线 HTML 文件](examples/pagedattention/article.visual.html)

[普通 1F1B 训练案例](examples/pipeline-1f1b/README.md) · [跨主题验收](references/ACCEPTANCE.md)

## 快速试用

用 Bash 运行下面的命令，然后打开生成的 `visual-output/demo/index.html`。内置绘图工具需要 Python 3.9+。Windows PowerShell 中可使用 `python` 调用已安装的解释器。

~~~bash
git clone --recursive https://github.com/peipei-pig/ai-infra-visual.git
cd ai-infra-visual
python3 scripts/render.py examples/demo.json --out visual-output/demo
~~~

## 在 Cursor 中使用

在项目根目录运行下面的命令，将 Skill 安装到 Cursor 的项目技能目录：

```bash
git clone --recursive https://github.com/peipei-pig/ai-infra-visual.git .cursor/skills/ai-infra-visual
```

在 Cursor Agent 输入：

> **使用 ai-infra-visual 的 full-article-visual 模式，深度解读 @papers/你的论文.pdf，输出完整中文 HTML 技术文章及全篇图解。**

Agent 阅读材料、记录证据、撰写正文并规划配图。内置 Python 脚本负责绘图、结构检查和离线打包。 [完整工作流程](references/FULL_ARTICLE_VISUAL.md)

## 其他调用方法

| 需求 | 说法 |
|---|---|
| 已有 HTML 只需配图 | “使用 ai-infra-visual 的 visual-only 模式，仅替换 @article.html 中的 overview 图。” [局部更新说明](references/FULL_ARTICLE_VISUAL.md#局部更新已有-html) |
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
├── third_party/skills/               # 五个绘图后端的 Git 子模块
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
    ├── full-article-visual/            # 教学示意与打包回归样例
    └── pagedattention/                 # 来自真实论文的图文案例
```

## 运行示例与检查

在 `ai-infra-visual/` 根目录下执行（Python 3.9+，无需安装依赖）：

```bash
# 先把示例 IR 转成 SVG
python3 scripts/render.py examples/full-article-visual/diagrams.json \
  --out examples/full-article-visual/figures

# 再将全部 SVG 打进独立离线 HTML（不覆盖草稿）
python3 scripts/assemble_article.py \
  --article examples/full-article-visual/article.draft.html \
  --manifest examples/full-article-visual/figure-manifest.json \
  --out examples/full-article-visual/article.visual.html

# 自动结构验收（不是论文事实验收）
python3 scripts/test_integration.py
python3 scripts/test_full_article.py
python3 subskills/ai-infra-read/scripts/audit_skill.py
python3 scripts/check_backends.py
```

生成文件包含 data URI 图片，因此单独移动 `article.visual.html` 也能展示图。GitHub Actions 在 Python 3.9 和 3.12 上重建推理与训练案例，检查关键数字和证据引用，并用 Chrome 检查离线图像和局部换图后的交互。 [CI 工作流](.github/workflows/ci.yml)

## 五个绘图后端

上面的 `git clone --recursive` 会下载主仓库和五个后端的固定版本。已有克隆可在仓库根目录运行 `git submodule update --init --recursive` 补齐。 [子模块说明](third_party/skills/README.md)

- academic-diagram-skill：方法机制图。
- ML Architecture Diagram：模型拓扑、Tensor Flow。
- drawio-skill：系统架构、通信流。
- visual-explainer：交互图解与 HTML。
- PaperBanana：高质量学术配图。

各后端的用法和依赖见其 `SKILL.md`。 [draw.io 与 visual-explainer 实跑](examples/backend-smoke/README.md)

## 主要约束

- 来源不可核实的细节不推测为事实；时间线模拟不可冒充 GPU 实测。
- 全文按主题选图，不强制每节一张图；先完整主图再局部机制。
- `article.visual.html` 只保证结构及静态图片离线完整；**不保证浏览器视觉已通过、学术内容自动验证、交互 HTML 自动转静态图**。
- 图片与公式、文章使用一致的版本、单位、假设和证据来源。

## 许可证

本项目采用 [Apache License 2.0](LICENSE)。各 Git 子模块沿用其上游许可证。
