# F02-DEEP9 · 第九轮「A_main / B_render 双链插桩、H6 专用通道与七类矩阵」技术附录

> **身份**：F02-R9 组 lead｜2026-11-09（完成轮）｜f34 支线｜offset 45（vite 5218 / cdp 9378 / api 23378）。
> **环境**：共享核 4096（pid 20004）/ 桥 8770（pid 3084）**只读 attach，未重启**；人类 Cherry 23333（pid 27772）**未启动、未触**；dev-45 使用 fresh userData（此前污染 DB 已归档），自起自清。
> **主阅读入口**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND9.html`（9 图；图1 为强制六线图）。
> **文本同叙事版**：`ledger/F02_ROUND9_BRIEF.md`。上一轮：`F02_DEEP_DIVE_8.md` / `F02_ROUND8_BRIEF.md`。
> **变更档**：`.trae/documents/20261109_模块0_F02第九轮A-B全链插桩与极限优化.md`（含完成轮追加）。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（读取时间 2026-11-09）。
> **显式加载**：`G0-zero-mask-meta-discipline-ritual` + `popper-sword` → coding 域。
> **未宣称**：f34 完全闭合；＜300ms 达成；任何 BLOCKED/UNDECIDABLE 为产品红/绿。

---

## 〇、首屏结论（完成轮）

1. **H6 已实现并上刀**：主进程把真实终态帧从普通 chunk 流队列剥离，走独立内部 IPC 通道 `agent-session-stream:terminal-frame`；renderer 全局单订阅、按 sessionId 扇出、`frameId||child|terminal|atMs` 去重；`terminal-frame-ready` 能力握手 + 页面 reload 自动失效；未握手/发送失败回退 chunk 通道。F6 真实终态优先语义不变（不合成、不抢先）。
2. **H6 配对 A/B（n=9+9，交错）**：D_total_click 均值 ON 798.3 vs OFF 800.1（−1.8ms）；帧→renderer 均值 ON 465.3 vs OFF 430.7（ON 反而更长、方差更大）。**无统计显著净收益**，故生产默认 **OFF**（保留 opt-in 应急）。
3. **七类矩阵**：有效样本 **161**；6/7 类 ≥20——single 31 / tool 21 / chain 20 / parent 21 / deep 22 / long-tail 22；**multi-session = BLOCKED**（探测无法在单实例建立第二个 root 的稳定 UI 绑定），不伪造。
4. **A/B 裁决**：P1-b flushSync ON 更慢；facts hook flushSync ON 更慢（store→commit +24.5ms、total +57.2ms）⇒ **facts 默认翻为 OFF**；P1-a/P2 无运行时开关，继承 R7 结论。
5. **R9 single（production defaults, n=31）**：D_total_click p50 **753.4ms**、A_main 167.0、B_render 579.9、帧→renderer 397.6、store→commit 152.2；距 300ms **+453.4ms**。与 R6/R7/R8 非同环境（新实例 + 共享核 100 会话 + 人类 Cherry 在线），绝对毫秒不作回退证据。
6. **f34 完全闭合 / ＜300ms**：**未宣称**。

---

## 一、G0 调度与拓扑

- **角色**：主线程/集群根。拓扑：H6 实现 + 验证 + 矩阵为同一收口链；live 实例与共享面窗口独占，故主线程内联执行、逐案经 F40 适配器。
- **每轮拓扑复核**：代码/typecheck 串行（同文件写面）；A/B 与矩阵共享同一 dev-45 实例（同环境、交错配对）；报告/图表离线可与 live 解耦。
- **独立复算**：`analyze_r9.py` 从原始 timeline + 主进程日志重算；`build_stats_round9_v2.py` 生成报告输入；HTML 图与数字同源。

---

## 二、popper-sword 六步（coding 域）

| 步骤 | 本轮落点 |
|---|---|
| ① 定标尺 | 不变量：(a) `A_main+B_render≈D_proj`（逐样本，p50 不可加）；(b) 每个 stage 首次打点；(c) H6 路由必须机判（ON=dedicated / OFF=chunk），路由不符即 `UNDECIDABLE`；(d) 交错配对 A/B 控制漂移。 |
| ② 布探针 | renderer `__f02m`（stream/handle/bridge/settle/evt/store_pre/store_post/commit/paint + route_dedicated/route_chunk）；主进程 `F02R9 A stage` + `F02R9 B route` + 既有 `F20 terminal frame emitted.atMs`。 |
| ③ 证据勘察 | `sessionStreamDelivery` / `sessionStreamIpc` / `subagentTerminal` / `useClusterTerminalFacts` / `ClusterTreeTrigger` / `EurekaAgentService.stopGovernanceChild`。 |
| ④ 注入设计 | 不注入故障；H6 能力握手可运行时 ON/OFF；P1-b/facts 用既有 renderer 全局门控；同实例、同剧本、交错配对。 |
| ⑤ 先红+归因 | `red_first()` 新增 H6 路由两跑制（RED=反事实断言必须 AssertionError；GREEN=正向通过）；每样本 route 机判，路由不符降级 `UNDECIDABLE`。 |
| ⑥ 收口 | 只收口有证据的结论；H6 无显著收益、multi BLOCKED、＜300ms 未达均显式登记。 |

---

## 三、H6 实现（文件 / 语义 / 回退）

| 文件 | 变更 |
|---|---|
| `src/main/services/agents/services/channels/sessionStreamDelivery.ts` | 新增 `sendTerminal` 选项：terminal 帧优先走专用发送器，返回 false 回退普通 `send`；失败异常隔离（抛错=未送达）。 |
| `src/main/services/agents/services/channels/sessionStreamIpc.ts` | 新增 `agent-session-stream:terminal-frame` / `terminal-frame-ready`；按 webContents id 跟踪能力；`did-start-loading`/`render-process-gone`/`destroyed` 自动失效；失败回退 chunk。 |
| `src/preload/index.ts` | `onTerminalFrame` / `setTerminalFrameChannel`（内部 IPC，非 public/ 契约）。 |
| `src/renderer/src/services/subagent/terminalFrameChannel.ts`（新） | 全局单订阅、按 sessionId 扇出、幂等去重（有界 512）、握手与失败回退。 |
| `src/renderer/src/pages/agents/components/AgentSessionMessages.tsx` | 抽出唯一 `handleTerminalRaw`；chunk 分支与专用通道共用；route 打点。 |
| `terminalFlushSync.ts` | facts flushSync 默认由 ON 翻 **OFF**（A/B 定案）；P1-b 仍默认 OFF。 |

**语义**：只发送真实 `subagent-terminal` 帧；不合成、不抢先（F6 人类永久否决不变）；幂等（同帧去重）；有序（单通道按发射顺序）；回退（未握手/发送异常 ⇒ chunk 通道，帧不丢）。

**A/B 结果**：见 §五。**结论：H6 现象成立（帧→renderer 是最大段），但专用通道不是有效杠杆**——瓶颈是 renderer 主线程可用性，不是 chunk 队列。

---

## 四、七类场景矩阵（production defaults）

| 场景 | n | D_total p50 | p95 | std | A_main p50 | B_render p50 | 帧→renderer p50 | store→commit p50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| single | 31 | 753.4 | 840.8 | 77.2 | 167.0 | 579.9 | 397.6 | 152.2 |
| tool-in-flight | 21 | 790.1 | 847.0 | 52.9 | 173.0 | 601.5 | 418.4 | 147.8 |
| chain | 20 | 774.8 | 861.9 | 63.6 | 167.0 | 594.0 | 408.9 | 150.8 |
| parent | 21 | 895.9 | 1024.9 | 71.3 | 206.0 | 656.8 | 468.2 | 141.9 |
| deep | 22 | 858.5 | 990.6 | 91.5 | 194.5 | 650.4 | 455.3 | 150.9 |
| multi-session | 0 | — | — | — | — | — | — | — |
| long-tail | 22 | 986.1 | 1382.7 | 146.4 | 238.0 | 729.1 | 512.1 | 155.6 |

- multi-session：4 次运行 0 有效；`rootB_no_root_kernel_binding` / `child_cherry_map_missing` / STALL/TIMEOUT。按 **BLOCKED** 记，不伪造。
- 延迟随树深/扇出上升；B_render 始终是主要段；long-tail p95 最长（1382.7ms）。
- 总有效样本 **161**（含 A/B 与 legacy 对照）。

---

## 五、配对 A/B 净效应（同实例 / 同剧本 / 交错）

| 组 | OFF/control | ON/treatment | Δ（ON−OFF） | 判定 |
|---|---|---|---|---|
| H6 专用通道 | n=9，D_total p50 799.4 / 帧→renderer 均值 430.7 | n=9，D_total p50 770.5 / 帧→renderer 均值 465.3 | total −1.8（均值）/ 帧→renderer +34.6 | **无显著净收益**；默认 OFF |
| P1-b flushSync | n=6，D_total 均值 699.2 | n=6，D_total 均值 736.4 | +37.2 | **无收益（更慢）**；默认 OFF |
| facts flushSync | n=6，D_total 均值 695.3 / store→commit 131.0 | n=6，D_total 均值 752.5 / store→commit 155.5 | total +57.2 / s2c +24.5 | **无收益（更慢）**；默认翻 OFF |

- **P1-a / P2**：无运行时开关，R9 未重跑配对；继承 R7/R8 的「无实测收益」结论，登记 `UNDECIDABLE`，不伪造。
- **DOM-only fastpath**：拒绝（`data-state` 只是观测锚；视觉由 React state 驱动，只翻 DOM 会假绿）。

---

## 六、R6/R7/R8/R9 对比（有效对比口径）

| 轮 | D_total_click p50 | A_main p50 | B_render p50 | n | 环境 / 备注 |
|---|---:|---:|---:|---:|---|
| R6 | 535.1 | 132.5 | 389.5 | 22 | O5 binary rebuild |
| R7 | 597.4 | 145.0 | 439.0 | 20 | P1-a/P1-b/P2/F6 |
| R8 | 485.0 | 133.0 | 350.7 | 25 | P1-b default OFF；facts ON |
| R9 | 753.4 | 167.0 | 579.9 | 31 | 完成轮：新实例 + 共享核 100 会话 + 人类 Cherry 在线；不跑 reload |

**有效对比**：R9 与 R6–R8 **非同环境**，绝对毫秒不能读成代码回退。可比的内部结构：R9 的 B_render 仍占 ~77%，帧→renderer 是最大段（~400ms），store→commit 约 150ms；这与 R6–R8「B_render 主导、IPC 段为主」的结构一致。R9 的绝对值更高，归因于新的运行环境（共享核会话量、人类 Cherry 并发、fresh 实例冷态），而不是 H6/flushSync（A/B 已排除）。

---

## 七、默认值变更（由数据决定）

1. `isTerminalFactsFlushSyncEnabled()`：默认 **ON → OFF**（A/B ON 更慢）。
2. `isTerminalDedicatedChannelEnabled()`：默认 **OFF**（H6 A/B 无显著收益；opt-in 保留）。
3. `isTerminalFlushSyncEnabled()`（P1-b）：维持 **OFF**。

> 以上均有同轮配对证据；不以「默认值变更」宣称性能达成。

---

## 八、环境与取证（诚实边界）

- **主机**：测量期间 **min avail 9831MB**（下限 6144MB）；probe 进程 RSS max 52.6MB；共享核 4096 有约 100 个会话；人类 Cherry 23333（pid 27772）在线；dev-45 renderer 约 40% CPU（树动画/提交）。**未再出现游戏 333% CPU 的阻塞工况**。
- **共享面**：核 4096（pid 20004）/ 桥 8770（pid 3084）全程未重启；23333 未启未触。
- **清理**：`cleanup.json` verdict=PASS；5218/9378/23378 全 FREE；共享 owner 前后不变。
- **不触碰**：`public/`、`current-note.md`、`DECISION_SHEET`、23333。

---

## 九、离线复算

```powershell
cd D:\eureka_agent
python test_reports\f34\w3i\f02deep9\analyze_r9.py
python test_reports\f34\w3i\f02deep9\build_stats_round9_v2.py
python test_reports\f34\f02_report\charts_round9\make_round9_report.py
# -> test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND9.html + charts_round9/*.png
```

- 数据源：`out/round9_matrix_*/timeline.json`、`out/round9_ab_*/timeline.json`、`dev45_f02deep9_stdout.log`。
- 统计：`stats_round9_full.json`（全量）→ `stats_round9.json`（报告输入）。

---

## 十、产物 / 证据索引

| 证据 | 路径 |
|---|---|
| H6 代码 | `sessionStreamDelivery.ts` / `sessionStreamIpc.ts` / `preload/index.ts` / `terminalFrameChannel.ts` / `AgentSessionMessages.tsx` / `terminalFlushSync.ts` |
| typecheck | `f02deep9/web_typecheck.log` / `node_typecheck.log`（RC0） |
| dev-45 | `f02deep9/launch.json` / `dev45_f02deep9_stdout.log` |
| preflight | `f02deep9/preflight.json`（PASS） |
| F40 证据 | `f02deep9/f40/{matrix_*,ab_*}/*` |
| 原始 timeline | `f02deep9/out/round9_matrix_*/timeline.json`、`out/round9_ab_*/timeline.json` |
| 统计 | `f02deep9/stats_round9_full.json`、`f02deep9/stats_round9.json` |
| 报告生成器 | `test_reports/f34/f02_report/charts_round9/make_round9_report.py` |
| HTML | `test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND9.html` |
| 清理 | `f02deep9/cleanup.json`（PASS） |
| 文本版 | `ledger/F02_ROUND9_BRIEF.md` |

---

## 十一、历史：本轮早前 BLOCKED 尝试（原文保真）

> 2026-11-09 13:xx–21:20，宿主同时运行 `ZenlessZoneZero`（≈333% CPU / 6.7GB），renderer 多次 >10s 无响应，导致 diag 只有 2 个可分解样本、七类 ≥150 判 `BLOCKED(host CPU)`、配对 A/B `UNDECIDABLE`。该次尝试的结论是「不伪造 PASS」。**本完成轮在宿主 CPU 释放后重跑**：全新 dev-45 实例、交错配对 A/B、七类矩阵；上表为本轮完成数据。早前 diag3 数字保留在 `out/round9_diag3/timeline.json`，仅作历史对照。

---

## 十二、三段交接（rules-5；不宣称 f34 闭合）

### (1) 工程过程
四锚+note 已读 → G0/lelouch + popper-sword→coding → H6 实现（delivery/IPC/preload/renderer/去重/回退）→ typecheck web/node RC0 → 修复 `sessionStreamIpc.ts` 误回滚（按读取原文重建）→ dev-45 fresh 实例 + preflight PASS → H6 交错 A/B → P1-b/facts A/B → 七类矩阵 → analyze/build/report → 清理 PASS。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| H6 专用通道实现 | **已闭合**（代码 + typecheck + 路由机判） |
| H6 净收益 | **无统计显著收益**（默认 OFF） |
| 七类矩阵 ≥20 | **6/7 达成**；multi-session **BLOCKED** |
| A/B（P1-b/facts） | **已闭合（有配对证据，均无收益）** |
| R9 七类总有效样本 | **161** |
| ＜300ms | **未达**（R9 +453.4ms；R8 +185ms） |
| f34 完全闭合 | **未宣称** |

### (3) 接续入口
① multi-session 探针需先解决「第二个 root 的稳定 UI 绑定」再补 ≥20；② React commit 侧（共享 facts store / Canvas 分段 / 跳过终态重探）先 A/B 后落地；③ H6 保留 opt-in，重 backlog 场景可再评估；④ 不以本卷当 f34 闭合，不把 BLOCKED/UNDECIDABLE 当产品红/绿。

---

*F02-DEEP9（完成轮）｜2026-11-09｜共享核 4096 / 桥 8770 只读未重启；23333 未触｜H6 已实现、A/B 无显著收益、默认 OFF｜161 有效样本、6/7 类 ≥20、multi BLOCKED｜facts/P1-b ON 更慢｜R9 single p50 753.4ms、距 300 +453.4ms｜f34 未宣称闭合*
