# LLM 训练 / 推理配图质量门禁

## P0：事实错误（有则必须修复）

- attention：Q head / KV head 数量、hidden/head dimension、causal mask、prefill/decode 是否分开写；KV Cache 不包含所有中间激活。
- MoE：router top-k、dispatch → experts → combine 的方向；不要把 TP/EP/DP 的通信误写成一个 collective；token 数量若为 padding/capacity 应标明。
- PP：forward/backward 对应 microbatch、依赖/气泡、通信、激活驻留；Interleaved 与非交错显存对比统一参数、microbatch、stage 数和重计算假设。
- KV：区别逻辑 Token 与物理 Block、per-layer 与全层、缓存容量与当前有效占用；prefix sharing / P/D transfer 不意味着总是零拷贝。
- 推理：区分 TTFT、TPOT/ITL、throughput、batching；不要将 toy 时间槽或理论公式当实测数据。
- 所有“真实系统实现”图必须有源码/论文/配置依据；其余标明教学示意。

## P1：一眼能读懂

- 每张图先写一句问题。读者在 10 秒内应知道从哪里开始、箭头指向哪里、颜色代表什么。
- 输入/输出、计算、通信、缓存用稳定色与标签；不得仅靠颜色传达语义。
- 先展示全局，再拆计算路径/时间线/内存演化，避免重复图。
- 长流程拆为主图和局部放大，不强制把整篇内容挤到单张图。
- 不写空泛引导语、不混入未证实的加速比、不让文字压在线上。

## P2：发布质量

- SVG 在文章实际宽度和移动端检查，放大时文字仍清楚，确认字体与布局兼容。
- HTML 保留标题、alt/figure caption；静态文件离线可打开，交互部分可优雅降级。
- 只在用户明确要求时覆盖原稿。应保留可编辑源、标识生成方法与不能确认的假设。
- 对一幅被修改的图执行局部复核，再检查它与全篇其它图的术语一致性。

## 建议验收语句

“图能否让我不看正文复述模型的输入、操作依赖、通信与缓存变化？图形简化有没有改变论文/代码真实的执行关系？”


## `full-article-visual` 新增检查

- `figure-plan.md` 与 `article.draft.html` 占位符一一对应，编号唯一、无孤立占位符；`figure-manifest.json` 中每张图都说明认知目标、有效 alt、题注与真实证据。
- 离线单文件成品运行 `scripts/assemble_article.py`，不应依赖外部样式/脚本/图片；可单独复制 `.html` 后浏览。不要让失败的图片插入被静默跳过。
- 全篇首个重要机制应提供静态完整主图；局部图提供对应映射，交互图不能作为主图的唯一替代。
- 文章内容必须在同一份 `paper-analysis/` 和固定版本证据上建立，配图变更不能悄悄改变正文事实；审查自评留在 `REVIEW.md`。
