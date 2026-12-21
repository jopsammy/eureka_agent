# RD_DESIGN_schneizel-b — Rd 刺探轮（可行性 / 工程落地 / 反例）

> **Episode**：M4-RD-20261120｜**代表**：schneizel-b（权威支线代表；可行性/工程/反例）
> **性质**：只读设计；不改代码/测试/证据、不跑测试、不碰共享端口。
> **旧结论处理**：Rc 的 d=5/d=10/d=1+A1/A2 档位建议全部撤回为产品 guidance；仅可作声明模型内反事实比较。本文不提出产品默认 d。
> **执行状态**：Rd 设计不等于执行授权；`cui-panguan` 暂停，任何接线、真实 trace 招募或故障注入均待人类明确授权。

## 召回记录

- **RD-N1｜校准**：我是 schneizel-b；显式加载并召回翁法罗斯之环 `M4-ringofamphoreus`、石心十人 `cross-branch-coordination`（TSL）、`G0-zero-mask-meta-discipline-ritual`；执行代表职责与 G0 中层参考；产物为本轮校准；证据：`.opencode/agents/Lelouch-discuss.md`、G0 `references/middle-layer.md`。
- **RD-N2｜议程读取**：我是 schneizel-b；再次点名三项纪律，执行 M4 卡4、TSL I-1/I-5；产物为 Rd 六步图景和 D1–D10 验收基线；证据：`RD_DESIGN_M4.md`。
- **RD-N3｜R2 基线读取**：我是 schneizel-b；再次点名三项纪律，执行 G0 新信息重排；产物为实际接线/旧建议撤回基线；证据：`DISCUSSION_R2_lelouch-a.md`、`DISCUSSION_R2_schneizel-b.md`。
- **RD-N4｜代码与 Rc 核对**：我是 schneizel-b；再次点名三项纪律，按 M4 代表卡4复核 producer/runtime/rollback/session-leg 与 Rc 边界；产物为已接/未接及 artifact/session 差异；证据：本文件 §D2–D4、`RC_REPORT.md`、`RC_ALIGN.md`。
- **RD-N5｜六步和 D 项映射**：我是 schneizel-b；再次点名三项纪律，按 G0 中层“共享基线/整合/残差”冻结设计结构；产物为六步映射及 D1–D10 立场；证据：本文件 §一–§三。
- **RD-N6｜样本/阈值/拓扑定稿**：我是 schneizel-b；再次点名三项纪律，按 M4 §三代表输出、TSL I-5、G0 中层复核形成可执行 Rd；产物为 R0–R6、四类分类和工程行动包；证据落点：本文件 §四–§七。
- **RD-N7｜回滚真实性补核**：我是 schneizel-b；再次点名三项纪律，执行 D3 固定点与 rollback scope 核对；产物为不把 artifact rollback 冒充 session rollback 的边界；证据：`cui/core/rollback.py:242-384`、`cui/session_leg.py:1-15,37-72`。
- **RD-N8｜终版读回**：我是 schneizel-b；再次点名三项纪律，执行 M4 §八与 `RD_DESIGN_M4.md §六` 验收；产物为六步映射、D1–D10、最小 Rd、风险与人类决策；证据落点：本文件最终读回。

## 对六步产品价值图景的映射

| 人类步骤 | Rd 要回答的问题 | 证据边界 / 输出 |
|---|---|---|
| 1. 机制与数学 | 机制是否把可观测状态、safe point、rollback 与损失目标连成可检验链？原数学哪些是假设？ | 区分代码事实、R2/Rc 模型假设和待验证理论；输出 `RD_THEORY.md` 的保留/修正/未决表，不把 model fit 当产品事实。 |
| 2. 骨架与回滚 | artifact checkpoint 是否能在私有真实 workspace 中按预期恢复、验证范围且不误报 complete？session/messages 是否也恢复？ | artifact rollback 单独验证；session-leg 当前 `UnwiredSessionLegExecutor`，返回 partial（`cui/session_leg.py:1-15,37-72`），不得用文件恢复结果代替会话恢复。 |
| 3. 数学检验 | Rc 数学在其声明假设内是否自洽；产品数据是否支撑这些假设？ | Rc 保持 model-conditional；G1 不齐时只可审查式子/敏感性，不得外推。输出假设逐项 status：支持/反例/当前不可判定。 |
| 4. 第一代策略 | 哪些可实现候选在相同 trace、故障和预算下进入 Pareto 前沿？ | 比较当前 idle-only、fixed-checkpoint artifact 基线、同预算随机额外点、q-threshold/mix；都先在 shadow/private replay，不能直接选产品 arm。 |
| 5. 可用性分类 | 现状属可用、低代价调优、高代价调优、不可用，还是证据不足？ | 按预注册的 safety/coverage/cost 门及工程成本分类；任何缺关键样本、未授权或范围未覆盖都保留 BLOCKED/UNDECIDABLE，不硬塞四分类。 |
| 6. 工程决策 | 下一步修、调、推进、投资还是停？ | 产出带 owner/依赖/写面/验收/成本/风险/回退的行动包；人类可据此批准一个 bounded next step，或暂停/重设计。 |

## D1–D10 逐条设计（每项均回挂六步）

### D1 — 目标与 claim（对应步骤 1、5、6）

**立场：有条件同意** Rd 以“可用性分类 + 可执行工程行动包”为主交付，不以再跑一轮大规模 C_d 曲线为目的。

**证据/条件**：R2 代码复核确认 q/density 没调度消费者、producer 按 idle/terminal 窗口发布；Rc G1 未闭合且 E 为合成 L1 replay（`RC_REPORT.md:5,21-25,91-101`；`RC_E2E.md:10-12,69-84`）。因此 Rd claim ladder 分开写：代码/机制存在性 → model-conditional → production-conditional（负载/失效/恢复证据）→ causal（随机化/positivity）→ 人类接受/产品决策。不得跳级。

**对方最强论点（钢人化推测）**：Rd 应面向最终工程选择，不能停在认识论声明；最小 shadow decision object 是策略被评估的前置。

**可让与 / 不可让**：可让与六步 2–6 需要工程行动输出；不可让与把接线存在、Rc 模拟或小样本试探称为产品可用/真实覆盖。

### D2 — 最小接线 A0/B0（对应步骤 2、3、4）

**立场：有条件同意** A0（shadow decision-opportunity hook/log）与 B0（trace/schema/request-window 映射/watcher）在共享 schema 冻结后并行；目前只作设计，不激活。

**最小共享 schema**：`schema_version`、`event_id/source_seq`、`session_id`、`request_id`（无法映射则 null）、`window_id`、`tool_call_id`、事件/tool 类型、`phase={pre_exec,post_exec,unknown}`、时间戳、可观测特征值+provenance、缺失/降级原因、checkpoint seq/ref、coverage、policy/model version。隐私最小化：不把文件内容、prompt、秘密参数写入通用 trace；需要校验内容时保留 hash/字节计数/私有 fixture ref。

**依赖和并行**：group lead 先冻结字段/phase/unknown 语义；之后 A0 可在 `producer.feed` tool 分支只记录“本事件处可决策 / 未评估 / shadow would-action”；B0 同时接 opt-in 实际 trace 与 watcher。A0 可由现有 SSE/tool buffer 生成 event-level 特征；request/window 关联和 out-of-band/bash 归因依赖 B0。B0 可先描述当前 idle-only 基线，不依赖 A0；若要评估候选 sparse policy，则必须关联 A0 的 decision opportunities/decision log，否则 B0 只测 idle-only。Prokaryon tool 事件是 post-exec，A0 不可据其声称保护当前 tool；要激活策略必须另有同步 pre-action hook + checkpoint ack。

**风险 / 写面**：A0 写私有影子日志/隔离 data-dir，不清产品 buffer、不调用正式 `runtime.checkpoint`；B0 仅 opt-in、脱敏 trace 与 watcher 输出。产品 producer 当前为独立 CLI，自动主产品 lifecycle 未证；session terminal replay 参数默认关闭（`u0_cui_producer.py:384-389`），须纳入器械状态字段。当前暂停状态下二者均 BLOCKED，需授权。

**对方最强论点（钢人化推测）**：没有 per-step 决策点，trace 只会测 idle-only，不会回答 sparse 策略；因此 A0 与 B0 应作为同一 P0。

**可让与 / 不可让**：可让与 A0/B0 同属 P0、共享 schema、冻结后并行；不可让与 shadow hook 伪装成 scheduler、真实 propensity 或已生效 checkpoint。

### D3 — 骨架/固定点/回滚真实性（对应步骤 2、3）

**立场：有条件同意**先用私有 workspace 对现有 artifact rollback 做端到端真实性验证，再评策略快照；不将 session rollback 宣称为当前能力。

**代码基础**：`runtime.checkpoint` 显式过 closure gate 后发布（`cui/core/runtime.py:1110-1198`）；rollback capability 绑定 root/path/TTL，逐 path 检查预期 post hash，冲突/跳过返回 partial，只有所有请求路径 applied 才 complete（`cui/core/rollback.py:242-384`）；verify 可比 workspace 与 tree hash 并检查 CAS 可达性（`runtime.py:2025-2073`）。这些是代码机制，不等于本 Rd 新执行证据。session leg 明确 unwired，要求 session ops 时返回 partial（`session_leg.py:1-15,37-72`）。

**最小真实性场景（获授权后、私有可丢 workspace）**：①建立 known baseline / A 点；②经被支持的 producer/API 写两个互不相邻文件并 checkpoint；③再写/删除/编辑形成 B 点；④按 capability/root/paths 将单文件及双文件回滚到 A，逐文件核 before hash、scope、邻居未改、journal receipt 与 verify；⑤注入 stale post-image、无 reverse delta、路径越界、checkpoint partial、rollback 中断/重试，确认 conflict/skipped/partial 不伪 complete；⑥额外策略候选点只写到独立 shadow store/私有副本，用同一 trace 进行回滚验证，不接产品 store。

**false protection 定义**：策略/收据声明某 snapshot 是安全点，但其捕获、持久化、可读/verify、未污染、scope/hash 或对应回滚结果任一不成立。按 `complete` / `partial` / `undecidable` 分层；unknown/missing 不当成功。真实灾变、设备失效、mid-syscall kill 需要独立 fault fixture 和权限；没有授权时不碰用户工作区或共享服务。

**当前能做/不能做**：现有代码与测试资产说明 artifact path 可测试；当前讨论不运行验证，故 Rd 当前是否 PASS = 当前不可判定。artifact-only 验证可在私有 workspace 完成；messages/parts/fork/tombstone 等 session rollback 需要 session-leg 实现/授权，不能靠文件层 shadow 证明。

**对方最强论点（钢人化推测）**：应先证实固定点和 reverse-delta 本身真实可回滚；否则策略比较没有意义。

**可让与 / 不可让**：可让与固定点真实性作为 R2 硬门；不可让与将其结果外推到未接 session-leg 或全部系统状态。

### D4 — 原数学假设检验与修正（对应步骤 1、3）

**立场：有条件同意**数学检验采用假设清单逐条可证伪，而非要求一条新曲线替全部理论背书。

| 假设 | 证据/试验 | Rd 判定 |
|---|---|---|
| 人类回合 loss 可由产品窗口映射 | B0 request/session/idle 对齐，含一对多、多对一、缺失 | 现状未知；无映射即把 d 标当前不可判定，降为 step/time/window 口径 |
| checkpoint 存在/可读/未污染是安全点必要条件 | D3 hash/verify/scope/污染反例 | 任一 false-complete 或错 scope 为硬失败；未观测标 UNDECIDABLE |
| q 输入在决策点前可观测且不过未来信息 | feature provenance / label-maturity audit；H0 density/d_hours 不作产品特征 | Rc/H0 合成输入不验证生产 construct validity；需真实 trace |
| `density` 能预测成本 | 以发布实际路径数、CAS unique bytes、journal/reverse/fsync 与 retention plan 实测 | 只接受实测 Pareto；当前参数是 theta 映射，不是 realized density |
| IPS/DR 因果可识别 | 记录真实 action propensity、覆盖 overlap、延迟结果/删失 | 当前 deterministic idle-only 无额外动作 exposure；IPS/DR 不识别 |
| Rc `C_d` 可用于产品 | 核验负载、失效率/类权重、恢复概率与 request/loss 映射 | G1 失败、失效概率声明、E 非生产；只保留 model-conditional |

**对方最强论点（钢人化推测）**：把数学问题拆成实验假设可防止“模型合理”被当“系统已实现”；R2 的接线事实本身已经否决直接产品化 Rc 曲线。

**可让与 / 不可让**：可让与 Rd 输出 `RD_THEORY.md` 区分保留/修正/删除/当前不可判定；不可让与把 Rc 公式的模型内自洽等同于生产数学验证。

### D5 — 第一代策略候选（对应步骤 4）

**立场：有条件同意**只定义需比较的策略 family，不预选 winner；Rd 的第一代候选排序是待数据检验对象，而不是产品 guidance。

候选 arms（固定当前强制基线，不允许减点）：

1. **B0**：当前 idle-only/checkpoint-window 基线（记录真实产品现状）。
2. **F-only**：明确列入实际已接的固定触发点；若 producer 未触发五时点，不得把合约常量计作已存在点。
3. **Random-Budget**：在可观测决策点以预注册 propensity、有限额外点预算随机抽样；用于探索/因果 overlap comparator。
4. **q-Threshold**：特征与 q model frozen 后比较阈值/约束策略；degraded/missing 的 fail-safe 行为必须预注册。
5. **q+Random**：仅在有真实 propensity/在线标签和预算机制时进入；不视为 Rc A2 的直接复现。

第一代策略的“优”定义为：在 sponsor 冻结的 `false_protection` 风险上限、损失/RPO目标与成本预算内，Pareto 前沿上不存在在所有目标都不差且至少一项更好的候选；若预算/损失权重未定，只报告前沿、不选唯一最优。

**对方最强论点（钢人化推测）**：策略 family/同成本随机臂是 Rd 必须预注册的，能避免把 q 信息收益与多打一点评估混淆。

**可让与 / 不可让**：可让与 private replay 比较上述 arms；不可让与称 Rc A1 midpoint 或 A2 q-midpoint 是可部署第一代。A1 的中点不可观测，任何 step-based replacement 都是新 arm、新 PREREG。

### D6 — 实验矩阵与样本（对应步骤 2–4）

**立场：有条件同意**采用分阶段样本，不把任一旧 N 直接搬来；所有正式样本量由预注册目标 CI/功效和聚类结构反推。

| 数据/实验层 | 可以回答 | 不能回答 / 设计 |
|---|---|---|
| 现有代码与历史证据 | 实现结构/失败入口、已有 artifact 语义 | 不作新运行证据；本轮不执行 |
| Opt-in 真实 trace feasibility | request/window/step 映射、feature provenance、缺失/支持域、成本字段能否采齐 | 只做 schema/器械可行性，不能声称 G1 statistically closed、自然灾难率或产品 coverage |
| 私有 workspace 固定点/回滚 | safe point→reverse→rollback→verify 的 artifact 行为、scope 与 partial/undecidable | 不代表生产总体可靠率，不覆盖未接 session-leg |
| 配对 private replay × fault seed | 同 trace 下不同策略的模型/故障注入条件比较；固定随机种子与相同故障相位 | 没有自然 trace/support 或随机真实 action 时不声称生产 causal |
| 随机化 canary（后续） | 在保护边界内估计实际策略效果 | 需显式授权、随机 propensity、stop threshold、回滚/kill switch；当前不在 Rd 自动执行范围 |

29/29 的简单二项下界只在独立 Bernoulli 试验及预定义单一 outcome 等假设下有意义，不能转成每灾类可靠率；Rc 的 200/arm 只是旧模拟设计量，也不能作为 Rd 统计充分性。真实 N 当前不可判定，需依据目标 CI 宽度、最小有效差异、类覆盖、session/user 聚类和失效率预注册。

**对方最强论点（钢人化推测）**：分层 trace→私有 replay→canary 比一次大规模模拟更贴近实际，也能明确每一层能支撑什么 claim。

**可让与 / 不可让**：可让与小型 feasibility 批先检验器械，不求 coverage 结论；不可让与把小样本或 Rc n=1/场景结果用于产品可靠率。

### D7 — 指标与四类可用性阈值（对应步骤 5、6）

**立场：有条件同意**四类分类由数据和成本共同决定；在用户/owner 未冻结目标前，只能交分类规则草案，不能编造“默认阈值”。

**测量簇**：

- 安全：coverage@明确 loss/RPO、safe-point availability、recovery success、event fidelity、scope/neighbor preservation、false protection（策略声称 safe 但 checkpoint 不完整/不可读/污染/错误 scope）。
- 成本：per decision/checkpoint latency p50/p95、dirty paths/logical bytes、CAS stored unique bytes vs reused bytes、tree/root/journal/reverse-delta bytes、fsync、retention keep-set/实际 GC bytes、正常写路径额外延迟。
- 策略诊断：q Brier/log-loss/ECE/calibration slope、missingness/support、trigger rate、propensity overlap、regret、密度/成本 Pareto。

**分类阈值建议（数值门须 R0 由人类冻结）**：

1. **可用**：安全范围/损失单位明确；false-protection 观测为 0 且其单侧置信上界不高于 owner 预注册容忍值 `ε_fp`；目标 coverage 的下置信界≥`C_min`；density、成本、延迟≤冻结预算；仅限被测范围，不外推。
2. **可用但低代价调优**：无 hard safety failure；仅阈值/feature 缺失/配置可调；建议 planning boundary 为 ≤2 engineer-days 且不需要改共享契约、同步宿主 hook、session-leg 或跨进程权限边界。这个 2d 是本代表的**提案阈值**，必须人类在 R0 批准，非现行工程标准。
3. **可调优但机制代价大**：无已证明不可救的机制失败，但需要 session-leg、同步 pre-action hook、存储/权限边界或跨进程契约改变；或工作量 >2 engineer-days。工程代价上限 `E_max` 需 owner 在 R0 另定，不能由代表自定。
4. **不可用**：在冻结支持范围内出现可复现 false-complete/错误 scope/数据损坏且无法由已批准的低/高成本方案消除；或满足关键硬门失败、无可行回退。若由于样本、trace、授权不足，则不是“不可用”，而是 BLOCKED/UNDECIDABLE。

**对方最强论点（钢人化推测）**：false protection=0、coverage 下界、成本预算作为分离门槛可避免把 q AUC 或 trigger rate 误作产品价值。

**可让与 / 不可让**：可让与用参数化硬门并由人类预注册 `ε_fp/C_min/cost budgets/E_max`；不可让与把有限样本观测 0 次假保护写成总体概率绝对为 0，或把 BLOCKED/UNDECIDABLE 强行塞入四类。

### D8 — 门与止损（对应步骤 2–6）

**立场：有条件同意**按顺序设置 G0–G6，前一门未过不得越门声称产品结论。

| Gate | Go 条件 | Stop / 回退 |
|---|---|---|
| G0 定义冻结 | 六步映射、claim ladder、loss/decision 单位、schema、指标阈值、资源墙、隐私/授权、sample plan 冻结 | 任何关键字段/estimand 未决则 BLOCKED，不采正式数据 |
| G1 接线/影子 | A0/B0 shared schema、event/request/window provenance 可读回；shadow 不改变正式 publish；kill switch 有效 | malformed/gap/missing 进入 partial/undecidable；若 shadow 影响产品行为立即停 |
| G2 固定点回滚 | artifact-only 私有工作区 positive/negative controls，rollback+verify+scope 全闭合；false-complete=0 observed | wrong-path/write、假 complete 是 FAIL；缺权限/存储不可用 BLOCKED；未观测动作 UNDECIDABLE |
| G3 trace/理论 | G1 支撑域判据、turn/window 映射和 q 特征构造性边界有证据 | 不满足则只保留当前模型条件，不调阈值掩盖缺口 |
| G4 strategy shadow | 记录完整 policy version、feature、decision、budget、missing/degraded；无真实 action | 不可复算 / truth provenance 缺失立即 shadow-stop |
| G5 paired evaluation | frozen trace×fault-seed 对照、paired outcomes、cost 与 safety metrics 齐全；因果 claim 有实际随机化 propensity | overlap 不足只报 model-based；不得误写 causal |
| G6 classify/action | 用 R0 冻结阈值分类，产物含 owner/依赖/写面/成本/回退 | 指标缺口留 UNDECIDABLE；决定 go/no-go 交人类 |

所有正式运行按工程现行唯一入口、单轮时间墙/资源门执行；本讨论本身不运行。暂停状态、缺 consent、共享资源不可用、资源不足、代码级 stop/rollback 未获授权均为 BLOCKED，不作为产品 FAIL/PASS。

**对方最强论点（钢人化推测）**：门顺序能分离“接线可观测”“回滚真能用”“数学适配”“策略收益”，避免一次打包实验的假闭合。

**可让与 / 不可让**：可让与六门及失败分流；不可让与因时间压力跳过授权、false-protection、恢复闭环或把 BLOCKED 当绿。

### D9 — 结果到工程行动（对应步骤 5、6）

**立场：有条件同意**分类后必须输出工程行动包，不由分数自动触发实现。

| Rd 分类/状态 | 行动映射（交给人类决策） |
|---|---|
| 可用（限定 scope） | 批准下一步受限推进/外部 pilot；明确用户范围、RPO 语义、监测与 kill switch；不能自动扩展到未测场景 |
| 可用、低代价调优 | 给可单独关闭的 feature/threshold/cost 改善包；冻结新版本预注册并按门复测 |
| 高代价调优 | 提交投资选择：sync hook / session-leg / storage 等工程规模、机会成本和回退；未批准不执行 |
| 不可用 | 提交重设计/停止选项，列出失败机制与不能由密度/q 修补的边界 |
| BLOCKED/UNDECIDABLE | 补授权/器械/trace/资源/测量；不得自动归类或开工 |

每个行动包须有任务、owner、依赖、写面、验收、成本估计/依据、风险、回退点和人类 decision point。产品化 D 不作为 Rd 自动输出。

**对方最强论点（钢人化推测）**：Rd 终点不是再给指标，而是可由人类签收的工程分叉和可回退行动包。

**可让与 / 不可让**：可让与分类映射为建议，最终由人类批准；不可让与以模型排序代替价值裁决或把未决资源/授权问题私自升级成 FAIL。

### D10 — 交付、拓扑、成本、暂停状态（对应步骤 6）

**立场：有条件同意** group lead 先冻结共享 schema，A0/B0 再并行；当前只交设计，执行整体 BLOCKED，直到人类明确恢复 cui-panguan。

**建议拓扑**：

1. **G0 / Rd group lead**：冻结 scope、schema、六步映射、阈值参数、PREREG/stop，整合残差；A0/B0 共用此组级包，不能分别自造 schema。
2. **R1 [P] A0 与 B0**：写面分离；A0 限 shadow opportunity/decision logs，B0 限 opt-in trace/watcher/schema validation；共同 schema 由 group lead 单写冻结。R1 后续 shadow q 依赖两者。
3. **R2 rollback**：artifact rollback 验证可与 R1 规划并行准备；正式运行需 private workspace 和授权。session-leg 是独立高代价闭包，不能暗含在 artifact rollback PASS。
4. **R3 theory**：可只读并行，输入固定产品事实、Rc 假设、H0 construct-validity；不得写产品规范。
5. **R4 strategy → R5 classify → R6 action**：串行依赖 R1/R2/R3 的证据及 sponsor 阈值。若 R1 schema 改动影响策略输入，回到 R0 修订 PREREG。

**交付物建议**：`RD_PREREG.md`、`RD_WIRING.md`、`RD_ROLLBACK.md`、`RD_THEORY.md`、`RD_POLICY.md`、`RD_CLASSIFY.md`、`RD_ACTION.md`；path/owner/写面由父中层与人类冻结。本轮不创建这些执行件。

**成本/工作量（规划估算，非承诺）**：R0 设计/冻结 S；R1 schema+A0/B0 接线 M/L，约 3–6 engineer-days 低置信，另加真实 trace 日历采集期（当前不可判定）；R2 artifact rollback 私有验证 M，约 2–4 engineer-days；R3 理论/claim 复核 S，约 1–2 engineer-days；R4 policy/paired replay L，约 4–8 engineer-days，取决于 trace/故障覆盖；R5/R6 分类行动 S/M，约 1–3 engineer-days。以上只用于范围规划，须执行前核资源、适配器时间墙与人类批准，不能作为上线承诺。核心不确定成本是 session-leg / synchronous pre-action host hook，可能构成高代价架构变更，另估不塞入上述 baseline。

**对方最强论点（钢人化推测）**：R1 A0/B0 有共享 schema 必须 group lead；R4 后任何 arm 比较前应先验证 engine 和 feature support，否则策略得分没有解释力。

**可让与 / 不可让**：可让与此 topology/写面划分作为草案；不可让与假设资源窗、隐私授权、同步 hook 已存在，或将当前暂停的支线视为已获执行许可。

## 推荐阶段 / 拓扑 / 样本 / 阈值汇总

- **阶段**：R0 freeze → R1 A0/B0 shadow+真实 trace feasibility → R2 artifact rollback truth → R3 theory/construct validity → R4 候选策略 private replay → R5 四类分类 → R6 人类行动包。
- **串并行**：R0 先冻 shared schema；R1 A0∥B0 + R3 只读审查可并行；R2 可准备并行、正式证据以可用实例/授权为门；R4→R5→R6 串行。
- **样本**：工具/trace feasibility pilot 只覆盖字段与失败分支，不声称统计闭合；正式 N 由目标 CI/power、rare-event strata、session 聚类、最小有意义效应预注册。Rc 的 29/29、200/arm 不直接移植。
- **阈值**：R0 由人类/产品 owner 冻结 `ε_fp`、`C_min`、ρ/cost/latency budgets、工程低/高成本分界；未定值不得分类。false-protection 要求零观察并报告单侧上界≤`ε_fp`，不能有限样本宣称总体绝对零。
- **四类可用性**：可用=硬安全/coverage/cost 门均过且只限测试 scope；低代价调优=不触核心边界且预算内可调；高代价调优=需 session-leg/sync hook/共享契约或越过冻结工程成本界；不可用=冻结支持范围有不可接受安全失效且无批准回退。BLOCKED/UNDECIDABLE 是独立状态，不能挤入四类。

## 最小可执行 Rd（代价最小但仍可回答关键决策）

1. **当前只做 R0 设计及授权准备**：确认 human six-step、claim、共享 schema、隐私/暂停门、false-protection/coverage/cost 阈值、stop 与样本计划；未获授权不启动真实 trace 或接线。
2. **获人类显式授权后先做窄 R1 feasibility**：A0 只 shadow 记录 decision opportunity，不改 product checkpoint；B0 从 opt-in trace 采最小元数据并验证 request/window/tool/provenance/watcher 关联。若 schema/关联做不到，立刻 BLOCKED/UNDECIDABLE，不进入模型策略评估。
3. **同一 private workspace 做 R2 固定 artifact checkpoint → edit/write → capability rollback → hash/scope/verify；negative controls 验冲突/partial/undecidable。** 这一步先答“文件骨架真的能否回滚”；不把它叫完整 session rollback。
4. **只在 R1/R2 成立后做小规模 paired private replay**：baseline idle-only vs 固定点/同预算随机/q-shadow 候选（q 参数来源先明确）；先验证决策日志和成本 Pareto。若候选没有可观测特征支持或 false protection 非零，停止，不扩到 1000/臂。
5. **R5 分类 + R6 行动包**：按预注册门分类，交人类决定“有限推进 / 低成本修 / 高成本投资 / 重设计 / 暂停”。这避免 Rd 再变成一轮大仿真；大样本只在小样本显露明确可检验差异后启动。

## 与 lelouch-a 最可能的分歧 / 需要回应

1. **阈值冻结权**：数值 ε_fp/C_min/成本边界是否由人类在 R0 冻结，还是 Rd 代表可先给临时建议？我认为只能提交参数化提案，不能自定产品门。
2. **P0 scope**：A0/B0 schema 冻结后并行是否足以满足“决策点先行”？我接受 shadow hook 与 B0 同 P0，但反对把无候选 policy 的 `not_evaluated` opportunity count 宣称为 sparse policy 已评估。
3. **会话腿范围**：Rd 的“骨架回滚”是否以 artifact-only 为第一闭包、将 session-leg 明确列高代价/未接项？还是六步的“真的能回滚”必须先覆盖 messages/parts？目前代码 `UnwiredSessionLegExecutor` 明确 partial，价值范围需人类选择。

## 共识候选 / 未决

- **共识候选（本支线提议，非双方共识）**：Rd 必须产出六步→证据→分类→行动包；Rc 只作 model-conditional stress/reference；R1 A0/B0 共 schema 并行、R2 固定 artifact rollback、R3 theory、R4 strategy、R5 classify、R6 action；A0/P1 q 都 shadow，产品 d 默认与最优密度在 Rd 内禁止决定。
- **未决/当前不可判定**：cui-panguan 暂停何时解除；真实 trace/隐私授权是否可得；request/session 与 idle 映射；同步 pre-action hook 可否不改共享执行器；session-leg 投资是否在 Rd 第一轮范围；ε_fp/C_min/cost 与低/高成本阈值；正式统计 N。

## Rd 结束后人类能做什么工程决策

Rd 的成功标准不是“选出一个 d”，而是人类可基于证据签一个且仅一个下一步：

1. **有限可用**：批准限定 artifact-only/scope-limited canary；
2. **低代价调优**：批准具体字段/阈值/coverage 修复包；
3. **高代价投资**：决定是否批准 session-leg 或同步宿主 hook 等跨边界工作；
4. **不可用/暂停**：停止策略方向或要求重设计；
5. **BLOCKED/UNDECIDABLE**：明确补授权、补 trace 或补测量，不把“尚无证据”伪装成产品 FAIL/PASS。

## 收尾召回记录

- **RD-N10｜交付读回**：我是 schneizel-b；再次显式召回 M4-ringofamphoreus、cross-branch-coordination（TSL）、G0-zero-mask-meta-discipline-ritual；执行 M4 §八、TSL I-5、G0 中层验收；产物为六步映射、D1–D10、阶段拓扑、阈值/样本建议与工程决策选项；证据落点：本文件最终读回。
