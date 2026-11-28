# ai-infra-read 集成记录（v1.8.0）

- 从上传的原 v1.7 包迁移，改名为 `ai-infra-read`，历史图文示例保持原样。
- 新增 `analysis-only` 文件契约，以便由 `ai-infra-visual` 编排；`full-article` 保留原功能。
- 目录名与 `SKILL.md` frontmatter 名称统一；原压缩包根目录 `ai_infra_read_paper` 不符合其自带校验器的同名要求。
- 旧版原始审查记录如下（仅历史记录，本次结果以总控 `REVIEW.md` 为准）。

---

# v1.7 交付审查

## 本次更新范围

评估对象：在现有 v1.6 Skill 基础上升级，不再重写 `pipeline-schedules-v1.6.html`，仅把它作为历史示例放在 `examples/`。目标是使同一套规则可迁移到 TP、EP、FSDP、PagedAttention、P/D 分离与多机推理，而不是围绕 1F1B 过拟合。

### 与 v1.6 相比的实质变化

1. **写作主流程保留、技术台账强化**：关键结论必须有 source type / locator / assumptions / verification status；明确 API 文档、固定源码与实测不能互相冒名替代。
2. **静态主图与可执行事件分离**：保留“无需切换即可看全局”的主图要求；事件表的 ID、资源互斥、前后依赖可以机检。
3. **指标物理量更严格**：Bubble 的两种分母、激活当量与 bytes、消息次数/字节/关键路径的区别均在参考文件中有复算实例。
4. **多领域迁移**：训练 PP/TP/EP/FSDP/异构混训和推理 KV/PagedAttention/P-D/多节点均给出主图和最小追踪对象，但不强制照抄固定章节。
5. **反例验证**：加入 JSON 时间轴测试与 HTML 静态校验；新增可否证条件，避免自评分代替复现。
6. **克制的文章写作**：双层总—分—总只在作者内部使用；删除元话术、卡片化短总结、重复图注/版本封面说明的规则不变。

## 自动检查（本次交付）

| 检查 | 结果 | 能证明什么 |
|---|---|---|
| `scripts/audit_skill.py` | PASS | Skill 主要元数据、目录同名与相对引用存在 |
| `scripts/check_trace.py examples/small-trace.json` | PASS（8 事件） | 示例显式依赖、时间区间与 GPU 资源互斥 |
| `scripts/test_validators.py` | PASS（7 项断言） | 对负例依赖违例、重叠、重复事件和 HTML 错误能够报告 |
| `scripts/audit_html.py examples/pipeline-schedules-v1.6.html` | PASS（0 结构错误，0 规则提醒） | 静态 HTML 结构、锚点/alt/外链脚本和部分元话术扫描 |
| 外部原始资料 | 原始 Agent Skills、Cursor Skills 和 Megatron 0.18.0 API 已核对 | 格式与列出的接口名有官方出处 |

## 未做的验证与限制

- **没有重新执行 1F1B HTML 的交互浏览器测试**：v1.7 仅修改 Skill 文件结构和离线测试工具，复制的 v1.6 HTML 本身未做内容改动。
- **没有实机 GPU Trace、端到端性能和精度测量**：固定源码调用链也没有在这轮逐分支复核。
- 事件检查器只验证显式依赖，不自动推断所有 Tensor Layout/Gradient 语义；HTML 审计器检查结构和少量语言模式，不能证明图与公式正确。
- Skill 尚未在大量论文上开展盲测；可用性需要用不同主题的样例继续观察。

## 总结判断

可作为正式候选 Skill 进行论文试用。是否达到“95 分以上”不能从 Skill 文本与工具 PASS 推断；应在独立论文样本中分别评估技术准确性、读者逆向复现、来源等级、指标可比性和冗余度，并记录失败案例。
