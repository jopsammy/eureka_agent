# F701-a-TX-1 契约草案 · 第二真相审计（对抗审计叶 B · B2 / IA-5 / L-6）

> **范围**：只读 `public/schema/**`、`public/interface_stub/U0_kernel_adapter.pyi`、草案
> `test_reports/f701a/tx/contract/{consumer_matrix.md, alignment_existing_termination_contracts.md, pyi_diff_proposal.md}`。
> **立场**：找漏、找判断错误；不做美化、不改草案、不写 `public/`。
> **边界**：本审计不冻结契约、不宣称 TX-1 / TX / F701-a 闭合。

## 一、`public/schema/**` 中「终止 / 终态 / state」相关契约全景

> 取证：`public/schema/CHANGELOG.md`（2026-11-06 f39 条）+ 逐文件 `$comment`/`description`/`definitions`。
> 「第二真相」判据：**是否可能被某个消费者当作「session 是否已终止」的权威来源**（而非取证/展示/命令回执）。

| # | 对象 / 文件 | 版本 | 语义层级 | 与 TX `TerminalEvent` 能否形成第二真相 | 判据 |
|---|---|---|---|---|---|
| 1 | `TerminalRecord`（`subagent/subagent_cluster_actions.schema.json`） | **2.0.0**（f39 MAJOR） | **产品侧动作收据 / run 级投影**（`actor/frameId/evidence`） | **可能**（若被当核真相） | `confirmedAt` 必须透传核 `confirmed_at`；native 路径禁用 `evidence.kind=idle_confirm`；`affectedRuns`/`affected` 只是投影 |
| 2 | `RootTerminalRecord`（`subagent/root_terminal_record.schema.json`） | **2.0.0**（f39） | 根会话语义的产品记录 | **可能**（同 1） | `actor=guard\|human` 的根终止事务记录；`confirmedAt` 来源同受约束；`evidence` 复用 `TerminalEvidence`（含 `idle_confirm`） |
| 3 | `KernelAbortResponse`（`subagent_cluster_actions` definitions） | 2.0.0 | **核 abort 受理/取消集合响应** | **否**（受理≠终止） | `success/accepted/affectedSessionIds` 是「实际取消的运行中集合」，不是 terminal 事实；不得据 `success=true` 判已终止 |
| 4 | `SubagentState` 状态机（`subagent/subagent_state.schema.json`） | **1.2.0**（f39 MINOR） | **run 级生命周期状态机**（9 态） | **可能**（把 run `cancelled/failed/succeeded` 当 session 终止） | run 终态 ≠ session terminal；新 run = 新 incarnation；`unknown` 可逆 |
| 5 | `NodeActivity`（`subagent_state` definitions） | 1.2.0 | **renderer 派生投影** `running\|waiting_children\|completed\|terminal\|idle\|unknown` | **可能（UI 层，最接近误用）** | **不是** `SubagentState`，也不是 TX 终止；`terminal`/`completed` 不得映射为 TX `TerminalView.confirmed` |
| 6 | `RunIncarnation`（`subagent_state` definitions） | 1.2.0 | run incarnation 只读投影 | 否 | 只读派生；`terminal:boolean` 是「该 incarnation 到终态」，非 session 终止 |
| 7 | **`blackbox/snapshot.schema.json` → `sessionRing.status`** | **1.8.0** | 黑盒**真相感知快照**（观察/诊断） | **可能（漏登记，第二 state 源）** | 8 态 `idle\|opening\|running\|stopping\|succeeded\|failed\|cancelled\|unknown` 与 TX `SessionStateView.state` 词表重叠（idle/running/stopping）；`asOfMs` 采样快照 ≠ durable terminal |
| 8 | **`blackbox/snapshot.schema.json` → `stateTimeline`** | 1.8.0 | 状态转移时间线（`scope ∈ kernel\|coordinator\|lifecycle`） | **可能（第三条 state 线）** | 仅取证/诊断；`to` 值域随 scope；不得导出为产品真相 |
| 9 | **`blackbox/probes.schema.json` + `probes.registry.json`（`T_idle_ms`）** | **1.2.0** | idle/active 判定阈值（10s） | **间接（idle 推断基础设施）** | 正是「由 idle 推断终止」的机械基础；禁止以 IDLE 判 confirmed（与 T-A2/C-1 同源风险） |
| 10 | **`ide_panel/types.schema.json` → `TerminalStreamEvent`**（`frames.schema.json` 通道 `ide-panel:terminal-event`） | types **1.1.0** / frames **1.0.0** | **bash 命令输出流**（stdout/stderr 三态 + `exit_code`） | **否（命名碰撞）** | `exit_code` 是命令退出码，不是 session 终止；`terminal` 一词易误读 |
| 11 | `capability/capability_semantics.schema.json`（`idempotency` 含 `terminal`） | 1.0.0 | 能力幂等语义分类 | 否（跨域词碰撞） | 与终止无关 |
| 12 | `undo/undo_intent.schema.json`（`kind` 含 `terminal`） | 1.0.0 | 撤销意图类型 | 否（跨域词碰撞） | 与终止无关 |
| 13 | `subagent/subagent_tree.schema.json` | 1.0.0 | 集群树结构 | 否 | 未发现 terminal/state 字段（grep 无命中） |
| 14 | `subagent/subagent_signal.schema.json` | 1.0.0 | 子会话信号 | 否 | 未发现 terminal/state 字段（grep 无命中） |

**结论（对象级）**：TX 本身**不新增**第二终止源——`TerminalEvent` 仍是唯一核真相，其余均为产品记录/投影/回执/观察。
但既有公共面里存在**三处未被草案登记的第二真相风险面**：`blackbox` 的 state 快照与 idle 阈值、`NodeActivity` 的 `terminal/completed` 标签。

## 二、对 `consumer_matrix.md` / `alignment_existing_termination_contracts.md` 的漏项与判断错误

### 2.1 漏登记（草案未覆盖的既有契约）

| ID | 漏项 | 事实 | 为什么必须登记 | 严重度 |
|---|---|---|---|---|
| **M1** | `blackbox/snapshot.sessionRing.status`（8 态）+ `stateTimeline`（kernel/coordinator/lifecycle） | 含 `idle/running/stopping/cancelled`，与 TX `SessionStateView.state` 词表重叠；`asOfMs` 为采样时刻 | 若 BP/IS 或黑盒面板把 `status=stopping/idle` 当 session 终止态，即与 TX `/state` 形成第二 state 源；导出包（`sessionRing`）还会被 F34/INT 读取 | **SOFT**（观察面，但必须显式禁止作产品真相） |
| **M2** | `blackbox` 的 `T_idle_ms`（probes 1.2.0，10s）与 ACTIVE/IDLE 判定 | 机械化的「空闲即结束」推断基础 | C-1 只登记了 `TerminalRecord.evidence.kind=idle_confirm`，未登记**产生 idle 结论的阈值装置**；native 路径若用黑盒 IDLE 反填，等价于 `idle_confirm` 复辟 | **SOFT** |
| **M3** | `subagent_state.NodeActivity` 的 `terminal` / `completed` / `idle` | renderer 派生节点活动投影 | alignment 表只写了 `subagent_state` 1.2.0 有 `nodeActivity`，**未指出 `terminal` 标签是 UI 可见的「已终止」语言**；run 终态（failed/cancelled）≠ session TX terminal confirmed | **SOFT**（L-2 乐观终止的现成入口） |
| **M4** | `ide_panel` `TerminalStreamEvent` / `ide-panel:terminal-event` | bash 命令输出流 + `exit_code` | 纯命名碰撞，但「terminal-event」通道名易被误读为终止事件 | **INFO** |
| **M5** | `root_terminal_record.evidence` 复用 `TerminalEvidence`（含 `idle_confirm`） | root 记录与 cluster 记录共用同一 evidence 定义 | C-1 只泛写「f39 允许 idle_confirm」，未点名 **root** 也可带；root 是全局停止路径，误用影响更大 | **INFO**（建议逐条点名） |

### 2.2 判断错误 / 不成立的公式

#### M6 · `KernelAbortResponse.affectedSessionIds` ↔ `scope_snapshot.resolved_targets` 对账公式**不成立**（SOFT，会同时产生假红与漏检）

草案 C-4 给出：
> `cancelled ⊆ resolved_targets`；`cancelled ∩ ¬resolved_targets ≠ ∅` ⇒ 越界 FAIL；`resolved \ cancelled` 须在 `cascade_report` 归因。

按既有契约语义，该公式有三处缺陷：

1. **迟到后代是合法扩张，不是越界**。`subtree` 在 accepted 后新出现的后代按 `inherit_and_block_parent_confirm` 会被级联取消（TX §5.2），它们**不在** accepted 时快照的 `resolved_targets` 内。
   ⇒ `cancelled ∩ ¬resolved_targets ≠ ∅` 会**误判越界**。必须把 `cascade_report.late_targets`（或新增 `late_targets` 快照）从越界集合中扣除。
2. **`resolved \ cancelled` 非空是常态，不是异常**。`affectedSessionIds` = **实际取消的运行中集合**（目标空闲时连目标自己都不在内）；
   `resolved_targets` = **意图快照**（含已 idle/已 terminal 的成员）。
   ⇒ 要求「`resolved \ cancelled` 全部在 `cascade_report` 归因」会在任何含空闲成员的 scope 上**假红**。
   正确判据需要区分「accept 时仍在运行的子集」`R_running`（当前 `scope_snapshot` **没有**这个字段）。
3. **id 空间未钉**。`affectedSessionIds` 是核 `ses_*`；`TerminalRecord.affected[]` 是 cherry `session_*`；TX 示例的 `resolved_targets` 用 `ses_*`。
   ⇒ 三者对账必须先做 id 归一，否则必然假红/假绿。

**建议修正公式**（`R`=resolved_targets、`K`=affectedSessionIds、`L`=late_targets、`R_running`=accept 时仍在运行的 R 子集；全部归一到 `ses_*`）：

```text
越界 FAIL   ⇔ K \ (R ∪ L) ≠ ∅
漏停 FAIL   ⇔ R_running \ K 中存在未在 cascade_report.failed/missing 归因的 id
非异常      ⇔ R \ K 与 K \ R 中属于 L / 已 idle-terminal 的部分
前置        ⇔ scope_snapshot 增补 R_running 与 late_targets（或从 cascade_report 稳定派生），否则该对账为 UNDECIDABLE
```

> **判定**：C-4 的「方向」正确（区分意图集与取消集），但**公式本身不成立**；当前写法会把正常的迟到后代/空闲成员判成越界，属于**假红**风险，而不是「允许未确认当确认」。故 SOFT，但必须在 V2/V3 前修。

#### 2.3 `idle_confirm` 冲突：**已登记**（C-1），但登记不完整

- `TerminalRecord.evidence.kind = idle_confirm` 与 TX「不得由 idle 推断」的冲突：**已登记 C-1**，并给出 native 路径禁用、compat-only 保留 + `source=bridge_compat` + `confirmed=false` 的建议。✔
- 不完整处：① 未点名 `RootTerminalRecord`（复用同一 `TerminalEvidence`）也可带 `idle_confirm`（M5）；
  ② 未登记 `blackbox` 的 idle 阈值装置（M2）——它是 idle 结论的上游生产者。

## 三、`U0_kernel_adapter.pyi`（@version 2.0.0）与 `pyi_diff_proposal.md`

### 3.1 是否「其实改了既有签名 / 新函数与既有语义冲突」

- **既有签名零改动：属实**。`interrupt_session(session_id: str) -> None` 保持原签名（pyi L273-283）；新增 `request_termination` / `fetch_session_state` / `fetch_terminal` / `replay_session_events` 与 7 个新类型在现 pyi 中**均不存在**（无同名冲突）。⇒ MINOR（2.0.0→2.1.0）的版本判定**成立**。
- **但存在 3 处「新函数语义与文档/消费者预期冲突」**：

| ID | 问题 | 事实 | 风险 | 建议 |
|---|---|---|---|---|
| **M7a** | `interrupt_session` 的 docstring 补充**不足以**避免「受理当终止」 | 返回 `None`，无法区分「真的中断了运行中会话」「空闲 no-op」「核返回成功但未终止」 | 调用方仍可把 `None`（无异常）当终止；docstring 不是机判信号 | V2 二选一：① 不改签名但明确「None 仅表示 HTTP 成功，终止须 `fetch_session_state().terminal.confirmed`」并在所有调用点加断言；② 新增返回 receipt 的函数（见 D2），旧函数标 compatibility-only |
| **M7b** | `fetch_terminal` 语义自相矛盾 | 返回 `Optional[dict]`；docstring：「无终止返回 None；**未确认返回 status=pending 的视图**」 | `pending` 视图是**非空 dict（truthy）**；调用方 `if fetch_terminal(sid): ...` 会把 pending 当已终止 | 改为「仅 confirmed 返回视图，否则 None」，或返回强类型 `TerminalView` 并强制 `status/confirmed` 判据；函数名与返回语义必须一致 |
| **M7c** | `request_termination` 文档与类型不一致 | docstring：「本函数**不**返回『已终止』」；但 `TerminationResult.state` 允许 `confirmed`（`TX_IDEMPOTENT_REPLAY` / `TX_CONFLICT_TERMINAL_CONFIRMED` 合法返回既有 confirmed 状态） | 调用方可能因此忽略合法的 confirmed 回放，或反过来把任意 `state` 当受理 | 文档改为「`TX_ACCEPTED` 不返回已终止；replay/conflict 可返回既有 confirmed 终态（只读）」；并在结果类型上标注 `state=confirmed` 仅允许这两类 code |
| **M7d** | `replay_session_events` 返回类型过窄 | 声明 `-> list[SessionTerminalEvent]`，而 `SessionTerminalEvent.type` 被约束为 `Literal["session.terminal"]`；方法名/doc 却是「按 `after_seq` 排他重放事件」 | TX §6.1 让 BP 消费 `replay.after_seq` 重建事件流；若只返回 terminal 事件，BP 会缺 message/part/tool/stop_ack 事件 | 改名 `replay_terminal_events`，或把返回类型改为泛化 `Event` 并单独提供 terminal 子集；两者语义必须写清 |
| **M7e** | 类型投影弱 | `SessionStateView.terminal: Required[dict]`（D3 暂缓）；`SessionTerminalEvent` 与 schema 标题 `TerminalEvent` 不同名；导入行未含 `Required/NotRequired`（PEP 655） | 消费者无字段级类型检查；跨文件命名漂移 | V2 落实 D3（定义 `TerminalView` 强类型）；统一命名；补 `from typing import Required, NotRequired` |

> 说明：M7a–M7d 都**不是**「改了既有签名」，而是「新增函数/文档与消费者语义之间存在误读入口」。按 prompt 的判据，属于 **SOFT**（可绕过但需调用方配合）；M7e 为 INFO。

## 四、结论

1. **是否发现漏登记项：是。** M1（blackbox state 快照/时间线）、M2（blackbox idle 阈值）、M3（NodeActivity `terminal` 标签）为**实质性漏项**；M4/M5 为完整性漏项。
2. **C-4 对账公式不成立**（M6）：缺 `late_targets` 与 `R_running` 两个维度、未钉 id 空间 → 假红风险；应改为 §2.2 的修正公式，并在 `scope_snapshot` 补维度，否则该对账只能判 `UNDECIDABLE`。
3. **`idle_confirm` 冲突已登记（C-1）**，但未覆盖 root 记录与 blackbox idle 阈值。
4. **pyi diff 无既有签名改动，MINOR 判定成立**；但 4 处新函数/文档语义陷阱（M7a–M7d）需在 V2 前收紧，否则「受理/ pending / 只重放 terminal」都可能被误读。
5. 既有 public 契约**没有**被 TX 取代或改写；问题在**旁路面**（blackbox / NodeActivity / pyi 文档），不是 TX 自身新增第二源。
6. **本审计不冻结契约、不宣称 TX-1 / TX / F701-a 闭合。**
