# F02-ROUND5-BRIEF · F-02 终止链第五轮简报（文本同叙事版）

> **身份**：F02-EXTREME5 组 lead｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096 / 桥 8770 本轮启动后只读 attach；人类 Cherry 23333 未触）。
> **性质**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND5.html` 的**文本同叙事版**；HTML 为主阅读入口，本文件用于文本检索。两者数字一致。
> **技术附录**：`F02_DEEP_DIVE_5.md`。上一轮：`F02_ROUND4_BRIEF.md` / `F02_TERMINATION_REPORT.html`。
> **未宣称**：f34 完全闭合；O5 live 已取得；O2/O3 为「全链加速」；reload n=1 统计结论。

---

## 〇、30 秒总览

| 指标 | 数值 | 说明 |
|---|---|---|
| 点击→真实终态 single | 636 → **475 ms**（−25.3%） | Round4 post-N → Round5，n=8 |
| parent | 1120 → **892 ms**（−20.4%） | n=8 |
| deep | 932 → **727 ms**（−22.0%） | n=8 |
| chain | 674 → **556 ms**（−17.5%） | n=8 |
| D_abort | single 342→299 / parent 726→593 / deep 404→326 / chain 346→291 | A_stop 未变（O5 未上 binary） |
| O5 live | **UNDECIDABLE** | 核跑预编译 binary，未重建 |
| renderer crash | 0；F40 全 PASS | 五场景 |

**一句话**：O2 让「停止前枚举」不再挡在 abort 前面；O3 让级联「信核的递归取消回执、跳过重复中断」（但仍确证 idle 才发帧，严格守 F6）；四场景点击→真实终态降 18–25%。**O5（250ms settle）已完成代码级剖析与源码优化，但未重建内核二进制 ⇒ 未取得 live 收益**——这是下一轮唯一剩下的真实杠杆。

### 30 秒七问

1. **本轮目标**：落实 F1/F2/F3（O2 后置、O3 B+C、O5 深剖+优化），live 前后对比，更新 HTML，解释或证伪是否仍无技术栈/信道/架构空间。
2. **做了什么**：O2/O3 代码 + 单测 + typecheck；O5 逐代码路径剖析 + 源码改 + 单测；起共享核桥 + dev-45 + F40 preflight PASS；五场景 live（F6-safe 重测）。
3. **改了什么**：`EurekaAgentService.ts`（terminateClusterNode / SessionCascadeScope / runSessionCascade）；`opencode/.../processor.ts`（settleDeadline）。
4. **核心结果**：点击→真实终态 −18~−25%；O3 live 命中 32 次 confirmed-idle；O5 源码就绪但 live 未取。
5. **距目标**：真实终态仍受 A_stop（250ms settle）约束；再降需 O5 binary；「<300ms 真实终态」仍不可达，体感靠 O8。
6. **新分叉**：无新设计分叉；未决 = O5 binary 重建授权窗口、reload n≥10、provider/SSE/负载/deep>3。
7. **下一步**：O5 binary 重建（共享面授权 + 回滚 runbook）→ 复测；O2 契约语义 s0601/Geass 落 CHANGELOG。

---

## 一、这一轮做了什么 / 改了什么

| 项 | 文件 | 行为 | live | 证据 |
|---|---|---|---|---|
| **O2** 真正后置 | `EurekaAgentService.ts` terminateClusterNode | abort **先发**；`kernelTreeDescendants` 与 abort **并发**；activity/affected 在 abort 后 best-effort；preBusy/descendantPairs/registry 仍停止前快照 | 已上线（typecheck 0；f27ClusterActions 43/43；计入 D_abort/D_total） | DEEP5 §二 |
| **O3** B+C | 同上（SessionCascadeScope + runSessionCascade） | 把 `abortK.affectedSessionIds` 作为 `kernelConfirmedCancelled`；命中后代**跳重复 interrupt**，**仍确证 idle** 才发子帧；未确证回退原链 | 已上线（84/84；live 命中 32 次） | DEEP5 §三 |
| **O5** 250ms | `opencode/.../processor.ts` cleanup | `settleDeadline = aborted ? "1 millis" : "250 millis"` | **UNDECIDABLE**（binary 未重建）；typecheck 0 + processor-effect 16/16 | DEEP5 §四 |
| **HTML** | `F02_TERMINATION_REPORT_ROUND5.html`（新主入口）+ 旧报告顶部横幅 | 固定时间链/名词/时间段/发生/分析矩阵 + 悬停解释 + 图表解释 | — | 本简报 |

**没做的**：未写 `public/**`/`current-note`/`DECISION_SHEET`/23333；未重建/替换共享核二进制；未宣称 f34 完全闭合；reload 仅 n=1（UNDECIDABLE）。

---

## 二、O5 250ms settle：到底怎么运作（F3 核心）

- **位置**：`processor.ts cleanup()` 对残留 `ctx.toolcalls` 做 `Deferred.await(call.done).timeout("250 millis")`，`concurrency:"unbounded"`。
- **每个会话 +250ms 还是每工具？**：每个被中止会话一个 ≤250ms 窗口（并行），非每工具；仅当 abort 时有在跑工具才触发。
- **原意图**：优雅排空——让将返回的工具记真实结果，避免误标 aborted。
- **为什么在 abort 路径保证不了**：流 fiber 已断 ⇒ 无 tool-result ⇒ 残留 `done` 永不 settle ⇒ 必烧满。已完成的工具已被 `settleToolCall` delete，不在循环内。
- **是否天然永远挂 250ms**：有在跑工具必挂满；无则 0。parent ≈ 2×250（子树并行 cleanup + target cleanup）——实测 parent D_abort ≈593ms 吻合。
- **为何计入 A_stop**：`Runner.cancel` 的 `Fiber.interrupt(run.fiber)` await `ensuring(cleanup())`（含 250ms）→ abort 响应延迟。
- **优化**：`settleDeadline = aborted ? "1 millis" : "250 millis"`。源码已改（f34 §九 定向改核授权），**binary 未重建 ⇒ live UNDECIDABLE**；预期再降 ~250ms/层。

---

## 三、live 前后对比（F6-safe；Round4 post-N 基线）

| 场景 | D_abort R4→R5 | D_total_click R4→R5 | D_proj R4→R5 | n |
|---|---|---|---|---|
| single | 342→**299** | 636→**475**（−25.3%） | 577→467 | 8 |
| parent | 726→**593** | 1120→**892**（−20.4%） | 979→865 | 8 |
| deep | 404→**326** | 932→**727**（−22.0%） | 802→716 | 8 |
| chain | 346→**291** | 674→**556**（−17.5%） | 643→549 | 8 |
| reload | 326→311 | 9415→9154 | 9396→9151 | 1（UNDECIDABLE） |

归因：D_total 降由 O3（级联后处理变快）+ O2（枚举不与 abort 串行）共同贡献；A_stop 未变；跨轮 n=8 vs n=10 有方差。

---

## 四、仍无技术栈 / 信道 / 架构优化空间？逐项

| 方向 | 是否还有空间 | 依据 |
|---|---|---|
| 技术栈下移 | 否 | A_pre 已 25ms，主项在核/跨进程；下移本地计算无收益（分叉2） |
| 信道加宽（UDS/共享内存） | 否 | 桥 RTT ~40ms，压不动 250ms 算法死等；共享面风险>收益 |
| 架构「异步 settle 先回 abort」 | 否 | 违反 T-13；F6 永久否决 |
| 核 settle 分级 | 是，等价 O5 | 已实现更彻底版，待 binary |
| D_proj | 近下限 | N13；O3 后处理为主要可动项 |
| reload 9.1s | 不在终止链 | hydrate/重锚；10/10 锚点即 terminal |

**结论**：剩余唯一显著杠杆 = **O5 二进制重建（共享面授权窗口）**；信道/技术栈下移经证伪无实质空间；抢先帧被 F6 永久否决。

---

## 五、分叉与未决（相对第四轮）

| # | 分叉 | 第五轮 |
|---|---|---|
| F1 O2 后置 | — | **已裁 + 已实现 + live** |
| F2 O3 B+C | — | **已裁 + 已实现（F6 严格）+ live** |
| F3 O5 250ms | — | **已深剖 + 源码改；binary 未重建 ⇒ live 未取** |
| F4 跨进程 terminating | — | 暂不考虑（人类） |
| F5 confirmedAt | — | 保持现状（人类） |
| F6 抢先终态帧 | — | **永久否决（人类）；代码严格守** |

**未决（下一轮）**：① O5 binary 重建授权窗口 + 回滚 runbook；② reload n≥10；③ provider/SSE/负载/deep>3（UNDECIDABLE）。

---

## 六、证据 / 复算 / 交接

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（F40）；五场景全 PASS；`--approved-overrun --approval-ref F02-EXTREME-dev45`。
- **样本**：`f02deep4/round5b_{parent,deep,chain}/timeline.json`；`round5_single`；`round5_reload`；适配器证据 `f02deep5/*_f40/**`。
- **复算**：直接读上述 `timeline.json` 的 `deltas.{D_abort,D_proj,D_total_click}` 取 p50。O3 命中：grep dev45 stdout `F20-E1/O3 cascade child confirmed idle (interrupt skipped`。
- **交接三值**：O2 已闭合；O3 已闭合；O5 源码已改、live UNDECIDABLE；reload 统计 UNDECIDABLE；f34 完全闭合未宣称。

---

## 七、三段交接（rules-5）

- **(1) 工程过程**：读四锚 + DEEP4/FORKS/ROUND4 → 加载 G0/lelouch + performance-lowering-meta → O5 逐代码剖析 + 派叶改源码 → O3 加 scope 字段 + 快速路径 → O2 abort 先发 + 并发枚举 + activity 后置 → typecheck 0 → 修 f27ClusterActions 7 红 → O3 自纠守 F6 → 84/84 → env_up + dev-45 + preflight PASS → 五场景 live（含 F6-safe 重测）→ HTML + 本文 + DEEP5 → 清理。
- **(2) 交接状态**：见 §六三值。
- **(3) 接续**：O5 binary 重建 → 复测；reload n≥10；O2 契约语义 s0601/Geass；provider/SSE/负载/deep>3 另批。**不得**把 O5 源码当 live 已取得；不得宣称 f34 闭合。

---

*F02-ROUND5-BRIEF｜2026-11-09｜dev-45 offset45（共享核4096/桥8770 本轮启动后只读；23333 未触）｜O2+O3(F6严格) live｜O5 深剖+源码改（binary 未重建 ⇒ UNDECIDABLE）｜D_total_click single −25.3% / parent −20.4% / deep −22.0% / chain −17.5%｜不宣称 f34 闭合*
