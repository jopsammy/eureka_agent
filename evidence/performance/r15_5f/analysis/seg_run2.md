# R15.5f · RUN2 CPU profiler 归因数据（A_clean，批次 A seg+prof / 批次 B seg-only）

> 角色：RUN2 叶。**只交数据与候选，不下产品结论**。归因与修复归本中层 + FIX 叶。
> 源：`analysis/seg_run2.json`（脚本 `analysis/seg_run2.py`，可复算）；逐样本原样 `arms/clean/cases/cNN/r155f_prof.json` + `r155f_seg.json`。

## 1. 计数

| 项 | 值 |
|---|---|
| attempted | 11 |
| valid profiled (批次 A) | 5 |
| valid seg-only (批次 B) | 2 |
| invalid | c02: UNDECIDABLE / ui_anchor_zero_no_render_defect_claim<br>c06: OK / None<br>c08: UNDECIDABLE / ui_anchor_zero_no_render_defect_claim<br>c10: TIMEOUT / sample_wall_55.0s |

批次 A profiled = `['c01', 'c03', 'c04', 'c07', 'c09']` ｜ 批次 B seg-only = `['c05', 'c12']`

## 2. 逐样本主表

| case | batch | D_DOM | D_commit | A_main | B_render | D_total | window_ms | accounted_ms | prof_pct | usable |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| c01 | A(prof+seg) | 200.0 | 246.8 | 109.7 | 450.0 | 559.7 | 200.0 | 274.9 | 137.5 | yes |
| c02 | A(prof+seg) |  |  |  |  |  |  |  |  | no |
| c03 | A(prof+seg) | 197.3 | 189.8 | 121.5 | 391.1 | 512.6 | 197.3 | 273.1 | 138.4 | yes |
| c04 | A(prof+seg) | 253.2 | 144.7 | 369.3 | 402.2 | 771.5 | 253.2 | 338.5 | 133.7 | yes |
| c05 | B(seg) | 165.6 | 143.7 | 156.7 | 313.4 | 470.1 |  |  |  | yes |
| c06 | B(seg) | 274.4 | 201.3 | 203.7 | 478.9 | 682.6 |  |  |  | no |
| c07 | A(prof+seg) | 195.0 | 168.7 | 198.2 | 369.8 | 568.0 | 195.0 | 276.2 | 141.6 | yes |
| c08 | A(prof+seg) |  |  |  |  |  |  |  |  | no |
| c09 | A(prof+seg) | 222.6 | 149.2 | 254.3 | 377.5 | 631.8 | 222.6 | 319.5 | 143.5 | yes |
| c10 | B(seg) |  |  |  |  |  |  |  |  | no |
| c12 | B(seg) | 170.2 | 127.0 | 118.9 | 301.5 | 420.4 |  |  |  | yes |

## 3. 跨样本聚合 top 30（profiled 样本，self_ms 求和；按 function+url:line）

> 注意：聚合来源 = 每样本 `top`（top-25），原始 CDP profile 未持久化 ⇒ top-25 之外的尾部不在求和内。`pct_of_accounted` 分母 = 各 profiled 样本 accounted_ms 之和；`pct_of_top25_sum` 分母 = 聚合 top-25 自身和。

| # | fn | url:line | class | self_ms | pct_of_accounted | pct_of_top25_sum | samples |
|---:|---|---|---|---:|---:|---:|---:|
| 1 | `(program)` | `(native):-1` | native_or_anonymous | 321.792 | 21.71 | 24.527 | 5 |
| 2 | `(idle)` | `(native):-1` | native_or_anonymous | 215.875 | 14.564 | 16.454 | 5 |
| 3 | `exports.createElement` | `…-v1.9/node_modules/.vite-offset-66/deps/react-Cvv_LmGR.js?v=da3a581c:591` | node_modules_react | 206.461 | 13.929 | 15.736 | 5 |
| 4 | `exports.jsxDEV` | `…ode_modules/.vite-offset-66/deps/react_jsx-dev-runtime.js?v=da3a581c:191` | node_modules_react | 145.837 | 9.839 | 11.116 | 5 |
| 5 | `getBoundingClientRect` | `(native):-1` | native_or_anonymous | 53.995 | 3.643 | 4.115 | 5 |
| 6 | `ReactElement` | `…ode_modules/.vite-offset-66/deps/react_jsx-dev-runtime.js?v=da3a581c:104` | node_modules_react | 47.069 | 3.176 | 3.588 | 5 |
| 7 | `(anonymous)` | `…/127.0.0.1:5239/src/services/messageStreaming/frameBudgetSentinel.ts:261` | product_cherry_src | 32.111 | 2.166 | 2.447 | 2 |
| 8 | `findStyles` | `…/node_modules/.vite-offset-66/deps/dynamicCSS-BMxkTU6p.js?v=da3a581c:34` | node_modules_other | 22.207 | 1.498 | 1.693 | 3 |
| 9 | `(anonymous)` | `…o-v1.9/node_modules/.vite-offset-66/deps/Icon-7c0rlgA6.js?v=da3a581c:46` | node_modules_other | 17.398 | 1.174 | 1.326 | 1 |
| 10 | `createTask` | `(native):-1` | native_or_anonymous | 16.618 | 1.121 | 1.267 | 4 |
| 11 | `insertBefore` | `(native):-1` | native_or_anonymous | 15.909 | 1.073 | 1.213 | 1 |
| 12 | `run` | `(native):-1` | native_or_anonymous | 14.349 | 0.968 | 1.094 | 4 |
| 13 | `(anonymous)` | `…4%E6%A0%91%E5%8F%AF%E8%A7%86%E5%8C%96/src/view/ClusterTreeCanvas.tsx:1677` | product_module12_src | 12.179 | 0.822 | 0.928 | 1 |
| 14 | `formatLanguageCode` | `…-studio-v1.9/node_modules/.vite-offset-66/deps/i18next.js?v=da3a581c:748` | node_modules_other | 11.014 | 0.743 | 0.839 | 3 |
| 15 | `_objectSpread2` | `…1.9/node_modules/.vite-offset-66/deps/warning-CoXnZiJZ.js?v=da3a581c:141` | node_modules_other | 9.817 | 0.662 | 0.748 | 3 |
| 16 | `react_stack_bottom_frame` | `…v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c:12866` | node_modules_react | 8.298 | 0.56 | 0.632 | 3 |
| 17 | `runWithFiberInDEV` | `…v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c:849` | node_modules_react | 8.259 | 0.557 | 0.629 | 4 |
| 18 | `areHookInputsEqual` | `…v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c:4196` | node_modules_react | 7.825 | 0.528 | 0.596 | 3 |
| 19 | `createWorkInProgress` | `…v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c:2730` | node_modules_react | 7.169 | 0.484 | 0.546 | 3 |
| 20 | `get clientWidth` | `(native):-1` | native_or_anonymous | 6.279 | 0.424 | 0.479 | 2 |
| 21 | `setAttribute` | `(native):-1` | native_or_anonymous | 6.234 | 0.421 | 0.475 | 3 |
| 22 | `validateProperty` | `…v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c:1877` | node_modules_react | 5.958 | 0.402 | 0.454 | 2 |
| 23 | `addObjectDiffToProperties` | `…v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c:2411` | node_modules_react | 5.902 | 0.398 | 0.45 | 2 |
| 24 | `t` | `…-studio-v1.9/node_modules/.vite-offset-66/deps/i18next.js?v=da3a581c:2118` | node_modules_other | 5.566 | 0.376 | 0.424 | 2 |
| 25 | `(anonymous)` | `(native):-1` | native_or_anonymous | 5.231 | 0.353 | 0.399 | 1 |
| 26 | `now` | `(native):2` | native_or_anonymous | 4.728 | 0.319 | 0.36 | 1 |
| 27 | `measure` | `(native):-1` | native_or_anonymous | 4.710 | 0.318 | 0.359 | 1 |
| 28 | `_objectWithoutPropertiesLoose` | `…e-offset-66/deps/objectWithoutPropertiesLoose-DfYQH0r1.js?v=da3a581c:3` | node_modules_other | 4.244 | 0.286 | 0.323 | 2 |
| 29 | `Dropdown$1` | `…dio-v1.9/node_modules/.vite-offset-66/deps/es-CIlRdYgN.js?v=da3a581c:9771` | node_modules_other | 3.263 | 0.22 | 0.249 | 2 |
| 30 | `readContextForConsumer` | `…v1.9/node_modules/.vite-offset-66/deps/client-SAcpObOO.js?v=da3a581c:3211` | node_modules_react | 3.225 | 0.218 | 0.246 | 2 |

### 3.1 按 url 类别汇总 self_ms

| class | self_ms_sum |
|---|---:|
| native_or_anonymous | 670.229 |
| node_modules_react | 485.801 |
| node_modules_other | 103.625 |
| product_cherry_src | 40.160 |
| product_module12_src | 12.179 |

**产品代码判定**：`product_cherry_src` = `cherry-studio-v1.9/src/**`；`product_module12_src` = `modules/模块12_集群树可视化/src/**`（含 `ClusterTreeCanvas.tsx`）；`node_modules_react` = React/ReactDOM/scheduler bundle；`node_modules_other` = 其他三方；`native_or_anonymous` = 无 url 的浏览器原生/匿名帧（getBoundingClientRect / insertBefore / (program) / (idle) 等）。

## 4. commit_like 逐样本计数（采样代理，非调用计数）

| case | commitRoot | commitRootImpl | commitMutationEffects | commitLayoutEffects | flushPassiveEffects | flushSyncWork | performWorkOnRoot | renderRootSync | reconcileChildren |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c01 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| c03 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| c04 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| c07 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| c09 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**合计** = `{}`（全部为 0 ⇒ commit_like 不可用，见 §7 不可判定清单）。

## 5. canvas / domops / attr_all 窗口内计数与累计耗时（按 name）

### c01

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{"insertBefore": {"n": 25, "ms": 52.1}, "removeChild": {"n": 42, "ms": 1.399}, "appendChild": {"n": 96, "ms": 0.3}, "nodeValue": {"n": 8, "ms": 0.0}, "textContent": {"n": 9, "ms": 0.0}}`

**attr_all top12**（n / ms）：`{"data-token-hash": {"n": 2612, "ms": 6.201}, "d": {"n": 612, "ms": 4.5}, "class": {"n": 840, "ms": 4.3}, "data-insp-path": {"n": 833, "ms": 2.1}, "data-cache-path": {"n": 596, "ms": 1.7}, "width": {"n": 310, "ms": 1.6}, "xmlns": {"n": 304, "ms": 1.499}, "fill": {"n": 308, "ms": 1.199}, "viewBox": {"n": 306, "ms": 0.801}, "height": {"n": 310, "ms": 0.8}, "stroke": {"n": 306, "ms": 0.8}, "stroke-linecap": {"n": 306, "ms": 0.8}}`（共 200 个 name）

### c03

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{"removeChild": {"n": 43, "ms": 1.901}, "appendChild": {"n": 191, "ms": 0.6}, "textContent": {"n": 47, "ms": 0.2}, "nodeValue": {"n": 7, "ms": 0.1}, "insertBefore": {"n": 2, "ms": 0.0}}`

**attr_all top12**（n / ms）：`{"data-token-hash": {"n": 2612, "ms": 5.5}, "class": {"n": 842, "ms": 4.6}, "d": {"n": 612, "ms": 3.7}, "data-insp-path": {"n": 839, "ms": 2.0}, "width": {"n": 310, "ms": 2.0}, "xmlns": {"n": 304, "ms": 1.701}, "data-cache-path": {"n": 596, "ms": 1.499}, "viewBox": {"n": 306, "ms": 1.0}, "aria-describedby": {"n": 289, "ms": 1.0}, "fill": {"n": 308, "ms": 0.9}, "height": {"n": 310, "ms": 0.8}, "stroke-linejoin": {"n": 304, "ms": 0.8}}`（共 200 个 name）

### c04

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{"removeChild": {"n": 43, "ms": 1.499}, "appendChild": {"n": 185, "ms": 0.8}, "textContent": {"n": 48, "ms": 0.2}, "insertBefore": {"n": 2, "ms": 0.0}, "nodeValue": {"n": 8, "ms": 0.0}}`

**attr_all top12**（n / ms）：`{"data-token-hash": {"n": 2492, "ms": 6.099}, "class": {"n": 812, "ms": 3.5}, "d": {"n": 582, "ms": 3.2}, "width": {"n": 295, "ms": 2.6}, "data-insp-path": {"n": 809, "ms": 1.7}, "xmlns": {"n": 289, "ms": 1.4}, "stroke-width": {"n": 291, "ms": 1.2}, "stroke-linecap": {"n": 291, "ms": 1.2}, "aria-describedby": {"n": 274, "ms": 1.1}, "aria-hidden": {"n": 295, "ms": 1.0}, "height": {"n": 295, "ms": 1.0}, "data-cache-path": {"n": 566, "ms": 1.0}}`（共 200 个 name）

### c05

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{"appendChild": {"n": 206, "ms": 1.1}, "removeChild": {"n": 43, "ms": 1.1}, "insertBefore": {"n": 2, "ms": 0.1}, "textContent": {"n": 48, "ms": 0.0}, "nodeValue": {"n": 7, "ms": 0.0}}`

**attr_all top12**（n / ms）：`{"data-token-hash": {"n": 2492, "ms": 4.4}, "class": {"n": 812, "ms": 3.8}, "d": {"n": 582, "ms": 3.3}, "width": {"n": 295, "ms": 2.399}, "xmlns": {"n": 289, "ms": 1.8}, "data-insp-path": {"n": 809, "ms": 1.7}, "fill": {"n": 293, "ms": 1.5}, "aria-describedby": {"n": 274, "ms": 1.0}, "stroke-linecap": {"n": 291, "ms": 0.9}, "height": {"n": 295, "ms": 0.8}, "viewBox": {"n": 291, "ms": 0.7}, "data-cache-path": {"n": 566, "ms": 0.7}}`（共 200 个 name）

### c06

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{}`

**attr_all top12**（n / ms）：`{}`（共 0 个 name）

### c07

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{"removeChild": {"n": 43, "ms": 1.301}, "appendChild": {"n": 188, "ms": 0.9}, "textContent": {"n": 48, "ms": 0.3}, "nodeValue": {"n": 7, "ms": 0.2}, "insertBefore": {"n": 2, "ms": 0.1}}`

**attr_all top12**（n / ms）：`{"data-token-hash": {"n": 2612, "ms": 5.2}, "d": {"n": 612, "ms": 4.0}, "class": {"n": 842, "ms": 3.601}, "width": {"n": 310, "ms": 2.599}, "data-cache-path": {"n": 596, "ms": 2.2}, "xmlns": {"n": 304, "ms": 2.0}, "data-insp-path": {"n": 839, "ms": 1.4}, "fill": {"n": 308, "ms": 1.1}, "viewBox": {"n": 306, "ms": 1.0}, "stroke-linecap": {"n": 306, "ms": 1.0}, "aria-describedby": {"n": 289, "ms": 0.9}, "stroke-linejoin": {"n": 304, "ms": 0.7}}`（共 200 个 name）

### c09

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{"removeChild": {"n": 43, "ms": 1.5}, "appendChild": {"n": 185, "ms": 1.0}, "textContent": {"n": 48, "ms": 0.2}, "nodeValue": {"n": 7, "ms": 0.1}, "insertBefore": {"n": 2, "ms": 0.0}}`

**attr_all top12**（n / ms）：`{"data-token-hash": {"n": 2612, "ms": 6.6}, "d": {"n": 612, "ms": 5.599}, "class": {"n": 842, "ms": 4.6}, "stroke-linecap": {"n": 306, "ms": 2.6}, "data-insp-path": {"n": 839, "ms": 2.0}, "xmlns": {"n": 304, "ms": 1.7}, "viewBox": {"n": 306, "ms": 1.7}, "data-cache-path": {"n": 596, "ms": 1.5}, "fill": {"n": 308, "ms": 1.301}, "stroke-width": {"n": 306, "ms": 1.1}, "width": {"n": 310, "ms": 1.001}, "aria-describedby": {"n": 289, "ms": 1.0}}`（共 200 个 name）

### c12

**canvas**（n / ms）：`{}`

**domops**（n / ms）：`{"removeChild": {"n": 43, "ms": 2.6}, "appendChild": {"n": 191, "ms": 1.8}, "textContent": {"n": 48, "ms": 0.1}, "nodeValue": {"n": 7, "ms": 0.1}, "insertBefore": {"n": 2, "ms": 0.0}}`

**attr_all top12**（n / ms）：`{"data-token-hash": {"n": 2492, "ms": 7.702}, "d": {"n": 582, "ms": 5.299}, "class": {"n": 812, "ms": 3.199}, "fill": {"n": 293, "ms": 2.3}, "data-insp-path": {"n": 809, "ms": 2.0}, "xmlns": {"n": 289, "ms": 1.899}, "width": {"n": 295, "ms": 1.7}, "data-cache-path": {"n": 566, "ms": 1.301}, "aria-describedby": {"n": 274, "ms": 1.1}, "stroke-linejoin": {"n": 289, "ms": 1.0}, "aria-hidden": {"n": 295, "ms": 0.9}, "stroke-linecap": {"n": 291, "ms": 0.9}}`（共 200 个 name）


## 6. 批次 A(prof+seg) vs 批次 B(seg-only) D_DOM 对照（观察者效应；样本少，只报数）

| batch | n | mean | p50 | values |
|---|---:|---:|---:|---|
| A prof+seg | 5 | 213.62 | 200.0 | [200.0, 197.3, 253.2, 195.0, 222.6] |
| B seg-only | 2 | 167.9 | 167.9 | [165.6, 170.2] |

> 观察者效应比较：仅报数，不下结论。

## 7. 当前不可判定清单（原文）

| case | item | detail | impact |
|---|---|---|---|
| c01 | commit_like_unavailable | no sampled React commit-phase frames in [t_commit,t_ui] | commit_like counts unusable; self-time top still available |
| c01 | accounted_gt_window | accounted_ms 274.9 > window_ms 200.0 (sampler delta spanning boundary; sum can exceed window) | pct_of_window >100%; do not read as physical occupancy |
| c02 | commit_like_unavailable | no sampled React commit-phase frames in [t_commit,t_ui] | commit_like counts unusable; self-time top still available |
| c03 | commit_like_unavailable | no sampled React commit-phase frames in [t_commit,t_ui] | commit_like counts unusable; self-time top still available |
| c03 | accounted_gt_window | accounted_ms 273.1 > window_ms 197.3 (sampler delta spanning boundary; sum can exceed window) | pct_of_window >100%; do not read as physical occupancy |
| c04 | commit_like_unavailable | no sampled React commit-phase frames in [t_commit,t_ui] | commit_like counts unusable; self-time top still available |
| c04 | accounted_gt_window | accounted_ms 338.5 > window_ms 253.2 (sampler delta spanning boundary; sum can exceed window) | pct_of_window >100%; do not read as physical occupancy |
| c07 | commit_like_unavailable | no sampled React commit-phase frames in [t_commit,t_ui] | commit_like counts unusable; self-time top still available |
| c07 | accounted_gt_window | accounted_ms 276.2 > window_ms 195.0 (sampler delta spanning boundary; sum can exceed window) | pct_of_window >100%; do not read as physical occupancy |
| c08 | commit_like_unavailable | no sampled React commit-phase frames in [t_commit,t_ui] | commit_like counts unusable; self-time top still available |
| c09 | commit_like_unavailable | no sampled React commit-phase frames in [t_commit,t_ui] | commit_like counts unusable; self-time top still available |
| c09 | accounted_gt_window | accounted_ms 319.5 > window_ms 222.6 (sampler delta spanning boundary; sum can exceed window) | pct_of_window >100%; do not read as physical occupancy |

## 8. 器械自检摘要

| case | prof_core_ok | commit_like_avail | accounted_ms | window_ms | profiler_span_ms | window/span |
|---|---|---|---:|---:|---:|---:|
| c01 | True | False | 274.913 | 200.0 | 1523.763 | 0.1313 |
| c02 | False | False | None | None | None | None |
| c03 | True | False | 273.137 | 197.3 | 1329.715 | 0.1484 |
| c04 | True | False | 338.513 | 253.2 | 1741.137 | 0.1454 |
| c07 | True | False | 276.215 | 195.0 | 1777.501 | 0.1097 |
| c08 | False | False | None | None | None | None |
| c09 | True | False | 319.469 | 222.6 | 1805.965 | 0.1233 |

> `mapped_window_ms − (js1−js0)` 检查为代码恒等（probe 定义二者相等）⇒ oracle 恒真（D-T1），不具区分力；另列 `profiler_span_ms` 作真实跨度参照。
