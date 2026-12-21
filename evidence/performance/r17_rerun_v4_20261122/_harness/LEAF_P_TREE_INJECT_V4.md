---
timestamp: "2026-11-22 23:10:00"
issue_id: "R17-RERUN-V4-LEAF-P"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/r17/_harness/stop_pilot_r17.py"
  - "d:/eureka_agent/test_reports/r17/_harness/probe_r17.py"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/redfirst_tree_v4.py"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/redfirst_tree_v4.json"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/measure_inject_timings.py"
affected_modules: ["R17-MDLT-harness"]
---

# R17-RERUN-V4 叶 P：并行树 prompt + 注入鲁棒 + root flip A 类降噪（先写后改）

> 写面说明：本叶写面 = `test_reports/r17_rerun_v4_20261122/**` + `test_reports/r17/_harness/{stop_pilot_r17.py,probe_r17.py}` + dev-70 自有运行时产物。`.trae/documents/` 不在本叶写面，故变更档落本目录。

## 1. 问题分析

### 1.1 tree_short_model（N21V6：7/32 = 21.9%）

- `stop_pilot_r17.py:269-274` 的 `tree_prompt_parallel` / `tree_prompt_longwindow` / `tree_prompt_longwindow_v2` 是
  **损坏 stub（raise RuntimeError）**；root-stop 默认走 `tree_prompt_v3`（`:282`），其 fanout 约束为
  「按顺序一次调用一个，等上一个返回后再调用下一个」＝**顺序树**。
- 结构后果：root 一次只拉 1 个 child，child 一次只拉 1 个孙 → 单轮内节点增长被串行化；10 节点门
  （`NODE_MIN=10`）依赖多轮串行叠加，root 常在树长满前 idle/completed → `tree_short_model`。
- 反证事实（既有证据，非本叶新测）：新核支持一轮内并行 task 调用
  （`modules/模块i_EurekaProkaryon/session/test_a1_model.py`：3/6/8 并行 task 全记录、无 cap/drop）。

### 1.2 step_timeout:inject_prompt（N21V6：6/32 = 18.8%）

- `stop_pilot_r17.py:888-913`：`_step(..., "inject_prompt", timeout=STEP_WALL_S=30, retries=0)` 把
  `P.inject_robust` 整体包成一步；`probe_r17.py:913-969` 内部每步 `timeout=25`，且自带 2 次 attempt +
  hardened fallback + `sleep(1.5)`，最坏路径远超 30s → 整步超时，`step_timeout:inject_prompt`。
- 更关键：外层 `for attempt in range(2)` 在 `inj.ok=False` 时会**再注入一次**；若第一次已提交但读回抖动，
  存在**双 run** 风险。
- 前置步（focus / Insert.insertText / composer readback）本身可重试且无副作用；**提交步**不可重发。

### 1.3 dom_flip_missing A 类（N21V6：3/32，全部 A_run_not_terminated）

- 若 root truth 在 pause 前已是 `completed/failed`（run 早已结束），该样本不是 root-stop 样本；
  当前仍会走 pause → 之后必然 `no_terminal_dom_flip_observed`，被计为 flip 缺口。

## 2. 修复方案

### A) `tree_prompt_parallel_v4(nonce, ping_n, children=4)`

- root：同一轮回复内**一次性并发**发出 `children` 个 `task`（description=`TREE-C{k}-{nonce}`），
  明确禁止「等上一个返回再发下一个」、禁止只描述、禁止自己执行 bash。
- 每个 child：同一轮回复内**一次性并发**发出 2 个 `task`（G1/G2，`ping -n {ping_n}`）。
- root 在全部 task 返回后：先自己执行一次 `bash ping -n 1 127.0.0.1`，再分 3 段写最终报告（每段 ≥400 字符，
  列出各 child 的 OK 行）→ 保持 root streaming，让 pause 在场（沿用 v3 设计）。
- `nonce` 第一行（`wait_nonce_sessions` 依赖）。
- 纯字符串生成（有界 `for`），无 sleep、无无界循环。
- 标定注释：`children=4` → 1+4+8=13 节点 ≥ 10 节点门，留 3 节点余量。
- root-stop 默认改用它；`R17_TREE_PROMPT=v3|sequential` 可回退 v3；`R17_TREE_CHILDREN` 可调 3–6。

### B) 注入鲁棒（只在真实 UI 路径）

- 新增 `probe_r17.inject_robust_v4(cdp, text, recorder=None)`：**分步可归因**（focus / type / read / submit），
  每步独立计时并写入 `rec["inject_steps"]`。
- `stop_pilot_r17.py` 改为三个 `_step`：`inject_pre_focus` / `inject_pre_type` / `inject_submit`；
  前置步有界重试（≤2），提交步 `retries=0`，且**提交尝试后绝不再注入**（用 `submitted` 标志短路）。
- 提交保持真实指针：先 trusted Enter（`Input.dispatchKeyEvent`）；若读回仍非空，再 `hardened_send_real()`
  （CDP trusted pointer）。**不出现 DOM `.click()`。**
- step timeout 按**量测**标定（实测最坏 × 安全系数，写明算式），见 §5。

### C) root flip A 类降噪（不改判据）

- gate 通过后、pause 前查 `_root_truth_class(root_k)`；若 `cls ∈ {completed, failed}` → **不 pause**，
  记 `invalid(root_already_completed)`（`valid` 判据与 `t_ui` 语义不变，仅不再误记为 flip 缺口）。

## 3. 实现步骤

- [x] `tree_prompt_parallel_v4` + 默认分支 + `rec` 记录 `prompt_variant/children/ping_n`
- [x] `redfirst_tree_v4.py` / `.json`（RED+GREEN）
- [x] `inject_robust_v4`（分步计时 + submitted 标志）
- [x] `stop_pilot_r17.py` 注入三步 + no-double-send 短路
- [x] `redfirst_inject_v4.py` / `.json`（超时分类 / 不双发）
- [x] C：pre-pause truth terminal 分支（`redfirst_flipnoise_v4` 覆盖）
- [x] 起 dev-70（自有栈）→ 量测 → 8 例 smoke → 决策 n21

## 4. 预期效果 / 回归

- 预期：树一次性扇出 → `db_nodes≥10` 命中率上升；注入超时可归因到具体前置步且不双 run；
  root 已结束样本不再算 flip 缺口。
- 回归：`valid` 判据、`t_ui` 语义、`GATE_CLASSES` 词表、真实指针路径均不改；不改产品 / public。

## 5. 最终结果

### 5.1 落点（file:line）

| 修复 | 位置 |
|---|---|
| `tree_prompt_parallel_v4`（一次性并发扇出） | `test_reports/r17/_harness/stop_pilot_r17.py:356` |
| root-stop 默认切到 v4（v3 回退） | `stop_pilot_r17.py:985-1010` |
| `INJ_STEP_WALL_S`（= INJ_TOTAL_WALL_S+6 = 26s） | `stop_pilot_r17.py:59-66` |
| 注入改为 phased（`inject_robust_v4`） | `stop_pilot_r17.py:1024-1041` |
| `inject_retry_allowed`（提交后不重发） | `stop_pilot_r17.py:613` |
| `root_already_completed` + C 分支 | `stop_pilot_r17.py:627 / :1432-1447` |
| `_inj_timed` / `inject_robust_v4`（分步计时） | `test_reports/r17/_harness/probe_r17.py:1010 / :1028` |
| 注入 step 墙标定 | `probe_r17.py:993-999` |

### 5.2 红先证（全 PASS）

| 文件 | 结果 |
|---|---|
| `redfirst_tree_v4.json` | PASS：`one_round_concurrent_fanout` / `children_clamped_default_and_gate` / `builder_is_pure_string_generation`（RED 用 v3 顺序 prompt 反证） |
| `redfirst_inject_v4.json` | PASS：`phase_stall_attributed_to_step` / `no_resend_after_submit` / `pre_submit_failure_retryable` / `submit_uses_real_pointer` |
| `redfirst_flipnoise_v4.json` | PASS：`already_completed_root_not_a_stop_sample` |
| `redfirst_timeout_v4.json` / `redfirst_gate_v4.json` | 回归 PASS（未改判据） |

### 5.3 注入量测（`measure_inject_timings.json`，dev-70，n=12）

| 步 | p50 | p95 | max | 标定墙 |
|---|---|---|---|---|
| focus | 10.2ms | 12.2ms | 13.0ms | 5s |
| insertText | 27.2ms | 39.5ms | 42.2ms | 5s |
| readback | 5.3ms | 54.0ms | 108.8ms | 5s |
| enter×3 | 17.4ms | 26.5ms | 32.4ms | 5s |

标定算式：`wall = max(measured_max × 3, floor)`；floor=5s 的理由是失败形态是**多秒 CDP 停顿**
（N21V7 两例在 3s 墙下连续 timeout），不是 handler 成本。`INJ_TOTAL_WALL_S=20`（phase deadline
夹逼），外层 `_step` 26s。

### 5.4 活体结论

- `R17_PAR_SMOKE8`：valid 6/8（75%），0 例注入失败 → 达阈值，进入 n21。
- `R17_ROOT_N21V7`：**UNDECIDABLE(insufficient_valid_samples)**，valid 6/30，`product_anomaly_n=0`；
  失败分布与归因见 `runs/R17_ROOT_N21V7/LEAF_P_N21V7_ATTRIBUTION.md`。
  关键：`dom_flip_missing` 11 例中 **7 例 CDP 读超时 + 4 例 DOM `succeeded`**；A 类 0。
- `step_timeout:inject_prompt` 由 V6 6/32 → 1/30，且该例 `state.submitted=true` 无重发（双 run 防护成立）。
- 未闭合：5s focus/type 墙未活体复跑；CDP 观测稳定性归因；gate 是否需 `waiting_children` 前置（判据级）。

