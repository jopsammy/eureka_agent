# F02-DEEP7 · F-02 终止链第七轮「D_proj 全链拆解」技术附录

> **身份**：F02-EXTREME7 组 lead｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378）｜共享核 4096（PID 30504）· 桥 8770（PID 25644）· 人类 Cherry 23333（PID 6776）**均未重启、未触**。
> **主阅读入口**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND7.html`（ROUND1–6 与 base HTML 顶部已加「被 ROUND7 取代」横幅）。
> **文本同叙事版**：`ledger/F02_ROUND7_BRIEF.md`。上一轮：`F02_ROUND6_BRIEF.md` / `F02_DEEP_DIVE_6.md`。
> **变更档**：`.trae/documents/20261109_模块0_F02第七轮Dproj拆解与渲染段定位.md`。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（读取时间 2026-11-09）。
> **显式加载**：`G0-zero-mask-meta-discipline-ritual`（lelouch）——本轮为**只读审计 + 报告**，未做产品代码改动；命中对象是**自建指标**，故数字全部回链原始日志/样本，独立复算脚本随文；最终判定交 lead / GN-004 复核（自算 ≠ 独立验证）。

---

## 〇、首屏结论（诚实：哪些成立、哪些未达）

1. **D_proj 已可拆成两段，且瓶颈在渲染层**（R7 新结论，基于 R6 原始数据逐样本再拆解，n=124）：
   - `D_proj` p50/p95 = **555.4 / 693.0 ms**
   - `A_main`（`t_frame_emit − t_record`，主进程停止确认 + 发射终态帧）p50/p95 = **137.0 / 194.5 ms**
   - `B_render`（`t_ui − t_frame_emit`，IPC→renderer→React commit→DOM）p50/p95 = **411.4 / 536.3 ms**
   - 渲染段占比 ≈ **74%**。
2. **主进程侧已不是主战场**：R6 的 O1/O2/O3/O5 已把停止链压到 ~137ms（约 1–3 个 50ms 确认轮询 + 发帧）；继续压最多再省 ~100ms。
3. **渲染段在最小场景也≈390ms**：single（小树）`B_render` p50 = 389.5ms；deep/parent/multi/long-tail 为 417/450/465/466ms（随场景微增，但常数底座 ≈390ms）。⇒ 不是「树越大越慢」，而是渲染路径上的**近常数开销**。
4. **排除了「record 推送晚」**：single 样本中，级联收尾（≈record 落 store 推送）后 DOM 仍迟 ~370–508ms（见 §四）。最后一个主进程信号早已发出，剩下确为渲染层。
5. **＜300ms 点击→UI：未达**（R6 seven-tier p50 508.6–635.1ms；R7 未取新样本，总时未变）。
6. **本轮不宣称**：＜300ms 达成、f34 完全闭合、七类 PASS、任何产品代码已被本轮优化。R7 交付的是**定位**与**可执行优化分叉**，不是 PASS。
7. **未决**：`B_render` 内部「IPC 投递」vs「React commit / 主线程占用」的比例——需 R7 live 插桩（探针已给出精确挂点，见 §七）。

---

## 一、方法（可复算、诚实边界）

### 1.1 本轮做了什么（且没有做什么）

- **做了**：把 R6 的原始 `timeline.json`（逐样本 `t_record / t_kernel / t_ui / child_cherry / child_kernel`）与 R6 的 **dev-45 主进程 stdout 日志**（`F20 terminal frame emitted` 的 `atMs`、`P2 stopGovernanceChild invoked`、`subtree cascade completed`）对齐，逐样本拆出 `A_main / B_render`。
- **没做**：**没有启动新 dev 实例、没有取新的 live 样本、没有改任何产品代码、没有重建 binary、没有重启共享核/桥**。R7 数字是**对 R6 证据的再拆解**（same data, finer split），不是新基线。

### 1.2 数据源与对齐

| 源 | 路径 | 用途 |
|---|---|---|
| R6 主进程 stdout | `test_reports/f34/w3i/f02deep6/dev45_f02deep6_stdout.log`（60.7MB） | `t_frame_emit`（atMs）、`t_stop_invoke`、`t_cascade_done` |
| R6 逐样本 | `test_reports/f34/w3i/f02deep6/round6_*/timeline.json` | `t_record`（核 abort 受理戳）、`t_ui`（DOM 翻转）、child ids |
| R6 统计 | `test_reports/f34/w3i/f02deep6/stats_round6.json` | 七类 p50/p95 对照 |

- 对齐键：`childSessionId`（cherry id）或 `childKernelSessionId`（核 id）；帧取「`atMs ≥ t_record` 且距 `t_record` 最近」的一条。
- 时钟：日志内层高精度戳 `HH:MM:SS.mmm` 与帧 `atMs` 标定统一偏移后转 epoch（偏移取中位；日志/样本同机同会话）。
- 解析量：**frames=336 / stops=172 / cascades=172**；匹配上的有效样本 **124**（single 22 / tool-in-flight 22 / chain 22 / parent 21 / deep 17 / multi-session 12 / long-tail 8）。
- **披露**：deep/multi/long-tail 本轮只用了单目录（非 R6 headline 的 `_b` 合并批），故 n 偏小；但 single/chain/parent 的 `D_proj p50` 与 R6 headline **逐字吻合（524.0 / 562.3 / 603.0）**，证明拆解口径与 R6 一致。

### 1.3 复算

```powershell
cd D:\eureka_agent\test_reports\f34\w3i\f02deep7
python log_decompose.py        # -> log_decompose.json
python make_round7_report.py   # -> F02_TERMINATION_REPORT_ROUND7.html
```
- `log_decompose.py` 只读；断点/缺失显式计数（`frame_matched`），不静默跳过。
- 恒等式校验：`A_main + B_render = D_proj`（逐样本成立，`t_frame_emit` 同时减/加抵消）。

---

## 二、D_proj 全链的「理想链」与「实测落点」

### 2.1 理想链（代码锚点）

```
[核] abort 受理 → 写 task part cancelReason.terminal.confirmedAt        = t_record
      │
[主] stopGovernanceChild: interrupt → confirm loop(50ms×N, mirror fast-path) → final
      │  → emitChildTerminalFrame(terminalProjection.confirmedAt)        = t_frame_emit
      │      └─ sessionStreamBus.publish(parentChannel)
[主] sessionStreamIpc: sendToMainWindow → webContents.send(AgentSessionStream_Chunk)
      │      （onTerminalRecordProduced 另发 AGENT_SESSION_STREAM_TERMINAL_RECORD）
      ▼
[渲染] AgentSessionMessages.onChunk → isSubagentTerminalRawValue
      │  → handleSubagentTerminal → bridgeTerminalFrameFact → dispatchEvent('eureka:cluster-terminal')
      ▼
[渲染] useClusterTerminalFacts.onTerminal → setFacts / subagentStateRegistry.settleFromEvidence
      ▼
[渲染] ClusterTreeTrigger vm = buildClusterTree(stateOfChild) → layoutClusterTree
      ▼
[渲染] ClusterTreePanel → ClusterTreeIso → [data-cluster-node].data-state = cancelled/failed   = t_ui
```

### 2.2 实测落点（p50）

| 段 | 定义 | p50 | 占 D_proj | 说明 |
|---|---|---:|---:|---|
| `A_main` | `t_frame_emit − t_record` | **137.0** | ~25% | 停止确认轮询（50ms/拍）+ 发帧 |
| `B_render` | `t_ui − t_frame_emit` | **411.4** | ~74% | IPC 投递 + 事件 + React commit + DOM |
| **`D_proj`** | `t_ui − t_record` | **555.4** | 100% | — |

> 结论：**帧已经发出去了，DOM 还慢 ~0.4s**。这不是主进程停止链的问题，是投影末端（渲染层）的问题。

---

## 三、七类拆解表（R7；p50 ms）

| 场景 | n | D_proj | A_main | B_render | A_main std | B_render std | R6 D_total_click p50/p95 |
|---|---:|---:|---:|---:|---:|---:|---|
| single | 22 | 524.0 | 132.5 | **389.5** | 23.6 | 38.0 | 535.1 / 608.3 |
| tool-in-flight | 22 | 504.6 | 121.0 | **384.4** | 22.4 | 21.9 | 508.6 / 584.3 |
| chain | 22 | 562.3 | 141.5 | **416.4** | 16.7 | 26.2 | 569.9 / 630.2 |
| parent | 21 | 603.0 | 166.0 | **450.5** | 27.6 | 107.6 | 614.0 / 835.7 |
| deep | 17 | 546.4 | 109.0 | **417.0** | 34.7 | 70.1 | 546.7 / 669.7 |
| multi-session | 12 | 585.5 | 137.0 | **465.1** | 29.8 | 27.4 | 615.3 / 672.6 |
| long-tail | 8 | 658.0 | 190.0 | **465.9** | 30.8 | 87.3 | 635.1 / 773.9 |

- `B_render` 的跨场景幅度：**384–466ms**，最小与最大差 ~82ms；说明**场景复杂度只解释小头，主体是常数开销**。
- `A_main` 与场景弱相关（109–190ms），主要由确认轮询拍数与桥 RTT 决定。

---

## 四、证伪：为什么不是这几个常见解释

以 single 样本 idx0 为例（与 R6 headline single p50 完全一致）：

```
t_record          = 1794185611304  (08:53:31.304)
t_stop_invoke     = 1794185611303  (+  -1ms, 同刻)
t_frame_emit      = 1794185611471  (+ 167ms)      [A_main]
t_cascade_done    = 1794185611498  (+ 194ms from record, +27ms from frame)
t_ui (DOM flip)   = 1794185612006  (+ 702ms from record, +535ms from frame; +508ms from cascade)
```

| 假说 | 判据 | 结果 |
|---|---|---|
| 「record 推送晚，所以 UI 等 record」 | 级联收尾≈record 落 store 推送；其后 DOM 仍迟 508ms | **证伪**（不是 record 晚） |
| 「swapHold / 动画 hold 延后状态」 | `swapHold.ts` 已移除 hold（`SWAP_HOLD_MAX_MS` 仅保留导出注释）；`data-state` 直接取 `node.state` | **证伪** |
| 「树规模导致投影慢」 | single 小树 B_render≈390ms，与 deep 只差 ~28ms | **证伪**（非规模主因） |
| 「主进程停止仍慢」 | A_main 仅 137ms，且 R6 已 O5 切除 250ms | **证伪**（已非主项） |
| 「N13 终态被 stale 活动压回 running」 | `runStateFromOwnActivityGuarded` + `TERMINAL_FACT_ACTIVITY_GRACE_MS=2000` 守卫已挡 2000ms 静默窗 | **已缓解**（残余需 live 测） |

**剩余最强假说（P1，未判）**：`B_render ≈ 400ms` 的近常数，指向 **IPC 投递排队** 或 **React commit 被主线程其他工作推迟**（abort 时尾随的 text-delta 流 / 大消息列表渲染 / 动画 rAF）。两者对「事件到达即 commit」都敏感，但对「事件本身到达晚」不敏感——需插桩区分，见 §七。

---

## 五、物理下限与距目标

- 现测：`点击→UI` ≈ `D_click(25–35) + D_abort(36) + D_record(−27) + D_proj(555)` ≈ **590ms**（single p50 口径 535ms，含抽样差异）。
- 下界估算（下界，不是承诺）：
  - 核 abort：~36ms（已有实测，难再压）。
  - 主进程确认：事件驱动可望从「2–3 拍×50ms」降到「1 拍/事件即回」≈ **10–50ms**。
  - 渲染 commit：IPC ~5–10ms + 至少 1 帧 ~16ms ≈ **25–50ms**（若 400ms 是排队/抢占问题则可接近此值）。
  - ⇒ **结构化下界 ≈ 90–150ms**。**＜300ms 物理可行**，但完全取决于能否解释并消除那 ~400ms 渲染段。
- 距 300ms 缺口：single ≈ 235ms；七类 208–335ms 区间。

---

## 六、优化分叉（proposal；本轮未实现产品改动）

> 全部按「低风险、可回退、不违反 F6（永久否决抢先终态帧）」排序。**均需 R7 live 复测方可宣称收益。**

1. **优先级投递（P1-a）**：终态帧/record 走带外快道，避免排在 text-delta 洪泛之后。候选：
   - 主进程对终态帧/record 使用独立 `webContents.send` 通道（record 通道已存在）并**先于**同批 delta 发送；或对 session 流做 **delta 合并/降频**（每 ~16ms 一批），减少 IPC 消息数与渲染端队列深度。
   - 风险：改变流时序需回归消息渲染；低（通道已分离时几乎零语义变化）。
2. **提交优先级（P1-b）**：终态事件到达时**同步 commit**（在 `eureka:cluster-terminal` 监听内以 `flushSync` 包住 `setFacts`；或用 `useSyncExternalStore` 的紧急更新），抢占被推迟的重渲染。风险：`flushSync` 误用告警/嵌套更新；需 guard + 单测。
3. **渲染降载（P2）**：`buildClusterTree + layoutClusterTree` 的 memo 边界与 `stateOfChild` 依赖复核；避免无关 tick（1s/2s 轮询）触发整树重算。风险低。
4. **fast path（P3，谨慎）**：事件到达即对既有 `[data-cluster-node]` 直接写 `data-state/data-cluster-terminated`（并由 React 后续 commit 归位）。**前提**：必须同时驱动真实视觉（CubeNode 的 state），**不得只改测量属性**，否则等于把测量做绿——违反「不伪造 PASS」。本轮**不采用**，仅登记为探索项。

---

## 七、R7 live 插桩协议（待跑；已给精确挂点）

目标：把 `B_render` 再拆成 `IPC 投递` / `事件派发` / `React commit`，判定 P1-a 还是 P1-b。

**探针侧（不改产品，改 `probe_round7.py` 的 `OBS_MULTI` JS）**：

```js
// 在安装 MutationObserver 的同时，记录渲染侧事件到达时刻
window.__f02.evt = window.__f02.evt || {};
window.addEventListener('eureka:cluster-terminal', function(e){
  var id = e && e.detail && e.detail.id;
  if (id && window.__f02.evt[id] == null) {
    window.__f02.evt[id] = performance.timeOrigin + performance.now();
  }
});
window.addEventListener('eureka:session-terminal', function(e){
  var id = e && e.detail && e.detail.id;
  if (id && window.__f02.evt2[id] == null) {
    window.__f02.evt2[id] = performance.timeOrigin + performance.now();
  }
});
```

然后在 `chk`/`READ_MULTI` 里输出 `evt / evt2`，并记录 `[data-terminal-record="true"]` 首次出现时刻 `recAt`。判读：

- `t_evt − t_frame_emit` = **IPC 投递延迟**（若大 ⇒ P1-a：流队列积压）。
- `t_ui − t_evt` = **事件→React commit 延迟**（若大 ⇒ P1-b：渲染抢占）。
- `t_recAt − t_frame_emit` = record 推送相对帧的投递差（验证是否同队列）。

**主进程侧（env 门控，可选）**：在 `emitTerminalRecord` 增加一条 `atMs` 日志（当前无），与 `emitChildTerminalFrame` 的 `atMs` 对照；默认关，避免污染。

**跑法与墙**：一律经 `test_reports/_harness/test_entry_adapter.py`；单案 ≤120s、整轮 ≤300s、stall 30s；offset 45；跑后精确清理自启 PID/端口，核 4096 / 桥 8770 / 23333 只读不重启。

---

## 八、产物 / 证据索引

| 证据 | 路径 |
|---|---|
| 拆解脚本 | `test_reports/f34/w3i/f02deep7/log_decompose.py` |
| 拆解结果 | `test_reports/f34/w3i/f02deep7/log_decompose.json` |
| 报告生成脚本 | `test_reports/f34/w3i/f02deep7/make_round7_report.py` |
| 旧轮横幅脚本 | `test_reports/f34/w3i/f02deep7/mark_superseded.py` |
| HTML 主入口 | `test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND7.html` |
| 图表 | `test_reports/f34/f02_report/charts_round7/`（内嵌 data URI） |
| 文本简报 | `ledger/F02_ROUND7_BRIEF.md` |
| 本卷 | `ledger/F02_DEEP_DIVE_7.md` |
| 变更档 | `.trae/documents/20261109_模块0_F02第七轮Dproj拆解与渲染段定位.md` |
| 数据源 | `f02deep6/dev45_f02deep6_stdout.log`、`round6_*/timeline.json`、`stats_round6.json` |

---

## 九、三段交接（rules-5；不宣称 f34 完全闭合）

### (1) 工程过程
四锚 + DEEP6/ROUND6 已读 → 只读审计 R6 日志与样本 → `log_decompose.py` 逐样本拆出 A_main/B_render（124 匹配，恒等式成立）→ `make_round7_report.py` 生成 4 图 + 自包含 HTML → 旧三版 HTML 加取代横幅 → 写本卷 + BRIEF + 变更档 → 四锚 append。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| D_proj 宏观拆解（A_main / B_render，n=124） | **已闭合（只读复算）** |
| 瓶颈重定位（渲染段主导） | **已闭合（证据支持）** |
| 「record 推送晚 / swapHold / 树规模」等假说 | **已证伪** |
| `B_render` 内部 IPC vs commit 比例 | **UNDECIDABLE（需 R7 live 插桩）** |
| ＜300ms 点击→UI | **未达** |
| 产品代码优化（P1-a/P1-b/P2） | **未实现（proposal）** |
| R7 live 新样本（≥150） | **未跑**（本轮为 R6 数据再拆解） |
| f34 完全闭合 | **未宣称** |

### (3) 接续入口
① 跑 §七 插桩协议（R7 live，先 single 小样本定性 IPC vs commit）；② 依判因落 P1-a 或 P1-b（低风险，各配红先证）；③ 以 R6 量化级复测七类；④ 若仍不足再评估 P2/P3（P3 严禁只改测量属性）。**不得**把本轮拆解当 &lt;300ms 达成；不得据本卷宣称 f34 闭合；不得把「已拆解」写成「已优化」。

---

*F02-DEEP7｜2026-11-09｜dev-45 offset45（共享核 4096/30504、桥 8770/25644、23333/6776 均未重启未触）｜只读审计：124 有效样本 + R6 主进程日志再拆解｜D_proj p50 555.4 = A_main 137.0 + B_render 411.4｜渲染段主导｜＜300ms 未达｜f34 未宣称闭合*

---

## 十、R7b live 回填（2026-11-09 续跑；**取代 §〇/§三 中「R7 未取新样本」的旧口径**）

> 本节为断电恢复后的续跑结果。上文 §〇–§九 是 **R7 只读拆解**（基于 R6 数据）；本节是 **R7b 实跑**：先落 P1-a/P1-b/P2/F6，再取新 live 样本。两段并存，不静默改写。

### 10.1 环境恢复

- 断电后实测：共享核 4096 / 桥 8770 / 人类 Cherry 23333 **全部 DOWN**。
- 按 STARTUP 只启动**缺失**的共享面：kernel guardian **PID 8072** → 核 **PID 26016**（lease `state=ready` / `actualPort=4096` / `generation=1`）、桥 **PID 22904**（8770，`/healthz` 200）。**未重启、未替换任何已在运行的共享面**；23333 未启动（人类 Cherry，未触）。
- 证据：`test_reports/f34/w3i/f02deep7/env_up_r7.json`。

### 10.2 R7b 实现（已落，非 proposal）

| 项 | 文件 | 验证（经 F40 adapter） |
|---|---|---|
| P1-a | `sessionStreamDelivery.ts` + `sessionStreamIpc.ts` 接线 | `sessionStreamDelivery.test.ts` **9 passed**（PASS, 2.6s） |
| P1-b | `useClusterTerminalFacts.ts` / `subagentTerminal.ts` / `AgentSessionMessages.tsx`（flushSync + 回退） | `subagentTerminal.flushSync.test.ts` **PASS** |
| P2 | `subtreeActivityStability.ts` + `ClusterTreeTrigger.tsx` + 模块12 `memo` | `subtreeActivityStability.test.ts` **PASS** |
| F6 | `preTerminationOverlay.shouldShowPreTerminating` + `ClusterTreeNode` | `preTerminationPrecedence.r8.test.ts` **PASS** |

- 模块12 `pnpm build` 已重建（dist 11:16:58），确保 F6/P2 进入 cherry alias 消费面。
- `typecheck:node` rc=0。
- 未只改测量属性；未伪造 `data-state`；未写 `public/`、`current-note`、`DECISION_SHEET`；未重启共享核/桥。

### 10.3 R7 live 结果（n=157，七类各 ≥20，未跑 reload）

| 场景 | n | D_proj p50/p95/std | A_main p50 | B_render p50 | D_total_click p50 |
|---|---:|---|---:|---:|---:|
| single | 20 | 595.0 / 675.3 / 57.3 | 145.0 | 439.0 | 597.4 |
| tool-in-flight | 22 | 642.6 / 719.1 / 63.3 | 165.5 | 466.4 | 648.0 |
| chain | 23 | 641.2 / 721.4 / 60.3 | 161.0 | 491.1 | 653.2 |
| parent | 23 | 680.4 / 984.3 / 136.4 | 180.0 | 490.6 | 683.7 |
| deep | 24 | 637.2 / 933.4 / 235.5 | 168.0 | 476.6 | 643.8 |
| multi-session | 22 | 676.0 / 1000.9 / 121.1 | 162.5 | 503.7 | 683.5 |
| long-tail | 23 | 589.3 / 843.7 / 128.5 | 172.0 | 436.0 | 593.1 |
| **汇总** | **157** | **637.3 / 843.7 / 136.8** | **166.0** | **475.1** | **648.9** |

### 10.4 R6 → R7 对比（诚实判读）

| 段 | R6（拆解） | R7 live | 变化 |
|---|---:|---:|---:|
| D_proj p50 | 555.4 | 637.3 | **+81.9** |
| A_main p50 | 137.0 | 166.0 | **+29.0**（本轮未优化的对照段） |
| B_render p50 | 411.4 | 475.1 | **+63.7** |
| single D_total_click p50 | 535.1 | 597.4 | **+62.3** |

- **结论：R7b 未带来可测收益；＜300ms 仍未达（single 缺口约 297ms）。**
- **归因纪律**：A_main（主进程确认+发帧）不经本轮任何渲染改动，却也 +29ms ⇒ 本次 live 的实例/模型/确认轮询条件与 R6 不同。因此 **B_render 的 +63.7ms 不能全部归因于 R7b 代码**；但反过来也**没有证据**支持「R7b 改善了渲染段」。
- 渲染段占比仍 ≈75%（475/637），主战场未变。

### 10.5 器械与边界（不得写成产品红/绿）

- multi-session 首次在**刚重启的空实例**上出现「第 1 个样本后注入失效」；在已积累 idle root 的实例上恢复到 22 条。该现象登记为 **D-T2（器械/状态依赖）**，未据此判产品红/绿。
- 未跑 reload；未触 23333；未重启桥。
- dev-45 精确清理 = `cleanup.json`（`verdict=PASS`；`shared_before == shared_after`，4096/26016、8770/22904 未变）。
- 证据：`stats_round7.json` / `log_decompose_round7_live.json` / `f40/**` / `r7b_tests/**` / `round7_*/timeline.json`；HTML = `F02_TERMINATION_REPORT_ROUND7.html`（已更新）。
