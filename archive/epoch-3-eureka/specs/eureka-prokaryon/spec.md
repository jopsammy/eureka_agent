# F701（eureka-prokaryon） · 定形面（spec.md）

> **锚位**：四锚之「定形面」（定形=本文件 / 结构=`topology.md` / 执行=`tasks.md` / 证据=`checklist.md`）；另配 `note.md`（三段交接）。
> **定位**：承载**不变量 / 闭合判据 / 接口 / 红线**。读者 = 验证者、人类、独立审查方。
> **生命周期**：**基线（少变）**；新工作走**追加批**（append-only），不覆写已闭合结论。
> **上游指令**：`.trae/specs/eureka-prokaryon/STRATEGY.md`（主策略官，Q1–Q3 已裁决）。
> **证据标注约定**：`[实测]` = 本仓有可复算证据；`[报告声称]` = 上游报告原文；`[推断]` = 未实证；`[UNMEASURED]` = 明确未测。**推断不得冒充实测。**

## 〇、元信息

| 字段 | 值 |
|---|---|
| 支线编号 | **F701**（独特支线） |
| 任务标识 | `F701 / eureka-prokaryon` |
| 分级 | **L2**（Q2/Q3 明确为「是」：跨会话、多分支、不可逆） |
| 版本 | v4（R2 警示放行收尾：S-1..S-14 + 三项人类裁决；落点 `模块i_EurekaProkaryon`） |
| 建立日期 | 2026-11-10 |
| 三值状态 | **已闭合**（旧表述引文：**已闭合（program-level，2026-12-10；残余视作通过）**） |
| 规划执行者 | eureka-prokaryon group lead（中层语义层 / 主线程），研究子代理 4 路并行（见 `tasks.md §四`） |
| 独立审查 | 待拉起 GN-004 |

## 一、Why（目的与价值）

- **目的**：新开 **F 级支线 `eureka-prokaryon`**——以 opencode 为蓝本/兼容接口，构筑 **clean-room 新核**（实践形态 = fork + 重命名 + 双原核核心重构），先以 **F34 最小消费面**做实验场，证明**核侧四指标**不劣于、并在 `A_main_kernel` 与 100 会话吞吐上优于 opencode 原型，再全量构筑 + 接线。
- **价值判据（可验收，非形容词）**：
  1. 四指标 A/B 在同一消费面、同一负载下**可复算**，且 `A_main_kernel`（**核侧** `interrupt`→终态事实）与 `100 会话吞吐/队列深度` 显著优于 opencode 原型基线，`每会话内存 / 崩溃隔离恢复` 不劣化（判据见 FC8；「显著」口径见 V3）。**注**：`A_main=119.0` 是 **renderer 侧** A_main（R11 §2.1），**不得**作核侧基线。
  2. F34 的 hang 判据（真实进度事件 `last_activity`）在新核上**语义等价可得**，F34 解冻后不丢证据链（FC9）。
  3. 产品面**零 opencode 名词**，同时保留 opencode 兼容接口（FC10/FC11）。
  4. 权威层级**先定**，四本账差异逐条归因（FC5），不再新增第五本账。

## 二、不变量（基线，少变）

> 理论锚定见 `note.md §八`。I-1..I-5 为论文原文锚定；J6..J13 为工程推论（**不得**声称「论文已定义四平面」）。

| # | 不变量 | 理由（为什么不能被执行便利性侵蚀） |
|---|---|---|
| **I-1 治理即锚定** | 治理层不得产出任何「连续轨迹式」权威；凡对外声明的状态，必须锚定到**离散、可恢复、可验证、可问责**的状态点。无锚点的执行轨迹在工程上等价黑箱，禁止作为真相。 | `03_definition.tex:91,100` |
| **I-2 状态-权力不可互代** | 状态治理机制与权力治理机制必须**同时存在且各自独立运作**；禁止用权限规则修复状态断裂、用持久化修复权力越界。 | `06_eukaryon.tex:39-42` |
| **I-3 权限三闸合取** | 任何工具调用释放到外部世界，必须**同时**满足：①当前权限模式允许；②不可逆操作已过预设审批闸门；③执行边界在隔离或回滚覆盖内。三层（可见性/审批/隔离）**不得互相替代**；不得以「模型看不到」推定「系统不会执行」。 | `03_definition.tex:96` + `06_eukaryon.tex:141-149` + `02_answers.tex:47` |
| **I-4 独立证据取代自述** | 任何「已闭合」判定**不得由执行者自述承担**；必须来自独立于执行者的验证机制。三值状态（已闭合/未闭合/当前不可判定）不得降级为二值。 | `06_eukaryon.tex:129` + `09_long_horizon.tex:80` + 13 条件 SC-3/EC-3（`04_conditions.tex:143-174`） |
| **I-5 写入权与读模型分离** | 真相写入权是最高级别权力：执行面**只发事实、不写裁决、不写终态、不做闭合**；状态写入须经提交-验证-接受三步，验证环节独立于提交者与主线程；读模型/投影一律派生、只读、可重建，**不得作为权威**。 | `06_eukaryon.tex:44,77` + `07_eukaryon_extensions.tex:46-48` |
| **J1 双原核四平面（工程推论）** | 核分四平面：**执行面 / 真相热面 / 真相冷面 / 读模型**。执行面不写裁决、不写终态、不做闭合；冷面异步消费、可并行可重放、不阻塞执行路径。 | 四平面是**工程推论**（原文仅三层同心模型 `03:62-83`；`06:77` 支持不可变事件+派生投影，`08_cortex:98` 支持「投影是固有属性」）；**不得写成论文已论证的四层** |
| **J2 append-only 不可硬删** | 真相热面为 **append-only 单写日志**；**禁止硬删/覆写已发生事实**（opencode 现状 `remove()` 可硬删 = 危险点，必须消除或降为治理授权动作）。 | `06:77`「一旦写入就不可修改」；现状 `event.ts:514-523` |
| **J3 至少一次 + 幂等 + 因果** | 事件契约至少含 `seq / event_id / causation_id / correlation_id / fencing_token / schema_version / durable`；消费至少一次 + 幂等；可重放；背压；outbox。 | `STRATEGY.md §3（:50）`；现状缺 causation/correlation/ack/outbox（`schema/src/event.ts:29-40`） |
| **J4 单一权威层级（已定稿）** | 动工前已排定 `SessionV1` / `session.next` / Eureka 账本的权威顺序（**V1 维度分权威，见 §8.1**）；**否则双平面会把两本账变成四本账**。 | `STRATEGY.md §2-4（:37）`；V1 定稿 |
| **J5 同负载同消费面 A/B** | 核实验 = opencode 原型（基线）vs eureka prokaryon 最小核（处理），**同消费面、同负载、红先绿、独立基线、可复算**；**禁止用推断冒充实测**。 | `STRATEGY.md §4（:62）`；popper-sword 三硬约束 |
| **J6 B_render 不入核实验** | 核实验只证核侧四指标；**B_render 留给 R-U1+R-U2+R-U4（renderer）**。 | `STRATEGY.md §1/§4（:19,:63）` |
| **J7 不承诺 300ms 由核单独达成** | 核剥离**不是** 300ms 必然解药；p95 结构性 >300；250–300 需叠加 renderer **R-U1+R-U2+R-U4**。 | `STRATEGY.md §2/§8（:35,:98）` |
| **J8 F34 冻结期禁改消费面** | F34 冻结后，其 hang 判据/终止事实/证据集为**只读契约**；新核必须适配它，不得单方改它。解冻须 FC9 信号等价复验。 | `STRATEGY.md §1（:21）`；F34 现状见 `F34 spec.md:18-26,75` |
| **J9 产品面零 opencode 名词** | 保留 opencode 兼容接口（session/message/part schema、tool API/permission、Context Epoch、admit/promote、外部 API 签名），但产品面**不出现 opencode 名词**；改名映射 + 兼容测试。 | `STRATEGY.md §3（:52）` |
| **J10 实验装置纪律** | 一切测试经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；代码级时间墙；单案 MDLT ≤120s / 单轮 ≤5min（超需人类授权）；实测/推断分离；四值 `PASS/FAIL/BLOCKED/UNDECIDABLE`。 | `AGENTS.md §4.13 v46 / §4.16` |
| **J11 process-per-agent 不可行（`[推断]`）** | 100 会话目标必须 in-process；**禁止 process-per-agent**。**推导链**：per-process Private 实测 1312.0–2609.2MB（`R11_INPUT_PACKAGE.md:381`）⇒ 1.3–2.6GB/进程 ×100 ≈ **131–261GB**；R11 包给 128.1–254.8GB（`[推断]`）。 | `R11_INPUT_PACKAGE.md:50,381,383`（**推断，未做 100 进程实跑**） |

### 2.1 [V] 价值判断节点（双重闸门：GN-004 独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| **V1** | **权威层级（已定稿）** | P1 落账（不再裁） | **维度分权威**：技术事实（session/message/part）→ `session.next` / 事实源；治理决策/闭合/锚点 → Eukaryon（`.anchors` + 模块1 + 模块3）；`SessionV1` legacy → 只读兼容，不再裁决。见 §8.1 |
| **V2** | **契约变更 / 改名影响外部 API** | 契约冻结前（P7→P8） | 若触碰 `public/` 或 rename 影响外部 API 签名：走 s0601 + 人类批准 |
| **V3** | **四指标验收口径（基线先行、数据驱动）** | P1 设计准备 → P17 实跑后 | **先测 opencode 原型四指标零基线**（`A_main_kernel` / 100 会话吞吐与队列 / 每会话内存 / 崩溃隔离恢复），再据实测噪声与漂移**数据驱动**定相对阈值（落 `threshold_manifest.json`）；**禁止拍脑袋阈值、禁止推断当验收**；`[UNMEASURED]` 保持 |
| **V4** | **F34 解冻** | FC9 通过后 | 切换到新核消费面（不可逆） |
| **V5** | **renderer R-U1+R-U2+R-U4 范围确认** | P12 前 | renderer 多车道/提交预算/跨会话合拍的范围与代价 |
| **V6** | **交付前最终批准** | 全判据满足后 | 不可逆交付 |

## 三、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| **FC1** | 四锚 + `note.md` 齐备；X4 自检视图 SP-01..SP-09 逐条自查通过 | P0 | 文件存在 + 自检表 |
| **FC2** | GN-004 独立审查至少**无 HARD**（通过/警示放行）；有 HARD → 完整重审 | P0 | GN-004 结论 |
| **FC3** | 人类 `[V]`（V1/V3 已定稿 + V2/V4/V5/V6 按序）+ Homura 固定 `.eureka/.anchors/specs/eureka-prokaryon/` 指纹 | P0 | 批准记录 + 固定指纹 |
| **FC4** | **F34 冻结包**落盘：冻结对象（消费面/版本/证据集/禁改面） + 基线 commit/指纹 + 解冻判据 + **双签（主体见下）** | P2 | 冻结包 + 双签 |
| **FC5** | **权威层级表**定稿；四本账差异清单为空或逐条归因（无「未归因」） | P1 | 权威表 + 差异清单 |
| **FC6** | **opencode 原型四指标基线**可复算（`A_main_kernel`/100 会话吞吐与队列深度/每会话内存/崩溃隔离恢复） | P3,P17,P10 | 基线设计 + 基线实跑报告 + 复算命令 |
| **FC7** | **eureka prokaryon 最小核四指标**可复算（同消费面、同负载） | P4-P9,P10 | 实验报告 + 复算命令 |
| **FC8** | **四指标 A/B 判据达成**：`A_main_kernel` 与 100 会话吞吐/队列深度显著优于基线；内存/隔离不劣化 | P10 | A/B 对照表（红绿并排） |
| **FC9** | **F34 信号等价复验**：`last_activity`（核 SSE 主/桥备/DB 兜底）在新核上语义等价可得；fail-closed 保持 | P11 | 等价矩阵 + 两跑记录 |
| **FC10** | **opencode 兼容接口测试**全绿（session/message/part schema、tool API/permission、Context Epoch、admit/promote、外部 API 签名） | P8 | 契约测试套件 |
| **FC11** | **改名映射测试**：映射表全覆盖；产品面零 opencode 名词（可机判扫描） | P8 | 映射表 + 扫描结果 |
| **FC12** | **读模型只读可重建**：读模型不作权威；`seq/event_id` 端到端可对账（核→桥→IPC→renderer） | P5,P9,P12 | 对账表 + 重建记录 |
| **FC13** | **永久账单矩阵**落盘（本支线子集；引用 `wp5/bill_matrix.json`）；禁区清单在案 | P1 | 账单矩阵 |
| **FC14** | **R11 集成契约**：输入包消费点 + 输出（供 R11）契约明确 | P13 | 接口表 |
| **FC15** | **F34 收口**：按 R11 决策门口径（p50 目标 + p95 有界 + 长任务预算），**不得写成「核单独达成 300ms」** | P14 | 收口报告 + 决策门记录 |
| **FC16** | **双通道测试全绿**（通道 A 过饱和机械化 + 通道 B 提示词注入逐环机判）；红先证两跑记录齐 | P3-P14,P17 | 双通道证据树 |
| **FC17** | **禁区零违反**：归一 14 项（见 `checklist.md §十一`）——含 `opencode/` 未改、`public/` 未直改、无进程名杀、无跨支线清场、无重开已定稿 V1/V3、无未授权 >5min、无直跑绕过适配器 | 全 | 静态审计 + 命令审计 |
| **FC18** | **零基线实跑闭合**（P17）：四指标各有 ≥N 样本、窗口、统计与噪声底；`threshold_manifest.json` 由基线实测落盘且 `derived_from` 可回链；**任一步报错/超时/STALL ⇒ 当前不可判定，不许判绿** | P17 | `baseline_run/baseline_report.json` + `threshold_manifest.json` + `time_wall.json` |
| **FC19** | **回归无损**：核改造/接线后，既有 F34 消费面 + 兼容契约 + 读模型回归套件全绿（不得以新功能绿替代回归） | **P4,P5,P6（核改造自查）+ P8,P9,P10,P12（回归套件主承载）** | 回归套件结果 + 基线对比 |
| **FC20** | **工程目录拓扑登记（六项）**：§一 模块树、§二 所有权、§三 依赖 DAG、§四 分阶段启用、§五 模块级 AGENTS 生成时机、+ `模块i` 独立族例外说明；**MD5 对象 = `modules/模块13_Homura-s-gun锚点契约/**`**（须不变）；**P4 前闭合** | P16 | 拓扑登记记录（六项）+ 上述 MD5 对照 |

> **FC4 双签主体定义**：双签 = ①**F34 支线 owner**（冻结消费面责任人）②**F701 group lead**（或经人类授权的代表）；签署必须含主体名 + 时间 + 文件指纹；缺任一签 = FC4 未闭合。

> **判据粒度要求**：每条闭合判据至少映射一个工作包；每个工作包至少承载一条闭合判据（双向覆盖无漏无余）。**跨点判据（与 `checklist.md §一` 统一）= FC6/FC8/FC12/FC16/FC17/FC18/FC19**；FC20 单点 P16（P4 前门）。

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 主策略官指令（Q1–Q3 已裁决） | `.trae/specs/eureka-prokaryon/STRATEGY.md` | 稳定 | 缺失 → 阻断 |
| 2 | opencode 参考源码（**基线零改动**） | `opencode/packages/**`（`session/run-state.ts`、`processor.ts`、`prompt.ts`、`status.ts`、`message-v2.ts`；`core/src/event.ts`、`event/sql.ts`、`session/projector.ts`、`history.ts`、`context-epoch.ts`、`input.ts`、`database/sqlite.node.ts`；`tool/task.ts`） | 波动（上游演进） | 冻结 commit 指纹；漂移即重评 |
| 3 | F34 消费面与证据集 | `.trae/specs/f34-subagent-hang-guard/**`；`test_reports/f34/**` | 冻结期稳定 | 缺失 → 阻断（FC9 不可判） |
| 4 | R10/R10.1/R11 输入包 | `test_reports/f34/f02_report/**`；`.trae/specs/f34-subagent-hang-guard/ledger/**`；`test_reports/f34/r10_1/wp6/R11_INPUT_PACKAGE.md` | 稳定（已交付切片） | 缺失 → 阻断 |
| 5 | 消费面代码 | `cherry-studio-v1.9/src/renderer/src/pages/agents/**`、`src/main/services/agents/services/channels/**`；`modules/模块0_核适配层/u0_http_bridge.py`、`u0_capacity_params.py` | 波动 | 冻结指纹；漂移重评 |
| 6 | 理论锚 | `理论基础/…/CN/sections/03_definition.tex`、`05_prokaryon.tex`、`06_eukaryon.tex`（+ 勘误指向 `07`、`09`、`10`、`04_conditions.tex`） | 稳定 | 缺失 → 推断降级并登记 |
| 7 | 工程规则 | 根 `AGENTS.md`、`.opencode/rules/**`、`.eureka/rules/**` | 稳定 | 缺失 → 阻断 |
| 8 | 工程目录拓扑 | `.trae/specs/工程目录拓扑.md`（**隔壁主负责 agent / P16 owner**） | 稳定 | **写权不在本支线 → 只登记 P16，不直接改** |

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 四锚 + note | GN-004 / 人类 / Homura / 执行者 | FC1-FC3 | `.eureka/specs/eureka-prokaryon/` |
| 2 | F34 冻结包 | F34 支线 / 新核执行者 | FC4 | `.eureka/specs/eureka-prokaryon/` 附件 + F34 锚点引用 |
| 3 | 权威层级表 + 永久账单 | 全体支线 / R11 | FC5,FC13 | 本 spec §八 + `checklist.md §十` |
| 4 | 四指标实验报告（A/B） | 人类 / R11 / GN-004 | FC6-FC8 | `test_reports/f34/prokaryon/**` |
| 5 | 兼容接口测试 + 改名映射 | 产品面 / 下游模块 | FC10,FC11 | 契约测试套件 + 映射表 |
| 6 | 读模型对账 + 接线契约 | 模块0 / renderer | FC12 | 对账表 + 接口表 |
| 7 | R11 集成契约 | R11 | FC14 | `topology.md §九` |
| 8 | F34 收口报告 | F34 | FC15 | F34 锚点追加 |
| 9 | 工程目录拓扑登记（`模块i` 独立族） | **隔壁主负责 agent（P16 owner）** / 人类 | FC20 | P16 登记记录 |
| 10 | 零基线实跑报告 + `threshold_manifest.json` | P10 / R11 / 人类 | FC6/FC18 | `test_reports/f34/prokaryon/baseline_run/**` |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| **F34（subagent-hang-guard）** | hang 判据 `last_activity`、终止事实、证据集、`hangWindow` | 冻结包、信号等价复验、收口输入 | 消费面契约（只读） | **严格**（冻结期禁改） |
| **R11（renderer 结构性修复）** | `R11_INPUT_PACKAGE`、`R-U1/R-U2/R-U4` 候选定义、决策门 | 核侧四指标结果、接线契约 | 渲染消费面 | **接口 + 协同** |
| **模块0 核适配层（U0 桥）** | 桥端点/容量/背压参数 | 新核事件契约、`seq/event_id` 出参要求 | `u0_http_bridge.py` 接线点 | **接口**（写面隔离：桥不改，只提契约） |
| **renderer（cherry 主进程/渲染层）** | `SessionStreamBus`/`sessionStreamIpc`/`ClusterTreeTrigger` | 读模型契约、IPC 去重/seq | IPC 通道 | **接口**（后续 **R-U1+R-U2+R-U4**） |
| **Eureka 治理层（模块1/模块3 + `.anchors`）** | ledger 落点、投影引擎、契约校验 | 事件流接入契约 | `.anchors` / `events.jsonl` / `submission_events.jsonl` | **接口 + 权威层级** |
| **opencode 参考基线** | 源码（只读蓝本/兼容参照） | 无（**不写**） | 无 | **只读边界**（§4.2 零改动） |
| **P16 owner（隔壁主负责 agent）** | 拓扑登记结果（P16） | 登记请求（`模块i` 独立族 + AGENTS 时机） | `.trae/specs/工程目录拓扑.md` | **接口（写权对方）** |

## 七、架构基线：双原核四平面

> 来源 `STRATEGY.md §3（:41-52）`；理论锚 `06:77`、`06:44`、`02:80-84`、`08:98`。**四平面是工程推论，不是论文四层。**

| 面 | 职责 | 不做什么 |
|---|---|---|
| **执行面（Prokaryon / 技术核）** | session-affine；调模型→用工具→结果回注；发事实；租约内执行（lease/fencing） | 不写裁决、不写终态、不做闭合 |
| **真相热面** | append-only 单写日志；per-session `seq`；`event_id` 去重；fencing；ack；outbox | 不做重对账/闭合/GN-004 |
| **真相冷面（Eukaryon 对账/裁决）** | 异步消费日志：对账/闭合/锚点/GN-004/K2C/审计；可并行、可重放 | 不阻塞执行路径 |
| **读模型** | message/tree/archive/search/blackbox/renderer；只读、可重建 | 不作为权威 |

**新核落点（OF-2 定稿 / H-1 人类裁决）**：**`modules/模块i_EurekaProkaryon/`**。`i` = **虚数 i**，表示**独立族 / 正交轴**；**不是顺延 16、不是占位符**。既有 `modules/模块13_Homura-s-gun锚点契约/`（f37）**不动**。**不碰 `opencode/` 基线**；`opencode/` 仅作只读蓝本/兼容参照。工程目录拓扑登记 = **P16**（**owner = 隔壁主负责 agent**；P4 前闭合；写权不在本支线时只登记、不直接改）。

**接口边界**：新核对外仅经 ①opencode 兼容接口（session/message/part schema、tool API/permission、Context Epoch、admit/promote、外部 API 签名）+ ②新事件契约字段（J3）；治理面经 Eukaryon 接口（`.anchors` + 模块1 + 模块3）；读模型只读。

**契约字段（J3）**：`seq / event_id / causation_id / correlation_id / fencing_token / schema_version / durable`；至少一次 + 幂等消费；可重放；背压；outbox；effect token；lease/fencing；读己之写（`as_of_seq`）。

**现状差距（代码事实）**：
- 有：append-only 插入（`core/src/event.ts:337`；表定义 `event/sql.ts:10-24`）、per-aggregate `seq`（`event.ts:294-302`）、`event_id`（`schema/src/event.ts:9-13`）、重放（`event.ts:441-512`）、事件↔投影同事务（`event.ts:236-352`）。
- 缺/弱：`causation_id`/`correlation_id`（`schema/src/event.ts:29-40`）、`ack`、`outbox`；fencing 仅 `owner_id` 且冲突**静默跳过**（`event.ts:291-293`）；`remove()` 可硬删（`event.ts:514-523`）；SQLite 单许可信号量串行事务（`sqlite.node.ts:115-124`）。
- 双执行路径并存：V1 `prompt.ts`/`processor.ts`（`prompt.ts:1090-1356`）vs V2 `execution/local.ts`、`run-coordinator.ts`（`run-coordinator.ts:67-101`）⇒ **双原核必须先收敛为单一执行契约**。

## 八、权威层级（V1 定稿）与未决项

### 8.1 权威层级（V1 定稿：维度分权威，无单一总权威）

| 维度 | 权威 | 载体 | 依据 |
|---|---|---|---|
| **技术事实（session/message/part）** | **`session.next` / 事实源**（durable 事件日志 + 派生投影） | 核事件日志；`session/message/part` 为其投影 | V1 定稿；`06:77`（不可变事件 + 派生投影） |
| **治理决策 / 闭合 / 锚点** | **Eukaryon**（`.anchors` + 模块1 + 模块3） | `.eureka/.anchors/*.json`（Homura 单写）；`模块1/data/events.jsonl`；`模块3/data/submission_events.jsonl` | V1 定稿；`u1_governance_ledger.py:9`；`AGENTS.md:259` |
| **`SessionV1` legacy** | **只读兼容，不再裁决** | 兼容层（输入/迁移/回放） | V1 定稿；`schema/AGENTS.md:15`（V1 名义=兼容/持久/迁移） |
| **读模型** | **派生投影，非权威** | renderer `terminalFacts`/`subagentStateRegistry`/`clusterTerminalFactsStore`、B7 读模型 | `STRATEGY.md §3（:48）` |

> **定稿修正（覆盖原候选 A）**：原 §8.1 曾把 `session.next` 降为「实验读模型/不进权威链」、把 `SessionV1` 作「核执行真相」；**V1 裁决已改为**「技术事实 → `session.next`/事实源；`SessionV1` → 只读兼容」。旧观察（`session.next` experimental/unshipped、桥消费 legacy `/event` 拿不到 prompt 事件）保留为**风险登记**，不再作权威判据。
> **OF-1 随之消解**：`STRATEGY.md §9（:125）` 的 `Eureka .anchors/U1/U3` = **治理面**（模块1/模块3 + `.anchors`），非 R11 候选。

### 8.2 未决项（四项裁决定稿）

| # | 项 | 定稿结论 | 状态 |
|---|---|---|---|
| **OF-1** | `STRATEGY.md §9（:125）` 的 `Eureka .anchors/U1/U3` 指称 | = **治理面**（模块1/模块3 + `.anchors`），非 R11 候选；随 V1 消解 | **已闭合** |
| **OF-2** | 新核代码落点 | = **`modules/模块i_EurekaProkaryon`**（`i` = 虚数 i / 独立族；非顺延 16、非占位符）；既有模块13 不动；**不碰 `opencode/` 基线**；`public/` 仍只读 | **已定稿** |
| **OF-3** | renderer 候选命名 | 统一 **`R-U1` / `R-U2` / `R-U4`**（R11 候选前缀 `R-`），**不是**模块1/2/4 | **已定稿** |
| **OF-4** | 模块 U4（契约校验）≠ R11 候选 R-U4（跨会话合拍） | 文中一律写全称，禁止裸写「U4」 | **已定稿** |

### 8.3 永久账单（永久税，须长期承担）

> 完整矩阵 = R11 `wp5/bill_matrix.json`（17 候选 × 九维）。本支线**必须承担/继承**的税：

| 税项 | 形态 | 缓解/边界 |
|---|---|---|
| **多本账（两本→四本）** | `SessionV1` + `session.next` + U1 + 提交账 + `.anchors` | J4：先定权威层级；§8.1 维度分权威 |
| **`session.next` 事实源接线** | 上游标注 experimental/unshipped，且现网桥消费 legacy `/event`（拿不到 `session.next.prompt.*`）；V1 仍定其为技术事实权威 | **风险登记**：P9 必须补事实源接线（桥消费 `session.next` 或等价事实源），否则 FC12 对账不成立；**不得**以 experimental 为由降级 |
| **改名不可逆面** | `session.next.*` 已固化到生成客户端（`client/src/generated/types.ts:690-1148`） | 改名映射 + 兼容测试；外部 API 兼容 |
| **ack/outbox 新增协议**（若采用） | 跨 IPC ack + 有界丢弃 + 超时降级 | 先只做 **R-U15** 观测 + **R-U8** 单上游去重（R11 建议） |
| **桥单上游 + 扇出**（若采用） | sink 状态机 + 背压 + 重连；桥单点故障波及全部 | 单写者不变；blast radius 登记 |
| **SQLite 单写者串行** | 事务单许可信号量 | 多原核并发写需分区/换存储（重写项） |
| **因果/ack 缺失** | 跨原核追踪需新建 | J3 |
| **fencing 弱** | owner_id 静默跳过 | 改显式 lease/fencing token + 失败可见 |
| **renderer 三处同语义派发** | `terminal-record` / `cluster-terminal` / `useClusterTreeActions` 双发 | 统一为单一权威 + 幂等去重 |
| **子树活动 1.5s 轮询** | renderer 放大器 | 降级为事件驱动（**R-U1** 域） |

### 8.4 禁区（红线；归一清单 **14 项**，与 `checklist.md §十一` 逐项一致）

1. ❌ 修改 `opencode/` 参考基线（§4.2 零改动）——新核落 **`modules/模块i_EurekaProkaryon/`**（OF-2 定稿），**不是** `opencode/` 内。
2. ❌ 直接编辑 `public/`（走 s0601）。
3. ❌ 写 `.eureka/**` 白名单外路径（§4.1.1）。
4. ❌ 把 **B_render** 写进核实验；把 170ms 写成「B_render 总量」（真实 B_render p50=231.4，170.4 是 `store→commit` 段）。
5. ❌ 承诺「核单独达成 300ms」。
6. ❌ `process-per-agent`。
7. ❌ 以**推断**冒充**实测**（`[UNMEASURED]` 必须显式标）。
8. ❌ 按进程名杀进程 / 按进程名全局终止（只许按自身 PID 树或其端口 owner）。
9. ❌ 未授权 >5min 测试。
10. ❌ 绕过 F40 唯一入口适配器。
11. ❌ 让执行面写裁决/终态/闭合。
12. ❌ 以 `SessionV1` 作新裁决权威 / 以读模型作权威（违反 V1 定稿）。
13. ❌ 未协同的跨支线清场 / 跨支线共享写面单方写（F34 ledger、R11 输入包）。
14. ❌ 重开已定稿 V1/V3 或 OF-1/OF-2（只可按 §十三 回退/重开条件登记，不得静默改写）；❌ **自行裁定 V2/V4/V5/V6**（[V] 节点须双闸门，见 §2.1；14 项为禁区归一集，不表示 V2/V4/V5/V6 可绕过）。

### 8.5 写权与 s0401 分类（S-11）

| 路径 | 写者 | s0401 分类 | 本支线本轮 |
|---|---|---|---|
| `.eureka/specs/eureka-prokaryon/**` | F701 group lead（规划） | **ALLOWED（轻量：路径命中 + 格式）** | 已写（四锚 + note） |
| `.trae/specs/工程目录拓扑.md` | **隔壁主负责 agent（P16 owner）** | **ASK_USER**（核心资产） | **只登记 P16，不直接改** |
| `modules/模块i_EurekaProkaryon/**` | F701 执行者 | **ALLOWED（轻量；P4 起）** | 本轮不写 |
| `test_reports/f34/prokaryon/**` | F701 执行者（证据域） | ALLOWED | 本轮不写 |
| `public/**` | f29 / 契约流程 | **BLOCKED 直写**（s0601 + 人类） | 不写 |
| `.eureka/.anchors/**` | **Homura 单写** | **BLOCKED** | 不写 |
| `opencode/**` | 无（参考基线） | **BLOCKED** | 不写 |

> **s0401 纪律**：人类口头/对话授权不替代闸门；白名单内轻量 `ALLOWED`，白名单外 `ASK_USER`/`BLOCKED`，不得升格或绕过。

## 九、非目标（本轮不做）

- 本轮**不做实现**（本文件为规划产物）。
- 不做 B_render 核实验；不做 >1000 会话；不做 Canvas/GPU（>500 后）。
- 不做 process-per-agent。
- 不把「核剥离」当 300ms 必然解药。
- 不重开旧裁决 D3/U5/U6/U8/D4（视为被新架构消解；确需重开按 X4 重开条件登记）。

## 十、风险与降级

| 风险 | 缓解 |
|---|---|
| 四指标**零基线**（100 会话吞吐/队列深度全 `[UNMEASURED]`） | **P1 设计 + P17 实跑**（opencode 原型）；基线不可得/报错/超时则 FC6/FC18 判 `当前不可判定`，不得判绿 |
| `B_render=170ms` 口径混用传播 | 全仓口径校正：B_render p50=231.4；170.4=`store→commit`；落 `checklist.md` |
| 四本账蔓延 | J4 + §8.1；差异清单 FC5 逐条归因 |
| F34 未闭合（CP-f34-2/CP-f34-final/T3-5 未闭合或不可判定） | 冻结**当前可用消费面**而非「等 F34 全闭合」；解冻以 FC9 为准 |
| 改名高成本不可逆 | P8 先映射表 + 兼容测试；外部 API 走 s0601 |
| 双执行路径收敛引发回归 | 收敛为单一执行契约前先做契约测试（FC10） |
| 资源（dev 2.6GB / 核 1GB / subagent 0.9GB） | §4.15/§4.16 资源门；offset 领用；单实例串行启动 |
| GN-004 不可用 | 按 `rules-0 §四-8` 降级（L2 通知 + 人工 checklist + 留痕），不得伪装 |

## 十一、独立审查记录

- **T1（2026-11-10）**：GN-004 审查器 `ses_e3c9a0ab2ffeSr27wbdbUA4Xz3` → **阻断**（5 HARD + 14 SOFT；不可提呈）。摘要 = `.trae/specs/eureka-prokaryon/GN004_T1_SUMMARY.md`。
- **修正（v3）**：H-1..H-5 + S-1..S-14 已修（详见 `note.md §4.2`）。
- **R2（2026-11-10）**：**警示放行**（无 HARD；13 SOFT；可提呈）；H-1..H-5 关闭，PR-03/PR-06 双绿（红先证两跑）。摘要 = `.trae/specs/eureka-prokaryon/GN004_T1_R2_SUMMARY.md`。
- **V1/V3 半闸门（S-12，人类裁决）**：**追认 R2 为 V1/V3 半闸门**（接受「先裁后审」；第一轮 T1 阻断是为 spec 修复，**不否定 V1/V3**；**不重走 [V]**）。

## 十二、交接状态（三段，强制）

- **(1) 工程过程**：读 STRATEGY → 加载 X4/popper/G0 → 4 路只读研究 → 落四锚 + note → 四项裁决定稿 → **T1 阻断 → v3 修 H-1..H-5** → **R2 警示放行 → v4 修 S-1..S-14 + 三项人类裁决**。
- **(2) 交接状态**：F701 规划期收口中 · 三值 = **未闭合**（四锚 v4 已落；待 GN-004 终审 + Homura 固定；V1/V3 半闸门已由人类追认，不重走 [V]）。
- **(3) 最终结果**：见 `note.md §三`；未闭合项见 `note.md §二`；接续入口 = 提交 GN-004 **终审全量重审**。

## 十三、失败回退点

| 触发 | 回退到 |
|---|---|
| 四指标实验基线不可得 | 判 `当前不可判定`，不得判绿；回 P3/P17 重建观测面 |
| 最小核 A/B 不达标（`A_main_kernel`/吞吐未显著优于基线） | 回 P4 重开架构（`STRATEGY.md §4（:65）`），不得局部补丁 |
| P16 工程目录拓扑登记失败/写权不在本支线 | P4 前不得开工；登记 `阻塞` 并上报人类（不得自行改拓扑） |
| P17 基线实跑报错/超时/STALL | FC6/FC18 = `当前不可判定`；不得判绿、不得以推断补 |
| F34 信号不等价 | 不解冻；回 P4/P5/P9 修信号链 |
| 权威层级落账与 V1 定稿冲突 | 停 P1，按 §8.1 定稿校正；**不得重开 V1** |
| 写门阻塞（`.eureka/specs/**` 被拒） | 落 `.trae/specs/eureka-prokaryon/` 开发侧草案回退，并按闸门包升级；**不得绕过** |

## 十四、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC1-FC3（规划） | `.eureka/specs/eureka-prokaryon/` | `note.md` / GN-004 记录 |
| FC4/FC9/FC15（F34） | `.trae/specs/f34-subagent-hang-guard/`（追加） | 本 spec 附件 |
| FC6-FC8/FC18（实验/基线） | `test_reports/f34/prokaryon/{baseline_design,baseline_run,ab}/**` | `note.md` / `tasks.md §四` |
| FC10-FC12/FC19（兼容/读模型/回归） | 契约测试套件 + 对账表 + 回归结果 | 本 spec §六 |
| FC13（账单） | `checklist.md §十` | `note.md` |
| FC14（R11） | `topology.md §九` | R11 输入包追加 |
| FC20（拓扑登记） | `.trae/specs/工程目录拓扑.md`（owner 写） | `note.md` + P16 工作包 |

## 十五、变更区（append-only）

> v1（2026-11-10）：初版。四锚草案落 `.eureka/specs/eureka-prokaryon/`；研究 4 路（`ses_e3cafa8cfffeFWo2sjZkUY4S0b` / `ses_e3caf997affe3vTBgApFcRRiBh` / `ses_e3caf888affeph962KpLxmcuQM` / `ses_e3caf7b6affeopJeHOV5Gm4vXt`）。后续一律追加，不覆写。
> v2（2026-11-10）：**四项裁决定稿**——①支线编号 **F701**；②V1 权威层级 = **维度分权威**（技术事实→`session.next`/事实源；治理→Eukaryon；`SessionV1`→只读兼容），替换原候选 A；③OF-2 核落点 = **`modules/模块13_Eureka原核`**（v3 已改为 `模块i_EurekaProkaryon`）；④V3 = **基线先行、数据驱动**（先测零基线再定相对阈值，禁拍脑袋/禁推断）。同步 rename：renderer 候选 **R-U1/R-U2/R-U4**。`B_render` 排除、`170.4=store→commit` 不变。
> v3（2026-11-10，T1 阻断修正）：**H-1** 落点统一 `modules/模块i_EurekaProkaryon`（`i`=虚数 i / 独立族；既有模块13 不动）+ 新增 P16 工程目录拓扑登记（P4 前闭合）；**H-2** 拆出 P17 零基线实跑点（装置/offset/时间墙/证据）+ FC18；P1 改为只做门槛设计与阈值定义准备；**H-3** MIS 独立重算（MIS-1={P1,P16}、MIS-2={P2,P3,P4,P5,P7}，宽 5）；**H-4** 两项内存数移入推断区 + J11 标 `[推断]` + 推导链；**H-5** 以 spec §十五 / topology §十四 为等价变更留痕面（checklist §六 登记）；SOFT S-1..S-14 全修。`B_render` 排除、`170.4=store→commit`、`0.9GB=进程脚印`、`[UNMEASURED]` 保持。
> v4（2026-11-10，R2 警示放行收尾）：**S-1** FC19 载体收敛（P4/P5/P6 自查 + P8/P9/P10/P12 主承载）；**S-2** 禁区补「不得自行裁定 V2/V4/V5/V6」；**S-6** `VB-0..VB-17`；**S-8** FC20 六项 + MD5 对象 `modules/模块13_Homura-s-gun锚点契约/**`；**S-11** 降级声明更新；**S-3** SP-01..09 重跑通过；**S-4** `.anchors/U1/U3` → `STRATEGY.md §9（:125）`；**S-5** 跨点集统一；**S-7** P17 粒度；**S-9** G-C/E/F/I 准入；**S-10** P15=P15a+P15b；**S-14** 复审确认。人类裁决：**R2=V1/V3 半闸门**、**P16 owner=隔壁主负责 agent**、**H-5 等价留痕面接受**。
