# R15.5f · RUN2 取证档（CPU profiler 归因跑，A_clean / offset 66）

> 角色：RUN2 **叶**（CPU profiler 归因跑）。G0（Zero/lelouch）→ popper-sword → popper-sword-coding 已按序加载；每节点显式召回。
> 立场：**先布探针后判定**；**红归因锚三件套**；**探测候选不得写成结论**；**只交数据与候选，不下产品红/绿**。
> 边界：只写 `test_reports/r15_5f/**`；未改产品代码 / `public/` / `.trae/**` / `current-note.md` / `r15_5e/**`；未跑 E4b/IS；未动其它实例。
> 证据根：`test_reports/r15_5f/arms/clean/**`（runner 原生）+ `analysis/seg_run2.{json,md}` + 本档。

---

## 0. 结果一句话

- **valid profiled = 5**（c01 / c03 / c04 / c07 / c09）；**valid seg-only 对照 = 2**（c05 / c12）；attempted = 11，invalid = 4。
- 跨样本 top30 已产出；self-time 量级最大者为 `(program)`、`(idle)`、`exports.createElement`、`exports.jsxDEV`、`getBoundingClientRect`（**数据，不是结论**）。
- 器械侧发现两项可归因限制：`commit_like` 采样计数全空（5/5）；`accounted_ms > window_ms`（pct>100%）源于采样 delta 跨边界。均登记为**器械限制**，不转写为产品红/绿。

---

## 1. 命令与实际执行（工作目录 `D:\eureka_agent`）

> **命令形态偏离说明（必须记录）**：任务给出的 `--probe-arg --r155f-seg=on` 在 argparse 下会报
> `argument --probe-arg: expected one argument`（`--r155f-seg=on` 被当成选项）；实测（见下）改用等号形态
> `--probe-arg=--r155f-seg=on`，其语义同样是 KEY=VALUE（runner `partition("=")` → `("--r155f-seg","on")` → probe 收到 `--r155f-seg on`）。**语义等价，形态适配。**

argparse 实证：

```
A  python -c "... parse_args(['--probe-arg','--r155f-seg=on'])"
   -> error: argument --probe-arg: expected one argument
B  python -c "... parse_args(['--probe-arg=--r155f-seg=on','--probe-arg=--r155f-prof=on'])"
   -> Namespace(probe_arg=['--r155f-seg=on', '--r155f-prof=on'])
```

| # | 实际命令 | 结果 |
|---|---|---|
| 1 | `python test_reports\r15_5f\_harness\run_r155c.py --arm clean --provision` | `PROVISIONED`（clean sessions 199→0；api cache 23397→23399；wall 5.7s） |
| 2 | `... --arm clean --start`（Start-Process 后台 + 轮询退出） | readiness 8/8 true；ownership ok；preflight PASS |
| 3 | `... --arm clean --preflight-only` | `PREFLIGHT_OK` / `verdict=PASS` |
| 4 | `... --arm clean --cases 4 --case-start 1 --probe-arg=--r155f-seg=on --probe-arg=--r155f-prof=on` | c01 valid / c02 UNDECIDABLE / c03 valid / c04 valid（3 valid profiled） |
| 4b | `... --cases 3 --case-start 7 --probe-arg=--r155f-seg=on --probe-arg=--r155f-prof=on` | c07 valid / c08 UNDECIDABLE / c09 valid → profiled 累计 **5 valid** |
| 5 | `... --cases 2 --case-start 5 --probe-arg=--r155f-seg=on` | c05 valid / c06 STALL（1 valid seg-only） |
| 5b | `... --cases 1 --case-start 10 --probe-arg=--r155f-seg=on` | c10 TIMEOUT |
| 5c | `... --cases 1 --case-start 11 --probe-arg=--r155f-seg=on` | `BLOCKED(agent_api_not_ready:bridge=502)`（前置门，不 spawn 样本；复检后 PASS） |
| 5d | `... --cases 1 --case-start 12 --probe-arg=--r155f-seg=on` | c12 valid → seg-only 累计 **2 valid** |
| 6 | `... --arm clean --aggregate` | n=7 valid / 11 attempted；D_DOM p50 **197.3**；verdict `UNDECIDABLE_AMBIGUOUS_BAND`（runner 原生，非本轮结论） |
| 7 | `... --arm clean --stop` | 实例/桥/核全停；scope 端口全 free；`residue=[]`；**verdict FAIL 仅因共享 23333 owner 外变（见 §3）** |

> **未做同号 retry**：c02/c08（UNDECIDABLE）、c06（STALL）、c10（TIMEOUT）均不重跑同号；续跑只用未跑过编号（c07/c09/c12）。

---

## 2. 墙与资源（全部 ≤ 硬上限）

| 入口 | wall | 备注 |
|---|---:|---|
| provision | 5.7s | — |
| start（kernel/bridge/dev/readiness） | kernel 4.6s / bridge 19.8s / dev 48.3s / readiness 149.0s | 8/8 checks true |
| batch A (c01–c04) | 276.8s | ran 4；avail 9108 |
| batch A2 (c07–c09) | 210.3s | ran 3；avail 9164 |
| batch B (c05–c06) | 146.2s | ran 2；avail 9368 |
| batch B2 (c10) | 103.6s | ran 1；avail 8869 |
| batch B3 (c11) | 1.2s | BLOCKED 前置，无 case |
| batch B4 (c12) | 82.5s | ran 1；avail 14926 |

单案 wall：c01 67.2 / c02 69.8 / c03 67.7 / c04 68.2 / c07 68.8 / c08 69.3 / c09 68.8 / c05 67.9 / c06 76.0 / c10 102.3 / c12 81.3（**均 ≤120s**；批次均 ≤285s）。

资源门：spawn 前 avail ≥ 7000（实测 8762–9263）；全程未出现 avail<6144；清理后 avail 13867。

---

## 3. 清场与共享 owner（事实）

- `cleanup.json`：`instance_ports_free {5239,9399,23399}=true`、`all_ports_free {+8776,23338}=true`、`residue=[]`。
- 自起 PID 已全部消失：kernel 31512 / bridge 39952 / guard 18208 / launcher 40268 均 GONE（psutil 复核）。
- **runner `verdict=FAIL` 的唯一原因** = `record_only_unchanged["23333"]=false`：共享 Cherry `pid 19856` 在本轮期间退出（19856 **不在**本叶 kill 集；本叶 `--stop` 只按自起 PID 树 / `--stop` 记录杀）。
- 另观察到共享 8770 owner 由 `28480` → `35724`（28480 GONE、35724 python running）——属**他路共享面变更**，非本叶动作。
- 23336 保持 9712 不变；4096 始终 free。
- 结论：**本叶 scope 干净**，共享面漂移为外部并行事实，按 §4.15 只记录、不私了、不重启共享面。

---

## 4. 器械自检（逐样本）

### 4.1 seg（全部样本）

| case | seg_present | install.ok | wraps_setAttr | wraps_removeAttr | no_MO_error | attrs>0 | seg_ok |
|---|---|---|---|---|---|---|---|
| c01 | T | T | T | T | T | 13 | ✅ |
| c02 | **F** | T | T | T | T | 0 | ❌（UI anchor zero） |
| c03 | T | T | T | T | T | 16 | ✅ |
| c04 | T | T | T | T | T | 16 | ✅ |
| c05 | T | T | T | T | T | >0 | ✅ |
| c06 | T | T | T | **wraps_n=12** | T | >0 | ⚠️ F40 STALL（见 §6） |
| c07 | T | T | T | T | T | 16 | ✅ |
| c08 | **F** | T | T | T | T | 0 | ❌（UI anchor zero） |
| c09 | T | T | T | T | T | 16 | ✅ |
| c10 | **F** | T | **F** | **F** | T | 0 | ❌（TIMEOUT，未安装完整） |
| c12 | T | T | T | T | T | >0 | ✅ |

> `wraps_n=43`（完整安装）为正常；c06=12 是 STALL 中断的安装残留；c10=0 是 TIMEOUT 未安装。

### 4.2 prof（仅批次 A；5 个 valid profiled）

| case | present | accounted_ms>0 | top 非空 | commit_like 非空 | prof_core_ok | profiler_span_ms | window/span |
|---|---|---|---|---|---|---|---|
| c01 | T | T (274.9) | T | **F (∅)** | ✅ | 1523.8 | 0.131 |
| c03 | T | T (273.1) | T | **F (∅)** | ✅ | 1329.7 | 0.148 |
| c04 | T | T (338.5) | T | **F (∅)** | ✅ | 1741.1 | 0.145 |
| c07 | T | T (276.2) | T | **F (∅)** | ✅ | 1777.5 | 0.110 |
| c09 | T | T (319.5) | T | **F (∅)** | ✅ | 1806.0 | 0.123 |

- `present/accounted>0/top非空` 全通过；`commit_like` **全空** ⇒ 该项自检**未通过**，登记为器械限制（§5-A），**不据此判产品红/绿**。
- `|mapped_window_ms − (js1−js0)| ≤ 20%`：probe (`probe_r155c.py:181`) 直接把 `mapped_window_ms` **定义为** `js1−js0` ⇒ 该检查为**代码恒等（恒真，D-T1 oracle）**，**无区分力**。以 `profiler_span_ms`（`(endTime−startTime)/1000`）作真实跨度参照。
- `accounted_ms ≈ 0 而 window_ms>100`：**未出现**（无 `UNDECIDABLE(prof_mapping_or_sampling)`）。

---

## 5. 红归因锚三件套（器械侧；非产品缺陷）

> 以下三条都是**器械/方法侧**可归因项，按 popper-sword-coding 三件套格式记录；**均不产出产品红/绿**。

### 5-A `commit_like` 采样计数全空（5/5）

```yaml
red_attribution_anchor:
  defect_stack:
    - "probe_r155c.py:110-113 R155F_COMMIT_LIKE_FNS 只统计被采样命中的 9 个 React 函数名"
    - "probe_r155c.py:206-218 仅当样本起始页时落入 [t_commit,t_ui] 才计入；CDP 默认 1ms 采样"
    - "r155f_prof.json -> prof.commit_like == {}（c01/c03/c04/c07/c09 全空）"
  log_line:
    - "analysis/seg_run2.md §4：commitRoot..reconcileChildren 九列全 0"
  state_snapshot:
    - "同一窗口 top 命中 exports.createElement / exports.jsxDEV / ReactElement / client-*.js(react-dom) 等——渲染执行确被采样，只是未落在 commit 命名帧"
  attribution_argument:
    - "属采样统计下 commit 命名帧未被命中（非产品缺陷）；commit_like 计数不可用，但 self-time top 仍可用。"
```

### 5-B `accounted_ms > window_ms`（pct 133–144%）

```yaml
red_attribution_anchor:
  defect_stack:
    - "probe_r155c.py:206-218：每个 timeDelta 在'样本起点落入窗口'时整段计入；跨窗口边界的 delta 被整段计给窗口内样本"
    - "采样器在长同步帧期间无法抢占，单个 delta 可显著大于采样间隔"
  log_line:
    - "analysis/seg_run2.md §2 / §7：c01 274.9>200.0、c03 273.1>197.3、c04 338.5>253.2、c07 276.2>195.0、c09 319.5>222.6"
  state_snapshot:
    - "同样本 outside_ms 存在（profiler 实际跨度 1.3–1.8s，窗口仅 ~0.2s）；window/span ≈ 0.11–0.15"
  attribution_argument:
    - "pct>100% 是采样边界伪影，不等于窗口内物理占用率；不据此判产品红/绿。"
```

### 5-C `mapped_window_ms` 自检恒真（D-T1 oracle）

```yaml
red_attribution_anchor:
  defect_stack:
    - "probe_r155c.py:181 out['mapped_window_ms']=round(js1-js0,3)"
    - "任务自检式 |mapped_window_ms-(js1-js0)|<=20% 因此恒为 0<=20%"
  log_line:
    - "analysis/seg_run2.json -> samples[*].prof_health.mapped_window_tautology（rel=0）"
  state_snapshot:
    - "c01 mapped_window_ms=1109.1 与 js1-js0 完全相等"
  attribution_argument:
    - "判据恒真 = oracle 缺陷（D-T1），不具区分力；另用 profiler_span_ms 作真实跨度参照。"
```

---

## 6. 当前不可判定清单（原文）

| case | item | detail |
|---|---|---|
| c02 | sample_invalid | `UNDECIDABLE / ui_anchor_zero_no_render_defect_claim`（**不判渲染缺陷**） |
| c08 | sample_invalid | `UNDECIDABLE / ui_anchor_zero_no_render_defect_claim` |
| c06 | sample_invalid | `F40 status=STALL / stall_no_heartbeat:30.0s`；`instrument.injection.needle_found=0`；wraps_n=12 |
| c10 | sample_invalid | `TIMEOUT / sample_wall_55.0s`（seg 未安装，wraps_n=0） |
| c11 | preflight_blocked | `BLOCKED(agent_api_not_ready:bridge=502)`（未 spawn 样本；复检后 PASS） |
| c01,c03,c04,c07,c09 | commit_like_unavailable | 采样未落入 React commit 命名帧 ⇒ commit_like 计数不可用 |
| c01,c03,c04,c07,c09 | accounted_gt_window | `accounted_ms > window_ms` ⇒ pct>100% 非物理占用 |
| 全批次 | aggregation_truncation | 聚合只用每样本 `top`(top-25)，原始 CDP profile 未持久化 ⇒ 尾部不在求和内 |
| 全批次 | mapped_window_oracle_tautology | 自检式恒真（D-T1），无区分力 |

> 另：`(program)` / `(idle)` 是 V8 伪帧（native/空闲），计入 `native_or_anonymous` 类；解读时须与真实函数帧分开看。

---

## 7. 产品代码 vs node_modules/React vs 匿名帧（按 url:line）

### 7.1 产品代码（`cherry-studio-v1.9/src/**`、`modules/模块12_集群树可视化/src/**`）

| fn | url:line | self_ms | samples |
|---|---|---:|---|
| `(anonymous)` | `http://127.0.0.1:5239/src/services/messageStreaming/frameBudgetSentinel.ts:261` | 32.111 | c03, c07 |
| `(anonymous)` | `http://127.0.0.1:5239/@fs/D:/eureka_agent/modules/%E6%A8%A1%E5%9D%9712_%E9%9B%86%E7%BE%A4%E6%A0%91%E5%8F%AF%E8%A7%86%E5%8C%96/src/view/ClusterTreeCanvas.tsx:1677` | 12.179 | c01 |
| `processLog` | `http://127.0.0.1:5239/src/services/LoggerService.ts:68` | 3.048 | c01 |
| `selectDelegatedSubagentBlocks` | `http://127.0.0.1:5239/src/hooks/agents/useDelegatedSubagentBlocks.ts:12` | 1.803 | c04 |
| `children` | `http://127.0.0.1:5239/src/components/DraggableList/virtual-list.tsx:195` | 1.646 | c07 |
| `SessionItem` | `http://127.0.0.1:5239/src/pages/agents/components/SessionItem.tsx:44` | 1.552 | c07 |

> 产品代码合计 ≈ **52.3ms**（top-25 内），占 `top25_self_ms_sum` ≈ **4.0%**。**这是数据，不是"哪段承重"的结论**。

### 7.2 node_modules / React 内部

| class | 代表 url:line | self_ms(sum) |
|---|---|---:|
| `node_modules_react` | `…/deps/react-Cvv_LmGR.js:591`（createElement）、`…/deps/react_jsx-dev-runtime.js:191/104`（jsxDEV/ReactElement）、`…/deps/client-SAcpObOO.js:*`（react-dom：react_stack_bottom_frame / runWithFiberInDEV / areHookInputsEqual / createWorkInProgress / validateProperty / addObjectDiffToProperties / readContextForConsumer） | **485.801** |
| `node_modules_other` | `…/deps/dynamicCSS:34`(findStyles)、`…/deps/i18next.js`(formatLanguageCode/t)、`…/deps/Icon-*.js:46`、`…/deps/es-*.js:9771`(Dropdown$1)、`…/deps/warning:141`(_objectSpread2) 等 | **103.625** |

### 7.3 匿名 / 原生 / V8 伪帧（无 url）

| fn | self_ms(sum) | 备注 |
|---|---:|---|
| `(program)` | 321.792 | V8 pseudo-frame |
| `(idle)` | 215.875 | V8 idle |
| `getBoundingClientRect` | 53.995 | 浏览器原生（layout 读取） |
| `createTask` / `run` | 16.618 / 14.349 | 原生/调度 |
| `insertBefore` | 15.909 | DOM 原生 |
| `get clientWidth` / `setAttribute` / `measure` / `now` / `(anonymous)` | 6.279 / 6.234 / 4.710 / 4.728 / 5.231 | 原生 |

> `native_or_anonymous` 合计 **670.229**（含 program/idle）。按 class 汇总见 `analysis/seg_run2.md §3.1`。

---

## 8. 三段交接

### (1) 工程过程

备份 RUN1 原始 case（`analysis/run1_cases_backup/`）→ provision → start（readiness 8/8）→ preflight → batch A(c01–c04) → A2(c07–c09) → B(c05–c06) → B2(c10) → B3(c11 BLOCKED)→ B4(c12) → `--aggregate` → `analysis/seg_run2.py`（写 per-sample prof/seg + 汇总）→ `--stop` + 共享 owner 复核。

### (2) 交接状态（三值）

| 项 | 状态 | 说明 |
|---|---|---|
| ≥5 valid profiled | **已闭合** | c01/c03/c04/c07/c09 = 5 |
| 2 个同窗 seg-only 对照 | **已闭合** | c05/c12 = 2 |
| top30 聚合（fn+url:line） | **已闭合（数据）** | `analysis/seg_run2.md §3` |
| commit_like 计数 | **当前不可判定** | 采样未命中 commit 命名帧（器械限制 5-A） |
| 聚合尾部（top-25 之外） | **当前不可判定** | 原始 profile 未持久化（器械限制） |
| 产品红/绿 | **未产出（按任务边界）** | 归因由本中层 + B1 静态图裁决 |

### (3) 最终结果（可复核）

- 逐样本主表 / 聚合 / 批次 A-B 对照：`analysis/seg_run2.json` + `analysis/seg_run2.md`。
- 逐样本原样：`arms/clean/cases/{c01,c03,c04,c07,c09}/r155f_prof.json` + `r155f_seg.json`；`cases/{c05,c12}/r155f_seg.json`。
- runner 原生：`arms/clean/aggregate.json`、`preflight.json`、`cleanup.json`、`gate/*`、`f40/cNN/**`。
- 批次 A vs B（D_DOM，仅报数）：A prof+seg n=5 mean 213.62 / p50 200.0 `[200.0,197.3,253.2,195.0,222.6]`；B seg-only n=2 mean/p50 167.9 `[165.6,170.2]`。
