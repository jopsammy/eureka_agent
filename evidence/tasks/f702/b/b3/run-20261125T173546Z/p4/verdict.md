# B3 / G09 · 判定（实现者视角 · 待独立复核 · 不自称闭合）

> 叶：F702 面-B ⑥执行引擎支线 **B3（G09 lease 终态释放）**，T-exec 唯一写者（`session/execution.py` + `aep/**`）。
> run-scoped 证据：`test_reports/f702/b/b3/run-20261125T173546Z/`。
> **判定 owner ≠ 实现者**：本文件为实现者视角证据归集，**不构成 B3 闭合**；三值 `未闭合`（m6 待裁决 + 待独立复核）。

## 0. 预注册 / 红先证

- **红先证两跑**：同一探针在改前（RED，`p1/red`）断言失败、改后（GREEN，`p3/green`）通过。RED 具体为「terminal 后 lease 仍 active」（active-but-terminal），非纸面断言。
- 改前 `execution.py` sha256 `aea301f…`（= B1 冻结基线，B1 未回退）；改后 `37429ed…`。
- 正式执行一律经 `test_reports/_harness/test_entry_adapter.py`（单案 ≤120s / 整轮 ≤300s，均满足；本次各 run total_wall ≤ 35s）。

## 1. 六条判据（四值表）

| # | 判据 | 四值 | RED（改前） | GREEN（改后） | 证据 |
|---|---|---|---|---|---|
| m1 | 正常完成 → lease `active→released` | **PASS** | terminal(completed) 但 lease=**active** | lease=**released**，terminal 先于 release | `p1/red/m1`、`p3/green/m1` |
| m2 | 安全阀终止（V2 wall_clock）→ released | **PASS** | terminal(failed,valve=wall_clock) 但 lease=**active** | lease=**released**，terminal 先于 release | `p1/red/m2`、`p3/green/m2` |
| m3 | interrupt → released，且终态先于 release | **PASS** | terminal(interrupted) 但 lease=**active** | lease=**released**，terminal 先于 release，runner 忽略 cancel 仍收口 | `p1/red/m3`、`p3/green/m3` |
| m4 | 无 `FENCING_STALE`（正常路径 + 并发 renew n≥20） | **PASS** | —（lease 纪律，patch 无关） | n=20：stale=**0**，token 单调到 21，release→released，旧 token 仍拒 | `p3/green/m4` |
| m5 | E12 过期回收不回归 | **PASS** | — | E12 套件 **8 passed** | `p3/regress-e12` |
| m6 | B1 回归（V1–V4 注入 + 58 测试） | **当前不可判定** | — | V1–V4+step5 **9/9 PASS**；58 套件 **57 passed / 1 failed** | `p3/regress-b1`、`p3/regress-exec`、`p3/regress-txfence`、`p3/regress-r15`、`p3/regress-e12` |
| (补) | adopt 已关闭(terminal)会话 → released | **PASS** | adopt 后 lease=**active** | lease=**released** | `p1/red/madopt`、`p3/green/madopt` |

**m6 唯一失败** = `session/test_run_revival.py::test_run_revival_after_terminal`：终态 release 后，同 run 迟到写入命中 fencing 先判（store step 3）→ `EUREKA_FENCING_STALE`（`lease_state=released`），而该 e2e 用例硬钉旧码 `EUREKA_SESSION_TERMINAL`。这是 B3 的**预期语义取代**（更强封口），**非功能回退**；改该测试/契约**超出本叶写面授权** → 闸门。

## 2. 实现摘要（改动文件 + 行号，详见 `p2/impl.md`）

`session/execution.py`（`aea301f…`→`37429ed…`）：
- 新增 `_release_lease_on_terminal_locked`（566-584）：终态 durable 之后 best-effort `controller.release`。
- `_maybe_renew_locked`（692；守卫 700）：终态后不续租。
- `_terminate_locked`（1332-1365）：全段 `with sess.lock`；`request_terminal` 返回→置 terminal→末尾 release（1365）。
- `adopt_session`（1813-1819）：adopt 已关闭会话后立即释放取得的 lease。

`aep/**` **未改**（无需改）。

## 3. 写面纪律（`p2/snapshot_diff.json`）

- changed：**仅** `session/execution.py`（本叶写面）。
- unchanged：`aep/**`、`public/**`（全量 sha256 同）、`http_api.py`/`router.py`/`config.py`/`builtin_tools.py`/`model_runner.py`/`tool_intent.py`/`u0_http_bridge.py`。无 `public/**` 改动 → 无 s0601 触发（测试/契约侧裁决除外，见 §6）。

## 4. 与 B1 / E12 的关系

- **B1 阀语义不变**：V1–V4 注入 + step5 全 PASS（9/9）；未改 B1 触发/终态语义。
- **E12 不动**：`reclaim_expired_leases`/`_reclaim_*` 未改（8 passed）；E12 只处理 busy+过期（接管→idle），与终态 release 互不夺权。
- **死分片恢复**：`router._recover` 本已「先写 terminal 再 release」（非本叶写面）；本叶补齐 `adopt_session` 对 closed 会话的 release，使该 replay 路径终态不残留 active lease。

## 5. 探针器械说明

- stock `FakeEventPort.release()/renew()` 缺 `shard_id`（与 `AepController` 契约漂移）→ 探针用 `ConformantFakePort` 仅补签名；m4 用真实 `event.lease.LeaseStore` 验 token 轮换与并发 renew。器械自检：RED 臂观察到 lease=active（非空/非假绿），GREEN 臂观察到 released 且 terminal 先于 release。

## 6. 闸门包（须父 / 人类裁决）——`B3-G09-GATE-1`

> 终态释放 lease 后，**同 run 迟到写入的拒绝码**由 `EUREKA_SESSION_TERMINAL` 变为 `EUREKA_FENCING_STALE`（fencing 在 store step 3 先判）。既有 R15 e2e 用例硬钉前者。

- **选项 A（推荐）**：接受 B3 语义（terminal⇒released，fencing-first 拒绝）→ 由父/面-B 集成面更新 `test_run_revival_after_terminal` 期望码为 `EUREKA_FENCING_STALE`（+ rules-6 变更档；若认定 append 判定顺序属契约则走 s0601）。→ B3 可闭合。
- **选项 B**：保留 `SESSION_TERMINAL` → B3 回退「仅保留 E12」（移除 `_terminate_locked` 末尾 release + adopt closed 释放；保留 `_maybe_renew` 守卫）。→ m1/m2/m3/madopt 不成立。

本叶**未**改 `test_run_revival.py` / `store.py` / `public/**`；裁决后由相应写者在同一 task_id 续接。

## 7. 结论（不自称闭合）

- **m1–m5 + m-adopt = PASS**（机制级，RED→GREEN 两跑齐备）。
- **m6 = 当前不可判定**（V1–V4/58 中 57 green；1 例为 B3 语义取代，须裁决）。
- **三值：`未闭合`**（m6 闸门 + 判定待独立复核）。未同步全局闭合，未写 `current-note.md`。
