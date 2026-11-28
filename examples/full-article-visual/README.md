# full-article-visual 打包测试样例

这是一套**教学示意**，仅用于测试图形数据到完整离线 HTML 的链路；不是对真实论文的精读或执行结论。

在 `ai-infra-visual/` 根目录运行：

```bash
python scripts/render.py examples/full-article-visual/diagrams.json --out examples/full-article-visual/figures
python scripts/assemble_article.py --article examples/full-article-visual/article.draft.html --manifest examples/full-article-visual/figure-manifest.json --out examples/full-article-visual/article.visual.html
```

示例包含 3 张图，对应 flow、timeline、memory；其证据均为教学模拟，不能作为论文或 GPU 实测。
