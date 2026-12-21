# W4 独立验证记录 · ursl-user-message-undo

> 角色：**W4 独立验证叶**（不采信 W1/W2/W3 自述；代码自己读、测试自己跑、组合脚本自己写）。
> 写边界：仅 `test_reports/ursl-user-message-undo/**`。未改产品代码/测试/四锚/cherry/public/.eureka/current-note/根 AGENTS；未重启共享核/桥、未起 dev、未 git。
> 时间：2026-12-10T00:52+08:00（会话），adapter run 时间戳见 `channel_a/adapter_run3/summary.json`。
> 纪律召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）已召回；本叶未向下委派，无需传递召回块。
> **结论（W2 修复复审后）：W4 仍不宣称整体闭合。** 通道 A 组合集成全绿；通道 B `BLOCKED(no_recipe)`；W2 修复（D1/D2/D5）经 W4 独立复审通过 → **U5 改 PASS**。残余：D3（aep_lease 边界）/D4（DOM e2e）/D6（四锚滞后）。

---

## 〇、四锚已读（原文）

- `.trae/specs/ursl-user-message-undo/spec.md`
- `.trae/specs/ursl-user-message-undo/topology.md`
- `.trae/specs/ursl-user-message-undo/tasks.md`
- `.trae/specs/ursl-user-message-undo/checklist.md`
- 变更档：`.trae/documents/20261209_模块i_用户消息撤回与内核会话截断.md`（MD5 `B84B735D1A925523994BCEB91F71367C`）

> 注：四锚三值仍写「W1–W4 未开始/未闭合」，与 repo 现状（W1–W3 代码已存在）不一致——属锚点滞后，W4 只读不改；已在“未闭合/移交”登记。

---

## 〇.5、W2 修复复审（2026-12-10 续接；独立，不采信 W2 自述）

> 触发：W2 按本文件 D1/D2/D5 回派修复（`test_reports/ursl-user-message-undo/W2_FIX_RECORD.md`）。W4 不采信其自述，独立读代码 + 执行真实 handler 捕获收据 + 独立跑桥测试与形状解析。

### A. 代码读回（修复后）

| 缺陷 | 位置 | 复审结论 |
|---|---|---|
| D1 | `u0_http_bridge.py:8419-8448` | `target_root = str(sid)`；`target.root` 与 `new_ref.root` 均非空 |
| D2 | `u0_http_bridge.py:8399-8417,8431,8434-8435` | 顶层 `coverage="complete"`；artifact `skipped`/`blocked` → `top_skipped[]` + `top_residuals[]`（kind=OBS/disposition=IN_SCOPE_UNRESOLVED/ref=artifact）可见；`verdict` 仍 `partial` |
| D2 helper | `u0_http_bridge.py:6923-6933` | `_rewind_artifact_reason` 从 `legs.artifact.skipped[].reason` 取原因，退回 status |
| D5 | `u0_http_bridge.py:8547-8553` | `kernel_status==400` → 桥 **400** `EUREKA_BAD_REQUEST`，取内核 message，不产 receipt |
| D5 helper | `u0_http_bridge.py:6936-6953` | `_rewind_error_message` 从异常文本 JSON 提取 `error.message`，失败退回截断文本 |

> 行为不变（复审确认）：409 BUSY→200 blocked(`write_locked`)；409 FORBIDDEN→`no_action_target`；404→200/503；网络/None/503→503；其余→500。

### B. 独立执行真实 handler 捕获收据（非手搓 fixture）

- 脚本：`channel_a/w4_receipt_capture.py`（仅 mock kernel leg，收据体由真实 `_handle_session_rewind` 产生）。
- 输出：`channel_a/bridge_receipts_w2fix.json`；运行日志 `channel_a/w4_receipt_capture.log`，退出码 0。
- 捕获结果（实跑）：`skipped=(200,partial)`、`blocked=(200,partial)`、`ok=(200,complete)`、`kernel_400=(400,无 receipt)`。
- 逐项：`target={seq:5,root:"ses_w4fix…",coverage:"complete"}`、`new_ref.root` 非空、顶层 `coverage:"complete"`；skipped/blocked 时顶层 `skipped=[{path:"artifact",reason,…}]` 且 `residuals=[{kind:"OBS",…}]`。

### C. 独立复跑

| 命令 | 退出码 | 结果 | 日志 |
|---|---|---|---|
| `python -m pytest modules\模块0_核适配层\test_u0_bridge_rewind.py -q` | 0 | **12 passed** | `channel_a/pytest_u0_bridge_rewind_w2fix.log` |
| `python tools/run_cherry_vitest_cfg.py tools/vitest.receipt.config.ts`（真实 `toUrslReceiptView` 解析上述捕获 JSON） | 0 | **4 passed** | `channel_a/receipt_shape_w4_w2fix.log` |

### D. U5 重判

- 解析出 `target {seq,root,coverage}`、`verdict`、`status`、`applied`：**成立**。
- artifact `skipped`/`blocked` → `verdict=partial`（≠ complete）且 `skipped`/`residuals` 可见：**成立**。
- 内核 400 → 桥 400（不产 receipt）：**成立**。
- ⇒ **U5 = PASS**（残余：`target.coverage` 仍固定 `complete`，artifact 诚实性由 `verdict`/`residuals` 表达；属口径小项，见 R1）。

---

## 一、代码读回（file:line 证据）

### 1.1 内核事件层（W1）

- **删除顺序 / 单事务 SQL**：`modules/模块i_EurekaProkaryon/event/rewind.py:93-109`
  - `outbox`（`seq >= before_seq`）→ `event_run_terminal`（`terminal_seq >= before_seq`）→ `event`（唯一 `DELETE FROM event`，:105-109）。
  - `event_sequence` 显式回退到 `new_head_seq`：:111-118（无剩余则删行）。
  - 读模型 + 水印：`_repair_readmodel` :126-152；`rm_watermark.projected_seq` 显式回退 :148-152。
  - `rm_terminal` 重 derive :155-190；`rm_session` 就地重算（不删行，防孤儿毒化）:193-262。
- **aep_lease**：**不按区间删**（无 seq；保 token 单调），依赖执行面 busy 前置门：`event/rewind.py:19-20`（文档化边界，见 D3）。
- **BEGIN IMMEDIATE + 失败回滚 + 计数重算**：`event/store.py:762-799`（`BEGIN IMMEDIATE` :777；`RewindTargetError`/`BaseException` 分支 `rollback` :781-791；成功后重算 `_event_count`/`_terminal_count` :792-798）。
- **写通道接线**：`event/gateway.py:402-433`（`REWIND_PATH` :74、路由 :318-319、`_op_rewind`）。
- **端口适配**：`event/port.py:189-190`（Local）、:330-334（Http）。

### 1.2 内核执行层（W1）

- **rewind 主流程**：`session/execution.py:4475-4559`
  - `before_seq` / `before_message_id` 恰好一个 :4486-4497；
  - 会话 404 :4499-4504；busy 门 :4506-4509；
  - 目标必须越过 `session.created` 且指向 `message.user` :4510-4540；
  - 经 `self.port.rewind(...)` 执行单事务 :4542-4550。
- **busy 门**：`session/execution.py:4561-4588`（busy/worker/pending/expected_next_seq/active|draining lease/未过期内存租约）。
- **8 字段复位 + 内存重建**：`session/execution.py:4590-4635`
  - `sess.messages = _project_history_nodes(events)` :4593-4594（durable 重建，删后内容不再在内存）；
  - `seq` / `run_start_seq` / `expected_next_seq` / `active_message_id` / `assistant_message_id` / `messages_evicted_upto_seq` / `pending` / `prompts` :4611-4633。
- **`_model_messages`**：`session/execution.py:4024-4074`（`messages_evicted_upto_seq >= 0` 时从 durable 全量重建 :4034-4039；否则读 `sess.messages`）。rewind 将 evicted 复位 -1 且 `sess.messages` 已截断 → 模型回放不含被删内容。
- **durable 事件全量拉取**：`session/execution.py:1273-1323`（分页 + 无进展停）。

### 1.3 HTTP / Router（W1）

- **路由正则**：`session/http_api.py:26`；分发 :1005-1014（未实现 → 501 fail-closed）。
- **shard 转发**：`session/router.py:799-819`（错误信封原样透传；成功 `_refresh_state`）。
- **读模型缓存失效**：`session/router.py:821-835`（`_last_ledger_rowid=None` + `_rm_last_sig`/`_status_*` 清空）。

### 1.4 桥（W2）

- **收据/verdict 诚实 helper**：`modules/模块0_核适配层/u0_http_bridge.py:6891-6920`
  - `_rewind_verdict`：artifact `ok/not_required` 才 `complete`，否则 `partial` :6891-6900。
  - skipped/blocked 结构 :6903-6920。
- **内核调用**：`u0_http_bridge.py:6952-6958`（`POST /session/:sid/rewind {before_message_id}`）。
- **handler**：`u0_http_bridge.py:8300-8406`
  - 仅收 `before_message_id`（非空）:8316-8323；
  - 截断前判定“最后一条 user” :8329-8332；
  - 内核错误映射 :8334-8338 → `_handle_rewind_kernel_error`；
  - 收据 `v=eureka.undo.receipt/1`、`applied`、`target{seq,root:"",coverage:"complete"}`、`legs`、`verdict`、`status:"applied"` :8366-8405。
- **artifact 腿 best-effort**：`u0_http_bridge.py:8408-8436`（非最后 user → `skipped`；URSL 不可用/blocked → `blocked`；不伪造 `ok`）。
- **内核错误映射**：`u0_http_bridge.py:8438-8507`（BUSY/FORBIDDEN/404 → 200 `blocked/1`；网络/旧核 → 503；其余 500）。

### 1.5 渲染（W3）

- registry（Session scope 才有 `user-undo`）：`cherry-studio-v1.9/src/renderer/src/config/registry/messageMenubar.ts:43-50`。
- user-only 内联按钮 + disabled 同步窗：`.../pages/home/Messages/MessageMenubar.tsx:1222-1250`（`isUserMessage` 门；`toKernelMessageId` 非 `msg*` → disabled）。
- 调用与刷新：`.../hooks/useMessageOperations.ts:1137-1164`（POST `/rewind`）、:1222-1247（成功后 `clearSessionDirty` + `loadAgentSessionMessagesThunk`，用 cherry id）。
- 收据解析：`useMessageOperations.ts:995-1039`；`asString` **拒绝空串** :807-809（此为原 D1 的消费侧机制；W2 已改桥侧 root，见 §〇.5）。
- i18n：`zh-cn` / `en-us` / `zh-tw` 三语均存在 `messageMenubar.eureka.undo.*`（14 个 key：action/checkpoint/confirmContent/confirmTitle/dialog/message/messageSyncing/receipt/recovery/redo/selection/title/turn/turnPreempt）。

---

## 二、独立复跑记录（命令 / 退出码 / 通过数）

> 本机约束：node 经 Python `subprocess` 调 `node.exe`（helper 见 `tools/`）。

| # | 命令 | 退出码 | 结果 | 日志 |
|---|---|---|---|---|
| R1 | `python -m pytest modules\模块i_EurekaProkaryon\event\test_rewind.py modules\模块i_EurekaProkaryon\session\test_rewind.py modules\模块i_EurekaProkaryon\session\test_router_rewind.py -q` | 0 | **12 passed**（event 4 / session 5 / router 3） | `channel_a/pytest_kernel_rewind.log` |
| R2 | `python -m pytest modules\模块0_核适配层\test_u0_bridge_rewind.py -q` | 0 | **11 passed** | `channel_a/pytest_u0_bridge_rewind.log` |
| R3 | `python -m pytest event\test_event.py::{test_reverse_no_delete_api_exists,test_static_scan_no_delete_or_update_on_event,test_rewind_is_sole_delete_path} -q` | 0 | **3 passed**（守卫保留 + 唯一删除路径） | `channel_a/pytest_guard_static.log` |
| R4 | `node vitest.mjs run .../messageMenubar.f28.test.ts --project renderer`（cwd=cherry） | 0 | **15 passed** | `channel_a/cherry_f28_jsdom.log` |
| R5 | `node vitest.mjs run .../SemGuiMessageMenubar.f702.test.tsx --project renderer-browser` | 0 | **12 passed** | `channel_a/cherry_f702_browser.log` |
| R6 | `node vitest.mjs run --config tools/vitest.receipt.config.ts`（W4 收据形状，真实 `toUrslReceiptView`） | 0 | **5 passed** | `channel_a/receipt_shape_w4.log` |

> R4/R5/R6 为开发期复跑（非正式通道 A 证据落点）；正式组合证据见 §三 adapter run。R5 日志含 jsdom/浏览器无关的 `Missing key` 警告（测试 i18n mock 不完整），不影响 12 passed。

---

## 三、组合集成证据（W4 自写脚本）

脚本：`channel_a/w4_composition.py`（真实 `EventStore` + `LocalEventStorePort` + `ReadModelProjector` + `ReadModelQuery` + 真实 `ExecutionService`；内建 120s 代码级时间墙、RSS≤1GB / avail≥6144MB、finally 精确清理）。

### 3.1 直接运行

- 命令：`python test_reports\ursl-user-message-undo\channel_a\w4_composition.py`
- 退出码：**0**；**32/32 checks PASS**
- 输出：`channel_a/w4_composition.stdout.log`、`channel_a/w4_composition_result.json`
- 资源：`avail_mb≈9672–9746`，`rss_mb≈23`（均过门）

### 3.2 经唯一入口适配器（正式通道 A 证据）

- 命令：
  `python test_reports\_harness\test_entry_adapter.py --script test_reports\ursl-user-message-undo\channel_a\w4_composition.py --cwd D:\eureka_agent --case-id W4-COMPOSITION --evidence-dir test_reports\ursl-user-message-undo\channel_a\adapter_run3 --json-out .../summary.json --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --rss-limit-mb 1024 --avail-floor-mb 6144`
- 退出码：**0**；adapter `counts={'PASS':1,'FAIL':0,'BLOCKED':0,'UNDECIDABLE':0}`，case `adapter_status=PASS`，`wall_actual=1.575s`。
- 证据：`channel_a/adapter_run3/**`（summary / phases / resources / result / stdout）。

### 3.3 关键断言（逐项）

**Part A（真实持久化）** — 3 回合 fixture，撤回第 2 条 user（`before_seq=5`）：

| 承诺 | 结果 |
|---|---|
| a) 事件表 / `rm_message` / `rm_part` 只剩 `seq < 5` | PASS（事件 `[0..4]`；rm_message `[u1,a1]`；rm_part `[p1]`） |
| b) `ReadModelQuery.list_messages` 不含被删内容 | PASS（`turn-two-delete` / `turn-three-delete` / `reply-two-delete` 均不在；`turn-one-keep` 在） |
| c) durable 模型重建（真实 `_project_history_nodes`）不含被删文本 | PASS |
| d) outbox / event_run_terminal / event_sequence / rm_watermark / aep_lease | PASS（outbox `[0..4]`；terminal `[(0,4)]`；sequence=4；watermark=4；lease=`released`） |
| e) **撤回后再 append 新 user + terminal 不冲突** | **PASS**（新 user seq=5、terminal seq=6；事件 `[0..6]` 无 gap/dup；outbox `[0..6]`；新 projector `catch_up` applied=2；`list_messages` 出现 `after-rewind-new`） |

**Part A2（W4 自写故障注入）**：`BEFORE DELETE ON rm_message` 触发 `RAISE(ABORT)` → `rewind` 抛错，事件/sequence/rm_message/rm_part/rm_terminal 快照前后完全一致 → **无半删（PASS）**。

**Part B（真实 ExecutionService + HTTP）** — 3 回合，撤回中间 user：

| 承诺 | 结果 |
|---|---|
| HTTP 200 + envelope（before/new_head/removed） | PASS（before=6, new_head=5, removed=10） |
| `/message` 截断且不含被删文本、保留 turn1 | PASS |
| `_model_messages` 不含被删文本 | PASS（model_items=1，仅 turn1） |
| 8 执行态字段复位 | PASS（seq=5；expected_next_seq=None；active/assistant=None；evicted=-1；pending/prompts 空；run_start_seq≥0） |
| 撤回后再 prompt 不冲突 | PASS（202，`admitted_seq=6`；terminal 计数 2；seq 无重复） |

> **组合集成结论：PASS（含“撤回后再 append 不冲突”）。**

---

## 四、桥收据形状兼容（真实 `toUrslReceiptView`）

> **本节前半为 W2 修复前的原始复审记录（保留原值）；修复后的复审见 §〇.5，结论以 §〇.5 为准（U5=PASS）。**

- 证据（修复前）：`channel_a/receipt_shape_w4.log`（5 passed，rc=0）；用例源：`tools/receipt_shape.w4.test.ts`，通过自定义 config 直接导入 cherry 真实解析器 `useMessageOperations.ts:995`。
- 输入：按 `u0_http_bridge.py:8366-8405` 的桥收据形状（skipped / blocked / ok 三种 artifact 腿）。

**结论**：

- `verdict` / `status` / `applied` / `outOfScope` / `receiptId`：**能解析**。
- artifact `skipped` / `blocked` → `verdict=partial`，**≠ complete**：**诚实性成立**。
- **`target`：解析失败 → null**（**D1**），原因：桥写 `target.root=""`（`u0_http_bridge.py:8375`），渲染侧 `asString("") → null`（`useMessageOperations.ts:807-809`），`toUrslReceiptView` 要求 `root` 为非空字符串（:1003-1010）。
- 正向对照：把 `root` 换成非空串，`target` 可被解析为 `{seq,root,coverage}` → 证明是**生产者形状问题**，修桥即可（也可放宽消费侧，但属 cherry 改动，需授权）。
- 另见 **D2**：顶层 `coverage` 缺失、顶层 `skipped` 恒空（artifact skip 仅在 `legs.artifact`），解析器不消费 `legs`。

> **W2 修复后（2026-12-10）**：以上 D1/D2 均已修复；真实捕获 JSON（`channel_a/bridge_receipts_w2fix.json`）经真实解析器 4/4 通过，`target` 可解析、`skipped`/`residuals` 可见、`verdict≠complete` 当 artifact 非 ok。详见 **§〇.5**。

---

## 五、通道 B / MDLT 判定

- **BLOCKED(no_recipe)**（详见 `mdlt/BLOCKED_no_recipe.md`）。
- live 事实：内核 23336 **live**（pid 18328，`/healthz` 200 ready）；23333 为 electron dev（pid 34800，`/healthz` 404）；桥未确证。
- recipes.yaml 共 **98** 条，检索 `rewind/undo/撤回/truncat` **0 命中**；旧 URSL recipe 不覆盖本新型行为。
- 未执行任何注入；不以直跑探针冒充证据。

---

## 六、三值表（U1–U6）

| 判据 | 三值 | 依据（要点） | 残余 |
|---|---|---|---|
| **U1 撤回边界** | **PASS** | Part A a/b/c + Part B b/c；事件/读模型/模型回放均只留 `seq<k` | — |
| **U2 单事务 + 受控豁免** | **PASS** | 代码 `store.py:777-791`；Part A2 故障注入零半删；R3 守卫静态 3 passed | 守卫测试为 W1 文件，W4 仅独立复跑 + 静态读回 |
| **U3 隐藏耦合一致** | **PASS（有前提）** | Part A d：outbox / terminal / sequence / watermark / lease 全一致；e 再 append 无冲突 | **前提**：`aep_lease` 不在 `EventStore.rewind` 内按区间收敛（`rewind.py:19-20`），依赖执行面 busy 门（`execution.py:4561-4588`）。绕过执行面直调 `EventStore.rewind` 时可残留 `active` 租约（见 D3） |
| **U4 模型上下文失效** | **PASS** | Part B `_model_messages` 不含被删文本；8 字段复位（`execution.py:4611-4633`） | — |
| **U5 桥端点 + 收据诚实** | **PASS** | §〇.5：真实 handler 捕获的收据 → 真实 `toUrslReceiptView` 4/4；`target{seq,root,coverage}`/`verdict`/`status`/`applied` 可解析；artifact skipped/blocked → `verdict=partial`（≠complete）+ `skipped`/`residuals` 可见；内核 400 → 桥 400 | 小项 R1：`target.coverage` 仍固定 `complete`（artifact 状态由 verdict/residuals 表达，口径另议） |
| **U6 渲染入口** | **PASS（有残余）** | R4/R5：Session scope user 有按钮、assistant 无；点击→confirm→`rewind('msg_abc123')`；i18n 三语 key 齐 | “刷新后旧消息从 DOM 消失”未做 DOM 级 e2e（仅静态断言 `f28:149-155` + 代码 `useMessageOperations.ts:1222-1247`），见 D4 |

> 通道 B：`BLOCKED(no_recipe)`，不并入产品红绿。
> **W4 不宣称整体闭合**；U5 已由 W2 修复 + W4 复审转 PASS（见 §〇.5）。残余：D3 / D4 / D6。

---

## 七、缺陷 / 风险（只报告，不修）

| # | 级别 | 位置 | 描述 | 建议（交主线程） |
|---|---|---|---|---|
| **D1** | **已修复**（W2；W4 复审通过） | `modules/模块0_核适配层/u0_http_bridge.py:8419-8448` | 已修：`target_root=str(sid)`，`target.root`/`new_ref.root` 非空；真实 handler 捕获收据经 `toUrslReceiptView` 解析出 `target{seq,root,coverage}`（§〇.5） | 已关闭（W4 复审：`channel_a/receipt_shape_w4_w2fix.log` 4 passed） |
| **D2** | **已修复**（W2；W4 复审通过） | `u0_http_bridge.py:8399-8417,8431,8434-8435`（原缺陷点 `:8375-8380`）↔ `useMessageOperations.ts:1025-1030` | 已修：顶层 `coverage` 存在；artifact skipped/blocked → 顶层 `skipped` + `residuals` 可见；`verdict` 仍 partial。W4 捕获 JSON 解析确认（`view.skipped.length=1`、`view.residuals.length=1`） | 残余 R1：`target.coverage` 仍固定 `complete`（W2 记录 §四已登记；按 verdict/residuals 表达 artifact 状态） |
| **D3** | 低（边界，需登记） | `event/rewind.py:19-20`；`execution.py:4561-4588` | `EventStore.rewind` 不按区间删/收敛 `aep_lease`；仅由执行面 busy 门保证“无 active 租约”。**直接**调用 `EventStore.rewind`（测试/脚本/未来新调用方）时可留下 `active` 租约，后续异 holder append 会 `EUREKA_LEASE_HELD` | 在 `rewind.py` docstring/契约中显式写“唯一合法调用方必须持 busy 门”；或由 W1 评估在事务内把本会话 `active/draining` 租约置 `released`（需人类裁决，因影响 token/租约语义） |
| **D4** | 低 | `f28.test.ts:149-155` + `useMessageOperations.ts:1222-1247` | U6 的“刷新后旧消息从 DOM 消失”只有静态/接线证据，无浏览器 DOM e2e | 后续补一条 UI 形态 e2e（或并入通道 B recipe 的 UI 环） |
| **D5** | **已修复**（W2；W4 复审通过） | `u0_http_bridge.py:8547-8553`（helper `:6936-6953`） | 已修：内核 400 → 桥 400 `EUREKA_BAD_REQUEST`（取内核 message），不产 receipt；W4 实跑捕获 `kernel_400=(400,无 v)` | 已关闭（W4 复审） |
| **D6** | 低（锚点） | `.trae/specs/ursl-user-message-undo/{topology,tasks,checklist}.md` | 四锚仍写 W1–W4 未开始/未闭合，与现状不符（锚点滞后） | 由主线程按 `rules-5` 更新三值，不在 W4 写面 |

---

## 八、未闭合 / 移交

1. **U5 已转 PASS**（W2 已修 D1/D2/D5，W4 独立复审通过）。残余 **R1**：`target.coverage` 仍固定 `complete`；若要求其随 artifact 状态降级，需契约/口径裁决。
2. **通道 B 未执行**：需先新增 recipe + manifest，并确证桥 base URL/healthz；之后按 `rules-MDLT` P0–P3 执行（`BLOCKED(no_recipe)` 不变）。
3. **D3（aep_lease）**：`EventStore.rewind` 不收敛租约，依赖执行面 busy 门；W1/人类裁决面，W4 只登记。
4. **D4**：U6 的 DOM 级“刷新后消失”e2e 未做（不影响按钮/confirm/user-only 结论）。
5. **四锚滞后**（D6）：由主线程更新，W4 只读。
6. 本记录**不构成整体闭合**，也不替代人类活测/人类裁决。

---

## 九、证据清单

```
test_reports/ursl-user-message-undo/
├─ VERIFICATION.md                      # 本文件
├─ w4_composition_result.json           # 直接运行结果（32/32）
├─ channel_a/
│  ├─ w4_composition.py                 # W4 自写组合脚本（含 120s wall / 资源门 / finally 清理）
│  ├─ w4_composition.stdout.log         # 直接运行 stdout（命令/逐项 PASS/EXIT=0）
│  ├─ w4_composition_result.json        # 直接运行 JSON（副本）
│  ├─ adapter_run3/                      # 正式通道 A：唯一入口适配器（PASS，rc=0）
│  │  ├─ summary.json  adapter.log
│  │  └─ W4-COMPOSITION/{preflight,phases.jsonl,resources,result,time_wall,stdout,stderr,cmd,orphans}.json|log
│  ├─ pytest_kernel_rewind.log          # R1: 12 passed
│  ├─ pytest_u0_bridge_rewind.log       # R2: 11 passed
│  ├─ pytest_guard_static.log           # R3: 3 passed
│  ├─ cherry_f28_jsdom.log              # R4: 15 passed
│  ├─ cherry_f702_browser.log           # R5: 12 passed
│  ├─ receipt_shape_w4.log              # R6（修复前）: 5 passed（真实 toUrslReceiptView）
│  ├─ pytest_u0_bridge_rewind_w2fix.log # W2 修复后: 12 passed（W4 独立复跑）
│  ├─ receipt_shape_w4_w2fix.log        # W2 修复后: 4 passed（真实解析器 × 真实捕获收据）
│  ├─ w4_receipt_capture.py             # W4 独立执行真实 handler 捕获收据
│  ├─ w4_receipt_capture.log            # 捕获 stdout（skipped/blocked/ok/kernel_400）
│  └─ bridge_receipts_w2fix.json        # 真实 handler 产出的收据（形状测试输入）
├─ W2_FIX_RECORD.md                      # W2 自述（仅作对照，W4 未采信，已独立复审 §〇.5）
├─ tools/
│  ├─ run_cherry_vitest.py              # node.exe 经 Python subprocess（--project）
│  ├─ run_cherry_vitest_cfg.py          # node.exe 经 Python subprocess（--config）
│  ├─ vitest.receipt.config.ts          # 复用 cherry renderer 项目，仅换 include
│  └─ receipt_shape.w4.test.ts          # 桥收据形状 → 真实解析器
└─ mdlt/
   └─ BLOCKED_no_recipe.md              # 通道 B 判定与前置
```

> 复算入口：`python test_reports\ursl-user-message-undo\channel_a\w4_composition.py`（或经适配器，见 §3.2）。
