# P0 三红修复结果（A-C02 / B-REC-01 / B-HOM-01）

- 日期：2026-11-16
- 性质：产品修复 + 通道 A + 独立核验；**不判产品 PASS/FAIL、不宣称闭合**。
- 变更档：`.trae/documents/20261116_模块14_P0三红修复.md`
- 证据：`impl/wp08/p0/{leaf1,leaf2,probe,verify}/**`

## 1. 修复与实测

| 案 | 修复（file:line） | 实测（通道 A / 独立） |
|---|---|---|
| **A-C02** | `cui/lock.py::_acquire_once` 失败分支落 `self._result`（in-process `lock_held_in_process`；file-held `lock_held`/`takeover_race_lost`，带 holder） | 第二写者 `lock_status()["result"].reason=lock_held_in_process`（跨进程 `lock_held` + 子 pid），holder_pid/instance 可读；`CUI-E-216` 仍拒；释放后可写；1e4 观测 10000 |
| **B-REC-01** | `cui/core/runtime.py::reconcile_walk` 扩展 `round_wall_s/cursor_path/resume`；新增 `budget_exhausted/coverage/undecided_ranges/paused/resume_from/cursor/cursor_fsynced` | 1e4：耗尽 `files=2561/4353`、`BUDGET_EXHAUSTED/partial/paused=True`、`undecided_ranges` 非空、cursor `cui.reconcile.cursor/1` 落盘 `cursor_fsynced=True`、`resume_from==last_key`、续跑不重头（2561+7439 / 4353+5647=10000）；完成 `completed/complete`；preempt `preempted/partial` |
| **B-HOM-01** | `cui/compat.py::TrackARuntime.closure_preflight`（pending→REJECTED；homura degraded/stopped/unknown→PENDING_ARBITRATION；否则 ALLOWED）；布尔字面 `closure_relevant` | pending（`closure_relevant=null`）→ `REJECTED/pending_candidates/pending_count=1`；degraded → `PENDING_ARBITRATION/homura_not_fresh`；fresh → `ALLOWED/closure_relevant=False`；`compat.py` P0 正则命中 True；`.anchors` 零写、pending records 不变 |

## 2. 红先证 / 独立核验 / F40

- **红先证**：A-C02 `result is None`、B-REC-01「耗尽后 complete」「无 budget_exhausted」「续跑重头」、B-HOM-01「pending 时 allowed=True」均抛 `AssertionError`；GREEN 通过。
- **独立核验**：三案独立数字与探针一致（A-C02 reason/holder；B-REC 4353+5647=10000；B-HOM 三态）；代码事实语义一致；产品哈希 `UNDECIDABLE`（实现叶未发布 sha256 基线，mtime 一致）。
- **F40**：通道 A `PASS 1`（含三案；total 1.051s）；独立 `PASS 5`（total 5.951s）；`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`；`orphans=[]`。

## 3. P0 重跑状态（诚实）

| 案 | 能否重跑翻绿 | 说明 |
|---|---|---|
| **A-C02** | **预期可以**（场景 owner 重跑） | P0 探针真实观测 `lock_status().result`；修复后 reason/holder 可读。 |
| **B-HOM-01** | **扫描子项可翻绿**；动态闭合由 GL-C 探针覆盖 | P0 仅**静态扫描** `closure_preflight`/`closure_relevant` 布尔；可能「扫描绿」但未动态调用。 |
| **B-REC-01** | **不能（需先更新 P0 探针）** | `probe_b_hom_rec_ret_scn.py` 对该子项**硬编码 `False`**（scenarios/** 不在本批写面）；产品面已由 GL-C 探针证明。 |

## 4. 残差 / 不承诺

| ID | 项 | 说明 |
|---|---|---|
| P0-HOM-WIRING | ~~`closure_preflight` 未接入 runtime 内部闭合路径~~ **已接线（2026-11-16）** | `runtime.checkpoint()` 首行 `closure_gate()`（通用 policy）+ `compat.py::_closure_policy`（host）；`CUI-E-403` + `details.state` 可观测；见 `B_HOM_01_WIRING.md`。core 词元 0 命中、f38 103/37。 |
| P0-REC-PROBE | P0 B-REC-01 子项硬编码 `False` | 需场景 owner 更新探针后重跑。 |
| P0-HOM-SCAN | P0 B-HOM-01 仅静态扫描 | 可「假绿」；动态拒绝由 GL-C 探针覆盖。 |
| P0-REC-TREE | tree fallback 源 key 无序时续跑可能漏计 | 本轮 sqlite 有序源不受影响。 |
| P0-WIN-FSYNC | Windows 目录 fsync `PermissionError` 降级为文件级 fsync | `cursor_fsynced` 仅文件级。 |
| SCALE | 未跑 1e6/dev/live | 1e4。 |

## 5. 叶 task_id（逐字）

| 叶 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| Leaf-1 A-C02+B-HOM-01 | general | `ses_e1c9ef904ffeTdJT0U8669yKqG` | 已完成 |
| Leaf-2 B-REC-01 | general | `ses_e1c9ec454ffeOUMcv8EhSh1H53` | 已完成 |
| Leaf-3 通道 A | general | `ses_e1c93fb7cffeqbxBfGvBJOHmxC` | 已完成（F40 PASS） |
| Leaf-4 独立核验 | general | `ses_e1c93d59fffeG2I47AnJA8BkyY` | 已完成（数字一致） |
