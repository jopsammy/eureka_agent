# F34-R12 Brief（小规模档定义 + 通过规则 + 设计基线）

> 四锚+note 已读（2026-11-12）。人类 R12 裁决：只授权一轮；先小规模 MDLT，未达即写报告停止；达则扩到大规模。
> **不重做 R11**；事实取 R11：single p50 317.8 / p95 693.4；B_render 204.0；store→commit 151.0；子组件 render+commit 136.5；P5 ROLLBACK；parent 725.3；identity 6/146。

## 1. 小规模档（取自 R10/R11 原文，不自造）

| 依据 | 原文事实 |
|---|---|
| `F02_TERMINATION_REPORT_ROUND10.html` 对照表 | `R5 299.0 475.0 467.0 … 8 F02_ROUND5_BRIEF single n=8` ⇒ **R5 小规模 = single，n=8** |
| `r10_1/wp6/R11_INPUT_PACKAGE.md` §11.4 / 接续拓扑 | 「授权窗口 → 起共享核/桥 + dev-45 → **先 single n≈8 插桩定性**」 |
| R6 档 | single n=22（已是中/大规模），**不作为小规模档** |

**R12 小规模定义（冻结）**：
- tier = **single**；
- **配对 A/B（ON=优化臂 / OFF=生产默认）**，交替顺序，**3 对 = 9 样本/臂**（≥8）；
- 判据：**ON 臂 single `D_total_click` p50 < 300ms** 且 A/B 有正向/不劣化（`ON−OFF ≤ 0` 或至少 ON p50 达标）、identity 可求值、无 DEFECT/TIMEOUT 超限；
- 同一轮允许 1 次「诊断跑」用于定位（不计入正式小规模结论），正式小规模跑 **只跑 1 次**；不通过即停。

## 2. 大规模档（仅当小规模通过才执行）

- 7 tier；每类 **n≥20**；B_render 四段（帧→renderer / stream→store / store→commit / commit→DOM）全量；
- 每片（一次 F40 调用/脚本调用）**≤300s**；单案 ≤120s；单步 ≤30s；stall 30s；
- 资源门 avail≥6144（起 dev 前复核；可 trim 空闲 working set，不降阈值）。

## 3. R12 设计基线（来自 R11 归因）

R11 已证：`store→commit` 151.0ms = 调度等待 10.4 + **宿主 render 体 0.5** + **子组件 render+commit 136.5**；`commit→DOM` 35.4。
⇒ 本轮只碰「子组件 render+commit」，并用新增模块12 插桩（`iso_start/end`、`canvas_start/end`、`shell_start/end`）先定位，再做定向优化。

## 4. 环境

- dev-51（vite 5224 / cdp 9384 / api 23384）；共享核 4096 / 桥 8770 只读 attach 不重启；23333 不碰；offset 51。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（经 r11 harness 运行器调用）。
