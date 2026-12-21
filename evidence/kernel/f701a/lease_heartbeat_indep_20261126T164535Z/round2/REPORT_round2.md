# F701-a 租约心跳 · 独立复验收口（Round 2）REPORT

- 角色：独立复核者（延续上轮，仍只读源码 + 跑测试，不改实现方产物）。
- 时点（UTC）：2026-11-26T17:14Z（接续）→ 收口。avail 起始 11153MB、收口 ≥6144（全程过资源门）。
- 写面：仅 `test_reports/f701a/lease_heartbeat_indep_20261126T164535Z/round2/`（probe_A.py / probe_A_out.txt / leaf_runs/ + 本文件）。
- 元纪律：本体与叶均已显式召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）。
- 方法：本体自读源码 + 自跑行为探针（`round2/probe_A.py`）；测试运行外置单叶（`round2/leaf_runs/`），本体对叶原始输出逐条抽检。
- 源码快照：`execution.py` mtime `2026-11-26T17:10:49Z`、sha256 `8CED60BBB4ECF935C9FBDFD8FE5369FCA08C6F6F0B16AA26173E37C64593C25E`（与实现方 `sha256_env_readback.txt` 的 `8ced60bb…` 一致）；测试文件 mtime `17:13:20Z`、sha `0758d226…`。

---

## 0. 总判定

**A–F 三处缺口全部真实闭合 → 证据级由上轮 `PARTIAL` 升为 `FIXED`。**（缺陷运行时判定上轮已 FIXED，本轮保持。）
- 唯一**事实更正**（非缺陷、不降级）：人类前提「TTL=300000 时 interval=10s」**不成立**——现 helper 实测为 **2.5s**（`margin/2000` 恒胜；10s 仅在 `margin≥20000` 出现）。2.5s 更紧、更安全。
- 残余风险仍在（非本次三缺口范围，见 §F）：抖动 ≥2.5s 丢窗不自愈、持锁长 op、legacy 无心跳、远端 gateway TTL 错配、墙钟回拨。

---

## A. 代码面 — **成立（附一处前提更正）**

[已证实] **无第二内联公式分叉**：全模块非测试 grep `ttl_ms/3000 | margin.*/2000` 仅命中 `execution.py:59` 一处；心跳调用点 `execution.py:1178` `interval = lease_heartbeat_interval_s(ttl_ms, margin_ms)` 直接调 helper。helper 定义 `:49-59`，公式 `max(0.2, min(10.0, ttl_ms/3000.0, margin_ms/2000.0))`，与抽取前逐字等价。

[已证实] **默认 TTL 与返回值**（本体 `round2/probe_A.py` 实跑，非口算）：
```
ttl_ms= 30000  ->  interval_s=2.5   (<= margin/2 = 2.5? True)
ttl_ms=300000  ->  interval_s=2.5   (<= margin/2 = 2.5? True)
illustrative: ttl=300000 margin=20000 -> 10.0
```
- → **TTL=30000 ⇒ 2.5s ✅**；**TTL=300000 ⇒ 2.5s（不是 10s）⚠ 前提更正**：人类/实现方如预期「300000→10s」则与实际不符；实际因 `margin_ms/2000=2.5 < 10` 恒胜，interval 两档皆 2.5s。10s 只有在 `margin≥20000` 才出现。此为**更安全**的偏差，不影响修复正确性，但需登记避免误判。
- ttl 下限：`ttl=100/1000 ⇒ 0.333s`（`max(1000,int(ttl))`，正常）。

[已证实] `config.py:91` `lease_ttl_ms: int = 30000` 默认未变。

[已证实] **`event/lease.py` 过期语义未破（行为核验，非 diff）**：TTL=30000 实跑——
| 场景 | 结果 |
|---|---|
| renew@29900ms（< expires=30000） | `ok`，token 1→2，expires→59900（=29900+30000） |
| renew@30000ms（== expires） | `EUREKA_FENCING_STALE`，`lease_state='expired'` |
| 边界 29999ms / 30001ms | 29999 `ok` / 30001 `STALE expired` |

⇒ 符合既有 `expires_at_ms <= now ⇒ STALE` 语义（边界含等于判过期）。**声明：这是行为核验，不是 `lease.py` 的 diff 核验**（本环境无法判定该文件是否被改；以行为断言其对外语义不变）。

---

## B. RED/GREEN 有效性 — **成立**

叶独立跑（`round2/leaf_runs/b_red_cadence.txt` / `b_green_cadence.txt`）：`old_cadence` **1 passed (0.20s)**、`production_cadence` **1 passed (0.20s)**。

判据核读（本体）：
- **RED `test_old_cadence_never_renews_at_default_ttl`（test:557-628）**：`_prepare_fenced_session`→`_ensure_lease_locked` 经真实 `AepController`→真实 `LeaseStore` 取真租约（test:553,569），base 时刻取 `expires0-ttl`；按旧 cadence 10s 推进，**真实调用** `_maybe_renew_locked`（test:585），读**真实** `sess.fencing_token/lease_expires_at_ms`。断言 `successes==0`、`failures>=1`(STALE)、`token==token0`、`expired`、`expires==expires0`（test:620-626）。**非自造数字、可证伪**（若 cadence 落进 [25,30) 必成功，断言即红）。[已证实]
- **GREEN `test_production_cadence_renews_before_expiry_at_default_ttl`（test:631-694）**：`interval_s=lease_heartbeat_interval_s(30000,5000)` 断言 `==2.5` 且 `<=margin/2`（test:643-645）；按 2.5s 推进真实 `_maybe_renew_locked`，读真实 token/expires；断言 `successes>=1`、`token>token0`、`expires>expires0`、`expires>now`（test:687-692）。实跑首续在 t=25s token 2→3、expires 推后（对应 `logs/green_cadence_prod.txt`）。[已证实]
- **无恒真、无 skip 当通过**：两用例无 skip 标记；断言均绑定真实 LeaseStore 事实。RED 现在**不需改源码**即可对「旧 cadence」判失败（上轮缺口已消除）。[已证实]

---

## C. 去 flaky — **成立（5/5 全绿，case2 不再 flaky）**

叶独立连续 5 次（`round2/leaf_runs/c_run1..5.txt`）：
| run | 结果 | 耗时 |
|---|---|---|
| 1 | `5 passed, 1 skipped` | 38.46s |
| 2–4 | `5 passed, 1 skipped` | ~38.4s |
| 5 | `5 passed, 1 skipped` | 38.44s |

- **5/5 全绿**，skip=慢臂 `ttl-30s-default`（预期），**零 failed**。另 `-k ablation` 单跑 ×3 均 `1 passed`（0.22–0.24s）。
- 根因消除到位（本体核读 test:418-497）：`_ManualClock` 同源注入 `LeaseStore.clock_ms` 与 `port.now_ms`（test:109-119,274-275,435-437），过期确定、与 prompt 延迟无关；`_EventDrivenRunner` 以 `entered`/cancel 驱动（test:198-231,446,494）；reclaim 后 `worker.join(timeout=10)` 再断言 `not worker_alive`/`terminal_reason!=completed`/`cancel_seen`/`state_after_join=="terminal"`（test:460-495）。上轮两根因（时间原点竞态、终态竞态）均被结构性消除。[已证实]
- 副作用：ablation 由 `_BlockingRunner`（~18s）改 `_EventDrivenRunner`（~0.22s）；**全量快套件 38s（比上轮 ~57s 更快），无 CI 变慢**。

---

## D. 适配器证据真实性 — **成立（默认 TTL、非掩盖）**

`adapter_runs/slow30_20261126T172039Z/summary.json`（本体直读）：
- `preflight.avail_mb=8587.9`（≥6144）、`approval_ok=True`；`case.status/adapter_status=PASS`、`exit=0`、`wall=33.673s`、`counts={PASS:1,...}`。
- `args`：`case_timeout=150`、`whole=300`、`stall_s=0`、`approved_overrun=True`、`approval_ref=f701a-leafE-slow30`。
- 命令（`logs/adapter_slow30.txt`）：`python -m pytest test_f701a_lease_heartbeat.py -q -k ttl-30s-default`，stdout `1 passed, 5 deselected in 32.26s`。
- **真默认 TTL** [已证实]：slow 臂经 `_make_runtime(30000,...)`→`LeaseStore(ttl=30000)`+`AepController(lease_ttl_ms=30000)`+`ExecConfig EUREKA_LEASE_TTL_MS=30000`；`EUREKA_F701A_SLOW_DEFAULT_TTL=1` 开启该臂（`sha256_env_readback.txt` env readback）。
- **有无被掩盖**：`--approved-overrun` 仅为声明 whole 300>120 的合规参数（实跑 33.7s 完成，非失败掩盖）；`--stall-s 0` 关的是「30s 无输出即 STALL」探针——因 `pytest -q` 末行才输出、该臂 ~32s 会误报 STALL，属合理适配；仍有 case_timeout=150 / whole=300 兜底，且**实际 PASS 非挂起**。无误判通过。[已证实]
- **更正后的表述与事实一致**：上轮「PASS 1/1」范围夸大已被更正为「尝试1 BLOCKED(whole300>120)、尝试2 STALL、尝试3 PASS」并登记 [已证实]，不再夸大。

---

## E. 回归 — **成立**

叶独立跑（`round2/leaf_runs/e_regression.txt`）：`test_r15_e12_lease_reclaim.py + test_execution.py` = **28 passed (3.41s)**，零失败。（与实现方 `flakyfix_regression.txt`「70 passed」（四文件合计）口径相容：本处只抽两文件。）

---

## F. 总判定与残余

| 缺口 | 状态 |
|---|---|
| 1 去 flaky | **已闭合**：5/5 全绿 + ablation ×3 全绿；ManualClock+EventDrivenRunner+有界 join，根因结构性消除。 |
| 2 适配器覆盖默认 TTL | **已闭合**：slow30 默认 TTL=30000 适配器 PASS（rc0/33.7s、avail 8587、非掩盖）；表述已更正不夸大。 |
| 3 非改源码 RED | **已闭合**：helper 抽取单一公式、调用点一致；RED 以真实 `_maybe_renew_locked`+`LeaseStore` 对旧 cadence 判失败（不需回退源码）。 |

- **证据级：`PARTIAL → FIXED`**（三缺口全闭合，独立复算一致）。
- **新引入问题核查**：helper 抽取默认行为未变（TTL=30000 仍 2.5s，`probe_A` 实测）；`_ManualClock` 仅测试内、`clock_ms` 默认 None，**未泄漏生产**；测试**更快**（38s vs 57s），无 CI 退化。[已证实]
- **事实更正（非缺陷）**：`TTL=300000 ⇒ 2.5s`（非 10s）；建议实现方/人类同步该认知。
- **残余风险（不阻断本轮三缺口，建议后续加固）**：
  1. 心跳抖动 ≥2.5s 丢窗后 renew 持续 STALE、3 连败放弃且**不 re-acquire 自愈**（`execution.py:1188-1200` + `lease.py:271`）——建议 renew 遇 STALE 时尝试 re-acquire。
  2. 持 `sess.lock` 的长 op 可饿死心跳（`:1184`）；当前长阻塞在锁外，非主因。
  3. `runner=None`(legacy) 无心跳；远端 gateway TTL 与 shard config 错配；墙钟回拨——既有设计边界。

---

## 证据清单（本轮）
- `round2/probe_A.py` / `round2/probe_A_out.txt`：helper 值（2.5/2.5）+ LeaseStore 29.9/30.0 行为核验。
- `round2/leaf_runs/c_run1..5.txt` / `c_ablation_run1..3.txt`：5 次全绿 + ablation ×3。
- `round2/leaf_runs/b_red_cadence.txt` / `b_green_cadence.txt`：1 passed ×2。
- `round2/leaf_runs/e_regression.txt`：28 passed。
- `round2/leaf_runs/RESULT.md`：叶逐条整理。
- 实现方证据（直读，非采信）：`adapter_runs/slow30_20261126T172039Z/summary.json`、`logs/adapter_slow30.txt`、`logs/sha256_env_readback.txt`、`logs/{red_cadence_old,green_cadence_prod}.txt`、`logs/flakyfix_run1..5.txt`、`logs/flakyfix_regression.txt`。

## 复算命令（一跳）
```powershell
& D:\miniconda3\python.exe "D:\eureka_agent\test_reports\f701a\lease_heartbeat_indep_20261126T164535Z\round2\probe_A.py"
Push-Location "D:\eureka_agent\modules\模块i_EurekaProkaryon\session"
& D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider          # 5 passed 1 skipped
& D:\miniconda3\python.exe -m pytest "test_f701a_lease_heartbeat.py" -q -p no:cacheprovider -k "old_cadence or production_cadence"
& D:\miniconda3\python.exe -m pytest "test_r15_e12_lease_reclaim.py" "test_execution.py" -q -p no:cacheprovider
Pop-Location
```
