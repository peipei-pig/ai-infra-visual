# 普通 1F1B 怎样释放在途激活

训练侧验收案例。它从 Megatron-LM 论文 §2.2.1 和 Figure 4 提取普通 1F1B 的顺序，再独立构造两级、四个 microbatch 的算例。F 和 B 各占一个抽象时间槽，通信仅表示为依赖。 [固定论文版本](https://arxiv.org/pdf/2104.04473v5#page=3)

- [离线文章](article.visual.html) · [图计划](figure-plan.md) · [证据台账](paper-analysis/claim-ledger.csv)
- [事件输入](execution-trace.json) · [可编辑 SVG](figures/fig-01.svg)

在仓库根目录运行下列命令重建并验收这篇文章与 PagedAttention 推理案例。加上 `--browser google-chrome` 可验证隔离目录里的图像加载。

~~~bash
python3 scripts/test_full_article.py
~~~

本例核对调度先决条件、空闲比例和激活持有量。定量结果的范围是这个教学算例。
