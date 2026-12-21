# F34-TAIL · 重尾/reload/repeat 测量 + 器械 anchor0 修复（append-only）

> **身份**：F34-TAIL 测量叶｜2026-11-08｜dev-47（offset 47：vite 5220 / cdp 9380 / api 23380；共享核 4096 / 共享桥 8770 / 人类 Cherry 23333 只读 attach）。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（f34，全文主体）+ `note.md`；`ledger/{n13_fix_brief,w5l5c_live_brief,w5l5b_si_brief,w3i_measurement_design}.md`；`test_reports/f34/w3i/**`（collector `probe_w3i_measure_c.py` / judge / n13fix 证据 / 重尾 timeline）；`test_reports/_harness/README.md`（F40）；`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md` T3-5/N6/N13 段。读取时间 2026-11-08。
> **写面**：本文件 + `test_reports/f34/w3i/f34tail/**`（fixed collector + launch/preflight/cleanup/aggregate + F40 证据）+ f34 `{ledger,tasks,note,checklist}.md` append。**未改** public / current-note / DECISION_SHEET / 共享核 / 共享桥 / 人类 Cherry；**未改跨进程时序语义**（无 s0601）。
> **性质**：器械修复 + live 测量。**不宣称 T3-5 闭合、不把 OBSERVABLE/UNDECIDABLE 写成 PASS、不批 2G/预终止。**

---

## 〇、首屏结论（诚实）

1. **器械 anchor0 根因已定位（只读）**：W5-L5c 重尾 4/4 UNDECIDABLE 是**探针器械缺陷 ×2**，不是产品渲染缺陷：
   - **(A) reload 后未重建 DOM 锚点**：`Page.reload` 销毁 renderer（旧 observer `present:false`）；旧代码重挂后只 `ensure_agents/madoka/panel` 后**立即**装 observer、固定等 14s，**未等待 cluster tree 重新填充目标节点**，旧证据 `read_post_reload.hits=0 / mut=2`。故 `t_ui` 缺失 → UNDECIDABLE。
   - **(B) 共享根污染导致选错子会话**：`newbusy` 在复用/污染的 root 上会选到**历史遗留 busy 子会话**（旧证据 child 为 e482/e483 旧基、tree_wait 含大量历史 kids），其终止记录不在当前 root 的 task part 内 ⇒ `read_t_record` 返回 `no_terminal_record_in_parent`（repeat 的 `t_record=null`）。
2. **器械修复（不改 oracle/judge 语义）**：
   - 新建**全新 root 会话**再绑定（`bind_active_root(force_new=True)`；创建新 chat + 取新 depth-0）；
   - 子会话选择改为 **fresh**（`/session` 按 `parentID==root & updated>=injectSince` ∪ `/children` 未见过 busy），杜绝历史遗留；
   - reload 改为**先重建锚点再观测**：`readyState complete` → 重进 `#/agents` → eureka → open panel → 可选中重选 root → **有界 45s 轮询目标 `[data-cluster-node]` 命中**；命中后装 observer 等 flip；落 `reload_anchor.hits_seen/attempts`；仍 0 → 诚实 UNDECIDABLE（**不报产品红**）；
   - 记录定位增加只读 fallback：按**目标真实 parent**（`session.parent_id`）再按 `frameId` 有界扫描 `part` 表（`read_t_record_anywhere`）。
3. **红先证**：`red_first()` 两跑制 **10/10 all_ok=true**（新增 anchor 判据 `GREEN_anchor_ok` / `RED_anchor0_not_ok` / `RED_anchor_not_tautological`；判据**能红能绿、非恒真**）。见 §三。
4. **live 结果（已取得）**：general **11/11 有效 OBSERVABLE**（D_total max 419.1ms，11/11<1s；D_proj max 756.7ms，0<300ms）；extreme **11/11 有效 OBSERVABLE**（D_total max 616.9ms，11/11<1s；D_proj p50 1127.4/max 1292.9，8/11≥1s，0<300ms）；repeat **4/4 有效 OBSERVABLE**（frame_stable 4/4）；reload **anchor 4/4 建立**、终态收敛不一致（1/3 ~12.6s DEFECT、2/3 >30s UNDECIDABLE）。详见 §五。
5. **T3-5 / <300ms / 预终止态**：**T3-5 未闭合（UNDECIDABLE 长尾）**；**<300ms 未达**（D_proj 0/26）；**预终止态 当前不可判定**。`<300ms` 触发设计分叉 → 已写 `ledger/second_decision_f34_t3_5.md` 并**停止该点**。详见 §六。

---

## 一、anchor0 只读定位（证据链）

| 面 | 旧证据（W5-L5c） | 判读 |
|---|---|---|
| reload h1r2 | 终止后 `Page.reload`；`read:{present:false}`；`reload_ready=true`；`reload_observer.hits=0`；`read_post_reload:{hits:0,mut:2,flip:null}` | 重挂 observer 时目标节点未渲染；固定 14s 未等到；`mut:2` ≈ 树未填充 |
| reload h2 | 同上（`hits=0,mut=2`）；`t_record=null(no_terminal_record_in_parent)` | 同上 + 记录定位同时失败 |
| repeat r1 | UI flip=`cancelled/term=true/rec=trm_d8a578ac…`（**UI 锚点已建立**）；但 `t_record=null`、`terminal_record_frames=0` | 锚点非问题；问题是**选错子会话**（历史遗留）→ record 不在 root part |
| 共性 | child 均为 e482/e483 旧基；tree_wait 列出大量历史 kids | 复用/污染 root 的 child 选择不稳 |

结论：`anchor0` = **器械时序（reload 后未等树重渲染）** + **器械选择（污染 root 选错子会话）**；与 `n13fix` 已修的两条**产品投影缺陷**（帧→事实桥接 / 终态优先门）无关。

---

## 二、器械修复（文件与语义）

| 件 | 路径 | 变更（仅器械） |
|---|---|---|
| fixed collector | `test_reports/f34/w3i/f34tail/probe_f34tail.py` | `bind_active_root(force_new=True)`（新 chat + 新 depth-0）；`fresh_children_of`（time-fresh ∪ children-unseen）；`_finish_reload` / `_reload_rebind_and_anchor`（先锚点后观测，45s 有界 + heartbeat）；`read_t_record_anywhere`（真实 parent + frameId 有界扫描）；`anchor_ok` + red-first |
| common | `test_reports/f34/w3i/f34tail/f34tail_common.py` | offset 47 常量（5220/9380/23380；dev-47 库存） |
| launch/preflight/cleanup/aggregate | 同目录 | offset 47 / dev-47 适配 |

**不变量**：`judge()` oracle 与阈值（PASS<300ms / OBSERVABLE 300ms–1s / DEFECT≥1s）**逐字未改**；`D_abort/D_record/D_proj/D_total` 定义未改；不改 `terminalProjection.confirmedAt` 跨进程落戳语义。

---

## 三、红先证（两跑制，离线）

```
python -c "import sys,json; sys.path.insert(0,'test_reports/f34/w3i/f34tail'); import probe_f34tail as P; print(json.dumps(P.red_first(),indent=1))"
```
结果：`all_ok=true`，10/10（`GREEN_total_170_pass`、`RED_total_1500_defect`、`RED_total_500_observable`、`RED_anchor0_undecidable`、`RED_no_kernel_undecidable`、`RED_clock_skew_undecidable`、`RED_not_tautological`、`GREEN_anchor_ok`、`RED_anchor0_not_ok`、`RED_anchor_not_tautological`）。

---

## 四、live 执行记录（F40 唯一入口）

- **实例**：dev-47（offset 47；vite 5220 / cdp 9380 / api 23380），launcher_pid **33284**，electron 18092 / vite node 36524；共享核 4096(29888) / 桥 8770(24132) / 人类 Cherry 23333(16492) **只读 attach**。
- **F40 preflight**：PASS（3.668s；madoka `eureka/idle`、nodeCount=1、panelOpen、textarea、owners 三源一致、free 13814MB、RSS 386MB）。
- **样本（全部经 F40；case≤120s / whole 300s `--approved-overrun --approval-ref F34-TAIL-dev47` / stall 30s）**：
  - general：`general_t1`(3) + `general_t2`(4) + `general_t3`(4) = **11 有效**。
  - extreme：`extreme_t1`(3) + `extreme_t2`(4) + `extreme_t3`(4) = **11 有效**。
  - reload：`reload_t1`(pre-record 诊断) + `reload_a1/a2/a3`（anchor 修复后）；anchor 建立 4/4。
  - repeat：`repeat_a1`（**record-first 修复前**：2 UNDECIDABLE `no_terminal_record`，器械缺陷）→ `repeat_a2`(2)+`repeat_a3`(2) **4 有效**。
- **稳定性**：全程 **0 次 `Renderer process crashed`**；仅 09:53:50 启动瞬间 6 行 `Timeout waiting for Redux store`（冷启，非测量期）。avail 最低 ~13013MB（未触 6144）；app 主进程 RSS 386MB（<1024）。
- **F40 证据**：`test_reports/f34/w3i/f34tail/{general_t1,general_t2,general_t3,extreme_t1,extreme_t2,extreme_t3,reload_a1,reload_a2,reload_a3,repeat_a2,repeat_a3}_f40/**`（每案九件）。

---

## 五、分段分位数与达标计数（ms；`summary.json` 复算）

### 5.1 general（n=11 有效，11/11 OBSERVABLE）

| 指标 | n | min | p50 | p95 | p99 | max | <300ms | <1s |
|---|---|---|---|---|---|---|---|---|
| D_record | 11 | −374 | −322.0 | −298.5 | −296.5 | −296 | 11（负值） | 11 |
| **D_proj** | 11 | 578.2 | **690.7** | 748.9 | 755.1 | 756.7 | **0** | **11/11** |
| **D_total** | 11 | 282.2 | **345.7** | 415.3 | 418.3 | **419.1** | **2** | **11/11** |
| D_abort* | 11 | 1090.3 | 1192.6 | 1657.2 | 1695.6 | 1705.2 | — | — |

### 5.2 extreme（n=11 有效，11/11 OBSERVABLE）

| 指标 | n | min | p50 | p95 | p99 | max | <300ms | <1s |
|---|---|---|---|---|---|---|---|---|
| D_record | 11 | −702 | −635.0 | −469.0 | −373.0 | −349 | 11（负值） | 11 |
| **D_proj** | 11 | 849.2 | **1127.4** | 1273.8 | 1289.1 | **1292.9** | **0** | **3/11** |
| **D_total** | 11 | 153.2 | **502.4** | 585.8 | 610.7 | **616.9** | **1** | **11/11** |
| D_abort* | 11 | 1557.1 | 2049.7 | 2491.6 | 2550.2 | 2564.9 | — | — |

### 5.3 heavy_tail_reload（最终代码 3 attempts：a1/a2/a3）

- **anchor0 修复成立**：`anchor_established=true` **3/3**（`hits_seen=[0,1]`、attempts=2）；pre-record 诊断 `reload_t1` 亦 anchor 成立（合计 4/4）。**旧 4/4 UNDECIDABLE(anchor0) 已消**。
- **post-reload 终态收敛不一致**：flip 观测 **1/3**（`reload_a2`：D_proj **12611.3ms**、D_total 11927.3ms、**DEFECT**）；**2/3 在 30s 窗口内无 flip**（`reload_a1/a3`）⇒ `t_ui` 缺失 → **UNDECIDABLE(ui)**（非产品红/绿；如实）。
  - 归因（不裁）：reload 后 `terminalFacts` 不跨 reload 持久化，节点先以 running 重渲染，子树快照刷新有时 ~12s 收敛、有时 >30s 不收敛（属 f27/模块12/f39 投影恢复面，非 f34 guard）。

### 5.4 heavy_tail_repeat（最终代码 repeat_a2+a3，n=4 有效，4/4 OBSERVABLE）

| 指标 | n | min | p50 | p95 | p99 | max | <300ms | <1s |
|---|---|---|---|---|---|---|---|---|
| D_record | 4 | −407 | −354.5 | −338.9 | −337.4 | −337 | 4（负值） | 4 |
| **D_proj** | 4 | 678 | 863.9 | 1120.5 | 1137.2 | 1141.4 | **0** | 2/4 |
| **D_total** | 4 | 319 | 491.9 | 761.9 | 785.5 | 791.4 | **0** | **4/4** |
| D_abort* | 4 | 1729.4 | 1956.8 | 2304.8 | 2352.2 | 2364.1 | — | — |

- **幂等性观测**：record-first 定序后重复原语 abort（code 200×2）**未改变 `frameId`**：`frame_stable=true` **4/4**（`record_after_repeat`）。

### 5.5 达标计数汇总（有效样本）

| 指标 | <1s | <300ms |
|---|---|---|
| **D_total**（general+extreme+repeat=26） | **26/26** | **3/26**（2 general + 1 extreme） |
| **D_proj**（26） | 16/26（general 11 + extreme 3 + repeat 2） | **0/26** |

\* `D_abort` 仅归因，不单独判红；`D_record` 恒负（record 早于核 `message.completed`）⇒ 记录链不慢，主导滞后段为 `record→UI`。

---

## 六、三值、残余、设计分叉

### 6.1 三值（不宣称闭合）

| 项 | 三值 | 依据 |
|---|---|---|
| **T3-5** | **未闭合（UNDECIDABLE 长尾）** | 一般/极端样本充足，但 reload 长尾（1/3 DEFECT ~12.6s、2/3 >30s 无 flip）+ <300ms 设计分叉未裁 |
| **重尾（reload/repeat）** | **部分测量：anchor0 已修复；reload 恢复不一致；repeat 4/4 有效幂等** | §5.3/§5.4；不报产品红/绿 |
| **`<300ms`** | **未达** | D_proj 0/26；D_total 3/26 |
| **预终止态** | **当前不可判定（未评估；不擅自引入）** | 关联 SD-f34-idempotency 选项 C |
| **设计分叉** | **触发（已写二次裁决草案并停止该点）** | `ledger/second_decision_f34_t3_5.md` |

### 6.2 残余（显式）

| # | 残余 | 性质 |
|---|---|---|
| R-T1 | D_proj extreme p50 1127.4 / max 1292.9（8/11 ≥1s），0/26 <300ms | 跨进程结构下限（`confirmedAt` 早于帧可消费 ~0.3s+）→ 需二次裁决（B） |
| R-T2 | reload post-reload 终态收敛 2/3 >30s 无 flip、1/3 ~12.6s | 投影恢复面（f27/模块12/f39）；非 f34 guard；不改判据凑绿 |
| R-T3 | `<300ms` 口径未裁（D_total vs D_proj） | 二次裁决 A+D / B / C |
| R-T4 | 器械迭代：reload_a1 早期 early-return（status None）、reload_t1 无 pre-record、repeat_a1 record-first 修复前 2 UNDECIDABLE | 器械中间态，非产品红/绿 |
| R-T5 | **T3-5 / 2G / 预终止态** | 未宣称；UNDECIDABLE / 未评估 |

### 6.3 改善 / 未改善

- **改善（本叶）**：重尾 `anchor0` 由 4/4 UNDECIDABLE → **anchor 建立 4/4**；repeat 由 2/2 UNDECIDABLE(no_terminal_record) → **4/4 有效幂等**（`frame_stable` 4/4）。
- **未改善（承接 N13-FIX）**：extreme `D_proj` 仍 ~0.85–1.29s（与 N13-FIX ≈1.27s 同量级），`<300ms` 未达；原因是结构性跨进程时序下限，非渲染层可再压。

### 6.4 设计与产品回喂

- **`<300ms` 若为硬指标**：必须改「`confirmedAt` 落戳 = 帧可被 renderer 消费时刻」的跨进程时序语义（s0601 + 人类裁决）→ 已写 `second_decision_f34_t3_5.md`，**停止该点，不自行裁**。
- **reload 恢复**：`terminalFacts` 不跨 reload 持久化导致恢复不一致 → 交 f27/模块12/f39（不作 f34 闭合门）。

### 6.5 资源 / 清理

- 资源：启动前 avail 15717MB；实测最低 ~13013MB；app 主进程 RSS 386MB；无资源断言触发。
- 清理：按自起 launcher **33284** PID `/T /F` 精确终止（含 electron 18092 / vite 36524 及子 PID）；实例三口 5220/9380/23380 FREE；共享核 4096(29888)/桥 8770(24132)/人类 Cherry 23333(16492) **owner 前后一致**；**未按名/端口模糊杀**；**未重启/停止/替换共享面**。
- OFFSET_REGISTRY：offset 47 领用 + 释放各一行。

### 6.6 证据路径

- 聚合：`test_reports/f34/w3i/f34tail/summary.json`。
- 明细：`test_reports/f34/w3i/f34tail/{general_t1..t3,extreme_t1..t3,reload_t1,reload_a1..a3,repeat_a1..a3}/timeline.json`。
- F40：`test_reports/f34/w3i/f34tail/*_f40/**`。
- 器械：`probe_f34tail.py` / `f34tail_common.py` / `launch_dev47.py` / `f34tail_preflight.py` / `cleanup_f34tail.py` / `aggregate_f34tail.py`。
- 二次裁决：`.trae/specs/f34-subagent-hang-guard/ledger/second_decision_f34_t3_5.md`。
