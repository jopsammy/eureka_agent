# Q1 亮点线 · 补漏扫描（GAP_FILL）

> 调研截止日：2026-12-05。性质：**只读补漏扫描**，未修改原 24 条、未改任何产品代码/契约/规则/锚点。
> 输入：`highlights.json`（24 条 / 五层）+ `REPORT.md` + 工程根 `D:\eureka_agent`。
> 纪律：唯一写面 = 本目录；只新增 `GAP_FILL.md` + `highlights_supplement.json`；证据均可点开；不臆造。
> 召回块：本叶已显式加载 `G0-zero-mask-meta-discipline-ritual`，按叶角色执行、未 spawn 下级。

---

## 一、原 24 条覆盖对象速览

| ID | 层 | 覆盖的对象（模块/能力/思想） |
|---|---|---|
| H01 | L1 | 独立治理层 Eukaryon（discrete-thesis 差异化层） |
| H02 | L1 | Madoka = 治理=环境约束（非过滤器） |
| H03 | L1 | 三支柱 + 状态-权力不可互代（Prop 6.1） |
| H04 | L1 | 13 条件 HC/SC/EC 编码体系 |
| H05 | L1 | GN-004 无知之幕 + T1/T2/T3 |
| H06 | L1 | Geass/Homura/GN-004 三族 + 提交-验证-接受 + 三层权限管线 |
| H07 | L2 | Prokaryon clean-room 自建核 + AEP 并发分片池 + Job Object |
| H08 | L2 | 核事件账本 + lease/fencing + 可重建读模型 |
| H09 | L2 | delta-sink 流式投影 |
| H10 | L2 | per-session 根 + 逐轮热加载 |
| H11 | L2 | U0 唯一碰核 + 桥/SSE 透明代理 |
| H12 | L3 | Cherry 1.9.13 定向改造（~240 行绑定） |
| H13 | L3 | 集群树可视化（模块12） |
| H14 | L3 | IDE 协同面（模块8） |
| H15 | L3 | TUI 终端面（模块16） |
| H16 | L3 | 黑盒真相感知（模块10，五红线） |
| H17 | L3 | 锚点星轨 + 崔判官 CUI |
| H18 | L4 | AC 范式（锚点契约人机协同） |
| H19 | L4 | 双通道机测 + test_entry_adapter 唯一入口 / MDLT |
| H20 | L4 | 锚点体系四级 + current-note G2 |
| H21 | L4 | 元纪律 lelouch + 委派契约 + 跨支线协同 + popper-sword 红队 |
| H22 | L5 | 幂等对账 + 可恢复性 |
| H23 | L5 | 多开并行纪律 + 资源护栏 + 孤儿根因治理 |
| H24 | L5 | 性能基线（prewarm / R18 / 首可见） |

**24 条已系统覆盖的主干**：治理层理论骨架（H01–H06）、自建核与执行事实链（H07–H11）、表现层六大面（H12–H17 中 5 条 + 星轨/CUI）、方法论主干（H18–H21）、长程工艺与性能（H22–H24）。**缺口集中在：若干「实现级子系统」只被上层概念一笔带过、以及方法论工具箱中的两个高阶方法。**

---

## 二、巡检覆盖表（54 个重大对象）

> 状态：`covered`=24 条已作为亮点主体覆盖；`partial`=被上层概念提及但未作为独立对象展开；`missing`=24 条完全未覆盖。

### A. 治理层与单元

| # | 重大对象 | 状态 | 说明 |
|---|---|---|---|
| 1 | Eukaryon | covered | H01/H03 |
| 2 | Madoka | covered | H02 |
| 3 | Geass | covered | H06 |
| 4 | Homura | covered | H06 |
| 5 | GN-004 | covered | H05 |
| 6 | 13 条件 HC/SC/EC | covered | H04 |
| 7 | 三层权限管线 | covered | H06 |
| 8 | 提交-验证-接受 | covered | H06 |
| 9 | 无知之幕 | covered | H05 |
| 10 | 三支柱 / 状态-权力不可互代 | covered | H03 |
| 11 | **U2 状态投影引擎**（事件→"做到哪了"投影 / checkpoint 检测 / 三值闭合 / U1 回放重建） | **partial** | H03/H08/H20 只命名"状态/读模型/锚点"，无引擎主体 → 见补漏 S05 |
| 12 | **U6 人机信号网关**（EC-6/EC-7 唯一出口 / 阻塞式 ask_user / 幂等 resolve） | **partial** | H12 仅提"EC-7 渲染现成" → 见补漏 S03 |
| 13 | **U7 档位配置器**（贤者/指挥/疯狂三档 / 狂奔=预授权≠批准） | **missing** | 无一条覆盖 → 见补漏 S02 |
| 14 | U4 契约与校验器 | partial | H06/H04 概念覆盖；引擎本体不单列（不建议） |
| 15 | U5' Subagent 治理域（模块 5p） | partial | H06 概念覆盖；**模块目录仅 `.gitkeep`（未实现）**（不建议） |

### B. 核与运行时

| # | 重大对象 | 状态 | 说明 |
|---|---|---|---|
| 16 | Prokaryon | covered | H07 |
| 17 | AEP 执行分片池 | covered | H07 |
| 18 | execution / delta-sink | covered | H09 |
| 19 | per-session 根 / 逐轮热加载 | covered | H10 |
| 20 | U0 桥 / SSE | covered | H11 |
| 21 | 子代理机制（嵌套/续接） | partial | H06/H13 分散提及；作为机制主体不单列 |
| 22 | Job Object 无孤儿 | covered | H07/H23 |
| 23 | 事件账本 / lease / fencing | covered | H08 |
| 24 | **本地模型运行时**（Q3_K_M 本地降级 + CPU/Vulkan live + `eureka-local` + 降级横幅 + degraded 审计） | **missing** | 无一条覆盖 → 见补漏 S04 |
| 25 | F34 治理时间墙（300s 默认 + 15min 守卫窗 + 审批） | partial | H19（时间墙）/H23（资源护栏）覆盖其语义；F34 是具体支线接线，不单列 |

### C. 表现层与资产

| # | 重大对象 | 状态 | 说明 |
|---|---|---|---|
| 26 | Cherry 1.9.13 改造 | covered | H12 |
| 27 | 集群树（模块12） | covered | H13 |
| 28 | IDE 协同面（模块8） | covered | H14 |
| 29 | TUI（模块16） | covered | H15 |
| 30 | blackbox（模块10） | covered | H16 |
| 31 | 锚点星轨 | covered | H17 |
| 32 | 崔判官 CUI | covered | H17 |
| 33 | **音景资产（模块15）** | **missing** | 功能反馈非音乐；人类听感 W9 未签收 → 不建议作"已达成"亮点 |
| 34 | **品牌资产（模块11）** | **missing** | 纯资产/无运行时/无理论 → 不建议 |
| 35 | **IDE 监视宿主（模块9 watcher / utilityProcess / MessagePort / 复验地板）** | **missing** | 真实工程，但理论独特性低 → 不建议独立成亮点 |
| 36 | **形式化锚点契约（模块13 Homura-s-gun：Merkle 承诺 / 状态向量 / 能力令牌 / 回滚纪元 / 机械校验器）** | **missing** | 无一条覆盖 → 见补漏 S01 |

### D. 工程方法论

| # | 重大对象 | 状态 | 说明 |
|---|---|---|---|
| 37 | AC 范式 | covered | H18 |
| 38 | 双通道机测 / MDLT / adapter | covered | H19 |
| 39 | 锚点体系四级 | covered | H20 |
| 40 | lelouch 元纪律 | covered | H21 |
| 41 | 跨支线协同（TSL/M4） | covered | H21 |
| 42 | popper-sword 红队 | covered | H21 |
| 43 | 委派契约（rules-7-a/b） | covered | H21 |
| 44 | **锚点净化方法（anchor-purification）** | **missing** | 无一条覆盖 → 见补漏 S06 |
| 45 | demand-first-review | missing | 范围窄，可归 H21 方法论族（不建议单列） |
| 46 | **规划锻造 X4 / 人类控制面二次切分 X5** | **partial** | H18 概念层；X4/X5 工具方法未覆盖 → 见补漏 S07 |
| 47 | s-series（s0101–s0602）契约/规划链 | partial | H18/H19 概念覆盖；实现细节不单列 |

### E. 特殊能力与工艺

| # | 重大对象 | 状态 | 说明 |
|---|---|---|---|
| 48 | prewarm | covered | H24 |
| 49 | R18 性能基线 | covered | H24 |
| 50 | f43 启动运行时 | partial | H24（prewarm 数据）覆盖体验指标；启动编排细节不单列 |
| 51 | 技能系统 | partial | H10（热加载）覆盖；体系本身不单列 |
| 52 | 规则体系（rules-0~8） | partial | H04/H20/H21 分散覆盖；不单列 |
| 53 | 幂等对账 | covered | H22 |
| 54 | 多开并行纪律 | covered | H23 |

**巡检统计：54 个重大对象 = covered 35 / partial 11 / missing 8。**

---

## 三、补漏建议（7 条）

> 判据：`有独特理论/设计思想` + `有实证（可点开）` + `对宣发有价值`。编号 `S01–S07`（不入原 24，仅作增量候选）。

### S01｜形式化锚点契约：锚点不是聊天记录，是可承诺、可回滚、可机械校验的结构化声明

- **一句话价值**：把"做到哪了"从散文升级为带 Merkle 承诺、状态向量折叠、能力令牌、回滚纪元的正式契约，且由不判语义的机械校验器兜底。
- **核心思想**：`AnchorLeaf`（内容寻址）+ `StateVector(intact/valid/complete/settled)` join/fold + `MerkleDAG` 统一根算法 + `CapabilityToken(可委托/可撤销/quorum)` + `RollbackEpoch`（回滚把受影响 claim 置 UNKNOWN、新 generation+supersedes）+ `ValidUntil`（seq/time/dependency）。校验器**只查机制合法性、不判语义真值、永不产出 `SUPPORTED`**。
- **证据**：
  - `modules/模块13_Homura-s-gun锚点契约/core/INTERFACES.md:24-43`（StateVector / MerkleDAG / CapabilityToken / RollbackEpoch / ValidUntil 协议）
  - `modules/模块13_Homura-s-gun锚点契约/validators/README.md:3-6`（mechanical legality checker，no network/no LLM，never SUPPORTED）
  - `modules/模块13_Homura-s-gun锚点契约/validators/README.md:68-88`（L-01~L-08 机械规则 + 归档豁免边界）
  - `EVALUATION.md:66`（模块13 validator 机械检查结构/scope/证据引用，不判语义真值）
- **为何原 24 条未覆盖**：H20 讲"锚点体系四级是什么"、H17 讲"锚点星轨 UI + CUI 检查点"，二者都在概念/表现层；没有一条覆盖"锚点作为可密码学承诺、可状态向量折叠、可令牌委托、可回滚的**正式契约引擎**"。

### S02｜治理档位：贤者 / 指挥 / 疯狂——权力可委托，但治理永不关闭

- **一句话价值**：三档正交配置，最激进的"疯狂档"不是关掉治理，而是把决策权换成人类预授权，治理法庭仍全程在岗。
- **核心思想**：f26-Q1 冻结语义——`治理在岗(review_court_active) ≠ 人类批准`，二者正交；常规/指挥档 `decision_source=human_approved, human_approval_required=True`；狂奔档 `decision_source=preauthorized`（人类**预授权**，语义上不等于人类批准）、`human_approval_required=False`，且 `review_court_active` 仍为 True。配置缺失时按保守方向归一。
- **证据**：
  - `modules/模块7_档位配置器/u7_mode_configurator.py:21-28`（f26-Q1 语义：治理在岗≠批准；狂奔=preauthorized≠human approved；review_court_active 仍 True）
  - `modules/模块7_档位配置器/u7_mode_configurator.py:52-65`（贤者/指挥/疯狂 ↔ 契约档位键唯一映射）
  - `.trae/specs/工程目录拓扑.md:114`（U7：常规/狂奔、行动/工作台正交配置；狂奔=治理权委托非治理关闭）
- **为何原 24 条未覆盖**：H02（治理=环境约束）、H06（三族分权）都在讲"治理是什么"；没有一条覆盖"治理强度如何作为**正交档位**被人类按需调高/调低，而调低不等于关闭"这一具体治理取舍。

### S03｜机向人信号协议：治理的唯一出口不是日志，是结构化选择题

- **一句话价值**：EC-6/EC-7 信号唯一出口——四类结构化 UI 信号、真阻塞式请示、幂等回执、投递失败分级 fail-closed。
- **核心思想**：`publish` 深拷贝→入口生成 `signal_id/question_id`（调用方不负责）→七字段+分形 payload 校验→幂等去重→落账 U1→非阻塞投递；`ask_user` 真阻塞（`Event.wait`，默认 300s 超时降级 `deferred/SUBMISSION_PENDING_TIMEOUT`）；`resolve` 彻底幂等空操作（无匹配/已 resolve 零副作用不写 U1）；四类 `question_card/awaiting_human/notification/governance_status` 对应契约 2.0.0。
- **证据**：
  - `modules/模块6_人机信号网关/u6_human_signal_gateway.py:2-5`（EC-6/EC-7 唯一出口 + 四类 UI 信号）
  - `modules/模块6_人机信号网关/u6_human_signal_gateway.py:24-33`（ask_user 真阻塞 + resolve 幂等 + 超时降级）
  - `modules/模块6_人机信号网关/u6_human_signal_gateway.py:52-67`（SignalType 四类枚举；契约 2.0.0）
- **为何原 24 条未覆盖**：H05 是"审查者 GN-004"、H12 只提"EC-7 渲染现成"；没有一条把"机向人信号**网关**（唯一出口/阻塞请示/幂等/失败分级）"作为独立子系统——而这正是治理把判断交回人类的物理通道。

### S04｜本地模型运行时：没有网络和 API key，eureka 也能跑（可降级，但可审计）

- **一句话价值**：Q3_K_M 本地模型焊入 + CPU/Vulkan 真机 live + `eureka-local` 兜底 provider + 降级横幅 + 工具 `degraded=true` 审计——离线可运行且不假装满血。
- **核心思想**：F44-A 本地模型运行时（Q3_K_M，≈1.41GB，三后端 cpu/cuda/vulkan，GPU 优先 CUDA→Vulkan→CPU）；无标准 provider 时注入 `eureka-local`，全局 `ModelFallbackBanner` 提示降级；工具 `degraded=true` 审计记录"best-effort 全开、仅警告"；FC1 独立复跑 49+18、CPU 53.14 t/s。
- **证据**：
  - `current-note.md:4`（f44 FC1–FC6：Q3_K_M 本地降级、CPU/Vulkan live、chatbox/eureka、降级横幅、工具 degraded 审计）
  - `current-note.md:419-429`（Q3_K_M 焊入、GPU 优先、`eureka-local` 注入、ModelFallbackBanner、degraded 审计、FC1 PASS、CPU 53.14 t/s）
- **为何原 24 条未覆盖**：H24 只讲 prewarm/R18 **性能数字**，H10 讲**热加载**；没有一条覆盖"本地大模型降级运行 + 多后端 + 降级可观测/可审计"这一运行时能力。

### S05｜状态投影引擎：把治理事件投影成"做到哪了"，而不只是日志

- **一句话价值**：U2 把 append-only 治理事件投影为语义状态（checkpoint 列表/三段交接），并提供 checkpoint 边界形式化检测与从 U1 回放重建。
- **核心思想**：`StateProjectionProjector` 把 `GovernanceEvent` 投影为 checkpoint 状态（id/status/evidence_ref/handover_sections），落 `stage_seam_contract.schema.json`；`rebuild_history` 从 U1 回放重建；`detect_spec_plan_start` / `detect_plan_step_complete` 把"开始规划/完成第 N 步"识别为形式化 checkpoint 边界；三值闭合校验 + 写前判定（write-before-decision）作为独立测试面。
- **证据**：
  - `modules/模块2_状态投影引擎/u2_state_projection.py:1`（投影器注册表 + 状态断面投影 + `rebuild_history` 回放重建）
  - `modules/模块2_状态投影引擎/u2_checkpoint_detection.py:1`（checkpoint 边界形式化检测 `spec_plan_start` / `plan_step_complete`）
  - `modules/模块2_状态投影引擎/test_u2_closure_validation.py`、`test_u2_write_before_decision.py`（闭合校验 / 写前判定测试）
- **为何原 24 条未覆盖**：H03/H08/H20 只是把"状态/读模型/锚点"当名词用；没有一条把"U2 把事件流投影成'做到哪了'的**引擎**"作为独立对象——而这是"状态连续性"支柱的落地实现。

### S06｜锚点净化：让锚点体系长期不腐化的运维方法论

- **一句话价值**：先量化判断"值不值得净化、收敛到什么深度"，再改前快照 + 归档路由 + 任务族结构折叠——防止长寿文档越迭代越读不动。
- **核心思想**：anchor-purification 对"越写越长越乱"的长寿文档（current-note/spec/AGENTS/README/锚点族）做四件事：①量化判断值不值得净化（不值得也是结论，硬压可能损失大于收益）；②保守/激进档位由人类选定；③动手前强制改前快照 + 归档路由登记；④结构收敛（闭合任务族折叠）+ 历史中枢归置。
- **证据**：
  - `.opencode/skills/anchor-purification/SKILL.md:2`（量化判断 + 保守/激进档 + 改前快照/归档路由 + 结构收敛/历史中枢）
  - `current-note.md:488`（锚点净化三波已闭合：current-note −75.5%、任务族折叠 14 族 53 件 sha 全对账）
  - `ANCHORSHISTORY.md:1066`（anchor-purification W3 ledger 合并登记）
- **为何原 24 条未覆盖**：H20 讲锚点"是什么/四级结构"、H21 讲元纪律/委派/协同；没有一条覆盖"锚点体系自身如何被**运维净化**以长期保活"——这是让 H20 能持续成立的方法。

### S07｜人类控制面二次切分：把一份全局规划落成人类能直接指挥的 3–5 个终端

- **一句话价值**：X4 规划锻造 + X5 二次切分——把"一份大规划"切成 3–5 个人类可观察控制面，每面配 leader + 锚点篮子，人类照着开终端并行驱动一群 agent。
- **核心思想**：X4（kongming）把任务拉进规划态，按规划五问/九步产出四锚到 `.eureka/specs/<task>/`，以 L0–L2 分级防流程膨胀；X5（zhongda）在全局规划完成后二次切分成 3–5 个"语义面/可观察窗"，产出一页人类控制面 md（60 秒内可照着开终端+做选择）与每面派生的锚点篮子（索引 + 面锚点包，与 md 同源），阶段边界用断面四产物闭合。
- **证据**：
  - `.opencode/skills/X4-kongming-spec-forge/SKILL.md:2`（规划五问/九步/四锚 L0–L2 分级）
  - `.opencode/skills/X5-zhongda-control-surface/SKILL.md:2`（全局规划→3–5 个人类可观察控制面 + 每面锚点篮子 + 阶段断面闭合）
  - `.eureka/specs/F702-kernel-potential-release/zhongda/`（face-spec / face-topology / face-tasks 控制面实例）
- **为何原 24 条未覆盖**：H18（AC 范式）是理论、H21（元纪律/委派）是调度哲学；没有一条覆盖"如何把一份长程规划**面向人类**二次切分成可直接指挥的少数控制面"这一人机协同落点。

---

## 四、巡检到但不建议新增的项（避免凑数）

| 对象 | 状态 | 不建议理由 |
|---|---|---|
| 音景资产（模块15） | missing | 设计独特（功能反馈非音乐、响度=重要性、SHA 可复现），但**人类听感 W9 未签收**（`README.md` §6），证据为资产级非体验级 → 现不宜作"已达成"亮点，可在人类签收后补。 |
| 品牌资产（模块11） | missing | 纯资产归档、无运行时、无独特理论（`README.md`）；不构成能力亮点。 |
| IDE 监视宿主（模块9） | missing | 真实工程（utilityProcess 隔离/看门狗/MessagePort/复验地板），但属工程优化、理论独特性低、宣发价值弱，可并入 H14/H19 作工程细节。 |
| U4 契约与校验器 / U5' Subagent 治理域 | partial | 概念已被 H06/H04 覆盖；且 5p 模块目录仅 `.gitkeep`（**未实现**），不宜作亮点。 |
| 子代理机制 | partial | H06（三族）/H13（集群树）已覆盖其可观测面；作为机制主体不单列。 |
| F34 治理时间墙 | partial | H19（时间墙）+ H23（资源护栏）覆盖其语义；F34 是具体支线接线。 |
| demand-first-review | missing | 范围窄（共享面真实需求审查），可归 H21 方法论族。 |
| s-series（s0101–s0602） | partial | H18（AC 范式）+ H19（双通道）覆盖概念；实现链不单列。 |
| code-review / technical-writing / performance-lowering / gsap / impeccable / acp-* / rb-research-brief-quality | 通用 | 通用工具/外部 skill，非 eureka 独有差异化，不列 Q1 亮点。 |

---

## 五、补漏结论

- **巡检重大对象 54 个：covered 35 / partial 11 / missing 8。**
- **补漏建议 7 条（S01–S07）**：S01 形式化锚点契约、S02 治理档位、S03 机向人信号协议、S04 本地模型运行时、S05 状态投影引擎、S06 锚点净化、S07 人类控制面二次切分。
- **最值得补的 3 条**：
  1. **S01 形式化锚点契约**——现有 24 条对"锚点"最多讲到概念/UI，缺的是最硬核、最具技术辨识度的契约引擎（Merkle/状态向量/令牌/回滚/机械校验）。
  2. **S02 治理档位（贤者/指挥/疯狂）**——极具宣发张力的一句话设计（"权力可委托，治理永不关闭"），且有已实现代码与冻结语义。
  3. **S03 机向人信号协议**——把"治理如何把判断交回人类"从抽象落到可点开的唯一出口网关（阻塞请示/幂等/失败分级）。
- **其余 4 条（S04–S07）** 分别补齐"运行时本地化""状态连续性落地""锚点运维""人类可操作性"四个此前只有概念、没有主体的缺口。
- 原始 `highlights.json` / `REPORT.md` 未改动；增量结构见 `highlights_supplement.json`（`supplement_count=7`）。
