# F17 R7-B3-P1 归因加测 —— live 部分执行报告

> 执行者：live 子会话（主线程已拉起 B3P1ON；本会话自管 dev 实例，slot 0 独占、串行）
> 日期：2026-10-08 23:09 ~ 2026-10-09 00:48
> 工作目录：`D:\eureka_agent\test_reports\f17_r4\d\r6\b3\p0\`
> 纪律：零产品码改动；探针/脚本仅落 `B3\`（证据域）；测量串行（slot 0）；python 经 PowerShell 直调

---

## 0. TL;DR（结论级）

- **枪1（measure 计数）**：`measure_n = 246,033`；提交 `uob = 375` → **每提交 ≈ 656 次 measure**；text-delta = 3438 → **每 text-delta ≈ 71.6 次**；含 reasoning 每 delta ≈ 67.3 次。
- **枪3（单提交 CPU profile，合成）**：活跃窗 profile 中 `performance.measure` = **0.59%**（合成提交）；家族 = react 3.32% / markdown **0.15%** / native+other 79.83%。**合成窗被 idle 稀释近 60%**（8 次提交仅占 ~130ms，采样窗 3.36s）——非 idle 组成以 **React 元素创建（createElement/jsxDEV/ReactElement）+ GC + styled-components findStyles** 为主。**markdown 可忽略**（与 §3ter v2 一致）。
- **枪2（measure 消融）**：**未取到干净消融轮** ⇒ 正式判定 = **当前不可判定**。原因 = ①原器械消融桩**根本未生效**（已发现并修正，证据：消融轮 native `measure` 仍占 31.45%）；②修正后 measure 确实被消除的 `B3P1ABf`（measure=**0.0%**）却遇 env 抖动（活动稀疏，longtask n=6）——其 longtask **p50 150ms / p95 165ms**（对比 ON 192/262）**未塌到零**，为「measure 非唯一杠杆」的**指示性**信号，但样本不足，不作定论。
- **枪4（唤醒面，valid 2/2）**：一次合成提交唤醒 **2 个 message block**（目标 MB `schg=1` + 同消息 MB）、**main_fibers ≈ 2684**、渲染总时 `main_root_ms ≈ 58.2ms`；组件热面 top = `div 310 / styled.div 187 / path 166 / CSSVarRegister$1 113 / DomWrapper$1 103 / fn 100 / SingleObserver 86 / ResizeObserver 86 / StableMarkdownSegment 84`。`burst_capacity`：fixed span 6494ms / gap_p95 5.9ms / gap_max 152ms。

---

## 1. 枪1 —— measure 计数（数据源 `runs\B3P1ON\run_B3P1ON.json`）

> `B3P1ON` = 主线程在飞轮（枪1+枪3；rounds=2，valid=2/2）。器械 measure hook = `b3_instrument.py` 包裹 `performance.measure` 计数。

| 观测量 | 值 |
|---|---|
| `instrument_dump.measure_n` | **246,033** |
| `uob`（`updateOneBlock` 派发数） | **375** |
| `disp['messageBlocks/updateOneBlock']` | 375 |
| `sse:text-delta` | 3438 |
| `sse:reasoning-delta` | 220 |
| delta 合计（text+reasoning） | 3658 |
| `lt`（longtask 条数） | 391 |
| `mut_vis`（可见文本变化，排除 ant-） | 497 |
| `arr` 条目合计 | 3680 |

**推算**：
- **每提交 measure = 246033 / 375 = 656.1**
- **每 text-delta measure = 246033 / 3438 = 71.6**
- 每 delta（含 reasoning）= 246033 / 3658 = 67.3

（`measure_n` 自仪器安装起累计，含活跃窗外的 measure；比值口径即「本轮每单位提交/delta 的 measure 调用密度」。）

落盘：`runs\B3P1ON\analysis_measure_count.json`

---

## 2. 枪3 —— 确定性单提交 profile（数据源 `runs\B3P1ON\cpu_synth.json`）

> 合成路径：对一条已挂载 `main_text` 块做 8 次 `updateOneBlock`（rAF 节奏），CDP Profiler 采样。`--window` = null（合成，非活跃窗）。分析器 `b3_attr_analyze.py`。

- 采样：n=5223，wall = **3355.9ms**，其中 **`(idle)` 59.65%**（8 次提交仅约 130ms，其余为 3s 观察尾）+ `(program)` 14.58%。
- **非 idle 组成（self-time）top**：

| 函数 | url | self_ms | pct |
|---|---|---|---|
| `(idle)` | — | 2001.78 | 59.65 |
| `(program)` | — | 489.13 | 14.58 |
| `exports.createElement` | react | 114.36 | 3.41 |
| `(garbage collector)` | — | 82.75 | 2.47 |
| `exports.jsxDEV` | react_jsx-dev-runtime | 62.94 | 1.88 |
| `findStyles` | styled-components(dynamicCSS) | 44.36 | 1.32 |
| `performance.measure` | — | 19.89 | 0.59 |
| `measureElement` | @tanstack_react-virtual | 21.05 | 0.63 |
| `detectMutations` | @reduxjs_toolkit | 12.30 | 0.37 |
| `ReactElement` | react | 12.27 | 0.37 |

- **家族归类**：`native/other 79.83%` / `other 16.69%` / **`react 3.32%`** / **`markdown 0.15%`**。
- **判读**：合成单提交的非 idle 成本 = **React 元素创建（createElement/jsxDEV/ReactElement）+ GC + styled-components 样式重算**；**markdown ≈ 0.15%，可忽略** —— 与 `B3P1_DESIGN.md §3ter`（v2：推翻 v1「markdown 为主」）一致。

**器械备注（重要）**：合成窗 idle 占 ~60%，self-time 百分比被稀释、且 8 次提交量级太小，故**枪3 只宜作「组成定性」**；`performance.measure` 在合成路径仅 0.59%（合成提交不触发 react-dom dev 的 `logComponentTrigger` 大规模路径），**不能**据此推 measure 的 live 占比（live 活跃窗见 §4：27.3%）。

落盘：`runs\B3P1ON\analysis_synth.json`（含 profile+verdict）

---

## 3. 枪2 —— measure 消融（A/B：`B3P1ON` vs 消融臂）

### 3.1 目标与命令
以 `B3_STUB_MEASURE=1` 使 `performance.measure` 变 no-op（保持仍为 function，react-dom `supportsUserTiming` 仍 true），跑 `b3_seq.py --tag <AB> --slot 0 --arm A --mode long --rounds 2 --recon "," --quiescent-min 90 --runtime-timeout <480~900>`；分析器 `b3_p0_analyze.py` 取 longtask p50/p95；与 `B3P1ON` 对比 → 判 measure 是「杠杆」还是「症状」。

### 3.2 ⚠️ 器械缺陷（发现 + 修正，登记）
**原器械 `b3_run_one.py::_profile_until` 的消融桩从未生效**：
1. 原实现仅靠 `Page.addScriptToEvaluateOnNewDocument` 打桩，但**未先 `Page.enable`**（该 CDP 调用失败且被 `except: pass` 静默吞掉）；
2. 即便调用成功，**该会话与 `arm.run` 的 reload 会话相互隔离** ⇒ 文档级脚本不作用于被 reload 的页面。

**实证**：`B3P1ABb2`（带 `B3_STUB_MEASURE=1`）的 `cpu_profile` 中 **native `measure` 仍占 31.45%**（与 ON `B3P1ON` 的 27.27% 无异）⇒ 桩未生效（该轮 valid，但**不是有效消融**）。

**修正过程**：
- **修正 A**（会话内 live 覆盖 + `Page.enable`）：桩确生效（`measure_n≈0`），但 3/3 运行 `DEAD_ROUND`（见 3.4）——已回退。
- **修正 B（现行，最终）**：把 `performance.measure=function(){}` 前缀**嵌入 `INSTRUMENT_JS`**（由 `arm.run` 在**自身 cdp 会话**注入，`d_d_run_arm.py:2110`），无跨会话隔离；并回读 `window.__b3_stub_measure` 标记。**验证有效**：`B3P1ABf` `_stub_marker=1`、`measure_pct=0.0%`。

### 3.3 measure 占比（ON vs 有效消融）

| run | 桩 | `_stub_marker` | native `measure` self-time % | 活跃窗 |
|---|---|---|---|---|
| `B3P1ON`（ON） | 无 | — | **27.27%** | active-from-first-delta, 143.7s |
| `B3P1ABb2`（旧桩） | 设定但**未生效** | — | **31.45%** | active, 165.1s |
| `B3P1ABf`（修正B） | **生效** | **1** | **0.00%**（1.6ms/39137ms） | active, 39.1s |

### 3.4 longtask 对比（判据口径：longtask dur p50/p95）

| run | 桩 | longtask n | dur_p50 | dur_p95 | dur_max | over_uob_n | mean_maxdur_over_uob | 有效轮 |
|---|---|---|---|---|---|---|---|---|
| `B3P1ON`（ON） | 无 | **385** | **192.0** | **262.0** | 777.0 | 374 | 200.0 | 2/2 |
| `B3P1ABb2`（旧桩无效） | 未生效 | — | — | — | — | — | — | 2/2（非消融） |
| `B3P1ABf`（修正B生效） | 生效 | **6** | **150.0** | **164.8** | 169.0 | 3 | 144.3 | **0/2**（活动稀疏） |

### 3.5 判定

- **正式判定：当前不可判定（未取到干净、可比的消融轮）**。
- **指示性信号（强 caveat，不作定论）**：唯一 measure 真被消除（0.0%）的轮 `B3P1ABf`，其 longtask **未塌到零（p50 150ms / p95 165ms）**；相对 ON（192/262）降幅 ~22%~37%，与 measure 的 CPU 占比（27%~31%）同量级 ⇒ **提示 measure 是「显著的加法贡献项」，但非唯一杠杆；残余 ~150ms 为其它 React 提交工作**。但该轮 **n=6、活动稀疏、raf 被节流（1.2/s）**，**样本不足，不足以坐实**。
- **另一条路径的否定证据**：若 measure 是**唯一杠杆**，消除后 longtask 应塌到 ≪50ms；`B3P1ABf` 未塌（应作「杠杆」判定的反证倾向）。
- 结论待补：需一次 **env 健康 + 修正B桩生效 + valid rounds** 的消融轮（本轮尝试期间 env 抖动未给出该窗口）。

落盘：`runs\B3P1_ablation_compare.json`、`runs\B3P1ABb2\_analysis.json`、`runs\B3P1ABf\_analysis.json`

---

## 4. 枪4 —— 唤醒面（数据源 `runs\B3P1ST1Bb2\run_B3P1ST1Bb2.json.st1b_suite`，valid 2/2）

> `--st1b`；suite 用**合成 dispatch `updateOneBlock`** 直测「一次提交唤醒面」。

### 4.1 census（合成单提交）

| 观测量 | 值 |
|---|---|
| `n_commits` / `picked_kind` | 2 / `dispatch(target-mb)` |
| `sum_dur` | 62 |
| **`main_mb`（重渲染的 message block）** | **2 个**：`round_msg_11c4`、`msg_11c43ded80` |
| `main_mb_info`（schg=自身变化） | 目标 MB `round_msg_11` = 0, **1**（自订阅命中）；旁路 MB `msg_11c43ded` = 0,0 |
| `main_chain` | MB `round_msg_11`(schg=1) → MB `msg_11c43ded`(schg=0) → MC `msg_11c43ded` |
| **`main_root_ms` / `main_total`（单提交渲染总时）** | **58.2** |
| **`main_fibers`（目标提交内纤维量级）** | **2684** |
| `muts` / `mut_dt` | 34 / 103.8 |
| `main_self_top` | **Markdown 28.4**, Tooltip 12.5, Trigger 9.2, SessionItem 6.2, fn 5.7, Dropdown 5.7, styled.div 5.3, Draggable 3.5, MessageMenubar 3.4 |

### 4.2 `main_comps`（唤醒组件计数 top12）与 `main_dur`

| 组件 | 计数 | | 组件（按子树 dur） | ms |
|---|---|---|---|---|
| div | 310 | | div | 581.6 |
| styled.div | 187 | | tag10 | 319.9 |
| path | 166 | | styled.div | 188.6 |
| CSSVarRegister$1 | 113 | | Dropdown | 81.8 |
| DomWrapper$1 | 103 | | Trigger | 62.3 |
| fn | 100 | | Container | 58.4 |
| SingleObserver | 86 | | AgentChat | 58.2 |
| ResizeObserver | 86 | | ResizeObserver | 53.4 |
| StableMarkdownSegment | 84 | | SingleObserver | 51.1 |
| TriggerWrapper | 82 | | DomWrapper$1 | 48.9 |
| Trigger | 82 | | TriggerWrapper | 48.6 |
| svg | 76 | | Scrollbar | 48.4 |

### 4.3 各步（md / seg_ablation / idle_churn / burst_capacity）

- **`md`**：`plain6000` root 54.8（muts 36）；`mdheavy` root 60.9（muts **238**, mut_dt 228.5）；`base` root **85.2**（fibers 3575）。
- **`seg_ablation`**：`on` muts 263 / mut_dt 193.6 / root 65.2；`off` muts 994 / mut_dt 106.7 / root 62.9（**markdown 复杂度 = mut 数与 mut_dt 的放大器**，与设计 §3 一致）。
- **`idle_churn`**（无操作 8s）：31 commits，`root ≈ 0.2~0.6ms` ⇒ 空转提交廉价，58ms 属目标块渲染。
- **`burst_capacity`**：`fixed` n_muts 2160 / span 6494.6ms / gap_p95 **5.9ms** / gap_max 152.2ms / wall 7014.2ms；`a2_off` 近似（span 6512.8 / gap_max 162.3）；`fasttail_off` span **5576.1ms** / gap_max 114.6（lane 关后整体窗口缩短）。
- **`fasttail_probe`**：hits delta = 0（探针未命中该块）。

**枪4 判读**：一次状态提交的唤醒面 = **2 个 MB**（**扇出已收敛**，非全消息扇出）+ **~2684 fibers** + **~58ms** 渲染；组件热面以 `div/styled.div/path`（antd/图标/样式系统）+ `StableMarkdownSegment` 为主，`main_self_top` 头部 = **Markdown 28.4**。markdown-heavy 使 mut 数/DOM 写入大幅膨胀（238 vs 36）。

落盘：`runs\B3P1ST1Bb2\analysis_st1b.json`

---

## 5. 环境失败登记（如实，env 不可观测 ≠ 产品红/绿）

| # | 枪 | run/tag | 时间 | 现象 | 判定 |
|---|---|---|---|---|---|
| 1 | 枪2 | `B3P1AB` | 23:17 | `ENV-UNOBSERVABLE：rAF 节流 rate=1.0/s`（vis=visible/focus=true） | env，中止（非产品） |
| 2 | 枪2 | `B3P1ABb2` | 23:19 | valid 2/2，但**消融桩未生效**（native measure 31.45%） | **无效消融**（器械缺陷） |
| 3 | 枪2 | `B3P1ABc` | 23:29 | `DEAD_ROUND×2`（deltas=0）；守卫 kernel 4096 owner 漂移 | env（session/kernel 抖动） |
| 4 | 枪2 | `B3P1ABd` | 23:38 | `DEAD_ROUND×2`；**Renderer process crashed** x1 | env |
| 5 | 枪2 | `B3P1ABe` | 00:12 | `DEAD_ROUND×2`（r1 `D_ack`受理超时；r2 reply_len 2697 但 arr=1） | env |
| 6 | 枪2 | `B3P1ABf` | 00:27 | 桩**生效**（measure 0.0%）但活动稀疏（longtask n=6, raf 1.2/s） | 桩生效、工作负载受 env 影响（部分） |
| 7 | 枪2 | `B3P1ABg` | 00:41 | valid 1/2；`instrument_dump __missing__`；桩**未生效**（marker=0, measure 21.75%，疑轮内 reload 重置） | env/器械（不可用轮） |
| 8 | 枪4 | `B3P1ST1B` | 23:49 | `runtime-timeout`（`runtime_ports.json` cdp=null，boot >480s） | env |
| 9 | 枪4 | `B3P1ST1Bb2` | 00:01 | **valid 2/2**（env 恢复） | 有效 |

**共性 env 现象**：`dev_B3P1*.log` **所有轮**（含 valid 轮）均出现 `Eureka kernel provider ... model missing in kernel config; rewriting` ×2 + `Kernel config changed, restarting serve` ×2 ⇒ 共享核配置周期性重写/重启，间歇性打断轮内流（`D_ack`/`topic 切换导致新会话`）。该现象在 valid 与 dead 轮**同样出现**，故**不能单独解释** dead 轮。

**说明（重要，供主线程判断）**：修正 A（会话内 live 覆盖）3/3 死轮、修正 B（仪器内嵌桩）中 `B3P1ABf` 死轮而 `B3P1ABg` 得 valid 1/2——**「桩生效↔死轮」存在相关但机制未定**（第二会话/轮询/桩本身/环境均不可排除）。本会话不强行归因。

---

## 6. 器械变更登记（均在 `B3\` 证据域，零产品码；当前状态）

文件：`D:\eureka_agent\test_reports\f17_r4\d\r6\b3\p0\b3_run_one.py`

1. **保留原缺陷诊断**（注释）：原 `_profile_until` 文档级消融桩因「未 `Page.enable` + 跨会话隔离」从未生效。
2. **现行实现**：`main()` 中当 `B3_STUB_MEASURE=1` 时，向 `arm.INSTRUMENT_JS` **前缀**注入 `try{performance.measure=function(){};window.__b3_stub_measure=1;}catch(e){}`；`_profile_until` 回读 `window.__b3_stub_measure`（`_stub_marker`）与 profile `measure` self-time 作**器械自检**。
3. 已知局限：桩由 `arm.run` 单次注入，**轮内若发生 reload 会重置**（`B3P1ABg` 即此）；对「卡 reload」的场景需重注入（未实现）。

---

## 7. 待主线程决策（本会话无权拉起 GN-004；连续 env 失败已停手上报）

1. **枪2 判定**：正式 = **当前不可判定**（无干净消融轮）。指示性信号 = measure 为显著贡献项（~27%）但非唯一杠杆（消融后残余 ~150ms）——**样本不足**。
2. **是否补一轮干净消融**：需在 env 健康窗口重跑修正B桩（`B3_STUB_MEASURE=1`）直至 valid；或接受「不可判定」。
3. **共享核抖动**：`model missing in kernel config; rewriting` + `restarting serve` 周期性发生，建议排查/协调（可能影响所有 live 支线）。

---

## 附：本次产出物清单

- `runs\B3P1ON\analysis_measure_count.json`（枪1）
- `runs\B3P1ON\analysis_synth.json` + `cpu_synth.json`（枪3）
- `runs\B3P1ON\analysis_B3P1ON_p0.json`（ON longtask/H1）
- `runs\B3P1_ablation_compare.json`（ON vs AB 对比）
- `runs\B3P1ABb2\_analysis.json`、`runs\B3P1ABf\_analysis.json`（消融臂）
- `runs\B3P1ST1Bb2\analysis_st1b.json`（枪4 唤醒面）
- `b3_run_one.py`（器械修正B，现行状态）
