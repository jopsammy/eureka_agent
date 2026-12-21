# G2「终止/守卫」组级交付报告（W1-β / R2）

> 组 lead：G2（子代理承载）；日期：2026-10-24。
> 性质：**R2 组级交付报告**。本文件**不宣称 W1-β 闭合**，也不宣称 G2 闭合——R2 代码/单测/证据已交付，待主线程 GN-004 + 人类门。
> 组级契约：`test_reports/f27/r2r3/GROUP_CONTRACT.md`（叶共享冻结）。
> 写面遵守：**未写 `public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`、`clusterTree.ts`、`subagentState.ts`**；未重启共享核/桥/dev；未跑 MDLT/CDP/真机。

---

## 0. 三段交接

### (1) 工程过程（按序）
1. 组 lead 读 M13 契约、R0_RED、R2R3 批文、V10.3 冻结件、生产现状；建立证据域 `test_reports/f27/r2r3/g2/` 与**改前快照**（35 文件，4 个新文件记为 NEW）→ `snapshots/pre/g2/MANIFEST.json`。
2. 冻结组级契约 `GROUP_CONTRACT.md`（record 15 字段/actor-state-cause/evidence/接口/测试纪律）。
3. **R2-1 原子终止帧**（先做）：hook 单步 `terminateNode(id,scope,options?)`；主进程单事务 record；停止链上下文；IPC/preload；f34 `CANCEL_SOURCES=human` + record 透传；转绿 M13 红基线；续接补主进程 options 防守。
4. **R2-2 ∥ R2-4**：R2-2 契约测试（1.1.0 record/证据/联动/投影）；R2-4 f34 final 部分（action server options、record 投影、fallback gate、root synthetic 标记、T2/T3 证据域）。
5. **R2-3 终止 UI**：`TerminationModal` / `ReceiptDrawer`；`NodeActionPanel` 自含控制器；Canvas/Node 删除两步 `sendParentMessage` 与父留言输入；`R2TerminationAtomic` 18 案；`ClusterTreeActions.f27f` 重写；`typecheck:web` 清零。
6. 组 lead **合并批复跑**（独立于叶自报）：browser / main / Python f34 / typecheck 全绿；旁支回归确认仅 R0RedF2 的 5 条 **R4 归属预期红**。

### (2) 交接状态（三值）
| 项 | 状态 |
|---|---|
| R2-1 原子终止帧（hook/main/IPC/preload/f34 最小） | **已闭合（本组范围）** |
| R2-2 record/证据契约测试 | **已闭合（本组范围）** |
| R2-3 终止 UI + 回执 + 零父消息 | **已闭合（本组范围）** |
| R2-4 f34 final（代码+单测+证据） | **已闭合（代码/单测范围）** |
| GN-004 P1-1（H1=A 落 M10 协调器） | **已闭合（代码/单测范围）** |
| GN-004 P1-2（M9 生产路径/语义） | **已闭合（测试覆盖）** |
| GN-004 P1-4（affected 收口） | **已闭合（代码/单测范围）** |
| GN-004 P1-3（残余台账） | **已在 §7 补齐；批档承接归主线程** |
| 合并批复跑（browser/main/Python/typecheck） | **已闭合（首轮 + P1 后二轮）** |
| 内核 M2/M3（CancelReason.terminal / task.ts 后台） | **当前不可判定**（infra train；未改 `opencode/**`） |
| 真机 / MDLT / CDP / 共享面窗口 | **当前不可判定**（R5；本批禁跑） |
| archive-level readOnly（归档只读） | **当前不可判定**（R3/R4 集成；UI 以 `node.terminated` 作代理） |
| W1-β / G2 整体 | **未闭合** |

### (3) 最终结果（产出物）
- 生产：`useClusterTreeActions.ts`、`EurekaAgentService.ts`（终止段）、`sessionStreamIpc.ts`、`preload/index.ts`、`f34_eureka_guard.py`、`f34_hang_guard.py`、`F34EMainActionServer.ts`、`ClusterTreeNode.tsx`、`ClusterTreeCard.tsx`、`ClusterTreeCanvas.tsx`、`ClusterTreeIso.tsx`（1 行索引）、新 `TerminationModal.tsx`、新 `ReceiptDrawer.tsx`。
- 测试：新增 `R2TerminateAction.r2`、`R2TerminationAtomic.r2`；重基/重写 `R0M13TerminateRecord.r0m13`、`R0RedH2Terminate.r0red`、`useClusterTreeActions.test`、`ClusterTreeActions.f27f`；扩 `clusterActionsContract`、`sessionStreamIpc.f27ClusterActions`、`EurekaAgentService.f27ClusterActions`、`F34EMainActionServer.test`、`test_f34_eureka_guard.py`、`test_f34_hang_guard_logic.py`。
- 证据：`wp-1/` ~ `wp-4/` REPORT + logs；`test_reports/f34/r2r4/**`（T2/T3 + 静态复算）；本文件 + 合并批日志 `g2/logs/`。

---

## 1. 子任务台账（task_id 逐字）

| WP | 内容 | subagent_type | actual agent id（逐字） | 第二落点 | 状态 |
|---|---|---|---|---|---|
| R2-1 | 原子终止帧（hook/main/IPC/preload/f34 最小） | `general` | `ses_e9667312cffe1C7RXuROp74855` | `wp-1/REPORT.md` | 已交付（含续接小修） |
| R2-2 | record/证据契约测试 | `general` | `ses_e964bdbd5ffeh5lJptoTO8TBsf` | `wp-2/REPORT.md` | 已交付（含 TS6133 续接修复） |
| R2-3 | 终止 UI / 回执 / 零父消息 | `general` | `ses_e963f4167ffegOMhSWD8oaNLiN` | `wp-3/REPORT.md` | 已交付 |
| R2-4 | f34 final（部分） | `general` | `ses_e964bb49bffe2ednpKTQLwifYw` | `wp-4/REPORT.md` | 已交付 |
| P1 回修 | GN-004 P1-1/P1-2/P1-4 | `general` | `ses_e95f81f8dffe8SJAHkoEG4Pn9P` | `wp-p1/REPORT.md` | 已交付（组 lead 复跑绿） |

> 续接均使用上述同一 `task_id`（R2-1 一次、R2-2 一次），未新建叶；P1 回修为新拉起叶（同组 lead）。

---

## 2. 组级契约（已落地）

- **一次 terminate = 一条 `TerminalRecord`**（15 顶层字段，`note/tags/reasonCode` 键恒存在）；载体 `ClusterTerminateResult.record`；无 `frame`/`receipt` 双对象。
- `actor=human ⇒ cancelled + human_terminated`；`state=failed` 仅 guard/system；subagent 仅 `cancelled+arbitrated`。
- `evidence ≥2` 且运行期**≥2 个不同 source**（`main` + `kernel`）；`reasonCode` = 4 字面量 + null；`note ≤120`。
- **父线程零 user message**：动作面只有 `terminateNode`；无 `/prompt` / `sendParentMessage` / `delivery=steer`；父信号只走结构化投影（M2/M3 待内核）。
- `record` 缺失 ⇒ UI `unknown`，不伪造已终止、不回退 `failed(human_aborted)`、不发父消息。
- legacy `ClusterParentMessageRequest/Result` 在 public 1.1.0 保留；f27 新动作面/UI **不再使用**。

---

## 3. 每叶改动与证据（file:line）

### 3.1 R2-1 原子终止帧
- hook `useClusterTreeActions.ts:44-122`（M13 类型 / options / result.record / 单键动作面）；`:158-192` 固定 4 实参 + record 驱动 `driveTo`；`:194` 返回 `{terminateNode}`。
- main `EurekaAgentService.ts:4709-4765`（TerminalRecord/M9 投影/停止上下文）；`:4787/4810/4858`（frame `terminalProjection` add-only）；`:4898-5028`（stop 链上下文；无上下文逐字不变）；`:5055-5070`（result.record/options）；`:5085-5231`（幂等 256 FIFO / affected / evidence 双源 / record 构造 / options fail-loud 防守）；`:5234-5313`（`terminateClusterNode`：succeeded-unknown 无 record / 无 parent 无 record / failed→cancelled+record）；`:5483-5618`（cascade 上下文）。
- IPC/preload `sessionStreamIpc.ts:275-309`、`preload/index.ts:794-817`（可选键透传；3 实参旧载荷恰 3 键）。
- f34 `f34_hang_guard.py:94`（`human`）；`f34_eureka_guard.py`（record add-only 透传）。
- RED/GREEN：M13 红基线改前红 → 4 hook 文件 **47 passed**；main **25 passed**；stop 链回归 **19 passed**；typecheck:node rc0；options 防守 RED 5 failed → GREEN 25 passed。日志 `wp-1/logs/`。

### 3.2 R2-2 record/证据契约
- `clusterActionsContract.test.ts:26-33/288-297/…`（83 案）；`sessionStreamIpc.f27ClusterActions.test.ts:150-286`（12 案）。
- 覆盖：15 字段正例；12 必填逐一缺失；actor/state/cause 联动；evidence<2 / 元素缺键 / 同源（运行期助手）；reasonCode 值域；record 字段扩张拒绝；请求/结果可选字段；M4/M9/M10 同 frameId；scope/affected 运行期；record 缺失→`unknown`（测试侧投影）；parentProjection 常量只作断言。
- 旧 12 案逐字保留；GREEN **95/95**；typecheck:node rc0（TS6133 已续接修复）。日志 `wp-2/logs/`。

### 3.3 R2-3 终止 UI
- 新 `TerminationModal.tsx`（3 预设 + 自定义 + 无理由；`data-terminate-*`；后果预览；无二次确认；`maxLength=120`）；新 `ReceiptDrawer.tsx`（`data-receipt*` / `data-record-absent-unknown`）。
- `ClusterTreeCard.tsx:34-224`（`NodeActionPanel` 自含控制器；稳定 `term:<id>:<requestId>` 幂等键；record/unknown 分流）；`ClusterTreeCanvas.tsx`（删除两步调用，传 descendantCount）；`ClusterTreeNode.tsx`（fallback 复用控制器，删除重复 ConfirmBar/父留言输入）；`ClusterTreeIso.tsx:44`（VM 索引 1 行）。
- 测试：`R2TerminationAtomic.r2` **18 passed**；`ClusterTreeActions.f27f` **9 passed**；6 文件 46 passed / 5 预期红（R0RedF2，R4 归属）；旁支 24 passed；`typecheck:web` **0 error**。日志 `wp-3/logs/`。

### 3.4 R2-4 f34 final（部分）
- `F34EMainActionServer.ts:166-258/347`（options 解析/透传/record 回传）；`f34_eureka_guard.py:718/732/778/898/1041/1070/1116`（terminal 投影、cancelReason、record 存在跳过父 prompt fallback、无 record 标 `recordAbsent/parentState=unknown`、root synthetic 标记）。
- 证据域：`test_reports/f34/r2r4/{T2_STREAM_EVIDENCE.md,T3_TERMINAL_PROJECTION.md,STATIC_CHECK.json,verify_r2r4_static.py}`。
- 测试：main action **18 passed**；f34 eureka **23 passed**；hang logic+integration **37 passed**；定向 **4 passed**；typecheck:node 本叶文件 0 error。日志 `wp-4/logs/`。
- **显式不可判定**：内核 M2/M3、真机 stream/terminate、共享面窗口。

---

## 4. 合并批复跑（组 lead 独立执行，非叶自报）

| 批次 | 命令（project） | rc | 结果 | 日志 |
|---|---|---|---|---|
| browser 合并 | `renderer-browser`：`R0RedH2Terminate` + `R2TerminateAction` + `R2TerminationAtomic` + `ClusterTreeActions.f27f` + `ClusterTreePanel.f27b1` | **0** | **5 files / 59 passed**（3.5s） | `g2/logs/browser_merged.log` |
| main 合并 | `main`：`clusterActionsContract` + `sessionStreamIpc.f27ClusterActions` + `F34EMainActionServer` + `EurekaAgentService.f27ClusterActions` + `terminalFrame` + `e1e2` + `preloadActorForward` | **0** | **7 files / 164 passed**（4.9s） | `g2/logs/main_merged.log` |
| Python f34 | `test_f34_eureka_guard` / `test_f34_hang_guard_logic` / `test_f34_hang_guard_integration` | **0** | **23 + 29 + 8 = 60 passed**（37.3 + 1.2 + 9.6s） | `g2/logs/test_f34_*.log` |
| L0 静态 | `typecheck:web` / `typecheck:node`（tsgo） | **0 / 0** | 0 error | `g2/logs/typecheck_{web,node}.log` |
| 旁支回归（首轮） | `ClusterTreeArbitration.f27b6` + `ClusterTreePanelF6.f27f6` + `ClusterTreeTrigger` + `R0RedF2ClickV103` | 1 | **20 passed / 5 failed**：5 条均为 `R0RED-C6-01/02`、`R0RED-C2-01/02/03` **R0-2 已登记预期红（R4 视觉/点击）**；`R0RED-C2-04` 已转绿 | `g2/logs/browser_extra_regression.log` |
| 旁支回归（P1 后复跑） | 同上 4 文件 | **0** | **26 passed**：5 条 R0RedF2 基线已转绿；**归因 = 并行 R4 组件改动（`ClusterTree{Card,Canvas,Iso}.tsx` mtime 02:35-02:37），非 G2 本批交付** | `g2/logs/p1_browser_extra_regression.log` |

> 单次均 <300s；无超时；无可见窗（`creationflags=0x08000000`）。

### 4.1 GN-004 P1 回修后的合并批复跑（2026-10-24 第二批）

| 批次 | 命令（project） | rc | 结果 | 日志 |
|---|---|---|---|---|
| browser 合并 | `renderer-browser`：原 5 文件 + `DelegationAbortBadge` | **0** | **6 files / 77 passed**（5.2s） | `g2/logs/p1_browser_merged.log` |
| main 合并 | `main`：原 7 文件 + `ChildSessionCoordinator` + `subagentState.main` | **0** | **9 files / 194 passed**（5.5s） | `g2/logs/p1_main_merged.log` |
| Python f34 | 同三文件 | **0** | **23 + 29 + 8 = 60 passed**（37.1 + 0.4 + 9.0s） | `g2/logs/p1_test_f34_*.log` |
| L0 静态 | `typecheck:web` / `typecheck:node` | **0 / 0** | 0 error | `g2/logs/p1_typecheck_{web,node}.log` |

> P1 叶自查：RED `5 failed / 50 passed`（main）+ `1 failed / 16 passed`（browser），全 `AssertionError`；GREEN / 回归日志见 `wp-p1/logs/`。组 lead 以上表为独立复跑口径。

---

## 5. 反向锁：旧期望逐字引文（未静默削弱/删除）

### 5.1 `R0RedH2Terminate.r0red.test.tsx`（旧 C2/C3 口径）
```ts
const TERMINATION = {
  note: '方向不对了',
  tags: ['direction_drift', 'human_stop'],
  reason_code: 'direction_drift',
  reason_text: '方向不对了'
}
expect(payload).toMatchObject({
  atomic: true,
  note: '方向不对了',
  tags: ['direction_drift', 'human_stop'],
  reason_code: 'direction_drift'
})
expect(typeof payload?.frameId, '同一帧 frameId 必填').toBe('string')
expect(typeof payload?.transactionId, '同一事务 transactionId 必填').toBe('string')

function assertFullReceipt(receipt) {
  expect(typeof receipt?.receiptId).toBe('string')
  expect(typeof receipt?.idempotency_key, '回执幂等键必填（CORE-C3）').toBe('string')
  expect(receipt?.delivery).toBe('tool_result')
  expect(receipt?.user_messages_added, '父会话 user message 增量必须 0（R-03）').toBe(0)
  expect(receipt?.parent_interrupted, '父回合不得被打断').toBe(false)
  expect(receipt?.promptCalls, '终止链 /prompt 调用必须 0（R-02）').toBe(0)
  expect(receipt?.parent_user_msg_diff, '父 user message id 差必须 0').toBe(0)
  expect(receipt?.parent_turn_state).toBe('continued')
  expect(receipt?.terminal_irreversible).toBe(true)
}
```
> M13 处置：`frame/receipt` 并列对象、`reason_code/reason_text`、`atomic/transactionId`、投影常量**退役**（`contract.md` §2.2.3 / §2.3.3）；重基为 record 15 字段 + 投影常量**负例**。

### 5.2 `useClusterTreeActions.test.tsx`（旧二步口径）
```ts
it('二态①（空留言）：终止成功 + sendParentMessage 空 text ⇒ {delivered:false,reason:empty} 且零 IPC', ...)
it('二态②（有留言）：IPC 载荷 = {parentSessionId, text, actorSessionId}（父会话收条由主进程投递承载）', ...)
it('A+C：主进程终止失败收据 → registry 纠正为 failed（非显示层覆盖）', ...)
mocks.clusterTerminateNode.mockReset().mockResolvedValue({ ok: true, state: 'failed', reason: 'human_aborted' })
```

### 5.3 `ClusterTreeActions.f27f.test.tsx`（旧两步 UI）
```ts
sendParentMessage: vi.fn().mockResolvedValue({ delivered: true })
expect(actions.sendParentMessage, '空留言 = 无投递（I6）').not.toHaveBeenCalled()
fireEvent.change(q('[data-cluster-message-input]') as HTMLElement, { target: { value: '下游已停止，供参考' } })
expect(actions.sendParentMessage).toHaveBeenCalledWith('root', '下游已停止，供参考')
expect(actions.terminateNode.mock.invocationCallOrder[0]).toBeLessThan(
  actions.sendParentMessage.mock.invocationCallOrder[0]
)
actions.sendParentMessage.mockRejectedValueOnce(new Error('bridge down'))
expect(actions.sendParentMessage).toHaveBeenCalledTimes(1)
```
> 退役依据：M13 §2.2.3（`sendParentMessage` 退役、终止路径禁止）+ H2=E + `R-M13-01/08`；旧两步判据不可能保留为绿。保留类旧判据（非根入口/根无入口/已终止禁用/不 emit NAVIGATE）重写后仍逐字成立。

### 5.4 `EurekaAgentService.f27ClusterActions.test.ts`（旧人类终止）
```ts
expect(r).toMatchObject({ ok: true, state: 'failed', reason: 'human_aborted', scope: 'node' })   // F3-α
expect(r).toMatchObject({ ok: true, state: 'failed', scope: 'subtree' })                          // F3-β
```
> M13 处置：F3-α → `cancelled` + 15 字段 record + evidence ≥2 异源 + `affected=[]`；F3-β → `affected=['d2']`；legacy 留言用例原样保留。

### 5.5 `R0M13TerminateRecord.r0m13.test.tsx`（默认 IPC mock）
```ts
ipc.clusterTerminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'subtree' })
```
> 重基为 `COMPLIANT_RESULT`（含合规 record）：mock 模拟 R2-1 后主进程契约；**断言函数未削弱**。

---

## 6. Lead 裁决与口径登记
1. `typecheck:web` 的 3 处 R2-1 中间态（Canvas/Node/R0RedF2 mock）→ 接受为 R2-3 前置；R2-3 已清零（0 error）。
2. `F34EMainActionServer` options 透传 → 归 R2-4；已完成（18 案）。
3. `subtree` 无后代时 `affected=[]`：按 schema（`affected` 无 minItems）+ M13 A6「实际后代」解释为合法；与 §2.2.1 语义列「subtree 必填非空」措辞存在张力 → **登记待 GN-004/主线程裁定**（不阻塞本批）。
4. `record` 缺失且无 parent ⇒ `ok:true,state:'cancelled'` 但无 record：R2-3 **以 record 缺失优先判 `unknown`**，不伪造已终止。
5. f34 fallback：**有 record ⇒ 跳过父 prompt fallback**（结构化投影已具备）；无 record ⇒ 保留并显式 `recordAbsent/parentState=unknown`；退役条件 = `M2/M3_landed`。
6. `registerClusterVm`（WeakMap VM 索引）为 R4-0 拆分后的过渡机制（fallback 行视图拿不到 vm；本批写面不含 `ClusterTreeArchive.tsx`）；仅只读登记、无状态语义；**R4 重构时应改为显式 prop**。
7. `无 actions ⇒ 入口不渲染`（既有 `canAct` 语义）与 `disabled` 等价（不可终止）；接受。
8. R0RedF2 的 5 条失败 = R0-2 已登记预期红（C6 点击语义 / C2 视觉语法），归 R4，**不计入 G2 产品红**。
9. **P1 回修（2026-10-24）**：接受 `src/main/services/blackbox/index.ts:166` 的**一行类型窄化** `as SessionStatus`（写面外、仅编译期；运行时保留 `'cancelled'` 原值，不伪装 failed）。理由：`ChildLifecycle` 新增 `cancelled` 后模块 10 `SessionStatus` 未扩；正确终态是模块 10 宽化 `SessionStatus`（s0601），本批不越界改模块 10 契约。已在 `wp-p1/REPORT.md §6-1` 登记。
10. **P1 回修**：`MessageBlockStatus` 枚举**未扩**；`delegationAbort` 以受控 cast 写入 `'cancelled'`（统一状态机已识别该字面，块层 `coerceLegacyState` 接受）。枚举扩展归 R4。
11. **P1-4 `affected` 规则**：`scope=node ⇒ []`；subtree = 停止前登记的 `{cherryId,kernelSessionId}` 对，停止后按 `report.outcomes` 过滤，仅保留 `cancelled/failed/succeeded` 的已确证项；`idle/completed` 未进 busy 面 ⇒ 不计；kernel-only / 未确证 ⇒ 排除 + 日志。**succeeded（自然完成竞态）按「被投影」计入**；若后续裁决要求严格「被终止」语义，只需从 `AFFECTED_OUTCOME_STATES` 去掉 `succeeded`（单点）。

---

## 7. 残余 / 当前不可判定（显式，不沉默）
| # | 项 | 状态 | 归属 / 说明 |
|---|---|---|---|
| 1 | 内核 M2：`CancelReason.terminal` + `source=human` | **当前不可判定** | infra train；未改 `opencode/**` |
| 2 | 内核 M3：`task.ts` 后台 `cancelled` + `taskResult:true` + `frameId` | **当前不可判定** | infra train |
| 3 | 真机 / MDLT / CDP / 共享核桥窗口 | **当前不可判定** | R5；本批禁跑 |
| 4 | archive-level readOnly | **当前不可判定** | R3/R4；UI 以 `node.terminated` 作代理 |
| 5 | f34 `parent_notification_fallback` 退役 | 条件未满足 | 保留；`M2/M3_landed` 后退役 |
| 6 | `affected` 不含 kernel-only（未登记）后代 | **已收口（排除 + 留痕）** | P1-4：kernel-only 不进 affected，`logger.info('affected excludes kernel-only descendants')`；未确证项同样排除并日志 |
| 7 | 幂等表为进程内（256 FIFO） | 设计边界 | 重启后不跨进程去重；跨进程幂等需后续持久化 |
| 8 | `SUBAGENT_TERMINAL_REASONS` 常量保留 `human_aborted` | **仅历史读取** | **P1-1 后**：集群树人类 terminate 经协调器写 `cancelled + human_terminated`（M10 已一致）；常量本身未收缩，`human_aborted` 仍可被 global stop 路径产生（见 #11），不得读作「本批已全局统一」 |
| 9 | `subtree` 空 affected 措辞张力 | **行为已按 A6 收口；契约正本待 s0601** | §6-3：`subtree` 无后代 ⇒ `[]`（不造后代）；契约 §2.2.1「必填非空」按「有后代不得漏」解释；正本措辞修正归主线程 s0601 |
| 10 | `registerClusterVm` 过渡机制 | 技术债 | R4 改显式 prop |
| 11 | 全局停止按钮（`interruptGovernanceChild` → `stopGovernanceChild` 无 context）仍返回 `failed(human_aborted)` | **未统一（显式）** | 本批只改**集群树 terminate 路径**（带 context → cancelled）；全局 stop 的 H1=A 口径统一与 `SUBAGENT_TERMINAL_REASONS` 收缩需主线程裁决/后续批次；未改 stop 链合法路径测试 |
| 12 | note/cause 到父 LLM | **依 M2/M3** | f34 有 record 时已跳过父 prompt fallback（不违反 H4）；内核 M2/M3 未落地期间父 LLM 只经 M1 见 interrupted，不能声称 note/cause 已到达父 LLM |
| 13 | `blackbox/index.ts:166` 一行 `as SessionStatus` | **边界类型适配（写面外，已登记）** | `ChildLifecycle` 新增 `cancelled`，模块 10 `SessionStatus` 未扩；运行时保留 `'cancelled'`，不伪装 failed；正解 = 模块 10 s0601 宽化 |
| 14 | `MessageBlockStatus` 枚举未扩 | **受控 cast（显式）** | `delegationAbort` 写 `'cancelled'`；枚举扩展归 R4 |
| 15 | `R0RedF2ClickV103` 5 条已知红（C6-01/02、C2-01/02/03） | **P1 后复跑已转绿；非 G2 本批** | 首轮为 R0-2 预期红；P1 后复跑 26 passed，归因并行 R4 组件改动（mtime 02:35-02:37）；G2 不据此宣称 |
| 16 | `R0_M13_RED` K1–K9 源码静态本批未复跑 | **当前不可判定** | K6（`sendClusterParentMessage` 内 `/prompt`）按设计仍红（legacy 1.1.0 保留）；其余状态未复跑，不冒充绿 |
| 17 | `affected` 的 succeeded 竞态计入 | **已登记口径** | §6-11：自然完成竞态按「被投影」计入；严格「被终止」语义可单点移除 `succeeded` |
| 18 | 真机 P1-1（协调器 lifecycle/委派块） | **当前不可判定** | 单测覆盖 M10/委派块路径；真机/MDLT 归 R5 |
| 19 | 已终态 failed 子节点再被程序化 human terminate | **边界（显式）** | 协调器终态不可逆（`stop` 短路返回 failed），`settleFromEvidence` 不覆写；record 仍按 human 请求生成 cancelled ⇒ M10/record 可能分叉。UI 已禁已终止节点；f34 不带 human context；单测未覆盖 |

---

## 8. 回退
- **改前快照（R2 本体）**：`test_reports/f27/r2r3/snapshots/pre/g2/` + `MANIFEST.json`（35 项，含 SHA256/size/mtime；4 个新文件记 `exists=false`）。
- **改前快照（GN-004 P1 回修）**：`test_reports/f27/r2r3/snapshots/pre/g2-p1/` + `MANIFEST.json`（13 项，含 `ChildSessionCoordinator.ts` / `channels/subagentState.ts` / `EurekaAgentService.ts` / `preload/index.ts` / `delegationAbort.ts` / 对应测试）。P1 回退 = 按该 MANIFEST 还原；`blackbox/index.ts` 的一行 cast 手工回退（删除 `as SessionStatus` + 3 行注释）。
- 文件级回退：按 MANIFEST 逐文件还原；新增文件（`TerminationModal.tsx` / `ReceiptDrawer.tsx` / 2 个 R2 测试）直接删除。
- f34 独立回退：`f34_eureka_guard.py` / `f34_hang_guard.py` 快照同 MANIFEST。
- 证据不删除（历史留痕）。

---

## 9. R2 组结论（含 GN-004 P1 回修）
- **R2-1/2/3/4 的代码与通道 A 单测均已交付并通过合并批复跑**（首轮：browser 59 / main 164 / Python 60 / typecheck 0；**P1 回修后：browser 77 / main 194 / Python 60 / typecheck 0**）。
- **GN-004 P1-1/P1-2/P1-4 已在本组写面内回修并有单测**：
  - P1-1：`getGovernanceChildLifecycle` 人类 terminate 后返回 `cancelled + human_terminated`；`delegationAbort` 不再写 `failed/human_aborted`（改 `cancelled` 块 + 无 failureReason）；guard/system `failed` 语义保留。
  - P1-2：M9 投影**生产路径**测试（`terminateClusterNode → emitChildTerminalFrame`）覆盖 3 帧同 `frameId`、各自 `targetSessionId`、投影恰 7 字段；`frameId` = 终止事务 id 的语义已登记。
  - P1-4：`affected` = 实际受影响后代（busy/已确证），idle/completed 不计，kernel-only/未确证排除并日志；node/无后代 ⇒ `[]`。
- **P1-3（残余台账）**：kernel-only affected、R0RedF2 5 条已知红、`R0_M13_RED` K 系列状态已补入 §7（#6/#15/#16）；批档 §7.2 的对应承接由主线程收口。
- **R2 组不宣称 W1-β 闭合**；内核 M2/M3 与真机证据为**当前不可判定**，f34 fallback 条件未满足，archive readOnly / R4 视觉与枚举扩展待后续。
- 建议主线程：GN-004 复审本报告 §9/§10 + `wp-p1/REPORT.md`；对人类门只呈「G2 代码/单测完成 + 不可判定清单」，不得呈「终止已端到端验证」。

---

## 10. GN-004 P1 回修明细（2026-10-24）

### 10.1 P1-1（H1=A 落到主进程协调器终态）
- `ChildSessionCoordinator.ts:14-37/79/83/124-146/234-236/263-284`：`ChildLifecycle` 加 `cancelled`；`cause='human_terminated'`（add-only）；`StopOptions.terminal`；`transition`/`stop`/`settleFromEvidence` 支持 cancelled；无 terminal 的旧 `failed(human_aborted)` 路径保留。
- `channels/subagentState.ts:116/140`：`stateFromChildLifecycle('cancelled')='cancelled'`；`childLifecycleOfState('cancelled')='cancelled'`。
- `EurekaAgentService.ts:4428-4431`（确认态含 cancelled）、`:4940-4942 + 4951/4965/4984`（三处 stop 传 terminal）、`:4995-5005`（failed→cancelled 边界兜底）、`:5010`（帧条件含 cancelled）、`:5379`（record 判定含 cancelled）。
- `preload/index.ts:767`：lifecycle 返回类型加 `cause?`。
- `delegationAbort.ts:25/95-109/138-143/221`：cancelled 分支先于旧 failed；registry `settleFromEvidence('cancelled')`；块写 `status:'cancelled'` + decision，**无 failureReason**；旧 failed 分支保留。
- 测试：`ChildSessionCoordinator.test.ts` cancelled 终态；`subagentState.main.test.ts` 双向映射；`EurekaAgentService.f27ClusterActions.test.ts` lifecycle=`cancelled+human_terminated`；`DelegationAbortBadge.test.tsx` cancelled 分支（17 passed）。

### 10.2 P1-2（M9 生产路径 + subtree frameId）
- 仅测试：`EurekaAgentService.f27ClusterActions.test.ts:448-516`；forest `d1→d2,d3`；捕获 `sessionStreamBus.publish` 的 `subagent-terminal` 帧。
- 断言：3 帧 `terminalProjection` 恰 7 键；`frameId === record.frameId`；`targetSessionId` 各为 d1/d2/d3；`parentSessionId` = main/d1/d1；`state=cancelled`、`actor=human`、`cause=human_terminated`；无 `note/tags/evidence`、无 `reason=human_aborted`。
- 语义：**`frameId` = 终止事务 id（一次 terminate）；`targetSessionId` = 受影响会话（同事务可多目标）**；建议主线程在 contract §2.3.1 增一句（本组不改契约正本）。

### 10.3 P1-4（affected 收口）
- `EurekaAgentService.ts:5122-5158`（`resolveRegisteredDescendantPairs`，停止前快照）；`:5163`（终态集合）；`:5171-5200`（按 `report.outcomes` 过滤 + kernel-only/未确证排除日志）；`:5345/5359`（node=[] / 停止后过滤）。
- 规则见 §6-11；测试：node=[]、subtree busy 后代全列、idle 不计、无后代=[]、kernel-only 排除、旁系不越界。
- 契约注记：A6「实际受影响后代」；§2.2.1「subtree 必填非空」按「有后代不得漏」解释；正本措辞走 s0601（主线程）。

### 10.4 P1 回修证据
- 叶报告：`test_reports/f27/r2r3/g2/wp-p1/REPORT.md`；日志：`wp-p1/logs/`。
- 组 lead 独立复跑：`g2/logs/p1_browser_merged.log`（6 files / 77）、`p1_main_merged.log`（9 files / 194）、`p1_test_f34_*.log`（60）、`p1_typecheck_{web,node}.log`（0/0）。
- 叶 task_id：见 §1.1（P1 回修叶 `ses_e95f81f8dffe8SJAHkoEG4Pn9P`）。
