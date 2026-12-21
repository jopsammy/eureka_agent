# KERNEL M13 REPORT — `TerminalRecord` kernel projections (M2 / M3)

- 任务: W1-β / M13 内核定向修改叶（人类已批准 §4.2 四文件定向修复）
- 日期: 2026-10-23（本机 2026-10-24 执行记录）
- 写面: `opencode/**` 4 个授权源文件 + 3 个测试文件；证据 `test_reports/f36/kernel_m13/**`
- 约束遵守: **未写 `public/**`**；未改 cherry / modules / start_dev；**未 build / deploy / restart**；未连 4096 / 8770 / 9333
- 闭合口径: **本叶不宣称 W1-β 闭合，也不宣称 M2/M3 真机通过**（未部署）。以下仅为源码级 + 单测/类型级证据。

---

## 1. 改动清单（file:line）

| 文件 | 位置 | 变更 |
|---|---|---|
| `opencode/packages/schema/src/cancel-reason.ts` | `:7-9` | `Source` 增 `"human"`（arbiter/engine/interrupted/human） |
| 同上 | `:12-33` | 新增 `TerminalActor` / `TerminalState` / `TerminalCause` / `TerminalReasonCode`（4 字面量：`direction_drift`/`insufficient_evidence`/`human_withdrawal`/`human_note`） |
| 同上 | `:46-64` | 新增 `CancelReason.Terminal`（TerminalRecord 只读 8 字段子集：`frameId/state/cause/actor/confirmedAt/note?/tags?/reasonCode?`）；`note` ≤120；`reasonCode` 可 null |
| 同上 | `:66-73` | actor/state/cause 联动校验（`Schema.makeFilter`）：human→cancelled+human_terminated；guard→failed+(timeout\|arbitrated)；system→failed+(failed\|timeout\|arbitrated)；subagent→cancelled+arbitrated；guard/system/subagent 冒充 `human_terminated` 一律拒绝 |
| 同上 | `:84-88` | `Info` 新增 `terminal: optional(Terminal)`；既有字段语义不变 |
| `.../httpapi/groups/session.ts` | `:91-98` | 新增 `AbortPayload` = `{terminal?, source?, reason?, silenceMs?}` |
| 同上 | `:268-289` | abort 端点：`payload: [HttpApiSchema.NoContent, AbortPayload]`（**optional body 可表达**，与既有 `fork`/`create` 同形态） |
| `.../httpapi/handlers/session.ts` | `:52-75` | 新增 `buildAbortReason()`（纯函数，可单测）+ `sourceForActor()`（human→human / guard→arbiter / 其他→engine，显式 `source` 优先） |
| 同上 | `:273-297` | abort handler：空 body → 旧行为（`cancel(sessionID)`，保留 200 兼容）；有 body → 校验 `source=human` 必带 `terminal`（否则 400）并构造带 `terminal` 的 `CancelReason.Info` |
| 同上 | `:299-311` | `abortRaw`：raw body 读取，空白 body 走 legacy；JSON 解码失败 / 非法 actor-state-cause → 400 |
| 同上 | `:528` | `.handleRaw("abort", abortRaw)`（由 `.handle` 改为 `.handleRaw`，与其他 optional-body 端点一致） |
| `.../tool/task.ts` | `:93-111` | `renderCancelReason` 前置 `terminal:` 区块（8 字段），既有文案保留（无 terminal 时输出逐字不变） |
| 同上 | `:113-126` | 新增 `renderTerminal()`：`frameId/state/cause/actor/confirmedAt/note/tags/reasonCode` 逐行渲染 |
| 同上 | `:270-308` | `inject` 支持 `state="cancelled"`；**无 terminal ⇒ 不注入**（unknown，不伪造），并 `logWarning` |
| 同上 | `:293` | M3 注入标记：`synthetic: true` + `metadata: { taskResult: true, frameId }`（`task` 仍走 `task_error` 路径，**不写父 user message**；M3 是 kernel 生成的 task-result continuation） |
| 同上 | `:311-326` | 后台 `notify` 增 `status === "cancelled"` 分支：从 `metadata.cancelReason` 读 terminal，注入合成 task-result |

**未改**：`run-state.ts` / `background-job.ts` / `prompt.ts` / `session.ts` / 其他任何 opencode 文件（现状已保存 reason，作为证据）。

### 1.1 测试文件

| 文件 | 内容 |
|---|---|
| `opencode/packages/opencode/test/schema/cancel-reason.test.ts`（新增，14 用例） | Terminal 正例（human/guard/system/subagent）、非法联动（human failed、guard/system/subagent 冒充 human_terminated、subagent failed、unknown literals）、`reasonCode` 4 字面量+null、note ≤120、`Info.terminal` 可选/拒绝非法 |
| `opencode/packages/opencode/test/tool/task.test.ts`（追加 4 用例） | 8 字段渲染（全字段 / 可选字段缺省）、M3 后台 cancelled 注入（synthetic/taskResult/frameId/同帧 note）、无 record 不注入 |
| `opencode/packages/opencode/test/server/httpapi-session.test.ts`（追加 3 用例） | `buildAbortReason` 投影/来源派生；HTTP optional body 接受 + 非法联动 400 + 非法 JSON 400 + `source=human` 无 record 400 + 空 body 兼容 200 |

---

## 2. 关键设计裁定（本叶内）

1. **optional abort body 可表达**：Effect HttpApi 既有 `payload: [HttpApiSchema.NoContent, X]` + `handleRaw` 形态（`fork`/`create` 已在用）。**未自造第二端点**。
2. **query 不承载 note**：body 是唯一载体（契约硬约束）；query 仅 `WorkspaceRoutingQuery`。
3. **M3 标记载体**：`SessionV1.TextPartInput` 已有 `metadata?: Record<string, unknown>`，`taskResult/frameId` 放在注入 part 的 `metadata`，`synthetic` 仍为 part 顶层字段。**未改 core/schema-v1**。
4. **M3 无 record 时静默不注入**（只 logWarning）：`R-M13-11` 要求 `taskResult+frameId`，缺 record 不得伪造（unknown）。
5. **legacy abort 兼容**：空 body 完全走原路径（含「不存在的 session 仍返回 200 true」的既有行为，既有测试未回归）。

---

## 3. 先红后绿证据（RED → GREEN，两跑制）

运行方式：`bun test`（cwd = `opencode/packages/opencode`；`BUN_CONFIG_FILE` 指向包内 `bunfig.toml`，规避根 `bunfig.toml` 的 `do-not-run-tests-from-root`）；Python `subprocess` + `creationflags=0x08000000`（无窗）；单次 ≤5min。

RED 侧 = 用 `snapshots/pre/` 还原 4 个授权源文件（新测试保留），跑同一组判据；GREEN 侧 = 还原 working（修改后）版本。

| 用例组 | RED（pre 源码） | GREEN（post 源码） | 证据 |
|---|---|---|---|
| `test/schema/cancel-reason.test.ts` | rc=1（`CancelReason.Terminal` 未定义：`schema.ast` TypeError） | **rc=0，14 pass / 0 fail，30 expects，2.7s** | `red/schema.log`、`green/schema.log` |
| `test/tool/task.test.ts -t M13`（8 字段渲染） | rc=1（`expect(msg).toContain("frameId: trm_0001")` 失败；实收旧文案） | **rc=0，1 pass，9 expects，3.4s** | `red/task.log`、`green/task.log` |
| `test/tool/task.test.ts -t "background cancellation"`（M3） | rc=1（`background cancellation was never injected into the parent`；另 1 条 guard 用例 pre 亦 pass） | **rc=0，2 pass / 0 fail，11 expects，7.0s** | `red/task_bg.log`、`green/task_bg.log` |
| `test/server/httpapi-session.test.ts -t "abort M13"` | rc=1（`Export named 'buildAbortReason' not found`；判据不可运行 → 环境级红，已如实登记） | **rc=0，3 pass / 0 fail，15 expects，9.3s** | `red/http_abort.log`、`green/http_abort.log` |

> 说明（诚实边界）：`http_abort` 的 RED 是「判据引用的新导出在 pre 源码不存在」的**环境级红**，不是行为级判据红；其行为级红/绿由同一文件内的 HTTP 判据（非法联动 → 400；pre 实现无 payload 校验）承担，但该判据在 pre 下无法单独编译。`task_bg` 中的「无 record 不注入」用例在 pre 源码下同样 pass（pre 本来也不注入）——它是**回归护栏**，不构成新能力红证，不计入新判据红。

### 3.1 回归 / 静态检查

| 检查 | 结果 | 证据 |
|---|---|---|
| `test/tool/task.test.ts`（全量 34 用例） | **rc=0，34 pass / 0 fail，136 expects，10.8s** | `regression/task_full.log` |
| `test/server/httpapi-session.test.ts`（全量 24 用例） | **rc=0，24 pass / 0 fail，132 expects，55.4s** | `regression/httpapi_full.log` |
| `test/server/session-actions.test.ts`（含 "abort route returns success"） | **rc=0，3 pass / 0 fail，14 expects，24.2s** | `regression/session_actions.log` |
| `bun typecheck`（`packages/schema`） | **rc=0**（`tsgo --noEmit`） | `regression/typecheck_schema.log` |
| `bun typecheck`（`packages/opencode`） | **rc=0**（`tsgo --noEmit`） | `regression/typecheck_opencode.log` |

---

## 4. 快照与回退

- 改前快照（原文逐字）：`snapshots/pre/opencode/...`（4 源文件 + `test/tool/task.test.ts`），校验和 `snapshots/pre/SHA256SUMS.txt`。
- 改后校验和：`SHA256_POST.txt`。
- 修改后工作副本（供 RED 还原）：`working/`。
- 回退方式：把 `snapshots/pre/opencode/packages/...` 覆盖回 `opencode/packages/...`（4 源文件 + task 测试）；新增测试文件直接删除（`test/schema/`、httpapi 测试尾部 describe）。

| 文件 | pre SHA256 | post SHA256 |
|---|---|---|
| `packages/schema/src/cancel-reason.ts` | `ca1fdd24…e216b8e` | `c3150457…2ae41a7f` |
| `.../httpapi/groups/session.ts` | `ed14de29…18c21971f` | `e7cd3f89…f1bf1c47c75` |
| `.../httpapi/handlers/session.ts` | `951a6856…51f9ee8b484` | `0ad10dd4…ec5c9c5034` |
| `src/tool/task.ts` | `9c001a5b…932a4cf914` | `1fec5ea3…ec33454264ce3` |
| `test/tool/task.test.ts` | `5351481f…73614db94d` | `44c4d9ae…1433405f7df` |

写面自证：近 2 小时内 `opencode/**` 被修改的 `.ts/.json` 文件 = 上述 4 源 + 3 测试（无第 8 个文件）。

---

## 5. 未决 / 残余（不在本叶闭合）

1. **未 build / deploy / restart**：M2/M3 **未在真机核上跑过**，不得据此宣称真机通过（R5 双通道 + 人类门待办）。
2. **SDK/OpenAPI 生成物未刷新**：本次改了 Server HttpApi（abort optional body）。按 `opencode/AGENTS.md`，需在 `packages/client` 执行 `bun run generate`；属 build 窗口动作，本叶未执行（未改 `src/generated*`）。
3. **`test:httpapi` 覆盖脚本未跑**：`script/httpapi-exercise.ts` 的 abort 用例可能需要补 optional-body 变体（本叶未改该脚本，未跑）。
4. **U0 桥/adapter 未改**：`u0_http_bridge.py` / `u0_kernel_adapter.py` 需要把 interrupt 的 terminal 放进 **HTTP body**（禁止 query）；在此之前真机链路仍只会走 legacy 空 body。
5. **后台 cancel 无 record 的路径不通知父会话**（按 R-M13-11 刻意不伪造）：需由 U0/主进程在 cancel 时提供 `CancelReason.Info.terminal`，否则父 LLM 收不到 M3 合成 continuation（只留 kernel 日志）。
6. **actor→source 派生规则是本叶裁定**（human→human、guard→arbiter、其他→engine；显式 `source` 优先）：若治理层要求不同映射，需上级裁决后调整（不改 record 字段集）。
7. **`terminate` 端点未携带 terminal**（仍为 arbiter/hung 路径，按授权未改语义）；f34 的 terminal 投影依赖 abort 或后续 f34 侧改造。
8. **未宣称**：M2/M3 部署级通过、父 user message 零增量（MDLT 未跑）、M9/M10/M4 真机同帧（本叶只保证内核侧字段可供投影）。

---

## 6. 进入 build/deploy 前的下一步清单（交主线程）

1. （协同窗口）`packages/client`：`bun run generate`（刷新 SDK/OpenAPI 以含 abort optional body）。
2. （构建）`packages/opencode` 构建产物；**不要**在此叶执行。
3. U0 桥/适配层：interrupt → abort **body** 透传 terminal（含 `frameId/state/cause/actor/confirmedAt/note/tags/reasonCode`），空 body 保持兼容。
4. 部署后先跑 M2 最小真机探针：一次带 terminal 的 abort → 父会话 `task_error` 文本含 8 字段 + `cancelReason.terminal` 同帧；父 user 消息增量 = 0。
5. 再跑 M3 最小真机探针：后台任务被带 record 取消 → 父会话收到 `synthetic:true` + `taskResult:true` + 同 `frameId` 的 task-result continuation。
6. R5 双通道（通道 A 机械测试 + 通道 B MDLT）与人类门；本叶不参与该判定。

---

## 7. 三段交接

- **(1) 工程过程**：读 s0601 变更档 §2.2/§2.3/§4.2、M13 contract §2.2/§3.2/§5/§6、`m13/fixtures.json` 正负例 → 快照 5 文件（含 SHA256）→ 改 4 授权源（`cancel-reason.ts` / `groups/session.ts` / `handlers/session.ts` / `tool/task.ts`）→ 新增/追加 3 测试文件 → **RED（pre 源码）4 组 rc=1** → **GREEN 4 组 rc=0** → 全量回归（task 34 / httpapi 24 / session-actions 3）→ 双包 typecheck 0 → 记录 SHA256_POST 与写面自证。
- **(2) 交接状态**：M2/M3 **内核投影已实现且源码级验证通过**；**未 build / 未 deploy / 未真机验证** ⇒ 三值口径：**未闭合**（可进入 build/deploy 阶段；build 由主线程在协同窗口执行）。
- **(3) 最终结果**：4 源文件 + 3 测试文件已改；证据目录 `test_reports/f36/kernel_m13/`（`snapshots/pre`、`working`、`red/`、`green/`、`regression/`、`SHA256_POST.txt`、本报告）；未决项见 §5；回退见 §4。
