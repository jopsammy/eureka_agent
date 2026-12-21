# 组级契约（冻结）——subagent 运行态幂等修复组

> 角色：中层语义层 / group lead。冻结于 2026-12-10 14:1x，供下级叶（F1 发射链 / F2 词表）共用。
> 依据：`test_reports/subagent_state_idempotence_20261210/INVESTIGATION_ROOT_CAUSE.md`（A1/A2/A3 根因）+ 本轮磁盘重锚（行号已按 2026-12-10 当前磁盘复核）。
> 方法：popper-sword 六步（本组在 ③证据勘察→④注入设计→⑤先红+归因锚→⑥收口）。

## 1. 终态语义表（terminal value domain）

契约值域（只读 `public/schema/subagent/subagent_state.schema.json`）：`terminal ∈ {succeeded, failed, cancelled}`（帧值域；`unknown` 为状态值非帧值）。
`reason ∈ {error, human_aborted, timeout}`（仅 `terminal=failed` 时携带）。

## 2. 核 `terminal_reason` → terminal 值映射（单一终态优先级）

| 核 terminal_reason | terminal | reason | 发射来源 |
|---|---|---|---|
| `completed`（自然完成） | `succeeded` | — | **A1 natural-settle** |
| `failed` / `error` / `model_*` | `failed` | `error` | **A1 natural-settle**（自然失败）或 stop-confirmed |
| `human_aborted` / `interrupted` / `cancelled` | `cancelled`（或 stop 路径既有 `failed`+`human_aborted`） | — | stop-confirmed / cascade-complete（**非** A1） |

**单一终态优先级规则（A2）**：同一 `child + run` 只允许**一个**终态值；先到者占位，后到互斥终态**不得覆盖**。
- 自然完成 / 自然失败：make `natural-settle`（A1）。
- 停止 / 级联：make `stop-confirmed` / `cascade-complete`（既有）。
- 自然完成与停止竞态：两帧同 child+run，A2 幂等键兜底（先到者胜）。

## 3. 幂等键（A2）

- 旧：`Set<`${childSessionId}\u0000${terminal}`>` —— 同 child 可发 failed 与 cancelled 两帧（缺陷）。
- 新：`Map<childSessionId, runToken>` —— 同 child **同 runToken** 只发一帧（先到者占位）；runToken 变化 = 新 run，允许再发。
  - `runToken` 由调用方经 `EmitChildTerminalFrameInput.runToken?` 传入；缺省 = `__legacy__`（每 child 唯一）⇒ 兼容 KB-1b「同子同终态一帧」并顺带压掉互斥双发。
  - A1 natural-settle 传 `runToken = ns:<terminalSeq|terminalId|atMs>`（run 级，支撑会话复用后再次自然完成可再发）。
- **有界性**：Map 尺寸 ≤ child 数（优于旧无上界 Set），不引入新泄漏；不新建无界 Set。

## 4. run 标识来源

- A1（natural-settle）：子会话核 `session.terminal` 事件的 `seq`（单调，run 级）> `terminalId` > `atMs` 兜底。
- A2 缺省：`__legacy__`（不要求 stop/cascade 站点改传 runToken；本批最小面）。会话复用再停的极端场景残差见变更档。

## 5. 词表双镜像表（A3 冻结，待授权后落地）

渲染侧 `R/services/subagent/subagentState.ts` 与主进程 `channels/subagentState.ts` 的 `mapMadokaStatus` 必须同表。建议补全（**语义明确才补，词表外仍 fail-closed 返 null**）：

| token | → 状态 | 依据 |
|---|---|---|
| `running` | running | 既有 |
| `awaiting_human` | blocked | 既有 |
| `succeeded` / `execution_succeeded` | succeeded | 既有 |
| `failed` / `execution_failed` | failed(error) | 既有 |
| `completed` / `done` | succeeded | 核 terminal_reason completed / 桥 done 语义 |
| `cancelled` / `execution_cancelled` | cancelled* | 核 terminal_reason cancelled |
| `interrupted` | cancelled* | 核 terminal_reason interrupted |

> *渲染映射目标 `SubagentState` 是否含 `cancelled` 需落地时核对 `stateFromChildLifecycle`/`SubagentState` 值域；若 `mapMadokaStatus` 返回 `{to}` 目标集不含 cancelled，则须先确认消费者（`useRunningDelegatedSessions` 仅用于 running/终态判定），不得凭空映射。
> **真实桥 token 集未直接抓取**（未做只读探针）——上表依据 = 核 `terminal_reason`/`mapKernelTerminalFailure` 既有枚举；A3 落地前应先抓一次 `GET /api/governance/child/{sid}/status` 的 `data.status` 确认。

## 6. 授权边界（写面）

- **A1+A2**：仅改 `EurekaAgentService.ts`（文件在册：I/K/N/P/T/AK/AN/AP/AQ；F20 发射点 = K/f39 明确区段；`registerChildRelay` 为子 relay 登记区段，文件级授权，改动最小化）+ `EurekaAgentService.terminalFrame.test.ts`（K/f39 在册）。
- **A3**：主进程镜像 `channels/subagentState.ts` 及其测试 `channels/__tests__/subagentState.main.test.ts` **不在 cherry-write-surface 授权清单** → **停手返回闸门包**（见 `A3_GATE_PACKAGE.md`）。渲染侧单改破坏「双镜像同表」不变量 → A3 整体 gate。
- 禁写：`public/**`、`.trae/rules/**`、他人支线文件、`.env`。
