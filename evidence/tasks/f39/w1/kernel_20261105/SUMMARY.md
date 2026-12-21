# f39 W1-K2 / W1-B2 · 核 + U0 桥实现证据（2026-11-05/06）

> 状态：**实现已落盘、单测/目标测试全绿；T3/T4 未闭合（待 live 核重启验证）。**
> 共享核 4096 pid 12348 / 桥 23272 **未触碰、未重启**；未启 dev。

## 一、修改文件 / 行

### 核（`opencode/**`）

| 文件 | 行 | 改动 |
|---|---|---|
| `opencode/packages/opencode/src/session/session.ts` | 40 | 引入 `Exit` |
| 同上 | 619-622 | `Session.remove` 注入 `listChildSessionIds`（`children()` 映射） |
| 同上 | 945-953 | 新增 `CancelBackgroundJobsResult` / `SessionTreeDeps` |
| 同上 | 958-1068 | `cancelBackgroundJobs`：session parent 树闭包 BFS + 注入 resolver + `cancelledJobIds/cancelledSessionIds/unresolvedSessionIds`；动态扩张；失败可见；`recurse=false` legacy 返回结构化结果 |
| `opencode/packages/opencode/src/session/run-state.ts` | 22-26 | `cancel` 返回 `Session.CancelBackgroundJobsResult` |
| 同上 | 46-49 | 注入 `Session.Service` |
| 同上 | 98-133 | target busy 时把 target 合入 `cancelledSessionIds`（不依赖 background job）；返回结果 |
| 同上 | 181-184 | node deps 增加 `Session.node` |
| `opencode/packages/opencode/src/session/prompt.ts` | 104 | `cancel` 返回类型改为结果对象 |
| 同上 | 147 | `TaskPromptOps.cancel` 保持 `Effect<void>`（`.asVoid`） |
| 同上 | 153-156 | 返回 `state.cancel(...)` |
| `.../httpapi/groups/session.ts` | 84-91 | `TerminateResult` 增 `affectedSessionIds` |
| 同上 | 100-106 | 新增 `AbortResult`（`success/affectedSessionIds/accepted?/targetSessionId?/confirmedAt?`） |
| 同上 | 276-289 | `abort` success 由 `Schema.Boolean` → `AbortResult` |
| `.../httpapi/handlers/session.ts` | 272-305 | `abort` 返回 `{success,accepted,affectedSessionIds,targetSessionId,confirmedAt}`；空 body legacy 也返回该对象 |
| 同上 | 321-343 | `terminate` 增加 `affectedSessionIds`（仅探针，不纳入产品 PASS） |

### SDK 生成

- `bun run generate`（`opencode/packages/client`）执行成功（EXIT=0）。
- 生成客户端当前覆盖的是 v2 `sessions/interrupt` 面，**不含 instance `POST /session/:id/abort`**，故生成物无 `affectedSessionIds` 语义 diff；未手改 generated。

### U0（`modules/模块0_核适配层/**`）

| 文件 | 行 | 改动 |
|---|---|---|
| `u0_kernel_adapter.py` | 21 | 文档更新 |
| 同上 | 988-1016 | `interrupt_session -> Optional[dict]`，返回核响应体；旧 Boolean/空 body 归一为 `{success, affectedSessionIds: []}` |
| `u0_http_bridge.py` | 3707-3729 | `_handle_interrupt_session` 返回 JSON（`{"data":...}`），不再 200 空 body |
| 同上 | 3942-3980 | `_handle_child_interrupt` 合并 `affectedSessionIds` 到 settlement/stopping/unknown，保留 settlement 字段 |
| `u0_governance_consumer.py` | — | 无需改动：K 已在 bridge handler 合并，未改 consumer 语义 |

### 测试

- 新增 `opencode/packages/opencode/test/session/cancel-background-jobs.test.ts`（4 例）
- `opencode/packages/opencode/test/session/prompt.test.ts` 新增 “cancel returns the running target session id”
- 更新 `test/server/httpapi-session.test.ts`、`test/server/session-actions.test.ts` abort 响应断言
- 更新 `modules/模块0_核适配层/test_u0.py`、`test_u0_http_bridge.py`（K 透传 + 合并）

## 二、测试命令与结果

| 命令（cwd） | 结果 | 日志 |
|---|---|---|
| `bun typecheck`（packages/opencode） | EXIT=0 | `typecheck.log` |
| `bun test test/session/cancel-background-jobs.test.ts` | 4 pass / 0 fail | `GREEN_3layer.log` |
| `bun test test/session/prompt.test.ts -t "cancel returns the running target session id"` | 1 pass | `GREEN_target.log` |
| `bun test test/session/prompt.test.ts -t "cancel"` | 9 pass / 4 skip / 0 fail | `GREEN_prompt_cancel.log` |
| `bun test test/session/session.test.ts` | 7 pass / 0 fail | `GREEN_session_unit.log` |
| `bun test test/server/httpapi-session.test.ts` | 24 pass / 0 fail | `GREEN_httpapi_session.log` |
| `bun test test/server/session-actions.test.ts` | 3 pass / 0 fail | `GREEN_session_actions.log` |
| `bun test test/tool/task.test.ts` | 34 pass / 0 fail | `GREEN_task_tool.log` |
| `python -m unittest test_u0.TestHttpFunctions -v` | 38 tests OK | `GREEN_u0_adapter.log` |
| `python -m unittest TestBridgeInterruptAndMessage TestBridgeGovernanceChildInterrupt` | 11 tests OK | `GREEN_u0_bridge.log` |
| `python -m py_compile u0_kernel_adapter.py u0_http_bridge.py` | EXIT=0 | — |

## 三、红先证

| 用例 | 红侧 | 绿侧 |
|---|---|---|
| 3 层闭包（中间 B job completed + 孙 C running） | 改前 `cancelBackgroundJobs` metadata-only → `cancelled=[]`；`RED_3layer.log` | `GREEN_3layer.log` |
| target running 合入 K | 临时 `targetCancelled=false` → `Received: []`；`RED_target.log` | `GREEN_target.log` |
| bridge interrupt 透传 K | 临时 `return None` → 200 空 body，`JSONDecodeError`；`RED_u0_bridge.log` | `GREEN_u0_bridge.log` |
| governance-child 合并 K | 临时去掉 `settled["affectedSessionIds"]` → `KeyError`；`RED_u0_child_merge.log` | `GREEN_u0_bridge.log` |

## 四、未完成项 / 三值

- **T3 核 affected ids：未闭合**（单元/HTTP 层已证；真实核 live 未跑）。
- **T4 affected 语义：未闭合**（cherry 聚合不在本叶）。
- **cherry 传输链（W2）**：未做（`interruptKernelSessionById` truthiness 迁移、`stopGovernanceChild.abortK`、`terminateClusterNode` 用 K_target、`/children` tree-leg 兜底）。
- **live 验证是否需要重启共享核**：**需要**。当前共享核进程加载的是旧 dist；新 `affectedSessionIds` 需构建 `opencode` dist 并**重启共享核**（4096 / pid 12348）后，U0 桥（23272）才能 live 观测到非空 K。按纪律未执行共享面重启，待协同/人类窗口。
- 未改 `public/`、cherry、f27/f34/module12、`current-note.md`、S5；未启 dev。
