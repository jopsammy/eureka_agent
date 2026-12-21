---
timestamp: "2026-12-09 23:59:00"
issue_id: "模块i-20261209-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/store.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_failed_terminal_error_code.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/test_event.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/test_outbox.py"
affected_modules: ["模块i"]
---

# 模块i · shard 生命周期与 run_failed 归因

> 写面：仅 `modules/模块i_EurekaProkaryon/**`。不改 `public/**`、不改模块0、不改 cherry、不重启共享核/桥/实例。

## 第一章 问题分析

### 1.1 问题现象（已证实事实）

核真相库 `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（只读 `mode=ro`）实测：

- GN-004 子会话 `ses_afovs7hkrjaql73ammyp5xq7`、root `ses_etnv4wmvnarga5hxx5os3lcf`
  的 `session.terminal` 均为 `reason=failed`、`error_code=null`、`cause=run_failed`、
  `failed_shard_id=shard-1`、`executor_shard_id=shard-1`、`final_message_id=null`。
- 两条 failed 终态写入时刻 = `2026-12-09 23:29:04.859` / `23:29:05.128`。
- GN-004 在失败前 `seq 2153-2163`（23:29:01.267–23:29:04.592）持续写 `part.reasoning.delta`
  （fencing_token=46），即**失败前 0.27s 该会话仍在飞、shard 仍在落事件**。
- `failed_shard_id` 字段仅由 `session/router.py::_recover` 写入（`_fail_locked` 从不设置该字段），
  故本次两条 failed 终态**不是** `_fail_locked` 产出，而是 `_recover`（检测到 shard dead）产出。
- 该会话随后被重放到 `shard-8`（`aep_lease`：GN-004 于 23:29:04.970 acquire `exec-shard-8`，
  root 现 host 在 `exec-shard-8`）。
- `aep_lease` 中 shard-1 仍累积 366 条 `active` 陈旧租约（跨多日未释放）——独立陈旧账问题，非本次直接成因。

### 1.2 影响范围

- 核侧所有 `reason="failed"` 终态的可归因性：现存在 `error_code=null` ⇒ `cause` 兜底为
  `run_failed`，消费方（UI/对账/诊断）无法区分「真失败原因」与「占用缺码」。
- shard 生命周期：shard dead（真死亡或粘性误判）→ `_recover` 无差别写 failed 终态，
  可能切断仍在飞的回合（本次 GN-004 失败前 0.27s 仍在流式）。

### 1.3 根因分析

**A 层（确定缺陷，可修）**：

1. `session/execution.py::_fail_locked`（4391）调用 `_terminate_locked(sess, "failed")`
   **未传 `error_code`**；`_terminate_locked`（4400）仅对 `interrupt_id is not None`
   走 `_assert_terminal_contract`（4410-4411），故内部 failed 路径绕过「failed⇒目录码」硬契约，
   以 `error_code=None` 落账。
2. `session/router.py::_recover`（2810-2824）在 shard dead 时调用
   `port.request_terminal(reason="failed", failed_shard_id=...)` **未传 `error_code`**。
   这是本次观测到的两条 failed 终态的**直接生产者**。
3. `event/store.py::_terminal_cause`（165-168）对 `failed` + 空 `error_code` 兜底返回
   `"run_failed"`，**掩盖**了「缺 error_code」这一契约缺口（而非显式失败）。

**B 层（shard 生命周期根因）**：

- 机制链条（已定）：`router.state()`/prompt 读路径 → `_shard_dead(meta)`
  （`pool.refresh()` + `meta.shard_id ∈ pool.dead_shards()`）→ `_recover(meta)` →
  以在飞 active lease 的 token 写 `reason=failed` 终态 → 释放旧 lease → 重放至新 shard。
- dead 的两条来源（代码已核）：① `pool.refresh()` 检测 `proc.poll() != None`（进程真退出）；
  ② `session/router.py::_http`（584-607）连接层失败且 `pool.shard_serviceable()`（进程存活 +
  `/healthz` 通过）返回 False → `pool.mark_dead()`。`mark_dead` 为**粘性**（无复活路径），
  一次瞬时失败即永久判死。
- scale_up 机制核查：`autoscaler.run_once` scale_up → `pool.scale()` → `spawn_shard()`，
  仅 `Popen` 新进程（`--port 0` 随机端口）并 `assign_process(job, new_pid)`；
  `_ensure_job` 每 Pool 只建一次 job；**scale_up 不 remove/stop/drain 既有 shard**（代码无该路径）。
  ⇒ 扩容本身不会机械杀死 shard-1。
- busy-defer 仅存在于 `shrink_to`（缩容路径，217-267）；scale_up 无 busy 概念（只加不杀）。
  shard dead 的 `_recover` 路径也**无 busy-defer**：它无差别对 dead shard 上所有会话写 failed 终态。
- **当前不可判定项**：shard-1 在 23:29:04 前后究竟是「进程真崩溃」还是「瞬时 healthz 超时 +
  粘性 mark_dead 误判」。可用证据：失败前 0.27s 仍在流式（倾向进程尚存活），但 shard stderr
  被 `_start_stderr_drain` 读到即丢弃（`pool.py:616-630`），无 per-shard 退出日志，无法据现存
  artifact 判定；不臆测为结论。

**是否需人类裁决**：B 层的「根修」（如：`_recover` 对在飞会话先 drain 再回收 / 对可服务但被
粘性判死的 shard 加复活 / healthy-probe 去粘性）会触及 shard 路由 / 恢复语义（契约级），
按要求**不在此叶强推**，以闸门包交回；本叶交付 A 层确定修复。

## 第二章 修复方案

### 2.1 A 层（本叶实施）

1. `execution.py`
   - 新增 `_catalog_code_for_failure(code)`：`code` 已在 `TERMINAL_ERROR_CODES` 则原样返回，
     否则统一映射到目录内 `TX_UNAVAILABLE`（`SAFETY_ERROR_CODE_RESOURCE`），**不新造码**。
   - `_fail_locked`：传 `error_code=_catalog_code_for_failure(exc.code)` +
     `error_details={"source_code": exc.code}`（保留真实失败语义供取证，不伪装成功）。
   - `_terminate_locked`（唯一终态写路）：`reason=="failed"` 且 `error_code` 空/None 时补
     `TX_UNAVAILABLE`（兜住 `_ensure_turn_terminal` 等去码路径）；**不覆盖**已有非空码
     （保留 model_* 等既有一命名空间，其目录化迁移仍按注释登记为契约 owner/s0601 残余）。
2. `router.py::_recover`：`port.request_terminal(... reason="failed", error_code="TX_UNAVAILABLE",
   error_details={"cause":"shard_dead","failed_shard_id":failed_shard})`（dead shard = 依赖不可读）。
3. `event/store.py::terminal`：`reason=="failed"` 且 `error_code` 非非空 str ⇒ 显式
   `EUREKA_BAD_REQUEST`（fail-closed，结构上保证不再产出 `error_code=null` 的 failed 终态）；
   `_terminal_cause` 注记该兜底在本守卫下对 failed 不可达。

### 2.2 替代方案与否决

- 仅在 `_recover` 补码：不能覆盖 `_fail_locked`/`_ensure_turn_terminal`，且无 store 结构兜底 →
  否决。
- 在 `_terminate_locked` 把所有非目录码（含 model_*）都转 `TX_UNAVAILABLE`：会使既有
  `test_a1_model` 的 `model_timeout` 等断言失效且属契约命名空间迁移（需 s0601）→ 本叶不做，
  保留为登记残余。
- 强行改 shard 恢复/复活语义：属 B 层架构分叉，按要求返回闸门包，不在此叶实施。

### 2.3 风险评估

- store 守卫使「failed 无码」从静默落账变为显式 400：任何遗漏调用点会立即暴露（fail-closed），
  已核生产 failed 写入点仅 `_fail_locked`/`_ensure_turn_terminal`/`_recover`/cascade（cascade 已带码）。
- `_fail_locked` 映射不改变 `reason`（仍 failed），不伪装 completed。

## 第三章 实现步骤

- [x] 1. `execution.py`：新增 `_catalog_code_for_failure`；改 `_fail_locked`；`_terminate_locked` 补空码。
- [x] 2. `router.py::_recover`：补 `error_code`/`error_details`。
- [x] 3. `event/store.py::terminal`：failed 缺码 fail-closed 守卫 + `_terminal_cause` 注记。
- [x] 4. 新增 `session/test_failed_terminal_error_code.py`（RED/GREEN）。
- [x] 5. 更新既有 `event/test_event.py:524`、`event/test_outbox.py:476` 的 failed 调用补码。
- [x] 6. 运行目标测试 + 相邻回归。

## 第四章 预期效果

- **验证方式**：修前运行新测试断言 `error_code is None`（RED）；修后断言为目录内 `TX_*`（GREEN）；
  并跑相邻回归确认 model_* 既有语义未被破坏。
- **回滚方案**：仅本文件 3 处 + 测试；回滚即恢复 `_fail_locked`/`_recover` 无码调用与 store 无守卫。

## 结果记录

### A 层 · 实际修改（file:line + diff 语义）

1. `modules/模块i_EurekaProkaryon/session/execution.py`
   - 新增 `_catalog_code_for_failure(code)`（约 547-556）：目录内码原样返回，其它命名空间（`EUREKA_*`）
     → `TX_UNAVAILABLE`（复用 `SAFETY_ERROR_CODE_RESOURCE`，不新造码）。
   - `_fail_locked`（4418-4429）：`_terminate_locked(sess,"failed", error_code=_catalog_code_for_failure(exc.code),
     error_details={"source_code": exc.code})`；reason 仍 failed（不伪装 completed），原码留 details。
   - `_terminate_locked`（4443-4447）：`reason=="failed"` 且 error_code 空/None ⇒ 补 `TX_UNAVAILABLE`
     （兜 `_ensure_turn_terminal` 等去码路径）；已有非空码（含 model_*）原样保留。
2. `modules/模块i_EurekaProkaryon/session/router.py::_recover`（2821-2830）
   - 写 failed 终态时补 `error_code="TX_UNAVAILABLE"` + `error_details={"cause":"shard_dead","failed_shard_id":...}`。
3. `modules/模块i_EurekaProkaryon/event/store.py`
   - `terminal()`（约 715-721）：`reason=="failed"` 且 error_code 非非空 str ⇒ `EUREKA_BAD_REQUEST`
     （structural fail-closed，结构上杜绝 null error_code 的 failed 终态）。
   - `_terminal_cause`（165-172）注记：failed 的 `run_failed` 兜底在本守卫下不可达。

### A 层 · 测试证据（RED → GREEN）

新增 `session/test_failed_terminal_error_code.py`（4 例，进程内 FakeEventPort/逻辑 Pool，不含 dev/真核/桥/live）：

- `test_fail_locked_maps_execution_error_to_catalog_code`：`_fail_locked(EUREKA_SHARD_DOWN)` →
  `error_code="TX_UNAVAILABLE"`、`error_details.source_code="EUREKA_SHARD_DOWN"`。
- `test_terminate_locked_failed_without_code_defaults_to_catalog`：`_terminate_locked(failed)` 无码 → 目录码。
- `test_recover_writes_failed_terminal_with_catalog_code`：模拟 shard-1 判死 + 在飞流式事件，
  `RouterService._recover` → terminal `reason=failed, failed_shard_id=shard-1, error_code=TX_UNAVAILABLE`
  （**本次事故直接生产者路径**）。
- `test_store_rejects_failed_terminal_without_error_code`：store 对 failed 缺码抛 `EUREKA_BAD_REQUEST`；
  带 `TX_UNAVAILABLE` 正常落账且 `cause="TX_UNAVAILABLE"`（非 run_failed 兜底）。

**RED（修前）**：`python -m pytest session/test_failed_terminal_error_code.py -q` →
`4 failed`（4 例均因 `error_code is None` / store DID NOT RAISE）。
**GREEN（修后）**：同一命令 → `4 passed in 0.92s`。

### 相邻回归（全部 PASS）

- `event/`（全）：`86 passed in 10.62s`。
- `session/test_execution.py` 定向 5 例（cascade failed / exactly-once / override 契约 / no post-terminal /
  invalid terminal_reason）：`5 passed`。
- `session/test_a1_model.py` 7 例（model_http_500 / model_timeout / credential_missing / stream_incomplete /
  tool_dispatch_exception / tool.call append fail / ensure_turn_terminal 兜底）：`7 passed`
  —— **证明 model_* 既有命名空间未被本改破坏**。
- `session/test_execution.py::test_kill_one_shard_fail_closed_and_isolated` + `test_e2e_gateway_roundtrip`：
  `2 passed`（真进程 shard dead → terminal measured failed）。
- `session/test_terminal_route.py` + `test_f702_yellow_kernel_semantics.py` + `test_ctx_revival_write_path.py`
  + `test_router_lease_healthz.py`：`29 passed`。
- `event/test_terminal_txn.py` + `session/test_tx4_terminal_exec.py`：`34 passed`。
- `session/test_cancel.py` + `test_r15_run_contract.py` + `test_f702_kernel_safety_valve.py`：`26 passed`。
- `aep/test_autoscaler.py` + `aep/test_aep.py`：`32 passed`。
- `py_compile` 三处改动 + 新测试：`compile OK`。

### B 层 · 根因结论（机制已定，触发因当前不可判定）

**已定性机制链（证据见第一章 + 本节）**：

1. 两条 failed 终态由 `router._recover` 产出（`failed_shard_id=shard-1` 仅此路径写入；
   executor_shard_id=shard-1；以在飞 active lease token 写；随后重放至 shard-8）。
2. `_recover` 由 `_shard_dead(meta)` 触发，散布于 router 8 处会话触达路径（bind_agent/prompt/state/…
   730/781/807/846/893/936/1387/2747）；一旦 `meta.shard_id ∈ pool.dead_shards()` 即为真。
3. `dead` 的两条来源：① `pool.refresh()` 见 `proc.poll()!=None`（进程真退出）；
   ② `router._http` 连接失败 + `pool.shard_serviceable()` False ⇒ `pool.mark_dead()`。
   **`mark_dead` 粘性**：全池无 `dead=False` / `mark_alive` / revive（已 grep 证实）⇒ 一次失败即永久判死。
4. `_recover` **无 busy-defer**：对 dead shard 上所有会话无差别写 failed 终态（本次 GN-004 失败前
   0.27s 仍在写 `part.reasoning.delta`，ft=46；终态 ft 同为 46 = 在飞 active lease）。
5. 扩容路径核查：`autoscaler.run_once` scale_up → `pool.scale()` → `spawn_shard()` 仅 Popen 新进程
   （`--port 0` 随机端口）+ `assign_process(job,new_pid)`；`_ensure_job` 每 Pool 只建一次；
   **scale_up 不 remove/stop/drain 既有 shard**（代码无该路径）⇒ 扩容本身不机械杀死 shard-1。
   busy-defer 仅存在于 `shrink_to`（缩容）；scale_up 无 busy 概念。

**当前不可判定（不臆测）**：shard-1 在 23:29:04 前后是「进程真崩溃」还是「瞬时 healthz 超时 +
粘性 mark_dead 误判」。支持倾向「误判」的旁证：失败前 0.27s 仍在流式落事件；但 `_start_stderr_drain`
把 shard stderr 读到即丢（`pool.py` 616-630），无 per-shard 退出日志，现存 artifact 无法据以定性。
**已排除**：本次不是 `_fail_locked` 产出（无 failed_shard_id）；不是 scale_up 主动回收（代码无此路径）；
不是模型层错误（terminal 无 model_* 码，且为 `_recover` 形）。

**是否需人类裁决 = 是（B 层闸门包，未强推）**：见下方残余。

### 残余 / 未闭合项（三值）

1. **B 根修（shard 恢复语义）** = 当前不可判定 + 待人类裁决。候选（属架构/契约面，本叶不实施）：
   - **选项 A（推荐）**：`_recover` 写 failed 前先 `pool.shard_serviceable()` 二次确认；进程存活且
     `/healthz` 通过则**不写 failed、不改终态**（复活/跳过），仅确不可服务才 recover。需 pool 新增
     复活语义（router 恢复语义变更）。
   - **选项 B**：`mark_dead` 去粘性（一次成功 healthz 探测可复活）+ `_recover` 前重探。改 pool 语义。
   - **选项 C（低风险取证增强）**：shard stderr 落盘 + 退出/重生日志（不改语义），供下次归因真死/误判。
   影响面：`session/router.py`、`aep/pool.py`；触及重建/冻结锚点须 s0601 + 人类批准。
2. **model_* 码目录化迁移** = 未闭合（既有登记残余；需契约 owner 走 s0601；本叶只保证 failed 非空，
   未把 model_* 转 TX_*，以免破坏既有命名空间与测试）。
3. **`aep_lease` 陈旧 active 租约累积**（shard-1 366 条跨日 active）= 未闭合（独立账本清理问题，
   非本事故直接成因；建议另立小项）。
4. **未重启任何共享核/桥/实例；未写 current-note**（遵任务边界）。

### 子节点 task_id
本叶未拉起任何子节点（全部内联；无 task_id）。

---

## 裁决落地（2026-12-09 续接 · 人类裁决 A+B）

> 主线程转达人类裁决：**shard 回收根修选 A+B**。同一 task_id 续接落地，不回退上一批「failed 必带非空码
> （`_recover` 补 `TX_UNAVAILABLE` + `cause=shard_dead`）」语义。

### 落地设计

- **A（最小，先做）**：`session/router.py::_recover` 写 failed 前调用
  `pool.shard_serviceable(meta.shard_id, timeout_s=1.0)` 二次探活。
  - 探活成功（shard 实际存活/可服务）⇒ **不写 failed**、清 `meta.recovered_from`、不释放 lease、
    不改终态 ⇒ 在飞 run 继续；调用方随后抛 `EUREKA_SHARD_DOWN`（可重试语义，**不伪造 completed**），
    下一次轮询因 dead 已清而走真实 `/state` 帧。
  - 探活失败 ⇒ 沿用现有 failed 路径（`error_code=TX_UNAVAILABLE` + `cause=shard_dead`）。
- **B（去粘性）**：`aep/pool.py`
  - 新增 `Pool.reprobe(shard_id, timeout_s=...)`：无视当前 dead 标记，按「进程活（受管）+ `/healthz` 通过」
    重探；成功 ⇒ `handle.dead=False`（复活）；失败 ⇒ 保持 dead；锁外探活、回锁写状态、重复调用幂等。
  - `Pool.shard_serviceable` 改为委托同一探活并在成功时**清 dead**（去粘性）；不再因 `handle.dead`
    提前短路（避免粘性自我维持）。`mark_dead` 保持幂等（重复置 True 无副作用）。
  - **安全边界**：受管池 `proc is None` 或 `proc.poll()!=None` ⇒ 判不可服务，绝不复活真死 shard；
    只凭 `shard_serviceable`（进程活/healthz），不凭本地标记复活。

### 拟改文件（仅本叶写面）

- `modules/模块i_EurekaProkaryon/aep/pool.py`（`shard_serviceable` / 新增 `reprobe` / `mark_dead` 幂等注记）
- `modules/模块i_EurekaProkaryon/session/router.py`（`_recover` 二次探活分支）
- `modules/模块i_EurekaProkaryon/session/test_shard_recover_revive.py`（红先证 4 例）

### 测试计划（红先证）

1. shard 被 mark_dead 但 `shard_serviceable=True` → `_recover` **不写 failed**、run 可继续（修前 RED）。
2. `mark_dead` 后 `shard_serviceable=True` → `reprobe`/重探复活成功，`dead_shards()` 不再含该 shard。
3. 真死（serviceable=False）→ failed 终态仍写一次且带非空 `error_code`。
4. 重复 `_recover` / `mark_dead` 幂等，不重复 terminal。

（测试结果待执行后回填下方「裁决落地 · 测试结果」）

### 裁决落地 · 实际改动（file:line）

- `modules/模块i_EurekaProkaryon/aep/pool.py`
  - 新增 `_serviceable_now(handle, timeout_s)`（约 716-732）：不计 dead 标记的可服务判定——
    受管池 `proc is None`/`proc.poll()!=None` 判不可服务（真死恒不复活）；`port<=0` 不可服务；
    否则 `_probe_healthz`。
  - `shard_serviceable`（约 734-753）改写：不再因 `handle.dead` 短路；探活成功回锁清 `dead=False`
    （去粘性/复活），探活失败保持/置死。**真死**（受管进程缺失/退出）恒 False。
  - 新增 `reprobe(shard_id, timeout_s=...)`（约 755-762）：显式重探/复活（幂等，委托 shard_serviceable）。
  - `mark_dead`（约 895-902）：补幂等/去粘性说明（行为不变：仅置位，可被探活复活）。
- `modules/模块i_EurekaProkaryon/session/router.py::_recover`（约 2810-2841）
  - 前置 A：`pool.shard_serviceable(meta.shard_id, timeout_s=1.0)` 二次探活；成功 ⇒ 不写 failed、
    不释放 lease、`meta.recovered_from=None`、直接返回（在飞 run 继续；调用方抛可重试 SHARD_DOWN）。
    异常按不可服务 fail-closed；仅探活失败走原 failed 路径（`error_code=TX_UNAVAILABLE`+`cause=shard_dead`，
    上一批语义未回退）。

### 裁决落地 · 测试结果（红先证 → 绿）

新增 `session/test_shard_recover_revive.py`（4 例，进程内 FakeEventPort + 受控 Pool 子类）：

- **RED（修前基线）**：临时还原粘性 `shard_serviceable` + 移除 A 分支后
  `python -m pytest session/test_shard_recover_revive.py -q` → **3 failed, 1 passed**
  （用例1 可服务仍写 failed / 用例2 mark_dead 后不可复活 / 用例4 mark_dead 不可复活；
   用例3 真死写 failed 绿）。
- **GREEN（修后）**：上述改为修复版 → **4 passed in 0.34s**。
- 并存上一批 `session/test_failed_terminal_error_code.py` → 合计 **8 passed**。

相邻回归（全 PASS）：
- `aep/test_pool_concurrent_spawn.py + test_autoscaler.py + test_aep.py + test_capacity.py` → **45 passed**。
- `session/test_router_lease_healthz.py + test_f702_yellow_kernel_semantics.py + test_ctx_revival_write_path.py
  + test_question_cross_process_routing.py + test_router_rewind.py` → **27 passed**。
- **真死不误复活**：`session/test_execution.py::test_kill_one_shard_fail_closed_and_isolated`
  + `test_e2e_gateway_roundtrip` + `test_healthz_reports_real_shard_pids` → **3 passed**
  （真 kill 的受管 shard proc=None ⇒ 探活 False ⇒ 仍写 failed 终态）。
- `session/test_r15_run_contract.py + test_cancel.py + test_f702_kernel_safety_valve.py
  + test_r3_list_start_wiring.py + test_20261208_history_readmodel_priority.py + test_f702_rootfix_durable_read.py
  + test_session_status_scale.py` → **71 passed**。
- `py_compile`（pool/router/新测试）→ OK。

### 残余风险（三值）

1. **真死 vs 误判的原始触发因** = 当前不可判定（shard stderr 读取即丢，无退出日志）。A+B 已使
   「误判/自愈」不再误杀在飞 run，但无法回答 shard-1 当时是崩溃还是 healthz 瞬时超时；取证增强
   （stderr 落盘/退出日志）仍为候选 C，未实施。
2. **复活当拍的一次瞬态 409** = 已接受（minor）：`_recover` 复活后，当前调用方仍抛可重试
   `EUREKA_SHARD_DOWN`（details 的 `failed_shard_id` 用 `recovered_from or shard_id`，复活时=shard_id），
   下一拍因 dead 已清走真实帧；未改 8 处调用点以保留最小写面。
3. **未重启核/桥/app；未写 current-note**（遵任务边界）。
4. **是否还需人类裁决**：A+B 已按裁决落地；仅「取证增强 C（stderr/退出日志）」若需要，属另立小项，
   可再裁。

---

## 04:04 缩容 busy 误判（busy-defer fail-open）修复（2026-12-09 续接 · 同一 task_id）

### 证据（已证实）

- 04:04:42.9 核侧 `ses_2fe4...` / `ses_nqsyh...` 等在飞会话被写
  `session.terminal {reason:"failed", error_code:"TX_UNAVAILABLE", error_details:{source_code:"EUREKA_NOT_READY"}, cause:"TX_UNAVAILABLE"}`；
  同刻 bridge `/api/session/status` 连续 503，04:04:44.915 核 `/session/status` 恢复 200。
  用户观感：叶返回后无输出、上级停住。
- 04:16 重启后 `/healthz` `last_action: scale_down (idle_shrink) from 7 to 1` ⇒ 缩容路径真实活跃。
- **代码硬证（fail-open）**：`aep/autoscaler.py::_busy_sessions_on`
  - `sessions_on` 读失败 → `except: return []`（当“无 busy”）；
  - 单 session `state_of(sid)` 抛错 → `continue`（漏掉该 busy）。
  → `shrink_to` busy-defer 在元数据读取失败时误判“无在飞 turn”，随后 migrate/stop shard，
  in-flight 被写成 `EUREKA_NOT_READY`/failed，与 04:04 `no live shard` 2s 窗口一致。

### 落地设计（fail-closed）

- `_busy_sessions_on` 返回结构化 `_BusyProbe(busy, unknown, error)`，不再以空列表冒充“无 busy”：
  - `session_state` 不可调用 / `sessions_on` 抛错 / 单 session `state_of` 抛错 ⇒ `unknown=True`
    （记 error），**不 `continue` 静默跳过**。
- `shrink_to`：
  - busy 探测：任一 victim `unknown` ⇒ 本 tick **defer**（`reason="shrink_deferred:busy_unknown"`，
    `migration_count=0`，带 `deferred_victims`/`error`），**不 migrate / 不 stop / 不 interrupt**；
    真 busy 仍 `shrink_deferred:busy_session`（既有正语义不变）。
  - 迁移循环内 `pool.sessions_on(victim)` 抛错 ⇒ defer（`busy_unknown`，保留已迁移计数）；
    `session_state` 抛错 ⇒ defer；迁移后 `sessions_on` 复查抛错 ⇒ defer（不得吞成无 session）。
  - 不改 `scale_up`、不调资源门、不改全 idle 正常缩容。
- 安全边界：fail-closed 只让缩容“宁可少缩一 tick”，不误挡永久；真死 shard 由 pool 侧处理，本段不复活。

### 拟改文件

- `modules/模块i_EurekaProkaryon/aep/autoscaler.py`（`_busy_sessions_on` → `_BusyProbe`；`shrink_to` defer 分支）
- `modules/模块i_EurekaProkaryon/aep/test_autoscaler.py`（红先证 A/B/C/D + migration-phase 读取失败）

### 测试计划（红先证）

- A：`sessions_on` 抛异常 → 修前误缩容/stop（RED），修后 `busy_unknown` defer 且 shard 不 stop。
- B：某 session `session_state` 抛异常 → 修前漏 busy → 缩容（RED），修后 defer。
- C：真 busy → 仍 defer（既有语义不变）。
- D：全 idle → 正常缩容（不误挡）。
- 附加：迁移阶段 `sessions_on` 抛错 → defer，不 stop。

### 实际改动（file:line）

- `modules/模块i_EurekaProkaryon/aep/autoscaler.py`
  - 新增 `@dataclass _BusyProbe(busy, unknown, error)`（约 194-205）与 guard `_busy_sessions_on`
    返回结构化探测（约 208-235）：`session_state` 不可调用 / `sessions_on` 抛错 / 单 session
    `state_of` 抛错 ⇒ `unknown=True`（不再空列表冒充无 busy、不再 `continue` 漏判）。
  - `shrink_to`（约 250-360）：任一 victim `unknown` ⇒ 返回 `shrink_deferred:busy_unknown`
    （`migration_count=0`，带 `deferred_victims`/`errors`），**不 migrate/不 stop/不 interrupt**；
    迁移循环内 `sessions_on`/`session_state`/迁移后 `sessions_on` 复查抛错 ⇒ defer（保留已迁移计数）。
    文档字符串补 busy-unknown 说明；真 busy（`busy_session`）、全 idle、scale_up、资源门均未改。
- `modules/模块i_EurekaProkaryon/aep/test_autoscaler.py`
  - 新增 `_FlakyPool`（可控注入 `sessions_on`/`session_state` 抛错）+ 5 例：
    `test_shrink_defers_when_sessions_on_unreadable_fail_closed`（A）、
    `test_shrink_defers_when_session_state_unreadable_fail_closed`（B）、
    `test_shrink_defers_when_sessions_on_fails_in_migration_phase`（附加/req3）、
    `test_shrink_still_defers_true_busy_session`（C）、`test_shrink_proceeds_when_all_idle`（D）。

### 测试结果（红先证 → 绿）

- **RED（修前 fail-open 基线）**：`python -m pytest aep/test_autoscaler.py -q -k "unreadable or
  migration_phase or true_busy or all_idle"` → **2 failed, 3 passed**
  （A/B 失败：reason=`test:shrink` 且 `migration_count=1`、shard 被缩到 1；C/D/迁移阶段在
  该基线下不受影响——迁移阶段 try/except 未回退，仍 defer）。
- **GREEN（修后）**：`python -m pytest aep/test_autoscaler.py -q` → **19 passed in 1.21s**。
- 相邻回归：`aep/test_aep.py + test_capacity.py + test_pool_concurrent_spawn.py` → **31 passed**；
  `session/test_execution.py::test_kill_one_shard_fail_closed_and_isolated` + `test_e2e_gateway_roundtrip`
  + `session/test_failed_terminal_error_code.py` + `session/test_shard_recover_revive.py` → **10 passed**；
  `py_compile`（autoscaler + 测试）→ OK。

### 残余风险（三值）

1. **真实 stop 仍会丢 run（本改只堵 fail-open 误判，不等于“缩容绝不丢 run”）** = 接受边界：
   - 一旦 victim 的 `sessions_on`/`session_state` 可读且判定全 idle，缩容会正常 migrate/stop；
     若某 session 实际在飞但**池内状态滞后为 idle**（记账滞后/跨进程不同源），仍可能误缩。
     本改把“读不到”从 fail-open 改成 defer，但“读到但滞后”属 shard 状态同步面，需上层/后续项。
   - 即便真打断，`_recover`/`_fail_locked` 现已带非空 `TX_*` 归因（前两批），并有 A+B 复活兜底。
2. **busy_unknown 可能长期 defer** = 若 `session_state`/`sessions_on` 持续不可读，缩容会一直推迟
   （可观测：`defer_total`/`reason` 持续 `busy_unknown`）；这是 fail-closed 的预期代价，需监控而非
   自动降级为 fail-open。
3. **04:04 shard 恰好“no live shard” 2s 窗口** 与本次 fail-open 改动的端到端因果 = 高置信但非全量复现
   （未在真实 provider 上重放 04:04 场景）；本叶只证机制与 fail-closed 修复，未宣称整案闭合。
4. 未重启核/桥/app；未写 current-note（遵任务边界）。
5. 是否还需人类裁决：本项 fail-closed 修复无需额外裁决；「读到但滞后」与「监控 busy_unknown 持续」
   建议另立小项跟踪。




