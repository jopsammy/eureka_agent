# Stage2 治根中层 · 交付报告（BP-1 / BP-2 / D2）

> 元纪律 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）与 `mdlt-machinery` 已逐节点召回；
> 三片叶子委派 prompt 均逐字含召回块。判定值 `PASS / FAIL / BLOCKED / UNDECIDABLE`；结论以证据文件为准。
> 角色：中层（组级契约 / 调度 / 整合 / 验收），**最终验收归 leader / 人类**。

---

## 〇、最终四值（clean-env 默认路径，唯一入口 adapter）

**最终整轮**：`test_reports/f702/release/stage1_layer/runs/run-20261128T171107Z/`（dev-155，full 生命周期）

| case | 四值 | 证据 |
|---|---|---|
| `gate_default_path` | **PASS** | `gate_default_path/script/result.json` |
| `e2e_golden_path` | **PASS** | `e2e_golden_path/script/result.json`（R1–R7 全绿） |
| `inv_suite` | **PASS** | `inv_suite/script/result.json`（INV-1..5 `pair_ok` 全 true） |
| `e2e_restart_reload` | **PASS** | `e2e_restart_reload/script/result.json`（**XR1–XR5 全 PASS**） |

`default_path_green=true`；`cleanup.ports_released=true`；`restart.relaunch_status=ready`；avail 收尾 12.2GB。

修复前基线（Stage1）：`runs/run-20261128T162131Z/e2e_restart_reload` = **FAIL**（XR1/2/3/5 FAIL，XR4 PASS，breakpoint `kernel_restart_session_discovery_loss`）。

---

## 一、BP-1（P0）根因确证 → 修了什么

### 确证（静态 file:line + 运行时）

- `session/router.py:1350 list_sessions` 仅内存 `_meta` + `discover_shard_sessions()`；`session/execution.py:2383` shard 侧同样只列内存 `_sessions`。
- `session/router.py:364 _meta_of` 在 meta 缺失时抛 404；`state()`（原 :1097）与 `messages()`（原 :1237）首行即调用 → 重启/淘汰后必 404。
- readmodel 能力完整（`readmodel/projector.py` `catch_up()` 首调即建 `rm_*` 并物化；`readmodel/query.py` 有 `list_sessions/list_messages/get_state`），但此前只接 `list_sessions_start`（带 `start=`）。
- 运行时：修复前实例 truth DB **无 `rm_*` 表**；修复后 `rm_session=11 / rm_message=22 / rm_part=11 / rm_terminal=11 / rm_watermark=11`（`test_reports/instances/dev-155/kernel-data/truth_eureka.db`）。

### 改动（`modules/模块i_EurekaProkaryon/session/router.py`）

| 位置 | 改动 |
|---|---|
| `:1097 state()` | 内存 meta 缺失 → `_durable_state_frame()` 只读回落；**不调 `_recover`**（读路径不写终态）；`EUREKA_ROUTER_READMODEL=0` 走旧路径。 |
| `:1247 _durable_created_event()` / `:1258 _durable_created()` | 账本首事件 `session.created` 判定（异常按不存在，不反噬）。 |
| `:1261 _meta_for_read()` | 读路径 meta：内存/发现优先；缺失按账本出生事实 + `readmodel_state` 合成只读 meta（`shard_id=""`, `recovered_from="durable"`）。 |
| `:1307 _durable_state_frame()` | `readmodel_state` 优先 → 同形 17 键 frame；不可用按账本事件构造；无 durable 事实仍 404。 |
| `:1389 messages()` | meta 缺失不再直接 404：无 durable 事实才 404，有则走既有 `_replay_messages`（readmodel 优先/原始重放兜底）。 |
| `:1513 list_sessions()` | 先 `_readmodel_list_sessions(..., start=0)` 全量 durable；None 才回落旧内存路径。 |

### 红先证（叶 A，单测）

- RED（改前）：`3 failed, 1 passed` — `list_sessions` 返回空、`state(durable_only)` / `messages(durable_only)` 均 404。
- GREEN（改后）：`5 passed`。回归 `test_r3_list_start_wiring.py` 19/19；旁系 44 例全绿。
- 中层独立复跑：`test_f702_rootfix_durable_read.py` + `test_r3_list_start_wiring.py` = **24 passed**。

### 验收

重启后 `XR3_kernel_persist`：`a_listed=true / b_listed=true / a_msgs=2 / b_msgs=2`；`/session/{id}/message` 重启后可读（修复前 `a_listed=false / a_msgs=0`）。

---

## 二、BP-2（P1）隔离实例会话目录串扰

### 根因
`cherry…/workspaceSessionDirectory.ts:122` 恒返回 `<workspaceKey>/.eureka/sessions.index.db`，不感知实例 → full/offset 实例共用 repo 根全局目录（实测 5457 行、含他实例 id）。

### 改动（单文件）
`workspaceSessionDirectory.ts`：`:127 instanceDirectoryScope()`（tag 非 `dev-default` 优先；否则 offset≠0 → `offset-<N>`；默认 `''`）、`:135 workspaceEurekaDir()`、`:144 workspaceDirectoryPath()` / `:149 workspaceLegacyJsonlPath()` 接入 scope。默认实例（无 env / `dev-default` / offset=0）路径逐字不变。

### 红先证
`workspaceSessionDirectory.test.ts` 改前 3 failed（隔离三例）→ 改后 **20/20 passed**；中层独立复跑 20/20（`--project main`，vitest v3.2.4）。

### 运行期证据（真实例）
- 实例目录 `D:\eureka_agent\.eureka\instances\dev-155\sessions.index.db`：12 行，`workspace_key` 全为 `d:/eureka_agent`，最新行 `created_at=2026-11-28T17:12:34Z`、`agent_session_id=ses_zoemyeqv…`（本实例）。
- repo 根 `.eureka/sessions.index.db` mtime 仍为 **2026-11-27T13:00:24**（本轮全部 run 未写它）。

---

## 三、D2 提交账本跨进程写锁

### 根因
`submission_store.py:452 _append` 用进程内投影算 `sequence`，仅 `threading.RLock`，无跨进程互斥、不复核磁盘尾部。

### 改动（`modules/模块3_控制面闸门/submission_store.py`）
`:459 _interprocess_write_lock()`（win32 `msvcrt.locking` / POSIX `fcntl.flock`，`<events>.lock`）、`:489 _durable_tail()`、`:536 _accepted_content_hash()`、`:542 _realign_projection()`、`:548 _append()` 重写为「跨进程锁 → 磁盘真实尾部复核 → 幂等/迁移/版本 → append+fsync → 本地投影对齐」。

### 红先证（叶 C，诚实复现）
- 旧代码真复现：8 路并发 dispatch → `[1,2,3,4,4,4,4,4]`（4 条重复 seq=4）。
- 新代码 no-op 锁臂：进程内 4 条重复；**跨进程 3 子进程复现 3 条重复**（`[1,2,3,4,4,4,5,5,6]`）。
- 真锁臂：进程内 8×3 阶段、跨进程 2 子进程×5 次 → `sequence` 严格 `1..6` 连续唯一、终态 `execution_succeeded`、`repairs=0`。
- 中层独立复跑：既有 6 例 + 新 5 例 = **11 passed**（27.9s）。

---

## 四、测试装置健壮性（非产品判据弱化）

| 问题（本轮实证） | 修法 | 是否弱化判据 |
|---|---|---|
| XR1 重启后列表尚未异步加载即断言（Stage1 假红） | `case_e2e_restart.py:128` 有界等待 A/B 行出现（≤25s） | 否，仅就绪等待 |
| XR2 行未渲染时只点一次 → 永远进不了 A | `case_e2e_restart.py:142 load()` 有界重试点击（≤30s） | 否，nonce/anchors/banner 断言不变 |
| A 回合后「添加会话」偶发不可点 → fallback 把 B 注入旧终态会话（R4 假红） | `case_e2e.py:121 _fresh_session()`：等按钮可点 + 要求真实 add 点击成功（≤3 次） | 否，B 仍须真 nonce 回合 |
| dev userData 跨 run 持久 u6 队列，固定 `question_id` 再 dispatch 被忽略 → 串旧 session 戳（R6 / INV-2 假红） | `case_e2e.py:63/345`、`case_inv.py:100/` 加唯一 `_utag` 后缀 | 否，DOM/隔离断言不变 |
| 停机后立即 relaunch 偶发 `WinError 5`（`start_dev_state.json.tmp` replace） | `run_stage1.py` 重启前静置 5s + 失败 10s 后单次重跑 | 否，BLOCKED 仍是 BLOCKED（只给 infra 一次重试） |

---

## 五、整轮演进（红→绿，非单次侥幸）

| run | gate | e2e | inv | e2e_restart | 说明 |
|---|---|---|---|---|---|
| `162131Z`（Stage1 基线） | PASS | PASS | PASS | **FAIL** | BP-1 真断点 |
| `164816Z` | PASS | UNDECIDABLE | UNDECIDABLE | 未跑 | 装置 add 点击失败（B 未建） |
| `165935Z` | PASS | FAIL（R6 旧 u6 id） | PASS | **PASS** | BP-1 首次全绿（XR1–5） |
| `170349Z` | PASS | PASS | PASS | BLOCKED | relaunch WinError 5（infra） |
| `170708Z` | PASS | PASS | FAIL（旧 `q_inv_` id） | PASS | 装置 u6 固定 id |
| **`171107Z`（最终）** | **PASS** | **PASS** | **PASS** | **PASS** | 全绿 |

---

## 六、残留（需人裁 / 更大架构项）

1. **BP-2 cherry 写面登记**：`workspaceSessionDirectory.ts` 未列入 `.trae/specs/s5-finalization/cherry-write-surface.md`；本次仅由 Stage2 任务书单文件授权。**建议人类补登记**（未扩写其他 cherry 文件）。
2. **readmodel `catch_up()` 成本**：plain `/session` 现每轮（50ms 节流）遍历账本；大账本首屏成本上升 → 建议后续加增量水位（`event` rowid / event_sequence 游标）。
3. **shard 侧 `execution.list_sessions`** 仍只列内存（router 已 durable，用户面不丢）；若有其他消费者直连 shard `/session` 枚举，仍需同口径修复。
4. **durable-only `state` frame**：`fencing_token=1`、executor/lease/active_message 等未投影字段显式 null（不臆造）；若消费方依赖 lease 面字段，需把 lease 只读面注入 readmodel。
5. **D2**：Windows `LK_LOCK` 约 10s 后 fail-closed 抛错（不 dup）；锁为 advisory；`_durable_tail` 每次 append 全量扫描账本（低频可接受）。
6. **`workspaceSessionIndex.ts`（旧 JSONL）** 未加实例 scope；当前 list 热路径已不读它（仅迁移/对照），若重新接回需同口径。
7. **dev 实例 userData 跨 run 持久**：本轮用唯一 id 规避；长期建议测试装置在 case 开始时显式清理 u6 持久队列。

## 七、诚实边界

- 未改 `public/`、`.trae/rules/`、`.eureka/` 规则区、其他模块；未碰共享核/桥/他实例；按自身 PID 精确起停（dev-155 端口收尾全 free）。
- BP-1 的 live 证据来自真实例重启（XR3/X2/X5），不是单测推断；BP-2 的 live 证据为实例目录行 + 全局库 mtime 未变；D2 的 dup 为真实复现（跨进程亦复现）。
- 装置修改均保持红先证/断言不变；XR3、INV-1..5 的产品断言未被放宽。
- 未跑 `pnpm lint` / 全仓 typecheck（工具链与时限约束）；BP-2 目标文件已由 vitest 编译执行，BP-1/D2 由 pytest 执行。
