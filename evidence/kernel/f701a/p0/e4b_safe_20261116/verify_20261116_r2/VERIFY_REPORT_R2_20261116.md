# E4b 安全补丁独立复核报告 2（修订批终检 · 静态层）

> 复核叶：E4b 安全补丁独立复核叶（续接，复核 2）→ F701-a-PL · 2026-11-16
> 方法：G0-zero-mask-meta-discipline-ritual（叶角色）→ popper-sword 骨架 + popper-sword-coding
> 边界：只读 + 静态 selftest（F40）；**未起 dev / 未跑 live / 未动共享面 / 未改被核文件**；写面 = `verify_20261116_r2/**`
> 对端：作出「修订已完成」声明的一方（自述不采信）；逐条以代码 + 独立重跑 + 自造反事实核验

## 0. 结论

**必改 1–4：3 项关闭、1 项部分关闭（1 中残留）；其余子项 6 关 / 1 部分。**
→ 不是「全部关闭」。

| 必改 | 判定 | 一句话 |
|---|---|---|
| 1 StallGuard 语义 | **部分关闭（中）** | 主修已实证（同 key 40s → 30.0s 必 STALL）；但 obs 签名仍含**无条件增长计数** `len(http_samples)`（`runner:1609`）→ 观测循环内 30s STALL **仍不可达**（CF1b 实证） |
| 2 case-1 GREEN 承重 | **关闭** | 9 条断言（`run_selftest.py:283-307`）；构造看护失效 → 实测 `FAIL(green_failed)`「dev root survived parent death beyond 12s」 |
| 3 9500→8192 统一 | **关闭** | docstring/内嵌/live/文档四面对齐 8192（`hardening:376`、`runner:378-380,520-522`）；无 live 9500 残留 |
| 4-① detached 旁路 | 关闭 | `hardening:664-679` + `runner:2109-2120`；flag 仅 `refused/ignored` + WARNING；12 案 GREEN 覆盖 |
| 4-② watchdog pre-kill | 关闭 | `dev_watchdog_launcher.py:52-75`（先快照再杀 + `post_alive`）；报告新增 `pre_kill_pids` |
| 4-③ resources 采样 | 关闭 | `hardening:381-398` 单写者；`runner:848`（boot）/`:1637`（observe）接线；case 10 |
| 4-④ sentinel stop→close | 关闭 | `runner:2008`（close 之前 stop）+ `:2074` 幂等回收 |
| 4-⑤ None/异常 fail-closed | 关闭 | `hardening:348-369`（`*_unmeasurable`）、`:177-206`（`shared_owner_unobservable`）；CF3 实证 |
| 4-⑥ 队列有界 | 关闭 | `hardening:433-434`（`maxsize=max_concurrency*4`）+ spawner `put(timeout=0.2)` |
| 4-⑦ dev_lock 口径 | **部分关闭（低）** | 记录 `offset + runtime_ports_path/pid/tag`（`hardening:759-790`、`runner:726`）；但**不以 rp.pid 存活作拒绝条件**（由 port_free / instance_db 兜底） |

## 1. 逐条证据（file:line）

### ① StallGuard 仅签名变化刷新（主修成立）
`hardening.py:629-641`：`beat()` 仅在 `last_key is None or key != last_key` 时刷新 `self.last`；`key=None` 永不刷新。**实测 CF1：同 key 循环 40s → `stall_no_progress:30.0s`（silent_for=30.2s）**。
（旧语义已复刻为测试内 `_LegacyStallGuard`（`run_selftest.py:596-611`）用于 RED——属「模型红」，见 §5。）

### ② obs 签名：**仍未剔除无条件增长计数**
`e4b_safe_runner.py:1608-1614`：
```
len(http_samples), sum(changed log), sum(ok eval), sum(dom markers), panel_open
```
其余 4 项都是真进展，**但 `len(http_samples)` 每个探针节拍（2s）无条件 +1**（`obs_on_record` 无条件 append，超时样本也算）。⇒ 循环在跑而系统零进展时签名仍每 2s 变化 ⇒ STALL 不触发。
**实测 CF1b：同样的守卫 + 每 2s 增长一格的计数 → 40s 零进展，`raised=null`（silent_for=1.8s）**。
影响半径有界（`obs_deadline=120s` + 熔断 `BLOCKED(api_hung)` 兜底），但 **D1「30s 无进展早停」在观测窗内仍不成立**，且 `RESULT.md §七` / `PATCH_DIFF §5`「每 tick 无条件增长的计数已从签名剔除」为**过度声明**。

### ③ boot 接入 StallDetected → BLOCKED
`e4b_safe_runner.py:836-848`：`boot_stall.beat(listener 布尔签名)` → `except H.StallDetected` → `boot_gate_block="BLOCKED(stall_no_progress)"` + `base["boot_stall"]`，并顺带写资源样本。签名（listener 就绪布尔）是真进展，语义正确。

### ④ case-1 GREEN 承重
`selftest/run_selftest.py:283-307`（9 条断言）：`gone` / `child_gone` / `have_report` / `exit_reason=="parent_dead"` / `killed` 全 ok / `killed[0]`=root `/T` / root+child ∈ `pre_kill_pids` / `dev_pids_after==[]` / 事后无 pre-kill pid 存活 / `sentinel.source=="watchdog_launcher"`。
**反事实 CF2**（看护器改为不杀）→ 实测 `FAIL(green_failed)`，`AssertionError: dev root survived parent death beyond 12s` ⇒ 断言承重成立。

### ⑤ 8192 全链路一致
`hardening.py:376`（`boot_precondition_ok(..., floor=AVAIL_FLOOR_MB=8192)`）；`runner:378-380` 改为委托；内嵌 selftest `:520-522` 改为 8192/8191.9；`PATCH_DIFF §3/§9`、`RESULT.md §七` 均为 8192。全仓 `9500` 仅剩 PATCH_DIFF「原实现」列与修复说明中的历史引用，**无 live 判据残留**。
独立核验：`--phase selftest` 内嵌 13/13 PASS（含 `GREEN_precondition_8192_allows_boot`）。

### ⑥ detached 旁路 REFUSED
`hardening.py:664-679`：`boot/panel_observe` 恒 `blocked`，即使 `allow_flag=True` 也只返回 `allow_flag_ignored=True` + `warning="REFUSED…"`。`runner:2109-2120` 写 `BLOCKED(...)` 并输出 `ARTIFACT_STATUS`。12 案 GREEN 实测原始输出：
`{"boot_with_flag":{"blocked":true,...,"allow_flag_ignored":true,"warning":"REFUSED: --allow-detached-phases no longer opens the detached single-phase mode; use --phase run"},"run":{"blocked":false}}`

### ⑦ watchdog pre-kill
`dev_watchdog_launcher.py:52-75`：`pre = H.pids_in_tree(root)` → `/T` → 对 pre 中仍存活者逐个 `/F` → `post_alive`；`finally` 写 `pre_kill_pids` + `dev_pids_after = post_alive`（不再恒空）。本轮 watchdog.json：`pre_kill_pids=[20212,9964,22272]`、`dev_pids_after=[]`、`killed[0]={pid:20212,tree:true,ok:true}`。

### ⑧ resources 采样
`hardening.py:381-398` 单写者（读-追加-写，样本上限 200）；`runner:196` 委托；`runner:848`（boot 每次 gate）、`:1637`（observe 每 10s）接线。case 10 GREEN：samples 1→3、`phase=observe`、`status=BLOCKED`。

### ⑨ sentinel 顺序
`e4b_safe_runner.py:2004-2011`：写 cleanup.json → **`stop_sentinel()`** → `close_sentinel()`；`_run_all_phases:2074` 的 stop 变幂等 no-op。case 11 RED 实测「close→stop 会在 0.05s 内重建 sentinel」→ AssertionError；GREEN `closed_ok=true`。

### ⑩ fail-closed
`hardening.py:348-369`：`avail is None → BLOCKED(resource_avail_unmeasurable)`；`dev_tree_rss is None → BLOCKED(dev_tree_rss_unmeasurable)`。`:177-206`：`_error` 透传 → `shared_owner_unobservable`（NOT ok）。CF3 原文见 §4。

### ⑪ 队列有界
`hardening.py:433-434` `queue.Queue(maxsize=max_concurrency*4)`；`:495-513` spawner `put(timeout=0.2)` + `queue.Full` 分支（不阻塞、不无限积压）。case 4 断言 `queue_maxsize==max_concurrency*4`。

### ⑫ dev_lock 口径（部分）
`hardening.py:759-790` 记录 `offset / runtime_ports_path / runtime_ports_pid / tag / offset`，冲突时回传 `owner_offset / owner_runtime_ports_path`；`runner:726` 传 `RT_PORTS`。**未实现**「rp.pid 存活 → 拒绝 spawn」（P2-1 原口径），实际由 `port_free`（`:607,737`）+ `instance_db_exists`（`:621`）兜底——半死实例若仍占口则会被端口门拦下；若半死且不占口则漏。

## 2. 独立重跑（F40 唯一入口，120/120/30/30）

| # | 对象 | run_id | 结果 | 墙 | orphans |
|---|---|---|---|---|---|
| A | `run_selftest.py`（12 案） | `20261116T044416Z_22748` | **PASS** exit 0，`{PASS:12}`，内层 wall 12.013s / self_rss 24.8MB | 12.371s | `[]` |
| B | 内嵌 `--phase selftest`（13 检查） | `20261116T044434Z_18832` | **PASS** exit 0，13/13 | 0.543s | `[]` |
| C | 自造反事实 | `20261116T044440Z_26020` | **PASS** exit 0，`ALL_EXPECTATIONS_MET=true` | 25.262s | `[]` |

- 复跑用 **byte-identical 副本**（5 文件 sha256 与原件一致：`DEA6B32C…`/`F761875B…`/`DD7E3860…`/`B10FDC1E…`/`4208BB0F…`），未写对象目录。
- 内嵌 selftest 因 runner 硬编码 `BASE`，复核侧用写重定向包装（`run_embedded_selftest.py`）——对象 `run/e4b/selftest/selftest.json` 仍为 12:38:03（作者轮），未被本回合改写。
- 12 案逐案 red/green/self 全 True；关键 GREEN 明细见 §1。

**RED 可红性（新增项）**
- 真红（行为级）：#1（真实 legacy detach）、#3（真实 legacy 门 + None fail-open）、#5、#6（同 key 40s，旧语义复刻）、#7（真实 legacy 锁）、#8（真实 legacy guard + `_error`）、#11（真实 close→stop 重建）、#9。
- 弱/模型红：#4（`simulate_legacy_http` 常量模型）、#12（`_legacy_decision` 手写模型）、#10（合成 legacy 形态后断言其缺样本）；#6 的旧语义为**复刻模型**（旧代码已不在文件内，复核 1 已实证旧行为）。
  → 不构成恒真；但 #4/#12/#10 属「模型红」，证明力弱于导入旧代码，建议在 RESULT 中标注口径。

## 3. 自造反事实（原文，`cf/counterfactuals.json`）

```json
"CF1_stall_same_key_40s": {"raised": "stall_no_progress:30.0s", "silent_for_s": 30.2, "expect": "stall", "ok": true},
"CF1b_growing_counter_40s": {"raised": null, "silent_for_s": 1.8, "expect": "no_stall(residual)", "ok": true,
                             "note": "signature changes because the counter grows unconditionally"},
"CF2_caretaker_failure": {"case_status": "FAIL", "reason": "green_failed",
                          "green_observed": "AssertionError: dev root survived parent death beyond 12s", "ok": true},
"CF3_unmeasurable": {"avail_none": {"ok": false, "reason": "BLOCKED(resource_avail_unmeasurable)"},
                     "tree_none": {"ok": false, "reason": "BLOCKED(dev_tree_rss_unmeasurable)"},
                     "boot_precondition_none": false, "ok": true}
```

## 4. 原文件未改 / 共享面未动

- `e4b_repro2_20261116/e4b_repro2.py` sha256 = `26B2EF8D96F7B9B5…`（前缀一致）✔
- `e4b_repro_20261116/e4b_repro.py` sha256 = `85F9A7B1D424FA41…`（前缀一致）✔
- 共享面快照（本回合末）：`4096` = opencode pid **15880**（LISTEN）；`8770` / `23333` 当前无 LISTEN；`5230/9390/23390`（dev-57）无 LISTEN。
- 本回合未 bind / 未 connect / 未 kill 任何共享面进程；三次 F40 只 spawn python 静态 selftest，`orphans=[]`，无 fake_dev / sleeper 残留。
- 写面仅 `verify_20261116_r2/**`；对象目录 mtime 未变（`selftest/latest_summary.json` 12:38:03、`run/e4b/selftest/selftest.json` 12:38:03、`run/e4b/run_result.json` 12:09:42）。

## 5. 残留与建议

| # | 残留 | 级别 | 说明 |
|---|---|---|---|
| R2-1 | obs 签名仍含 `len(http_samples)`（`runner:1609`）→ 观测窗 30s STALL 不可达 | **中** | 修法：剔除原始样本计数，改用系统侧状态量（如 `max_timeout_streak`、`ok` 计数、日志 changed 计数），或显式撤销「obs 窗 30s stall」声明并以 `obs_deadline`+breaker 为唯一早停 |
| R2-2 | dev_lock 未以 `runtime_ports.pid` 存活作拒绝条件 | 低 | 由端口/instance_db 兜底；建议补 rp.pid 存活 → `BLOCKED(runtime_ports_owner_alive)` |
| R2-3 | RED 口径：#4/#10/#12 为模型红/合成前置 | 低 | 非恒真，但应在 RESULT 标注「模型红」，避免被读成「旧代码实测」 |
| R2-4 | runner 无 `BASE` 覆写，`--phase selftest` 必写对象目录 | 低 | 仅影响复核方卫生（本回合用重定向规避）；非产品缺陷 |

> 是否以 R2-1 阻断 live：属 PL 裁决。若接受「快速熔断 + 120s 观测墙」为兜底，须**同时把「30s 无进展 STALL」从不变量降级为注释级目标**，不得再作为通过判据表述。

## 6. 边界声明（自证）

**未起 dev、未跑 live、未重启共享核/桥、未改被核文件**；仅只读勘察 + F40 静态 selftest 三次（含 1 次自造反事实）。
**E4b live 仍需 PL 放行；F701-a 未闭合；R14 未跑。**
