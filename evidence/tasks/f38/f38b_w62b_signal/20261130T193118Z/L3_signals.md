# W62B-L3 信号可得性审计（信号4 重试风暴 / 信号6 非 Geass 触碰 public 被拒）

> 角色：叶 W62B-L3（只读审计）。范围：只读代码 + 既有落盘数据；**未起实例/端口、未连/未重启核·桥·Cherry、未改产品码**。
> 证据基线时间：2026-12-01 03:3x（本机既有日志/DB 快照，只读）。
> 三值口径：`可得` / `需加埋点` / `不可得`。四维：可得性 · 读取方式 · 延迟 · 可回放。

---

## 信号4 —— 重试风暴（重试计数 / 连续失败计数）

### 四维结论

| 维度 | 结论 |
|---|---|
| **可得性（分项）** | ① 内核看护重启重试：**可得**（结构化计数 + 事件日志）；② f34 root-repacing / hang 重启 attempts：**可得**（stats + jsonl 事件）；③ U0 `send_prompt` 瞬态 503 重试：**需加埋点**（仅 DEBUG 日志，无计数器/无事件）；④ SSE 断连重连：**需加埋点**（`retries` 仅函数局部变量 + INFO 日志）；⑤ 桥 `/healthz.bridgeCounters`：**可得但非重试语义**（是容量/拒绝计数，不是重试次数）；⑥ 「通用连续失败计数」：**不可得**（仅 submission 终态观察器有局部 `fail_streak`，不外露） |
| **读取方式** | ① 文件 `test_reports/kernel_standalone_guard.json` 的 `retry.{fastUsed,slowUsed,total,max,quiesced,nextDelayS}`；同源 `test_reports/kernel_guardian_events.log`（`retry_reset` 等事件）；也可读 guardian 自带 healthz（`kernel_guardian.py` payload `retry`）；② `test_reports/f34/f34e/events.jsonl`（kind=`root_repacing_attempt`/`root_repacing_result`，字段 `attempt`）；hang guard 由 `JsonlWriter` 写 `events_path`；③④ 仅 `u0.kernel` logger 文本行；⑤ `GET /healthz` → `bridgeCounters`（accepted/rejected/queueDepth/queueDepthMax/workerBusy/workerCapacity/listenBacklog/sseRejected/sseWriteDrops/sseDeltaDrops…） |
| **延迟** | ① guard record 每次 heartbeat 原子写（实测 `pollIntervalMs=5000` ≈5s）；events log 追加即时；② jsonl 追加即时；③④ 日志即时但非结构化且默认级别可能不落；⑤ `/healthz` 实时（进程内快照，重启清零） |
| **可回放** | ① guard record **否**（单快照被覆写，仅当前值）；`kernel_guardian_events.log` **是**（append 行）；② `events.jsonl` **是**（append，含 `attempt`）；③④ **部分**（有 timestamp 文本可离线 grep，但无结构化计数、无回放索引）；⑤ **否**（内存累计，进程重启即失，无历史时序） |

### `file:line` 证据（真实）
- U0 send_prompt 瞬态重试退避常量：`modules/模块0_核适配层/u0_kernel_adapter.py:633`（`SEND_PROMPT_TRANSIENT_RETRY_DELAYS=(0.2,0.5,1.0)`）；签名标记 `:634-635`。
- send_prompt 重试循环（固定 3 次，无计数、失败仅 `logger.debug`）：`u0_kernel_adapter.py:1642-1658`；瞬态判定 `:1661-1669`。
- SSE 重连：`MAX_RECONNECT_ATTEMPTS=3`（`:625`）、指数退避 `RECONNECT_BASE_DELAY`（`:626`）；局部 `retries` 变量 + `logger.info`（`:2650-2664`）。
- 内核看护 42 次重试预算：`kernel_guardian.py:793-845`（`RetryBudget`，`snapshot()` 于 `:838`）；常量 `:116-139`（`MAX_ATTEMPTS=42` 等）。
- guard record 落 `retry` 字段：`kernel_guardian.py:1637`；guardian healthz payload `retry`：`:2799`。
- 实测落盘：`test_reports/kernel_standalone_guard.json` 含 `"retry":{fastUsed,slowUsed,total,max,quiesced,nextDelayS}`；`test_reports/kernel_guardian_events.log` 见 `retry_reset` 事件。
- 桥连接/队列计数快照：`u0_http_bridge.py:9663-9689`（类与字段语义）、`:10005-10041`（`snapshot()`）；healthz 出口 `:8572`（`payload["bridgeCounters"]=metrics.snapshot()`）。
- 容量参数单点：`u0_capacity_params.py:84`（worker=24）、`:93`（listen backlog=128）、`:147-150`（SSE client max）。
- f34 hang guard attempts：`f34_hang_guard.py:1047`（`_root_attempts` Counter）、`:1764-1773`（耗尽判定）、`:1057`（`JsonlWriter`）。
- f34 eureka guard repacing attempts：`f34_eureka_guard.py:660`、`:1227-1332`（`root_repacing_attempt` 事件含 `attempt`）、`:1325`（stats 累加）。
- 局部连续失败计数（仅终态观察器）：`u0_governance_consumer.py:2695`（上限30）、`:2714`/`:2738-2757`（`fail_streak`）。

### 缺失埋点（文件级 + 字段级 + 估算）
1. `u0_kernel_adapter.py::send_prompt` —— 无 `retry_attempt`/`transient_marker`/`session_id` 结构化计数或事件。建议加模块级计数器并在桥 `/healthz` add-only 暴露（如 `u0TransientRetries`）。估 **0.5–1 人日**（含测试）。
2. `u0_kernel_adapter.py::subscribe_events` —— 重连次数为函数局部 `retries`，未外露。建议提升为模块级计数器（`sseReconnects`/`sseGaveUp`）并接入 healthz。估 **0.5 人日**。
3. 通用「连续失败计数」无统一观测面（现有仅在终态观察器局部）。若需跨路径，需新增计数与出口。估 **0.5–1 人日**。

### 风险备注
`send_prompt`/SSE 二重试均无计数器，仅 DEBUG/INFO 文本；DEBUG 在生产日志级别下可能不落盘 ⇒ 「重试风暴」在主路径上**当前不可定量**，只能靠 `sseRejected`/`rejected` 容量计数间接旁证。

---

## 信号6 —— 非 Geass 触碰 `public` 并遭到拒绝

### 四维结论

| 维度 | 结论 |
|---|---|
| **可得性** | **部分可得**：治理裁决侧（U1 `events.jsonl`）有 `decision=deny` 结构化行，但 **agent/action/resource 仅在 `rationale` 自由文本中**，无独立字段；核物理闸门侧（`opencode.log` / `permission` 表）可读 deny，但 **`permission` 表无 decision 列、日志无 agent 字段**。要「结构化判定非 Geass 触碰 public」需解析自由文本 ⇒ **需加埋点（或旁路结构化 sink）**。 |
| **读取方式** | ① U1 治理事件：`modules/模块1_治理事件日志/data/events.jsonl`，行 `event_type=permission_裁决`、`decision=deny`、`source=规则引擎`、`rationale` 内含 `agent='...' action='...' resource='...'` + `拒绝分类=...；拒绝源=...`；② 核日志：`%USERPROFILE%\.local\share\opencode\log\opencode.log`，`message=evaluated permission=bash pattern=... action.permission=... action.pattern=**/public/** action.action=deny`；③ 核 `permission` 表（`opencode-dev.db`）：`id,project_id,action,resource,time_created,time_updated`（无 decision）；④ 核 `event` 表 `session.next.tool.failed.1` 的 `error.message` 携带拒绝反馈文案（Chinese A3 feedback）。 |
| **延迟** | ① 实时（U3 `evaluate()` 同步 append）；② 实时；③ 实时写行但无判决；④ 实时（step 级）。 |
| **可回放** | ① **是**（append-only JSONL，U1 有 replay/诊断侧 `u1_governance_ledger.py`）；② **部分**（文本可 parse，但 `opencode.log` 单文件 779MB、log 目录无 `.1` 轮转，扫描成本高且无结构）；③ **是但无判决**；④ **是**（event 表按 rowid 可查）。 |

### `file:line` 证据（真实）
**治理侧（结构化主源）**
- U3 `evaluate()` 写 U1 ledger（`deny` 追加分类标注）：`modules/模块3_控制面闸门/u3_control_plane_gate.py:330-354`；`deny` 分支 `rejection_classifier.describe_classification(...)` `:339-354`。
- 统一 deny 回执通道：`u3_control_plane_gate.py:764-802`（`deny_with_classification`）。
- 拒绝分类登记表（A3 兜底 `a3:resource_boundary`）：`modules/模块3_控制面闸门/rejection_classifier.py:121-174`（`:143` 为 A3 fallback）；`classify_denied_context` `:295-321`；`describe_classification` `:324-341`。
- A3 资源边界声明（`public/**` 非 Geass 写 deny）：`modules/模块3_控制面闸门/a3_declaration.py:91`（Geass write public allow）、`:92`（`* write public/** deny`）、`:141-146`（delete/公共路径 deny）。
- permission → U3 求值入口：`modules/模块0_核适配层/u0_governance_consumer.py:1502-1556`（`permission.v2.asked` → `u3_gate.evaluate(context)` 于 `:1533`）。
- U1 事件 schema 仅 8 固定字段（**无 agent/action/resource 字段**）：`modules/模块1_治理事件日志/u1_governance_ledger.py:43-50`；严格键集合校验 `:362-367`。
- **实测数据**（`events.jsonl` 只读统计）：总事件 12109；`decision=deny` 174；含 `public` 的 deny 60；含 `Geass` 的 deny 2；样例：`A3 boundary deny: agent=eureka action=edit resource=public/schema/...`（旧式）与 `U3 裁决：agent='...' action='...' resource='...' -> deny；拒绝分类=外部约束；拒绝源=...（A3 资源边界声明 deny）`（新式）。

**核物理闸门侧（第二证据源）**
- 核日志 deny 行结构实测：`... message=evaluated permission=bash pattern="..." action.permission=bash action.pattern=**/public/** action.action=deny`（无 agent 字段）。
- 核 `permission` 表结构（只读 `PRAGMA table_info`）：`id TEXT, project_id TEXT, action TEXT, resource TEXT, time_created INTEGER, time_updated INTEGER` —— **无 decision 列**；当前 73 行。
- 核 `event` 表 `session.next.tool.failed.1`（37 行）实测含拒绝反馈文本，`error.type="unknown"`（非专用 permission 类型），如「该操作触发边界拒绝，你不能直接写受保护资源…请通过治理上交 governance_submit…」。
- 规则编译进核（物理执行面）：`modules/模块3_控制面闸门/madoka_compiler.py:2-25`（DSL→opencode per-agent permission）；受保护路径 `:97-102`；`_apply_protected_path_denies` `:252-256`。

**落点排除（非本信号）**
- `modules/模块3_控制面闸门/data/submission_events.jsonl`：事件类型仅 `accepted/question_asked/human_approved/human_rejected/dispatch_started/execution_started/execution_succeeded/execution_failed/record_finalized/recovery_required`（见 `submission_store.py:33-57`）—— **不含直接工具权限拒绝**；`human_rejected` 是「人类驳回治理上交」，非「非 Geass 直写 public 被拒」。

### 缺失埋点（文件级 + 字段级 + 估算）
1. **U1 事件无结构化 `agent/action/resource`**：受 `public/.../governance_event_log.schema.json` 冻结 8 字段约束（`u1_governance_ledger.py:43-50` 严格键集 `:362-367`），**不能直接加字段**（须 s0601 公共契约变更）。替代：新增旁路结构化 sink（如 `permission_denied.jsonl`：`ts, agent, action, resource, decision, source_key, request_id`）。估 **1–2 人日**（含契约影响评估）。
2. **核侧 agent 身份缺失**：`opencode.log` deny 行无 agent，`permission` 表无 decision 列。若要“非 Geass”判定，须在 U3 侧（已知 agent）输出结构化记录，而非依赖核日志。估 **0.5–1 人日**（旁路 sink 消费者）。
3. **跨层关联 ID 未验证**：U1 `checkpoint_ref`（`per_...`）与核 `permission.id`（`psv_...`）是否同源未见代码证据 —— 需显式 `request_id` 贯穿。估 **0.5 人日（验证）+ 视结论再加**。

### 风险备注
核 `permission` 表缺 decision 列、`opencode.log` 779MB 单文件无轮转；若以日志 parse 作为唯一 deny 证据，replay 成本高且易随日志清理失证。首选 U1 旁路结构化 sink，并补 agent 结构化字段（避免自由文本解析的编码/格式漂移，且现有 rationale 存在 v1/v2 两套文案）。

---

## 三值总表

| 信号 | 可得性 | 主要读取源 | 延迟 | 可回放 |
|---|---|---|---|---|
| 4 重试风暴 | 部分可得（内核 guardian/root-repacing 可得；prompt/SSE 重试需加埋点） | `test_reports/kernel_standalone_guard.json` `retry.*`；`kernel_guardian_events.log`；`f34/f34e/events.jsonl`；`/healthz.bridgeCounters`（容量非重试） | 实时/≈5s 心跳 | guardian record 否；events jsonl 是；healthz 否 |
| 6 非 Geass 触碰 public 被拒 | 部分可得（裁决可得但半结构化；结构化 agent 字段需加埋点） | `模块1/data/events.jsonl`（deny 行，agent 在 rationale）；`opencode.log`（deny，无 agent）；核 `permission` 表（无 decision）；核 `event.tool.failed`（反馈文本） | 实时 | events.jsonl 是；核日志 部分；permission 表 是但无判决 |
