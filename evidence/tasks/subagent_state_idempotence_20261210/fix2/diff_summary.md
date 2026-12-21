# fix2 diff 摘要 + 红→绿（round 2：A2 跨源单帧回修 + A3 词表双镜像）

## 一、A2 回修（跨源单帧）

### 缺陷（独立验证 VERDICT §3a 确认，改前必红）
natural-settle 用 `runToken='ns:<seq>'`，stop/cascade 全站点缺省 `__legacy__` ⇒ 两命名空间不相交 ⇒ 同一 run「natural completed + stop/cascade」发两帧；且 `nodeFactsStore.ts` last-writer-wins 会把 succeeded 覆写为 failed（三源分叉）。

### 修法选择：**统一 run 命名空间（per-child run epoch）**（候选 a 的稳健实现）
理由：最小改动面（仅 `emitChildTerminalFrame` 缺省 token + `registerChildRelay` 新 run 观测），不改各 stop/cascade 站点、不改协调器；比候选 b（child 级 first-wins + 外部 new-run 标记）更少耦合。

### 改动点（`EurekaAgentService.ts`）
1. 新增 `childTerminalRunEpoch: Map<child,number>` + `currentChildTerminalRunToken()`(`epoch:<n>`) + `bumpChildTerminalRunEpoch()`。
2. `emitChildTerminalFrame`：`runToken` 缺省由 `__legacy__` 改为 `currentChildTerminalRunToken(child)` ⇒ natural 与 stop/cascade **同 run 同 epoch**（first-wins 恰一帧）；显式 `runToken` 仍可覆盖。
3. `registerChildRelay` 订阅回调：
   - 移除 natural 的 `runToken:'ns:<seq>'`（改走 epoch 缺省）。
   - 新增新 run 观测：`session.created` → bump；`session.status busy/retry` **且该 child 已 latch 过终态**（上一 run 已结束）→ bump（本 run 内 busy 不动，防同 completion idle+terminal 被拆两 run）。
4. `naturalSettleTerminalOf` 不变（停止 reason 不误发）。

### 不变量证明（用例）
| 用例 | 改前 | 改后 |
|---|---|---|
| A2X-RED natural→stop（同 run） | 2 帧 ✗ | 1 帧 ✓（natural-settle） |
| A2X-RED stop→natural（反向同 run） | 2 帧 ✗ | 1 帧 ✓（stop-confirmed） |
| A2X-GREEN natural→busy→natural（新 run） | — | 2 帧 ✓ |
| A2X-GREEN natural→busy→stop（跨源新 run） | — | 2 帧 ✓ |
| A1/A2 既有 5 案 | 绿 | 绿（无放宽） |

RED 原始行：`expected [ {channel:'main-x1',…},{…} ] to have a length of 1 but got 2`（正反两向）。
GREEN：`terminalFrame` 20 案 `19 passed / 1 failed(KB-2b 既有)`。

### 边界保证
- 停止 reason（interrupted/human_aborted/cancelled）不发 natural（A1-GREEN 仍绿）。
- 会话复用新 run：`session.status busy`（latch 已存在）→ epoch bump → 放行（A2X-GREEN 证）。
- 有界：`childTerminalRunEpoch` 与 `emittedChildTerminalFrames` 均 ≤ child 数（无新泄漏；旧 Set 无上界，现更小）。

## 二、A3 词表双镜像

### 真实 token 来源（只读源码，未重启/未注入）
`GET /api/governance/child/{sid}/status` → `u0_http_bridge.py:9538` → `query_submission_by_child_session`（`u0_governance_consumer.py:2451`）→ 返回**上交状态** `snapshot["status"]`。
终态 `_TERMINAL_SUBMISSION_STATUSES={rejected,execution_succeeded,execution_failed}`（L2537）；中间 `awaiting_human/human_approved/dispatching/executing`。契约注释 `packages/shared/agents/types.ts:151` 佐证（executing/execution_succeeded/execution_failed）。
⇒ **端点不返回 completed/cancelled/interrupted**；真实缺口 = `human_approved/dispatching/executing`（→running）+ `rejected`（→cancelled）。任务建议的 kernel 词表作为防御性映射一并补。

### 双镜像补词表（逐字一致，sha256 相同 `c0192755a7126e0e`）
| token | → |
|---|---|
| human_approved / dispatching / executing | running |
| rejected | cancelled |
| cancelled / execution_cancelled / interrupted | cancelled |
| completed / done | succeeded |
| 词表外（unknown/restored/bogus/undefined） | null（fail-closed 保留） |

RED：两套件表循环 `expected null not to be null`（main L146 / renderer L517）。
GREEN：main `12 passed`；renderer `62 passed`；switch 体双镜像 sha 相同。

## 三、回归数字
| 套件 | 结果 |
|---|---|
| `EurekaAgentService.terminalFrame.test.ts`（含 A2X 4 案） | 20 案 19 passed / 1 failed（KB-2b 改前既有） |
| main `e1e2 + r15MirrorTerminal + subagentState.main` | 3 files / 30 passed |
| renderer `subagentTerminal + SubagentCallbacks×2 + subagentStateWiring` | 4 files / 48 passed |
| `subagentState.main.test.ts`（A3） | 12 passed |
| renderer `subagentState.test.ts`（A3） | 62 passed |
| typecheck:node（tsgo） | RC=2，7 条既有错**无一条指向本轮改动文件** |
