# G2「终止/守卫」组级契约（叶共享，冻结）

> 组 lead 冻结时间：2026-10-24。权威输入：`test_reports/f27/v10_3_contract/m13/contract.md`（M13）+ `.trae/documents/20261024_模块0_R2R3终止与回合治理批.md`。
> 本文件是 G2 四叶（R2-1/2/3/4）的共同接口基线；叶不得自行改本文件或改契约语义。

## 1. 唯一事实源 = 一条 TerminalRecord

```ts
type TerminalActor = 'human' | 'subagent' | 'system' | 'guard'
type TerminalRecordState = 'cancelled' | 'failed'
type TerminalCause = 'human_terminated' | 'timeout' | 'arbitrated' | 'failed'
type TerminalReasonCode = 'direction_drift' | 'insufficient_evidence' | 'human_withdrawal' | 'human_note'
type TerminalEvidenceKind = 'action_receipt' | 'idle_confirm' | 'cancel_reason'

interface TerminalEvidence { kind: TerminalEvidenceKind; id: string; source: string; at: string }

interface TerminalRecord {
  frameId: string
  idempotencyKey: string
  targetSessionId: string
  parentSessionId: string
  scope: 'node' | 'subtree'
  affected: string[]
  actor: TerminalActor
  state: TerminalRecordState
  cause: TerminalCause
  requestedAt: string
  confirmedAt: string
  evidence: TerminalEvidence[]        // length >= 2
  note: string | null                 // key 必须存在（缺省 null）
  tags: string[]                      // key 必须存在（缺省 []）
  reasonCode: TerminalReasonCode | null // key 必须存在（缺省 null）
}
```

- **恰好 15 个顶层字段**，不得增删；可选三字段也必须以 `null/[]/null` 出现在对象上（M13 测试按 `Object.keys(record).length === 15` 断言）。
- `ClusterTerminateResult.record` 承载同一 record；`result.state === record.state`（record 存在时）。
- 禁止并列 `frame` / `receipt` / `terminal` 对象；禁止 `transactionId` / `receiptId` / `atomic` / `createdAt` / `reason_code` / `reason_text` / `reason` 新字段。

## 2. actor/state/cause 边界

| actor | state | cause |
|---|---|---|
| human | cancelled | human_terminated |
| guard | failed | timeout / arbitrated |
| system | failed | failed / timeout / arbitrated |
| subagent | cancelled | arbitrated |

- 人类终止一律 `cancelled + human_terminated`；**不得新写 `failed(human_aborted)`**。
- 自然完成（stop 链返回 `succeeded`）**不生成 record**（M1）；返回 `{ok:true,state:'succeeded',scope}`。
- 未确证（`unknown`）**不生成 record**；返回 `{ok:false,state:'unknown',scope}`。
- 无 `parentSessionId`（根/森林缺失）**不生成 record**（R-M13-21/R-M13-25），只回 result，不回退旧留言。

## 3. evidence（运行期 ≥2 个不同 source）

人类确证路径固定两条：
1. `{kind:'action_receipt', id:'act:<frameId>', source:'main', at:requestedAt}`
2. `{kind:'idle_confirm', id:'idle:<kernelSessionId>:<confirmedAt>', source:'kernel', at:confirmedAt}`

schema 只表达 `minItems:2`；不同 source 由测试/运行期断言。

## 4. 接口（逐字）

### 4.1 hook（渲染层）

```ts
interface ClusterTerminateOptions {
  note?: string | null
  tags?: string[]
  reasonCode?: TerminalReasonCode | null
  idempotencyKey?: string
}
interface ClusterTreeActions {
  terminateNode(id: string, scope: 'node'|'subtree', options?: ClusterTerminateOptions): Promise<ClusterTerminateResult>
}
```

- **动作面键只有 `terminateNode`**；删 `sendParentMessage`。
- 每次调用固定 4 实参：`api.clusterTerminateNode(id, scope, actorSessionId, options ?? {})`（M13 测试探针依赖第 4 个对象实参）。
- 缺 actor / preload 缺失 ⇒ fail-loud 抛错。
- registry 纠偏：**record 存在** ⇒ 按 `record.state`（`cancelled`/`failed`）走 `driveTo`，证据 `{kind:'action_receipt', id:frameId, source:'main_process_action', at:confirmedAt}`；`failureKind` 仅 failed 时给 `error`。
- record 缺失但 `result.ok && result.state==='cancelled'` ⇒ 允许按 action receipt 纠偏 `cancelled`（不做 record 伪造、不置 UI 已终止）；其余不纠偏。
- **绝不调用** `sendParentMessage` / `/prompt` / `delivery=steer`。

### 4.2 IPC / preload

请求对象：`{sessionId, scope, actorSessionId?, idempotencyKey?, note?, tags?, reasonCode?}`。
preload：`clusterTerminateNode(sessionId, scope, actorSessionId?, options?)`；3 实参调用时载荷必须仍为 3 键（`preloadActorForward` 旧锁）。4 实参时按需展开可选键。
legacy `cluster-send-parent-message` 通道与 `clusterSendParentMessage` preload 方法 **保留**（1.1.0），但 f27 新 UI/hook 不得调用。

### 4.3 主进程 `terminateClusterNode`

签名扩展（add-only，向后兼容）：

```ts
terminateClusterNode(sessionId, scope, actorSessionId?, options?: { note?; tags?; reasonCode?; idempotencyKey? }): Promise<ClusterTerminateResult>
```

- `frameId = 'trm_' + randomUUID()`；默认 `idempotencyKey = 'term:<sessionId>:<requestId>'`。
- `parentSessionId = sessionRelay.parentOf(sessionId)`；空 ⇒ 无 record。
- `affected`：scope=node ⇒ `[]`；scope=subtree ⇒ 停止前由 `sessionRelay.layeredDelegation(sessionId).byDepth.slice(1)` 取已登记后代 cherry id（去重、不含 target）。
- 幂等：进程内 Map（有界 256，FIFO）；同 key 重放返回同一 record，停止链只跑一次。
- 停止链携带 record 上下文：`stopGovernanceChild` / `stopSessionCascade` 增加可选 `terminalContext`（actor/state/cause/frameId），使终态帧以 `cancelled/human_terminated` 发射（不新写 human_aborted）。
- `emitChildTerminalFrame` 增可选 `terminalProjection`（M9 子集 7 字段：`frameId/targetSessionId/parentSessionId/actor/state/cause/confirmedAt`）；旧字段/幂等键不变；人类终止 `terminal='cancelled'` 且不带 `reason='human_aborted'`。
- `SUBAGENT_TERMINAL_REASONS` 保留 `human_aborted` 仅作历史读取；**新写入路径不得产生**。

## 5. UI（V10.3）

- 3 预设：`direction_drift`（方向不对了）/ `insufficient_evidence`（证据不够，没法确认）/ `human_withdrawal`（我不需要了，计划变了）。
- 自定义：`reasonCode='human_note'` + 文本写 `note`（≤120）。
- 无理由：`reasonCode=null` + `note=null`。
- 后果预览：node=`仅终止该节点`；subtree=`将终止该节点及 N 个下游节点`（N 由 VM 后代计数）。
- **无二次确认**：终止入口 → 弹层 → 提交即一次 IPC。
- 回执抽屉：展示 record 字段 + evidence；`record` 缺失 ⇒ 显示 `unknown`，不显示已终止。
- 只读/终态禁用：`node.terminated=true`、仲裁接管、或无 actions ⇒ 不弹层、不发 IPC。
- 父线程零 user message：UI 无 `[data-cluster-message-input]`；动作面不含任何 parent-message 键。

## 6. 测试/证据纪律

- 先红后绿：新增/修改判据必须先 RED（反事实断言，期望 `AssertionError`）再 GREEN（正向）。
- 旧测试反向锁：改期望须在 REPORT 中逐字保留旧期望引文，并加强负例；不得静默删弱。
- 运行（无窗，Python subprocess 调 node.exe）：
  - browser：`node.exe node_modules/vitest/vitest.mjs run --project renderer-browser --reporter=verbose --no-color <files>`
  - main：`node.exe node_modules/vitest/vitest.mjs run --project main --reporter=verbose --no-color <files>`
  - cwd = `D:\eureka_agent\cherry-studio-v1.9`；`creationflags=0x08000000`；deadline ≤ 300s。
  - Python f34 测试：`python -m unittest` / `python test_xxx.py`（cwd = `modules\模块0_核适配层`），deadline ≤ 300s。
- 单次 >5min 或同测连续 2 次失败无法归因 ⇒ 停手上报。
- 每叶证据：`test_reports/f27/r2r3/g2/wp-N/REPORT.md` + 日志；REPORT 必须含：改动 file:line、RED/GREEN 证据、反向锁旧引文、残余/不可判定、回退。

## 7. 写面/禁改

- 只写任务书 §0 所列文件 + 本组证据域；**不写 `public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`、`clusterTree.ts`**。
- 不改 `subagentState.ts`（registry 用既有 `driveTo` 公共方法）。
- 不重启共享核/桥/dev；不跑 MDLT/CDP/真机；不启 dev。
