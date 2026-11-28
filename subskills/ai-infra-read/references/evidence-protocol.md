# 证据等级与“论文—源码—实测”闭环

## 6 类来源，不能冒名替代

- **PAPER**：论文对算法、建模假设、公式、实验的陈述，须定位章节/图/式。
- **DOC**：官方文档所声明的行为或 API 职责；只够支持接口层判断。
- **SRC**：固定 tag/commit 的源码逻辑，须定位函数、分支、调用方；源码可能含运行时特性开关。
- **DERIVED**：由 PAPER/DOC/SRC 的定义推出的结果，写明所有额外假设。
- **SIM**：教学或离散事件模拟输出，记录模型未覆盖的因素；不等于程序真实执行。
- **MEASURED**：真实硬件实验，给出软件版本、模型参数、运行命令、硬件/拓扑、输入分布、重复次数和统计口径。

将重要主张记录在 `templates/claim-ledger.csv` 的副本中。至少包括 `claim,source_type,source_locator,assumptions,verification_status`；每个表格数字也应能找到来源或计算公式。

## 源码验证范式

1. 固定仓库/tag/commit（具体版本由文章决定，不默认最新版）；核对是否跟论文同一代实现。
2. 找入口和有效条件分支，例如是否启用了 interleaved/VPP、chunk count、Gradient Accumulation、同步或 overlap 开关。
3. 顺着一个对象追到 P2P/Collective 与 buffer 生命周期，不要求全部源码逐行讲解。
4. 与图中一个具体事件对应；无法对应时标出“不确定/示意”。
5. 实机 Profiler 用于校验源码选择和时间重叠，不能由源码推断实际绝对收益。

## 重要参考源（按需打开，不作为一切论文的通用证据）

- Agent Skills 标准：https://agentskills.io/specification
- Megatron-LM SC 2021：https://arxiv.org/abs/2104.04473
- Megatron Core 0.18.0 pipeline schedules：https://docs.nvidia.com/megatron-core/developer-guide/0.18.0/apidocs/core/core.pipeline_parallel.schedules.html
- Megatron Core 0.18.0 P2P：https://docs.nvidia.com/megatron-core/developer-guide/0.18.0/apidocs/core/core.pipeline_parallel.p2p_communication.html

不同版本的 API、参数和可用性可能变化；引用实际调研版本，不自动沿用这里的 0.18.0 示例。
