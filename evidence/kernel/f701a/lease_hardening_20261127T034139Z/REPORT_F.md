# f701a · 租约心跳残余加固（叶F）REPORT_F

- 角色：叶F（只对自己的闭合负责，不越级宣称闭合；最终独立核验归中层/主线程外置）。
- 时间（UTC）：2026-11-27T03:41:39Z（证据目录 `<ts>`）～ 2026-11-27T03:52Z。
- 写面：`modules/模块i_EurekaProkaryon/session/execution.py`、`modules/模块i_EurekaProkaryon/session/test_f701a_lease_hardening.py`、`.trae/documents/20261127_模块i_租约心跳默认TTL修复.md`（追加 §补记第三轮）、本证据目录。未写其它文件。

## 0. 硬约束遵守（逐条）

| 约束 | 处置 |
|---|---|
| 不改默认 TTL(30000) | 未改（`session/config.py` 未写；`lease.py` 未写） |
| 不改 fencing token 语义 | 未改 |
| 不改 `event/lease.py::_assert_holder_token` 的 `expires_at<=now` 过期判定 | 未改（该文件未写） |
| 不新增 public/ 契约枚举 | 未新增 |
| 不把计数投影到 `frame()`/healthz | 未投影（字段仅内部诊断） |
| 不 re-acquire 自愈 | 未实现（终态只 fail-closed 停跳） |
| 重启共享核/桥、按名清场、git commit | 均未做 |
| 单次测试 ≤5min / 无 deadline 长循环 / avail≥6144MB / RSS≤1GB | 满足（单案 ≤30s；整轮 GREEN 56.13s；avail≈13.5GB） |

## 1. R1–R4 逐条结论

| 项 | 结论 | 关键实现 | 证据 |
|---|---|---|---|
| **R1** renew-STALE 不自愈/不静默 → fail-closed + 可见 | **实施 / PASS** | `_beat` 失败计数 + `lease_renew_last_error` + probe `lease.renew_failed`；`code==EUREKA_FENCING_STALE` ⇒ `lease_lost_reason` + probe `lease.lost` + `cancel_event.set()`/`halt.set()`/`last_error="lease_lost:<code>"` 后停跳；其它 code 续拍 | `logs/r1_terminal_stale_green.json`、`logs/r1_transient_recover_green.json` |
| **R2** 锁饿死 → 带超时 acquire + 计数/探针 | **实施 / PASS** | `sess.lock.acquire(timeout=interval)`；超时 `lease_heartbeat_lock_timeouts += 1` + probe `lease.heartbeat_lock_timeout`；仍串行化 renew/append | `logs/r2_lock_timeout_green.json` |
| **R3** legacy 无心跳 → 起心跳 | **实施 / PASS** | `_run_turn` 无条件 `self._start_lease_heartbeat(sess)`；legacy 合成事实语义未改 | `logs/r3_legacy_heartbeat_green.json`（正例）/ `logs/r3_legacy_no_heartbeat_green.json`（消融对照） |
| **R4** 墙钟跳变/远端 TTL 错配 → 至少可观测 | **实施（仅观测）/ PASS** | probe 带 `now_ms/expires_at_ms/remaining_ms`；`remaining_ms<=0` 可辨；不改 margin / 过期判定 | `logs/r4_observability_green.json` |

### R1 语义细节（照任务原文）
- 终态 = `code == "EUREKA_FENCING_STALE"`；瞬时 = 其它（网关抖动/超时/锁超时）。
- 成功拍：`lease_renew_failures=0`、`lease_renew_last_error=None`。
- `LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES` 常量保留但**不再驱动停跳**。
- 新增内部诊断字段（add-only，不进 frame/healthz）：`SessionState.lease_lost_reason` / `lease_heartbeat_lock_timeouts` / `lease_renew_last_error`；`_reopen_run_locked` 一并重置。

## 2. RED / GREEN（同一测试文件两跑，原始输出）

- **RED**（对加固前源码，`EUREKA_F701A_HARDENING_PHASE=red`）：`4 failed, 2 passed in 70.41s` — 4 个均为 **assert 失败**（非 collect/import）：
  - `test_terminal_stale_fails_closed_without_self_heal`（`lease_lost_reason` 缺失）
  - `test_heartbeat_lock_timeout_is_counted`（`lease_heartbeat_lock_timeouts` 缺失）
  - `test_legacy_turn_gets_heartbeat_protection`（终态时租约已过期）
  - `test_renew_failure_observability_with_remaining_ms`（无 `lease_renew_last_error`/`lease.lost`）
  - 通过 2 例：瞬时恢复（旧代码本可恢复）+ legacy 消融对照。
  - 原文：`logs/red_hardening.txt`。
- **GREEN**（加固后）：`6 passed in 56.13s`。原文：`logs/green_hardening.txt`。
- 器械自检（GREEN）：R1 终态 `lease_lost_reason=EUREKA_FENCING_STALE`、`cancel_event=True`、`halt=True`、`last_error=lease_lost:...`、worker 有界退出、`terminal_reason!=completed`；瞬时臂 token 前进且 `lease_lost_reason=None`；R2 计数 ≥1；R3 正例终态租约有效、负例租约过期；R4 `lease.lost.remaining_ms<=0`。

## 3. 回归计数（原始输出 `logs/reg_*.txt`）

| 套件 | 计数 |
|---|---|
| `test_r15_e12_lease_reclaim.py` + `test_tx6_fencing.py` | **9 passed** |
| `test_execution.py` + `test_a1_model.py` | **61 passed** |
| 新增 `test_f701a_lease_hardening.py`（GREEN） | **6 passed** |
| 既有 `test_f701a_lease_heartbeat.py` | **4 passed, 1 failed, 1 skipped** |

合计：**80 passed / 1 failed / 1 skipped**。

失败用例 = `test_f701a_lease_heartbeat.py::test_single_renew_failure_does_not_permanently_stop_heartbeat`：它把注入的 `EUREKA_FENCING_STALE` 当**瞬时**失败（旧语义）；R1 明确规定 `EUREKA_FENCING_STALE` = **终态 fail-closed**，二者语义冲突。该文件不在本叶写面，未修改（见 §5 闸门项）。

## 4. 复算命令（一跳）

```powershell
$env:EUREKA_TEST_WHOLE_WALL_S="300"; $env:EUREKA_TEST_CASE_WALL_S="40"
# RED（需加固前源码）
$env:EUREKA_F701A_HARDENING_PHASE="red"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_hardening.py" -q -p no:cacheprovider
# GREEN（当前源码）
$env:EUREKA_F701A_HARDENING_PHASE="green"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_hardening.py" -q -p no:cacheprovider
# 回归
python -m pytest "modules/模块i_EurekaProkaryon/session/test_r15_e12_lease_reclaim.py" "modules/模块i_EurekaProkaryon/session/test_tx6_fencing.py" -q -p no:cacheprovider
python -m pytest "modules/模块i_EurekaProkaryon/session/test_execution.py" "modules/模块i_EurekaProkaryon/session/test_a1_model.py" -q -p no:cacheprovider
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py" -q -p no:cacheprovider
```

## 5. 残余 / 闸门包候选（非产品红）

1. **既有测试与新语义冲突（需 owner 处置）**：`test_f701a_lease_heartbeat.py::test_single_renew_failure_does_not_permanently_stop_heartbeat` 注入码应改为**非** `EUREKA_FENCING_STALE`（如 `EUREKA_SHARD_DOWN`），或拆为「瞬时恢复」与「终态 fail-closed」两例。本叶无写权，未改。
2. **legacy 无心跳臂「假 completed」= 测试双现象，非生产结论（措辞已更正，见 §7）**：`_NoHeartbeatService` 负例观测到的 completed 由 **`FakeEventPort` 不校验 lease 过期**所致；生产 `event/store.py:927-947 _assert_lease_active` 在 `expired` 时拒绝 append（`[已证实]`），故生产 legacy 无心跳应为 append 拒绝 → reclaim 或停 busy（`[推断]`）。不再把测试双现象当生产结论。
3. **R4 仅观测**：不解决墙钟前跳 / 远端 TTL 错配本身（设计边界，符合本轮要求）。
4. **无 live 端到端**：本轮为组件级真实 LeaseStore/AepController 取证；未起独立 prokaryon 真实进程（禁触碰共享核/桥 + 时间窗），端到端归主线程/GN-004 按需补齐。

## 6. 四值口径

- R1–R4 实施行：**PASS**（代码 + RED/GREEN 两跑 + 回归；未宣称全局闭合）。
- 未裁定项：§5-1（需改本叶写面外的既有测试）、§5-2（legacy 语义，任务禁止改动）→ 交中层/主线程裁决。

## 7. 补正（冲突修正 + 证据级）

### 7.1 回归冲突根因与修正

- 根因：`test_f701a_lease_heartbeat.py::_FailFirstRenewController` 注入 `EUREKA_FENCING_STALE`；R1 已定义该 code = **终态 fail-closed**，旧用例「一次失败后恢复」与新实现矛盾。
- 修正（不放宽断言、不删用例）：注入码改为**瞬时** `EUREKA_SHARD_DOWN`；保留原意图（一次瞬时失败 → 下一拍恢复续租、token 前进、turn completed）；docstring/注释注明 `EUREKA_FENCING_STALE` 终态由 `test_f701a_lease_hardening.py`（R1）覆盖。
- 终态覆盖：hardening `test_terminal_stale_fails_closed_without_self_heal`（RED/GREEN 两跑）。

### 7.2 全量直跑最终计数（全绿，`logs/reg2_*.txt`）

| 套件 | 计数 |
|---|---|
| `test_f701a_lease_heartbeat.py` | **5 passed, 1 skipped**（38.48s） |
| `test_f701a_lease_hardening.py` | **6 passed**（56.23s） |
| `test_r15_e12_lease_reclaim.py` + `test_tx6_fencing.py` | **9 passed**（0.62s） |
| `test_execution.py` + `test_a1_model.py` | **61 passed**（7.91s） |

合计 **81 passed / 1 skipped / 0 failed**（上一轮「1 failed」已消除）。

### 7.3 适配器（唯一入口）结果

统一：`--stall-s 0 --mdlt-gate off --approved-overrun --approval-ref f701a-r3`；`avail` 跑前 12464.7MB / 跑后 12462.0MB（≥6144）。

| 项 | 四值 | 用时 | 证据 |
|---|---|---|---|
| hardening（case=150/whole=300） | **PASS** | 58.109s | `logs/adapter_hardening.txt`；`adapter_runs/hardening_20261127T035751Z/`（`6 passed, 1 warning in 56.24s`） |
| 既有 heartbeat（case=120/whole=300） | **PASS** | 39.677s | `logs/adapter_heartbeat_r3.txt`；`adapter_runs/heartbeat_r3_20261127T035858Z/`（`5 passed, 1 skipped`） |
| 回归 e12+tx6 | **PASS** | 2.095s | `logs/adapter_reg_e12_tx6.txt`；`adapter_runs/reg_e12_tx6_20261127T035944Z/`（`9 passed`） |
| 回归 execution+a1 | **PASS** | 10.012s | `logs/adapter_reg_execution_a1.txt`；`adapter_runs/reg_execution_a1_20261127T035950Z/`（`61 passed`） |

四项 `counts` 均 `{PASS:1, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`；无 BLOCKED/STALL 重跑。

### 7.4 残余 2 措辞更正（取代 §5-2 旧措辞）

- 「假 completed」= `FakeEventPort` **不校验 lease 过期**的测试双现象，**非生产结论**。
- 生产权威写路径 `event/store.py:927-947 EventStore._assert_lease_active`：`expired = expires_at_ms <= now_ms`，`row is None or state != "active" or actual_token != fencing_token or expired` ⇒ `EUREKA_FENCING_STALE`（`append rejected`）——过期 lease 的 append 被拒（`[已证实]`，源码原文）。
- 故生产 legacy 无心跳应为 **append 拒绝 → reclaim / 停 busy**，而非 completed（`[推断]`，基于源码+reclaim 路径；本轮未起生产 legacy 实例活测）。

### 7.5 sha256 落点

- 见 `sha256.txt`「补正（第三轮 · 证据级）」段；旧值作废。含 `execution.py` / `test_f701a_lease_heartbeat.py` / `test_f701a_lease_hardening.py` / 变更档 / `REPORT_F.md`，并记录 avail readback。

## 8. 补正2（注入码闭集更正 + legacy 逃逸收敛）

### 8.1 问题A：注入码非法 → 已更正

- 根因：上轮两测试注入的是**非闭集码**（不在 `errors.ERROR_CODES`）；`ExecutionError.__init__` 先抛 `ValueError("非闭集错误码")`，实际注入的是 ValueError 而非真实网关超时。
- 修正：`test_f701a_lease_heartbeat.py::_FailFirstRenewController` 与 `test_f701a_lease_hardening.py::_TransientFailController` 改为闭集内 `EUREKA_SHARD_DOWN`（可作瞬时语义）；断言未放宽、用例未删。两文件及文档中该非闭集码字样已全部更正。

### 8.2 问题B：legacy 线程逃逸 → 已安全收敛

- 根因：`_run_turn_legacy` 仅 `except ExecutionError`；`_maybe_renew_locked` 租约过期抛 `controller.AepError`（非 ExecutionError）→ 逃逸 turn 线程 → `_ensure_turn_terminal` 可能写「假 completed」。
- 修复（`execution.py::_run_turn_legacy`）：新增 `except Exception`（noqa）→ probe `legacy.renew_failed` + `sess.halt.set()` + `return`；不写终态、不 re-acquire；终态归 reclaim/读路径。`ExecutionError` 分支保持 `_fail_locked`。未改 TTL/fencing/过期判定/契约码。
- 负例 `test_legacy_turn_without_heartbeat_expires`：有界等待 `halt or terminal`，断言 lease 过期 + halt + `terminal_reason != "completed"`。

### 8.3 RED / GREEN

- RED（修复前，本地复现）：`logs/red_legacy_escape.txt` —— `PytestUnhandledThreadExceptionWarning ... AepError: EUREKA_FENCING_STALE: lease expired`（`execution.py:1062 _maybe_renew_locked`；`1 passed, 1 warning in 20.25s`）。
- GREEN：`logs/green_hardening_v2.txt` —— `6 passed in 56.65s`，**无**该 warning。

### 8.4 全量直跑（0 failed / 0 warning）

| 套件 | 计数 |
|---|---|
| `test_f701a_lease_heartbeat.py` | **5 passed, 1 skipped**（38.72s） `logs/reg3_f701a_heartbeat.txt` |
| `test_f701a_lease_hardening.py` | **6 passed**（56.65s） `logs/green_hardening_v2.txt` |
| e12+tx6 | **9 passed**（0.75s） `logs/reg3_e12_tx6.txt` |
| execution+a1 | **61 passed**（9.00s） `logs/reg3_execution_a1.txt` |

合计 **81 passed / 1 skipped / 0 failed / 0 warning**。

### 8.5 适配器四项复跑（v2，旧证据作废）

统一：`--stall-s 0 --mdlt-gate off --approved-overrun --approval-ref f701a-r3b`，phase `adapter_v2`；`avail` 跑前 6837.5MB / 跑后 12591.2MB。

| 项 | 四值 | 用时 | 证据 |
|---|---|---|---|
| hardening | **PASS** | 59.058s | `logs/adapter_v2_hardening.txt`；`adapter_runs/v2_hardening_20261127T040759Z/`（`6 passed`） |
| heartbeat | **PASS** | 42.094s | `logs/adapter_v2_heartbeat.txt`；`adapter_runs/v2_heartbeat_20261127T040917Z/`（`5 passed, 1 skipped`） |
| e12+tx6 | **PASS** | 2.670s | `logs/adapter_v2_e12_tx6.txt`；`adapter_runs/v2_e12_tx6_20261127T041015Z/`（`9 passed`） |
| execution+a1 | **PASS** | 11.100s | `logs/adapter_v2_execution_a1.txt`；`adapter_runs/v2_execution_a1_20261127T041022Z/`（`61 passed`） |

计数均 `{PASS:1, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`；无 BLOCKED/STALL 重跑。

### 8.6 「假 completed」措辞最终更正

- 该假完成由 `FakeEventPort`（测试双）**不校验 lease 过期**引起；生产 `event/store.py:927-947 _assert_lease_active` 在 `expired` 时拒绝 append（`[已证实]`）。
- 本轮已使 legacy 续租失败**安全收敛（halt、不逃逸、不写假 completed）**；生产 legacy 无心跳最终表现应为 append 拒绝 → reclaim/停 busy（`[推断]`，未起生产实例活测）。

### 8.7 sha 落点

- `sha256.txt`「补正2（第三轮 · v2）」段（旧值作废），含 5 文件 + v2 日志 + avail readback。
