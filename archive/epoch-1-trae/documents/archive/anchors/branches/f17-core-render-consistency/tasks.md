# Tasks —— F17 核-渲染一致性（渐进深化）

> **〔2026-10-13 锚点净化裁定（机械互打/f17 跨锚点 high 之人工裁定）〕**：本三件套勾选态为**执行期历史态**（未随支线闭合全量回填）；**F17 支线闭合权威口径 = `spec.md` 状态行 + `note.md`（2026-10-09 人类批准「门口保留，锚点对齐，批准闭合 F17」）**——不得以本表未勾项/过程行否定支线闭合；残余（B3-P3~P5 未跑等）以 note §五-5 为准。

> 支线内部任务明细。依赖：`→`；并行：`[P]`；价值判断：`[V]`。机械活测 API：`d:/eureka_agent/deepseekapi.md`。
> 进度/交接写 `note.md`（本目录）。渲染类判据须经 F16 复核（未就绪一律「当前不可判定」）。
> **渐进深化协议**（spec §二）贯穿全部任务：每轮须按 §2.2 轮次 schema 开轮 + §2.3 四问自检 + §2.6 轮次台账落 note。
> **任务 ↔ 轮次映射**：Task 5（R1 首轮）→ Task 2/3 收口（R2）→ Task 4.2（R3）→ Task 4.3/4.4（R4）→ R5（B1~B65，断线自愈；note §五-2）→ R6（Task 8/9/10，clump 治理·演出帧率·虚拟化；2026-10-07 换轨终批，note §五-3）。

## Tasks

- [x] **Task 0（基线）: 证据复核 + 协议就位 + F16 就绪判定** `→` 无（**已完成 2026-10-05**）
  - [x] SubTask 0.1: 复核 spec §一 全部事实的 file:line（代码/黑盒只读）——10/10 通过（9 属实 + 1 轻微节号偏差，见 note 审查记录）
  - [x] SubTask 0.2: `[V]` 判定 F16.E1/E3 是否就绪（渲染类判据可用性）——未就绪 ⇒ 登记 R1 降级为 R1⁻，请示人类是否先执行非渲染项（E2/E3 段 A/B）——**判定 = 就绪**（E1/E3/pw 资产核验在案，note 审查记录）；不降级，R1 走全量形态
  - [x] SubTask 0.3: 落载渐进深化协议到 note（四问自检表 + 轮次台账 R0~R5+ 骨架）——R1 行与四问自检已按 F16 实值回填
  - [x] SubTask 0.4: 复制基座 `test_reports/e51b_live/e51b_run_arm.py` → `test_reports/f17_r1/f17_r1_run_arm.py`（只落 test_reports/）——已复制（头部单行标注，其余原样）

- [x] **Task 1（E2）: opencode 桌面版对标（只读）** `[P]` `→` 无（可先做）
  - [x] SubTask 1.1: 核态→渲染组织（`opencode/packages/app/src/context/global-sync/event-reducer.ts`、`bootstrap.ts`、`session-load.ts`、`server-session-v2-reducer.ts`、`server-sync.tsx`）
  - [x] SubTask 1.2: "追不上"处理（`global-sync/queue.ts`、`session-trim.ts`、`eviction.ts`、`session-cache.ts`、`child-store.ts`）
  - [x] SubTask 1.3: 虚拟化/增量投影/帧预算（`pages/session/timeline/{projection.ts,row-reconciliation.ts,virtual-items.ts,measure.ts,model.ts,message-timeline.tsx}`）
  - [x] SubTask 1.4: 桌面壳（`opencode/packages/desktop/src/main/{sidecar.ts,server.ts,window-registry.ts}`）
  - [x] SubTask 1.5: 可采纳/不可采纳清单——每条可采纳项映射到 E4 四候选之一或明确否决理由（判据 K2，无悬空条目）

- [x] **Task 2（E1）: 第一性原理图景** `→ Task 0`（骨架可先；验证后置 F16）〔2026-10-13 收口注：原为 `[ ]` 陈旧态（原文保真）；随 F17 支线闭合（2026-10-09）归位——2.1~2.5 全完成（2.4/2.5 由 R2 判绿）；闭合证据见 note §一/§三〕
  - [x] SubTask 2.1: 因果链 8 段建模 + 割裂点 SP1~SP6 + 每 SP 可观测点（spec §4.1(1)(2)）
  - [x] SubTask 2.2: 「时序割裂 vs 节流割裂」分离模型（含度量定义：核终态−渲染收敛 / 事件速率 vs 采样率）
  - [x] SubTask 2.3: 主控 §1.3 **每条症状**逐条回链 ≥1 SP（spec §4.1(4) 表全覆盖）——16 条：成立 14 / 微差 1（#1 吞行实值 `Sessions.tsx:457-464`）/ 不成立 1（#2 死按钮已被 F18 A1 删除闭合）
  - [x] SubTask 2.4: `→ F16.E1/E3` 可观测点验证（送显帧 / element-timing / LoAF 落点）——未就绪标「当前不可判定」
  - [x] SubTask 2.5: 判据 K1 落盘（图景文档 + 回链表完整 + 分离模型可用 R1 数据检验）

- [ ] **Task 3（E3）: 「慢」根因分段定谳** `→ Task 0`（段 A/B 可先；段 C 待 F16）
  - [x] SubTask 3.1: 复算脚本 `test_reports/f17_e3/f17_e3_recompute.py`——段 A（核执行：admitted − task tool 调用）+ 段 B（拉起排队：spawned − admitted），读 `blackbox_20261004_231408/{envelope-metrics.json,state-timeline.json,timeline.jsonl}`（**实测口径更正**：段A 锚 = 核 sqlite `part(tool=task)` 逐条时刻；段B 公式 `spawned−admitted` 得负 ⇒ 更正为「核创建→spawned 帧 = 桥发现滞后」，见 spec §4.3 更正登记）
  - [x] SubTask 3.2: `→ F16.E1` 段 C（事件投递：subagent-start 发出 → 渲染层落点）——未就绪标「当前不可判定」
  - [x] SubTask 3.3: 长尾单样本定位（n=7 下 p95=max=241749ms 是哪一根、落在哪段）——**结论 = 指认唯一样本「当前不可判定」（缺 G-A/G-B）**；两候选 = cand_max `ses_ef904498→ses_ef903d4704`（长在段B 242.9s/占80%）/ cand_2nd `ses_ef9069aa3→ses_ef903d440`（长在段A 175.7s/占82%）
  - [x] SubTask 3.4: 旁证交叉（`bringup.log` WCH ready=164961ms / KRL FAILED 与长尾时序关系）——**共振不成立**（窗口无交集，机判）
  - [x] SubTask 3.5: 红先证（缺陷存在时某段占比异常；修复后回正常）
  - [x] SubTask 3.6: 判据 K3 落盘（分段表 stored==recalc + 长尾定位 + 红证 + 未归因渲染长任务）

- [x] **Task 4（E4）: 渲染层兜底/同步机制** `→ Task 2,3,1`
  - [x] SubTask 4.1: 四候选设计（K-a 投影版本号+对账重放 / K-b 幂等 REPLACE / K-c 帧预算哨兵 / K-d 渲染成功探针补偿）——每条给机制/落点/红先证/消融（spec §4.4(1)）
  - [x] SubTask 4.2: 红先证（注入"渲染落后于核"对抗场景 ⇒ 缺陷存在时机未触发/未收敛 = 红）
  - [x] SubTask 4.3: `[V]` 实施授权（渲染层/主进程）——若触 `public/**` 投影契约 ⇒ s0601 + 人类授权——**已闭合：Q-F17-3 人类批准全案（K-d+K-c、F17 先写 messageThunk.ts、不触 public ⇒ 无需 s0601）；方案固定 note §五-1；待人类开工指示推进 4.4/4.5**
  - [ ] SubTask 4.4: 实施（**Batch B 已完成 2026-10-06：K-d+K-c 全量落盘 + 39 用例〔32 passed/7 RED-skipped〕+ typecheck 0/0 + 红先证 7/7 + 变更档 `20261006_模块0_F17R4超时收敛与帧预算哨兵.md`**）→ **Batch C live**（X1/X2 注入复测 + 消融回红 + F1/F2 校准 + s0402 完整门 + F16 复核 + T-01/V-2 细勘）
  - [ ] SubTask 4.5: 判据 K4 落盘（Batch C 后）

- [x] **Task 5（R1·首轮）: 送显真值化 A/B 复测（含口径三修）** `→ Task 0` + `→ F16.E1`（未就绪走 R1⁻）
  - [x] SubTask 5.1: 刷新率标定（`refresh_budget_ms`）——60Hz≈16.7ms / 120Hz≈8.3ms，作为 T1' 分母
  - [x] SubTask 5.2: 接入送显帧探针（`Page.reload` 后、`STABLE_S` 稳定窗前 `Tracing.start`（`devtools.timeline,cc,viz,gpu,blink.user_timing`）或 `Page.startScreencast`；轮循环后 `Tracing.end` 落 trace）
  - [x] SubTask 5.3: 口径三修——(T4) fb 改事件级 `t_first_present_ms`；(T5) `SNAP_JS` 扩展 `reply_len` 或改测总阻塞毫秒；(T1) 升级为送显口径 T1'（`jank_ratio`/`frame_gap_p99`），保留 850ms 主线程旁证线
  - [x] SubTask 5.4: 两臂（A=8 轮长文本 / B=同语料+轮3 拉 1 explore）+ 样本 n≥5（不足补至 n≥8）+ 开窗/多开纪律复用（`EUREKA_DEV_USER_DATA=test_reports/f17_userdata`，受控种子复原，`t_reload`，窗长 ≥300s）
  - [x] SubTask 5.5: I7 器械自检（每包在场 + `rendererProbe` 键 + **送显帧序列非空且有序** + `stored==recalc`）
  - [x] SubTask 5.6: R1 判定（三值 + 收窄边界）→ 落 `test_reports/f17_r1/f17_r1_verdict.md` → 触发 R2

- [x] **Task 6: 依赖 F16 的二次规划** `→ F16 就绪`（**已完成 2026-10-05**）
  - [x] SubTask 6.1: 按 F16 产出**重写**——渲染类判据（T1' 实标定 = `refresh_budget_ms 8.33ms`@120Hz）、R1 复现脚本（spec §5.3 函数级落名 f16_live 探针）、CP1~CP6 跃迁判据（spec §六附实值回填）、串并行编排（不变，无需改动）
  - [x] SubTask 6.2: 核对 spec §8.3「待补内容清单」6 项逐项销账或重新登记——项 1/2/3/4/5 已销账（实值/路径落名），项 6 校准层维持登记（F16 留待项，不阻塞）
  - [x] SubTask 6.3: 更新 note 轮次台账（R1⁻ → R1 升格、R2 输入门回填）——R1 行改「待启动（全量形态，F16 已就绪）」，R2 缺口收窄为配对实现

- [x] **Task 7: 收口** `→ Task 1~6`（**已闭合 2026-10-09**：F17 支线闭合登记）
  - [x] SubTask 7.1: K1~K5 判据逐条对账（渲染类经 F16 复核）——随各轮及 B3-P2 双通道独立验证闭合
  - [x] SubTask 7.2: `[V]` GN-004 交付前独立审查（主线程拉起）——**警示放行（CAUTION-PASS，无 `[SOFT_BLOCK]`）**
  - [x] SubTask 7.3: note 更新（三段交接 + 终态处理)+ 主控登记——**已完成**（note §一最新断面 / §三 C-B3P2-closure / §四三段 / §五-5 门控保留与残余 + 主控 spec §三/§八）

- [x] **Task 8（R6-St1a）: 全链插桩归因** `→ R5`（**已闭合 2026-10-07**：刀①否决/刀③主/现状 p95 297~2173ms）
- [x] **Task 8b（R6-St1b）: DOM 虚拟化刺探** `→ Task 8`（**已闭合 2026-10-07**：B1 = 克隆链 `filters.ts:99` + MB 自订阅；a2 修复预期 root_ms 150~250→30~60ms）
  - [ ] SubTask 8.1: 全链时间戳插桩——核事件 → 桥 SSE 写出 → 渲染 read → 适配器 → BlockManager/store → React commit → 送显帧（F16 已有）；自管实例、探针默认门控、共享栈零触碰
  - [ ] SubTask 8.2: 三问归因——Q1 攒批 vs 源间歇（分离 ①上游传输攒批） / Q2 数据可用→上屏的时间去向（②节拍/门控语义） / Q3 单次更新成本-文本长度关系（③渲染成本）
  - [ ] SubTask 8.3: **DOM 虚拟化刺探**（不许后移）——现 cherry 渲染层虚拟化/重渲染范围实测 + opencode 桌面版手法对照（E2 对标报告已有「虚拟化/增量投影/帧预算」节） + 外部手法参考；量化优化空间
  - [ ] SubTask 8.4: 归因报告 + Step 2 选刀建议（三分支决策树实值回填）→ 呈主线程/人类
- [ ] **Task 9（R6-St2）: 按数据选刀整改 + 演出帧率复验** `→ Task 8`（**St2a~St2d 已落·主判据未达**（p95 524~2478ms → kept 184~397ms，如实报红）→ B/C 决策包呈人类 → **B′ 人类整体批准（2026-10-07）；Task 9 未闭合，由 B2 批（B2-P0~P5）承接**；逐轮过程 → 归档 10 §T4）
  - 判据（换轨终批）= spec §十三（节奏 p95≤16.7ms/目标≤8.3ms + 平仓条款 + UI 健康 + 总时延 + 作用域）；双通道（合成突发 + live）+ 红先证 + 回归；候选刀口 = ①桥 flush ②帧节拍 drain+平仓 ③渲染提速/虚拟化
- [ ] **Task 10: R6 收口** `→ Task 9`
  - [ ] SubTask 10.1: 演出帧率判据逐条对账 + 送显帧/器械自检
  - [ ] SubTask 10.2: note 更新（R6 三段交接）+ 变更档

## R6-B2 批（双道解耦实施；2026-10-07 人类整体批准；设计正本 = `.trae/documents/20261007_模块0_F17R6B双道解耦设计.md`）

- [x] **B2-P0（链图与消费者审计）** `→ R6-St2d`（**2026-10-07 已闭合**：接入点定案 = 候选 B+C；审计 IV=0/III=0/II=7；差异 D4〔path2 无代际门〕；停止条件未触发；卷宗 `test_reports/f17_r4/d/r6/b2/p0/**`）：交付链全图（文件/函数级）+ 门闸清单 + store 消费者审计（哨兵/滚动/停止/校验/持久化）+ 快车道接入点定案（含备选）+ 设计符合性结论。**只读+探针；串行先行（gates all）**；触语义边界即停报。
- [x] **B2-P1（快车道实施）** `→ B2-P0`（**2026-10-07 已闭合**：快车道 v2 = fastLane 帧合并（82% 合并率 / maxDelivery 0.3ms）+ 单调守卫 + T-R1~R4 + flag 门控；回归全绿；卷宗 `test_reports/f17_r4/d/r6/b2/p1/**`）：到达端分轨（代际门后）+ 帧合并器 + 直写归属（React 不回退）+ 预算护栏 + 单测/通道 A。`messageThunk/fastTail = 串行文件域`。
- [x] **B2-P2（结构重同步与平仓）** `→ B2-P1`（**2026-10-08 已闭合**：等价护栏（T1~T5 + property 200 种子，突变红证）+ 平仓有界（J1~J3；live ZB32 全界内）+ II 类 flush 接线（复制族 4 + 导出族 3）+ 清扫对齐；回归绿（node tc 2 = 外部红登记）；卷宗 `test_reports/f17_r4/d/r6/b2/p2/**`）：结构信号重解析 + 局部替换 + 帧预算 + 平仓 + 等价护栏（任意增量序列 == 全量重解析）。
- [x] **B2-P3（状态道整理与退役评估）** `→ B2-P2`（**2026-10-08 已闭合**：退役决策 = F2 退役 / A 退役 / smooth 保留；旗标默认 OFF、`'on'` 回退；新增 10 例；回归 combo 97/6 · thunk 61/3 · browser 3 · tc 0/0 · lint 0；卷宗 `test_reports/f17_r4/d/r6/b2/p3/**`）：F2/A/smooth 退役评估与 flag 退役 + 消费者接线修正 + 回归。【`[P]` B2-P4 器械准备可与本批并行（test_reports/**）】
- [ ] **B2-P4（双通道+多实例复验）** `→ B2-P3`（**首日已执行：Prelim/回归/红先证已落；live 全链暂停·待人类指示时机**）：判据表（含 2 实例并行洪峰）+ 消融 + 红先证 + 全量回归 + 自然舒适探针（输入响应/滚动/longtask）。测量运行串行（卫生）。
- [ ] **B2-P5（收口）** `→ B2-P4`：note 三段 + 变更档 + GN-004 收口准备（Task 7 衔接）。

> **串并行策略**：主链严格串行（①messageThunk/fastTail 串行文件 ②测量卫生 ③每步实测定案）；并行点 = ①`[P]` B2-P4 器械准备（P3 期间，test_reports/**，无产品码冲突）②主线程锚点/文档维护 ③`[P]`（可选）经典聊天对照样本（只读）。subagent = 主链同会话续接（`ses_eee5ae215ffe0yH82C59PoqElA`），复验可另派。

## R7-B3 批（状态道解耦·主线程隔离；2026-10-08 人类裁决「追加批次攻坚」；设计正本 = `.trae/documents/20261008_模块0_F17R7状态道解耦立项.md`；共识 = spec §十五）

> 发端 = B2-P4 live 复验后**实测定因**：中位路径已达标（delta→可见 中位 ~5ms）；**残余 75~99% 集中于「含状态道派发（~155ms 节拍）」的间隙**（含 75~136ms vs 不含 9~33ms）⇒ 瓶颈 = **状态道提交与显示道共用主线程、提交期阻塞显示**。**波普尔思想必须贯彻**（观测先行 + 红先证 + 器械自检 + 受控 ON/OFF 去混淆 + 消融回红 + ≥5 实例）。**已闭合（F17 支线，2026-10-09 人类批准）：B3-P0 已闭合 + B3-P1 定位钉死 + B3-P2 修复落盘 + 双通道独立验证（因果级闭合）+ GN-004 警示放行；B3-P3/P4 未跑（残余显式登记）**（闭合前表述沿革 → 归档 10 §T1）。**进展详见 spec §15.5**。

- [x] **B3-P0（主线程占用插桩实锤）** `→ B2-P4`：每提交主线程 busy 时长 vs 显示道间隙对齐 + per-hop 时间戳 + 器械自检 + 红先证（**观测先行，不得在猜测上改**）。**串行先行**。**（2026-10-08 已闭合）**：状态提交 → longtask p50 ~121ms（同步派发仅 4ms）→ 顶掉显示帧拍 127ms vs 无-uob 8.1ms；139/139 提交被覆盖；红先证 PASS + 器械自检 ok（`b3/p0/B3P0_STATUS.md`）。
- [x] **B3-P1（刀口设计）** `→ B3-P0`：候选 A 主线程隔离 / B 显示道不依赖 rAF / C 降提交成本 / D 提交与直写互不阻塞的调度 —— 定案 + 红先证 + 落点 file:line。**（2026-10-09 定位钉死）**：定案 = **A（主线程隔离 / 唤醒面收窄）**；B 否决（单线程物理）、C 否决（markdown 0.15~0.3%）、D 非主刀；消融定位链（六枪 + 全否证清单）详 → 归档 10 §T3（`b3/p0/B3P1_DESIGN.md` 等）。
- [x] **B3-P2（实施）** `→ B3-P1`：主刀实施 + 等价护栏（不劣化语义）。`messageThunk/fastTail = 串行文件域`。**（已闭合 2026-10-09）**：**根因 = 订阅面过宽**（`useDelegatedSubagentBlocks.ts:32-35` 整表 `entities` 订阅）；**刀口 = 订阅窄化（派生 SUBAGENT 数组 + `shallowEqual`）修复已落盘**；**双通道独立验证（因果级闭合）**：通道 A 全绿（等价 6/6 + verify 9/9 + 回归 combo 97/6 · thunk 63/3 · browser 26 · tc 0/0 · lint 0）；通道 B 三态 ⇒ 消融 ~30× · 提交 75~88→10ms（~8×）· 孤儿 64.8→3.0ms（~21.6×）· 长任务消除；**GN-004 警示放行**（过程详 → 归档 10 §T2；`b3/B3P2_78MS.md` + `b3/p0/B3P2_VERIFY.md`）。
- [ ] **B3-P3（受控复验）** `→ B3-P2`：**受控同提示词 ON/OFF**（去到达率混淆）+ crown + 消融回红 + 全量回归。**（未跑·闭合时残余：真实核 prompt-injection 端到端需共享核/LLM〔当前 down〕，拉起 = 跨支线共享面〔§4.15〕⇒ 超本批授权；详见 note §五-5）**。
- [ ] **B3-P4（多实例 + 自然舒适）** `→ B3-P3`：**≥5 实例（含自指迭代）** + 自然舒适探针。测量串行。**（未跑·闭合时残余）**。
- [x] **B3-P5（收口）** `→ B3-P4`：note 三段 + 变更档 + GN-004 收口准备（Task 7 衔接）。**（2026-10-09 支线闭合登记完成；残余显式登记见 note §五-5 + `F17_CLOSURE.md`）**。

> **串并行策略（B3）**：主链严格串行（messageThunk/fastTail 串行文件 + 测量卫生 + 每步实测定案）；并行点 = ①`[P]` B3-P4 器械准备（test_reports/**）②主线程锚点维护 ③`[P]`（可选）经典聊天对照。subagent = 主链同会话续接，复验可另派。

## Task Dependencies

- **Task 0 无前置**（先做；含 `[V]` F16 就绪判定）。
- **Task 1（E2）`[P]` 无前置**，与 Task 0/5 并行可先做（只读，与 F16 无关）。
- **Task 2（E1）/ Task 3（E3）依赖 Task 0**；其骨架/段 A/B 不依赖 F16，可先行。
- **Task 2.4 / Task 3.2 依赖 F16**（渲染类落点）。
- **Task 4（E4）依赖 Task 2,3,1**；实施依赖 `[V]` 人类授权（+ 可能 s0601）。
- **Task 5（R1）依赖 Task 0 + F16.E1**（未就绪降级 R1⁻）。
- **Task 6 依赖 F16 就绪**。
- **Task 7 依赖全部**。

## 串并行编排（支线内）

- **P1 组（可立即并行，上限 2）**：`Task 1（E2 只读）` ∥ `Task 5.1~5.3（R1 探针/口径改造，不依赖 F16 亦不依赖 Task 1）`。
- **P2 组**：`Task 2.1~2.3（E1 骨架）` ∥ `Task 3.1/3.3/3.4（E3 段 A/B 复算）`。
- **弱串行环**：`E1 骨架 → E3 分段 → E1 回填验证`（E3 段 C 需 E1 的观测点定义）。
- **串行链**：`Task 5（R1）→ Task 2.4/3.2（R2）→ Task 4.2（R3）→ Task 4.3/4.4（R4）`。
- **并行上限**：rules-0 §四-4 并行上限已于 2026-10-05 人类授权解锁（原「单批并行上限 2」表述失效，保留为历史引文）；实际瓶颈 = **CDP 9333 观测面单点**（机械活测 run 结构性串行，见 f16 note）。

## subagent 执行台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| Task 0 基线 | — | general | 证据复核 + 协议落 note + F16 就绪判定 | ses_ef5ac74f5ffe6FYiyKP6NpEkOP | `note.md` | 本支线启动点 | 已完成 |
| Task 1（E2） | P1 | general | opencode 对标报告 + 可采纳/否决清单 | ses_ef5ac3a81ffeUAQcVuX5SyPiUa | `note.md` | 本支线启动点 | 已完成 |
| Task 2（E1） | P2 | general | 图景文档（SP/回链/分离模型） | ses_ef593b152ffe9ujA8PrcQirhoH（2.1~2.3 骨架）；2.4/2.5 后置 R2 待回填 | `note.md` + `20261005_模块0_F17_E1核渲染一致性图景.md` | Task 0 完成点 | 进行中（骨架完成） |
| Task 3（E3） | P2 | general | 分段复算脚本 + `_out.json`/`_tables.md` + 红证 | ses_ef56c52a0ffenYqpWEmPfRbf6a（3.1/3.3/3.4）；previous_id=ses_ef59429c3ffe3NQwMRh8sIdtNd（失败：5h 配额上限，零产出，retry_count=1）；3.2/3.5/3.6 后置 R2 待回填 | `note.md` + `test_reports/f17_e3/` | Task 0 完成点 | 进行中（段 A/B 完成） |
| Task 4（E4） | — | general | 设计稿 + 红先证（+ 授权后实施/消融） | 4.1/4.2 = **ses_ef393de26ffeZIT3QJh1tnY6aR**；4.3 = **人类裁决闭合（Q-F17-3 批准全案，2026-10-05）**；4.4 Batch A = **ses_ef2d35c7bffe3JHQQ4JoR2IgSc**；4.4 Batch B = **ses_ef29c1905ffe4r0H6ufds5QSg2**；Batch C 经 R5/R6/B2/B3 链收束（过程详 → 归档 10 §T5） | `.trae/documents/20261005_模块0_F17_R3兜底设计与注入验证.md` + `.trae/documents/20261006_模块0_F17_U1计数探针与归因.md` + `.trae/documents/20261006_模块0_F17R4超时收敛与帧预算哨兵.md` + note §五-1 | R2 完成点 | **4.1~4.3 完成 + 4.4 Batch A/B 绿**〔2026-10-13 收口注：本状态为 2026-10-06 时点值（原文保留）；随 F17 支线闭合（2026-10-09）归位——Batch C 后经 R5/R6/B2/B3 链收束（重试入口→R5 / clump→R6·B′ / K4→随支线闭合），闭合证据见 note §一/§三〕 |
| Task 5（R1） | P1 | general | R1 run 数据 + `f17_r1_verdict.md` + 口径三修 | 三次拉起（unknown ×2 网络中断 + 1 配额锁 = ses_ef4e3d198ffeVdqXxfIZx2RC2Q）；detached 序列器批跑（10/10 run 全绿）；verdict = 绿（可分离·量非质，frames_n overlap=0.0）（过程详 → 归档 10 §T6） | `note.md` R1 行 + `test_reports/f17_r1/` | Task 0 完成点 | **已完成（2026-10-05 21:45）** |
| Task 2.4/2.5 + 3.2/3.5/3.6（R2） | P1 | general | G2 配对器 + 段C + 主割裂形态判定 + 红先证 | **ses_ef3b032c6ffeHmOTowYrlUg1NG**（2026-10-05 晚一次成功；含 2.4/2.5 判绿 + G1/G3 不可判定具名 + R3 探针设计 5 条） | `.trae/documents/20261005_模块0_F17_R2段C与割裂形态.md` | R1 完成点 | **已完成** |
| R5-D 设计轮 | — | general | 断线自愈设计稿（D1 12 类谱/判据卡/M1~M8/D3/D4/XR1~XR9） | **ses_eefeffcb0ffeqglXFXkH0P0d60** | `.trae/documents/20261006_模块0_F17R5断线自愈与断面续接设计.md` | R4C 完成点 | **已完成（2026-10-06）** |
| R5-B1（M7） | — | general | M7 终态合成修复 + 真链实跑 | **ses_eef5e87f2ffef6ztY3YIaykM24**；XR1 补跑 = **ses_eef0cd4abffe009H08iT9qlYpq** | `.trae/documents/20261006_模块0_F17R5B1终态合成修复.md` | R4C 完成点 | **已完成** |
| R5-B2B3（M1~M4） | — | general | M1 连接态/M2 协调器/M3 对账/M4 pull-resume + Stage0 XR1 终判 | **ses_eeedf6cd3ffepjPW4Tn6cGgsof** | `.trae/documents/20261006_模块0_F17R5B2B3断线自愈核心.md` + `test_reports/f17_r5/B2B3_STATUS.md` | R5-B1 完成点 | **已完成** |
| R5-B4B5（D3+M5/M6/M8+D4） | — | general | `INTERRUPTED` 状态 + reattach 自愈 + 卡 A 重投 + `ConnectionRecoveryBar` UI（静态全绿） | **ses_eee72e273ffekorCVk0iCS4ghi**（网络中断 → 同 task_id 续接收口，2026-10-06 22:45） | `.trae/documents/20261006_模块0_F17R5B4B5断线自愈动作与UI.md` + `test_reports/f17_r5/B4B5_STATUS.md` | R5-B2B3 完成点 | **已完成（live 归 B6）** |
| R5-B6（对抗验证 live） | — | general | XR1~XR9 + 消融 + s0402 双通道 + F16 复核 | **ses_eee5ae215ffe0yH82C59PoqElA**（2026-10-07 01:20 全案判读：XR1/8/7/9 绿；XR2 红=P1 缺陷；XR6 附重复嫌疑；XR1OFF 消融口径更正；s0402 三闸 + RED 6/6） | `.trae/documents/20261006_模块0_F17R5B6对抗验证.md` + `test_reports/f17_r5/B6_STATUS.md` | R5-B4B5 完成点 | **已完成** |
| R5 收尾修复轮（P1+XR6） | — | general | success 侧内容完整性补平（G7）+ XR6 重复专案 + 复验 | **ses_eee5ae215ffe0yH82C59PoqElA**（B6 同会话续接×2〔均网络中断后 task_id 续接〕；P1 RED 9→GREEN 10/10 + 变因对照；XR6 代际门 GREEN 3/3 + mutant 区分；live XR6/XR1/XR8 绿；XR2 干净形态环境不可判定〔补测并入 R6〕） | `.trae/documents/20261007_模块0_F17R5P1内容补平与XR6专案.md` + `test_reports/f17_r5/B65_STATUS.md` | R5-B6 完成点 | **已完成** |
| R6 实施（clump A+B） | — | general | 分帧揭示 + 提交语义修正 + live 验证（+ XR2 补测一枪） | **ses_eee5ae215ffe0yH82C59PoqElA**（B6/B65 同会话续接；首轮 A+B + 调优轮：旧 cfpd 判据未达 0.151→0.119 如实报红；2026-10-07 人类终批换轨；过程详 → 归档 10 §T7） | `test_reports/f17_r4/d/r6/**` + `R6_STATUS.md` + `.trae/documents/20261007_模块0_F17R6分帧揭示与提交调度.md` | R5-B65 完成点 | **已闭合（随支线 2026-10-09）**：首轮+调优 → 换轨终批 → St1a/St1b/St2a~St2d → **B′ 获批（2026-10-07）**⇒ B2/B3 双道解耦链 ⇒ F17 闭合（见下行） |
| R6-St1a（全链插桩归因） | — | general | 全链时间戳 + 三问归因 + 可见更新间隔探针 | **ses_eee5ae215ffe0yH82C59PoqElA**（B6/B65/R6 同会话续接；2026-10-07 已闭合：刀①否决 / 刀③主 / 现状 p95 297~2173ms） | `test_reports/f17_r4/d/r6/st1/**` + `ST1_STATUS.md` + `.trae/documents/20261007_模块0_F17R6St1全链插桩.md` | 换轨终批点 | **已闭合** |
| R6-St1b（DOM 虚拟化刺探） | — | general | 重渲染源订阅审计 + 重渲染范围 + opencode 对标 + 优化空间量化 | ses_eee5ae215ffe0yH82C59PoqElA（同会话续接；2026-10-07 已闭合：B1=克隆链+MB 自订阅；a2 必要件 / a1 零收益） | `test_reports/f17_r4/d/r6/st1/st1b/**` + `ST1B_STATUS.md` | R6-St1a 完成点 | **已闭合** |
| R6-St2a（选刀整改第一轮） | — | general | a2+a1+② 落盘 + 双通道复验（如实报红：p95 378~1638ms；消融 a2_off 回红；平仓单测绿） | ses_eee5ae215ffe0yH82C59PoqElA（同会话续接） | `test_reports/f17_r4/d/r6/st2/**` + `ST2_STATUS.md` + 变更档 | St1b 完成点 | **已落·判据未达** |
| R6-St2b（深化轮） | — | general | 增量渲染（segmentSplit+前缀 memo）+ churn 口径更正 + 判据复验（主判据未达：p95 524~2478ms；root_ms→21.7~52.2） | ses_eee5ae215ffe0yH82C59PoqElA（同会话续接） | `test_reports/f17_r4/d/r6/st2/st2b/**` + `ST2B_STATUS.md` | St2a 完成点 | **已落·主判据未达** |
| R6-St2c（攻坚收束轮） | — | general | fastTail 直写 + 帧节拍修复 + 判据 v3（主判据仍未达：kept 184~397ms；下界两项具名；ZB26 r2 零等待） | ses_eee5ae215ffe0yH82C59PoqElA（同会话续接） | `test_reports/f17_r4/d/r6/st2/st2c/**` + `ST2C_STATUS.md` | St2b 完成点 | **已落·主判据未达** |
| R6-St2d（第三刀轮） | — | general | ①骑乘=仪器伪影撤证 ②残差=交付链手交 ③胜态曾现未稳定（机械末轮终态，未达标；产品零改动） | ses_eee5ae215ffe0yH82C59PoqElA（同会话续接） | `test_reports/f17_r4/d/r6/st2/st2d/**` + `ST2D_STATUS.md` | St2c 完成点 | **已落·未达标（机械迭代停）** |
| R6 收口裁决 | — | 人类 | B/C 决策包裁决 | **2026-10-07 人类整体批准 B′（双道解耦）**（留痕 = note §三 C-R6-B2 + 设计档） | 裁决留痕 | St2d 完成点 | **已裁决** |
| B2-P0（链图与审计） | — | general | 交付链全图 + 门闸清单 + store 消费者审计 + 快车道接入点定案 | `ses_eee5ae215ffe0yH82C59PoqElA`（同会话续接） | `test_reports/f17_r4/d/r6/b2/p0/**` + 设计档 §六 | St2d 完成点 | **已完成** |
| B2-P1（快车道实施） | — | general | 到达端分轨 + 帧合并器 + 直写归属 + 预算护栏 + 单测/通道A | `ses_eee5ae215ffe0yH82C59PoqElA`（同会话续接） | `test_reports/f17_r4/d/r6/b2/p1/**` | B2-P0 | **已完成** |
| B2-P2（重同步与平仓） | — | general | 结构重同步 + 局部替换 + 帧预算 + 平仓 + 等价护栏 | `ses_eee5ae215ffe0yH82C59PoqElA`（同会话续接） | `test_reports/f17_r4/d/r6/b2/p2/**` | B2-P1 | **已完成** |
| B2-P3（状态道整理与退役） | — | general | F2/A/smooth 退役评估与退役 + 消费者接线修正 + 回归 | `ses_eee5ae215ffe0yH82C59PoqElA`（同会话续接） | `test_reports/f17_r4/d/r6/b2/p3/**` | B2-P2 | **已完成** |
| B2-P4 器械准备（[P]） | B2-P3 并行 | general | P4 探针/双实例/消融器械就绪（自管脚本，不碰产品码） | `ses_ee93fea7affe4xm8Er0aTsHPv5`（独立会话） | `test_reports/f17_r4/d/r6/b2/p4/**` | — | **已完成** |
| B2-P3（状态道整理与退役） | — | general | F2/A/smooth 退役评估与退役 + 消费者接线修正 + 回归【[P] P4 器械准备并行】 | 待回填 | `test_reports/f17_r4/d/r6/b2/p3/**` | B2-P2 | 待启动 |
| B2-P4（双通道+多实例复验） | — | general | 判据表 + 多实例并行 + 消融 + 红先证 + 回归 + 自然舒适探针 | `ses_ee859b787ffeT1psd4Io2fx1o5`（previous_id = `ses_eee5ae215ffe0yH82C59PoqElA`〔256k 上下文满开新，retry_count=1〕；live 02:50 过门 → 08:01 会话网络中断，harness 脱管续跑至 09:23 完成 seq/dual 主体采集） | `test_reports/f17_r4/d/r6/b2/p4/**` + `P4_RUNS_STATUS.md` | B2-P3 | **进行中（live 主体已采；聚合/专案/收尾续接中）** |
| B2-P5（收口） | — | general | note 三段 + 变更档 + GN-004 收口准备 | 待回填 | 设计档 + note | B2-P4 | 待启动 |
| R7-B3（状态道解耦·主线程隔离） | — | general | 插桩实锤 + 刀口 + 实施 + 受控复验 + 多实例 | 缺失（B3 各报告/变更档均未记录 task_id；执行主体自称「B3 主会话 / B3 子会话」）——**当前不可判定** | `.trae/documents/20261008_模块0_F17R7状态道解耦立项.md` + `test_reports/f17_r4/d/r6/b3/**` + note | B2-P4 | **已闭合（F17 支线，2026-10-09）** |
| B3-P0（插桩实锤） | — | general | 主线程 busy vs 显示间隙对齐 + 器械自检 + 红先证 | 缺失（未见 task_id；执行主体 = B3 主会话） | `test_reports/f17_r4/d/r6/b3/p0/B3P0_STATUS.md` | B2-P4 | **已闭合（2026-10-08）** |
| B3-P1（刀口设计） | — | general | A/B/C/D 定案 + 红先证 + 落点 | 缺失（未见 task_id；执行主体 = B3 主会话 / B3-LOC/B3-ABL 子会话） | `b3/p0/B3P1_DESIGN.md` + `B3LOC_FINAL.md` + `B3ABL_FINAL.md` + `B3P1_live.md` + `B3P1_mount_virtualization.md` | B3-P0 | **定位钉死（2026-10-09）** |
| B3-P2（实施） | — | general | 主刀 + 等价护栏 | 缺失（未见 task_id；归因批 = B3 主会话，走 popper-sword-coding；修复 = 另一并行委派） | `b3/B3P2_78MS.md` + `.trae/documents/20261009_模块0_F17R7B3P2单提交归因与markdown消融.md` + `b3/p0/B3P2_VERIFY.md` | B3-P1 | **已闭合（2026-10-09）**（修复落盘 + 双通道独立验证） |
| B3-P3（受控复验） | — | general | 受控同提示词 ON/OFF + crown + 消融 + 回归 | 待回填 | `b3/p3/**` | B3-P2 | **未跑（闭合时残余·共享核 down）** |
| B3-P4（多实例·自然舒适） | — | general | ≥5 实例（含自指迭代）+ 舒适探针 | 待回填 | `b3/p4/**` | B3-P3 | **未跑（闭合时残余）** |
| B3-P5（收口） | — | general | note 三段 + 变更档 + GN-004 收口准备 | 主线程（本闭合批） | note + `F17_CLOSURE.md` | B3-P4 | **已闭合（2026-10-09 支线闭合登记）** |
| Task 6 二次规划 | — | general | 重写后的判据/脚本/CP + 待补清单销账 | ses_ef5ac74f5ffe6FYiyKP6NpEkOP（与 Task 0 同一会话） | `note.md` | F16 就绪点 | 已完成 |
| Task 7 收口 | — | GN-004 | 交付前独立审查结论 | 警示放行（CAUTION-PASS，无 `[SOFT_BLOCK]`；主线程拉起） | `note.md` + `F17_CLOSURE.md` | 全量完成点 | 已完成 |

> `actual agent id` 须在拉起后立即回填**真实 UUID**，不得以状态描述（"已完成""成功"）替代；同一阶段重开须保留前驱 ID 作 `previous_id` 并追加 `retry_count`/`failure_reason`（rules-0 §四-11 lineage）。降级路径须保持台账可追溯。
