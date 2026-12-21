# VERDICT — subagent 运行态幂等修复（A1+A2）独立验证

> 角色：独立验证叶（只读；未修改任何产品代码/测试/配置；仅运行既有测试与只读代码勘察）。
> 元纪律：已显式加载 `G0-zero-mask-meta-discipline-ritual`（叶角色路由）；方法论：`popper-sword` + `popper-sword-coding`（六步 ③证据勘察 / ④注入 / ⑤先红+归因锚 / ⑥收口+归因二次验证）。
> 立场：尝试证伪实现者结论，不复述。
> 三值标注：已闭合 / 未闭合 / 当前不可判定。

---

## 0. 总结论

**CAVEAT（含一项事实性 FAIL / 未闭合）**。

- **A1（自然完成补发 natural-settle）**：**已闭合**。改前 0 帧、改后恰一帧，红先证成立，独立重跑一致。
- **A2 同源场景（legacy+legacy，观测到的 failed+cancelled）**：**已闭合**。同 child 两个缺省 runToken 的互斥终态现只发一帧。
- **A2 声称的「同 child+run 只一帧」总不变量：FAIL / 未闭合**。natural-settle 用 `ns:<seq>`，而 stop/cascade 全部站点缺省 `__legacy__`；两 token 命名空间不相交，故**同一 run 的「自然终态 + 停止/级联」会发两帧**。A2 幂等只在「相同 runToken」内生效，并未实现组级契约 §2 承诺的「自然完成与停止竞态先到者胜」。
- 其余：越界隔离、回归、KB-2b 既有性均**已闭合**；会话复用 seq 语义、治理/kernel-only 自然完成覆盖、idle+terminal 同源双发风险 = **当前不可判定/未闭合（低-中风险）**。

---

## 1. 独立重跑（Python→node.exe，绕 PowerShell 拦截）

命令形态（未经实现者脚本）：`node.exe node_modules/vitest/vitest.mjs run --project <main|renderer> --silent=true <files>`，cwd=`cherry-studio-v1.9`。

| 套件 | 我的重跑结果 | 实现者证据 | 一致性 |
|---|---|---|---|
| `EurekaAgentService.terminalFrame.test.ts` | `16 tests / 1 failed / 15 passed`（唯一 failed = KB-2b，与改前同）；A1×3 + A2×2 全绿 | green_terminalFrame.txt：16/1/15，同 | ✅ 逐用例一致 |
| 主回归 `subagentState.main + r15MirrorTerminal + e1e2` | `Test Files 3 passed / Tests 30 passed (30)` | reg_main_batch.txt：3/30 全过 | ✅ |
| 渲染回归 `subagentState + subagentTerminal + SubagentCallbacks×2` | `Test Files 4 passed / Tests 103 passed (103)` | reg_renderer_batch.txt：4/103 全过 | ✅ |

结论：**A1（completed / failed / interrupted 不发）与 A2（failed→cancelled 拦截、run 维度允许再发）在当前实现上确实绿**，且回归零损。证据见本目录重跑原文（未入库，仅记录数字；如需可复算见上命令形态）。

> typecheck：我未独立重跑（耗时/资源）。实现者 `typecheck_node.txt` RC=2，错误文件为 `BridgeProcessManager.*`、`promptModelBinding`、`blackbox/export`、`idePanelIpc`，**无一条指向本次改动文件**。全量 typecheck = `当前不可判定`（未独立复核），但不构成 A1/A2 的产品红。

---

## 2. 红先证 / 反事实复核（是否真「改前必红」、是否恒真/断言实现细节/镜像 mock）

- **A1 红成立且非恒真**：`A1-RED` 断言 dispatch 一条 `session.terminal(completed)` 后 `terminalFrames` 长度=1。改前（无 natural-settle 发射点）该断言得 `[]`（red 实跑 `expected [] to have a length of 1 but got +0`）。这不是实现细节断言，而是消费契约（父频道收到权威终态帧）的可观测行为。
- **A1 非镜像 mock**：`globalEventStream.dispatch` 按 `sessionID` 路由（`GlobalEventStream.ts:351-368` — 取 `getSessionId` → 命中 `listeners.get(sessionId)`），测试 dispatch 带 `sessionID='ses_child_a1'`、relay 恰订阅该 id；测试驱动的是**真实类 + 真实路由**，不是广播桩。
- **A2 红成立但范围不足**：`A2-RED` 两次 `emitChildTerminalFrame` **均不带 runToken**（= `__legacy__`），故只证明「legacy 内部互斥去重」。改前 `Set<child\0terminal>` 让 failed 与 cancelled 各占一键 ⇒ `second=true`（red 实跑）。**但它没有覆盖 natural(ns:*) 与 stop(legacy) 的跨源竞态**——见 §3a。

---

## 3. 对抗性证伪（独立设计）

### (a) 同 run 双发（自然 completed 后再 stop/cascade，或反向）——**会发两帧 → 未闭合（FAIL 该子claim）**

代码链（实读，非推测）：
- 幂等比较只认「相同 runToken」：`EurekaAgentService.ts:7499-7519` — `latchedRunToken !== undefined && latchedRunToken === runToken ⇒ return false`；否则通过并 `set(child, runToken)`。
- natural-settle 传 `runToken:'ns:${seq ?? terminalId ?? Date.now()}'`：`EurekaAgentService.ts:4344-4352`。
- **全部 stop-confirmed / cascade-complete 发射点都不传 runToken（→ `__legacy__`）**：
  - `stopGovernanceChild` 两处：`EurekaAgentService.ts:7772-7791`、`:7801-7808`（均无 runToken）
  - `stopSessionCascade` 三处：`:9844-9850`、`:9875-9881`、`:9943-9958`（均无 runToken）
- 推演：call1 natural → map[child]=`ns:42`（发 1 帧）；call2 stop → runToken=`__legacy__`，`'ns:42' !== '__legacy__'` ⇒ **不抑制**，map 改 `__legacy__`，**发第 2 帧**。反向（stop 先 `__legacy__` 后 natural `ns:*`）同样 2 帧。
- 可达性有两条独立入口，均通到 `:7800` 发射：① 协调器已终态短路由 `ChildSessionCoordinator.stop` 在 `:287` 返回 current，随后 `:7800 (final.succeeded)&&!ctx` 仍再发射；② 协调器未终态（正是 A1 要修的状态）时走完整停链发 failed/cancelled。**两条子路径都能产生「自然 + 停止」双帧**。反例用例可直接用现有桩构造（先 dispatch natural，再 stopGovernanceChild），无需 sleep——属确定性反例，未落文件只为不改测试。

严重度（渲染层消费契约核对）：
- 块状态层有**禁降级**：`subagentTerminal.ts` `SUBAGENT_TERMINAL_PROTECTED_STATUSES = {DONE, FAILED, CANCELLED}`；finish 侧 `subagentCallbacks.ts:437-441` 同保护；registry `settleFromEvidence` 终态不可逆（`ChildSessionCoordinator.ts:351-353`）。⇒ 块 UI **不会**被第 2 帧 flip 回非终态（缓解）。
- 但**事实 store 会被覆写**：`applyStoreFirstTerminalFacts`（`modules/模块12_集群树可视化/src/view/nodeFactsStore.ts:47-70`）对 `failed/cancelled` 直接用 `mergeNodeFacts({...facts,...patch})` 覆盖目标 id（无 first-wins/无 confirmedAt 序比较）。故「natural(succeeded) 先 → stop(failed/cancelled) 后」 ⇒ 块=DONE、registry=succeeded，但**集群树事实 store= failed** ⇒ **三源分叉（复现 §4.14 类分叉）**。这使得 (a) 不止是帧计数问题，而是可观测的终态不一致。

**最小修法建议（不实施）**：让 stop/cascade 站点与 natural 共享同一 run 命名空间（例：stop 站点读该 child 当前 run/terminal seq 传相同 runToken；或统一改为「同 child 已 latch 任一终态后，仅当显式 new-run 标记才允许再发」的 first-wins 而非 token 相等）。A2 应补一条跨源竞态用例钉死。

### (b) 误发（停止原因）与复用压制——**停止原因安全；复用语义 当前不可判定**

- `naturalSettleTerminalOf`（`:5461-5475`）对 `interrupted/human_aborted/cancelled` 返 `null` ⇒ **不误发** natural-settle（A1-GREEN 已证）。**已闭合**。
- 但裸 `failed` 会映射为 natural `failed(error)`（`:5467-5473`）；若某停链终态 reason 恰为 `failed`，则可能与 stop 帧并存（并入 (a) 双帧）。
- 会话复用新 run：仅当新 runToken ≠ 旧值才放行；依赖核 `seq` 跨 run 单调（契约 §4 断言，**未见运行期实证**）。若复用后 seq 回卷/相同 ⇒ 旧 token 恒等 ⇒ **新 run 被旧幂等键压制**。另 `Date.now()` 兜底在同一毫秒内可撞键。⇒ **当前不可判定**（缺核 seq 复用行为取证）。

### (c) 路由/无频道与覆盖——**registry 树覆盖；kernel-only/治理桥 spawn 有限；无 parentOf 丢弃不伪造**

- 覆盖来源：relay 在 `handleSubagentStart`（`:2889`）、reconcile（`:4557`）、fork（`:4669`）、backfill（`:10843`）登记；孙链经 `handleSubagentStart` 递归登记（`:4327`） ⇒ **registry/task 子 + 嵌套孙链覆盖**。
- **kernel-only 腿**：`registerChildRelay` 需 `childCherryId`（`:4316`），kernel-only 无 cherry ⇒ **结构上无 relay ⇒ 自然完成不观测**（依赖 stop/cascade 既有腿）。**未闭合（覆盖缺口，设计取舍）**。
- **治理桥 spawn**：backfill 里 `skippedGovernance` 跳过（`:10813-10816`），是否另经 `handleSubagentStart` 得 relay = **当前不可判定**（需追踪治理 spawn 是否发 subagent-start）。
- 无 `parentOf`：`emitChildTerminalFrame` 取 `parentOf(child) ?? fallbackChannelId ?? null`，两者皆空 ⇒ 记录 warn 并 `return false`（`:7509-7517`），**丢弃不伪造**。**已闭合**。

### (d) 有界性——**改进但「有界」表述不严谨（低风险 CAVEAT）**

`emittedChildTerminalFrames: Map<child,runToken>`（`:7466`）**从不删除**。尺寸 = 进程生命周期内曾终态的 child 数——长驻主进程下随会话累积**单调增长**（非严格有界）。相对旧 `Set<child\0terminal>`（每 child 最多 2-3 键）**更小且无新泄漏**，但「≤ child 数即不泄漏」的表述不严谨。**低风险，与既有模式同源，不构成回归**。

### (e) 时序（natural 帧早于父 subagent-finish 是否导致 UI 先 done 再被改写/丢内容）——**块层已证实安全；事实 store 见 (a)**

- 块层：finish 侧对 DONE/FAILED/CANCELLED **禁降级**（`subagentCallbacks.ts:437-462`），terminal 帧侧对受保护状态跳过写（`subagentTerminal.ts:450-455`），registry 终态不可逆。⇒ 「先 done 后 finish」**不会**翻回 running、不会重复 finish、内容经 onChunk 独立流不丢。**已证实（代码路径）**。
- 事实 store：见 (a)——后到的 failed/cancelled 会覆盖 node fact。**已证实（分叉风险）**。

---

## 4. 越界 / 回归清单

- **写面隔离（已闭合）**：`cherry-studio-v1.9/src` 下 mtime ≥ 2026-12-10 13:50 的文件**仅 2 个**：
  - `src/main/services/agents/services/EurekaAgentService.ts`（14:16:48）
  - `src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts`（14:16:57）
  与授权面（EurekaAgentService.ts + 其测试）**完全一致，无未登记改动**。
- **A3 文件零改动（已闭合）**，与 `fix/pre_snapshot.md` 精确一致：
  - `renderer/src/services/subagent/subagentState.ts`：`3404CFA7CFDA2BDB` / 2026-11-26 17:36:24（pre 同值）
  - `main/.../channels/subagentState.ts`：`96C092C9BDED3667` / 2026-10-24 02:36:29（pre 同值）
- **public/**：未观测到改动；且 PIN-1 用例只读 `public/schema/subagent/subagent_state.schema.json` 并断言精确枚举，本机重跑 PIN-1 绿 ⇒ 契约内容完好。绝对「字节零改」缺 pre 哈希 → 该点标 `当前不可判定`（强间接证据为绿）。
- **回归数字**：主 30/30、渲染 103/103（本机独立复算，同实现者）。

---

## 5. KB-2b 既有性

- `fix/_runs/baseline_terminalFrame.txt`：改前 11 案 `10 passed / 1 failed`，失败即 KB-2b，且失败断言在 `terminalFrame.test.ts:332 report.children`（`expected [] to deeply equal ['ses_ext_kb2b']`）——属 `stopSessionCascade` 在 mock 下 children 枚举为空，**与 emitChildTerminalFrame/registerChildRelay 无关**。
- 时序：baseline 运行 14:11:46，`EurekaAgentService.ts` 编辑 14:16:48 ⇒ baseline 反映改前代码。
- **判定：改前既有残差，已闭合（非本改动引入）**。补充：e1e2「kernel 腿」在回归中绿，说明这是 KB-2b 特定桩的空 children，而非停链功能坏。

---

## 6. 收口评审清单

| 项 | 结论 |
|---|---|
| 契约 / 签名匹配 | ✅ 帧字段（childSessionId/childKernelSessionId/parentSessionId/terminal/reason/cause/atMs/decision）与契约值域一致；`runToken?` add-only |
| 无放宽既有断言 | ✅ 原 11 案断言未改（KB-1b/KB-3a 仍断言恰一帧） |
| 无镜像 mock | ✅ 真实 GES 路由 + 真实 `emitChildTerminalFrame` + 真实 SessionStreamBus 订阅 |
| 窗口常量标定 | ✅ N/A（A1/A2 全同步确定性，无计时器、无 sleep） |
| 证据引用最小粒度 | ✅ 本文均给 file:line / 输出原文 |
| 无低价值登记 | ⚠️ 变更档 §A2「同 run 只一帧」属**过度声明**（见 §3a），应降为「同 runToken 只一帧」并登记跨源残差 |

---

## 7. 未闭合 / 当前不可判定汇总

| 项 | 三值 | 风险 |
|---|---|---|
| A2「同 run 只一帧」跨源（natural ns:* vs stop/cascade __legacy__） | **未闭合（FAIL 该子claim）** | 中：2 帧 + 事实 store 分叉（`nodeFactsStore.ts:47-70`） |
| 会话复用后核 `seq` 是否跨 run 单调（旧 token 压制新 run） | 当前不可判定 | 中：需核 seq 复用取证 |
| idle + terminal 同源推导 token 是否稳定一致（`ns:seq` vs `ns:terminalId` vs `Date.now`） | 当前不可判定 | 低-中：同 completion 双 natural 帧可能 |
| kernel-only 腿自然完成不观测 | 未闭合（设计覆盖缺口） | 低-中：仅靠 stop/cascade |
| 治理桥 spawn 是否得 relay | 当前不可判定 | 低 |
| `Map` 生命周期内单调增长（非严格有界） | 已澄清（低 CAVEAT） | 低 |
| 全量 typecheck（web+node） | 当前不可判定（未独立重跑） | 低 |

---

## 8. 是否建议进入 A3 / 活测

- **A1 可作为独立修复进入活测**（自然完成补帧：已闭合、红先证成立、回归零损、写面隔离）。
- **A2 建议先补 (a) 跨源用例与最小修法**（共享 run 命名空间或 first-wins），或**显式降级声明为「同 runToken 一帧 + 已知跨源双帧残差」并经人类裁决**后再并入 A3。当前直接以「同 run 只一帧」名义合流 = 过度声明（§3a 已证伪）。
- **A3** 与本次授权解耦（主进程镜像未在 cherry-write-surface，闸门包正确），本验证**不构成 A3 授权意见**；A3 落地前应先只读抓 `GET /api/governance/child/{sid}/status` 的 `data.status` 词表（契约 §5 亦如此要求）。
