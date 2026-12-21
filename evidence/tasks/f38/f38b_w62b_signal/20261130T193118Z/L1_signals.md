# L1 信号可观测性审计：信号1 回滚执行 · 信号2 校验失败 / hash 不符 / 测试挂

> run：`20261130T193118Z`｜叶：W62B-L1｜性质：只读代码审计（未起实例、未碰核/桥/Cherry、未改产品码）
> 组口径：四维 = **可得性 / 读取方式 / 延迟 / 可回放性**；每条给 `绝对或仓库相对 file:line`。三值 = 已确认 / 未闭合 / 当前不可判定。
> 检索基线（真实打开/搜索过）：`modules/模块14_崔判官系统/{cui/core, cui/timeline, cui/adapters, cui/producer.py, cui/api.py, cui/cli.py, cui/compat.py, track_a}`、`modules/模块0_核适配层/u0_cui_producer.py`、`modules/模块3_控制面闸门/data/submission_events.jsonl`、`modules/模块1_治理事件日志/data/events.jsonl`、`test_reports/f38/*`。

---

## 信号1 · 回滚执行（人类或 agent）

### ① 可得性
**现在就能读（已确认）**。回滚执行有两条持久通道：append-only `journal.log`（`kind="rollback"` + `op.started/op.finished`）与 restore receipt 文件；另有 `status()` 与可选 telemetry。
**但「人类 vs agent 触发者」不可得（未闭合）**：回滚记录只带 `session_id`/`capability_id`，无 `actor`/`initiator` 字段。

### ② 读取方式（字段 / 文件 / API）
- **触发入口（谁触发）**：
  - 核心执行：`runtime.rollback()`（`cui/core/runtime.py:1992`）→ `RollbackExecutor.execute()`（`cui/core/rollback.py:242`）。
  - 上层：API 控制面 `api.py:1235`（undo/artifact leg）、`api.py:1480`（recovery）；CLI `cli.py:296`；兼容层 `compat.py:244`；Track A `track_a/runtime.py:318`。
- **落账（记到哪）**：
  - 业务审计帧：`rollback.py:_audit`（`cui/core/rollback.py:386`）→ `journal.append({... "kind":"rollback" ...}, sync=True)`（`cui/core/rollback.py:395-413`），载荷含 `coverage` / `applied` / `conflict` / `skipped` / `capability_id` / `root` / `session_id`。
  - 操作边界帧：`runtime.write_session("rollback")`（`runtime.py:2005`）经 `_append_op("op.started"/"op.finished")`（`runtime.py:555-589, 613-633`）写 journal，`op.finished` 带 `status` 与 `error`（`runtime.py:578-589`）。
  - telemetry（若注入）：`rollback` 事件，字段 applied/conflict/skipped/coverage（`rollback.py:414-424`）。
  - restore receipt（API 恢复路径）：`api.py:1492-1503` `_persist_receipt(receipt, kind="restore_receipt")`。
- **状态面**：`status()` 暴露 `root_pointer.rollback`（`runtime.py:2818-2821`）、`in_flight`（`runtime.py:2838`）、`journal.recovery`（`runtime.py:2833`）。
- **归档物理文件（fs 后端）**：`<data_dir>/journal.log`、`<data_dir>/checkpoints.jsonl`、`<data_dir>/ROOT`（`cui/adapters/fs/storage.py:71-72`，文件头注释 `storage.py:1-5`）。
- **结果结构**：`RollbackResult{applied, conflict, skipped, coverage, capability_id, root, cancelled}`（`rollback.py:176-195`），conflict 带 `reason` ∈ `no_delta/guard_mismatch/verify_failed/<CUI code>`（`rollback.py:306-320, 344-364`）。

### ③ 延迟
**实时**。`_audit` 以 `sync=True` 写（`rollback.py:412`），`write_session` 的 op 帧同样 `sync=True`（`runtime.py:572`），触发即落盘。

### ④ 可回放性
**是（已确认）**。`journal.log` 为定长帧 + SHA-256 链（`seq/prev_hash/hash`，`journal.py:7, 389-393`），可离线 `scan_frames()`/`Journal.recover()` 重放并从 `kind="rollback"` 帧重建 applied/conflict/skipped/coverage（`journal.py:135-186, 274-346`）；`operation status()/freshness` 亦可复算。限制：只能回放「回滚做了什么」，不含触发者身份。

### ⑤ 证据列表（file:line）
- `modules/模块14_崔判官系统/cui/core/rollback.py:242` `execute()`
- `modules/模块14_崔判官系统/cui/core/rollback.py:306-320` guard_mismatch 判定
- `modules/模块14_崔判官系统/cui/core/rollback.py:355-364` verify_failed 判定
- `modules/模块14_崔判官系统/cui/core/rollback.py:386-424` `_audit` → journal + telemetry
- `modules/模块14_崔判官系统/cui/core/runtime.py:1992-2023` `rollback()`
- `modules/模块14_崔判官系统/cui/core/runtime.py:2005` `write_session("rollback")`
- `modules/模块14_崔判官系统/cui/core/runtime.py:555-589` `_append_op/_finish_op`
- `modules/模块14_崔判官系统/cui/core/runtime.py:2818-2821,2833,2838` `status()`
- `modules/模块14_崔判官系统/cui/core/journal.py:7,135-186,274-346` 帧/链/recover
- `modules/模块14_崔判官系统/cui/api.py:1235,1480,1492-1503` API 回滚与 receipt
- `modules/模块14_崔判官系统/cui/cli.py:296`、`cui/compat.py:244`、`track_a/runtime.py:318` 入口
- `modules/模块14_崔判官系统/cui/adapters/fs/storage.py:1-5,71-72` 落盘路径

### ⑥ 缺失埋点
- **文件级**：`cui/core/rollback.py`（`_audit`）、`cui/core/runtime.py`（`_append_op`/`rollback`）。
- **字段级**：journal `kind="rollback"` 帧与 `op.started/finished` 帧增加 `actor`（human/agent）+ `initiator`（session_id/agent_id/CLI）；`RollbackResult` 增加 `actor`。
- **估算工作量**：S（~1–2 处签名透传 + 1 字段；无契约破坏，向后兼容新增字段）。

### ⑦ 风险备注
回滚「做了什么」可实时读且可离线回放；但**触发者（人类/agent）不可区分**，且回滚记录只含 path+hash，无法直接关联原始工具错误上下文——若下游训练/自验证需「谁回滚、为何回滚」，当前信号不足。

---

## 信号2 · 校验失败 / hash 不符 / 测试挂

按三层拆：**(A) runtime.verify fail-closed hash 比对**、**(B) 持久完整性（journal/checkpoint 链）**、**(C) 测试工具结果落点**。

### ① 可得性
**部分可得（未闭合）**：
- `runtime.verify()` 返回值层面：**现在就能读**（fail-closed，结构完整）。
- 生产发布链路：**只剩 boolean `verified`**（结构化 `hash_mismatch/missing/missing_content` 被丢弃）——细节不可读，需加埋点。
- 持久完整性错误（journal/checkpoint 链破）：**现在就能读**（异常码 + `JournalRecovery`/`CheckpointRecovery` 暴露于 `status()`）。
- 「测试挂」：模块3 台账 `execution_failed` / `human_rejected` / `recovery_required` **现在就能读且可回放**；测试层 hash/verify 粒度 **未找到** 独立落账（见 ⑥）。

### ② 读取方式（字段 / 文件 / API）
**(A) runtime.verify（fail-closed hash 比对）**
- `runtime.verify(paths)`（`cui/core/runtime.py:2025-2073`）返回 `{ok, hash_mismatch[], missing[], missing_content[], checked, code}`；`ok = not(hash_mismatch or missing or missing_content)`（`runtime.py:2067`）；内容 CAS 可达/内容哈希校验 `_content_reachable`（`runtime.py:2092-2110`，fs CAS 走 `get()` 校验 `user cite CUI-E-203`）。
- 兼容层逐路径视图：`compat.verify()` → `[{path, ok, reason ∈ hash_mismatch/missing/missing_content, missing_content}]`（`cui/compat.py:203-233`）。
- Merkle 树校验：`RootTree.verify()` → `{ok, checked, missing, hash_mismatch, decode_error, root_hash}`（`cui/root/tree.py:2214-2253`）。
- **生产消费（关键）**：`CheckpointProducer` 发布后回读 `runtime.verify`，`verified = bool(report.get("ok"))`，异常记 `_note("verify_failed", ...)`（`cui/producer.py:1065-1077`）。`verified` 进入 `PublishResult.to_dict`（`producer.py:302`）→ `snapshot()`（`producer.py:455-465`）→ `--report` JSON（`modules/模块0_核适配层/u0_cui_producer.py:501-506`）。**`hash_mismatch/missing/missing_content/checked` 明细在此处被丢弃（`producer.py:1074-1075`）。** 发布失败落 `_dropped` + `publish_failed` 记录（`producer.py:1119-1138`）。

**(B) 持久完整性**
- checkpoint digest 不符：`CheckpointStore._parse_line` 抛 `ValueError("checkpoint digest mismatch")`（`track_a/checkpoints.py:145-147`）→ `recover()` 置 `torn=True`、`root_matches`、`code="CUI-E-306"`（`track_a/checkpoints.py:82-110`）；`audit()` 暴露 `last_digest/root_hex/recovery`（`track_a/checkpoints.py:125-133`）。
- journal 帧 CRC/hash 不符：`CUI-E-301/302/303`（`cui/core/journal.py:163-170, 304-324`），`JournalRecovery{torn,code,...}`（`journal.py:337-346`）；`scan_frames`（`journal.py:135-186`）。
- ROOT 指针回退：`runtime.status().root_pointer.rollback`（`runtime.py:2818-2821`；赋值点 `api.py:538` `"older_checkpoint"`）。
- timeline 内容哈希不符：`get_content` 校验 `sha256(data)==oid`，不符抛 `CUI-E-203`（`cui/timeline/service.py:1705-1707`）。

**(C) 测试工具结果落点**
- 模块3 上交台账 `modules/模块3_控制面闸门/data/submission_events.jsonl`：实读 `execution_failed=148`、`human_rejected=66`、`recovery_required=11`、`execution_succeeded=223` 等；被适配器归一：`_classify` 把含 fail/error/reject/conflict → `action.failed`（`cui/adapters/eurekaagent/events.py:55-71`，`:65`），读两台账（`events.py:1-13,124-164`）。
- 模块1 台账 `modules/模块1_治理事件日志/data/events.jsonl`：实读仅 `permission_裁决`，**无** verify/hash/rollback 事件（不是本信号通道）。
- 工具层 `tool.result` 失败：`normalize_event` 把 `ok is False`/`error_code` → `status="error"`（`cui/producer.py:194-195`）→ `_register_after_error` 记 `degraded "tool_error:%s"` / `"tool_error_after_change:%s"`（`producer.py:838,847`）；`degraded` 入发布记录字段（`producer.py:1103`）并降级 coverage（`producer.py:1002-1007`）。**注：`tool.failed` 事件类型本身未在 normalize 处理（落到 "other"）；核 sqlite/opencode.log 的 tool.failed 证据在模块14 之外（见 AGENTS §4.7，未触碰核）。**
- 模块14 证据（离线物证，非运行时日志）：`evidence/cui/verify/redteam.json` 的 `"status":"verified"` 是探针状态；`test_reports/f38/f38b_w10_faults_reverify_*/run_manifest.json` 内含完整 `verify()` dict（`ok/hash_mismatch/missing/missing_content/checked`，如 `:140-149`），证明 verify 结构真实存在但仅落入测试报告产物。

### ③ 延迟
- `runtime.verify`：**实时**（同步返回）。
- producer `verified`：**批 / run-scoped**（发布后同轮计算，落 `--report` 或内存 snapshot）。
- journal/checkpoint 完整性：**仅事后**（`recover()/status()` 时读）。
- 模块3 `execution_failed`：**实时追加**（append-only 台账）。

### ④ 可回放性
- **部分可回放（未闭合）**：journal/checkpoint 的 `seq/hash` 链与 `action.failed` 台账可离线重放；但 producer 只落 `verified` 布尔，`hash_mismatch` 路径清单不落盘 → **无法离线回放「哪些路径 hash 不符」**（除非 `--report` 已保存，且报告本身也不含明细）。

### ⑤ 证据列表（file:line）
- `modules/模块14_崔判官系统/cui/core/runtime.py:2025-2073` verify（`ok` fail-closed @2067，`hash_mismatch` @2056，`missing_content` @2062/2092-2110）
- `modules/模块14_崔判官系统/cui/compat.py:203-233` 逐路径 verify 视图
- `modules/模块14_崔判官系统/cui/root/tree.py:2214-2253` Merkle verify
- `modules/模块14_崔判官系统/cui/producer.py:1065-1092` 生产消费 verify；`:1069` verified=False；`:1074-1075` 只取 ok；`:1077` `_note("verify_failed")`；`:302` to_dict
- `modules/模块14_崔判官系统/cui/producer.py:1119-1138` publish_failed/`_dropped`
- `modules/模块14_崔判官系统/cui/producer.py:194-195,838,847,1002-1007,1103` tool error → degraded/coverage
- `modules/模块14_崔判官系统/track_a/checkpoints.py:145-147,82-110,125-133` digest mismatch / recover / audit
- `modules/模块14_崔判官系统/cui/core/journal.py:163-170,304-324,337-346` 链破异常与 recovery
- `modules/模块14_崔判官系统/cui/core/runtime.py:2818-2821,2833` status root_pointer/journal.recovery
- `modules/模块14_崔判官系统/cui/timeline/service.py:1705-1707` `CUI-E-203`
- `modules/模块14_崔判官系统/cui/adapters/eurekaagent/events.py:55-71,124-164` 台账归一 `action.failed`
- `modules/模块14_崔判官系统/cui/adapters/fs/storage.py:71-72` journal.log/checkpoints.jsonl
- `modules/模块0_核适配层/u0_cui_producer.py:501-506` `--report` 落盘

### ⑥ 缺失埋点
- **文件级**：`cui/producer.py`（发布 verify 明细 + tool error 独立事件）、`cui/core/rollback.py`（actor，与信号1共用）、新增一个统一「校验失败事件」持久 sink（当前散落 journal.recovery / producer report / 模块3 台账）。
- **字段级**：
  1. `PublishResult` / checkpoint record / `--report` 增加 `verify` 明细字段 `{hash_mismatch[], missing[], missing_content[], checked}`（当前只有 `verified:bool`）。
  2. `normalize_event` 识别 `tool.failed`（或工具 `status="error"`）→ 落独立 `kind="tool_error"` 事件（含 `tool/call_id/error_code/status`），而非仅 `degraded` 字符串。
  3. 模块3 台账 `execution_failed` 增列 verify/hash 粒度（若确需与 CUI hash 对账）。
  4. 测试挂（pytest 非零/超时）目前**未找到**接入任何运行台账的通道（仅有 `test_reports/**` 离线产物）——如需运行期可观测，需新增测试结果 → 台账桥（M）。
- **估算工作量**：字段 1 = S；字段 2 = M（normalize + feed + 记录）；字段 3 = M（涉跨模块台账，需协同）；字段 4 = M/L（新增通道）。

### ⑦ 风险备注
`verified` 语义是 **fail-closed**（`ok` 任一不符即 False @`runtime.py:2067`，含 CAS 内容哈希 `CUI-E-203`），这点成立；但生产链路把结构化 `hash_mismatch` 明细丢弃，只剩布尔，导致「哪条路径 hash 不符、是否 CAS 内容损坏」不可读、不可离线回放，训练/自验证信号弱。模块3 `execution_failed` 可读可回放但无 hash/verify 粒度；测试挂目前无运行期落账。

---

## 三值汇总（不宣称闭合）
- 信号1 回滚执行：**已确认**（可读/可回放）＋ **未闭合**（触发者身份缺失）。
- 信号2 校验失败/hash：runtime 层 **已确认**；生产持久化明细 **未闭合**；测试挂运行期落点 **当前不可判定 / 未找到**（已检索模块1/模块3 台账、producer、track_a/checkpoints/journal、timeline；仅 `test_reports/**` 离线产物存在）。
