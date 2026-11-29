# 两个绘图后端的实跑案例

两个后端共用一个问题。Stage 1 在什么条件下可以开始同一 microbatch 的前向？本例把 Stage 0 传递激活的依赖画成可编辑图和网页。 [论文 Figure 4](https://arxiv.org/pdf/2104.04473v5#page=3)

在仓库根目录用 Bash 运行。仓库的递归克隆会带上两个固定版本。

## draw.io

本次用子模块提交 `4133b6a` 构建、回读可编辑图，并用 draw.io Desktop 32.7.4 导出 PNG。需要 Python 3 和 draw.io Desktop CLI。Windows 上可把下面的 `drawio` 换成 `draw.io.exe` 的完整路径。

~~~bash
src=examples/backend-smoke
out=visual-output/backend-smoke
cli=third_party/skills/drawio-skill/skills/drawio-skill/scripts/diagramctl.py
mkdir -p "$out"
python3 "$cli" build "$src/schedule.ir.json" --from ir -o "$out/schedule.drawio"
python3 "$cli" query "$out/schedule.drawio" --from s0 --to s1
drawio --export --format png --border 10 --output "$out/schedule.png" "$out/schedule.drawio"
cp "$src/article.draft.html" "$src/figure-manifest.json" "$out/"
python3 scripts/assemble_article.py --article "$out/article.draft.html" \
  --manifest "$out/figure-manifest.json" --out "$out/schedule.visual.html"
~~~

交付 `schedule.drawio` 供继续编辑，`schedule.visual.html` 内嵌导出的 PNG。

## visual-explainer

本次用子模块提交 `916b212`、Node.js 24、Playwright Core 1.63.0 和 Chrome，生成了网页并检查 390px、1280px 两种宽度。

~~~bash
src=examples/backend-smoke
out=visual-output/backend-smoke
plugin=third_party/skills/visual-explainer/plugins/visual-explainer
mkdir -p "$out/visual-explainer"
cp -R "$plugin/." "$out/visual-explainer/"
npm install --no-save --no-package-lock --prefix "$out/visual-explainer" playwright-core@1.63.0
cp "$src/pipeline.src.html" "$out/"
node "$out/visual-explainer/kit/render.mjs" "$out/pipeline.src.html" -o "$out/pipeline.html"
~~~

保留 `pipeline.src.html` 供修改，`pipeline.html` 作为独立网页。该输出包含外部字体引用。正文需要严格离线时，采用前一节的内嵌静态图。
