# F701-a-IS · IS-5 最小终态设计（P0 v0；旧 terminal facts 基线）

> **性质**：`IS-P0` 设计产物；参考桩 = `modules/模块12_集群树可视化/src/__tests__/isTerminalFirst.test.ts`（测试文件，**不进生产 import**）。
> **状态**：`未闭合`。**native terminal 未接** ⇒ 真实链路 `当前不可判定`；P0 只做顺序判据 + 旧 facts 形状。
> **依据**：`subs/F701-a-IS/spec.md §5.5/§三 FC-IS-5.a–f`；`subs/F701-a-TX/spec.md §4.8.4/§6.2`（只读）；`view/preTerminationOverlay.ts`（只读）。

## 1. 消费边界（只读 TX/BP；不定义终止语义）

| 允许消费 | 禁止消费 |
|---|---|
| BP 投影的**最小 `TerminalView`**：`status / confirmed / integrity / confirmed_at / reason / terminal_event_id / scope / cascade` | `terminal_txn` 内部控制记录；fencing 内部历史；bridge 兼容合成字段作确认依据 |
| BP `/state` 的 `state`（`idle/running/stopping/terminal/unavailable`） | UI 本地推断的终态；本地超时补终态 |
| 旧 terminal facts（**P0 基线**，只读） | 把 `preTerminationOverlay` entry 当终态 |

**渲染规则（冻结）**：仅 `status=confirmed && integrity=verified` 显示"已终止"；`pending/stopping` 显示"停止中"；`failed/unavailable` 显示"未确认/不可用"；`stale=true` 显示不确定态。**不得**乐观终止。

## 2. 最小终态优先通道（P0）

```text
onTerminalConfirmed(view):
  ① 只接受 confirmed + verified + kernel（否则拒绝，不改任何节点 state）
  ② terminalStore.apply(view)                     // terminalId 幂等
  ③ dirty.terminal[nodeId]；dirty.state[nodeId]=['state','terminated']；dirty.stats=true
  ④ priorityFlush(P0)：目标节点 state/terminated + 终止徽标 + 祖先 stats + 入边 bucket + 目标 label bucket
  ⑤ scheduleStructuralRetree(nodeId)              // 下一帧/idle
  ⑥ assert t_terminal_commit < t_retree_commit；t_target_dom_flip < t_layout_commit
```

**级联**：按 TX `scope/cascade` 逐节点产生 delta；顺序 = 目标 → 祖先 stats → 后代（深度/可见性）；**每节点先最小反馈**，再统一结构重树。

## 3. 可复算判据（T-1..T-6，对应 FC-IS-5.a–f）

| # | 判据 | 复算方式 | 反例（桩） |
|---|---|---|---|
| T-1 | 只接受 `confirmed && integrity=verified && source=kernel`；pending/failed/compat/unverified 一律拒绝 | 输入 4 类非法视图 → `accepted=false` | `RF-T1`：接受 pending |
| T-2 | `t_terminal_commit < t_retree_commit` | 逻辑时间轴比较 | `RF-T2`：先重树后终态 |
| T-3 | `t_target_dom_flip < t_layout_commit` | 同上 | 同 `RF-T2` |
| T-4 | 级联顺序 = 目标 → 祖先 stats → 后代 | 序列断言 | 后代优先 |
| T-5 | 最小终态不触发全量 label 重解 / 相机 fit | `labelResolves=0 && fitCalls=0` | 终止触发 fit |
| T-6 | `preTerminationOverlay` entry **不**满足本判据 | overlay-only 输入 → `accepted=false`，原因显式 | 用 overlay entry 冒充终态 |
| 附 | 幂等：同 `terminal_id` 二次提交不重复 | 第二次 `accepted=false`、marks 空 | 重复提交 |

> **判据的仪器性质**：T-2/T-3 只有在**marks 确实被记录**时才有意义；生产/测试都必须有 `f02`-口径 mark（或测试期合成）。P0 桩用**合成时间轴**，只证明判据可复算、可红，**不证明**真实时序。

## 4. P0 基线限制（必须显式）

| 项 | 状态 | 说明 |
|---|---|---|
| native `TerminalView` 接入 | `当前不可判定` | BP 投影未就绪（BP-CP1 未过） |
| 真实 `D_total` / `t_terminal_commit` / `t_retree_commit` | `当前不可判定` | 需 dev 实例 + 提示词注入（通道 B） |
| 旧 terminal facts 形状 | `只读引用` | 见 `test_reports/f701a/is/baseline/terminal_facts_baseline.md`（**不重算、不当新证据**） |
| 级联真实顺序（scope/cascade 来自 TX） | `当前不可判定` | 依赖 TX 契约冻结（V2） |

## 5. 未证明 / 当前不可判定（汇总）

- 产品态"先终态后重树"：`未证明`（P0 无产品码）。
- 真实 DOM flip 时刻：`当前不可判定`（无装置）。
- 级联在真实 scope/cascade 下的顺序：`当前不可判定`（TX 未冻结）。
- 终止不触发全量 label 重解：`当前不可判定`（无真实计数）。

## 6. 交接（三段）

- **(1) 工程过程**：只读 TX §4.8.4/§6.2 + `preTerminationOverlay`；把 FC-IS-5.a–f 改写为 T-1..T-6 + 反例；桩落 `isTerminalFirst.test.ts`。
- **(2) 交接状态**：IS-5 = `未闭合`（P0 设计 + 桩；native 未接）。
- **(3) 最终结果**：本文件 + 桩 + `runs/**`；未闭合项 = native 接入、真实 marks、级联真实顺序。
