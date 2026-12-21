---
timestamp: "2026-11-22 21:00:00"
issue_id: "R17-RERUN-V4-GATE-PROBE"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/r17/_harness/stop_pilot_r17.py"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/redfirst_gate_v4.py"
  - "d:/eureka_agent/test_reports/r17_rerun_v4_20261122/_harness/redfirst_gate_v4.json"
affected_modules: ["R17-MDLT-harness"]
---

# R17-RERUN-V4 叶 GATE-PROBE：gate 修复记录（先写后改）

## 1. 问题分析（引用 GATE_ANALYSIS.md；不重推翻）

- 根因 G1：`stop_pilot_r17.py` sequential idle 分支（旧 SP:681-684）**无 root_k 守卫**，
  首个 not-busy poll 即 `idle_before_gate=True; break`。evidence：PROBE S2-02 `polls=1`、
  `root.kernel_pending=true`、`busy_polls=0`。
- 根因 G4：idle 是「首个 not-busy 即中」——无连续窗口、无「先见过 busy」前置。
- 根因 G8：外层 `except asyncio.TimeoutError`（旧 SP:972-974）吞掉**任何内层 timeout**，
  统一写成 `probe_total_wall_exceeded_100.0s`，且丢弃 rec 全部阶段字段。evidence：
  8 例 reason=100s 但 `wall_actual_s=7.6-48.5s`。
- G3：`root_last_status_reason` 只读 `session.status`，不读 `session.terminal`。
- G6：refresh 失败 `except: pass`，成功与失败不可分。
- G9：gate 窗口从 run() 起算，与后置 stop/测量共用。
- G12：DOM 读失败无独立类。

## 2. 修复方案（仅改归因/等待，不放宽放行）

1. `TOTAL_WALL_S` 100→118（env `R17_TOTAL_WALL_S`）；gate 预算 `GATE_BUDGET_S=60`
   从 **inject.ok** 起算（env `R17_GATE_BUDGET_S`）。
2. 每次 poll 加硬超时（`R17_POLL_TIMEOUT_S=8`），结果分 `ok/dom_error/cdp_error`；
   后两者**不计 idle、不作树证据**，错误原文入 `poll_errors`（不 pass）。
3. idle 前置守卫 `idle_eligible()`：root_k 已解析 + 注入后至少见过一次 busy +
   `idle_streak>=R17_IDLE_CONFIRM_POLLS(3)` + 跨度≥`IDLE_CONFIRM_S`。
   `IDLE_CONFIRM_S` **未标定**（env 缺省 None）→ 探测中只记录 `idle_marker`，不据此判死。
4. 树不足硬门：`node_count<NODE_MIN` 绝不 stop；root idle/completed/failed + 树不足 →
   `UNDECIDABLE(tree_short_model)`，不 PASS。
5. refresh 仅 `registry_ahead` 触发，≤3 次（1/2/4s）+ 刷新后 2 次稳定读，错误不吞。
6. reason 保留冻结值，新增 `gate_class`/`gate_subreason`（∈
   {root_idle,root_completed,root_failed,root_k_pending,gate_tree,gate_pause,dom,tui,cdp,wall}）；
   假墙拆 `inner_timeout_mislabel`，不再写 `probe_total_wall_exceeded`。
7. 30s 有界 pause 后 DOM 观察（`R17_FLIP_WATCH_S=30`），逐 0.5s 记录
   state/activity/terminated/node_terminal/run_id 时间线；30s 无 flip 做一次只读
   refresh/re-open（`reveal_probe`，`counts_as_t_ui=false`）。

## 3. 实现步骤

- [x] 改常量与新增 helper（`idle_eligible`/`classify_wall_reason`/`classify_tree_short`/
      `_root_truth_class`/`_poll_once`/`_reveal_probe`）
- [x] 重写 gate poll 循环（预算/守卫/refresh/分类）
- [x] 重写 pause 后观察段（30s 时间线 + reveal probe）
- [x] 重写 main() 墙分类（inner_timeout_mislabel 拆分）
- [x] 离线红先证 `redfirst_gate_v4.py`（RED/GREEN 两跑）
- [x] `ast.parse` 自检

## 4. 预期效果 / 回归

- 预期：tree_short + idle 不再判 stop；root_k pending 不再判 idle；假墙分类正确；
  busy 不会被空闲守卫误判。
- 回归：valid 判据（CONTRACT_V4 §5）**不改**；只改 `UNDECIDABLE` 的归因与等待策略。
- 未标定项：`IDLE_CONFIRM_S` 仍 TBD；`busy_n` 树内口径未改（G11，child arm，本叶不展开）。

## 5. 最终结果（file:line）

| 修复 | 位置 |
|---|---|
| 总墙 118s / gate 预算 60s / idle 3 polls / refresh 3 / observe 30s | `stop_pilot_r17.py:56,71,77,85,89` |
| `idle_eligible`（root_k+seen_busy+streak+span） | `stop_pilot_r17.py:416` |
| `classify_wall_reason`（inner_timeout_mislabel 拆分） | `stop_pilot_r17.py:437` |
| `classify_tree_short`（树不足硬门 → tree_short_model） | `stop_pilot_r17.py:452` |
| `_root_truth_class`（status+terminal 第二证据源） | `stop_pilot_r17.py:467` |
| `_poll_once`（ok/dom_error/cdp_error，含 read_layout error 归一） | `stop_pilot_r17.py:509` |
| `_reveal_probe`（30s 无 flip 只读刷新，counts_as_t_ui=false） | `stop_pilot_r17.py:540` |
| gate 预算从 inject.ok 起算 | `stop_pilot_r17.py:745` |
| 30s pause 后 DOM 时间线 | `stop_pilot_r17.py:1182` |
| `main()` 真墙/假墙分类 + partial_rec | `stop_pilot_r17.py:1328,1340` |

**红先证**：`redfirst_gate_v4.py` → `redfirst_gate_v4.json` = `PASS`，`red_ok=true`,
`green_ok=true`，4/4（tree_short_idle / root_k_pending / fake_wall / busy_not_idle）；
`harness_can_go_red=true`；`ast_parse.ok=true`（1375 lines）。
**运行时验证**：`R17_ORACLE_PROBE_VALID1` 1 例 PASS（D_total=693.6ms，identity=0.0，
gate stable=3，wall=39.89s）→ 修复在真实栈上可跑通。10 例探测见
`runs/R17_ORACLE_PROBE10/PROBE10.md`（valid_n=2/9 → STOP_NO_N21）。
