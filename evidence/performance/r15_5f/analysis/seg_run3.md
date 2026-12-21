# R15.5f · RUN3（A_clean, offset 66）— 末端锚定 profiler 归因（数据 + 候选，非结论）

> mapping = **end-anchor + slope 1**：`page_ms = js1 + (ts_us - endTime)/1000`（不拉伸）。
> 硬自检：`|selected_prof_ms − window_ms| ≤ 2ms`（selected 由 RAW timeDeltas 独立复算）。
> 只交数据与候选；不产产品红/绿。

## 0. 汇总

| attempted | valid profiled | valid ids |
|---:|---:|---|
| 13 | 5 | c01, c02, c03, c07, c15 |

invalid / 不可判定：

| case | verdict | status | reason | f40 |
|---|---|---|---|---|
| c04 | INVALID(runner:OK:None) | OK | None | STALL:stall_no_heartbeat:30.0s |
| c05 | INVALID(runner:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim) | UNDECIDABLE | ui_anchor_zero_no_render_defect_claim | PASS:completed_exit_0 |
| c06 | INVALID(runner:UNDECIDABLE:route_mismatch:None!=chunk) | UNDECIDABLE | route_mismatch:None!=chunk | PASS:completed_exit_0 |
| c08 | INVALID(runner:TIMEOUT:sample_wall_55.0s) | TIMEOUT | sample_wall_55.0s | PASS:completed_exit_0 |
| c09 | INVALID(runner:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim) | UNDECIDABLE | ui_anchor_zero_no_render_defect_claim | PASS:completed_exit_0 |
| c10 | INVALID(runner:None:None) | None | None | PASS:completed_exit_0 |
| c13 | INVALID(runner:UNDECIDABLE:route_mismatch:None!=chunk) | UNDECIDABLE | route_mismatch:None!=chunk | PASS:completed_exit_0 |
| c14 | INVALID(runner:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim) | UNDECIDABLE | ui_anchor_zero_no_render_defect_claim | PASS:completed_exit_0 |

## 1. 逐样本主表（五分量 + accounted/pct + span + commit_like + mapping）

> 仅列 **valid profiled**（5）；invalid 见 §0。注：c04 为 F40 STALL，`out/c04/timeline.json` 仍是 RUN2 旧件（未覆盖），故不作为 RUN3 prof 数据。

| case | valid | D_total | A_main | B_render | D_commit | D_DOM | window_ms | accounted_ms | pct | delta1_ms | acc_gt_win(false=ok) | selected_prof_ms | map_dev | commit_like |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| c01 | True | 555.5 | 153.9 | 401.6 | 181.3 | 217.3 | 217.3 | 216.927 | 99.828 | 675.026 | F | 216.927 | -0.373 | ∅ |
| c02 | True | 590.6 | 100.9 | 489.7 | 208.4 | 274.6 | 274.6 | 274.058 | 99.803 | 451.789 | F | 274.058 | -0.542 | reconcileChildren:1 |
| c03 | True | 514.7 | 114.3 | 400.4 | 181.8 | 214.3 | 214.3 | 215.092 | 100.37 | 594.641 | F | 215.092 | 0.792 | ∅ |
| c07 | True | 673.7 | 301.8 | 371.9 | 161.6 | 206.3 | 206.3 | 207.082 | 100.379 | 481.566 | F | 207.082 | 0.782 | ∅ |
| c15 | True | 505.8 | 115.5 | 390.3 | 151.7 | 232.4 | 232.4 | 233.933 | 100.66 | 605.056 | F | 233.933 | 1.533 | commitRoot:1 |

## 2. 器械自检逐样本

| case | seg_ok | prof_core_ok | map_ok(≤2ms) | selected−window | verdict |
|---|---|---|---|---:|---|
| c01 | True | True | True | -0.373 | VALID_PROFILED |
| c02 | True | True | True | -0.542 | VALID_PROFILED |
| c03 | True | True | True | 0.792 | VALID_PROFILED |
| c04 | True | False | None | — | INVALID(runner:OK:None) |
| c05 | False | False | None | — | INVALID(runner:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim) |
| c06 | True | True | True | 0.714 | INVALID(runner:UNDECIDABLE:route_mismatch:None!=chunk) |
| c07 | True | True | True | 0.782 | VALID_PROFILED |
| c08 | False | False | None | — | INVALID(runner:TIMEOUT:sample_wall_55.0s) |
| c09 | False | False | None | — | INVALID(runner:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim) |
| c10 | False | False | None | — | INVALID(runner:None:None) |
| c13 | True | True | True | 0.275 | INVALID(runner:UNDECIDABLE:route_mismatch:None!=chunk) |
| c14 | False | False | None | — | INVALID(runner:UNDECIDABLE:ui_anchor_zero_no_render_defect_claim) |
| c15 | True | True | True | 1.533 | VALID_PROFILED |

## 3. 跨样本 fn 聚合 top 15（按 fn|url|line; self_ms 和 / 样本数 / 占 valid accounted）

| # | fn | url:line | url_class | self_ms | pct(%) | samples |
|---:|---|---|---|---:|---:|---:|
| 1 | `exports.createElement` | http://127.0.0.1:5239/@fs/D:/eurek…eps/react-Cvv_LmGR.js?v=da3a581c:591 | node_modules_react | 173.946 | 15.164 | 5 |
| 2 | `exports.jsxDEV` | http://127.0.0.1:5239/@fs/D:/eurek…ct_jsx-dev-runtime.js?v=da3a581c:191 | node_modules_react | 148.619 | 12.956 | 5 |
| 3 | `insertBefore` | :-1 | native_or_anonymous | 126.897 | 11.062 | 1 |
| 4 | `getBoundingClientRect` | :-1 | native_or_anonymous | 59.861 | 5.219 | 5 |
| 5 | `run` | :-1 | native_or_anonymous | 52.945 | 4.616 | 5 |
| 6 | `(anonymous)` | :-1 | native_or_anonymous | 47.854 | 4.172 | 4 |
| 7 | `(program)` | :-1 | native_or_anonymous | 28.422 | 2.478 | 4 |
| 8 | `(garbage collector)` | :-1 | native_or_anonymous | 22.556 | 1.966 | 2 |
| 9 | `findStyles` | http://127.0.0.1:5239/@fs/D:/eurek…ynamicCSS-BMxkTU6p.js?v=da3a581c:34 | node_modules_other | 21.398 | 1.865 | 4 |
| 10 | `createTask` | :-1 | native_or_anonymous | 16.644 | 1.451 | 3 |
| 11 | `measure` | :-1 | native_or_anonymous | 16.437 | 1.433 | 4 |
| 12 | `runWithFiberInDEV` | http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:849 | node_modules_react | 15.137 | 1.32 | 4 |
| 13 | `addObjectDiffToProperties` | http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:2411 | node_modules_react | 14.606 | 1.273 | 4 |
| 14 | `ReactElement` | http://127.0.0.1:5239/@fs/D:/eurek…ct_jsx-dev-runtime.js?v=da3a581c:104 | node_modules_react | 14.393 | 1.255 | 3 |
| 15 | `logComponentRender` | http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:2463 | node_modules_react | 10.988 | 0.958 | 4 |

## 4. window_seq 前 30 段 + commit 后第二段 render/commit 候选（原文，不改写）

### c01 (window=217.3ms, D_DOM=217.3)

| # | fn | t_rel_ms | dur_ms |
|---:|---|---:|---:|
| 1 | `timeOf` | 0.704 | 6.204 |
| 2 | `uniqueAffectedRuns` | 6.908 | 1.543 |
| 3 | `exports.jsxDEV` | 8.451 | 3.033 |
| 4 | `insertBefore` | 11.484 | 4.151 |
| 5 | `(anonymous)` | 15.635 | 1.534 |
| 6 | `insertBefore` | 17.169 | 7.885 |
| 7 | `(anonymous)` | 25.054 | 1.625 |
| 8 | `insertBefore` | 26.679 | 33.257 |
| 9 | `(anonymous)` | 59.936 | 1.899 |
| 10 | `insertBefore` | 61.835 | 2.76 |
| 11 | `(anonymous)` | 64.595 | 1.538 |
| 12 | `insertBefore` | 66.133 | 4.579 |
| 13 | `insertBefore` | 70.712 | 4.673 |
| 14 | `insertBefore` | 75.385 | 9.319 |
| 15 | `(anonymous)` | 84.704 | 1.547 |
| 16 | `insertBefore` | 86.251 | 7.864 |
| 17 | `createElement` | 94.115 | 1.58 |
| 18 | `insertBefore` | 95.695 | 13.341 |
| 19 | `(anonymous)` | 109.036 | 1.605 |
| 20 | `insertBefore` | 110.641 | 4.518 |
| 21 | `validateProperties$2` | 115.159 | 1.537 |
| 22 | `bumpAttr` | 116.696 | 1.553 |
| 23 | `exports.createElement` | 118.249 | 1.547 |
| 24 | `insertBefore` | 119.796 | 10.758 |
| 25 | `getTaskName` | 130.554 | 1.583 |
| 26 | `insertBefore` | 132.137 | 4.654 |
| 27 | `setAttribute` | 136.791 | 1.559 |
| 28 | `insertBefore` | 138.35 | 10.791 |
| 29 | `createElement` | 149.141 | 1.659 |
| 30 | `completeWork` | 150.8 | 1.576 |

**commit 后第二段 render/commit 形态候选**：∅（window_seq 前 60 段内未见 SECOND_RT_HINTS 命中的 fn）

### c02 (window=274.6ms, D_DOM=274.6)

| # | fn | t_rel_ms | dur_ms |
|---:|---|---:|---:|
| 1 | `exports.createElement` | 1.01 | 1.578 |
| 2 | `exports.createElement` | 2.588 | 1.524 |
| 3 | `updateSimpleMemoComponent` | 4.112 | 1.522 |
| 4 | `beginWork` | 5.634 | 1.536 |
| 5 | `exports.jsxDEV` | 7.17 | 3.085 |
| 6 | `exports.useMemo` | 10.255 | 1.871 |
| 7 | `updateReducerImpl` | 12.126 | 1.16 |
| 8 | `_defineProperty` | 13.286 | 1.533 |
| 9 | `_objectSpread2` | 14.819 | 1.558 |
| 10 | `setAttribute` | 16.377 | 1.664 |
| 11 | `translate` | 18.041 | 1.456 |
| 12 | `SingleObserver` | 19.497 | 3.245 |
| 13 | `areHookInputsEqual` | 22.742 | 1.848 |
| 14 | `createTask` | 24.59 | 1.55 |
| 15 | `exports.createElement` | 26.14 | 1.572 |
| 16 | `beginWork` | 27.712 | 1.09 |
| 17 | `useCleanupRegister` | 28.802 | 1.536 |
| 18 | `exports.createElement` | 30.338 | 1.531 |
| 19 | `getOwnerDocumentFromRootContainer` | 31.869 | 1.552 |
| 20 | `exports.jsxDEV` | 33.421 | 1.535 |
| 21 | `formatLanguageCode` | 34.956 | 1.56 |
| 22 | `createElementNS` | 36.516 | 1.605 |
| 23 | `updateHookTypesDev` | 38.121 | 1.578 |
| 24 | `exports.createElement` | 39.699 | 1.536 |
| 25 | `exports.jsxDEV` | 41.235 | 1.954 |
| 26 | `(anonymous)` | 43.189 | 1.159 |
| 27 | `useSettings` | 44.348 | 1.533 |
| 28 | `exports.createElement` | 45.881 | 1.983 |
| 29 | `formatLanguageCode` | 47.864 | 1.075 |
| 30 | `(anonymous)` | 48.939 | 1.632 |

**commit 后第二段 render/commit 形态候选（t_rel_ms>1ms）**：
- `beginWork` @ t_rel=5.634ms dur=1.536ms (http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:6083)
- `beginWork` @ t_rel=27.712ms dur=1.09ms (http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:6083)

### c03 (window=214.3ms, D_DOM=214.3)

| # | fn | t_rel_ms | dur_ms |
|---:|---|---:|---:|
| 1 | `get clientWidth` | 0.526 | 1.599 |
| 2 | `run` | 2.125 | 1.832 |
| 3 | `querySelectorAll` | 3.957 | 1.592 |
| 4 | `addObjectDiffToProperties` | 5.549 | 1.573 |
| 5 | `run` | 7.122 | 1.629 |
| 6 | `addValueToProperties` | 8.751 | 1.573 |
| 7 | `react_stack_bottom_frame` | 10.324 | 1.522 |
| 8 | `addObjectDiffToProperties` | 11.846 | 1.516 |
| 9 | `__webpack_modules__.3706.store.inspectSource` | 13.362 | 1.824 |
| 10 | `measure` | 15.186 | 1.184 |
| 11 | `_defineProperty$2` | 16.37 | 1.701 |
| 12 | `getRootForUpdatedFiber` | 18.071 | 1.508 |
| 13 | `exports.jsxDEV` | 19.579 | 1.537 |
| 14 | `exports.jsxDEV` | 21.116 | 1.599 |
| 15 | `(anonymous)` | 22.715 | 1.586 |
| 16 | `exports.jsxDEV` | 24.301 | 1.536 |
| 17 | `run` | 25.837 | 1.531 |
| 18 | `exports.jsxDEV` | 27.368 | 1.52 |
| 19 | `react_stack_bottom_frame` | 28.888 | 1.612 |
| 20 | `(anonymous)` | 30.5 | 1.116 |
| 21 | `exports.createElement` | 31.616 | 2.612 |
| 22 | `exports.jsxDEV` | 34.228 | 1.565 |
| 23 | `exports.createElement` | 35.793 | 1.538 |
| 24 | `exports.jsxDEV` | 37.331 | 1.101 |
| 25 | `reconcileChildFibersImpl` | 38.432 | 1.547 |
| 26 | `exports.jsxDEV` | 39.979 | 1.552 |
| 27 | `ownKeys` | 41.531 | 1.642 |
| 28 | `formatLanguageCode` | 43.173 | 1.5 |
| 29 | `exports.jsxDEV` | 44.673 | 1.613 |
| 30 | `updateHookTypesDev` | 46.286 | 1.612 |

**commit 后第二段 render/commit 形态候选（t_rel_ms>1ms）**：
- `beginWork` @ t_rel=77.226ms dur=1.605ms (http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:6083)

### c07 (window=206.3ms, D_DOM=206.3)

| # | fn | t_rel_ms | dur_ms |
|---:|---|---:|---:|
| 1 | `get clientWidth` | 0.141 | 1.55 |
| 2 | `clusterSubtreeActivity` | 1.691 | 1.395 |
| 3 | `measure` | 3.086 | 1.585 |
| 4 | `run` | 4.671 | 1.572 |
| 5 | `addObjectDiffToProperties` | 6.243 | 1.085 |
| 6 | `(anonymous)` | 7.328 | 1.568 |
| 7 | `logComponentRender` | 8.896 | 1.726 |
| 8 | `run` | 10.622 | 1.684 |
| 9 | `(anonymous)` | 12.306 | 1.515 |
| 10 | `(anonymous)` | 13.821 | 1.544 |
| 11 | `each` | 15.365 | 1.505 |
| 12 | `(anonymous)` | 16.87 | 1.517 |
| 13 | `O$1` | 18.387 | 1.538 |
| 14 | `updatedAncestorInfoDev` | 19.925 | 1.498 |
| 15 | `BackgroundFx` | 21.423 | 1.524 |
| 16 | `exports.jsxDEV` | 22.947 | 1.557 |
| 17 | `exports.createElement` | 24.504 | 2.705 |
| 18 | `exports.jsxDEV` | 27.209 | 1.583 |
| 19 | `exports.createElement` | 28.792 | 1.549 |
| 20 | `getBoundingClientRect` | 30.341 | 1.157 |
| 21 | `exports.jsxDEV` | 31.498 | 1.54 |
| 22 | `exports.jsxDEV` | 33.038 | 1.555 |
| 23 | `M` | 34.593 | 1.587 |
| 24 | `wrappedSelector` | 36.18 | 1.556 |
| 25 | `Virtualizer.getMeasurements.memo.key` | 37.736 | 1.529 |
| 26 | `exports.createElement` | 39.265 | 1.504 |
| 27 | `exports.jsxDEV` | 40.769 | 1.09 |
| 28 | `(anonymous)` | 41.859 | 1.612 |
| 29 | `ReactElement` | 43.471 | 1.531 |
| 30 | `(anonymous)` | 45.002 | 1.567 |

**commit 后第二段 render/commit 形态候选（t_rel_ms>1ms）**：
- `beginWork` @ t_rel=46.569ms dur=1.582ms (http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:6083)
- `reconcileChildrenArray` @ t_rel=59.64ms dur=1.529ms (http://127.0.0.1:5239/@fs/D:/eurek…ps/client-SAcpObOO.js?v=da3a581c:3722)

### c15 (window=232.4ms, D_DOM=232.4)

| # | fn | t_rel_ms | dur_ms |
|---:|---|---:|---:|
| 1 | `get` | 0.592 | 1.271 |
| 2 | `logComponentRender` | 1.863 | 1.506 |
| 3 | `addObjectDiffToProperties` | 3.369 | 1.295 |
| 4 | `run` | 4.664 | 1.554 |
| 5 | `run` | 6.218 | 1.572 |
| 6 | `getComponentNameFromFiber` | 7.79 | 1.188 |
| 7 | `measure` | 8.978 | 1.584 |
| 8 | `takeNewKey` | 10.562 | 1.566 |
| 9 | `updateWorkInProgressHook` | 12.128 | 1.532 |
| 10 | `exports.jsxDEV` | 13.66 | 1.581 |
| 11 | `exports.jsxDEV` | 15.241 | 1.578 |
| 12 | `exports.jsxDEV` | 16.819 | 1.498 |
| 13 | `(anonymous)` | 18.317 | 1.61 |
| 14 | `exports.createElement` | 19.927 | 1.571 |
| 15 | `ReactElement` | 21.498 | 1.065 |
| 16 | `exports.jsxDEV` | 22.563 | 1.562 |
| 17 | `createWorkInProgress` | 24.125 | 1.08 |
| 18 | `exports.createElement` | 25.205 | 2.623 |
| 19 | `exports.jsxDEV` | 27.828 | 1.103 |
| 20 | `updateWorkInProgressHook` | 28.931 | 1.654 |
| 21 | `(garbage collector)` | 30.585 | 1.555 |
| 22 | `exports.createElement` | 32.14 | 1.519 |
| 23 | `_objectSpread2` | 33.659 | 1.688 |
| 24 | `_objectWithoutPropertiesLoose` | 35.347 | 1.521 |
| 25 | `exports.createElement` | 36.868 | 1.074 |
| 26 | `exports.jsxDEV` | 37.942 | 1.599 |
| 27 | `exports.createElement` | 39.541 | 1.831 |
| 28 | `exports.cloneElement` | 41.372 | 1.542 |
| 29 | `(garbage collector)` | 42.914 | 11.671 |
| 30 | `exports.createElement` | 54.585 | 1.469 |

**commit 后第二段 render/commit 形态候选**：∅（window_seq 前 60 段内未见 SECOND_RT_HINTS 命中的 fn）


## 5. commit 后三桶（样本量占比，纯数据）

| bucket | samples_with_bucket | fraction | segments |
|---|---:|---:|---:|
| 0-10ms | 5 | 1 | 28 |
| 10-100ms | 5 | 1 | 229 |
| 100ms+ | 2 | 0.4 | 31 |

## 6. canvas / domops / attr（窗口内，来自 R155F_READ 过滤）

| case | canvas_n | canvas_ms | domops_n | domops_ms | attrs_n | attr_names | reads_n |
|---|---:|---:|---:|---:|---:|---:|---:|
| c01 | 0 | 0 | 147 | 31.001 | 13 | 200 | 96 |
| c02 | 0 | 0 | 284 | 3.6 | 16 | 200 | 98 |
| c03 | 0 | 0 | 282 | 3.3 | 16 | 200 | 98 |
| c07 | 0 | 0 | 292 | 3.101 | 16 | 200 | 101 |
| c15 | 0 | 0 | 285 | 3.1 | 16 | 200 | 98 |

## 7. 不可判定 / caveats

- Profiler self-time is a statistical sample (V8 pseudo-frames (program)/(idle)/(garbage collector) included).
- attr_all is per-sample cumulative since RESET (NOT window-filtered); window attr counts come from seg.attrs.
- selected_prof_ms = sum of RAW timeDeltas of samples mapped into [t_commit,t_ui] under end-anchor; independent of probe summary.
- DATA + candidate labels only; no product red/green.
