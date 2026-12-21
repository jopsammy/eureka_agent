# F02-ROUND9-BRIEF · F-02 终止链第九轮（完成轮：H6 专用通道 + 七类矩阵 + 配对 A/B）

> **身份**：F02-R9 组 lead｜2026-11-09（完成轮）｜f34 支线｜offset 45（vite 5218 / cdp 9378 / api 23378）。
> **性质**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND9.html` 的**文本同叙事版**；HTML 为主入口，数字一致。
> **技术附录**：`F02_DEEP_DIVE_9.md`。上一轮：`F02_ROUND8_BRIEF.md` / `F02_TERMINATION_REPORT_ROUND8.html`。
> **环境**：共享核 4096（pid 20004）/ 桥 8770（pid 3084）**只读 attach，未重启**；人类 Cherry 23333（pid 27772）**未启动、未触**；dev-45 fresh userData，自起自清。
> **未宣称**：f34 完全闭合；＜300ms 达成；任何 `BLOCKED/UNDECIDABLE` 为产品红/绿；A/B 无收益不等于产品无问题。

---

## 〇、30 秒总览

| 指标 | 数值 | 说明 |
|---|---|---|
| H6 实现 | **已落** | terminal 专用优先通道（主→renderer 内部 IPC）；能力握手 + 去重 + 有序 + 失败回退；F6 语义不变 |
| H6 净效应 | **无显著收益** | n=9+9 交错 A/B；Δtotal≈−1.8ms；默认 **OFF**（opt-in） |
| 有效样本（总） | **161** | 七类中 6 类 ≥20；multi-session **BLOCKED** |
| R9 single | **753.4ms（n=31）** | A_main 167.0 / B_render 579.9 / 帧→renderer 397.6 / store→commit 152.2 |
| 距 300ms | **+453.4ms** | R9 新环境；R8 可比口径 +185ms |
| facts flushSync | **ON 更慢** | store→commit +24.5ms、total +57.2ms ⇒ 默认翻 OFF |
| P1-b flushSync | **ON 更慢** | total +37.2ms；维持 OFF |
| multi-session | **BLOCKED** | 4 次运行 0 有效；第二 root 的稳定 UI 绑定未建立 |
| f34 完全闭合 | **未宣称** | — |

**一句话**：R9 完成轮把 H6 从 proposal 落到代码并做了交错配对 A/B——**专用通道并没有让帧→renderer 变快**，因为真正的瓶颈是 renderer 主线程可用性（facts 事件先到、commit 占住主线程）。七类矩阵取得 161 个有效样本（6/7 类 ≥20），multi-session 按 BLOCKED 记；facts/P1-b flushSync 的 ON 都更慢，故 facts 默认翻 OFF。仍距 300ms +453ms，**不宣称闭合**。

### 30 秒七问

1. **本轮目标**：按人类指令上刀 H6（terminal 专用优先通道，非同测量属性）；继续 A_main/B_render 拆解；逐项同轮 ON/OFF A/B；七类各 ≥20、总 ≥150；完整 R9 HTML。
2. **做了什么**：实现 H6（delivery/IPC/preload/renderer 去重/回退/F6 不变）；typecheck RC0；fresh dev-45 + preflight PASS；H6/P1-b/facts 交错配对 A/B；七类矩阵；analyze/build/report/cleanup。
3. **改了什么（代码）**：`sessionStreamDelivery.ts`、`sessionStreamIpc.ts`、`preload/index.ts`、`terminalFrameChannel.ts`（新）、`AgentSessionMessages.tsx`、`terminalFlushSync.ts`（默认翻 OFF）。**public/current-note/DECISION_SHEET 未写**。
4. **H6 A/B**：D_total 均值 ON 798.3 vs OFF 800.1；帧→renderer 均值 ON 465.3 vs OFF 430.7（ON 更慢、方差更大）。**无显著收益，默认 OFF**。
5. **七类**：single 31 / tool 21 / chain 20 / parent 21 / deep 22 / long-tail 22；multi 0（BLOCKED）。总 161。
6. **为什么仍不能给 300ms**：帧→renderer 仍是最大段（~400ms），commit 第二；H6 专用通道不改变 renderer 主线程可用性；flushSync 类更慢；DOM fastpath 假绿。
7. **下一步**：multi 探针补第二 root 绑定；React commit 侧（共享 facts store / Canvas 分段 / 跳过终态重探）先 A/B；H6 保留 opt-in。**不得把本轮当 f34 闭合。**

---

## 一、H6：实现与 A/B（重点）

### 1.1 实现路径

```text
emitChildTerminalFrame (真实终态)
  → sessionStreamBus.publish(parent channel)
  → sessionStreamDelivery.dispatch
      ├─ H6 ON  + 能力已握手 → sendTerminalFrameNow → webContents.send('agent-session-stream:terminal-frame')
      └─ 否则/失败          → sendChunkNow        → 普通 chunk 通道（回退）
  → renderer terminalFrameChannel（全局单订阅，按 sessionId 扇出，幂等去重）
  → handleTerminalRaw（与 chunk 分支同一处理链）
```

- **能力握手**：`setTerminalFrameChannel(true/false)`；按 webContents id 记录；`did-start-loading` / `render-process-gone` / `destroyed` 自动失效 ⇒ reload 后回退 chunk，不丢帧。
- **幂等/有序**：主进程同子同终态一帧（既有）；renderer 以 `frameId||child|terminal|atMs` 去重（有界 512）；单通道按发射顺序。
- **F6**：只发真实 terminal 帧；不合成、不抢先；人类永久否决的「抢先终态」未引入。
- **接口边界**：内部 IPC 通道（就地表字符串 + preload），**不是 public/ 契约**，未走 s0601；未改 `packages/shared/IpcChannel.ts`。

### 1.2 A/B 结论

| 指标 | OFF（chunk） | ON（dedicated） | Δ |
|---|---:|---:|---:|
| D_total_click p50 | 799.4 | 770.5 | −28.9（p50） |
| D_total_click 均值 | 800.1 | 798.3 | −1.8 |
| 帧→renderer p50 | 415.4 | 400.0 | −15.4 |
| 帧→renderer 均值 | 430.7 | 465.3 | **+34.6（ON 更慢）** |
| store→commit 均值 | 147.0 | 150.7 | +3.7 |
| std（total） | 68.6 | 135.9 | ON 方差更大 |

**判定**：无统计显著净收益；专用通道不能绕开被占住的 renderer 主线程。**默认 OFF**，保留 opt-in。

---

## 二、七类矩阵（p50 / p95 / std）

| 场景 | n | D_total p50 | p95 | std | A_main | B_render |
|---|---:|---:|---:|---:|---:|---:|
| single | 31 | 753.4 | 840.8 | 77.2 | 167.0 | 579.9 |
| tool-in-flight | 21 | 790.1 | 847.0 | 52.9 | 173.0 | 601.5 |
| chain | 20 | 774.8 | 861.9 | 63.6 | 167.0 | 594.0 |
| parent | 21 | 895.9 | 1024.9 | 71.3 | 206.0 | 656.8 |
| deep | 22 | 858.5 | 990.6 | 91.5 | 194.5 | 650.4 |
| multi-session | 0 | — | — | — | — | — |
| long-tail | 22 | 986.1 | 1382.7 | 146.4 | 238.0 | 729.1 |

- multi-session：4 次运行 0 有效（`rootB_no_root_kernel_binding` / `child_cherry_map_missing` / STALL/TIMEOUT）⇒ **BLOCKED**，不伪造。
- 总有效 **161**（含 A/B 臂与 legacy 对照）。

---

## 三、A/B 逐项处置

| 候选 | 开关/代码 | R9 结果 | 处置 |
|---|---|---|---|
| H6 专用通道 | `setTerminalFrameChannel` + `__eureka_terminal_dedicated_channel` | 无显著收益（n=9+9） | **默认 OFF**，opt-in |
| P1-b 逐块 flushSync | `__eureka_terminal_flush_sync` | ON 更慢（+37.2ms total） | 维持 OFF |
| facts hook flushSync | `__eureka_terminal_facts_flush_sync` | ON 更慢（s2c +24.5ms / total +57.2ms） | **默认翻 OFF** |
| P1-a delta 合批/terminal 优先 | 主进程 env | 无运行时开关 | 继承 R7；UNDECIDABLE |
| P2 subtreeActivity/memo | 结构 | 无运行时开关 | 继承 R7；UNDECIDABLE |
| 确认轮询 50→20ms | env | 未单测 | 主项是核 busy 释放；上限 ≈30–50ms |
| DOM-only fastpath | — | 会假绿 | **REJECTED** |
| 抢先终态（F6） | — | 人类永久否决 | 禁用 |

---

## 四、R6/R7/R8/R9 有效对比

| 轮 | single p50 | A_main | B_render | n | 环境 |
|---|---:|---:|---:|---:|---|
| R6 | 535.1 | 132.5 | 389.5 | 22 | 共享栈旧环境 |
| R7 | 597.4 | 145.0 | 439.0 | 20 | P1-a/P1-b/P2/F6 |
| R8 | 485.0 | 133.0 | 350.7 | 25 | facts ON |
| R9 | 753.4 | 167.0 | 579.9 | 31 | fresh 实例 + 共享核 100 会话 + 人类 Cherry 在线 |

- **有效对比**：R9 与 R6–R8 非同环境，绝对毫秒不作回退证据；可比的是结构——B_render 主导（~77%），帧→renderer 最大（~400ms），commit 第二（~150ms）。
- R9 抬高主要归因环境（会话量、并发、冷态），H6/flushSync 已被 A/B 排除。

---

## 五、为什么仍无法 ＜300ms

| 可能 | R9 证据 | 判定 |
|---|---|---|
| 再压 A_main | 核/镜像释放 busy 为主；轮询上限 30–50ms | 不解决主项 |
| 压 B_render IPC 段 | H6 专用通道 Δ≈0；帧→renderer ~400ms | **证伪**：renderer 主线程可用性才是瓶颈 |
| 压 React commit | store→commit ~150ms | 仍是最实杠杆（共享 facts store / Canvas 分段 / 跳过终态重探），先 A/B |
| DOM-only fastpath | 视觉由 React state 驱动 | **证伪（假绿）** |
| 技术栈下移/信道加宽 | R5 已证伪 | **证伪** |
| 抢先终态（F6） | 人类永久否决 | 禁用 |

**最近可比**：R8 485.0ms，距 300 **+185.0ms**；R9 新环境 753.4ms，距 300 **+453.4ms**。不宣称达成。

---

## 六、证据 / 复算 / 交接三值

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（每案 ≤120s；H6/P1-b/facts/矩阵均经适配器）。
- **证据**：`f02deep9/out/round9_matrix_*/timeline.json`、`out/round9_ab_*/timeline.json`、`f02deep9/f40/**`、`dev45_f02deep9_stdout.log`（`F02R9 A stage` / `F02R9 B route` / `F20 terminal frame emitted`）、`stats_round9_full.json`、`stats_round9.json`、`cleanup.json`。
- **复算**：`analyze_r9.py` → `build_stats_round9_v2.py` → `make_round9_report.py`。
- **交接三值**：

| 项 | 三值 |
|---|---|
| H6 实现 | **已闭合**（代码 + typecheck + 路由机判） |
| H6 净收益 | **无显著收益**（默认 OFF） |
| 七类 ≥20 | **6/7**；multi **BLOCKED** |
| A/B（P1-b/facts） | **已闭合（均无收益）** |
| R9 总有效 | **161** |
| ＜300ms | **未达** |
| f34 完全闭合 | **未宣称** |

---

## 七、三段交接（rules-5）

- **(1) 工程过程**：四锚+note 已读 → G0/lelouch + popper-sword→coding → H6 实现 → typecheck RC0 → 修复误回滚 → fresh dev-45 + preflight PASS → H6/P1-b/facts 交错 A/B → 七类矩阵 → analyze/build/report → 清理 PASS。
- **(2) 交接状态**：见 §六三值。
- **(3) 接续入口**：① multi 探针补第二 root 绑定后补 ≥20；② React commit 侧优化先 A/B；③ H6 保留 opt-in；④ 不宣称 f34 闭合，不把 BLOCKED/UNDECIDABLE 当产品红/绿。

---

*F02-ROUND9-BRIEF（完成轮）｜2026-11-09｜共享核 4096 / 桥 8770 只读未重启；23333 未触｜H6 已实现、A/B 无显著收益、默认 OFF｜161 有效、6/7 类 ≥20、multi BLOCKED｜facts/P1-b ON 更慢｜R9 single p50 753.4ms、距 300 +453.4ms｜f34 未宣称闭合*
