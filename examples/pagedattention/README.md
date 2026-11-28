# PagedAttention 的 KV 块共享与写时复制

本例精读 Kwon 等人论文的 §4.1–4.4，跟踪同一请求的两个采样分支。图中的物理块 ID、槽数和引用计数来自本文的教学算例。论文提供机制依据。 [固定版本 arXiv:2309.06180v1](https://arxiv.org/abs/2309.06180v1)

- [成品 HTML](article.visual.html) 可下载到本地直接打开，包含两张自绘 SVG。
- [证据台账](paper-analysis/claim-ledger.csv) 区分论文机制与算例推导。[机制分析](paper-analysis/mechanism.md)
- [图计划](figure-plan.md) 将文章位置、证据条目和图源对应起来。[可编辑图定义](diagram-ir.json)

## 复现

在仓库根目录用 Bash 运行下列命令。内置绘图工具需要 Python 3.9+。

~~~bash
example=examples/pagedattention
out=visual-output/pagedattention
python3 scripts/render.py "$example/diagram-ir.json" --out "$out/figures"
cp "$example/article.draft.html" "$example/figure-manifest.json" "$out/"
python3 scripts/assemble_article.py --article "$out/article.draft.html" \
  --manifest "$out/figure-manifest.json" --out "$out/article.visual.html"
~~~

本例核对了论文机制、块数算例和离线展示。证据范围是 2023 年论文，算例没有测量当前 vLLM 实现、GPU 延迟、吞吐或实际显存。
