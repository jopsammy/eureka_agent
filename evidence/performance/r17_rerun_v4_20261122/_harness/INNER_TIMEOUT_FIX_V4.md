---
timestamp: "2026-11-22 23:40:00"
issue_id: "R17-RERUN-V4-GATE-PROBE2"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/r17/_harness/stop_pilot_r17.py"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/redfirst_timeout_v4.py"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/redfirst_timeout_v4.json"
affected_modules: ["R17-MDLT-harness"]
---

# R17-RERUN-V4 叶 GATE-PROBE2：内层超时分类 + 有界重试（先写后改）

## 1. 问题分析

**现象**（`runs/R17_ORACLE_PROBE10/PROBE10.md`）：9 例里 5 例死在 pre-gate 内层
`asyncio.wait_for` TimeoutError，被 `main()` 的裸 `except asyncio.TimeoutError` 统一写成
`probe_total_wall_exceeded`（GATE_FIX 已改为按 wall 时长拆 `inner_timeout_mislabel`），
但**没有任何一步知道是哪一步超时**：`reason=inner_timeout_mislabel`、无 step、无 retry_n。

**根因**（file:line，改前）：
- `stop_pilot_r17.py:620` `async with rp.open_cdp() as cdp`：`Cdp.__aenter__` 内部
  `websockets.connect(open_timeout=5)` + `cmd(timeout=10)`（`test_reports/f27/r9/probes/cdp_common.py:179-190`），
  连接超时以 `asyncio.TimeoutError` 冒出，未分类（PROBE10 S2-03 wall=7.75s 即此形态候选）。
- `:621` ensure_agents / `:622` ensure_madoka_eureka / `:623` snap / `:645` bind_active_root /
  `:669` inject_robust：全部裸 `wait_for`，任一处超时即冒泡到 main。
- `:857` ensure_cluster_fullscreen 有 `except Exception` 但**不区分 TimeoutError**。
- `:860` `B.read_layout` 完全裸调用（无超时/无分类）。
- `:1028` `ENUM_IDS_JS`、`:1092/:1140` `OBS_MULTI`：裸 eval，异常冒泡成
  `gate_class=tui/gate_subreason=exception`。
- `main():1343-1353`：任何 TimeoutError 只能事后按 wall 猜，不能归因到步。

**影响范围**：仅器械层（R17 MDLT harness）。判据（valid / t_ui / gate 语义）不改。

## 2. 修复方案

1. 新增 `StepFailure` + `classify_step_error()` + `_step()`：每次内层调用显式指定
   `step` 名、超时、重试次数、总预算、以及可选的 case `deadline` 预留。失败分三类：
   `step_timeout` / `cdp_error` / `dom_error`；结果逐次落 `rec["step_events"]`
   （`step, attempts, retry_n, timeout_s, outcome, kind, err, elapsed_ms`）。
2. `_cdp_session()`（asynccontextmanager）包住 `rp.open_cdp().__aenter__`，有界重试；
   连接失败 ⇒ `cdp_error`/`step_timeout`，**不再**冒泡成总墙。
3. 可恢复 setup/read 步骤加**有界重试**：`ensure_agents` / `ensure_madoka_eureka`
   （各 ≤1 次重试 + 总预算），`snap`/`read_layout`/`OBS_MULTI`（≤2 次重试，单次 ≤12-15s），
   `bind_active_root`、`inject_prompt`（不重试；inject 仅当 `ok=false` 明确未注入时再试一次，
   超时一律不重试以免重复起 run）。
4. 每次尝试的 timeout 再以 `deadline - now - 预留(POST_GATE_RESERVE_S)` 截断——
   内层步骤**不可能再吃穿 118s 真墙**；真墙仍由 `main()` 的 118s `wait_for` +
   `classify_wall_reason` 负责。
5. `main()` 新增 `except StepFailure`：写 `reason=f"{kind}:{step}"`、
   `gate_class ∈ {cdp,dom,wall}`（不新增第五值/不改 GATE_CLASSES）、
   `gate_subreason=f"{kind}:{step}"`、`failure={...}`、`partial_rec` 扩含
   step_events/step_summary/checks/inject/root。裸 TimeoutError 兜底保留（第二层）。
6. `partial_rec` 增加 `step_events` 与 `failure`，便于逐类计数。

## 3. 实现步骤

- [x] 常量：`STEP_RETRIES` / `CDP_OPEN_TIMEOUT_S` / `CDP_OPEN_RETRIES`
- [x] `StepFailure` / `classify_step_error` / `_step` / `_cdp_session`
- [x] run() 各步骤接入 `_step`（open_cdp/ensure_agents/ensure_madoka/snap/bind/inject/
      fullscreen/read_layout/ENUM_IDS/OBS_MULTI）
- [x] main() 加 `except StepFailure` + partial_rec 扩展
- [x] `redfirst_timeout_v4.py`（RED/GREEN 两跑 + ast.parse）→ `redfirst_timeout_v4.json`

## 4. 预期效果 / 回归

- 预期：内层超时一律带 `step` 与 `retry_n` 归因；重试有界（attempts ≤ retries+1）；
  总墙 118s 仍可触发（wall 类）；valid 判据不动。
- 回归：不改 `valid` 定义、不改 `t_ui` 语义、不改 gate 判据、不改 GATE_CLASSES 词表。

## 5. 最终结果（file:line）

| 修复 | 位置（`test_reports/r17/_harness/stop_pilot_r17.py`） |
|---|---|
| 常量（重试/超时/事件上限/分类映射） | `:100-108` |
| `StepFailure`（kind/reason/gate_class/retry_n） | `:483-517` |
| `classify_step_error`（cdp vs dom） | `:519-527` |
| `_step`（有界超时 + 有界重试 + deadline 预留 + step_events） | `:529-586` |
| `_cdp_session`（`open_cdp().__aenter__` 分类 + 重试） | `:595-655` |
| `_partial_view` / partial 键表 | `:760-782` |
| open_cdp 接入 | `:830` |
| ensure_agents / ensure_madoka / read_ui_snapshot | `:831 / :834 / :838` |
| bind_active_root（不重试，失败分类保留原流程） | `:861-868` |
| inject_prompt（超时不重试；`ok=false` 才再试一次） | `:888-913` |
| fullscreen（TimeoutError 单独分类）+ read_layout 走 `_poll_once` | `:1096-1115` |
| enum_ids_at_stop（非致命，记 `ids_error`） | `:1276-1283` |
| observer_install（child / root 两处，失败即分类返回） | `:1345-1354 / :1401-1410` |
| main：`except StepFailure` 先于 TimeoutError；真墙兜底保留 | `:1611-1652` |

**红先证**：`redfirst_timeout_v4.py` → `redfirst_timeout_v4.json` = `PASS`
（`red_ok=true` / `green_ok=true`，5/5：inner_timeout_classified / bounded_retry /
real_wall_still_fires / cdp_error / dom_fallback；`ast_parse.ok=true`，1655 行）。
回归：`redfirst_gate_v4.py` 仍 PASS（4/4）。

**活体证据**：`R17_ORACLE_PROBE10B` 10 例中 **0 例** pre-gate step failure
（probe10 为 5/9 `inner_timeout_mislabel`）；每例 `step_events` 8 条全 ok。
valid_n=5/10（5 PASS / 2 tree_short_model / 3 root_dom_no_flip），见
`runs/R17_ORACLE_PROBE10B/PROBE10B.md`。
