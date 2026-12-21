# R15.5f · RUN3 取证（A_clean · offset 66 · 末端锚定 profiler 归因跑）

> 角色：RUN3 **叶**（末端锚定 profiler 归因跑）。上游 = P2-instr 已把映射修为「末端锚 + 斜率 1」（`_harness/selftest_r155f_seg.json` `all_ok=true`，5/5 复算 1:1）。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`（均按序加载，逐节点召回）。**先布探针后判定**；**红归因锚三件套**；**探测候选不写成结论**。
> 边界：只写 `test_reports/r15_5f/**`；未改产品代码 / `public/` / `.trae/**` / `current-note.md` / `r15_5e/**`；未跑 E4b/IS；未动其它实例；未重启共享面。
> **本叶不自闭合**：只交测量、器械自检与候选；最终归因/修复由中层 + FIX 叶裁决。

---

## 0. 一句话状态

- **valid profiled = 5**：`c01 / c02 / c03 / c07 / c15`；**attempted = 13**；invalid = 8（原文 reason 见 §2）。
- **新映射自检通过**：`|selected_prof_ms − window_ms|` = −0.373 / −0.542 / +0.792 / +0.782 / +1.533 ms（**全部 ≤2ms**，`accounted≈window`，pct 99.8–100.7%）。`delta1_ms` 451–675ms（= profiler 真实起点早于 js0 的启动延迟，末端锚已吸收，不再拉伸）。
- **commit_like 部分恢复**：c02 `{reconcileChildren:1}`、c15 `{commitRoot:1}`（RUN2 全空）；c01/c03/c07 空。
- **commit 后第二段 render/commit 形态候选**：3/5 样本在 `window_seq`（t_rel>1ms）出现 `beginWork` / `reconcileChildrenArray` 命中（原文见 §4）——**数据/候选，非产品结论**。
- 只交数据与候选；**不产产品红/绿**。

---

## 1. 命令与实际执行（工作目录 `D:\eureka_agent`）

> 命令形态：`--probe-arg --r155f-seg=on` 在 argparse 下报错；本轮一律用等号形态 `--probe-arg=--r155f-seg=on`（RUN2 已实证）。以下为**等号形态**。

| # | 实际命令 | 结果 |
|---|---|---|
| 1 | `python test_reports\r15_5f\_harness\run_r155c.py --arm clean --provision` | `PROVISIONED`（8.0s；sessions 199→0；agents 1；junction verified；api cache port 23397→23399 ok） |
| 2 | `... --arm clean --start`（`Start-Process` 后台 + 轮询） | readiness **8/8 true**；ownership ok；preflight **PASS**（kernel 4.7s / bridge 20.2s / dev 52.6s / readiness 153.8s） |
| 3 | `... --arm clean --preflight-only` | `PREFLIGHT_OK`（avail 15921MB / verdict PASS） |
| 4 | `... --arm clean --cases 6 --case-start 1 --probe-arg=--r155f-seg=on --probe-arg=--r155f-prof=on`（detached） | c01/c02/c03 **valid**；c04 **STALL**；batch wall 287.6s → `batch_wall_reached idx=5`（ran 4） |
| 4b | `... --cases 3 --case-start 5 --probe-arg=--r155f-seg=on --probe-arg=--r155f-prof=on` | c05/c06 **UNDECIDABLE**；c07 **valid**（ran 3；217.6s） |
| 4c | `... --cases 3 --case-start 8 --probe-arg=--r155f-seg=on --probe-arg=--r155f-prof=on` | c08 **TIMEOUT**；c09 **UNDECIDABLE**；c10 **null**（ran 3；178.2s） |
| 4d | `... --cases 3 --case-start 13 --probe-arg=--r155f-seg=on --probe-arg=--r155f-prof=on` | c13/c14 **UNDECIDABLE**；c15 **valid**（ran 3；219.0s；累计 5 valid profiled） |
| 5 | `... --arm clean --aggregate` | runner 原生：valid 6 / attempted 14（含 RUN2 遗留 c12 seg-only）；D_DOM p50 215.8 / p95 264.05（**runner 原生，非本叶结论**） |
| 6 | `... --arm clean --stop` + `kernel_launcher_r155c.py --arm clean --stop` | **cleanup verdict PASS**；五口全 free；共享 owner 不变；residue=[] |

> **未做同号 retry**：RUN3 只用 c01–c10、c13–c15；c04/c05/c06/c08/c09/c10/c13/c14 失败后不重跑同号，续跑只用未跑过编号。RUN2 旧验（c01–c12）已备份至 `analysis/run2_cases_backup/`（保 lineage，不删除）。

### 1.1 探针的最小增量改动（仅 `r15_5f/_harness/**`）

RUN2 未持久化原始 profile（聚合只用 top-25，尾部缺失）。为满足本轮「持久化原始 profile 供独立复算」：

- `probe_r155c.py` 在 `Profiler.stop` 后把**原始 profile** 暂存于样本 `r155f_prof_raw`，并在 `amain()` 写盘时**移出** timeline，落到 `out/cNN/r155f_prof_raw.json`（含 `nodes/samples/timeDeltas/startTime/endTime` 原样；timeline 保持精简）。
- 改动后**重跑器械自测**：`selftest_r155f_seg.py` → `all_ok=true`（5 RED + 3 GREEN；`static_ok=true`；`py_compile` 全绿）。见 `_harness/selftest_r155f_seg.json`；原 P2 输出已留档 `analysis/p2_selftest_r155f_seg.orig.json`。

---

## 2. attempted / valid / invalid（原文 reason）

| case | runner valid | status | sample_reason（原文） | f40 |
|---|---|---|---|---|
| c01 | **true** | OK | — | PASS |
| c02 | **true** | OK | — | PASS |
| c03 | **true** | OK | — | PASS |
| c04 | false | OK | （无 sample 级 reason） | **STALL `stall_no_heartbeat:30.0s`** |
| c05 | false | UNDECIDABLE | `ui_anchor_zero_no_render_defect_claim` | PASS `completed_exit_0` |
| c06 | false | UNDECIDABLE | `route_mismatch:None!=chunk` | PASS `completed_exit_0` |
| c07 | **true** | OK | — | PASS |
| c08 | false | TIMEOUT | `sample_wall_55.0s` | PASS `completed_exit_0` |
| c09 | false | UNDECIDABLE | `ui_anchor_zero_no_render_defect_claim` | PASS `completed_exit_0` |
| c10 | false | null | （无 sample 产出） | PASS；probe `BLOCKED kernel_face_mismatch:prokaryon`（`session_http_code=0`，瞬态） |
| c13 | false | UNDECIDABLE | `route_mismatch:None!=chunk` | PASS `completed_exit_0` |
| c14 | false | UNDECIDABLE | `ui_anchor_zero_no_render_defect_claim` | PASS `completed_exit_0` |
| c15 | **true** | OK | — | PASS |

- **attempted = 13；valid profiled = 5；invalid = 8**（全部为 UI/器械侧失败，不计入 valid；未重跑同号）。
- 失败族：`ui_anchor_zero`(c05/c09/c14)、`route_mismatch`(c06/c13)、`sample_wall`(c08)、`stall_no_heartbeat`(c04)、`kernel_face_mismatch`(c10, 瞬态)。**均不作产品红/绿**。

---

## 3. 逐样本主表（五分量 + accounted/pct + span_check.delta1 + commit_like + mapping）

| case | D_total | A_main | B_render | D_commit | D_DOM | window_ms | accounted_ms | pct | span_prof_ms | span_js_ms | delta1_ms | accounted_gt_window | selected_prof_ms | selected−window | commit_like |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| c01 | 555.5 | 153.9 | 401.6 | 181.3 | 217.3 | 217.3 | 216.927 | 99.828 | 2277.326 | 1602.3 | **675.026** | False | 216.927 | **−0.373** | ∅ |
| c02 | 590.6 | 100.9 | 489.7 | 208.4 | 274.6 | 274.6 | 274.058 | 99.803 | 2107.389 | 1655.6 | **451.789** | False | 274.058 | **−0.542** | `reconcileChildren:1` |
| c03 | 514.7 | 114.3 | 400.4 | 181.8 | 214.3 | 214.3 | 215.092 | 100.370 | 1723.841 | 1129.2 | **594.641** | False | 215.092 | **+0.792** | ∅ |
| c07 | 673.7 | 301.8 | 371.9 | 161.6 | 206.3 | 206.3 | 207.082 | 100.379 | 1642.866 | 1161.3 | **481.566** | False | 207.082 | **+0.782** | ∅ |
| c15 | 505.8 | 115.5 | 390.3 | 151.7 | 232.4 | 232.4 | 233.933 | 100.660 | 1766.356 | 1161.3 | **605.056** | False | 233.933 | **+1.533** | `commitRoot:1` |

> `span_prof_ms / span_js_ms` 完整值见 `analysis/seg_run3.json → samples[*].prof_health.span_check`。
> `selected_prof_ms` = 从 **RAW timeDeltas** 独立复算（`page_ms = js1 + (cum − endTime)/1000`，选 `[t_commit,t_ui]`，累加所选 delta）；与 probe summary 的 `accounted_ms` 一致。**5/5 通过 `|selected−window| ≤ 2ms` 硬自检** ⇒ 新映射不再拉伸（RUN2 的 1.33–1.44× 已消除）。
> `D_DOM == window_ms`（±0）逐样本成立；本表 D_* 为绝对测量值，跨轮绝对水平**不作比较**（RUN1 §7.3 口径）。

---

## 4. window_seq 关键形态（原文段名 + t_rel_ms；**数据/候选，非结论**）

> `window_seq` 为 `[t_commit, t_ui]` 内按样本相邻同节点聚合的前 60 段（每段 `fn / t_rel_ms / dur_ms`）。完整前 30 段见 `analysis/seg_run3.md §4`；逐样本原样见 `cases/cNN/r155f_prof.json → prof.window_seq`。`fn` 取自 V8 `callFrame.functionName`（**不改写**）。

**前 10 段（每样本）**：

| case | 前 10 段（fn @ t_rel_ms） |
|---|---|
| c01 | `timeOf`@0.704, `uniqueAffectedRuns`@6.908, `exports.jsxDEV`@8.451, `insertBefore`@11.484, `(anonymous)`@15.635, `insertBefore`@17.169, `(anonymous)`@25.054, `insertBefore`@26.679, `(anonymous)`@59.936, `insertBefore`@61.835 |
| c02 | `exports.createElement`@1.010, `exports.createElement`@2.588, `updateSimpleMemoComponent`@4.112, `beginWork`@5.634, `exports.jsxDEV`@7.170, `exports.useMemo`@10.255, `updateReducerImpl`@12.126, `_defineProperty`@13.286, `_objectSpread2`@14.819, `setAttribute`@16.377 |
| c03 | `get clientWidth`@0.526, `run`@2.125, `querySelectorAll`@3.957, `addObjectDiffToProperties`@5.549, `run`@7.122, `addValueToProperties`@8.751, `react_stack_bottom_frame`@10.324, `addObjectDiffToProperties`@11.846, `__webpack_modules__.3706.store.inspectSource`@13.362, `measure`@15.186 |
| c07 | `get clientWidth`@0.141, `clusterSubtreeActivity`@1.691, `measure`@3.086, `run`@4.671, `addObjectDiffToProperties`@6.243, `(anonymous)`@7.328, `logComponentRender`@8.896, `run`@10.622, `(anonymous)`@12.306, `(anonymous)`@13.821 |
| c15 | `get`@0.592, `logComponentRender`@1.863, `addObjectDiffToProperties`@3.369, `run`@4.664, `run`@6.218, `getComponentNameFromFiber`@7.790, `measure`@8.978, `takeNewKey`@10.562, `updateWorkInProgressHook`@12.128, `exports.jsxDEV`@13.660 |

**commit 后第二段 render/commit 形态候选（`t_rel_ms > 1ms`，命中 `SECOND_RT_HINTS`）**：

| case | 命中段（fn @ t_rel_ms, dur_ms, url:line） |
|---|---|
| c01 | **∅**（前 60 段内未见 SECOND_RT_HINTS 命中） |
| c02 | `beginWork`@5.634 (1.536ms, client-SAcpObOO.js:6083)；`beginWork`@27.712 (1.090ms, :6083) |
| c03 | `beginWork`@77.226 (1.605ms, client-SAcpObOO.js:6083) |
| c07 | `beginWork`@46.569 (1.582ms, client-SAcpObOO.js:6083)；`reconcileChildrenArray`@59.640 (1.529ms, client-SAcpObOO.js:3722) |
| c15 | **∅** |

> **判读约束（popper-sword 红线）**：profiler 是**采样 self-time**，`window_seq` 只保留前 60 段聚合。上述命中是**候选**（「commit 后窗口内出现 render/commit 命名帧」），**不能据此断言存在离散的第二次 commit**；判定需 seq/trace 或更强因果证据（本轮不做）。`commit_like` 仅 2/5 命中（采样式计数，非穷尽）。

---

## 5. 三桶（commit 后 0–10 / 10–100 / 100ms+；样本量占比，纯数据）

| bucket | samples_with_bucket / 5 | fraction | window_seq 段数（前 60 段内） |
|---|---:|---:|---:|
| 0–10ms | 5 / 5 | 1.000 | 28 |
| 10–100ms | 5 / 5 | 1.000 | 229 |
| 100ms+ | 2 / 5 | 0.400 | 31 |

> 100ms+ 命中的 2 个样本 = c01、c15（各含超 100ms 的长段，如 c01 `insertBefore`@26.679 dur≈33.257ms 等，见 `seg_run3.md`）。**段数受 60 段上限截断**，仅作形态参考。

---

## 6. 跨样本 fn 聚合 top 15（按 `fn|url|line`；self_ms 和 / 样本数 / 占 valid accounted）

> 汇总口径：5 个 valid 样本 `fn_totals`（每样本全窗 self_ms），按 `fn|url|line` 合并；`pct = self_ms_sum / Σ(valid accounted_ms=1147.092)`。`url` 为 vite 提供，`(program)/(idle)` 等为原生/V8 伪帧。

| # | fn | url:line | url_class | self_ms | pct(%) | 样本数 |
|---:|---|---|---|---:|---:|---:|
| 1 | `exports.createElement` | `…/deps/react-Cvv_LmGR.js…`:591 | node_modules_react | 173.946 | 15.164 | 5 |
| 2 | `exports.jsxDEV` | `…/deps/react_jsx-dev-runtime.js…`:191 | node_modules_react | 148.619 | 12.956 | 5 |
| 3 | `insertBefore` | ``:（native，无 url） | native_or_anonymous | 126.897 | 11.062 | 1 |
| 4 | `getBoundingClientRect` | （native） | native_or_anonymous | 59.861 | 5.219 | 5 |
| 5 | `run` | （native/调度） | native_or_anonymous | 52.945 | 4.616 | 5 |
| 6 | `(anonymous)` | （无 url） | native_or_anonymous | 47.854 | 4.172 | 4 |
| 7 | `(program)` | — | native_or_anonymous | 28.422 | 2.478 | 4 |
| 8 | `(garbage collector)` | — | native_or_anonymous | 22.556 | 1.966 | 2 |
| 9 | `findStyles` | `…/deps/dynamicCSS-…js…`:34 | node_modules_other | 21.398 | 1.865 | 4 |
| 10 | `createTask` | （native） | native_or_anonymous | 16.644 | 1.451 | 3 |
| 11 | `measure` | （native） | native_or_anonymous | 16.437 | 1.433 | 4 |
| 12 | `runWithFiberInDEV` | `…/deps/client-SAcpObOO.js…`:849 | node_modules_react | 15.137 | 1.320 | 4 |
| 13 | `addObjectDiffToProperties` | `…/deps/client-SAcpObOO.js…`:2411 | node_modules_react | 14.606 | 1.273 | 4 |
| 14 | `ReactElement` | `…/deps/react_jsx-dev-runtime.js…`:104 | node_modules_react | 14.393 | 1.255 | 3 |
| 15 | `logComponentRender` | `…/deps/client-SAcpObOO.js…`:2463 | node_modules_react | 10.988 | 0.958 | 4 |

> **数据，不是「哪段承重」的结论**。`insertBefore` self_ms 126.9ms 全部来自 **单一** 样本（c01，`window_seq` 可见多处 `insertBefore`，max 单段 33.257ms）；跨样本不稳定，属候选。完整 top-200 与 `fn_totals`（含 `n_samples`）见 `analysis/seg_run3.json → samples[*]` 与 `cases/cNN/r155f_prof.json`。

---

## 7. 器械自检（逐条；不过 = UNDECIDABLE，不作产品红/绿）

### 7.1 seg（5/5 PASS）

| case | seg.present | install.ok | wraps `setAttribute`+`removeAttribute` | errors 无 `MutationObserver` | counts.attrs>0 | wraps_n |
|---|---|---|---|---|---|---|
| c01 | ✅ | ✅ | ✅ | ✅ | 13 | 43 |
| c02 | ✅ | ✅ | ✅ | ✅ | 16 | 43 |
| c03 | ✅ | ✅ | ✅ | ✅ | 16 | 43 |
| c07 | ✅ | ✅ | ✅ | ✅ | 16 | 43 |
| c15 | ✅ | ✅ | ✅ | ✅ | 16 | 43 |

### 7.2 prof（5/5 PASS）+ **新映射硬自检**

| case | present==true | delta1_ms>0 | accounted_ms>0 | accounted_gt_window==false | fn_totals 非空 | window_seq 非空 | selected_prof_ms | window_ms | **\|dev\|≤2ms** |
|---|---|---|---|---|---|---|---|---:|---|
| c01 | ✅ | ✅ 675.026 | ✅ 216.927 | ✅ | ✅ | ✅ | 216.927 | 217.3 | ✅ 0.373 |
| c02 | ✅ | ✅ 451.789 | ✅ 274.058 | ✅ | ✅ | ✅ | 274.058 | 274.6 | ✅ 0.542 |
| c03 | ✅ | ✅ 594.641 | ✅ 215.092 | ✅ | ✅ | ✅ | 215.092 | 214.3 | ✅ 0.792 |
| c07 | ✅ | ✅ 481.566 | ✅ 207.082 | ✅ | ✅ | ✅ | 207.082 | 206.3 | ✅ 0.782 |
| c15 | ✅ | ✅ 605.056 | ✅ 233.933 | ✅ | ✅ | ✅ | 233.933 | 232.4 | ✅ 1.533 |

> **独立复算**：`selected_prof_ms` 由 `analysis/seg_run3.py → recompute_from_raw()` 从 **RAW profile** 重新映射并选样求和，**不读 probe summary**；与 `window_ms` 偏差全部 ≤1.533ms < 2ms ⇒ `prof_mapping_dev` **未触发**。器械自测（`selftest_r155f_seg.py`）同步 `all_ok=true`（含 `GREEN_end_anchor_same_payload_selects_200ms`）。

### 7.3 资源 / 清场 / 共享 owner

| 项 | 值 |
|---|---|
| spawn 前 avail | 12366–15921MB（硬门 6144；目标 8192） |
| valid 样本 avail_min | c01 14628.4 / c02 13223.7 / c03 12371.4 / c07 10922.1 / c15 10325.1（**全部 ≥6144**） |
| 适配器 RSS / 子进程 RSS 峰值 | ≤28.4MB / ≤72.6MB（`rss_limit=1024`） |
| 单案 wall | 69.0/69.6/69.2/76.8/69.6/76.8/68.4/102.1/69.7/3.5/69.6/78.1/68.8（**全部 ≤120s**） |
| 批 wall | A 287.6s / B 217.6s / C 178.2s / D 219.0s（A 略超 285s 软门：c04 于 t=211 已入循环、耗时 76.8s 才结束，循环仅在迭代边界检查；**runner 原生行为**，未触发单案超墙） |
| `--stop` verdict | **PASS**；`killed` 全按自起 PID 树 `taskkill /PID /T /F`；`residue=[]` |
| 实例口 free | 5239/9399/23399 free；scope 8776/23338 free；已清 |
| 核 stop | `verdict=PASS`；记录 PID 35372 已非 23338 owner → `skipped`（拒 stale kill）；port_free=true |
| **共享面 owner** | 8770=**35724**、23336=**9712**、23333=[]、4096=[]；`record_only_unchanged` 四项 **全 true**（前后逐项一致） |
| cleanup 后 avail | 12838 → 12758MB |

> 未触碰：共享核 4096 / 23336、桥 8770、Cherry 23333（上一轮已退出，本轮基线即空）、dev-58 等其它实例；未按进程名杀。

---

## 8. 「当前不可判定」/ 候选清单（不得概括为「正常」或「缺陷」）

1. **`commit 后第二段 render/commit` 是否真实存在**：`当前不可判定`（采样 self-time + 60 段上限；c02/c03/c07 有 `beginWork`/`reconcileChildrenArray` **候选命中**，c01/c15 无；需 seq/trace 因果证据）。
2. **`insertBefore` 126.9ms（c01）的承重性**：`当前不可判定`（单样本；跨样本不稳定；采样帧，不是调用栈）。
3. **`ui_anchor_zero` / `route_mismatch` 等 8 例 invalid 的根因**：`当前不可判定`（UI/器械侧；本叶未分离「UI 未渲染锚点 / 路由漂移 / fresh-child 超时」与产品行为；不作产品红/绿）。
4. **c10 `kernel_face_mismatch`**：`当前不可判定`（瞬态 `session_http_code=0`；同核前后样本若干 PASS）。
5. **跨轮绝对 D_* 水平**：`当前不可判定` / 不作比较（RUN1 §7.3 口径；本叶只给同批结构）。

### 候选观察锚（三件套；**非产品红**，供中层做红测时引用）

```yaml
candidate_anchor: post_commit_render_frames_in_window
  scope: 3/5 valid profiled (c02/c03/c07); c01/c15 未见
  probe_surface:
    - "cases/cNN/r155f_prof.json -> prof.window_seq (fn, t_rel_ms>1ms)"
    - "url:line = deps/client-SAcpObOO.js:6083 (beginWork) / :3722 (reconcileChildrenArray)"
  observed:
    - "c02: beginWork@5.634ms / beginWork@27.712ms"
    - "c03: beginWork@77.226ms"
    - "c07: beginWork@46.569ms / reconcileChildrenArray@59.640ms"
  attribution_argument:
    - "仅证明窗口内采样到 render/commit 命名帧；不能证明存在离散第二次 commit（采样统计 + 60 段上限）。"
  status: "候选（当前不可判定其为第几次 commit）"

candidate_anchor: mapping_fixed_end_anchor
  scope: 5/5 valid profiled
  red_attribution_anchor(non-product, instrument-side):
    defect_stack:
      - "probe_r155c.py prof_summary_of(): 末端锚 page_ms = js1 + (ts-endTime)/1000, slope 1"
    log_line:
      - "analysis/seg_run3.json samples[*].prof_health.mapping_dev_ms ∈ [-0.542,+1.533]"
    state_snapshot:
      - "accounted_ms≈window_ms (pct 99.8–100.7%); delta1_ms 451–675ms = 真实起点延迟，已吸收"
    attribution_argument:
      - "旧两点拉伸(1.33–1.44×)已消除；输出可独立复算。"
  status: "器械映射已修（非产品缺陷）"
```

---

## 9. 产物清单

| 路径 | 内容 |
|---|---|
| `arms/clean/**` | runner 原生产物（`provision.json` / `gate/*` / `out/cNN/timeline.json` / `out/cNN/r155f_prof_raw.json` / `cases/cNN/*` / `f40/cNN/**` 九件 / `raw` / `trace` / `aggregate.json` / `cleanup*.json` / `blocked.json`） |
| `arms/clean/cases/{c01,c02,c03,c07,c15}/r155f_prof.json` | 逐样本 profiler summary（`top(200)` / `fn_totals` / `window_seq` / `span_check` / `commit_like`） |
| `arms/clean/cases/{c01,c02,c03,c07,c15}/r155f_prof_raw.json` | **原始 `Profiler.stop` profile**（`nodes/samples/timeDeltas/startTime/endTime`，逐字节复制自 `out/`） |
| `arms/clean/cases/cNN/r155f_seg.json` | 逐样本 seg 原样（含 `window` / `t_commit` / `t_ui` / `counts` / `attrs` / `canvas` / `domops`） |
| `analysis/seg_run3.json` | 逐样本结构化数据 + 跨样本 fn 聚合 + 候选段 + mapping 复算 |
| `analysis/seg_run3.md` | 人读版（主表 / 自检 / top15 / window_seq 前 30 段 / 三桶 / canvas·domops·attr） |
| `analysis/seg_run3.py` | 可复算脚本（只读 `out/**`；末端锚 RAW 复算；不改 runner 语义） |
| `analysis/run2_cases_backup/**` | RUN2 旧验备份（保 lineage） |
| `run3_logs/*.log` | 各阶段 stdout（start / batchA–D） |
| `RUN3_EVIDENCE.md` | 本文件 |

---

## 10. 写边界自查（只写 `r15_5f/**`）

- 本叶全部主动写入均在 `test_reports/r15_5f/**`（`_harness/probe_r155c.py` 最小增量 + `selftest_r155f_seg.json` 重跑 + `arms/clean/**` + `analysis/**` + `run3_logs/**` + 本文件）。
- 未触碰：`public/**`、`cherry-studio-v1.9/**`、根 `AGENTS.md`、`current-note.md`、`r15_5e/**`、`.trae/**`；未跑 E4b/IS；未重启共享核/桥；未动其它实例；未按名杀进程。
- 窗口外观察（如实记录，**非本叶写入**）：`current-note.md` mtime 在 00:07 发生变化，但本叶**没有任何命令**写该文件（全流程写点仅 `r15_5f/**`）→ 归因外部并行支线/主线程；`modules/模块0_核适配层/data/b7/**` 的运行期日志由 `--start` 拉起的桥进程自身写入（非源码编辑，与 RUN1 同路径行为一致）。

