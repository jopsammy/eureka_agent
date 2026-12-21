# f701a 叶B —— 租约心跳：红先证 + 最小修复 + 回归

- 组级契约：`test_reports/f701a/lease_heartbeat_review_20261126T161950Z/CONTRACT.md`（冻结 v1，2026-11-26T16:19:50Z）
- 叶：叶B（只对本闭合负责；不越级宣称闭合；最终独立核验由中层外置 GN-004）
- 证据目录（唯一）：`test_reports/f701a/lease_heartbeat_review_20261126T161950Z/`
- 写面：`modules/模块i_EurekaProkaryon/session/**` + 本证据目录；未写 `public/**`、`.trae/rules/**`、`.opencode/**`、`.eureka/**`、其他模块、`_freeze/**`；未重启/杀核或桥；未 `git commit`。

## 0. 结论（叶级四值）

**Q1 判定：FIXED**（代码 + 生产路径 + RED/GREEN 两跑 + 真实 `LeaseStore` 续租证据四项齐备）。

- 根因与本组假设 H1 一致 `[已证实]`：心跳 interval=`ttl/3`（默认 30s⇒10s）**大于**续租 margin=5s，
  beat 只落在到期时刻；`event/lease.py:271` 的 `expires_at_ms <= now` 判过期，renew 必
  `EUREKA_FENCING_STALE`；旧代码捕获后直接 `return` ⇒ 心跳永久停跳且静默。
- 修复后：interval 由 margin 推导（`interval ≤ margin/2`，默认 TTL 30s ⇒ 2.5s），保证
  `[expires_at-margin, expires_at)` 窗口内必有 beat；单次 renew 失败计入
  `lease_renew_failures` + 显式 probe，连续 3 次才受控降级停跳（不再「一次即静默死」）。
- 默认 TTL 语义、fencing、`_assert_holder_token` 过期判定**均未改**；无需闸门包。

## 1. 修复文件与最小 diff 摘要

- 生产文件（绝对路径）：
  `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py`
- 新增测试（绝对路径）：
  `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_f701a_lease_heartbeat.py`

| 位置 | 修改 | 语义 |
|---|---|---|
| `execution.py:45-46` | 新增 `LEASE_RENEW_MARGIN_MS = 5000`、`LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES = 3` | margin 单一来源；失败容忍上限 |
| `execution.py:279` | `SessionState.lease_renew_failures: int = 0`（add-only 内部诊断） | 连续续租失败可观测（不进 frame） |
| `execution.py:997` | 新 run 重置 `lease_renew_failures = 0` | 诊断不跨 run 污染 |
| `execution.py:1017-1018` | `_maybe_renew_locked(..., margin_ms=LEASE_RENEW_MARGIN_MS)` | 默认值改为常量（值仍 5000，语义不变） |
| `execution.py:1152-1190` | 心跳 cadence 与失败处置重写 | `interval = max(0.2, min(10.0, ttl/3000, margin/2000))`；失败计数 + probe；连续 3 次才 `renew_abandoned` 停跳 |

修复前（缺陷形态，供对照）：

```python
interval = max(0.5, min(10.0, ttl_ms / 3000.0))          # 默认 30s -> 10s > margin 5s
...
except Exception as exc:
    self._probe("lease.renew_failed", sess, err=str(exc))
    return                                                # 一次失败即永久停跳（静默）
```

修复后（关键不变式）：

```python
interval = max(0.2, min(10.0, ttl_ms / 3000.0, margin_ms / 2000.0))  # 30s -> 2.5s
...
except Exception as exc:
    failures += 1
    sess.lease_renew_failures = failures
    self._probe("lease.renew_failed", sess, err=str(exc), attempt=failures, interval_s=interval)
    if failures >= LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES:
        self._probe("lease.renew_abandoned", sess, err=str(exc), attempt=failures, interval_s=interval)
        return
```

**未改**：`event/lease.py`（`renew`/`_assert_holder_token`/`expires_at_ms <= now`）、默认 TTL=30000、
fencing token 单调语义、append 的过期/ token 校验、`_release_lease_on_terminal_locked`。

在飞 append 与 token 轮换：执行面所有 `port.append` 均在 `sess.lock` 内（`execution.py:942`
起 `_admit_locked`、`1089` `_append_status_locked`、`1681` `_append_assistant`、`1749/1785`
tool call/result 等），心跳也在 `sess.lock` 内 renew（`execution.py:1171`）——两者串行化，
**不存在**在飞 append 持旧 token 的窗口。`[已证实]`（静态锁范围核对）。

## 2. 测试与器械

- 真实 `AepController` + 真实 `event/lease.py::LeaseStore`（同一 sqlite 行；真实 token 轮换、
  真实 `expires_at_ms <= now` 过期拒绝）。
- 事件面沿用既有 `FakeEventPort` 测试双（不另造事件面）；仅把 lease 三方法委托真实
  `LeaseStore` 并镜像行给事件双做 fencing 校验（`_LeaseStorePort`）。
- 单轮阻塞用 `_BlockingRunner`（`chat` 内真实等待，响应 cancel）；时间墙用
  `session/conftest.py`（默认单案 30s / 整轮 120s；slow 臂显式抬墙）。
- 缺陷门槛：ttl/3 > margin(5s) ⇒ ttl > 15s。快臂 TTL=18000ms（interval 6s），
  slow 臂 TTL=30000ms（默认值，interval 10s）——两者同一失效机制，仅尺度不同。

| 用例 | 目的 | 关键断言 |
|---|---|---|
| `test_heartbeat_keeps_lease_alive_during_long_block[ttl-18s]` | 用例① RED/GREEN 主证 | 阻塞段越过 TTL 后：lease `expires_at > now`、token 递增、读路径 `state==busy`、turn `completed`、无 `lease_expired` 事件 |
| `... [ttl-30s-default]` | 默认 TTL=30s 实证（slow，`EUREKA_F701A_SLOW_DEFAULT_TTL=1`） | 同上（TTL=30000） |
| `test_ablation_without_heartbeat_expires_and_is_reclaimed` | 用例② 反事实消融/器械另一极 | 摘除心跳后：lease 过期、token 不前进、`reclaim.reclaimed==1`、`session.status(idle, reason=lease_expired)` 恰 1、state 回 idle |
| `test_single_renew_failure_does_not_permanently_stop_heartbeat` | 用例③ 失败不永久停跳 | 注入 1 次 renew 失败（真实命中）后：下一 beat 续租成功（token 前进、expires 推后）、turn `completed`、无 reclaim |

器械自检：用例①/③ 断言 lease 行的 `fencing_token` 与 `expires_at_ms` 相对基线确实变化
（真实 `LeaseStore` 续租 +1 / 推后）；用例② 断言消融下二者**不变**，证明观测动作确实发生、
不是恒真。

## 3. RED 证据（修复前）

### 3.1 快臂主证（TTL=18000）—— 当前代码必须失败

命令与原始输出：`logs/red_first_run.txt`
（`EUREKA_F701A_PHASE=red EUREKA_TEST_CASE_WALL_S=30 EUREKA_TEST_WHOLE_WALL_S=120 python -m pytest .../test_f701a_lease_heartbeat.py -q`）

```
Fs.F
2 failed, 1 passed, 1 skipped in 55.75s
FAILED ...::test_heartbeat_keeps_lease_alive_during_long_block[ttl-18s]
FAILED ...::test_single_renew_failure_does_not_permanently_stop_heartbeat
```

失败原文（断言语义 + 数值；日志经 PowerShell 控制台转码，中文可能显示为转义，数值为准）：

```
AssertionError: 长阻塞段内 lease 已过期（心跳未续租 ⇒ RED）：expires_at=1795710516080 now=1795710516481
E   assert 1795710516080 > 1795710516481
```

同次观测（`logs/case1_ttl18_red.json`，权威数值）：

```json
{"ttl_ms":18000,"now_at_mid_ms":1795710516481,
 "lease_initial":{"fencing_token":2,"expires_at_ms":1795710516080},
 "lease_at_mid":{"fencing_token":2,"expires_at_ms":1795710516080},
 "state_at_mid":"idle","terminal_reason":"interrupted","idle_reclaim_events":1}
```

→ 阻塞段内 lease 到期、token 未前进、读路径已把 busy 回收为 idle、turn 被中断（非 completed）。
RED 成立。

用例③ RED（`logs/case3_renew_fail_once_red.json`）同上形态：
`injected_failure_hit=true`、`lease_initial == lease_at_mid`（token=2 未前进）、
`state_at_mid`/`terminal_reason` 为 `idle`/`interrupted`、`idle_reclaim_events=1`。

### 3.2 默认 TTL=30s 实证 RED（slow 臂）

为证明「默认 TTL=30s 同样失效」，在修复后临时仅把 interval 行回退为旧公式
（`# TEMP-RED-PROBE`），跑 slow 臂后立即恢复；恢复后已复跑 GREEN（见 §4.3）。
原始输出：`logs/red_slow_default_ttl_interval_reverted.txt`

```
F
1 failed, 3 deselected in 31.11s
AssertionError: 长阻塞段内 lease 已过期（心跳未续租 ⇒ RED）：expires_at=1795710721913 now=1795710722513
```

同次观测（`logs/case1_slow30_red.json`）：TTL=30000、`expires_at=1795710721913` 停在初始值、
`now=1795710722513`、token 未前进、`idle_reclaim_events=1`、`terminal_reason=interrupted`。
→ 默认 TTL=30s 下同一缺陷真实成立（非仅推导）。

### 3.3 消融对照在旧代码即 PASS（能红的另一极）

`test_ablation_without_heartbeat_expires_and_is_reclaimed` 在旧代码下 PASS：
 lease 过期、token 不变、reclaim 恰 1、idle 事实恰 1（`logs/case2_ablation_red.json`）。
说明「心跳」是唯一变量：有（修复后）则活，无则死，器械可观测。

## 4. GREEN 证据（修复后）

### 4.1 快臂直跑

`logs/green_fast_run.txt`（`EUREKA_F701A_PHASE=green`）：

```
.s..
3 passed, 1 skipped in 56.78s
```

### 4.2 slow 默认 TTL 臂

`logs/green_slow_default_ttl.txt`（`EUREKA_F701A_SLOW_DEFAULT_TTL=1`，单案墙 50s）：

```
.
1 passed, 3 deselected in 32.22s
```

### 4.3 证据级复跑（唯一入口适配器，修复恢复后）

命令：`python test_reports/_harness/test_entry_adapter.py --script <test_f701a_lease_heartbeat.py>
 --case-id f701a-heartbeat --cwd D:\eureka_agent --evidence-dir <run>
 --case-timeout-s 120 --whole-timeout-s 120 --stall-s 0 --mdlt-gate off`
（`--stall-s 0`：pytest 套件无心跳文件；禁用的仅是「无心跳即 STALL」探针，不豁免时间墙/资源门）

原始输出：`logs/adapter_heartbeat.txt`

```
[f701a-heartbeat] natural exit rc=0 adapter_status=PASS
counts={'PASS': 1, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0}
total_wall=90.437s
```

GREEN 观测（`logs/case1_ttl18_green_adapter.json`）：TTL=18000、`expires_at` 从
1795710879079 推到 1795710894135、token 2→3、`state_at_mid=busy`、`terminal_reason=completed`、
`idle_reclaim_events=0`。
默认 TTL（`logs/case1_slow30_green_adapter.json`）：expires 从 1795710910158 推到
1795710935247、token 2→3、`state_at_mid=busy`、`completed`、无 reclaim。
用例③（`logs/case3_renew_fail_once_green_adapter.json`）：`injected_failure_hit=true`、
expires 1795710948706→1795710966263、token 2→3、`completed`、无 reclaim。
消融（`logs/case2_ablation_green_adapter.json`）：lease 过期且 token 2→2、`reclaimed=1`、
idle 事实 1、`state_after_reclaim=idle`。

## 5. 回归计数

开发迭代直跑（`EUREKA_TEST_CASE_WALL_S=30 EUREKA_TEST_WHOLE_WALL_S=300`）：

| 目标 | 结果 | 日志 |
|---|---|---|
| `test_r15_e12_lease_reclaim.py` | 8 passed | `logs/regress_r15_e12.txt` |
| `test_tx6_fencing.py`（pytest 收集面） | 1 passed | `logs/regress_tx6_fencing.txt` |
| `test_execution.py` | 20 passed | `logs/regress_test_execution.txt` |
| `test_a1_model.py` | 41 passed | `logs/regress_test_a1_model.txt` |

`test_tx6_fencing.py` 是独立 harness（`main` 需 `--out`），pytest 仅收集 1 个 `test_*`；
其真实覆盖经适配器 `--out` 运行（见下）。

证据级复跑（适配器，全部 PASS）：

| 目标 | 适配器结果 | 日志 |
|---|---|---|
| `test_r15_e12_lease_reclaim.py` | PASS（2.186s） | `logs/adapter_r15_e12.txt` |
| `test_tx6_fencing.py --out <dir>` | PASS（0.598s） | `logs/adapter_tx6_fencing.txt` |
| `test_execution.py`（`--script python -m pytest …`） | PASS（5.288s） | `logs/adapter_test_execution.txt` |
| `test_a1_model.py`（`--script python -m pytest …`） | PASS（6.346s） | `logs/adapter_test_a1_model.txt` |
| `test_f701a_lease_heartbeat.py` | PASS（90.437s） | `logs/adapter_heartbeat.txt` |

说明：`test_tx6_fencing.py` 手工直跑未带 `--out` 时 rc=2（CLI usage），不构成产品结论；
带 `--out` 的适配器运行 rc=0 且 PASS。

## 6. 残留风险（Q3 素材；逐条 file:line + 触发条件）

1. **心跳仅在 `runner is not None` 时启动** `[已证实]` — `execution.py:1113`。
   触发：`EUREKA_MODEL_RUNNER=legacy`（runner=None）且单个 legacy step 阻塞 > TTL
   （`EUREKA_TURN_STEP_MS` 很大）。legacy 循环仅在每步检查点 renew（`execution.py:1341`），
   无后台心跳。生产默认 `active`，故非默认路径；若未来重启 legacy 需补心跳或限制 step 时长。
2. **心跳与 `sess.lock` 竞争** `[推断]` — 心跳在 `execution.py:1171` 获取 `sess.lock` 后才 renew。
   触发：任何持 `sess.lock` 超过 margin(5s) 的路径（长 append、工具在锁内做网络/等待、
   未来新增锁内长操作）会令 beat 无法进入，等价饿死心跳。当前 `dispatch_tool` 在锁外
   （`execution.py:1419`），常规 append 为短写；但需 Q3 对抗验证覆盖「锁内长阻塞」新路径。
3. **单次 renew 延迟 > margin** `[推断]` — 生产 `GatewayEventPort.renew` 走 HTTP
   （`session/event_port.py:282`）；若网关/网络延迟使 renew 跨过 `expires_at`，该次必 STALE，
   连续 3 次则受控停跳。本机 sqlite 直连路径实测 <10ms；跨进程网关高负载下未测。
4. **墙钟跳变** `[推断]` — 租约过期用 wall clock（`event/lease.py:50/271`）。系统时钟向前
   跳 > margin 会让活跃 turn 的租约瞬间判过期；向后跳无碍。属既有租约设计，不在本次最小面。
5. **失败可观测性仅内部/探针** `[已证实]` — `lease_renew_failures` 不进 `frame()`/healthz；
   `_probe` 默认关闭（`execution.py:1299-1309`，仅 `EUREKA_EXEC_PROBE=1`）。连续失败停跳时
   若无探针则仍偏静默。最小修复未扩 frame 契约（避免读面变更）；建议中层在 Q3 决定是否
   将计数投影到 healthz/诊断面。
6. **进程冻结 / 被暂停 > TTL** `[推断]` — SIGSTOP、VM 挂起、GC 长停顿 > margin 时心跳错过窗口；
   恢复后 renew 可能 STALE（若其他读路径已 reclaim）。属分布式租约固有边界。

## 7. 闸门包

**无。** 未改默认 TTL 语义、未放宽 fencing、未改 `_assert_holder_token` 的过期判定；
本叶判断无需设计分叉裁决。若中层认为需把风险 5（失败计数上读面/healthz）纳入本任务，
请以新检查点下发。

## 8. 复算命令（一跳）

```powershell
# 新测试（快臂）
$env:EUREKA_F701A_PHASE="green"; $env:EUREKA_TEST_CASE_WALL_S="30"; $env:EUREKA_TEST_WHOLE_WALL_S="120"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py" -q -p no:cacheprovider

# 默认 TTL=30s slow 臂（需显式开启 + 抬墙）
$env:EUREKA_F701A_SLOW_DEFAULT_TTL="1"; $env:EUREKA_TEST_CASE_WALL_S="50"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py" -q -p no:cacheprovider -k "ttl-30s-default"

# 回归（直跑，非证据级）
python -m pytest "modules/模块i_EurekaProkaryon/session/test_r15_e12_lease_reclaim.py" -q -p no:cacheprovider
python -m pytest "modules/模块i_EurekaProkaryon/session/test_execution.py" -q -p no:cacheprovider
python -m pytest "modules/模块i_EurekaProkaryon/session/test_a1_model.py" -q -p no:cacheprovider

# 证据级入口
python "test_reports/_harness/test_entry_adapter.py" --script "modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py" --case-id f701a-heartbeat --cwd "D:\eureka_agent" --evidence-dir <run> --case-timeout-s 120 --whole-timeout-s 120 --stall-s 0 --mdlt-gate off
```
