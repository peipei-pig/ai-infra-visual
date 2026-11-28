# Minimal Diagram IR (v1)

`render.py` 接受 UTF-8 JSON（不是其他第三方 Skill 的 IR）。顶层 `{ "title": "...", "figures": [...] }`。

每个图必须具有：

- `id`：安全、唯一的小写 ASCII 文件名（例如 `fig-01`）。
- `type`：`flow` / `timeline` / `memory`。
- `question`：读者看完此图要回答的一个问题。
- `caption`：图题，简洁、不能当成实验结论。
- `evidence`：至少一项事实来源，例如 `Paper §3.1, Eq.(4)`、`model.py:120-154`，或者 `教学示意；不对应特定实现`。不得编造引用。

## flow：有向无环结构

```json
{"id":"fig-01","type":"flow","question":"一次解码经过什么？","caption":"示意数据流","evidence":["教学示意"],"nodes":[{"id":"q","label":"Query"},{"id":"attn","label":"Attention"}],"edges":[{"from":"q","to":"attn","label":"Q"}]}
```

- `nodes` 的 `id` 唯一；`edges` 的端点必须存在。仅支持 DAG，若有循环需按步骤展开或换专用绘图器。
- 可选 `kind`：`compute`、`memory`、`comm`、`input`、`output`；用于颜色语义。
- 可选 `layer`：明确各节点所在列（非负整数）；**一旦使用，所有节点都必须声明**，且连线必须指向更高列。复杂布局推荐显式指定。

## timeline：可审计事件

```json
{"id":"fig-02","type":"timeline","question":"哪些阶段重叠执行？","caption":"抽象时间槽演示","evidence":["教学示意；非实测"],"unit":"时间槽（非实测）","lanes":["PP0","PP1"],"events":[{"id":"e0","lane":"PP0","label":"F0","start":0,"duration":1,"kind":"forward"},{"id":"e1","lane":"PP1","label":"F0","start":1,"duration":1,"kind":"forward"}],"dependencies":[{"from":"e0","to":"e1"}]}
```

- 同一 lane 的事件不可重叠；start/duration 使用非负有理数（duration > 0）。
- `dependencies` 校验前驱完成时间不得晚于后继开始时间。SVG 用虚线箭头显示输入中的显式依赖。通信延迟、激活生存期和真实执行顺序仍需依据来源填写。
- 用于精确训练时序时，写出每个 microbatch 的 F/B、P2P、依赖及单卡互斥关系；如果忽略通信，在图题或证据中明确说明。

## memory：状态快照

```json
{"id":"fig-03","type":"memory","question":"Token 到来后保存了什么？","caption":"单层示意","evidence":["教学示意；未按字节缩放"],"steps":[{"name":"t=1","items":[{"key":"kv1","label":"K₁ / V₁"}]},{"name":"t=2","items":[{"key":"kv1","label":"K₁ / V₁"},{"key":"kv2","label":"K₂ / V₂"}]}]}
```

- `steps` 是状态快照，不是数值显存测量；`items` 的 `key` 在不同快照代表同一对象。
- 缓存项可以释放、复用或卸载，不假设数量必然单调增长。
- 若需要显示 block table、页映射、转移字节数或 TP/CP 分布，建议使用外部系统图或定制脚本，不要将本示意 renderer 冒充完全的 PagedAttention 模拟器。

## 文章集成

原始 HTML 的目标位置预留：

```html
<!-- ai-infra-visual:fig-01 -->
```

`--article article.html --article-out article.visual.html` 会将这个标记替换为引用生成 SVG 的 `<figure>` 标签，保留原文其它内容，输出到不同路径。输出的 `.svg` 和文章文件一起移动时，保留相对目录。没有匹配标记则拒绝写新文章。
