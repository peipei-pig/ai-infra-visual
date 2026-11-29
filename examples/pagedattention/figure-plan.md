# PagedAttention 图计划

| 图 ID | 文章位置 | 要回答的问题 | 依据 | 图源 |
| --- | --- | --- | --- | --- |
| fig-02 | 两个分支如何共享 | 各阶段持有哪些物理块，哪一次追加触发复制？ | PA-03、PA-04、PA-05 | [memory SVG](figures/fig-02.svg) |
| fig-01 | 逻辑位置如何找到物理槽 | 分支 A 的位置 5 如何定位到新块 P9 的槽 1？ | PA-01、PA-03 | [flow SVG](figures/fig-01.svg) |

两张图使用同一组 ID。P7 是共享满块，P2 是原尾块，P9 是 A 写时分配的副本。快照中的 x/4 表示物理块已使用的 token 槽，r 表示引用数。两图的输入均在 [diagram-ir.json](diagram-ir.json)。
