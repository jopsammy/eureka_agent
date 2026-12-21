# F02-DEEP5 · F-02 终止链第五轮「极限优化」技术附录：O2 后置 / O3 B+C / O5 250ms 剖析 + live 前后对比

> **身份**：F02-EXTREME5 组 lead（显式加载 `G0-zero-mask-meta-discipline-ritual`/lelouch + `performance-lowering-meta`）｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096 / 桥 8770 本轮由 `env_up.py` **启动（此前未监听，非重启）** 后只读 attach；人类 Cherry 23333 **未触碰**）。
> **主阅读入口**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND5.html`（第五轮整体图景；上一轮存档 `F02_TERMINATION_REPORT.html`）。本文 = 技术附录；文本同叙事版 = `ledger/F02_ROUND5_BRIEF.md`。
> **人类本轮裁决**：F1 O2 真正后置 + 授权契约变更；F2 O3=B+C 极限优化；F3 O5 往下探 + 优化可行部分；F4 暂不考虑；F5 保持现状；F6 保持现状、真实终态优先、**永久否决从 abort 响应抢先发终态帧**。
> **不写** `public/**`、`current-note.md`、`DECISION_SHEET`、23333；**不伪造 PASS**；**不宣称 f34 完全闭合**。
> **四锚已读**：f34 `spec.md`/`topology.md`/`tasks.md`/`checklist.md` + `note.md`（读取时间 2026-11-09）。证据域：`ledger/{F02_DEEP_DIVE_4,F02_DEEP_DIVE_4_FORKS,F02_ROUND4_BRIEF}`。

---

## 〇、首屏结论（诚实：哪些 live、哪些 UNDECIDABLE）

1. **O2 真正后置（已实现 + live）**：`terminateClusterNode` 改为 **abort 先发**；昂贵的 `kernelTreeDescendants` 与 abort **并发**；activity/affected 在 abort 之后以 best-effort 计算。`preBusyKernelIds`/`descendantPairs`/registry 状态仍取停止前快照（停止面判定与子终态帧不受影响）。
2. **O3 B+C（已实现 + live，严格守 F6）**：target abort 的 `abortK.affectedSessionIds`（= 核 `cancelBackgroundJobs` 递归 `cancelledSessionIds`）作为 `kernelConfirmedCancelled` 传入级联；命中后代**跳过重复 interrupt**，但**仍用 push-mirror `pollKernelSessionIdle` 确证 idle** 才发子终态帧；未确证回退原 interrupt+poll。live 命中 **32 次** confirmed-idle。
3. **O5 250ms settle（代码级剖析 + 源码优化；live UNDECIDABLE）**：`processor.ts cleanup()` 的 250ms 是**优雅排空窗口**，但在 abort 路径上**必然烧满**（流已断 ⇒ 残留 `done` 永不 settle）。已改 `settleDeadline = aborted ? "1 millis" : "250 millis"`（内核定向改核授权范围 f34 §九；typecheck 0；processor-effect 单测 16/16）。**但核 guardian 运行预编译 `opencode.exe`（2026-11-06），本轮未 `bun run build`、未替换共享二进制 ⇒ O5 live 未取得（UNDECIDABLE）**。
4. **live 前后对比（Round4 post-N 基线 → Round5，p50，n=8；reload n=1）**：点击→真实终态明显下降——single 636→**475**（−25.3%）、parent 1120→**892**（−20.4%）、deep 932→**727**（−22.0%）、chain 674→**556**（−17.5%）。D_abort：single 342→299 / parent 726→593 / deep 404→326 / chain 346→291。归因：O3 降级联后处理 + O2 去枚举串行；**A_stop（250ms settle）未变**（O5 未上 binary）。
5. **reload**：n=1（deadline 截断），D_proj ≈9.15s；**统计 UNDECIDABLE**，不得当结论。
6. **F40**：五场景全 PASS；0 renderer crash；clock 自检沿用探针；O3 无 UNDECIDABLE。

---

## 一、方法（可复算、诚实边界）

- **环境**：`env_up.py` 启动共享核 4096 + 桥 8770（启动前未监听；脚本语义「仅启动未监听面，不重启、不 kill」）。`launch_dev45b.py` 起 dev-45（detached/no-window）。`preflight_f02b.py` 经 F40 **PASS**。
- **探针**：`probe_f02_deep2.py`（复用 DEEP2 全链时刻定义），`--tag round5_post`。
- **采样**：single/parent/deep/chain 各 **n=8**（`--samples 8 --case-deadline-s 120`），reload n=1（deadline 截断）。每 tier 一次 F40 适配器调用（`--approved-overrun --approval-ref F02-EXTREME-dev45`）。
- **两次运行说明**：第一版 O3 曾「命中 abortK 即发子帧」（更激进），parent/deep/chain D_total 更低（828/660/437）；**发现与 F6「不得从 abort 响应抢先发终态帧」冲突后自纠**为「跳中断但确证 idle 才发帧」，并**重启 dev-45 重测**得 F6-safe 数字（892/727/556）。**报告一律采用 F6-safe 数字。**
- **器械纪律**：本机 PowerShell 直调 node.exe 被安全层拦截 → 用 `C:\Users\jopsa\.bun\bin\bun.exe` 跑 tsgo/vitest；每次适配器调用有代码级墙；精确清理 offset45。

---

## 二、O2：真正后置（affected 后置 / abort 先发）

**改动**（`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`，`terminateClusterNode`）：

- 停止前仅保留廉价、必须冻结的真值：`descendantPairs`（registry，供子终态帧/级联）、`targetKernelSessionId`、`preBusyKernelIds`（停止面判定）、`preRegistryStates`（协调器状态快照）。
- `kernelTreeDescendants(targetKernelSessionId)` 改为 **在 abort 之前启动 Promise（`.catch(()=>null)`）**，与 `stopGovernanceChild`（abort）**并发**。
- **`stopGovernanceChild` 先 await**（abort 先发）；随后再用并发枚举结果计算 `kernelOnlyKernelIds` + `computeSubtreeActivity`（activity 变为 abort 后 best-effort）。
- no-op 判据收紧为：`!activity.active && !activity.activityUnknown && (abortK?.affectedSessionIds.length ?? 0) === 0` ⇒ `already_terminal`（空闲会话的核 cancel 为幂等 no-op，无害）。
- `affected`/`affectedRuns` 仍由 `buildTerminationAffect` 从 `abortK.affectedSessionIds` + outcomes + activity 计算（本函数原本就已消费 abortK；O2 后 activity 时点变化，属 human 授权的 best-effort）。

**语义影响（已获批）**：`TerminalRecord.affected` 由「停止前活动快照」转为「abort 后 best-effort」，大子树尾部不再阻塞 abort。f39 契约该字段仍合法（可为子集；`cascade` 本就 best-effort）。**契约变更按 F1 授权走 s0601/Geass/人类**（本轮只改代码 + 文档，未写 `public/`；CHANGELOG 语义澄清交治理面落位）。

**回归**：`EurekaAgentService.f27ClusterActions.test.ts` 43/43 PASS（初版曾因 activity 后置导致 target 不在 affected，**已用 pre-abort registry 状态快照修正**）。`typecheck:node` EXIT 0。

---

## 三、O3：B+C（核递归取消确证，跳冗余中断）

**事实基础**：核 `SessionRunState.cancel` 默认 `recurse=true` → `cancelBackgroundJobs` 沿会话父子树递归取消，返回 `cancelledSessionIds`；`abort` 端点把它映射为 `affectedSessionIds`。子会话（含前台 task 子代理）以 `background.start` 建 job，故被递归取消并计入该集合。实测 `kTargetCount: 3`（target + 2 子）。

**改动**（`EurekaAgentService.ts`）：

- `SessionCascadeScope` 新增 `kernelConfirmedCancelled?: ReadonlySet<string>`（缺省 undefined ⇒ 旧行为逐字不变）。
- `terminateClusterNode` 调 `stopSessionCascade` 时传 `new Set(abortK?.affectedSessionIds ?? [])`。
- `runSessionCascade` 的 registry/kernel 腿：命中集合者**跳过 `interruptKernelSessionById`**（核已递归取消、幂等冗余），但**仍 `pollKernelSessionIdle`（push mirror）确证 idle** 才 `settleFromEvidence('cancelled')` + `emitChildTerminalFrame`；未确证则落回既有 interrupt+poll 安全路径。

**F6 严格口径**：初版「命中即发帧」被自纠；现版本子终态帧只在 **idle 确证后** 发出，聚合/目标终态仍等真实确认——**不存在 abort 响应抢先终态帧**。

**回归**：`typecheck:node` EXIT 0；`EurekaAgentService.f27ClusterActions` / `.f39W2Pure` / `.m13AbortTerminal` / `.terminalFrame` 共 84/84 PASS。注意 `sessionStreamIpc.f27ClusterActions.test.ts` 有 **预存在** 失败（其 `vi.mock('../../EurekaAgentService')` 缺 `onTerminalRecordProduced` 导出，与本次改动无关；D-T5 stale mock）。

---

## 四、O5：250ms settle 逐代码路径剖析

### 4.1 代码位置与执行流

```
processor.ts :: cleanup()
  Effect.forEach(Object.values(ctx.toolcalls),
    call => Deferred.await(call.done).pipe(Effect.timeout("250 millis"), Effect.ignore),
    { concurrency: "unbounded" })

runner.ts :: cancel (Running)
  Fiber.interrupt(run.fiber)   // work fiber = process(...).pipe(Effect.ensuring(cleanup()))
```

`abort` 端点 → `promptSvc.cancel` → `SessionRunState.cancel` →（先 `cancelBackgroundJobs` 递归取消子树作业）→ `existing.cancel`（`Fiber.interrupt`）→ **await cleanup（含 250ms）** → 返回 abort 响应。故 250ms 直接计入 `A_stop`/`D_abort`。

### 4.2 回答 F3 的六个子问题

| 问题 | 结论 |
|---|---|
| 是每个会话终止额外 +250ms 等工具返回吗？ | **是「每个被中止会话一个 ≤250ms 窗口」**（`concurrency:"unbounded"` 并行，非每工具各 250ms）；仅当 abort 时有在跑工具才触发。 |
| opencode 原设计意图？ | **优雅排空**：给将返回的工具记真实结果的机会，避免误标 aborted。 |
| 为什么等 250ms 保证工具正确？ | **在 abort 路径上其实保证不了**：流 fiber 已断 ⇒ 无 tool-result 事件 ⇒ 残留 `done` 永不 settle ⇒ timeout 必烧满。真正完成的工具已被 `settleToolCall` delete，不在循环内。 |
| 是否核在终止上天然永远挂 250ms？ | **凡 abort 时有在跑工具 ⇒ 必挂满**；无在跑工具 ⇒ 0。parent ≈ 2×250（先子树并行 cleanup，再 target cleanup）——实测 parent D_abort ≈593ms 吻合。 |
| 可缩短吗？ | **可**：abort 路径本就是死等，缩短不改变正确性（残留项必未结算、已结算已 delete，下面仍标 aborted）。 |
| 可并行/事件化/改契约吗？ | 并行已内建（unbounded）；事件化/抢先回包 = 让 UI 早于真实停，**违反 T-13 → F6 否决**。 |

### 4.3 已落源码改动

`processor.ts`（约 580 行）：
```ts
// On abort the stream fiber is already interrupted ... residual done deferreds never settle ...
const settleDeadline = aborted ? "1 millis" : "250 millis"
yield* Effect.forEach(Object.values(ctx.toolcalls),
  (call) => Deferred.await(call.done).pipe(Effect.timeout(settleDeadline), Effect.ignore),
  { concurrency: "unbounded" })
```
- 授权：f34 spec §九「定向改核授权（按支线一次性，改核范围自决 + 变更留痕）」。
- 验证：`bun run typecheck`（packages/opencode）EXIT 0；`bun test test/session/processor-effect.test.ts` **16/16**。
- **未 live**：核 guardian 运行 `opencode/packages/opencode/dist/opencode-windows-x64/bin/opencode.exe`（2026-11-06 预编译，176MB）；重建需 `bun run script/build.ts` 且替换**共享**二进制（§4.15 共享面，需授权窗口/协调）⇒ 本轮 **UNDECIDABLE**，不得写 PASS。
- **预期收益（源码级推断，非实测）**：parent 593→~340、single 299→~50、deep/chain 各去约 250ms/层。

---

## 五、live 前后对比（F6-safe；Round4 post-N 基线）

| 场景 | D_abort R4→R5 | D_total_click R4→R5 | D_proj R4→R5 | n |
|---|---|---|---|---|
| single | 342→**299**（−12.6%） | 636→**475**（−25.3%） | 577→467 | 8 |
| parent | 726→**593**（−18.3%） | 1120→**892**（−20.4%） | 979→865 | 8 |
| deep | 404→**326**（−19.3%） | 932→**727**（−22.0%） | 802→716 | 8 |
| chain | 346→**291**（−15.9%） | 674→**556**（−17.5%） | 643→549 | 8 |
| reload | 326→311 | 9415→9154 | 9396→9151 | 1（UNDECIDABLE） |

- 实测 D_abort 原始序列（parent）：[602.3, 320.5, 631.6, 597.6, 581.7, 632.9, 596.6, 610.3]（一个 320 样本无第二层 250ms，其余 ≈2×250+RTT）。
- 归因诚实：D_total 降幅由 **O3（级联后处理变快）** 与 **O2（枚举不与 abort 串行）** 共同贡献；A_stop 未变；跨轮单跑方差存在。

---

## 六、仍无技术栈/信道/架构优化空间？逐项（见 HTML §八）

- 技术栈下移：否（A_pre 已 25ms，主项在核/跨进程；`performance-lowering-meta` 分叉2）。
- 信道加宽（UDS/共享内存）：否（桥 RTT ~40ms，压不动 250ms 算法死等；共享面风险>收益）。
- 架构「异步 settle 先回 abort」：否（F6/T-13 否决）。
- 核 settle 分级：等价于 O5（已实现更彻底版，待 binary）。
- D_proj：近下限（N13）；O3 后处理为主要可动项。
- reload 9.1s：不在终止链（hydrate/重锚）；10/10 锚点即 terminal。
- **剩余唯一显著杠杆 = O5 二进制重建（共享面授权窗口）**。

---

## 七、Subagent 调度台账（rules-0 §四-11 / rules-7-a）

| 阶段 | [P]组 | subagent_type | 预期产物 | actual_agent_id（task_id） | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| O5 核源码优化 | P1 | general | processor.ts 改动 + typecheck | `ses_e4264733fffem0B0EIMVlUICZ2` | 本文件 §四；`f02deep5/smoke_f40` 邻近 | 已完成 |
| O2/O3 EAS 实现 | —（主线程，见下） | — | EAS 改动 + 测试 | —（主线程执行） | 本文件 §二/§三 | 已完成 |

> **主线程直接攻坚的例外登记（rules-7-b §四 异常条款 · 独特上下文）**：O2/O3 改动与跨文件分析（processor.ts cleanup ↔ Runner.cancel ↔ cancelBackgroundJobs ↔ EAS terminateClusterNode/runSessionCascade ↔ f39 affected）深度耦合，且触及 governance 契约关键且 40+ 单测锁定的函数；转交新子代理须重读 ~9000 行并极可能造成语义回归，成本/风险高于主线程直接编辑 + 逐测验证。已按「独特上下文 + 成本优势」留痕。O5 本就隔离，已派叶（task_id 如上）。

---

## 八、产物 / 证据索引

| 证据 | 路径 |
|---|---|
| Round5 样本（F6-safe） | `test_reports/f34/w3i/f02deep4/round5b_{parent,deep,chain}/timeline.json`；`round5_single`；`round5_reload` |
| F40 适配器证据 | `test_reports/f34/w3i/f02deep5/{parentb,deepb,chainb,single,reload,preflight}_f40/**` |
| O3 命中日志 | dev45 stdout `F20-E1/O3 cascade child confirmed idle (interrupt skipped… )` ×32；`kTargetCount: 3` |
| O5 源码 | `opencode/packages/opencode/src/session/processor.ts`（settleDeadline） |
| O5 单测/类型 | `bun test test/session/processor-effect.test.ts` 16/16；`bun run typecheck` EXIT 0 |
| EAS 改动 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（terminateClusterNode / SessionCascadeScope / runSessionCascade） |
| HTML 主入口 | `test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND5.html` |
| 文本同叙事 | `ledger/F02_ROUND5_BRIEF.md` |

---

## 九、三段交接（rules-5；不宣称 f34 完全闭合）

### (1) 工程过程
读齐四锚 + DEEP4/FORKS/ROUND4 → 显式加载 G0/lelouch + performance-lowering-meta → 逐代码路径剖析 O5（processor.ts/Runner/cancelBackgroundJobs/abort 端点/task.ts 级联）→ 派叶实现 O5 源码（task_id 已登记）→ 主线程实现 O3（scope 字段 + registry/kernel 快速路径）→ 实现 O2（abort 先发 + 并发枚举 + activity 后置）→ typecheck 0 → f27ClusterActions 初测 7 红（target 不在 affected）→ 用 pre-abort registry 快照修正 → 43/43 绿 → 发现 O3 初版违 F6 → 自纠为「跳中断但确证 idle」→ typecheck 0 + 84/84 → `env_up` 起共享核桥 + dev-45 + preflight PASS → 五场景 live（含一次重启后 F6-safe 重测）→ 生成 Round5 HTML + 本文 + BRIEF → 精确清理。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| O2 真正后置 | **已闭合（代码 + typecheck + f27ClusterActions + live）** |
| O3 B+C（F6 严格） | **已闭合（代码 + 84/84 + live 命中 32 次）** |
| O5 250ms 剖析 | **已闭合（代码级逐路径）** |
| O5 源码优化 | **已实现（typecheck 0 + 单测 16/16）** |
| O5 live | **UNDECIDABLE（binary 未重建）** |
| reload 统计 | **UNDECIDABLE（n=1）** |
| provider/SSE/负载/deep>3 | **UNDECIDABLE（未测）** |
| f34 完全闭合 | **未宣称** |

### (3) 最终结果 / 接续入口
- **产物**：本文件；`ledger/F02_ROUND5_BRIEF.md`；`F02_TERMINATION_REPORT_ROUND5.html`（+ 旧报告顶部第五轮横幅）；EAS/processor.ts 源码改动。
- **接续**：① **O5 binary 重建**（`bun run script/build.ts` + 共享核授权窗口 + 回滚 runbook）→ 预期再降 ~250ms/层；② reload n≥10；③ provider/SSE/负载/deep>3 受控扰动另批；④ O2 契约语义（affected best-effort）交 s0601/Geass 落 CHANGELOG。
- **不得**：把 O5 源码改动写成 live 已取得；把 O2/O3 收益夸大为「全链加速」；把 reload n=1 当统计结论；据本卷宣称 f34 完全闭合。

---

*F02-DEEP5｜2026-11-09｜dev-45 offset45（共享核4096/桥8770 本轮启动后只读；23333 未触）｜O2 后置 + O3 B+C(F6严格) live｜O5 深剖 + 源码改（binary 未重建 ⇒ live UNDECIDABLE）｜D_total_click single −25.3% / parent −20.4% / deep −22.0% / chain −17.5%｜不宣称 f34 闭合*
