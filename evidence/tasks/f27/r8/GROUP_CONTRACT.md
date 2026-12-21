# f27 R8 组级契约（group lead 冻结，叶只读消费）

> 冻结时间：2026-10-26。owner = R8 group lead。叶不得单方修改本契约；需变更须返回闸门包。

## 1. Run identity（问题4核心）

同 `childSessionId` 可被多次委派（新 run）。运行/终止判定必须以 **run** 为单位，不得以 child 全局单调。

```ts
interface TerminalFact {
  state: 'cancelled' | 'failed'
  endedAt: string                 // 本次终止确认时刻
  runStartedAt?: string | null    // 本 fact 对应的 run 起点（可选；缺失=旧数据，按 legacy 处理）
  runId?: string | null           // 预留；无稳定 runId 时用 runStartedAt
  // ...既有 reasonCode/note/frameId/actor/scope 不变
}
```

`runStartedAt` 取值来源（按优先级，必须真实、不伪造）：
1. block `createdAt`（该 run 的委派块起点）；
2. 终止事件发生时该 child 的当前 block `createdAt`（无 runStartedAt 的旧 fact 补录）；
3. 无法确定 ⇒ 保持 `null`（legacy：仅当不存在新 run 证据时才允许压制）。

**scope=subtree**：fact 同时携带 `scope='subtree'`；对后代 id 的 fact `runStartedAt = 各自 block.createdAt`（若可获得），否则继承目标 run 起点并标注 `inheritedRunStart=true`（诚实，不猜）。

## 2. 有效性门（所有消费面统一）

```ts
// 语义：该 fact 是否仍应压制 id 的当前展示/运行态。
// 返回 false ⇒ fact 视为历史（保留存储但不再压制）。
isTerminalFactActiveForRun(fact, runStartedAtMs: number | null): boolean
```

判据：
- `fact.runStartedAt` 与 `runStartedAtMs` 都存在：**仅当 fact.runStartedAt >= runStartedAtMs 时有效**（同一 run 或更新 run 的终止）；
- 新 run 起点严格晚于 fact.runStartedAt ⇒ **inactive（历史）**；
- 任一时间不可解析 ⇒ 保守按 `fact` 有效（fail-closed，不把未知洗成运行中），但必须在 UI 标注来源为 `legacy`；
- live `subagent-start`（`restored !== true`）到达 ⇒ 该 child 当前 run 起点刷新，此前 fact 自动 inactive（实现可显式 supersede，但不得删除历史）。

**restored 帧时间门**：restored `running` 只有在「其证据时刻 > fact.endedAt」时才允许 reopen；证据时刻取 block `updatedAt ?? createdAt`（`useSubagentRunning` 既有 asOf 口径）。无证据或证据更早 ⇒ 不复活。

## 3. 汇报三态（问题3）

节点汇报显示必须归入且仅归入一态，并暴露来源：

| 态 | 含义 | 来源值 | 展示 |
|---|---|---|---|
| real | 真实子会话/父收到的汇报 | `message` / `block` | 原文（Markdown） |
| termination | 仅终止摘要（无真实汇报） | `termination` | 摘要 + 明确标注 |
| none | 真无汇报 | `none` | 诚实空态（非“数据未接入”误导，可显示“无汇报”） |

来源优先级（不编造、不假成功）：
1. 子会话消息 `last assistant`（`useClusterChildDetail`）
2. 块/父真实 `decision`（非 stale authority）
3. 父消息已收到证据（父 assistant 文本中该 child 的真实投递，需可定位；不得把父自身文字冒充）
4. 终止摘要（仅当 termination 存在）
5. none

`数据未接入` 仅允许用于「来源读取失败且无任何可用来源」；读取失败必须在节点上可见（error note），不得静默。

## 4. 活测证据格式（叶输出统一）

```json
{
  "leaf": "E1|E2|E3|E4",
  "run_at": "ISO8601",
  "rounds": [{"index": 1, "duration_s": 0, "t0_6": {}, "assertions": []}],
  "red_pre_fix": {"defect_stack": [], "log_line": [], "state_snapshot": []},
  "green_post_fix": {"assertions": [], "evidence": []},
  "undecidable": []
}
```

- 每轮 ≤5min；脚本内建 deadline；无无界循环。
- 器械自检必须先于结论：CDP reload 类须 `timeOrigin` 变化；DOM 类锚点命中 >0；注入类核侧可检索；进程类 PID/端口 owner 匹配。
- 红先证：新增/修改判据必须先证明能红（反事实断言抛错），再转绿。

## 5. 共享 harness（唯一写者 = group lead）

`test_reports/f27/r8/live/harness.py` v1：CDP page websocket（不经 Playwright）、`eval_js`、`snapshot`、`kernel_get`、`wait_until`。叶只读调用；需扩展在自身目录另写模块并 import，不改 harness。
