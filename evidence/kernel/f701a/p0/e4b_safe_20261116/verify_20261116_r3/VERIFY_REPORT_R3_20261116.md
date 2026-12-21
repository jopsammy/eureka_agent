# E4b 安全补丁独立复核报告 3（R2-1 / R2-2 终检 · 静态层）

> 复核叶：E4b 安全补丁独立复核叶（续接，复核 3）→ F701-a-PL · 2026-11-16
> 方法：G0-zero-mask-meta-discipline-ritual（叶角色）→ popper-sword 骨架 + popper-sword-coding
> 边界：只读 + 静态 selftest（F40）；**未起 dev / 未跑 live / 未动共享面 / 未改被核文件**；写面 = `verify_20261116_r3/**`
> 对端：作出「R2-1/R2-2 已关闭」声明的一方（自述不采信）

## 0. 结论

| 项 | 判定 |
|---|---|
| **R2-1（obs 签名无单调量 + 30s STALL 可达）** | **关闭（静态层）** |
| **R2-2（dev_lock 以 runtime_ports owner 存活拒绝）** | **关闭（静态层）** |
| 安全补丁整体 | **可采信（静态层）** — 限定：真实 dev 树 / 真实 hung API / 掉电式父死仍未验证；live 仍需 PL 放行 |

## 1. 签名逐字段审计（R2-1）

实现：`hardening.obs_progress_signature:688-719`（6 元组）；辅助 `http_state_tag:655-668`、`dom_state_hash:673-685`；调用点 `e4b_safe_runner.py:1693-1706`。

| # | 字段 | 取值形态 | 是否无条件单调？ | 判定 |
|---|---|---|---|---|
| 1 | `last_http_state` | 最后一次探针**结果标签** `ok:<status>` / `timeout` / `error:<...>` | 否——同一结果重复不变；计时/计数不进入 | 合法 |
| 2 | `http_timeout_active` | `bool(streak>0)`（有界二值） | 否——raw 递增 `streak` 被**显式排除**（`:698-701` 注释亦载明） | 合法 |
| 3 | `log_last_write` | 最后一次**真实日志写**的 mtime（`runner:1550/1619` 由 `max(mtime)` 产出） | 否——无写即常量；**不是** `time.time()` 直采 | 合法 |
| 4 | `last_eval_ok_ts` | 最后一次**成功** `evaluate()` 的时刻（`runner:1758-1762`，仅成功分支赋值） | 否——失败/超时不推进 | 合法 |
| 5 | `dom_hash` | 最后一次 DOM 快照的**内容** sha256 前 16 位（`:673-685`） | 否——同内容同 hash；快照**计数**不进入 | 合法 |
| 6 | `panel_open` | `bool`（一次性迁移） | 否 | 合法 |

- 全文核查：该函数体内**无 `len(...)`、无 `time.time()/now_epoch`、无 raw streak**（`hardening.py:688-719` 逐行读取）。
- 独立实证（A）：把「样本列表 21 条（42s）+ timeout streak 1→21 单调增长 + 其余冻结」喂给真实 `obs_progress_signature`：
  ```
  distinct_states = 1, field_count = 6
  key = ["timeout", true, 1234.5, null, "c1f2caf13eb77183", true]
  ```
  → 单调量**未泄漏**进签名。
- 独立实证（B）：同一冻结系统经真实 `StallGuard(30s)`：
  ```
  raised = "stall_no_progress:30.0s", silent_for_s = 30.0
  ```
  → **30s STALL 在「样本增长但无真实进展」下可达**。
- 唯一残留敏感性（低，非阻断）：`dom_hash` 的稳定性取决于被观测 DOM 是否含自走元素；若面板内有秒级自变文本，DOM 内容变化会被计为进展。属「内容真变」而非构造性单调量，登记为 caveat。

## 2. CF1b 独立复跑（旧形态必红 / 新形态 STALL）

自造反事实（C，不改被核文件）：
```
legacy key=(len(samples),)  21 条/42s  ->  raised = null, final_samples = 21   # 旧形态确实击穿 30s 判据
state  signature (R2-1)     21 条/42s  ->  raised = "stall_no_progress:30.0s"    # 新形态按预期红转绿
```
被核自带用例复核（F40 独立重跑）：`deadline_stall` GREEN 明细
```
{"stall_same_key":"stall_no_progress:30.0s","stall_after_change":"stall_no_progress:30.0s",
 "refresh_on_change":true,"deadline_expired":true,
 "r2_state_signature_stall":"stall_no_progress:30.0s","r2_distinct_states":1}
```
内嵌 `--phase selftest`：`RED_raw_sample_counter_never_stalls=True`、`GREEN_state_signature_stalls_on_no_progress=True`（16/16 中两项）。⇒ CF1b 已作为 RED 固化，且**真红**（旧形态不 stall 是实测行为，而非恒真断言）。

## 3. dev_lock（R2-2）

实现：`hardening.dev_lock_conflict:828-853`（纯判定，无 IO）；`acquire_dev_lock:855+` 调用；`phase_preflight` 亦用同一判定（`runner:672-...`，`BLOCKED(<reason>)`）；`phase_boot` 冲突原样上报 reason。

| 情形 | 期望 | 实测 |
|---|---|---|
| 无锁 + `runtime_ports.pid` **存活** | 拒绝 `runtime_ports_owner_alive` | ✔（sleeper pid 24696） |
| 无锁 + rp pid 已死 | 放行（`None`） | ✔ `rp_stale_is_none=true` |
| rp pid == 本进程 | 放行（不误拦自己） | ✔ `rp_same_owner_is_none=true` |
| 锁 owner 存活 | 拒绝 `dev_lock_held`（优先级在前） | ✔ |
| **端到端** `acquire_dev_lock(runtime_ports_path=含活 pid 的 rp 文件)` | 拒绝 + 回填 `owner_runtime_ports_pid/path` | ✔ `{"ok":false,"reason":"runtime_ports_owner_alive","owner_runtime_ports_pid":24696,...}` |

现场事实：仓库级 `test_reports/runtime_ports_dev-57.json` 现存 `pid=25956`（11:27:40 遗留），该 pid **当前不存活** → 新判定不会误阻 E4b live；若该 pid 复活/复用则会先 BLOCK（fail-closed，符合 R2-2 意图）。

## 4. 独立重跑（F40 唯一入口，120/120/30/30）

| # | 对象 | run_id | 结果 | 墙 | orphans |
|---|---|---|---|---|---|
| A | 自造审计/反事实探针 | `20261116T050602Z_14672` | **PASS** `ALL_EXPECTATIONS_MET=true` | 1.061s | `[]` |
| B | `run_selftest.py`（12 案） | `20261116T050610Z_25868` | **PASS** `{PASS:12}`，内层 12.168s / 25.9MB | 12.377s | `[]` |
| C | 内嵌 `--phase selftest` | `20261116T050627Z_22600` | **PASS** 16/16 | 0.541s | `[]` |

- 复跑用 sha256 一致副本（`97FB8EB0…`/`F761875B…`/`542C74EC…`/`708C37F4…`/`4208BB0F…`）；对象 `run/e4b/selftest/selftest.json` 仍 12:38:03。
- 12 案逐案 `red=True / green=True / self=True`；内嵌 16 项全 True（含新增 3 项）。
- 无 fake_dev / sleeper 残留。

## 5. 原文件 / 共享面

- `e4b_repro2.py` sha256 = `26B2EF8D96F7B9B5…` ✔；`e4b_repro.py` sha256 = `85F9A7B1D424FA41…` ✔
- 共享面（本回合末）：`4096` = opencode pid **15880**（LISTEN）；`8770` / `23333` 无 LISTEN；`5230/9390/23390` 无 LISTEN。本回合未 bind/connect/kill 共享面；三次 F40 只 spawn python 静态用例，`orphans=[]`。

## 6. 残留（不阻断，登记）

| # | 项 | 级别 |
|---|---|---|
| 1 | `dom_hash` 依赖被观测 DOM 无自走元素；有自走文本时内容变化会被计为进展 | 低（caveat） |
| 2 | 仓库级 `runtime_ports_dev-57.json` 仍留有崩溃窗口的 pid 25956（当前不存活）；活时会被新判定 BLOCK（fail-closed） | 低（证据卫生） |
| 3 | `--phase selftest` 无 BASE 覆写，复核方须重定向（本回合已用包装规避） | 低（卫生） |

## 7. 边界声明

**未起 dev、未跑 live、未重启共享核/桥、未改被核文件**；仅只读勘察 + F40 静态 selftest 三次。
**E4b live 仍需 PL 放行；F701-a 未闭合；R14 未跑。**
