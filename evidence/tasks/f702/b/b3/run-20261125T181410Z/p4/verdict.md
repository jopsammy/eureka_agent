# B3 / G09 · 判定（人类裁决 A 落地后 · 机制级 · 待独立复核）

> 轮次：2026-11-26 · 执行 **B3-G09-GATE-1 选项 A（fencing-first）**。
> **三值：`已闭合`**（机制级；判定 owner = 面-B leader + 待独立复核）。
> run-scoped：`test_reports/f702/b/b3/run-20261125T181410Z/`；B3 RED→GREEN 基线见 `run-20261125T173546Z/`（未编辑保留）。

## 0. 人类裁决（原文引用）
> **B3-G09-GATE-1 选 A = fencing-first**（2026-11-26）：接受「终态即释放 lease；迟到写入返回 `EUREKA_FENCING_STALE`」；不保留 `EUREKA_SESSION_TERMINAL` 旧码；不走 s0601（store 判定顺序属模块内实现，public 未定义该顺序）。

## 1. 本轮改动
- `session/test_run_revival.py:142`：期望码 `EUREKA_SESSION_TERMINAL` → `EUREKA_FENCING_STALE`（+ fencing-first 注释）。sha256 `bc12220a…` → `bfce7fd9…`。
- `session/execution.py`：**未改**（sha256 仍 `37429ed…`，B3 语义保持上一轮）。
- 变更档：`.trae/documents/20261126_模块i_F702_B3终态租约释放与fencing-first口径.md`。

## 2. run2 复活证据（关键）
`test_run_revival_after_terminal` 第③段「run2 复活」真实执行并通过：
- `POST /session/{id}/prompt_async` → **status = 204**（<400）。
- run1 terminal seq = 3；run2 `run_start_seq = 3`；`state = busy`；run2 `fencing_token = 4`（token 已轮换：2→4）。
- run2 收尾 terminal `seq = 7`，reason `interrupted`；session seq 连续单调。
- 证据：`test_reports/r15/w1/e7/green/second_prompt.json`、`run_revival.json`。

## 3. 六条判据（四值）

| # | 判据 | 四值 | 证据 |
|---|---|---|---|
| m1 | 正常完成 → released | **PASS** | `run-20261125T173546Z/p3/green/m1`（RED: `p1/red/m1`） |
| m2 | 安全阀终止 → released | **PASS** | `p3/green/m2`（RED: `p1/red/m2`） |
| m3 | interrupt → released，终态先于 release | **PASS** | `p3/green/m3`（RED: `p1/red/m3`） |
| m4 | 无 FENCING_STALE（n≥20 并发 renew） | **PASS** | `p3/green/m4` |
| m5 | E12 不回归 | **PASS** | `p3/regress-e12`：8 passed |
| m6 | B1 回归（V1–V4 + 58） | **PASS** | V1–V4+step5 9/9 PASS；58 = 8+26+8+16 = **58 passed**；期望码已更新，run2 复活已验证 |
| 补 | adopt closed → released | **PASS** | `p3/green/madopt` |

本轮聚焦复跑：`p1/green`（B3 探针 5/5 PASS）、`p1/revival`（revival 6 passed）。

## 4. 回归（pytest 汇总原文）

| 套件 | 证据 | 汇总 |
|---|---|---|
| revival 全套 | `p1/revival` | `6 passed in 0.99s` |
| e12 | `p3/regress-e12` | `8 passed in 0.36s` |
| exec（cancel+execution） | `p3/regress-exec` | `26 passed in 5.85s` |
| txfence（tx4+tx6+revival） | `p3/regress-txfence` | `8 passed in 2.03s` |
| r15（run_contract+authority+terminal_route） | `p3/regress-r15` | `16 passed in 0.58s` |

**58 套件 = 8 + 26 + 8 + 16 = 58 passed。**

## 5. 写面纪律（`p0/snapshot_diff.json`）
- changed：**仅** `test_run_revival.py`（本轮）；`execution.py` 未改。
- unchanged：`aep/**`、`public/**`（全量）、`event/store.py`、`http_api.py`/`router.py`/`config.py`/`builtin_tools.py`/`model_runner.py`/`tool_intent.py`/`u0_http_bridge.py`。

## 6. 结论
- **三值 = `已闭合`**（机制级；判定 owner = 面-B leader + 待独立复核）。
- 人类裁决 A 的期望码已落地；run2 复活功能代价 = **无**（status 204，新 run 证据完整）。
- 未同步全局闭合（未写 `current-note.md`；G2 归主线程）。
