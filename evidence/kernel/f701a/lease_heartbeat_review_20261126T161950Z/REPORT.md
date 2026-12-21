# f701a · 租约心跳复核 —— 中层整合 REPORT

- 角色：中层语义层（group lead）；不自闭合，最终独立核验归主线程外置 GN-004。
- 时间（UTC）：2026-11-26T16:19:50Z（派发）～ 2026-11-26T17:0xZ（收口）
- 组级契约：`CONTRACT.md`（冻结 v1，本目录）
- 证据目录（唯一）：`test_reports/f701a/lease_heartbeat_review_20261126T161950Z/`

## 0. 结论速览（四值）

| 问题 | 结论 |
|---|---|
| **Q1 修好没** | **`FIXED`**（缺陷真实存在 → 已最小修复 → RED/GREEN 两跑 + 回归 + 生产路径四项齐备；f38-b 默认 TTL 观测已归因） |
| **Q2 矛盾归因** | **主因 = 心跳时间不变式失效**（interval 与 margin 不自洽，beat 落在到期点，renew 必 STALE → 心跳永久停跳）；**第二成因 = 续租实际只靠执行检查点**；**旧实例假说排除**；300s 归零 = TTL 大于无检查点间隙 + 每 prompt acquire 续租，**非心跳生效**。 |
| **Q3 残留风险** | 6 条（见 §Q3），均有 file:line + 触发条件；本轮最小修复覆盖「默认 TTL 下心跳按 margin/2 续租 + 单次失败不永久停跳」，其余为既有边界/设计分叉。 |

> 说明：叶A 的代码审计（修复前快照）倾向 `PARTIAL` 是**静态审计的天花板**（契约要求 FIXED 需运行证据）；叶B 提供 RED/GREEN 运行证据、叶C 提供真实 run 归因证据后，中层整合判定 `FIXED`。

## Q1 —— 修好没：`FIXED`

**缺陷已证实存在（修复前）** `[已证实]`：
- 心跳 cadence `interval=max(0.5,min(10,ttl/3))`（旧 `execution.py:1147`），默认 TTL=30s ⇒ 10s；续租仅在 `now+5000>=expires`（`_maybe_renew_locked`，margin=5000）时发生；beat 序列 10/20/30s，30s 恰等于到期点；`event/lease.py:271` 以 `expires_at<=now` 判过期 ⇒ renew STALE；旧心跳 `except` 后直接 `return`（永久停跳、`_probe` 默认关=静默）。
- 运行证据：f38-b 默认 TTL 55 次 `lease_expired`，54 次落在上次续租/忙起后 30.0–30.5s；>30s turn 杀 23/27；300s 臂 0/27（详见 `C_forensics.md` §3.4/§3.5）。最小复现直接执行生产 `_maybe_renew_locked`：TTL 30s/300s 的心跳 beat 在到期点 STALE，而同刻检查点（25.3s/295.1s）成功续租（`C_forensics.md` §6）。

**修复（最小面，保持默认 TTL / fencing 语义不变）** `[已证实]`：
- `modules/模块i_EurekaProkaryon/session/execution.py:1165`：`interval = max(0.2, min(10.0, ttl_ms/3000.0, margin_ms/2000.0))` ⇒ `interval <= margin/2`（默认 30s ⇒ 2.5s），保证 `[expires-margin, expires)` 内必有 beat。
- `execution.py:1174-1187`：renew 失败计数 `lease_renew_failures` + 显式 probe；连续 3 次才受控降级停跳（不再一次静默死）。
- 未改：默认 TTL=30000、`event/lease.py` 的过期判定/fencing、append 的 fencing 门。
- 生产路径核实 `[已证实]`：`start_dev.py` 默认 prokaryon（口 23336）→ `session/server.py` → `aep/shard_worker.py:85-95`（`ExecutionService` 同时拿到 controller 与 runner）→ `build_runner()` 默认 `active`（runner 非 None）⇒ `execution.py:1113` 在生产默认起心跳。provider 长调用（`execution.py:1419` `dispatch_tool` 在锁外）、长工具、治理往返均不持 `sess.lock`，心跳有运行机会（锁不是本缺陷主因）。

**测试四项齐备** `[已证实]`：
- 新测试 `modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py`（真实 `AepController` + 真实 `EventStore/LeaseStore`）。
- RED（修复前）：快臂 `2 failed / 1 passed / 1 skipped`；默认 TTL=30s slow 臂 `1 failed`（`logs/red_*`）。
- GREEN（修复后）：快臂 `3 passed / 1 skipped`；slow 默认 TTL `1 passed`；适配器证据级 `PASS 1/1`（`logs/adapter_heartbeat.txt`）。
- 器械自检：GREEN 观测 `expires_at` 推后、token 2→3、`state_at_mid=busy`、`completed`、`idle_reclaim_events=0`；消融臂 lease 过期、token 不变、reclaim 恰 1。

**Q1 四项对照**：代码 ✅ / 生产路径 ✅ / 测试 ✅ / 真实运行证据 ✅（叶C 的真实 f38-b 账本复算 + 叶B 适配器执行的组件级真实 LeaseStore）。**证据局限**：未做「修复后新起真实核 + 真 provider」的端到端活测（禁重启共享核 + 时间窗）；该端到端归主线程/GN-004 按需追加。

## Q2 —— 矛盾归因

1. **主因（最强）**：心跳结构与 TTL 相位对齐导致的续租失败 `[已证实]`。
   - TTL=30000 与 TTL=300000 的 interval 均为 10s；30s 的 beat 在 +10/+20 被 margin 跳过、+30 命中到期点；300s 同构（+290 跳过、+300 STALE）。`event/lease.py:271` 拒绝。
2. **第二成因**：生产续租实际靠执行检查点 `_maybe_renew_locked`（`execution.py` 多处），长阻塞跨过 `[T-5s,T)` 即无机会续租 `[已证实]`。
   - 证据：成功 token 增长全部对齐 `message.assistant`（+25.3s/+29.5s/+58.9s），不在 10s 整数倍心跳节拍上。
3. **旧实例假说：排除** `[已证实]`。
   - `execution.py` mtime 2026-11-26 17:49:23；8 个 run 核启动 20:05–23:22，均晚于 mtime，PID 各异、`server_sha256` 一致、launcher 直载 repo `server.py`。
4. **env=300000 归零：不是心跳生效** `[已证实]`。
   - DB 实测 TTL 30000 vs 300000；300s 臂同为 27 个 >30s turn，杀 0（默认杀 23）。token 增长全对齐 `message.user`（prompt acquire 续租）；541s 长会话由中途 4 次 steer prompt 撑住，末次 token 后仅 188.4s。

## Q3 —— 残留风险（逐条 file:line + 触发条件）

1. **legacy 路径无心跳** `[已证实]`：`execution.py:1113` 仅 `runner is not None` 起心跳；`execution.py:1328 _run_turn_legacy` 无心跳。触发：`EUREKA_MODEL_RUNNER=legacy/off/0/none/disabled` 且单步阻塞 > TTL。生产默认 active。
2. **心跳需 `sess.lock`** `[已证实/推断]`：`execution.py:1171` 心跳 renew 在锁内；任何持锁 > margin 的新路径会饿死心跳。当前长阻塞段（`execution.py:1419` dispatch_tool、provider chat）在锁外；但持锁做 gateway HTTP（timeout 10s）在网关抖动时可延长。
3. **renew 延迟 > margin** `[推断]`：生产 renew 走网关 HTTP（`session/event_port.py`），跨进程延迟跨过 `expires_at` 则该拍 STALE；连续 3 次则受控停跳。
4. **墙钟跳变** `[推断]`：`event/lease.py:50/271` 用 wall clock；系统时钟前跳 > margin 会让活跃 turn 瞬间判过期（既有设计）。
5. **失败可观测性仅内部/probe** `[已证实]`：`lease_renew_failures` 不进 `frame()`/healthz；`_probe` 默认关（`execution.py:1299`，仅 `EUREKA_EXEC_PROBE=1`）。连续停跳时若无 probe 仍偏静默。
6. **进程冻结/暂停 > TTL** `[推断]`：SIGSTOP/挂起/GC 长停顿错过窗口（分布式租约固有边界）。
7. 其他既有面（非本轮引入）：无后台回收定时器、回收依赖读路径（`execution.py:2164/2171/2214`）；回收成功后新租约不 release；跨主机时钟偏差。

## 证据索引

| 文件 | 内容 |
|---|---|
| `CONTRACT.md` | 组级契约（判定口径/标注/写面/已冻结线索） |
| `A_code_audit.md` | 叶A 生产路径/心跳生命周期/时间不变式/锁范围/回收路径审计（**修复前快照**，其行号为旧版） |
| `B_tests.md` | 叶B 红先证/最小修复/回归计数 |
| `C_forensics.md` | 叶C f38-b 真实 run 归因（DB/PID/mtime/env/最小复现） |
| `logs/` | RED/GREEN 原始输出、适配器证据、回归日志 |
| `modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py` | 新增专用测试 |
| `.trae/documents/20261127_模块i_租约心跳默认TTL修复.md` | 变更档（rules-6 模板） |

## 复算命令（一跳）

```powershell
# 新测试（快臂）
$env:EUREKA_TEST_CASE_WALL_S="60"; $env:EUREKA_TEST_WHOLE_WALL_S="300"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py" -q -p no:cacheprovider

# 默认 TTL=30s slow 臂
$env:EUREKA_F701A_SLOW_DEFAULT_TTL="1"; $env:EUREKA_TEST_CASE_WALL_S="50"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py" -q -p no:cacheprovider -k "ttl-30s-default"

# 回归
python -m pytest "modules/模块i_EurekaProkaryon/session/test_r15_e12_lease_reclaim.py" "modules/模块i_EurekaProkaryon/session/test_tx6_fencing.py" -q -p no:cacheprovider
python -m pytest "modules/模块i_EurekaProkaryon/session/test_execution.py" "modules/模块i_EurekaProkaryon/session/test_a1_model.py" -q -p no:cacheprovider
```

## 中层独立交叉校验（非叶自证）

- 中层直跑新测试快臂：`3 passed, 1 deselected in 56.77s`（`EUREKA_F701A_PHASE=crosscheck`，未覆盖叶证据）。
- 中层直跑 `test_r15_e12_lease_reclaim.py + test_tx6_fencing.py`：`9 passed in 0.62s`（与叶B 计数一致）。

## 台账（subagent task_id）

| description | subagent_type | actual_agent_id | 第二落点 | 状态 |
|---|---|---|---|---|
| 叶A 代码路径审计 | general | `ses_de7574410ffeLLZa4qNb6TzzsQ` | `A_code_audit.md` | 已完成 |
| 叶B 红先证与最小修复 | general | `ses_de7571524fferLgdsfPzWpfnPr` | `B_tests.md` + 新测试 | 已完成 |
| 叶C f38-b 证据取证 | general | `ses_de756f87bffeML8Swumsw8HRvn` | `C_forensics.md` | 已完成 |

## 三值交接

- **(1) 工程过程**：中层冻结契约 → 并行派叶A/B/C（召回块逐字下发）→ 叶A 静态审计（PARTIAL 天花板）→ 叶B 红先证+修复+回归 → 叶C 真实 run 归因 → 中层整合 + 独立交叉校验 → 变更档 + REPORT。
- **(2) 交接状态**：Q1/Q2/Q3 已给结论；代码已修复；未闭合项 = 修复后端到端活测（禁重启共享核约束下未做） + 残留风险 6 条（多为既有设计面）。
- **(3) 最终结果**：见 §0/§Q1；证据与复算见上表与齐；未宣告全局闭合，最终独立核验归主线程 GN-004。

## 需主线程/V 裁定（闸门包候选，非阻塞）

1. **失败可观测性**：是否把 `lease_renew_failures` 投影到 `frame()`/healthz（当前仅内部字段 + 默认关 probe）。选项：A 不动；B 加只读诊断字段（需读面契约变更）；C 默认开 probe（噪声）。影响面：读面契约/日志噪声。
2. **slow 默认 TTL 用例是否纳入 CI**：默认跳过（需 `EUREKA_F701A_SLOW_DEFAULT_TTL=1`）；选项：A 保持默认跳过；B 纳入夜间慢跑。影响面：CI 时长 +32s。
3. **后台回收定时器 / legacy 心跳**：是否把回收从读路径解耦为后台有界定时器、是否给 legacy 补心跳。属设计分叉（契约级），本轮未改。

---

## 补记（证据级收口，2026-11-27）—— 回应主线程独立复核的三处缺口

### ① case2 flaky 去竞态（`FIXED`）
- 根因（叶D 实测，两根因均成立）：(a) 时间原点竞态——旧实现以 prompt 前 `started` 相对固定 `sleep`，而租约在 prompt 内 acquire，负载下到点尚未过期 ⇒ `reclaimed==0`；(b) 终态竞态——reclaim 置 idle 后 worker 收 cancel 写 `terminal(interrupted)`，旧断言读瞬时 `idle` 与 worker 抢锁。
- 手法：注入 `_ManualClock`（`LeaseStore(clock_ms=)` + 端口 `now_ms` 同源）+ `_EventDrivenRunner`（`entered` 确认进入阻塞段后才推进时钟）+ reclaim 后**有界 join** worker 再断言终态；语义不变（仍断言 reclaimed=1、恰一条 idle/lease_expired、lease 过期、token 未被心跳推进、未 completed）。
- 结果：连续 5 次 `5 passed, 1 skipped`（`logs/flakyfix_run1..5.txt`，38.4–39.4s）；中层独立再跑 2 次全绿（`crosscheck2/3`）。

### ② 适配器覆盖与慢臂（`PASS`）
- 默认 TTL=30000ms slow 臂经适配器：`PASS`，`1 passed, 5 deselected`，total_wall=33.736s；证据 `adapter_runs/slow30_20261126T172039Z/` + `logs/adapter_slow30.txt`（avail 8947.1MB ≥6144MB）。
- **更正上轮登记**：并非「前两次 BLOCKED/STALL 未留存」；`adapter_runs/heartbeat_*` 实存原始 result.json —— 尝试1 `BLOCKED(approval_required: whole_timeout 300>120)`、尝试2 `STALL(stall_no_heartbeat:30s)`、尝试3 `PASS`；本轮 `--stall-s 0` + `--approved-overrun` 未再出现。
- sha256/env readback：`logs/sha256_env_readback.txt`（含中层追加的变更档重算哈希）。

### ③ 非改源码 RED 判据（`FIXED`）
- 最小重构：`execution.lease_heartbeat_interval_s(...)` 纯函数（`execution.py:49-59`），心跳调用它；公式/默认结果不变。
- RED（负例证明）：`test_old_cadence_never_renews_at_default_ttl` 用现源码 `_maybe_renew_locked` + 真实 `LeaseStore` + 可控时钟，旧 cadence 10s beat 在 30s TTL 下 **0 次续租**、30s STALE、租约过期（`logs/red_cadence_old.txt`）。
- GREEN：`test_production_cadence_renews_before_expiry_at_default_ttl` 生产 cadence 2.5s，25.0s 续租 token 2→3（`logs/green_cadence_prod.txt`）。

### 可选 live probe：`BLOCKED`
- 独立 prokaryon 进程 live probe（自有端口 + 默认 TTL + fake provider，单回合阻塞 >35s）需组合 `server.py`+gateway+`shard_worker`+provider contract 的独立 harness；本轮在「不得触碰共享核/桥 + 时间窗」约束下未执行，记 `BLOCKED(需独立实例 harness，非本轮范围)`。现有证据级闭环（适配器真实组件 + 5x 去 flaky + 非改源码 RED/GREEN）已覆盖机制；端到端活测建议主线程/GN-004 按 §复算命令在隔离实例补齐。

### 本轮台账
| description | subagent_type | actual_agent_id | 第二落点 | 状态 |
|---|---|---|---|---|
| 叶D 去flaky+非改源码RED | general | `ses_de72ce85fffehFU5G3ORIqKiLw` | 测试文件 + `logs/flakyfix_*`/`*_cadence_*` | 已完成 |
| 叶E 适配器覆盖+sha/env+补记 | general | `ses_de7214ac2ffeiMgLzyeAsbMj0g` | 变更档 §补记 + `logs/adapter_slow30.txt`/`sha256_env_readback.txt` | 已完成 |

### 中层独立交叉校验（本轮）
- 新测试全量直跑 2 次：`5 passed, 1 skipped`（38.46s×2）。
- 四回归：`70 passed in 8.02s`。

### 本轮四值（组级，待主线程/GN-004 终验）
- 三处缺口均已闭合，证据级建议 `FIXED`；不改默认 TTL / fencing / 过期判定语义。最终独立核验仍归主线程外置。
