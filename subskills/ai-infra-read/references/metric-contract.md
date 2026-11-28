# AI Infra 比较指标契约

先固定比较对象、配置、统计时段和单位，再允许讨论收益。缺少可比信息则标记 **不可直接比较**。

| 领域 | 最小信息 | 不可混淆的量 |
|---|---|---|
| 调度 | 物理设备数、VPP/Chunk 映射、Microbatch/Request 数、时间模型、计算资源约束 | 离散格数、wall-clock 时间、Kernel 执行时间 |
| Bubble | T_busy、T_idle、T_total、T_ideal 与分母 | `T_idle/T_total` 与 `T_idle/T_ideal` |
| 训练显存 | 每个 Chunk/Layer 的 Activation bytes、存活时段、重计算与通信缓冲 | 在途状态份数与 `torch.cuda.max_memory_allocated` |
| 推理显存 | KV dtype、head/hidden 配置、有效 token、block size、物理池、共享与碎片 | 逻辑 KV block 与物理 KV bytes |
| 通信 | P2P/Collective 类型、消息数、每次 bytes、参与 ranks、并发流、有效拓扑 | 消息数、总 bytes、有效带宽、关键路径 latency |
| 性能 | 同一模型和输入、总卡数、Step Time / MFU / Tok/s / TTFT / TPOT、P50/P95 | 理想模型预测与实测加速 |
| 精度正确性 | 损失/梯度比较方式、seed、浮点精度、聚合规则、样本 identity | 数学等价、容差一致、bitwise 一致 |

## Bubble 典型推导（仅限标准理想同步模型）

设 `p` 是物理流水 Stage 数，`m` 是 Microbatch 数，F/B 计算耗时为 `t_f,t_b`，且平衡、忽略通信：

- `T_ideal = m * (t_f+t_b)`。
- GPipe / 非交错 1F1B：`T_bubble = (p-1)*(t_f+t_b)`。
- `T_total = (m+p-1)*(t_f+t_b)`。
- Bubble/总耗时：`(p-1)/(m+p-1)`；Bubble/理想计算：`(p-1)/m`。
- Interleaved 若每卡分成 v 个等算力 Chunk、可达论文理想调度，Bubble 项缩小到 `(p-1)*(t_f+t_b)/v`；增加的通信/调度成本未包含。

实例 `p=4,m=8,v=2,t_f=1,t_b=2`：普通 `T=33`、Bubble `9`、总耗时空闲占比 `9/33=27.27%`；Interleaved `T=28.5`、Bubble `4.5`、空闲占比 `4.5/28.5=15.79%`。这些是教学模型结果，不是 GPU 实测。

## 状态字节当量

- `M_act(t) = Σ_c N_live,c(t) * A_c`，其中 `A_c` 为 Chunk c 的单个 Microbatch 激活保留字节数。
- 如用完整 Stage 的单份状态 `A` 作单位，须声明每个 Chunk 的权重 `α_c=A_c/A`；权重和为 1 也只是在等比例拆分情况下的**建模假设**。
- 真实峰值内存还含优化器、参数、梯度、临时算子 Workspace、通信 Buffers 和分配器开销，不可把上式冒充实测 `max_memory_allocated`。

## 最小反事实

至少修改一个变量后重算：`m`、`p`、`v`、Activation 权重、网络时延/带宽、batch/seq 长度、recompute 等。必须说明哪些结论保持、哪些不再成立。
