# 全局图、事件与状态契约

## 主图选择

1. 比较型知识点：各候选方案必须有一张**可同时对照**的静态全景图；交互切换只能是后续探索。相同工作量/颜色/缩放/时间单位，明确比较边界。
2. 单机制知识点：以一次完整请求或 Microbatch 的执行图为主；若系统的并行执行是关键，再提供资源 × 时间轴。
3. 跨设备协作：同时说明逻辑 Tensor/样本路径与物理 Rank/链路。数据重分发需要前向映射、反向逆映射和梯度归属。
4. 同一知识点所有图固定编号和颜色，保持 Microbatch/Token/Request 身份一致。局部图能够在全局图定位，结尾复用主图解释结论。

## 什么是合格的事件

时间轴或模拟器建议内部采用 JSON 事件表，最少包含：`id, resource, start, end, op, object, depends_on`；必要时增加 `tensor_shape, layout, bytes, chunk, stream, buffer_state`。

基本不变量：
- `start < end`，依赖任务必须先完成；若允许通信与计算重叠，需要给出**独立资源**或明确同时占用模型。
- 同一互斥资源区间不可重叠；同一个 `(object, op, stage/chunk)` 不能重复，除非明确重计算。
- 对每个关键对象：计算完成、数据到达、梯度返回、状态释放和更新边界都可核对。
- 设备的空闲格必须由资源事件推出来，不能凭感觉手画；公式从相同事件负载复算。
- 图中论文原始示意与程序生成的模拟图要分别标注，不能冒充 profiler。

`scripts/check_trace.py` 可验证显式依赖、设备互斥、非法时长和重复 ID；该脚本不理解所有 PP 算法隐含的 F/B/gradient 语义。**缺失的业务语义依赖仍需人工/专用测试声明。**

## 应用到训练/推理

- 训练：Forward、Activation 产生/驻留、Stage-to-Stage Send/Recv、Loss、Backward、Gradient accumulation/communication、optimizer step。
- 推理：Request arrival、Queue、Prefill、KV 生成与存储、Transfer（若有）、Decode、KV 更新/复用/释放、Response 完成。
- MoE：Router 结果、Token dispatch（Identity & Shape）、Expert compute、Combine 和逆路由；拆分 EP/TP/DP 的共同作用范围。
