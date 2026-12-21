# F02-DEEP8 · 第八轮「D_proj 全链决战 · R8 live 已测」技术附录

> **身份**：F02-R8 组 lead｜2026-11-09｜f34 支线｜offset 45（vite 5218 / cdp 9378 / api 23378）。
> **环境（本轮）**：按 STARTUP **只起缺失面**——kernel guardian 4096（kernel pid 20004 / guard pid 8988 / lease state=ready, actualPort=4096 / fallback.used=false）+ bridge 8770（pid 3084）；**不重启/替换在跑面**；**人类 Cherry 23333 未启未触**；dev-45 三口就绪；preflight **PASS**；avail ≈ 15–17GB。
> **主阅读入口**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND8.html`（ROUND7/6/5/base 顶部已加「已被 ROUND8 取代」横幅）。
> **文本同叙事版**：`ledger/F02_ROUND8_BRIEF.md`。上一轮：`F02_DEEP_DIVE_7.md` / `F02_ROUND7_BRIEF.md`。
> **变更档**：`.trae/documents/20261109_模块0_F02第八轮Dproj渲染段攻坚.md`。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（读取时间 2026-11-09）。
> **显式加载**：`G0-zero-mask-meta-discipline-ritual`（lelouch，主线程/集群根纪律）+ `popper-sword` → coding 域（对端 = IPC→renderer→Store→React→DOM 确定性渲染机制）→ `popper-sword-coding`。未加载 `rb-research-brief-quality`（HTML 沿用 R6 版式，人类指定蓝本）。

---

## 〇、首屏结论（诚实：哪些成立、哪些未达）

1. **启动与前置**：按 STARTUP 起缺失共享面（仅起缺失，不重启在跑面），记录 PID/lease/health；dev-45 + preflight **PASS**；23333 未启未触。
2. **R8 live 已测**：七类（single/tool/chain/parent/deep/multi/long-tail）各≥20、总 **n=173**、**不跑 reload**；经 F40 唯一入口；每案 ≤295s（whole ≤295s）。
3. **R8 数字（实测 p50）**：D_proj **493.1**、A_main **131.0**、B_render **358.8**（B 占 72.8%）；single D_total_click **485.0**。
4. **R6/R7/R8 对照**：D_proj 555.4 → 637.3 → **493.1**；A_main 137.0 → 166.0 → 131.0；B_render 411.4 → 475.1 → **358.8**。R8 较 R7：D −144.2 / A −35.0 / B −116.3。
5. **距 ＜300ms**：single +185.0（R6 +235.1 / R7 +297.4）；总体 D_total_click 497.5 → +197.5。**未达**。
6. **诚实归因**：A_main 亦从 166 降到 131（有利条件漂移）⇒ B −116.3 不能全归代码；**P1-b 净代码效应 UNDECIDABLE**（未做同轮 ON/OFF A/B）。
7. **不宣称**：f34 完全闭合、＜300ms 达成、B_render 内部分账、H6 成立。

---

## 一、方法（做了 / 没做）

### 1.1 做了

- 按 STARTUP 起缺失面：`u0_kernel_standalone`（guardian/lease）+ `u0_http_bridge`；`env_up_r8.py` 记录 pre/post 端口 owner、lease、healthz。
- `launch_dev45_r8.py`：offset 45 起 dev（`start_dev.py --no-kill`），记录 launcher/children/port_owners。
- `preflight_r8b.py`：复用 f02deep6 preflight（三源对账 + kernel/bridge health + provider + madoka=eureka + panel/textarea）→ PASS。
- `probe_round7.py`（dev-45）经 F40 跑七类：主批 `--samples 24 --case-deadline-s 260`，补批按缺口补足；不跑 reload。
- `aggregate_round8.py` → `stats_round8_live.json`（n/p50/p95/std，按 R7 aggregate 同口径）。
- `log_decompose_round8_live.py` → `log_decompose_round8_live.json`（A_main = t_frame_emit−t_record；B_render = t_ui−t_frame_emit；173/173 frame match）。
- `analyze_round8.py` → `stats_round8.json`（R6/R7/R8 复算 + 对照 + 假设 + 轮间漂移）。
- `make_round8_report.py` → 7 图 + 自包含 HTML（图1 三线同图；图2 每轮 vs 300ms）。

### 1.2 没做（及原因）

- **没有**跑 reload（按本轮任务要求）。
- **没有**做 P1-b 同轮 ON/OFF feature-off A/B ⇒ 净代码效应仍 UNDECIDABLE。
- **没有**跑 B_render 内部插桩（t_evt/t_store/t_commit/t_paint）⇒ H6 仍 UNDECIDABLE。
- **没有**改 `public/`、`current-note.md`、`DECISION_SHEET`、23333；**没有**重启共享核/桥。

---

## 二、R8 live 结果（七类，p50 / p95 / std）

| 场景 | n | D_proj p50 | p95 | std | A_main | B_render | B 占比 |
|---|---:|---:|---:|---:|---:|---:|---:|
| single | 25 | 480.7 | 534.8 | 46.3 | 133.0 | 350.7 | 73.0% |
| tool-in-flight | 27 | 479.5 | 515.8 | 26.4 | 132.0 | 348.9 | 72.8% |
| chain | 27 | 483.1 | 551.0 | 50.1 | 131.0 | 351.6 | 72.8% |
| parent | 25 | 502.5 | 553.5 | 44.9 | 135.0 | 370.8 | 73.8% |
| deep | 24 | 490.7 | 564.3 | 51.5 | 107.5 | 364.5 | 74.3% |
| multi-session | 21 | 507.4 | 571.7 | 55.7 | 130.0 | 381.2 | 75.1% |
| long-tail | 24 | 520.4 | 676.2 | 77.7 | 147.0 | 373.6 | 71.8% |
| **汇总** | **173** | **493.1** | **564.3** | **54.5** | **131.0** | **358.8** | **72.8%** |

- single D_total_click p50 **485.0**（p95 534.9 / std 47.1）；总体 D_total_click p50 **497.5**（p95 574.6 / std 57.0）。
- 恒等式：n=173，`|A_main+B_render−D_proj|` 最大 **0.0ms**；frame_matched 173/173。
- B_render 跨 tier ≈349–381ms（近常数），说明剩余主项是固定流水线而非树规模。

---

## 三、R6 → R7 → R8 对照与反向取证

### 3.1 总体对照

| 口径 | R6 | R7 | R8 | R8−R7 | R8−R6 |
|---|---:|---:|---:|---:|---:|
| D_proj p50 | 555.4 | 637.3 | **493.1** | −144.2 | −62.3 |
| A_main p50 | 137.0 | 166.0 | 131.0 | −35.0 | −6.0 |
| B_render p50 | 411.4 | 475.1 | **358.8** | −116.3 | −52.6 |
| single D_total_click | 535.1 | 597.4 | **485.0** | −112.4 | −50.1 |
| 距 300（single） | +235.1 | +297.4 | **+185.0** | −112.4 | −50.1 |

### 3.2 分 tier D_proj（R6 / R7 / R8 p50）

| 场景 | R6 | R7 | R8 | R8−R6 | R8−R7 |
|---|---:|---:|---:|---:|---:|
| single | 524.0 | 595.0 | 480.7 | −43.3 | −114.3 |
| tool-in-flight | 504.6 | 642.6 | 479.5 | −25.1 | −163.1 |
| chain | 562.3 | 641.2 | 483.1 | −79.2 | −158.1 |
| parent | 603.0 | 680.4 | 502.5 | −100.5 | −177.9 |
| deep | 546.4 | 637.2 | 490.7 | −55.7 | −146.5 |
| multi-session | 585.5 | 676.0 | 507.4 | −78.1 | −168.6 |
| long-tail | 658.0 | 589.3 | 520.4 | −137.6 | −68.9 |

> 注：R7 值取 stats_round7 的 D_proj p50；R8 为本轮实测。

### 3.3 反向/漂移取证

- **R7 反向**：对照段 A_main 137.0→166.0（+29.0，×1.212）⇒ R7 条件整体**不利**漂移；B +63.7 不能全归代码。
- **R8 有利漂移**：对照段 A_main 166.0→131.0（−35.0）⇒ R8 条件**有利**漂移；B −116.3 中有一部分应归条件。
- **结论**：R8 总降幅是实测事实；**代码净效应 UNDECIDABLE**（未隔离）。H2 仍结构证伪；H4（漂移）为必要项但非独占；H6（流式积欠）是剩余最强假说、未取证。

---

## 四、R8 代码（沿用已落实现，低风险可逆）

### 4.1 变更

- `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFlushSync.ts`：纯函数 `isTerminalFlushSyncEnabled()`，零依赖；默认 **OFF**。
- `subagentTerminal.ts`：`export { isTerminalFlushSyncEnabled } from './terminalFlushSync'`。
- `AgentSessionMessages.tsx`：终态帧默认只传 `{dispatch,getState}`（普通 dispatch）；仅 opt-in 时附加 `flushSync`。
- opt-in = `EUREKA_TERMINAL_FLUSH_SYNC=on` 或 `globalThis.__eureka_terminal_flush_sync=true`（每帧求值，page 内可 A/B，无需 reload）。

### 4.2 验证

| 项 | 结果 | 证据 |
|---|---|---|
| gate 测试（F40） | PASS（2.6s，exit 0） | `f02deep8/r8_tests/flushsync_gate/**` |
| 红先证（反事实「默认 ON」） | FAIL（AssertionError）⇒ 判据非恒真 | `f02deep8/r8_tests/flushsync_redfirst/**` |
| typecheck:web（tsgo） | RC 0 | 本轮命令输出 |
| R8 live | 七类 n=173 | `f02deep8/f40/**` + `round8_*/timeline.json` |

### 4.3 解释边界

R8 live 显示默认 OFF 后 B_render 显著下降（475.1→358.8），方向与「flushSync 同步阻塞」假设一致；但 A_main 亦下降（有利用条件漂移），且未做同轮 ON/OFF，故**不把总降幅全归代码**，净代码效应保持 UNDECIDABLE。

---

## 五、R8 插桩协议（下一刀，本轮未跑）

详见 `test_reports/f34/w3i/f02deep8/R8_INSTRUMENTATION.md`。核心：`t_stream/t_evt/t_store/t_commit/t_paint/t_dom`；判读：

- `t_stream−t_frame_emit` 大 ⇒ H6（流积欠/主线程忙）⇒ 流式降载/越序快道；
- `t_commit−t_store` 大 ⇒ React 提交主项 ⇒ selector/memo/分段；
- `t_evt−t_stream` 大 ⇒ handleSubagentTerminal 整表扫描/导入主项。

本轮未跑（任务只要求七类 live）；下一轮先 single n≈8 定性再分账。

---

## 六、离线复算（可复算、诚实边界）

```powershell
cd D:\eureka_agent
python test_reports\f34\w3i\f02deep8\aggregate_round8.py         # -> stats_round8_live.json
python test_reports\f34\w3i\f02deep8\log_decompose_round8_live.py # -> log_decompose_round8_live.json
python test_reports\f34\w3i\f02deep8\analyze_round8.py            # -> stats_round8.json
python test_reports\f34\w3i\f02deep8\make_round8_report.py        # -> HTML + charts
```

- 恒等式：R6 124/124、R7 157/157、R8 173/173，`|A_main+B_render−D_proj|` 最大 **0.0ms**。
- 统计口径：`aggregate_round8.py` 与 R7 aggregate 同口径（p95 取最近秩）；`analyze_round8.py` 的 mm() 用线性插值分位。headline 采用 `stats_round8_live.json`。

---

## 七、产物 / 证据索引

| 证据 | 路径 |
|---|---|
| 启动（缺失面） | `f02deep8/env_up_r8.json` + `kernel_up_r8.log` + `bridge_up_r8.log` |
| dev-45 launch | `f02deep8/launch.json` + `dev45_f02deep8_stdout.log` |
| preflight | `f02deep8/preflight.json`（PASS） |
| F40 live 证据 | `f02deep8/f40/{single,single_b,tool,tool_b,chain,chain_b,parent,parent_b,deep,deep_b,multi,multi_b,multi_c,longtail,longtail_b}/**` |
| 原始 timeline | `f02deep8/round8_{single,single_b,tool,tool_b,chain,chain_b,parent,parent_b,deep,deep_b,multi,multi_b,multi_c,longtail,longtail_b}/timeline.json` |
| 聚合 | `f02deep8/aggregate_round8.py` → `stats_round8_live.json` |
| 日志拆解 | `f02deep8/log_decompose_round8_live.py` → `log_decompose_round8_live.json`（173/173） |
| 复算汇总 | `f02deep8/analyze_round8.py` → `stats_round8.json` |
| 报告生成器 | `f02deep8/make_round8_report.py` |
| HTML 主入口 | `test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND8.html` |
| 图表 | `test_reports/f34/f02_report/charts_round8/**`（7 图；fig1 三线同图，fig2 每轮 vs 300ms） |
| 文本版 | `ledger/F02_ROUND8_BRIEF.md` |
| 本卷 | `ledger/F02_DEEP_DIVE_8.md` |
| 变更档 | `.trae/documents/20261109_模块0_F02第八轮Dproj渲染段攻坚.md` |

---

## 八、三段交接（rules-5；不宣称 f34 闭合）

### (1) 工程过程
四锚+note 已读 → 起缺失共享面（kernel+bridge）+ dev-45 + preflight PASS → F40 跑七类（15 批，n=173，不跑 reload）→ aggregate + log_decompose（173/173）→ analyze（R6/R7/R8）→ 报告/图表 → 本卷 + BRIEF。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| 共享面/实例启动与前置 | **已闭合（PASS）** |
| D_proj 宏观拆解（A_main/B_render，R6/R7/R8） | **已闭合（恒等 0.0ms）** |
| R8 live（七类各≥20、总≥150、不跑 reload） | **PASS（n=173）** |
| B_render 内部 IPC vs commit vs paint | **UNDECIDABLE**（插桩未跑） |
| P1-b flushSync 净代码效应 | **UNDECIDABLE**（无同轮 ON/OFF A/B） |
| H6 流式积欠 | **UNDECIDABLE**（最强剩余假说） |
| ＜300ms 点击→UI | **未达**（single 485.0，缺口 +185.0） |
| f34 完全闭合 | **未宣称** |

### (3) 接续入口
① 按 `R8_INSTRUMENTATION.md` 插桩定 H6；② 依判因做 P1-b / 流式降载 feature-off A/B；③ 复测七类确认；④ 再谈是否跨 300ms。**不得**把本卷当 f34 闭合。

---

*F02-DEEP8｜2026-11-09｜按 STARTUP 起缺失共享面（4096 恢复，23333 未触）｜R8 live n=173（七类各≥20，不跑 reload）｜D_proj 493.1 = A_main 131.0 + B_render 358.8｜single 485.0（缺口 +185.0）｜较 R7：D −144.2 / B −116.3（含有利漂移）｜＜300ms 未达｜f34 未宣称闭合*
