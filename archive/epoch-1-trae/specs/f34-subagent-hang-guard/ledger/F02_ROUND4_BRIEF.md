# F02-ROUND4-BRIEF · F-02 终止链第四轮简报（文本同叙事版）

> **身份**：F02-EXTREME（极端优化组 lead，主线程）｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096 / 桥 8770 **只读 attach**；人类 Cherry 23333 **未触碰**）。
> **性质**：本文件是 `<test_reports/f34/f02_report/F02_TERMINATION_REPORT.html>` 的**文本同叙事版**；HTML 为主阅读入口，本文件用于文本检索/引用。两者数字一致，不得出现两套互相矛盾的结论。
> **技术附录**：`F02_DEEP_DIVE_2.md`（全链测绘/65 样本）、`F02_DEEP_DIVE_3.md`（O1/O8/O9 实现 + pre-O1 首屏）、`F02_DEEP_DIVE_4.md`（本轮原始方法/样本/统计）。**未决分叉权威独立卷**：`F02_DEEP_DIVE_4_FORKS.md`。
> **未宣称**：f34 完全闭合；N5 为全链加速；reload 9.6s 为终止语义缺陷；N2 预期收益为已取得。
> **证据口径**：pre-N = 50 样本（O1 后、N5 前）；post-N = 50 样本（O1 + N5）；五场景各 10，F40 全 PASS。

---

## 〇、30 秒总览：这一轮到底发生了什么

| 指标 | 数值 | 说明 |
|---|---|---|
| A_pre | **1129.8 → 24.7 ms**（−97.8%，≈46×） | 停止前枚举；post-N 22.3ms |
| D_abort | **1583.3 → 350.6 ms**（−77.9%） | 确认→核停；post-N 356.7ms |
| 点击→UI（single） | **636 ms** | post-N；parent 1120 / deep 932 / chain 674 |
| 未决分叉 | **6 个** | O2/O3/O5/跨进程 terminating/confirmedAt/抢先帧 |
| live 样本 | **100** | pre-N 50 + post-N 50 |
| reload 恢复 | **9.60 s**（D_proj）；渲染窗 9.29s | 10/10 锚点即 terminal |

**一句话**：O1 把「停止前点名」从 1.13s 压到 25ms；现在的主项是核真的断电（A_stop 325ms，占 D_abort 89.2%，pre-N 分解）和跨进程投影（D_proj 577–1076ms）；软件枚举已从 72.3% 降到 9.5%。**真实「点击→终态 <300ms」不可达**；可达的是「点击→有反馈 <100ms」（O8 预终止体感）。

### 30 秒七问

1. **本轮目标**：把 DEEP3 只有建模估计的 post-O1 效果换成 live 实测；完成 O4 的安全部分（N5）；审计 N2；把「距目标还差多少、下一步裁什么」摊平。
2. **做了什么**：dev-45 冷启 + F40 preflight ×2 PASS；pre-N 50 + post-N 50 样本（single/parent/deep/chain/reload 各 10）；D_abort 四段分解；N5 实现与复测；N2 实现后独立复算→撤回。
3. **改了什么**：**N5 上线**（`pollKernelSessionIdle` 走 push mirror）；**N2 未上线**（回滚）；**O1 本轮只做 live 确认**（前轮已落码）；**O8/O9 保持前轮实现**，本轮未新增专项 live 断言。
4. **核心结果**：A_pre 1129.8 → 24.7ms（−97.8%，≈46×；pre-N）；D_abort 1583.3 → 350.6ms（−77.9%；pre-N，post-N 356.7）；瓶颈从「停止前枚举」搬到「核中止」（A_stop 325ms，89.2%，pre-N 分解）。
5. **距目标**：点击→UI <300ms 未达（single 636 / chain 674 / deep 932 / parent 1120ms）；真实链结构性下限约 0.6s 量级（single）；<300ms 只能靠 O8 预终止体感。
6. **新分叉**：6 个未裁——O2、O3、O5、跨进程 `terminating`、`confirmedAt`、抢先终态帧。
7. **下一步**：继续压真实链 → 裁 O5；接受 affected 精度取舍 → 裁 O2/O3；补 O8/O9 专项 live；未覆盖场景受控扰动另批。

---

## 一、这一轮做了什么 / 改了什么

> 只写可核实事实。凡「估算 / 设计目标 / 未测」均显式标注，不把估算写成实测。

| 节点/优化项 | 文件 | 代码行为 | 测量前后 | 是否上线 | 证据 |
|---|---|---|---|---|---|
| **O1** 核树后代枚举 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `kernelTreeDescendants()` 从「分页扫描整张核会话表（25 页 / 4655 会话）」改为 `/session/:id/children` 子树 BFS；异常回退全表；节点上限 5000；环保护 | 枚举微基准：1 后代 **770.4→55.7ms（13.83×）**；8 后代 **834.3→176.2ms（4.73×）**；65 真实目标 p50 **32.5** / p95 89.3ms。live：A_pre **1129.8→24.7ms**；D_abort **1583.3→350.6ms** | **已上线**（前轮落码；本轮 live 确认） | `f02deep3/o1_benchmark*.json`；`f02deep4/pre_*/timeline.json`；`before_after.json` |
| **N5** 完成 O4 安全部分 | `EurekaAgentService.ts`（`pollKernelSessionIdle`） | 级联 idle 轮询从 `getKernelBusySessionIdsCoalesced`（HTTP）改为 `probeKernelBusyNearRealTime`（push mirror）；未就绪/过期回退 HTTP；不可达 `'unknown'` 保持 T-13 | A_cascade：parent **139.5→102.0ms（−37.5ms）**；deep +18.5 / chain +12（噪声）。目标链 D_abort 350.6→356.7ms（噪声） | **已上线**（`typecheck:node` EXIT 0） | `before_after.json`；`unit_n2n5_f40/**` |
| **N2** 活动路径改 children BFS | `sessionStreamIpc.ts`（`buildSubtreeActivityForSession`） | 拟把全表分页改 `/children` BFS。独立复算：O(后代) 次串行请求；大子树可能慢于「2s TTL 缓存的一次全表扫描 ~830ms」，逼近 4s deadline ⇒ `activityUnknown` 回归风险 | **预期省 ~700–800ms（估算，未实现）**；**未取得实测收益** | **未上线**（未落码；`pre_edit_snapshot/` 回滚） | `MATRIX_AUDIT.md`；`F02_DEEP_DIVE_4.md` §六；`pre_edit_snapshot/` |
| **O8** 预终止非终态 overlay | `modules/模块12_集群树可视化/src/view/preTerminationOverlay.ts`；`NodeActionPanel.tsx`；`ClusterTreeNode.tsx` | 确认点击后**同步**置 `pre_terminating` overlay；TTL 15s；**不写** `data-state=cancelled` / `terminalFacts`；真实终态优先；runId 变化清除；按 nodeId/requestId 幂等 | 设计目标：人类可感 <100ms；**不改真实 D_abort**。store 单测 **6/6**；`tsc --noEmit` RC0。**专项 live 未做 ⇒ UNDECIDABLE** | **已上线**（前轮落码；本轮未新增 live） | `F02_DEEP_DIVE_3.md` §八；O8 store 单测 |
| **O9** 面板 open 跨 reload 恢复 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | `open` 初值从 `sessionStorage['eureka.cluster.panel.open']` 恢复；toggle/close 持久化；异常/SSR fail-safe 回默认 false | 省 `ensure_panel_open` ≈**0.74–0.82s**（设计目标/前轮测量）。**O9 专项 live 未跑 ⇒ UNDECIDABLE** | **已上线**（landable part） | `F02_DEEP_DIVE_3.md` §八；`tsc` RC0 |
| **reload 观测** 非代码变更 | — | reload 后观察节点锚点状态与 DOM 翻转；分解 boot / 重锚 hydrate / flip | post-N n=10：**10/10 锚点即 terminal**；重载渲染窗 p50 **9.29s**（分项 p50：boot 208ms + 重锚/hydrate 8761ms + flip 225ms；**分项中位数不可直接相加**，渲染窗为各样本内相加后取中位）；`D_proj(reload)` p50 **9.60s** | **观测** | `post_r*/timeline.json`；`f02deep4_post_stats.json` |
| **Harness** F40 唯一入口 | `test_reports/_harness/test_entry_adapter.py` | dev-45 冷启；F40 preflight 两次；每 case 1 sample；代码级墙；证据九件 | pre-N 50 + post-N 50，**100/100 case PASS**；`clock_skew` p50 ≈ −1ms（<1.5ms）；0 renderer crash；共享核/桥只读 attach；23333 未触碰 | **证据** | `pre_*_f40/**`；`post_*_f40/**`；`preflight.json`；`cleanup.json` |

**本轮没有做什么（避免误读）**：

- **O2 / O3 / O5 / 跨进程 terminating / confirmedAt / 抢先终态帧**：均未实施——它们是分叉，需人类或 s0601 裁决。
- **N1 / N3 / N4 / N6**：因 A_pre 已仅 ~25ms，收益在 ±10ms 噪声内，改动风险 > 收益，不落码。
- **provider 黑洞 / SSE 断连 / 机器负载 / deep>3 层**：未测（UNDECIDABLE，依纪律不扰动共享面）。
- **未写** `public/**` / `current-note.md` / `DECISION_SHEET` / 23333；**未重启**共享核/桥；**未宣称** f34 完全闭合。

---

## 二、距目标差多少：目标 vs 现状

**目标要拆成两个，不能混**：

- **人类可感目标**：点击确认 → 界面有「正在终止」反馈 **<300ms**（理想 <100ms）。
- **真实终态目标**：点击 → 真实 terminal（`D_total_click`）尽可能短；受核 settle 与跨进程投影下限约束。

**结论先说**：在当前语义/契约下，**真实终态 <300ms 不可达**（结构性下限约 0.6s 量级）；**<300ms 体感可达**，但只能靠 O8 预终止 overlay。不要把两者混为一谈。

| 段 | 现状 p50（post-N） | 物理下限 / 性质 | 距 300ms | 预终止能覆盖？ | 需什么决策 |
|---|---|---|---|---|---|
| **D_total_click** 点击→UI | single **636** / chain **674** / deep **932** / parent **1120** ms | single 量级 **~595ms**（D_abort ~350 + D_proj 577 − D_record 332；分场景中位数不可直接相加，此为量级估算） | +336 / +374 / +632 / +820 ms | **体感可**（O8，<100ms）；**真实终态不可** | O8 已实现；真实链再降需 O5 或语义分叉 |
| **D_abort** 确认→核停 | single 342 / chain 346 / deep 404 / parent 726 ms | **~350ms 量级**（A_stop 325 + A_pre/guard ~20–57；不能低于 A_stop） | — | 否 | O5（核侧 250ms settle） |
| **A_pre** 停止前枚举 | single **15** / chain **21** / deep **32** / parent **52** ms（pre-N；N5 不影响） | IPC + DB + busy 快照，十几~几十 ms | **已达标**（不再是瓶颈） | 否 | 无；O1 已榨干 |
| **A_stop** 中断→核 abort 返回 | single **307** / chain **333** / deep **332** / parent **623** ms（pre-N） | **~325ms** ≈ 桥 RTT(~40) + 核 `processor.ts` 250ms tool settle + 回包尾 | — | 否 | **O5**（核基线例外 + 人类裁决） |
| **D_proj** 记录→UI 投影 | single **613** / chain **644** / deep **866** / parent **1076** ms | **~577ms**（N13 已压近下限） | — | 否（真实终态） | 接受；或改 confirmedAt / 抢先帧（**否决**） |
| **reload 恢复** | D_proj **9603ms**；重载渲染窗 **9290ms** | 不在终止链内；重载 hydrate/重锚面 | — | 否 | O9 已实现；剩余是应用 hydrate 面 |

> 注：A_pre/A_stop 取 pre-N 分场景（N5 不改变这两段路径；post-N pooled A_pre 22.3 / A_stop 331.0ms；post-N 分场景 A_pre 受个别离群样本影响，如 parent 100.4，故不用于结构性对照）。D_abort/D_proj/D_total_click 取 post-N（当前 head）。

### 点击→UI：目标 vs 现状

```
目标线 300ms ──────────────────────────────┐
single   636ms  ████████████████████████████░░░░░░░░░░░░░░
chain    674ms  ██████████████████████████████░░░░░░░░░░░░
deep     932ms  ████████████████████████████████████████░░
parent  1120ms  ██████████████████████████████████████████
满刻度 1200ms                                      （示意，非精确比例）
```

### 还差哪几段、各段需什么决策

1. **A_stop 325ms 是最大剩余段（占 D_abort 89.2%，pre-N 分解）**。≈ 桥 RTT ~40 + 核 250ms tool settle + 回包尾；渲染层/主进程压不动。唯一杠杆 = **O5**（缩短/分级核 settle），需核基线零改动例外 + 真核探针 + 人类裁决。
2. **D_proj 下限 ~577ms 已被 N13 压近；parent/deep 仍 1076/866ms（受子树规模/投影工作量影响）**。继续压只能改 `confirmedAt` 语义或从 abort 响应抢先发终态帧——两者都会让 UI 早于真实停（违反 T-13），**建议否决**；若坚持，须 s0601 + 全消费者回归 + 人类裁决。
3. **<300ms 体感**已由 O8 覆盖（确认后同步 overlay，<100ms）。但 O8 是**渲染层私面**，主进程/DB/record 不显示 `terminating`；要跨端一致 = 跨进程 `terminating` 契约（s0601）。
4. **affected 精度**（O2 后置枚举 / O3 削减级联确认）可换更快记录/UI，但会让 `affected` / `outcomes` 变 best-effort；需 s0601 + affected 回归 + 人类裁决。

> 比喻：拉总闸（A_stop）本身要 0.3s，电表回传（D_proj）要 0.6s；你能做的是「按下按钮立刻亮『正在拉闸』」（O8），但没法让电瞬间消失。

---

## 三、全链瓶颈矩阵（现在还慢在哪）

| 节点 | 当前量级 / 状态 | 是否瓶颈 | 说明 |
|---|---|---|---|
| **7h–7k 中断→桥→核 abort** | A_stop **325ms**（占 D_abort **89.2%**，pre-N 分解） | **是（主瓶颈）** | 核 `processor.ts` 250ms tool settle + 桥 RTT；O5 是唯一实质杠杆（核侧） |
| **8–12 记录/投影/DOM** | D_proj **577–1076ms**；A_confirm 62ms | **次瓶颈** | N13 已压近 ~577ms 下限；`D_record` −332ms 是戳记约定，不构成等待 |
| **7l cherry 级联确认** | A_cascade 45–134ms（parent 102ms） | 次 | N5 已把轮询换 push mirror（parent −37.5ms）；进一步削减 = O3 分叉 |
| **7e 核树后代（O1）** | A_pre pooled **24.7ms**（pre-N；post-N 22.3） | 否 | 全表分页已换 children BFS；软件枚举侧榨干 |
| **7d busy 快照** | ~36–44ms（含在 A_pre） | 否 | TTL 120ms + 单飞；O4 安全部分由 N5 覆盖级联侧 |
| **7g guard/预检** | A_guard 5ms | 否 | 安全门，保留 |
| **reload 恢复** | 9.29–9.60s | 不在终止链 | 重载后 hydrate/重锚窗口；10/10 锚点即 terminal |

> 全链节点矩阵（1–12 + 7a–7m + O8/O9；技术栈 / 同步异步 / 队列 / await / 重试 / 超时 / 必要性）见 HTML 折叠区与 `F02_DEEP_DIVE_2.md` §一 / `F02_DEEP_DIVE_3.md` §一。

> 比喻：这条链像接力赛。以前第一棒在出发前坚持「先把全公司花名册点一遍」；现在这一棒被删了，慢的是最后一棒「电网断电」和「电表回传」。

---

## 四、证据图：8 张图看懂

> HTML 内以 base64 内嵌，离线可开；此处给 PNG 路径与解释。每张图下给出「看什么 / 说明什么 / 比喻」。

1. **图 1 · post-O1 single 瀑布** —— `charts/f4_waterfall_single.png`
   - 看什么：从确认 `t_decide` 到 UI 终态 `t_ui` 的四段：A_pre 只占一条细边，A_stop 与 D_proj 是两根主柱；`D_record` 为负（柱形回退）。
   - 说明什么：O1 后真实链的耗时结构已经变了——继续压枚举没有意义；剩余在核停与投影。
   - 比喻：拉闸前的「全楼点名」已从流程里删掉，剩下的是电网断电和电表回传。

2. **图 2 · D_abort 分解 / 瓶颈搬家** —— `charts/f1_bottleneck_moved.png`
   - 看什么：pre-O1 vs post-O1 的份额条：A_pre **72.3% → 9.5%**，A_stop **26.4% → 89.2%**。
   - 说明什么：优化命中了正确的段：枚举被榨干，核停成为主项。
   - 比喻：原来堵在收费站；收费站拆了，车流改堵在隧道里。

3. **图 3 · post-O1 场景热力** —— `charts/f5_heatmap.png`
   - 看什么：行=指标、列=场景；A_pre 一行基本熄灭；A_stop / D_proj 仍亮；parent 最亮。
   - 说明什么：五场景的剩余成本都在核停/投影，不在枚举；parent 的 A_stop 更大，因核要递归取消 2 个忙子。
   - 比喻：体检热图上旧病灶已退，新的两处炎症还在。

4. **图 4 · 火焰（pre-O1 历史采样）** —— `charts/04_flame_pipeline.png`
   - 看什么：上排是 D_abort 内部宽度，A_pre 最宽；下排是核停之后的 D_record（负）与 D_proj。
   - 说明什么：这是 **O1 前**的快照，用来说明「为什么当时把 A_pre 当主攻」。O1 后该块已缩到 ~25ms（见图 5），**不要拿这张图当现状**。
   - 比喻：一张旧地图，标的是已经拆掉的那座收费站。

5. **图 5 · A_pre 塌缩 vs A_stop 稳定** —— `charts/f2_apre_collapse.png`
   - 看什么：两根柱子 pre→post：A_pre **1129.8 → 24.7ms（−97.8%）**，A_stop **358.5 → 325ms（−9%）**。
   - 说明什么：软件枚举被榨干，核中止几乎不动；继续在渲染层优化 A_pre 是无效功。
   - 比喻：你把「找人」从 19 分钟压到 25 秒，但「断电」仍要 5 分钟。

6. **图 6 · O1 枚举微基准前后** —— `charts/05_o1_before_after.png`
   - 看什么：1 后代 / 8 后代两组的 before/after p50：**770.4→55.7ms（13.83×）**、**834.3→176.2ms（4.73×）**；集合等价。
   - 说明什么：O1 的机制是真实的，且不是用「少停」换速度（集合等价）；真实目标 65/65 BFS 成功，p50 32.5ms。
   - 比喻：以前查整栋楼的花名册，现在只查这一户的户口本——名单一个不少。

7. **图 7 · reload 恢复子相位（post-N，n=10）** —— `charts/f6_reload_subphase.png`
   - 看什么：boot **208ms** / 重锚与 hydrate **8761ms** / flip **225ms**（分项 p50，不可直接相加；渲染窗 9290ms 为各样本内相加后取中位）；**10/10 锚点命中时已是 terminal**。
   - 说明什么：reload 长尾属于「重载后重新可用」；终止语义没有缺陷。不要把 9.6s 当成投影时延。DEEP4 简报的 ≈9.0s 是粗略记法，按 `post_r*` 样本复算为 9.29s（渲染窗）/9.60s（含记录前间隙）。
   - 比喻：电其实已经断了；只是总闸房重新开门要时间。

8. **图 8 · 非 reload D_total_click 箱线（pre-N vs post-N）** —— `charts/f7_box_total.png`
   - 看什么：两组箱线基本重合，中位 ~636–668ms；N5 前后没有系统位移。
   - 说明什么：N5 的收益在级联确认侧（parent A_cascade −37.5ms），不在点击→UI；不要把它宣传成「全链加速」。
   - 比喻：你给后厨加了一个传菜窗口，前厅上菜时间没变——因为它本来就不是瓶颈。

---

## 五、新分叉：6 个未决项

> 本轮均**未实施、未裁决**。每项给出「问题 / 选项 / 影响 / 不裁的后果」；权威独立卷 = `F02_DEEP_DIVE_4_FORKS.md`。

| # | 分叉 | 一句话问题 | 需谁裁 | 不裁的后果 |
|---|---|---|---|---|
| F1 | **O2** 先 abort 后枚举 | 要不要把 affected 快照降级为 best-effort，换取尾部枚举抖动消除？ | 人类 + s0601 | 大子树尾部仍抖（p99 226.6ms），但稳态无显著损失 |
| F2 | **O3** 削减级联确认 | 核已递归取消整树，cherry 是否还要逐子确认？ | 人类 + s0601 | A_cascade 仍 45–134ms；非当前主瓶颈 |
| F3 | **O5** 核 250ms tool settle | 要不要动核基线，缩短/分级 tool settle？ | 人类 + 核侧变更 | A_stop 固定 ~325ms；真实链无法再显著下探 |
| F4 | **跨进程 terminating** | 预终止态是否升格为跨进程 canonical 状态？ | 人类 + s0601 | 主进程/DB/record 与 UI 中间态不一致；人类可感已够 |
| F5 | **confirmedAt** 语义 | 要不要把确证戳改到请求时刻？ | 人类 + s0601 | D_record 维持恒负；不影响正确性 |
| F6 | **抢先终态帧** | abort 响应到达即发 `cancelled`？ | **建议否决** | 维持 T-13「unknown ≠ 已停」；否则 UI 早于真实停 |

### F1 · O2：先发 abort，再枚举 affected

- **现状**：`terminateClusterNode` 顺序为「冻结 descendantPairs / target 映射 / busy 快照 / 子树枚举 → stopGovernanceChild」。A_pre 已仅 24.7ms。
- **问题**：是否允许「停止后森林重写」早于 affected 快照，使 `TerminalRecord.affected` / `affectedRuns` 变为 best-effort？该字段是 **f39 契约可见**，不是渲染层私面。
- **选项**：
  - (a) 维持现状：枚举先行，affected 精确；零风险，收益≈0。
  - (b) 并行化：枚举与 abort 发送并行，但 abort 生效点仍等枚举完成；只省 IPC/DB 空档，语义不变，收益小。
  - (c) 真正后置：abort 先发，affected 降级 best-effort；须 s0601 + affected 回归 + 人类裁决。
- **影响**：affected 精度下降；f39 契约消费者可能看到不完整集合。
- **不裁后果**：大子树/高负载时 A_pre 尾部仍抖（p99 226.6ms / max 280.4ms），但稳态损失 ≤25ms；建议优先做「会话树增量索引」而非降级 affected。

### F2 · O3：削减 cherry 级联确认

- **现状**：核 `cancel` 递归取消整棵会话树；cherry `runSessionCascade` 仍对每个子发 interrupt + poll。N5 已把 poll 换 push mirror（parent 139.5→102.0ms）。
- **问题**：是否可以跳过逐子确认，直接以「核级递归取消事件」为唯一确证源？
- **选项**：(a) 保持逐子确认（现状，N5 已优化轮询通道）；(b) 核递归取消事件为唯一确证源（需核事件面支持 + 契约变更）；(c) 对已知 kernel-only 后代跳过重复 interrupt（幂等，仍需确认）。
- **影响**：`record.affected` / `outcomes` 的「unknown vs cancelled」确证精度。
- **不裁后果**：A_cascade 仍在 45–134ms；当前 A_stop 325ms 才是主瓶颈，故不裁不致命。

### F3 · O5：核 `tool settle` 250ms（最大剩余杠杆）

- **现状**：`opencode/packages/opencode/src/session/processor.ts:582` 中止时对每个工具 `done` 施加 `Effect.timeout("250 millis")`。live A_stop p50 325ms ≈ 桥 RTT(~40) + 250ms + 回包尾。
- **问题**：是否缩短/分级核 tool settle？这是「点击→真实终态」从 ~350ms 继续下探的**唯一实质杠杆**。
- **选项**：(a) 保持 250ms（正确性优先）；(b) 按档位/工具类型分级 settle（幂等只读工具更快、写入类保持）——需核测试 + 真核探针 + 人类裁决；(c) 异步 settle + 先回 abort 响应——UI 会早于真实停，**违反 T-13，否决**。
- **影响**：缩短 settle 可能丢失工具结果 / 改变 abort transcript；核基线零改动红线（AGENTS §4.2）。
- **不裁后果**：A_stop 结构下限 ~325ms 不动；真实「点击→终态」无法再显著下降。

### F4 · 跨进程「terminating」态

- **现状**：O8 预终止 overlay 是渲染层私面（`preTerminationOverlay.ts`：不写 `data-state=cancelled`、不写 terminalFacts、不进 f27/f39 契约）。
- **问题**：是否让主进程/DB/record 也显示「terminating」，即新增一个跨进程契约状态？
- **选项**：(a) 保持渲染层私面（现状，人类可感 <100ms 已够）；(b) 升格为跨进程 canonical 状态（多端一致，但 f27/f39 契约 MINOR，s0601 成本高）。
- **影响**：契约扩展、全消费者回归、状态机耦合。
- **不裁后果**：主进程审计面与 UI 中间态不一致；但真实终态仍一致，不构成错误。

### F5 · `confirmedAt` 语义

- **现状**：`confirmedAt` 在协调器确证时落戳（`EAS:5591-5593`），历史恒早于核 `message.completed`（`D_record` 恒负 ≈ −332ms）；快速终态帧在确证后才发（A_confirm p50 62ms）。
- **问题**：是否把 `confirmedAt` 改到请求时刻，以缩短 `D_record` 的负值或 total？
- **选项**：(a) 保持现状（戳记语义清晰：确证时刻）；(b) 改到请求时刻（改变 `idle_confirm` 证据语义；须 s0601 + 全消费者回归 + 人类裁决）。
- **影响**：记录/审计口径变化；可能让 UI 早于真实停。
- **不裁后果**：D_record 维持恒负，但恒等式 `D_total = D_abort + D_record + D_proj` 仍成立，不影响正确性。

### F6 · 从 abort 响应抢先发终态帧

- **现状**：终态帧在协调器确证后才发；`confirmedAt` 早于核 `message.completed`，但 UI 终态仍等确证。
- **问题**：是否在 abort 响应到达时立即发 `cancelled`？
- **选项**：(a) 保持现状（真实终态优先，符合 T-13）；(b) abort 响应即发（UI 早于真实停，**违反 T-13「unknown ≠ 已停」**，且改 `idle_confirm` 证据语义）。
- **影响**：可能显示「已停」但核仍在收尾；证据链失真。
- **不裁/建议**：**否决抢先帧**；若确需调整，须 s0601 + 全消费者回归 + 人类裁决。

---

## 六、下一步：需要什么决策

1. **若继续压真实链 → 裁 O5（核 250ms settle）**。唯一实质杠杆；需核基线零改动例外 + 真核探针 + 人类裁决，按核侧变更流程执行。
2. **若接受 affected 精度取舍 → 裁 O2 / O3**。走 s0601 + affected 回归 + 人类裁决；本轮**不建议**为 ≤25ms 冒 affected 语义风险。
3. **活动路径优化 → 先做「大小分档 + 层并行 + 上限」+ 单测，再评 N2**。N2 本轮已撤回，不得把「预期省 700–800ms」当已取得收益。
4. **补 O8 / O9 专项 live（通道 B）**：pre-terminating <300ms 出现且 `data-state≠cancelled`；真实终态清除 overlay；IPC 失败回 running；reload 后 overlay 不持久化；面板 open 恢复。当前均为 **UNDECIDABLE**。
5. **未覆盖场景另批**：provider 黑洞 / SSE 断连 / 机器负载 / deep>3 层——需受控扰动，**UNDECIDABLE 不得写成绿**。
6. **跨端 `terminating` / `confirmedAt`**：仅当多端（含主进程审计面）必须一致时再议（s0601）；默认保持现状。
7. **验收纪律**：不宣称 f34 完全闭合；人类验收前逐项签收分叉与未测项。

---

## 七、证据、复算与一致性自检

### 7.1 证据索引

| 证据 | 路径 | 内容 |
|---|---|---|
| pre-N 样本 | `test_reports/f34/w3i/f02deep4/pre_{s,p,d,c,r}*/timeline.json` + `pre_*_f40/**` | 50 样本 + F40 九件 |
| post-N 样本 | `test_reports/f34/w3i/f02deep4/post_*` | 50 样本 + F40 九件 |
| D_abort 分解 | `test_reports/f34/w3i/f02deep4/abort_decomposition.json` | 164 样本（含历史）四段 + 相关 |
| 前后统计 | `f02deep4_pre_stats.json` / `f02deep4_post_stats.json` / `before_after.json` | p50/p95/p99/std/η² |
| reload 子相位 | `test_reports/f34/w3i/f02deep4/post_r0*/timeline.json` | boot/reanchor/flip/state_at_anchor |
| O1 微基准 | `test_reports/f34/w3i/f02deep3/o1_benchmark*.json` | 30 次 before/after + 集合等价 |
| 矩阵审计 | `test_reports/f34/w3i/f02deep4/MATRIX_AUDIT.md` | 14 节点全矩阵 + O1–O7 复审 + N1–N11 |
| 分析脚本 | `analyze_abort.py` / `analyze_deep4.py` / `compare_deep4.py` | 可复算 |
| 简报生成/自检 | `make_round4_report.py` / `verify_round4.py` / `check_numbers.py` | 模板→HTML、结构自检、关键数字回溯 |
| 图表 | `test_reports/f34/f02_report/charts/*.png` | 8 张（HTML 内嵌 base64） |

### 7.2 复算命令

```powershell
python test_reports/f34/w3i/f02deep4/analyze_abort.py
python test_reports/f34/w3i/f02deep4/analyze_deep4.py
python test_reports/f34/w3i/f02deep4/compare_deep4.py
python test_reports/f34/w3i/f02deep4/make_round4_report.py
python test_reports/f34/w3i/f02deep4/verify_round4.py
python test_reports/f34/w3i/f02deep4/check_numbers.py
```

### 7.3 一致性自检

- **数字一致**：本文件所有 p50 可回溯至 `before_after.json` / `f02deep4_*_stats.json` / `abort_decomposition.json` / `post_r*/timeline.json` / `o1_benchmark*.json`。头条 A_pre 1129.8→24.7ms、D_abort 1583.3→350.6ms 与 DEEP4 一致。
- **旧 ESTIMATE 作废**：DEEP3 的「O1 后 D_abort 845–925ms」是建模估计，已被 live 350.6ms 取代；本文件不再把它当现状。
- **旧 reload 结论废弃**：DEEP1「terminalFacts 不跨 reload 持久化」已废弃；本文件按 10/10 锚点即 terminal 陈述。
- **估算未写成实测**：N2 的 700–800ms 标为估算且未实现；A_stop 内部 250ms 构成标注为「代码常量 + 实测吻合（A_stop 内部未再细拆）」；O8/O9 的体感/省时为设计目标，专项 live 未跑（UNDECIDABLE）。
- **无闭合假话**：未宣称 f34 完全闭合；未把 UNDECIDABLE 写成 PASS。
- **图表**：8 张，HTML 内 base64 内嵌；无外部 http(s) 依赖；每张均有「看什么 / 说明什么 / 比喻」。
- **删/折叠**：DEEP3 首屏的 pre-O1 数字不再作为现状；旧 6 张图不再嵌入 HTML；全链节点矩阵（1–12 + 7a–7m + O8/O9）与历史修订表折叠；**未删除**任何历史文件。
- **仍缺证据**：O8/O9 专项 live；provider / SSE / 负载 / deep>3；A_stop 内部细分；大子树 N2 真实基准；跨进程 terminating 契约成本评估。

---

## 八、三段交接（rules-5）

### (1) 工程过程

读齐四锚 + DEEP1/2/3/FORKS + f02deep4 证据 → 复算 pre/post 统计与 reload 子相位 → 确认头条数字（A_pre 24.7 / D_abort 350.6）→ 重构 HTML 为主阅读入口（30 秒总览 / 本轮变更 / 距目标 / 瓶颈矩阵 / 8 图 / 6 分叉 / 下一步 / 折叠技术细节）→ 写本文本同叙事版 → 给 DEEP3/DEEP4 加附录指针 → 运行 HTML 结构自检（8 图 / 0 外链 / 锚点有效 / 数字抽样）→ 更新变更档。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| HTML 主阅读入口重构 | **已闭合**（8 图 / 0 外链 / 锚点有效） |
| 文本同叙事版（本文件） | **已闭合** |
| 数字一致性自检 | **已闭合（抽样 + 复算）** |
| DEEP3/DEEP4 附录指针 | **已闭合** |
| O8/O9 专项 live | **UNDECIDABLE（未补）** |
| provider/SSE/负载/deep>3 | **UNDECIDABLE（未测）** |
| 6 个分叉裁决 | **未裁（呈裁）** |
| f34 完全闭合 | **未宣称** |

> 上表三值**仅指本简报交付形态**（HTML/MD/指针/自检），**不指 f34 功能闭合**；f34 完全闭合一栏为「未宣称」。

### (3) 最终结果 / 接续入口

- **产物**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT.html`（主入口）；本文件（文本版）；`test_reports/f34/w3i/f02deep4/{F02_ROUND4_TEMPLATE.html,make_round4_report.py}`（生成器）；DEEP3/DEEP4 指针。
- **接续**：① 继续压真实链 → 裁 O5；② affected 精度 → 裁 O2/O3；③ 补 O8/O9 live；④ 大子树 N2 基准；⑤ 未覆盖场景另批。
- **不得**：把 N5 夸大为全链加速；把 reload ~9.6s 当终止语义缺陷；把 N2 估算当已取得收益；据本文件宣称 f34 完全闭合。

---

*F02-ROUND4-BRIEF｜2026-11-09｜dev-45 offset45（共享核4096/桥8770 只读；23333 未触）｜pre-N 50 + post-N 50，F40 全 PASS｜A_pre 1129.8→24.7ms（≈46×）｜D_abort 1583.3→350.6ms（−77.9%）｜瓶颈 A_pre→A_stop(89.2%,325ms)｜N5 parent A_cascade −37.5ms｜N2 撤回未落码｜reload 10/10 terminal｜6 分叉未裁｜HTML 主入口 + 本文本版｜不宣称 f34 闭合*
