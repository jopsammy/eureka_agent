# B3 / G09 · VERDICT（面-C 启动三锁 ② 读取点）

> **三值：`已闭合`**（机制级；**判定 owner = 面-B leader + 待独立复核**）
> 依据：**人类裁决 B3-G09-GATE-1 = A（fencing-first），2026-11-26**——「接受『终态即释放 lease；迟到写入返回 `EUREKA_FENCING_STALE`』；不保留 `EUREKA_SESSION_TERMINAL` 旧码；不走 s0601（store 判定顺序属模块内实现，public 未定义该顺序）」。

- 支线：F702 面-B ⑥执行引擎 **B3（G09 lease 终态释放）**，T-exec 唯一写者（`session/execution.py` + `aep/**`）。
- 实现证据（RED→GREEN）：`test_reports/f702/b/b3/run-20261125T173546Z/`（未编辑保留）。
- 裁决 A 落地证据：`test_reports/f702/b/b3/run-20261125T181410Z/`（p0..p4）。
- 变更档：`.trae/documents/20261126_模块i_F702_B3终态租约释放与fencing-first口径.md`。
- 代码基线：改前 `execution.py` sha256 `aea301f262214d8d18a3e19a6a62f3ce6ac55def488168b1bca612a0525d100a`（=B1 冻结基线）→ 改后 `37429ed209c8f7a83b943f8893022e541f6a5747a80337f2f103c7abd0a48303`（本轮未再改）；`test_run_revival.py` `bc12220a…`→`bfce7fd9…`（期望码）。

## 一、六条判据（+补充分支）四值

| # | 判据 | 四值 | 证据（run-scoped） |
|---|---|---|---|
| m1 | 正常完成 → lease `active→released` | **PASS** | `run-20261125T173546Z/p1/red/m1`(active) → `p3/green/m1`(released, terminal-before-release) |
| m2 | 安全阀终止（V2 wall_clock）→ released | **PASS** | `…173546Z/p1/red/m2` → `p3/green/m2` |
| m3 | interrupt → released，且终态先于 release | **PASS** | `…173546Z/p1/red/m3` → `p3/green/m3` |
| m4 | 无 `FENCING_STALE`（正常路径 + 并发 renew n≥20） | **PASS** | `…173546Z/p3/green/m4`（n=20，stale=0，token→21，release→released，旧 token 仍拒） |
| m5 | E12 过期回收不回归 | **PASS** | `…181410Z/p3/regress-e12`（8 passed） |
| m6 | B1 回归（V1–V4 注入 + 58 测试） | **PASS** | `…181410Z/p3/regress-*`：**58 passed**（e12 8 + exec 26 + txfence 8 + r15 16）；**人类裁决 A：期望码更新为 FENCING_STALE，run2 复活已验证** |
| 补 | adopt 已关闭(terminal)会话 → released | **PASS** | `…173546Z/p1/red/madopt` → `p3/green/madopt` |

- **m6 说明**：`test_run_revival_after_terminal:142` 期望码已按裁决 A 改为 `EUREKA_FENCING_STALE`（fencing-first）；同用例第③段「run2 复活」实测 `prompt_async status=204`、新 run `run_start_seq=3`、run2 收尾 `terminal seq=7`，通过。

## 二、实现与写面

- `session/execution.py`（B3 主干）：`_release_lease_on_terminal_locked`（566-584）/ `_maybe_renew_locked` 终态守卫（700）/ `_terminate_locked` 全段锁 + 末尾 release（1332-1365）/ `adopt_session` closed 释放（1813-1819）。`aep/**` 未改。
- 本轮仅改 `session/test_run_revival.py:142` 期望码（+ 注释）；变更档见上。
- **未触**：`public/**`（全量 sha256 同）、`event/store.py`、`http_api.py`/`router.py`/`config.py`/`builtin_tools.py`/`model_runner.py`/`tool_intent.py`/`u0_http_bridge.py`、cherry、`current-note.md`（`…181410Z/p0/snapshot_diff.json`）。
- fencing 未放宽（m4 旧 token 仍 `EUREKA_FENCING_STALE`）。

## 三、验证汇总（pytest 原文）

- revival 全套：`6 passed in 0.99s`
- e12：`8 passed in 0.36s`
- exec：`26 passed in 5.85s`
- txfence：`8 passed in 2.03s`
- r15：`16 passed in 0.58s`
- **58 套件合计 = 58 passed**

## 四、面-C 启动三锁读取指引

- 锁②要求：本点有 verdict 且三值非 `未闭合`。**当前 = `已闭合`（机制级；待独立复核）**。
- 直接读取：`test_reports/f702/b/b3/run-20261125T181410Z/p4/verdict.json`（结构化四值 + 裁决 + 复活证据）与 `p4/verdict.md`（人读）；B3 实现基线 `run-20261125T173546Z/`。
