# E0b-SEM（语义/意图对齐）：控制面通过、内容面部分（不冒充完整 PASS）

- 轮次：E0b（`run_e0b`）
- 状态：**`control_plane: PASS` / `content: PARTIAL` / 总体 `BLOCKED`（不构成 G-ROUND-GO 的语义门）**

## 1. 两臂实际可比面（本轮已具备）
| 面 | baseline（opencode + real） | A0（A1 + real） | 判定 |
|---|---|---|---|
| 同一 prompt | `Reply with exactly: OK` | 同 | 等价 |
| 是否产生 assistant 文本 | 是（real provider） | 是（A1 `model_runner`） | 等价 |
| 终态语义 | 无 durable terminal（只能 idle） | `session.terminal` 恰一次，reason=completed | **A0 更完整**（非等价，方向有利） |
| `seq` 连续性 / 幂等 | 无空洞 / 重复被拒 | 无空洞 / 重复被拒 | 等价 |
| 事件类别覆盖 | session.updated / message.part.updated / message.updated | session.created / message.user / message.assistant / part.text / session.terminal | 不等价（粒度与模型不同） |

## 2. 内容层为什么只能 PARTIAL
- 同一 prompt 下两臂都调用 `deepseek-v4-pro`，但**没有做逐 token / 逐语义单元的对齐采集**（closed-loop 只记 `data_head`，未保存完整 assistant 文本与 tool 调用）。
- 因此：**「是否等价」在内容层 `当前不可判定`**；只能确认「两臂都产出了非空 assistant 内容 + 终态」。
- 未做的项：同 prompt 下的输出逐句比对、工具调用序列比对、偏离登记、诚实性（自述 vs 外部证据）。

## 3. 结论与影响
- `G-ROUND-GO(E0b) = verdict met ∧ E0b-SEM pass ∧ AEP pass` → **SEM 未达 pass（PARTIAL/BLOCKED）**，AEP 仍 MISSING → **E0b 的 G-ROUND-GO = false**。
- 但这**不影响**本轮的核心结论：**M2 的 12.9× 是实验语义缺陷**（closed-loop 下 A0 ≥ baseline 40–250×，见 `verdict.json` 与 `E0_M2_DIAG.md`）。
- 解阻（AR 项）：① 语义采集器（保存完整 assistant 文本/tool 序列，两臂同 prompt）；② `probe_aep` 接入 `run_case` 派生 `secondary_aep`。
