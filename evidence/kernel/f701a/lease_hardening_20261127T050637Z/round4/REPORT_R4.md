# f701a · 第四轮 B3 续租容错窗 —— REPORT_R4（叶F）

- 角色：叶F（只对自己的闭合负责，不越级宣称闭合；最终核验归主线程红队复跑 + GN-004）。
- 时间（UTC）：2026-11-27T05:06:37Z（证据目录 ts）～ 2026-11-27T05:14Z。
- 证据根：`test_reports/f701a/lease_hardening_20261127T050637Z/round4/`
- 写面：`session/execution.py`、`session/test_f701a_lease_renew_retry.py`（新）、
  `session/test_f701a_lease_hardening.py`（R2 用例最小同步）、变更档、本证据目录。

## 0. 缺陷与修法

红队 B3：margin=5s / interval=2.5s ⇒ 窗口内仅 ≈2 拍；renew 连续瞬时失败 k=2/3/5 时第 3 拍
`remaining=-131ms` → `EUREKA_FENCING_STALE` → idle(lease_expired)。证据在
`test_reports/f701a/lease_redteam_20261127T114213Z/phaseB/B3/`。

修法（窗口内退避重试，最小面）：
- `LEASE_RENEW_MAX_ATTEMPTS=5`、`LEASE_RENEW_BACKOFF_S=(0.2,0.4,0.8,0.8)`、
  `LEASE_RENEW_RETRY_EXHAUSTED="retry_exhausted"`（仅内部）。
- `_renew_with_backoff(...) -> renewed|outside|lost|aborted`：每次尝试单独抢锁；锁超时→
  `outside`+计数；`FENCING_STALE`→fail-closed（不 re-acquire）；瞬时失败→释放锁后退避重试；
  耗尽→`_renew_exhausted`（有界等到严格过期后 `retry_exhausted` 可见化）。
- `_beat` 调 helper；`lost/aborted` 退出。
- **绝不在持锁时 sleep**；renew↔append 仍串行。
- healthz：exec shard 本地三键 add-only（`lease_renew_failures_total` /
  `lease_heartbeat_lock_timeouts_total` / `lease_lost_total`）；full-kernel 汇总不做（闸门）。

否决：放大 margin / 改默认 TTL / 无界重试 / 每拍无条件 renew / re-acquire 自愈 / 持锁 sleep /
新增产品事件。

## 1. k 矩阵（GREEN）

TTL=40000，clock=expires-5000，`sleep_fn` 推进 ManualClock；真实 `AepController`+`LeaseStore`。

| k | outcome | token | expires>now | lost_reason | durable |
|---|---|---|---|---|---|
| 1 | renewed | 2→3 | 是 | None | — |
| 2 | renewed | 2→3 | 是 | None | — |
| 3 | renewed | 2→3 | 是 | None | — |
| 4 | renewed | 2→3 | 是 | None | — |
| 5 | lost | 2→2 | now>=expires | `retry_exhausted` | terminal `interrupted`（非 completed） |

证据：`logs/matrix_k{1..5}_green.json`；k=5 `lease.lost.remaining_ms=-100`。
负例 `test_old_two_beat_k3_expires`：旧两拍 + k=3 → 租约过期、token 不动（修复前后皆通过），
证据 `logs/neg_old_two_beat_k3_green.json`。

## 2. RED / GREEN

- RED（加固前源码 = B3 冻结 sha `D6B34A1C…`）：`logs/red_round4.txt` = **6 failed, 1 passed**
  （6 个为 `assert callable(_renew_with_backoff)` 失败，非 import/collect）。
- GREEN：`logs/green_round4.txt` = **7 passed in 0.67s**。

## 3. 回归（直跑，`logs/reg_*.txt`）

| 套件 | 计数 |
|---|---|
| 新套件 `test_f701a_lease_renew_retry.py` | 7 passed |
| `test_f701a_lease_heartbeat.py` | 5 passed, 1 skipped |
| `test_f701a_lease_hardening.py` | 6 passed |
| `test_r15_e12_lease_reclaim.py` | 8 passed |
| `test_tx6_fencing.py` | 1 passed |
| `test_execution.py` | 20 passed |
| `test_a1_model.py` | 41 passed |

合计 **88 passed / 1 skipped / 0 failed**。

## 4. 适配器（四项 PASS）

统一 `--stall-s 0 --mdlt-gate off --approved-overrun --approval-ref f701a-r4`；phase `r4`；
avail 跑前 12949.3MB / 跑后 7794.6MB。

| 项 | 四值 | 用时 | 路径 |
|---|---|---|---|
| 新套件 | PASS | 2.108s | `logs/adapter_renew_retry.txt`；`adapter_runs/renew_retry_20261127T051114Z/` |
| heartbeat | PASS | 39.652s | `logs/adapter_heartbeat.txt`；`adapter_runs/heartbeat_20261127T051125Z/` |
| hardening | PASS | 55.890s | `logs/adapter_hardening.txt`；`adapter_runs/hardening_20261127T051209Z/` |
| 回归组 | PASS | 10.640s | `logs/adapter_regression.txt`；`adapter_runs/regression_20261127T051309Z/` |

counts 均 `{PASS:1,FAIL:0,BLOCKED:0,UNDECIDABLE:0,STALL:0,TIMEOUT:0}`；无 traceback。

## 5. healthz 判定

- 已做：`ExecutionService.healthz()["counters"]` 三新键（add-only），lost 后
  `lease_lost_total>=1`；证据 `logs/healthz_counters_green.json`。
- 不做：router/全核 healthz 汇总（跨进程接口）→ 闸门包。
- 无 public schema 变更：healthz 为运行期只读诊断，三键为 exec 本地增量，非产品事件/契约枚举。

## 6. 复算命令

```powershell
$env:EUREKA_TEST_WHOLE_WALL_S="300"
$env:EUREKA_F701A_ROUND4_PHASE="green"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_renew_retry.py" -q -p no:cacheprovider
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py" -q -p no:cacheprovider
$env:EUREKA_F701A_HARDENING_TS="20261127T050637Z"; $env:EUREKA_F701A_HARDENING_PHASE="r4"
python -m pytest "modules/模块i_EurekaProkaryon/session/test_f701a_lease_hardening.py" -q -p no:cacheprovider
python -m pytest "modules/模块i_EurekaProkaryon/session/test_r15_e12_lease_reclaim.py" "modules/模块i_EurekaProkaryon/session/test_tx6_fencing.py" "modules/模块i_EurekaProkaryon/session/test_execution.py" "modules/模块i_EurekaProkaryon/session/test_a1_model.py" -q -p no:cacheprovider
```

## 7. 残余 / 闸门包

1. **full-kernel healthz 汇总**：router 侧跨进程聚合三键未做（超出本叶写面；需接口评审）。
2. **真实进程级 40s 长阻塞端到端**：本叶为组件级真实 `AepController`+`LeaseStore`+可控时钟；
   未起独立 prokaryon 实例（禁触碰共享核/桥 + 时间窗），建议主线程/GN-004 按需补。
3. **`_renew_exhausted` 的等待依赖 `sleep_fn`**：生产为真实 sleep（≤剩余+2s，通常 <3s），
   受 turn/safety wall 约束；非生产缺陷，登记为设计边界。

## 8. 补强（k≤3 turn completed 断言）

> 仅补测试断言；**`execution.py` 未改**（哈希 `3eafe81d…301059` 不变）。

- 落点：`test_f701a_lease_renew_retry.py::test_renew_with_backoff_recovers` 在既有续租断言后，
  `runner.release()` → `_wait(sess.state=="terminal")`（≤10s）→ 断言
  `sess.terminal_reason == "completed"`；既有断言不放宽。
- 结果：k=1/2/3/4 均 `completed`（`logs/matrix_k{1..4}_reg2_completed.json`）；负例与 k=5
  用例未改（k=5 仍断言 durable 非 completed）。
- 直跑（`logs/reg2_*.txt`）：新套件 **7 passed**；heartbeat **5 passed,1 skipped**；
  hardening **6 passed**；e12 **8 passed**；tx6 **1 passed**；execution **20 passed**；
  a1_model **41 passed**。合计 **88 passed / 1 skipped / 0 failed / 无 warning**。
- 适配器（仅新套件重跑，phase `r4b`）：**PASS**，wall=2.084s，`7 passed`；
  `logs/adapter_renew_retry_v2.txt` + `adapter_runs/renew_retry_v2_20261127T051939Z/`。
  其余三项不重跑：`execution.py` 未变，相关用例未变，上一轮 PASS 证据对同一执行面有效。
- 证据目录 `round4/`；sha 见 `sha256.txt`「补强」段。
