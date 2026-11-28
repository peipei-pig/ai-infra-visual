# AI Infra 主题：主图和最小追踪对象

| 主题 | 全景主图 | 应完整追踪的对象 | 验证重点 |
|---|---|---|---|
| GPipe / 1F1B / VPP | 物理 GPU × 时间 F/B/Idle 三方案静态对照 | 一个 Microbatch 的前反向+Activation | F/B 依赖、Bubble 分母、Chunk bytes、P2P |
| 异构/非对齐 Pipeline | Cluster→Rank→Stage→Tensor Layout + 时间轴 | 每个样本的 activation 与梯度反向映射 | DP replica、TP/EP/PP 布局、梯度归属、负载平衡 |
| TP / SP | Transformer 层算子数据流和多 Rank Collective 时序 | 一个激活 Tensor 的切分/聚合/梯度 | Layout、AllReduce/RS/AG、通信与 GEMM overlap |
| EP / MoE | Router→Dispatch→Expert→Combine | Token ID、Expert assignment、返回索引 | top-k、capacity、A2A shape、路由与恢复 |
| FSDP2 / ZeRO | 参数/梯度/优化器状态生命周期和分片图 | 单层权重从 AllGather 至释放 | sharding、reduce-scatter、prefetch、recompute |
| Attention / KV Cache | 单次 Prefill/Decode 的 QKV 与 KV 组织图 | Token 与 KV 位置、读写/释放 | Tensor Shape、Cache bytes、head share、mask |
| PagedAttention | 逻辑 block→物理 block 的分配/访问图 | 一个请求的 block table 更新 | 空闲表、共享、CoW、碎片/映射开销 |
| P/D 分离 | Request 生命周期 + Prefill/KV 传输/Decode 时序 | Request ID 和 KV 对象 | 传输字节、TTFT/TPOT、排队、失败恢复 |
| Multi-node Inference | GPU/rank placement + 通信拓扑/请求时间轴 | 请求、collective 和 KV 生命周期 | 并行方案、拓扑、吞吐/尾延迟、重试 |

每个知识点按核心矛盾自由选择图，不能为了满足表格生造图或章节。若不能准确复现事件时间，不伪造完整 Trace，可展示标注“不按比例”的依赖图。
