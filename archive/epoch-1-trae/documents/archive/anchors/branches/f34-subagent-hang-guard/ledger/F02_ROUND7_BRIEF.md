# F02-ROUND7-BRIEF · F-02 终止链第七轮（R6 式重交付版）

> **身份**：F02-EXTREME7 / R7 重交付｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378）｜共享核 4096（PID 26016）· 桥 8770（PID 22904）· 人类 Cherry 23333 **均未重启、未触**。
> **性质**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND7.html` 的**文本同叙事版**；HTML 为主阅读入口，本文件用于文本检索，两者数字一致。本版按 R6 HTML 的「全景 + 首屏 + 固定结构 + 图表解释」重新组织；旧版（12:18 的 R7b 简版）备份为同目录 `.pre_r6style_20261109.bak`。
> **技术附录**：`F02_DEEP_DIVE_7.md`。上一轮：`F02_ROUND6_BRIEF.md` / `F02_TERMINATION_REPORT_ROUND6.html`（顶部已标注被 ROUND7 取代）。
> **变更档**：`.trae/documents/20261109_模块0_F02第七轮报告R6式重交付.md`（本轮）；实现档 `20261109_模块0_F02第八轮渲染段优化与R7实测.md` + `20261109_模块0_F02第七轮Dproj拆解与渲染段定位.md`。
> **未宣称**：f34 完全闭合；＜300ms 达成；七类 PASS；R7b 有任何可测净收益；任何单项改动造成退化。

---

## 〇、30 秒总览

| 指标 | 数值 | 说明 |
|---|---|---|
| D_proj p50 / p95 | **637.3 / 854.0 ms** | R7 live，n=157（逐样本再拆解） |
| A_main（record→主进程帧） | **166.0 ms** | R6 137.0 → R7 166.0（+29.0，未优化对照段） |
| B_render（帧→UI） | **475.1 ms** | R6 411.4 → R7 475.1（+63.7）；占 ~74.5% |
| D_total_click p50 | **648.9 ms** | single 597.4ms；R6 full 567.5ms（+81.4） |
| ＜300ms 点击→UI | **未达** | single 缺口 297.4ms；总体缺口 348.9ms |
| R7b 可测净收益 | **0（无证据）** | 四项改动全部未做 feature-off A/B |
| f34 完全闭合 | **未宣称** | 七类 OBSERVABLE ≠ PASS |

**一句话**：R6 把核侧「收费站」拆了（D_abort→36ms），车流堵在下一个隧道口。R7 用 R6 原始日志逐样本再拆解，第一次量出隧道口：`D_proj = 137ms（主进程）+ 411ms（渲染层）`；R7b 对渲染层做了四项优化，但 live 显示 D_proj 637.3ms、B_render 475.1ms——**没有测到收益，反而更慢**。A_main 对照段同样 +29ms，说明运行条件漂移；逐项因果保持 **UNDECIDABLE**，不洗白为「方差」。

### 30 秒七问

1. **本轮目标**：沿 R6「D_proj 是唯一剩余大项」的结论，把 D_proj 拆成 A_main / B_render，定位敏感段；再把 R7b 的渲染段优化（P1-a/P1-b/P2/F6）落地并用 R7 live 复测。
2. **发生了什么**：R7 只读再拆解（R6 数据，n=124）先定位 B_render≈74%；R7b 落地四项改动；R7 live（n=157）显示 D_proj 反而 555.4→637.3，B_render 411.4→475.1。
3. **改了什么**：P1-a 主进程 delta 合批 + terminal 优先；P1-b flushSync 提交；P2 subtreeActivity 等价守卫 + 模块12 memo；F6 预终止 overlay 让位。无产品契约/公共资产改动。
4. **R6 vs R7 数字**：D_proj 555.4→637.3（+81.9）；A_main 137.0→166.0（+29.0）；B_render 411.4→475.1（+63.7）；single D_total_click 535.1→597.4（+62.3）；总体 D_total_click 567.5→648.9（+81.4）。
5. **为什么没达标**：B_render 仍占 74.5%（475.1ms）；R7b 只改「事件到达后的调度」，未触及 IPC 投递前/后的耗时；live 没有看到 B_render 下降，＜300ms 仍差 297.4ms（single）。
6. **最大怀疑点**：① **环境/样本漂移（最强证据）**——A_main 对照段 +29ms；② **P1-b flushSync（最高代码嫌疑）**——同步渲染可能阻塞主线程，但未隔离；③ **样本组成**——R6 再拆解 n=124 vs R7 n=157，deep/multi/long-tail 批不同。不是一句「方差」能代替。
7. **下一步**：先插桩把 B_render 拆成 IPC 投递 / 事件派发 / React commit / paint；再对 P1-b 做 feature-off A/B；依结果决定是否回退 flushSync；不整体回滚 F6。见 §七。

---

## 一、这一轮做了什么 / 改了什么

| 项 | 文件 / 动作 | 结果 |
|---|---|---|
| R7 只读再拆解 | `f02deep7/log_decompose.py` | R6 原始日志 + `round6_*/timeline.json` 逐样本拆 A_main/B_render；124/124 匹配；恒等式成立 |
| R7b P1-a | `sessionStreamDelivery.ts`（新建）+ `sessionStreamIpc.ts`（接线） | delta ~16ms 合批；terminal 帧先发再 flush；env 可回退 |
| R7b P1-b | `useClusterTerminalFacts.ts` / `subagentTerminal.ts` / `AgentSessionMessages.tsx` | `flushSync` 提交终态；抛错回退普通 dispatch |
| R7b P2 | `subtreeActivityStability.ts` + `ClusterTreeTrigger.tsx` + 模块12 `ClusterTreeCanvas` memo | 结构等价守卫，避免 1.5s tick 整树重算 |
| R7b F6 | `preTerminationOverlay.ts` + 模块12 `ClusterTreeNode.tsx` | 真实终态压制 pre-terminating overlay；语义修复，不计时 |
| R7 live | `f02deep7/round7_*/timeline.json` | n=157（single 20 / tool 22 / chain 23 / parent 23 / deep 24 / multi 22 / long-tail 23）；未跑 reload |
| 报告重交付 | `make_round7_report_r6style.py` + `charts_round7_r6style/*.png` | R6 式 HTML + 6 图 + 本 BRIEF |
| **未做** | 产品契约 / public / current-note / DECISION_SHEET / 23333 | 均未改；未重启共享核/桥 |

---

## 二、D_proj 分解（R6 vs R7）

**核心等式**：`D_proj = A_main（record→主进程帧）+ B_render（帧→UI）`。逐样本恒等（157/157，最大误差 0.0ms）；p50 分段因分位不可加，和与 D_proj p50 有小差。

| 段 | 定义 | R6 p50 | R7 p50 | Δ | 占 D_proj | 节点 / 技术栈 |
|---|---|---:|---:|---:|---:|---|
| A_main | `t_frame_emit − t_record` | 137.0 | 166.0 | +29.0 | ~26% | 核 abort 受理 → 主进程 stopGovernanceChild（interrupt → 50ms×N 确认 → final）→ emitChildTerminalFrame → bus.publish（opencode 核 / Electron 主进程 / IPC） |
| B_render | `t_ui − t_frame_emit` | 411.4 | 475.1 | +63.7 | ~74% | webContents.send → 渲染层 onChunk → handleSubagentTerminal → dispatchEvent → useClusterTerminalFacts → vm/layout → ClusterTree → DOM（Electron IPC / React 19 / Redux / 模块12） |
| D_proj | `t_ui − t_record` | 555.4 | 637.3 | +81.9 | 100% | 逐样本恒等：A_main + B_render = D_proj |

> **分位不可加**：R6 分段 p50 之和 137.0+411.4=548.4 ≠ D_proj p50 555.4；R7 166.0+475.1=641.1 ≠ 637.3。逐样本与均值口径恒等（R6 均值 142.5+423.6=566.1；R7 均值 179.8+475.6=655.4）。

### 2.1 七类拆解（R7 live p50）

| 场景 | n | D_proj | A_main | B_render | B 占 D_proj | R6 D_proj | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| single | 20 | 595.0 | 145.0 | 439.0 | 73.8% | 524.0 | +71.0 |
| tool-in-flight | 22 | 642.6 | 165.5 | 466.4 | 72.6% | 504.6 | +138.0 |
| chain | 23 | 641.2 | 161.0 | 491.1 | 76.6% | 562.3 | +78.9 |
| parent | 23 | 680.4 | 180.0 | 490.6 | 72.1% | 603.0 | +77.4 |
| deep | 24 | 637.2 | 168.0 | 476.6 | 74.8% | 546.4 | +90.8 |
| multi-session | 22 | 676.0 | 162.5 | 503.7 | 74.5% | 585.5 | +90.5 |
| long-tail | 23 | 589.3 | 172.0 | 436.0 | 74.0% | 658.0 | −68.7 |
| **汇总** | **157** | **637.3** | **166.0** | **475.1** | **74.5%** | **555.4** | **+81.9** |

- B_render 跨场景 436–504ms；最小场景 single 也 439ms ⇒ **近常数开销，不是树规模**。
- A_main 与场景弱相关（145–180ms），主要由确认轮询拍数与桥 RTT 决定。

---

## 三、第七轮做了什么（逐项「预期 / 实际 / 回滚 / 证据」）

| 项 | 改了什么 | 预期收益 | 实际（R7 live） | 是否回滚 | 证据 | 判定 |
|---|---|---|---|---|---|---|
| P1-a delta 合批 + terminal 优先 | delta 入队 ~16ms 合批；terminal 先发再 flush；env 可回退 | 降低 IPC 队列深度，终态不排在 delta 后 | B_render 未下降；A_main 不受影响 | 未回滚 | F40 PASS（p1a_r2，2.59s；变更档记 9 passed） | 无实测收益；**terminal 不会被本改动延迟**（结构证伪 H2） |
| P1-b flushSync | `eureka:cluster-terminal` 监听内用 `flushSync` 包 `setFacts`；块 dispatch 同步；抛错回退 | 终态在下一帧绘制前落 store | B_render 未下降；无证据改善 | 未回滚 | F40 PASS（p1b_p2，4.74s） | **最高嫌疑**；净效应 UNDECIDABLE |
| P2 subtreeActivity/memo | 结构等价守卫 + 模块12 memo | 减少无关 tick 整树重算 | B_render 未下降 | 未回滚 | F40 PASS（p1b_p2） | 无实测收益；提交边界未隔离 |
| F6 预终止让位 | `shouldShowPreTerminating` 纯函数 | 语义正确，不计时 | 语义正确；不改变 D_proj | 未回滚 | F40 PASS（f6_r2，2.08s；首跑 BLOCKED RSS） | 保留（语义修复） |

> **诚实补正**：P1-a 首跑 `BLOCKED(resource_rss_high)`、复跑 `p1a_r2` PASS；F6 首跑同样 BLOCKED、复跑 `f6_r2` PASS；P1-b/P2 首跑 PASS。证据目录 stdout 只留命令行，未留 vitest 用例数；「9 passed」来自变更档/交互输出，未在 evidence 目录二次固化——报告侧证据缺口。

---

## 四、为什么反而退化：H1–H5 可证伪假设

> 「方差大」只说明重复性差，不说明来源。以下把「方差」拆成五个可检验假设。

| 假设 | 支持证据 | 反证证据 | 判定 |
|---|---|---|---|
| H1 flushSync 同步阻塞 IPC/React | 同步渲染占用渲染主线程；与终态同 tick 可能推迟绘制 | flushSync 是渲染层作用域，不能改变主进程 A_main；A_main 对照 +29ms 独立说明漂移；调用点在事件监听器（非生命周期），且 try/catch 回退 | **UNDECIDABLE**（结构可阻塞，净效应未 A/B） |
| H2 优先级/合批延迟 terminal | 若 terminal 入 delta 队列，最多等 16ms | `dispatch()` 对 terminal 先 `sender.send(chunk)` 再 `flush(sessionId)`；terminal 从不进入 `pendingBySession` | **证伪（结构）** |
| H3 memo/tick 改变提交边界 | memo/等价守卫错误 bailout 可让 DOM 不随 facts 更新 | terminal facts 仍是 `ClusterTreeTrigger` vm 输入；`subtreeActivityMapEqual` 只作用 subtreeActivity（代码阅读，未插桩） | **UNDECIDABLE**（缺 t_evt/t_commit/t_paint） |
| H4 宿主负载 / 样本漂移 | R7b live 在断电恢复后跑；A_main 也 +29ms；n=157 vs 124 批组成不同 | 样本漂移不能单独解释 B_render +64ms（A_main 只 +29ms）；无同条件 feature-off 对照 | **支持（主因候选）**，但不能独占解释 |
| H5 多会话 fixture | multi B_render 503.7ms 最高；multi 首轮注入失效（D-T2） | single（最干净）也 +71ms；long-tail −69ms；R6 multi n=12 / R7 n=22 | **部分支持 / UNDECIDABLE** |

---

## 五、波普尔之剑取证

### 5.1 显式调用记录（先承认缺口）

- **上一轮缺口**：R7 只读拆解（DEEP7）只显式加载 `G0-zero-mask-meta-discipline-ritual`，**没有显式调用 `popper-sword`**；R7b 首版 HTML 也没有。上一轮退化归因缺少对抗性验证框架。
- **本轮显式调用**：`popper-sword`（骨架）→ 路由判定 coding 域（对端 = IPC→React→DOM 确定性渲染机制，时序/跨进程边界）→ 显式调用 `popper-sword-coding`；同时加载 `rb-research-brief-quality` 做写作对齐。

### 5.2 六步骨架落点

| 步骤 | 本轮落点 | 状态 |
|---|---|---|
| ① 定标尺 | 不变量：(a) 逐样本 A_main+B_render=D_proj；(b) frame_matched=n；(c) 对照段 A_main 不应因渲染改动而变；(d) 红先证判据非恒真 | 已定义 |
| ② 布探针 | 观测点 t_record/t_frame_emit/t_ui；基线 R6 再拆解（n=124）+ A_main 对照 + R6 full（n=158）；触发 R7 live 已采 | 已布（数据层） |
| ③ 证据勘察 | 逐项读 P1-a/P1-b/P2/F6 file:line；列 H1–H5；结构排除 H2 | 已做 |
| ④ 注入设计 | treatment=R7 live；control=A_main；**feature-off A/B 未跑**（需重启 dev-45 / 新 live，超出本轮只读重交付） | 未完成 |
| ⑤ 先红+归因 | P1-a 首跑 BLOCKED、复跑 PASS（9 passed）；**P1-b/P2/F6 只有负向断言，未见两跑制 RED** | 部分 |
| ⑥ 收口 | 不修码、不回滚、不宣称闭合；逐项因果 UNDECIDABLE；给下一刀插桩协议 | 未闭合（诚实） |

### 5.3 可用的对照 / 反事实

| 对照 | 做法 | 结果 | 能证明 / 不能证明 |
|---|---|---|---|
| 对照段 A/B | A_main 不经过渲染改动 | A_main 137.0→166.0（+29.0，+21%）；B_render 411.4→475.1（+63.7，+15.5%） | 能证明运行条件漂移，B_render Δ 不能全归因代码；不能证明 flushSync 净效应 |
| 比例对照 | B_render / D_proj 占比 | 74.1% → 74.5%（+0.4pp） | 能证明退化非渲染段独有；不能证明哪项改动 |
| 结构反事实 | 读 P1-a `dispatch()`：terminal 先 send 再 flush | terminal 从不入 pending delta 队列 | 能证明 H2 不成立；不能证明 P1-a 是否降低队列深度 |
| feature-off A/B | P1-b/P2 置 flag off，重启 dev-45，同条件 live | **未跑** | 不能证明任何单项净效应 → UNDECIDABLE |

### 5.4 红先证 / 器械自检

| 项 | 红先证 | 器械自检 | 判定 |
|---|---|---|---|
| P1-a | 变更档记：先红（模块缺失 RC=1）→ 绿（9 passed）；evidence `p1a_r2` PASS；首跑 BLOCKED(RSS) | vitest 确运行（child RSS 峰值 1323.9MB）；用例数未在 stdout 固化 | 红先证弱闭合（缺原始 RED 日志） |
| P1-b | 顺序断言 `flushSync:start → dispatch → flushSync:end`；抛错回退；**未见两跑制 RED** | F40 PASS（4.74s）；含负向断言 | 判据非恒真有弱证据；**红先证不完整** |
| P2 | 结构等价负向断言；**未见两跑制 RED** | F40 PASS（同上） | 红先证不完整 |
| F6 | terminal 压制 pre-terminating；首跑 BLOCKED、复跑 PASS | F40 PASS（2.08s） | 语义闭合；红先证不完整 |
| R7 live | n=157；frame_matched 157/157；恒等 0.0ms | timeline 有 157 条 samples；F40 有 preflight/result/time_wall；**无 t_evt/t_commit/t_paint 插桩** | 数据层 PASS；B_render 内部 UNDECIDABLE |

### 5.5 四值状态

| 判据 | 四值 | 依据 |
|---|---|---|
| ＜300ms（single / 总体） | **FAIL（目标未达）** | 597.4（+297.4）/ 648.9（+348.9）；目标判定，非产品缺陷判定 |
| B_render 内部 IPC vs commit/paint | **UNDECIDABLE** | 缺 t_evt/t_commit/t_paint |
| P1-b flushSync 净效应 | **UNDECIDABLE** | 无 feature-off A/B |
| P2 memo 净效应 | **UNDECIDABLE** | 无 A/B |
| H2 | **证伪（结构）** | terminal 先 send 再 flush |
| R7 live 器械自检 | **PASS（数据层）** | 157/157；恒等 0.0；F40 齐 |
| f34 完全闭合 | **未宣称** | OBSERVABLE ≠ PASS |

> **不洗白清单**：不声称「R7b 造成 +64ms 退化」；不声称「flushSync 无罪」；不声称「环境漂移解释了全部」；不把 OBSERVABLE 写成 PASS；不把拆解当 ＜300ms 达成。

---

## 六、图表索引（6 图，内嵌 HTML）

| 图 | 内容 | 看什么 | 说明什么 | 比喻 |
|---|---|---|---|---|
| 图1 | D_proj 曲线 + A/B 堆叠 | 左：R5/R6/R7 single 走势；右：R6/R7 总体 A/B | D_proj 上升主要来自 B_render（+63.7）；A_main 只 +29.0 | 收费站拆了，隧道口更堵 |
| 图2 | 七类 A/B 堆叠 | 每类蓝/橙段与 R6 黑点线 | 橙段 72–77%；single 也 439ms → 近常数 | 七个车队都堵同一隧道 |
| 图3 | 每轮 vs 300ms | 每轮柱高与红线距离 | R7 缺口 +297ms，比 R6 +235ms 更大 | 离终点线反而退了一步 |
| 图4 | R6 vs R7 七类前后 | 浅蓝/红柱与 Δ | 六类变慢，long-tail −69ms；样本组成不同 | 换了更慢的考场 |
| 图5 | 逐项改动效应/怀疑矩阵 | 预期/实测/隔离/回滚/嫌疑 | 全部未隔离；flushSync 嫌疑最高 | 五个嫌疑人都在场，无不在场证明 |
| 图6 | 假设裁决矩阵 | H1–H5 支持/反证/判定 | H2 证伪；H4 最有支持；其余不可判 | 先抓到环境，还没抓到代码 |

---

## 七、结论：回滚？下一刀？距 300ms 差多少？

### 7.1 R7 是否应回滚

**不整体回滚。** 理由：① 没有证据表明整体回滚能改善 ＜300ms；② F6 是语义正确性修复（真实终态压制预终止 overlay），不应因性能回滚；③ P1-a 的 terminal 优先在结构上不会延迟终态（H2 已证伪）。

**建议（需人类裁决，本轮未执行）**：先对 **P1-b flushSync** 做 feature-off A/B——它是唯一可能主动阻塞渲染主线程的改动，也是最高嫌疑；若 A/B 显示无收益或有害，再回退到普通 dispatch。P2 memo 保留但补 A/B。F6 保留。

### 7.2 下一刀应打 B_render 的哪个节点

**先打「事件到达 → React commit → paint」这段的观测，而不是先改代码。** 具体挂点：

| 观测点 | 挂在哪里 | 判读 |
|---|---|---|
| t_evt | `useClusterTerminalFacts.onTerminal`（`eureka:cluster-terminal` 监听入口） | t_evt − t_frame_emit = IPC/事件投递延迟；大 → 压 IPC/队列 |
| t_store | `setFacts` / `flushSync` 回调内 | t_store − t_evt = 事件派发 + store 写入延迟 |
| t_commit | `ClusterTreeTrigger` vm 生成后的 `useLayoutEffect` | t_commit − t_store = React commit 延迟 |
| t_paint | commit 后 `requestAnimationFrame` | t_paint − t_commit = 浏览器绘制/排队延迟 |
| t_dom | 既有 MutationObserver（`[data-cluster-node]`） | t_dom − t_paint = 视觉落点差 |

### 7.3 距 ＜300ms 差多少

| 口径 | 当前 p50 | 距 300ms | 说明 |
|---|---|---|---|
| single D_total_click | 597.4ms | **+297.4ms** | R6 535.1（+235.1）；R7 缺口更大 |
| 总体 D_total_click | 648.9ms | **+348.9ms** | R6 full 567.5；R7 n=157 |
| 结构化下界（估） | — | ≈90–150ms | 核 36 + 确认 10–50 + 渲染 25–50；物理可行但未证明 |

**不宣称闭合**：R7 交付的是定位、逐项改动记录与退化归因框架，不是 PASS；f34 完全闭合未宣称；＜300ms 未达；逐项因果 UNDECIDABLE。必须等 B_render 插桩 + feature-off A/B 后，才能谈「是否跨过 300ms」。

---

## 八、证据 / 复算 / 交接三值

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（F40）。
- **证据**：`f02deep7/{stats_round7.json, log_decompose_round7_live.json, f40/**, r7b_tests/**, round7_*/timeline.json, env_up_r7.json, cleanup.json}`；R6 基线 `f02deep7/log_decompose.json` + `f02deep6/stats_round6.json`。
- **复算**：读 `log_decompose_round7_live.json` 的 `samples[].A_main_ms / B_render_ms / D_proj_ms`，取 p50/p95；`stats_round7.json` 的 `tiers.<tier>.D_proj` 交叉核对。
- **恒等式**：157 样本 `|A_main + B_render − D_proj|` 最大 0.0ms；`frame_matched = 157/157`；R6 再拆解 n=124、匹配 124/124。
- **交接三值**：D_proj 宏观拆解 已闭合（只读复算）；瓶颈重定位 已闭合（证据支持）；B_render 内部 IPC vs commit/paint UNDECIDABLE；R7b 逐项净效应 UNDECIDABLE；＜300ms 未达；f34 未宣称闭合。

---

## 九、三段交接（rules-5）

- **(1) 工程过程**：R6 全景 + DEEP7 只读拆解 → 发现 B_render 主导 → 落 P1-a/P1-b/P2/F6 → R7 live（n=157） → 本报告按 R6 式重组织：补 popper-sword 显式调用、H1–H5、对照/A-B、红先证缺口、6 图。
- **(2) 交接状态**：见 §八三值。
- **(3) 接续入口**：① 按 §7.2 插桩 t_evt/t_store/t_commit/t_paint/t_dom；② 依判因落 P1-b feature-off A/B；③ 以 R6 量化级复测七类；④ 再评估是否回退 flushSync。不得把本报告当 ＜300ms 达成；不得据本报告宣称 f34 闭合。

---

## 十、历史关系

- 本 BRIEF 同时覆盖两段：**R7 只读再拆解**（n=124，基于 R6 数据）与 **R7b live**（n=157）；headline 用 R7b live，R6 基线用再拆解子集（n=124）与 R6 full live（n=158）分列，避免混淆。
- 本版取代 12:18 的 R7b 简版；旧 HTML 备份 `.pre_r6style_20261109.bak`，旧轮 ROUND6/ROUND5/base 顶部保留「已被 ROUND7 取代」横幅。

*F02-ROUND7-BRIEF（R6 式重交付）｜2026-11-09｜dev-45 offset45（核/桥/23333 未重启未触）｜R7 live n=157｜D_proj p50 637.3 = A_main 166.0 + B_render 475.1｜渲染段 74.5%｜R6→R7 +81.9ms｜＜300ms 未达｜逐项因果 UNDECIDABLE｜f34 未宣称闭合*
