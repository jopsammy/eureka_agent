# R17-RERUN-3 续跑报告（资源门修复 + R17 重跑）· 2026-11-20

> 角色：R17-RERUN-3 新中层（独立）。本轮：原地修资源门 → 重跑 R17。
> 一句话：**资源门已修复并红先证通过（瞬时误读不再 BLOCK，6144 硬门不变）；重跑中资源不再阻断（~11GB，无 resource_avail_low）；但 R17 门仍被 R-PANEL/注册延迟阻断（DOM max 9 节点 / label 0 / root_k 未解析），n=0、D_total=null、<300 未达成。**

## 1. 资源门修复（原地，不改启动脚本）

### 1.1 根因（file:line）
- `test_reports/_harness/test_entry_adapter.py`：watchdog tick=0.5s（`min(0.5, step30/10)`），`_sample_resources()` 每 tick 只读**一次** `read_avail_mb()`，`evaluate_resources()` **单点** `<6144` 即 BLOCK → 任一瞬时下探（实测 6138.8）即整案 BLOCK，**无去抖**。
- 器械自检：`GlobalMemoryStatusEx.ullAvailPhys` == `psutil.available` == `f02deep_common_r17.free_mb()`（10 次采样 delta=0；当前 ~14266MB）⇒ 指标无分歧，缺陷在**时间维单点判定**。

### 1.2 修复（最小、向后兼容；阈值 6144 不变）
- adapter：新增 `confirm_avail_gate()`——连续 `AVAIL_CONFIRM_TICKS=3` 个 tick（=1.5s 窗口）低才确认 BLOCK；未确认时抬到 floor 抑制误报。preflight 改 `read_avail_mb_stable(3)`（中位）。resources.json 增记 `avail_os_mb_min / avail_low_streak_max / avail_confirm_ticks / instrument_delta_max_mb / instrument_consistent`。
- `f02deep_common_r17.py`：新增 `free_mb_readings()` / `free_mb_stable(5,0.04)`（短突发中位）。
- `probe_r17.py`：采样门改 `L.free_mb_stable(5,0.04)`，res_log 增记 `avail_os_mb` / `avail_min_window`。
- 标定：tick 0.5s × 3 = 1.5s 确认窗（拒绝 <1.5s 瞬时；持续 ≥1.5s 仍 BLOCK）。

### 1.3 红先证（`test_reports/r17_rerun3/evidence/redfirst_avail_gate.json`）
10/10 PASS：
- RED：`evaluate_resources(6000,6144)=resource_avail_low`（阈值未变）；e2e `--avail-floor-mb 100000000` → **BLOCKED**。
- 去抖：单次 6000 不 BLOCK；**连续 3 次** 6000 → BLOCK；6000 后 14000 → streak 归零不 BLOCK。
- GREEN：真实 ~14GB → PASS；`free_mb_stable > 6144`。
- 器械：OS/psutil/L.free_mb 三者一致（delta ≤64MB）。
### 1.4 回归
`test_entry_adapter.py --self-test` → **SELF_TEST_ALL_PASSED=True**（S1–S21，15.7s）。

## 2. 重新 bringup（offset 77，启动脚本未改）
- `--provision`（clean；sessions 199→0；cache→23410）。
- kernel **READY**（pid 23349，healthz/session_status 200，provider injected；lease180s/depth3/rounds12/calls16）。
- bridge **READY**（8788→23349，prokaryon，deepseek-flash）。
- dev **READY/PASS**（reconcile **20000ms/10**；singleton 无冲突；HSG 8798）。
- readiness **ok=true**（cdp/store/route/input/madoka=eureka/model_pinned/agent_api/kernel_status 全 true）。
- 运行期 avail ~11–14GB（远高于 6144）。

## 3. R17 重跑（真实新 root + 现场多级树）

路径：`timing_decomp_r17.py` + `R17_V2=1`（`w16_v2_prompt.py::tree_prompt_longwindow_v2` **完好，非 stub**）+ F40 适配器。**资源门全程未再触发**。

| case | variant | wall | 结果 | 关键 |
|---|---|---|---|---|
| r3v2-001-c2 | C2 | 38.6s | UNDECIDABLE | root_not_resolved（修复前：root_k 立即判定） |
| r3v2b-001-c2 | C2 | 41.9s | UNDECIDABLE | invalid(root_idle_before_gate)（root_k pending 被误判 idle） |
| r3v2c-001-c2 | C2 | **104.1s** | UNDECIDABLE | **gate_not_reached**；149 polls；max_node=**9**；max_label=**0**；busy_n 6–8；**root_k=null（db_nodes=0）** |
| r3v2d-001-c2 | C2 | 102.7s | UNDECIDABLE | 同上；加 `SCENE_SWITCH=current`+`PANEL_REFRESH=kernel` 仍 max_node=9/label=0/root_k=null |

- **n_attempted=4 / n_valid=0 / n_paired=0；D_total=null；A_main/B_render/D_commit/D_DOM=null；<300ms 未达成（UNDECIDABLE，非产品红/绿）**。
- 归因（第二证据源）：结案后 agents.db 已出现完整 v2 树（root `session_*` + TREE-C1G2/C2 等 delegation 行，含 `agent_session_id`），但**在 102s 观测窗内**：DOM `node_count` 封顶 **9**、`label_count=0`、`agents_db_tree=0`、root_k 未解析 → `root_busy` 恒 false。
- 结论：阻塞 = **R-PANEL 面板/注册延迟（产品侧投影缺陷）**，与 R17 REPORT §3.1 一致；**资源门已不再是阻塞**。

### 3.1 本轮为让 R17 可跑所做的 harness 使能（非产品）
- `stop_pilot_r17.py`：① root_k 延迟解析（agents.db 注册滞后时在 gate poll 内惰性解析，不再 ~38s 立即 root_not_resolved）；② root_k pending 时抑制 idle 误判（busy 不可知则不累计 idle）。
- 仍用 `w16_v2_prompt.py` 完好 v2 prompt（R17_V2=1），未触碰 stub 的 5 个 prompt。

## 4. 物理剩余 / 性能迭代
- 本轮 n_valid=0 → `D_total`/`<300ms`/物理剩余 **UNDECIDABLE**（不把历史当本轮）。
- 历史 A3 参考（仅标注）：C2 D_total 638–757ms（A_main 111.6–378.6 / B_render 378.4–526.8 / D_commit 106–148 / D_DOM 20–29）；相对 300ms 物理剩余 ~338–457ms，B_render 主导。
- 性能迭代本轮**未启动**（无有效样本，先决门未达）。

## 5. 合规 / 清场
- F40 适配器唯一入口；case≤112（<120）/ whole 285（<300）/ step 30 / stall 30；HB-1 旧样本未采；invalid 不计；不同号（r3v2/r3v2b/r3v2c/r3v2d）；clean 单臂；无伪造。
- 清场：`run_r17 --stop` 精确 PID 树（非按名/端口）；本实例 5250/9410/23410/8788/23349 全 FREE；record-only 8770=[23188]/23336=[10508]/8779=[11108] unchanged；dev-59 5232=[5160]/9392=23392=[22648] unchanged；residue=[]；cleanup=PASS；清理后 avail 14051MB。
- 未改：start_dev.py / launch_dev70_r17.py / public / 桥 / 核 / cherry / modules。

## 6. 交付 / task_id
- `test_reports/r17_rerun3/{RESOURCE_GATE_FIX.md, RESUME_REPORT.md, evidence/redfirst_avail_gate.json, evidence/bringup.json, logs/**, measure/**}`；R17 REPORT/GATE 已更新。
- **task_id = null**：single live-device closure（活 CDP/栈 PID 交新子代理脆弱；本轮阻塞为产品 R-PANEL，非并行度）。

## 7. 残差
1. R-PANEL/注册延迟：DOM max 9 节点 / label 0 / agents.db 根映射在 102s 窗内不可见 → R17 门不可达（产品侧缺陷，需人类裁决是否修 renderer/registration 或调整 gate 口径；本轮不擅自改产品）。
2. n≥21 / C0-C2 pair / <300ms / D_total 仍 UNDECIDABLE。
3. W16 `stop_pilot` 5 prompt stub 未恢复（改用 w16_v2_prompt 完好路径）；若要 longwindow 原版仍需人类授权的忠实恢复。
4. 资源门修复已生效；若续跑 offset-77 需重跑 `--provision`+`--start`（栈已清理）。
