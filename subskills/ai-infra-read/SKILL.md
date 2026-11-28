---
name: ai-infra-read
description: 深入阅读 AI Infra 大模型训练/推理论文与源码，并写成完整、自然、可复算的中文技术长文或 HTML。覆盖 PP/1F1B/TP/EP/FSDP、通信、Attention/KV Cache、调度、P-D 分离与异构系统。使用执行全景图—机制拆解—回归系统的双层总分总，验证数据流/时间轴/显存/公式、证据等级和实现边界。适用于论文精读、技术调研、架构评审和深度文章；不用于只需摘要或单个事实的请求。
metadata:
  version: "1.9.0"
  language: zh-CN
---

# ai-infra-read (v1.9.0，基于原 Cognitive Paper Lab v1.7)

## 目标

产出能让工程师**在脑中连续运行系统**的技术文章：先掌握全局执行，再按同一对象逐步理解调度、数据、状态、通信与数学，最后能在改变约束时预测行为。以论文事实、源码和可复算例子支持结论，不生成“知识卡片合集”。

**双层总—分—总是作者的内部方法，不作为正文标题或过渡话术。** 专题层：系统全貌 → 核心知识点 → 系统级权衡；知识点层：完整执行主图 → 机制/推导 → 回到同一主图解释收益与约束。可以自然调整章节数量和篇幅。

## 三种调用模式

- **`full-article`（默认）**：保持原 v1.7 的论文精读、机制推导和自然中文长文/离线 HTML 写作工作流；交付文章、证据台账和验证说明。
- **`analysis-only`（由 `ai-infra-visual` 编排时使用）**：**只分析，不重写文章、不生成最终图或 HTML**。输出机器和人都能审阅的 `paper-analysis/` 四类文件：`mechanism.md`（机制、公式、边界）、`claim-ledger.csv`（证据台账）、`figure-requirements.md`（图的目标、需要的约束）、`execution-trace.json`（仅有充分时间/依赖证据时生成，可选）。原文不足以确定时序时严禁补造精确事件，改用说明性规格。
- **`article-draft`（仅父 Skill 的 `full-article-visual` 使用）**：复用**已经存在的** `paper-analysis/` 与 `figure-plan.md`，按本 Skill 的长文写作标准生成 `article.draft.html`；在配图位置只留 `<!-- ai-infra-visual:fig-01 -->` 等唯一锚点，**不调用任何绘图后端，不重复生成分析或成品图**。写作时依然需要与原文核对关键事实；若发现证据问题，应回写分析台账，而不是自行发明新机制。草稿必须包含结构化章节、连续推导、可复核的实例和必要的来源链接；可完全离线显示的静态资源。输出以后交给父 Skill 配图并打包。

三种模式共享全部证据、数学、依赖与写作边界要求；格式见 [analysis-only 文件契约](references/analysis-only-contract.md)。`analysis-only` 返回阅读成果后，交给父 Skill 做图例规划；`article-draft` 基于同一成果写带锚点草稿；最终后端选择、SVG/HTML 集成由父 Skill 负责。**禁止在子 Skill 中再次调用全部五个绘图后端**。若单独调用此 Skill，默认仍按原论文阅读完整文章模式执行。

## 工作顺序

1. **锁定问题和比较口径。** 记录要解释的机制、用户已知背景、工作负载、模型/硬件/框架版本、假设和「哪些问题不讨论」。复杂主题拆成有限个有明确输入/输出的知识单元。用 [知识点与交付模板](templates/mechanism-unit.md) 建立内部工作记录，不把这份模板粘到正文。
2. **建立证据台账。** 优先原论文、附录、官方技术文档、固定 Tag/Commit 源码和可复现实验；关键论断写成「主张—证据—假设—适用范围—验证状态」。区分【论文】【官方 API】【固定源码】【自己推导】【教学模拟】【实测】。遵循 [证据协议](references/evidence-protocol.md)；未核查的不写成已验证。
3. **先确定全局执行主图。** 比较型知识点必须能在**不切换控件**时看到全部方案的完整静态时间轴/状态图；非比较型提供一个输入到结束的完整执行图。固定设备/Rank、Microbatch/Token/Request、颜色、坐标、Tensor Shape、边界和单位。交互图用于**追踪**而不代替主图。`analysis-only` 模式仅输出主图规格/事件源数据；`article-draft` 模式只放图锚点；`full-article` 独立模式按原规则绘制。参见 [图与事件契约](references/figure-event-contract.md)。
4. **沿真实因果展开细节。** 先问主图出现什么现象，再选必要的局部图、伪代码、公式、事件表解释。对于一个关键对象，追踪从进入到结束：谁执行、谁等待、读写何种状态、何时传输、何时释放、何时同步；跨设备并发以时间轴表示，不假装所有事件串行。每个知识点至少有一处逐步可复算的推导或执行轨迹。
5. **统一物理量并验证。** 把逻辑份数转换到统一 bytes/GB 或有明确假设的 A 当量；区分通信消息数、字节数、关键路径时间；Bubble 的不同分母必须标明。只在**相同模型、输入负载与归一化条件**下比较收益。图、表、公式、交互计算应尽量来自单一事件/数据模型。[指标契约](references/metric-contract.md)。
6. **映射论文到实现。** 用固定版本定位入口、调度表、张量布局、Collective/P2P、状态生命周期；附简短 API/模块职责对照。API 文档只能证明声明的职责，不能声称读过具体代码分支；没有实机 Trace 不能把教学模拟叫实测。
7. **回到主图，归纳系统权衡。** 再看全景图，应能说明每个空闲段、关键状态、通信边界、性能变化由什么机制引起；用一句可证伪的条件陈述解释收益边界。多个知识单元结束后，把调度—显存—通信—吞吐的因果约束连起来；不强制添加“下一章预告”。
8. **两轮独立检查。** 先做技术/单位/证据/交互检查，再做全文删稿与叙事检查。执行 [验收规则](references/quality-gates.md)，有离散调度 JSON 时运行 `scripts/check_trace.py`，有 HTML 时运行 `scripts/audit_html.py`。脚本检查结构和不变量，**不能替代审阅技术推导与真实源码**。

## 三条不可妥协的契约

**执行契约。** 所有对象和依赖可追踪；同一资源不重叠执行互斥事件；Forward/Backward 或 Prefill/Transfer/Decode 的先决条件必须成立；样本/请求 identity 不丢；所有生成状态有合法消费/释放边界。无法从资料重建时标成「示意」，不要虚构精准时间槽。

**对比契约。** 同一比较表必须使用同一分母、工作量、单位及统计窗口。尤其：Activation 状态数量 ≠ 显存字节；逻辑 KV Block 数 ≠ 物理 HBM；P2P 次数 ≠ 通信量 ≠ 通信延迟；理想缩短 Bubble ≠ 实测吞吐提升。若条件不一致，只展示各自数据与不可比原因。

**证据契约。** 严格分离作者声称、论文实测、自己的推论、模拟输出、官方 API 接口声明、固定源码行为和真实 GPU 复现。性能实验必须记录硬件、模型、配置、测量方法和方差；没做实验就明确“待验证”，不补造数字。

## 写作规则：技术密度优先

- 开头只需**技术标题 + 必要参数 + 完整主图**；来源置于图注/参考文献，正文不写版本、Skill 名称、制作方式或评分。
- 正文用连续技术论证，不人为堆卡片或短总结。每段应给出**新事实、机制、计算步骤、关键限定或必需的因果联系**；若删掉不损害理解，则删除。
- 禁止元话术，例如“先看这张图”“我们把镜头拉近”“这样更好理解”“下一步进入”“如果只记住一句话”“这才是本质”；也不要反复解释段落组织方式。
- 不为简短而省略重要推导和边界条件；不为完整而重复图里已明确的内容。图注只交代变量、坐标、单位、假设和出处。
- 视觉上以单列长文和必要的宽图为主；交互控件只为真实探索服务。移动端图可在局部横向滚动，页面不能整体横溢；离线可用，不依赖外部 CDN。
- 具体风格可借鉴 `examples/pipeline-schedules-v1.6.html` 的**主图/演算/段落关系**；不得将其数字或结论套到其它主题。

## 按需读取的参考文件

- 指标、单位和归一化：[references/metric-contract.md](references/metric-contract.md)
- 图、事件、状态生命周期：[references/figure-event-contract.md](references/figure-event-contract.md)
- 论文、源码与实验分级：[references/evidence-protocol.md](references/evidence-protocol.md)
- 训练/推理主题的合适主图：[references/topic-patterns.md](references/topic-patterns.md)
- 技术/编辑/发布验收：[references/quality-gates.md](references/quality-gates.md)
- 知识单元工作底稿：[templates/mechanism-unit.md](templates/mechanism-unit.md)
- 证据台账空表：[templates/claim-ledger.csv](templates/claim-ledger.csv)
- 阅读对接格式：[references/analysis-only-contract.md](references/analysis-only-contract.md)
- 图形要求模板：[templates/figure-requirements.md](templates/figure-requirements.md)

## 输出与完成条件

默认 `full-article` 交付：① 一份可独立阅读的中文技术文章（用户需要 HTML 则为离线 HTML）；② 来源/结论台账；③ 数值/图示验证与未验证事项说明。`analysis-only` 按 [文件契约](references/analysis-only-contract.md) 输出结构化研究资料，不额外撰写文章；`article-draft` 复用分析与配图计划，仅提供有占位符的正文草稿。仅当用户需要 Skill 才交付本目录。**自评分与测试报告留在正文以外**。

停止条件不是“达到 95 分”，而是：重大技术错误 = 0；关键结论有适当证据；核心全局图、执行轨迹和公式相互一致；比较口径可比；交互没有已知阻断错误；文章没有成片元话术。没有 GPU/源码级验证则如实降低证据等级。
