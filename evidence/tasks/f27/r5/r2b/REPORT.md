# f27 R5 / R2 功能组 B — 终止 UI + 记录/回传 报告

> 日期：2026-10-25 · Owner：R2-B（唯一 owner：模块12 view + cherry action/main/preload）
> 范围：R5-04 / R5-05 / R5-06 / R5-07 / R5-11 / R5-12
> 边界遵守：**未触碰** HUD / 历史 / Canvas / Label / Card 详情布局（A/C/D 组）；**未改** `public/`；
> **未启动** dev / 核 / 桥；**未改** `current-note.md`。

## 1. 结论摘要

| ID | 状态 | 一句话 |
|---|---|---|
| R5-04 | 已闭合（通道 A） | 终止弹层改沙色/纸色（`G4_TOKENS`），无黑底；确认按钮保留红色。 |
| R5-05 | 已闭合（通道 A） | 默认 `scope='node'`；「含下级」为次选；预览随范围同步。 |
| R5-06 | 已闭合（通道 A） | 理由恰四项；删除「证据不够」；reasonCode 固定映射（契约 4 字面量不变，UI 只暴露 3+null）。 |
| R5-07 | 已闭合（通道 A） | 仅 `running/spawning/settling/blocked` 可终止；其余置灰；无产品测试旁路。 |
| R5-11 | **部分闭合** | note/reasonCode 已接通到父 `task` 结果（M2 既有载体）；父 user 增量 0；幂等重放不重复。**lastTool 未决（闸门包）**。 |
| R5-12 | 已闭合（通道 A） | 回执 portal + 右下紧凑受限面板、沙色、X/Esc/按钮关闭；record 缺失仍 `unknown`。 |

- 通道 A（受控机械测试）全绿；**通道 B（MDLT 真机）本轮未跑**（按任务书：不启动 dev）。
- 未发现终端帧 / relay 新断点；本轮未新增任何父消息、未改消息排序。

## 2. 改动文件

模块12 view（`modules/模块12_集群树可视化/src/view/`）：

| 文件 | 改动 |
|---|---|
| `TerminationModal.tsx` | 沙色 token；四项理由 + 固定映射；默认 node + 按钮顺序；预览/说明随 scope；红色确认；note 仅「其他原因」。 |
| `ReceiptDrawer.tsx` | 重写为 portal 右下紧凑面板；沙色；人类可读理由行；X/Esc/按钮关闭；保留全部 record 字段锚点与 `unknown` 态。 |
| `NodeActionPanel.tsx` | 默认 scope=node；回执/notice 沙色；notice 带理由文案。 |
| `ClusterTreeNode.tsx` | 行视图终止入口按状态置灰（仅 disabled/title/文案，不改布局）。 |
| `NodeDetailCard.tsx` | 卡片终止入口按状态置灰（**仅 disabled/title/文案**，未改布局）。 |
| `ClusterTreeCardModel.ts` | 新增 `TERMINABLE_STATES` / `isTerminableState` / `terminateBlockedReasonOf`。 |

cherry 主进程（终止回传）：

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `TerminalStopContext` / `AbortTerminalProjection` 增可选 `note/tags/reasonCode`；`toAbortTerminal` 透传；`terminateClusterNode` 构造上下文时带上 options。**未新增消息、未调 `/prompt`、未改帧形**。 |

测试（同步修正 + 新增判据）：

| 文件 | 改动 |
|---|---|
| `R2TerminationAtomic.r2.test.tsx` | 默认 node / 四项理由 / 沙色 / R5-07 / 回执 portal + X/Esc + 理由；新增 succeeded 对照节点。 |
| `ClusterTreeActions.f27f.test.tsx` | 默认 scope 期望 subtree → node。 |
| `ClusterTreeArbitration.f27b6.test.tsx` | unknown 非运行态 ⇒ 终止置灰（按 R5-07）。 |
| `R4CardJump.r4.test.tsx` | 卡内终止入口案例改用可终止态（blocked），succeeded 不再被当作可终止。 |
| `EurekaAgentService.m13AbortTerminal.test.ts` | 新增 R5-11：abort body 携带 note/tags/reasonCode + 零 `/prompt`（父 user 增量 0）。 |

变更留痕：`.trae/documents/20261025_模块0_R5终止UI与回传.md`。

## 3. record 字段路径（逐层）

```
[UI] TerminationModal/TerminationPreset
  └─ reasonOfPreset(preset, note)
       • 方向不对            -> reasonCode='direction_drift', note=null
       • 计划/情况有变        -> reasonCode='human_withdrawal', note=null
       • 其他原因            -> reasonCode='human_note',     note=文本(必填,<=120)
       • 不提供理由          -> reasonCode=null,             note=null

[UI action] useClusterTreeActions.terminateNode(id, scope, options)
  options = { reasonCode, note, idempotencyKey }

[preload] window.api.agentSessionStream.clusterTerminateNode
  payload = { sessionId, scope, actorSessionId, idempotencyKey, note, reasonCode }
  （tags 支持但 UI 本轮不产生；通道未改）

[main IPC] sessionStreamIpc 'agent-session-stream:cluster-terminate'
  -> terminateClusterNode(sessionId, scope, actorSessionId, options)

[main record] buildHumanTerminalRecord
  TerminalRecord = { frameId, idempotencyKey, targetSessionId, parentSessionId,
                     scope, affected, actor='human', state='cancelled',
                     cause='human_terminated', requestedAt, confirmedAt,
                     evidence[action_receipt(main), idle_confirm(kernel)],
                     note, tags, reasonCode }            ← 15 字段冻结集

[UI receipt] ClusterTerminateResult.record
  -> ReceiptDrawer：data-terminal-record / data-frame-id / data-receipt-field=*
     + data-receipt-reason（人类可读理由：REASON_LABELS[reasonCode] + note）

[parent projection / M2] TerminalStopContext
  { frameId, actor='human', state='cancelled', cause='human_terminated',
    confirmedAt?, note?, tags?, reasonCode? }
  -> toAbortTerminal -> POST /api/session/<kernelId>/interrupt
     body = { terminal: { frameId,state,cause,actor,confirmedAt,note?,tags?,reasonCode? } }

[kernel] AbortPayload -> buildAbortReason -> CancelReason.Info.terminal
  -> opencode/packages/opencode/src/tool/task.ts
     renderCancelReason / renderTerminal
     -> 父 task 结果文本：note / tags / reasonCode 可见（父 LLM 可见）
```

**载体判定**：`CancelReason.Terminal` 为既有 8 字段载体（`frameId/state/cause/actor/confirmedAt/note?/tags?/reasonCode?`），
故 note/reasonCode **只做接线**，未重开 M13、未扩 public。
M9 `terminalProjection` 保持 7 字段（未被本轮改动；`EurekaAgentService.f27ClusterActions` P1-2 断言仍绿）。

## 4. 测试（通道 A）rc / 计数

> 全部经 Python `subprocess` 调 `node.exe`（`creationflags=0x08000000`，无窗）；单轮 ≤ 300s。
> 日志目录：`test_reports/f27/r5/r2b/logs/`。

| 轮次 | 命令目标 | rc | 计数 | 日志 |
|---|---|---|---|---|
| typecheck web | `tsgo -p tsconfig.web.json` | 0 | — | `typecheck_web_2.log` |
| typecheck node | `tsgo -p tsconfig.node.json` | 0 | — | `typecheck_node_2.log` |
| R2TerminationAtomic | 定向 | 0 | 22 passed | `r2total_3.log` |
| R5bTerminationPortal | 定向 | 0 | 5 passed | `r5bportal_1.log` |
| R2TerminateAction | 定向 | 0 | 11 passed | `r2action_1.log` |
| preloadActorForward | 定向 | 0 | 7 passed | `preload_1.log` |
| EurekaAgentService.f27ClusterActions | 定向 | 0 | 32 passed | `f27cluster_1.log` |
| EurekaAgentService.m13AbortTerminal | 定向（含新 R5-11） | 0 | 4 passed | `m13abort_2.log` |
| subagentTerminal | 定向 | 0 | 18 passed | `subagterm_1.log` |
| subagentTerminal.serialization | 定向 | 0 | 4 passed | `subagterm_ser_1.log` |
| sessionStreamIpc.f27ClusterActions | 回归 | 0 | 12 passed | `ssipc_1.log` |
| 终止/动作/仲裁/卡片回归 | 8 files | 0 | 95 passed | `reg1b.log` |
| 集成/详情/回放回归 | 9 files | 0 | 60 passed | `reg2.log` |
| ClusterTreeActions.f27f | 回归 | 0 | 9 passed | `f27f_1.log` |
| kernel 消费者（bun） | `task.test.ts -t "renders the M13 terminal projection"` | 0 | 1 pass / 33 filtered | 终端输出（无日志文件） |

## 5. 父级回传证据（R5-11）

1. **生产侧**：`EurekaAgentService.m13AbortTerminal.test.ts` 新增用例
   `R5-11 终止上下文带 note/tags/reasonCode ⇒ 父 task 投影随 abort body 下发`：
   - 器械自检：会话中断确实发出（`sessionInterruptBodies.length === 1`）；
   - 判据：`body.terminal` 含 `note='方向不对，先停一下'`、`tags=['drift']`、`reasonCode='direction_drift'`；
   - 红先证：反事实「terminal 仅 5 字段」必抛；
   - **父 user 增量 0**：终止链全部 fetch URL 无 `/prompt`（断言 + 红先证）。
2. **消费侧**：内核 `renderCancelReason` 已有既有用例
   `renders the M13 terminal projection with all eight fields`（本轮实跑 **1 pass**），
   证明 `note/tags/reasonCode` 会出现在父 `task` 结果文本中。
3. **幂等**：`EurekaAgentService.f27ClusterActions` F3-δ（同 `idempotencyKey` 重放）仍绿（32 passed）。
4. **帧形未变**：M9 `terminalProjection` 7 字段断言（P1-2）仍绿；`subagent-terminal` 消费侧 18 passed。

## 6. 未决 / 闸门包

### G-B-1（需人类裁决）：父 task 块「最后工具（lastTool）」

- **定位到的丢失层**：kernel `CancelReason.Terminal`（M13 既有 8 字段）**没有 lastTool 字段**；
  主进程终止时也没有携带子会话最后工具；`subagent-terminal` M9 投影按 M13 固定 7 字段，不含 lastTool。
- **为何本轮不做**：补齐 lastTool 需改 `opencode/packages/schema/src/cancel-reason.ts` 与
  `public/schema/subagent/*`（public 契约）→ 按任务书「涉及 public 契约再返回闸门包」。
- **选项（请裁决）**：
  1. **扩 public 契约**：`CancelReason.Terminal` + `TerminalRecord` 增 `lastTool?: string|null`（走 s0601 + GN-004 + 人类；影响 M13 字段集与 fixtures）。
  2. **仅 UI 可见**：父会话卡片/委派块显示 lastTool（读子会话最后 tool part），父 LLM 的 task 结果不显示（不改 public）。
  3. **本轮不做**：lastTool 只保留在集群树节点卡（R5-10 / D 组），终止回传只保证 note/reasonCode。
- 当前默认状态：**未实现，等待裁决**。

### 其他登记（非阻断）

- **治理子会话首停腿（bridge interrupt）不携带 terminal body**：`interruptGovernanceChildConfirmed`
  走桥 `/api/governance/child/:id/interrupt`（无 body 契约）；task 类子会话走会话流 `/interrupt`
  已携带。治理族子会话没有父 `task` 块（由桥 spawn），故 R5-11 的父 task 可见性不适用；
  若未来要让治理终止也带理由到父级，需另立跨模块契约（不在本轮范围）。
- **卡片 `termination` prop 仍由 Panel 侧未接线**：卡片「人类终止（无理由）」的旧展示属 Card 详情/
  A/C/D 组写面；本轮按边界未改布局与数据供给。终止回执与父 task 块已能显示理由。
- **通道 B（MDLT）未跑**：按任务书不启动 dev；R5-04/05/06/07/12 的视觉/交互最终观感需在通道 B
  与人类活测确认。

## 7. 风险

1. **默认 scope 变更**（subtree → node）是产品语义变化；已按 R5-05 执行并同步旧测试期望。
2. **R5-07 收紧**会让 `requested/unknown/succeeded/failed/cancelled` 节点不可终止；若后续要求
   `requested` 也可取消，需人类追加口径。
3. 回执改为 portal 后，若未来需要与卡片同层级 Esc 阶梯，需确认 portal 的 capture 监听顺序
   （本轮已有 X / Esc / 按钮三路关闭测试）。
4. 主进程 Bundle 不热加载：本轮只改主进程逻辑，活测前需重启 dev（本轮未启）。

## 8. 下一步

1. 人类裁决 **G-B-1（lastTool 载体）**；若选 1，转 s0601 契约变更闸门包。
2. R3 集成：切 dist/alias、全量回归；随后 R4 通道 B（MDLT）验证终止 UI/回执/暗号回传。
3. 若需要治理族终止也回传理由，另立桥/治理契约议题。
