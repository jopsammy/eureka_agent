# F02-ROUND8-BRIEF · F-02 终止链第八轮（D_proj 全链决战 · R8 live 已测）

> **身份**：F02-R8 组 lead｜2026-11-09｜f34 支线｜offset 45（vite 5218 / cdp 9378 / api 23378）。
> **性质**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND8.html` 的**文本同叙事版**；HTML 为主入口，本文件用于文本检索，数字一致。
> **环境（本轮）**：按 STARTUP **只起缺失面**——kernel guardian 4096（kernel pid 20004 / guard pid 8988 / lease state=ready, actualPort=4096）+ bridge 8770（pid 3084）；**不重启/替换在跑面**；**人类 Cherry 23333 未启未触**；dev-45 三口就绪；preflight **PASS**。avail ≈ 15–17GB。
> **技术附录**：`F02_DEEP_DIVE_8.md`。上一轮：`F02_ROUND7_BRIEF.md` / `F02_TERMINATION_REPORT_ROUND7.html`（顶部已加「已被 ROUND8 取代」）。
> **变更档**：`.trae/documents/20261109_模块0_F02第八轮Dproj渲染段攻坚.md`。
> **未宣称**：f34 完全闭合；＜300ms 达成；R8 净代码收益（剔除条件漂移后）；任何 UNDECIDABLE 为产品红/绿。

---

## 〇、30 秒总览

| 指标 | 数值 | 说明 |
|---|---|---|
| R8 live | **PASS（n=173）** | 七类各≥20、总≥150、不跑 reload；经 F40 唯一入口 |
| D_proj p50（总体） | **493.1 ms**（p95 564.3 / std 54.5） | R6 555.4 → R7 637.3 → **R8 493.1** |
| A_main（record→主进程帧） | **131.0 ms** | R6 137.0 → R7 166.0 → R8 131.0 |
| B_render（帧→UI） | **358.8 ms** | R6 411.4 → R7 475.1 → **R8 358.8**；占 72.8% |
| single D_total_click | **485.0 ms**（p95 534.9 / std 47.1） | R6 535.1 → R7 597.4 → **R8 485.0** |
| 距 ＜300ms（single） | **+185.0 ms** | R6 +235.1 / R7 +297.4 / R8 +185.0 |
| R8 较 R7 | D_proj −144.2 / A_main −35.0 / B_render −116.3 | 总降幅含**有利条件漂移** |
| R8 代码处置 | P1-b flushSync **默认 OFF** | env 可 opt-in 做同轮 A/B |
| f34 完全闭合 | **未宣称** | 七类 live PASS ≠ f34 闭合 |

**一句话**：R7 把收费站拆了，车流堵在隧道口（B_render）。R8 松开上一脚无证据的油门（P1-b flushSync → 默认 OFF）并实跑七类：**B_render 475.1→358.8、D_proj 637.3→493.1、single 点击→UI 597.4→485.0**。隧道口明显变宽，但仍约 359ms；距 300ms 还差 **+185.0**。由于 A_main 也从 166 降到 131（有利漂移），**降幅不能全归代码**；净代码效应仍待同轮 feature-off A/B，B_render 内部分账仍待插桩。

### 30 秒七问

1. **本轮目标**：按指令起缺失共享面后，实跑 R8 live 七类（各≥20、总≥150、不跑 reload），出 R8 报告并更新 R6-vs-R8 数字、三线同图、每轮 vs 300ms。
2. **做了什么**：起缺失共享面 + dev-45 + preflight PASS → F40 跑 15 个批次（7 主批 + 8 补批）→ 聚合 p50/p95/std + 日志拆 A_main/B_render（173/173 match）→ 更新 stats/analyze/report + 两份 ledger。
3. **改了什么（代码）**：沿用 R8 已落实现——`terminalFlushSync.ts`（新，纯门控）+ `subagentTerminal.ts`（re-export）+ `AgentSessionMessages.tsx`（默认普通 dispatch，opt-in 才 flushSync）。未改 public/current-note/DECISION_SHEET/契约/23333。
4. **R8 数字（实测）**：D_proj 493.1、A_main 131.0、B_render 358.8、single 485.0；各 tier D_proj p50 480.7–520.4。
5. **诚实归因**：R8 相对 R7 的 B_render −116.3ms，伴随 A_main −35.0ms（有利漂移；R7 时 A_main 是 +29 不利漂移）。故**总降幅是实测事实，代码净效应仍 UNDECIDABLE**（未做同轮 ON/OFF）。B_render 内部（排队 vs commit vs paint）仍 UNDECIDABLE（未插桩）。
6. **距 ＜300ms**：single +185.0；总体 D_total_click 497.5 → +197.5。结构化下界估 ≈90–150ms（物理可行未证）。
7. **下一步**：按 `R8_INSTRUMENTATION.md` 插桩把 ~359ms 切片定 H6 → P1-b/流式降载 feature-off A/B → 复测七类 → 再谈跨 300ms。**不得把本轮当 f34 闭合。**

---

## 一、这一轮做了什么（诚实清单）

| 项 | 状态 | 说明 |
|---|---|---|
| 启动缺失共享面（STARTUP） | 已做 | 仅起缺失的 kernel guardian 4096 + bridge 8770；记录 PID/lease/health；不重启在跑面；23333 未启未触 |
| dev-45 实例 | 已做 | offset 45 三口就绪；launch PID 树已记录 |
| preflight（v2） | **PASS** | 三源对账 + kernel/bridge health + provider + madoka=eureka + panel/textarea 就绪 |
| R8 live（七类各≥20） | **PASS** | n=173（single 25 / tool 27 / chain 27 / parent 25 / deep 24 / multi 21 / long-tail 24）；不跑 reload；F40 |
| p50/p95/std + 日志拆解 | 已做 | `stats_round8_live.json` / `log_decompose_round8_live.json`（173/173 frame match） |
| R8 报告/图表更新 | 已做 | 图1 三线同图（R8）；图2 每轮 vs 300ms；R6/R7/R8 对照 |
| B_render 内部插桩 | 未跑 | 协议已备；H6 仍 UNDECIDABLE |

---

## 二、D_proj 全链矩阵（摘要）

`核 abort 受理(t_record)` → `主进程 stopGovernanceChild(interrupt→confirm 50ms×N→发帧, A_main)` → `sessionStreamBus + IPC(webContents.send)` → `renderer onChunk(AgentSessionMessages)` → `handleSubagentTerminal(校验/桥接/整表扫描/逐块 dispatch/registry settle)` → `CustomEvent eureka:cluster-terminal` → `useClusterTerminalFacts.setFacts` → `buildHostClusterTree(stateOfChild)→layoutClusterTree` → `模块12 commit 写 data-state` → `t_ui`。

敏感点：S1 renderer 主线程可用性/terminal 序位（高，剩余最强 H6）> S2 整表重渲放大（高）> S3 handle 整表扫描（中）> S4 React commit（中）> S6 A_main（中，已降）> S5 IPC（低）> S7 轮询（低）> S8 flushSync（R8 已默认关）。

---

## 三、R8 七类统计（p50 / p95 / std）

| 场景 | n | D_proj p50 | p95 | std | A_main | B_render | B 占比 | R6 D_proj | R8−R6 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| single | 25 | 480.7 | 534.8 | 46.3 | 133.0 | 350.7 | 73.0% | 524.0 | −43.3 |
| tool-in-flight | 27 | 479.5 | 515.8 | 26.4 | 132.0 | 348.9 | 72.8% | 504.6 | −25.1 |
| chain | 27 | 483.1 | 551.0 | 50.1 | 131.0 | 351.6 | 72.8% | 562.3 | −79.2 |
| parent | 25 | 502.5 | 553.5 | 44.9 | 135.0 | 370.8 | 73.8% | 603.0 | −100.5 |
| deep | 24 | 490.7 | 564.3 | 51.5 | 107.5 | 364.5 | 74.3% | 546.4 | −55.7 |
| multi-session | 21 | 507.4 | 571.7 | 55.7 | 130.0 | 381.2 | 75.1% | 585.5 | −78.1 |
| long-tail | 24 | 520.4 | 676.2 | 77.7 | 147.0 | 373.6 | 71.8% | 658.0 | −137.6 |
| **汇总** | **173** | **493.1** | **564.3** | **54.5** | **131.0** | **358.8** | **72.8%** | **555.4** | **−62.3** |

> 说明：R6 D_proj 为 per-tier 复算 p50（n=22/22/22/21/17/12/8）；R8−R6 为该 tier 的 D_proj 差。single D_total_click：R6 535.1 / R7 597.4 / **R8 485.0**。

---

## 四、R6 → R7 → R8 对照与诚实归因

| 口径 | R6 | R7 | R8 | R8−R7 | R8−R6 |
|---|---:|---:|---:|---:|---:|
| D_proj p50 | 555.4 | 637.3 | **493.1** | **−144.2** | −62.3 |
| A_main p50 | 137.0 | 166.0 | 131.0 | −35.0 | −6.0 |
| B_render p50 | 411.4 | 475.1 | **358.8** | **−116.3** | −52.6 |
| single D_total_click | 535.1 | 597.4 | **485.0** | −112.4 | −50.1 |
| 距 300（single） | +235.1 | +297.4 | **+185.0** | −112.4 | −50.1 |

- **R7 反向**：对照段 A_main 137.0→166.0（+29.0）⇒ R7 条件整体**不利**漂移；B +63.7 不能全归代码。
- **R8 有利漂移**：A_main 166.0→131.0（−35.0）⇒ R8 条件**有利**漂移；B −116.3 中有一部分应归条件而非代码。
- **结论**：R8 总降幅是**实测事实**；**代码净效应 UNDECIDABLE**（未做同轮 P1-b ON/OFF A/B）；H2 仍结构证伪；H6（流式积欠）仍最强剩余假说、未取证。

---

## 五、R8 处置（沿用已落代码）

| 项 | R8 处置 | 回滚 |
|---|---|---|
| P1-b flushSync | **默认 OFF**（普通 dispatch） | `EUREKA_TERMINAL_FLUSH_SYNC=on` 或 `globalThis.__eureka_terminal_flush_sync=true` |
| P1-a delta 合批/terminal 优先 | 保留 | `EUREKA_STREAM_DELTA_FLUSH_MS=0` / `EUREKA_STREAM_TERMINAL_PRIORITY=off` |
| P2 subtreeActivity/memo | 保留 | 移除守卫/memo |
| F6 预终止让位 | 保留（语义正确） | 纯函数内联回退 |
| R8-OPT-2 插桩 | 协议已备、本轮未跑 | 只读探针 |
| R8-OPT-3 流式降载/越序 | proposal（未实现） | 需 budget/回归 |

---

## 六、实验（做了什么 / 没做什么）

| 实验 | 结果 | 状态 |
|---|---|---|
| 离线复算 R6/R7/R8 | identity 0.0ms；R8 173/173 frame match | **PASS（只读）** |
| 通道 A gate + 红先证 | gate PASS；红先证反事实 FAIL（非恒真） | **PASS** |
| typecheck:web | RC0 | **PASS** |
| live MDLT 七类（各≥20、总≥150、不跑 reload） | n=173 | **PASS** |
| B_render 内部插桩 | 未跑 | **UNDECIDABLE** |
| 同轮 P1-b ON/OFF A/B | 未跑 | **UNDECIDABLE** |

---

## 七、证据 / 复算 / 交接三值

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`。
- **证据**：`f02deep8/{stats_round8_live.json, aggregate_round8.py, log_decompose_round8_live.json, log_decompose_round8_live.py, stats_round8.json, analyze_round8.py, preflight.json, env_up_r8.json, launch.json, f40/**, round8_*/timeline.json, dev45_f02deep8_stdout.log, make_round8_report.py}`；基线 `f02deep7/{log_decompose.json, log_decompose_round7_live.json, stats_round7.json}` + `f02deep6/stats_round6.json`。
- **复算**：`python test_reports\f34\w3i\f02deep8\aggregate_round8.py` → `stats_round8_live.json`；`python ...\log_decompose_round8_live.py` → R8 拆解；`python ...\analyze_round8.py` → `stats_round8.json`；`python ...\make_round8_report.py` → HTML。
- **交接三值**：宏观拆解（A_main/B_render）**已闭合**；R8 live 七类 **PASS（n=173）**；B_render 内部/H6/P1-b 净代码效应 **UNDECIDABLE**；＜300ms **未达**；f34 **未宣称闭合**。

---

## 八、三段交接（rules-5）

- **(1) 工程过程**：按 STARTUP 起缺失共享面 → dev-45 → preflight PASS → F40 跑七类（15 批）→ 聚合 + 日志拆解 → 更新 stats/analyze/report → 本 BRIEF + DEEP8。
- **(2) 交接状态**：见 §七三值。
- **(3) 接续入口**：① 按 `R8_INSTRUMENTATION.md` 插桩定 H6；② P1-b/流式降载 feature-off A/B；③ 复测七类；④ 再谈 300ms。**不得**把本轮当 f34 闭合。

---

*F02-ROUND8-BRIEF｜2026-11-09｜按 STARTUP 起缺失共享面（4096 恢复，23333 未触）｜R8 live n=173（七类各≥20，不跑 reload）｜D_proj 493.1 = A_main 131.0 + B_render 358.8｜single 485.0（缺口 +185.0）｜较 R7：D −144.2 / B −116.3（含有利漂移）｜＜300ms 未达｜f34 未宣称闭合*
