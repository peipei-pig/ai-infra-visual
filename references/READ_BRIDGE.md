# 阅读模块与绘图模块的集成契约

## 分工与调用

| 场景 | 入口 | 输出 |
| --- | --- | --- |
| 只要论文精读 / 技术长文 | `ai-infra-read` `full-article` | 中文文章/HTML + 证据台账 |
| 已有机制理解，只需画图 | `ai-infra-visual` | 图例规划 + SVG/draw.io/HTML |
| 已有文章/只配图 | `ai-infra-visual` → `ai-infra-read` `analysis-only`（按需） | 机制/证据/图需求 → 图形规划/渲染/核验
| **新论文→完整中文文章+图解** | **`ai-infra-visual` `full-article-visual`** | `analysis-only` → 大纲与图规划 → `ai-infra-read` `article-draft` → 绘图 → 离线单文件 HTML |

完整模式见 [FULL_ARTICLE_VISUAL.md](FULL_ARTICLE_VISUAL.md)，阅读模块目录见 `subskills/ai-infra-read/`。分析输出规范见 `subskills/ai-infra-read/references/analysis-only-contract.md`。阅读模式是由 Agent 遵循的工作流，不是一个已经自动连接的进程间 RPC 接口。

## 可选的实际数据桥接：事件 → Timeline

阅读模块事件格式：`{id, resource, start, end, op, object, depends_on}`；绘图模块 timeline 格式：`{id, lane, start, duration, label, kind}` + `dependencies`。这两种格式**不能直接互用**。

总控提供 `scripts/trace_to_diagram.py`：**先复用子 Skill 的 `check_trace.validate` 校验显式依赖、资源互斥、ID 和时间区间，再转换**。该脚本不修改源 JSON。

```bash
# 下列 small-trace.json 是教学模拟，不是 Megatron 实测
python scripts/trace_to_diagram.py \
  subskills/ai-infra-read/examples/small-trace.json \
  --out demo-pipeline-diagrams.json \
  --id fig-pp-example --question '哪些 F/B 在 GPU0/GPU1 上执行？'
python scripts/render.py demo-pipeline-diagrams.json --out demo-pipeline-preview
```

转换策略：每个 `resource` 对应一个 lane；`start/end` 转为 `start/duration`；`F/B` 区分 Forward/Backward 颜色；其他 op 不自动解释为 F/B。`depends_on` 原样映射为显式箭头依赖。必要时将最早时间平移为 t=0，并在证据里记录偏移；如果是实际时间戳请在题注和单位中明确。

### 重要边界

- 转换器通过 `check_trace.py` 只验证明确写出的依赖；**不能检查被遗漏的通信、梯度或 Activation 生存期依赖**。
- 单个 `resource` lane 的互斥由输入决定；通信和计算如果允许重叠，必须输入两类独立资源，例如 `GPU0.compute` 和 `GPU0.comm`，不能假装一条资源无冲突。
- 不能将 `教学模拟` 改写成 `Profiler/实测`；未实测的时间槽不能标注毫秒。工具不会凭空推出 TP/PP/EP 的真实并行计划。
- 对 `flow` / `memory`、复杂 PagedAttention 和多后端 HTML，阅读模块暂不提供自动映射；Agent 依据 `figure-requirements.md` 手工建 IR 或调用可用外部后端。不要称已全自动转换所有图。

## 统一验收

1. 论文证据和源码版本对应：每张图的关键箭头/数字可回指 claim-ledger。
2. 读取 `figure-requirements.md` 规划同口径图，去掉重复图。
3. 使用 `trace_to_diagram.py`（若有可靠的事件表）+ `render.py`，检查输出 SVG/HTML；其它图使用对应上游 Skill。
4. 对 HTML 运行 `subskills/ai-infra-read/scripts/audit_html.py`；对事件表运行 `subskills/ai-infra-read/scripts/check_trace.py`。
5. 人工检查真实物理语义、图中文字布局、未验证声明和重绘稳定性。`PASS` 不代表学术内容已被证实。
