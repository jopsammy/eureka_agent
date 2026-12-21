# F701（eureka-prokaryon） · 执行面（tasks.md）

> **锚位**：四锚之「执行面」（定形=`spec.md` / 结构=`topology.md` / 执行=本文件 / 证据=`checklist.md`）。
> **定位**：批次 / [P] 组 / 三值状态 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批。读者 = 执行者、主线程。
> **生命周期**：**滚动**；新工作走**追加批**（append-only），不污染既有闭合。

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- **禁止**把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。
- 本轮（规划期）**只执行 P0**（四锚+note 锻造）；P1-P17 = 执行期批次，全部 `未开始`。
- **四项裁决定稿（v2）**：支线 **F701**；V1 维度分权威；OF-2 落点 **`modules/模块i_EurekaProkaryon/`**（v3 按 H-1 裁决：`i` = 虚数 i / 独立族，非顺延 16、非占位符）；V3 **基线先行、数据驱动**。
- **T1 阻断修正（v3）**：新增 **P16**（工程目录拓扑登记，P4 前闭合）与 **P17**（零基线实跑）；P1 = 门槛设计 + 阈值定义准备（**不跑 live**）；MIS 独立重算。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **波次 0（规划）** | `[P-0]` | P0 | 无产品装置；只写 `.eureka/specs/eureka-prokaryon/` |
| **波次 1（权威+冻结+设计+拓扑登记）** | `[P-1]` | P1, P2, P3, P16 | 无产品装置；P3 只设计不跑 live；P16 写权不在本支线（只登记） |
| **波次 2（最小核构筑）** | `[P-2]` | P4, P5, P7 | 核；目录级隔离；P4 需 P16 先闭合；P7 不写 public/ |
| **波次 3（接线/冷面/兼容）** | `[P-3]` | P6, P8, P9 | 核；P6 依赖 P5，P8 依赖 P7，P9 依赖 P5/P7 |
| **波次 4（零基线实跑）** | `[P-4]` | P17 | **dev 实例 + 核 + 桥 独占令牌**；代码级时间墙 |
| **波次 5（四指标 A/B）** | `[P-5]` | P10 | 同 P17 装置；**P17 后** |
| **波次 6（F34 等价）** | `[P-6]` | P11 | dev 实例；解冻前置 |
| **波次 7（解冻后）** | `[P-7]` | P12 → P13 → P14 | dev 实例；严格串行 |
| **持续** | `[P-x]` | P15（= P15a + P15b） | 只读审计 + 独立复核 |

**分配核对**：`P0..P17 = 18 点` = `topology.md §一` 总点数 18 ✓。
**P16 前置门**：P16 必须在 **P4 前闭合**；写权不在本支线时只登记工作包，不直接改 `工程目录拓扑.md`。

## 二、工作包任务清单（逐点勾选）

### 波次 0（规划）· `[P-0]`

- [x] **`P0`**：四锚 + note 锻造　依赖 `STRATEGY`　判据 `FC1-FC3`　回退：`.trae/specs/eureka-prokaryon/` 草案

### 波次 1 · `[P-1]`

- [ ] **`P1`**：权威层级表（V1 定稿落账）+ 永久账单 + **阈值定义准备（设计；不跑 live）**　依赖 `P0`　判据 `FC5/FC13`　回退：§8.1 V1 定稿
- [ ] **`P2`**：F34 冻结包　依赖 `P0`　判据 `FC4`　回退：未冻结可自由改
- [ ] **`P3`**：实验场基线设计（四指标观测面，**不跑 live**）　依赖 `P0`　判据 `FC6`（设计侧）　回退：标 `当前不可判定`
- [ ] **`P16`**：工程目录拓扑登记（六项；**owner = 隔壁主负责 agent**；`模块i` 独立族 + AGENTS 生成时机）　依赖 `P0`　判据 `FC20`　回退：登记 `阻塞` 上报人类（写权不在本支线）

### 波次 2 · `[P-2]`

- [ ] **`P4`**：执行面最小核（单一执行契约 + stop/abort）@ `modules/模块i_EurekaProkaryon/session/`　依赖 `P1,P16`　判据 `FC7/FC19`　回退：上一已知有效契约
- [ ] **`P5`**：真相热面（append-only/seq/去重/fencing/ack/outbox）@ `modules/模块i_EurekaProkaryon/event/`　依赖 `P1`　判据 `FC7/FC12/FC19`　回退：日志骨架
- [ ] **`P7`**：契约面提案（7 字段 + 保留 opencode 契约）　依赖 `P1`　判据 `FC7/FC10`　回退：提案草案

### 波次 3 · `[P-3]`

- [ ] **`P6`**：真相冷面（异步对账/闭合/审计，不阻塞）@ `modules/模块i_EurekaProkaryon/reconcile/`　依赖 `P5`　判据 `FC7/FC19`　回退：仅热面
- [ ] **`P8`**：兼容接口 + 改名映射 + 兼容测试 @ `modules/模块i_EurekaProkaryon/compat/`　依赖 `P7`　判据 `FC7/FC10/FC11/FC19`　回退：映射表草案
- [ ] **`P9`**：读模型 + 端到端接线（seq/event_id 对账）@ `modules/模块i_EurekaProkaryon/readmodel/` + `test_reports/f34/prokaryon/wiring_proposal/`　依赖 `P5/P7`　判据 `FC12/FC19`　回退：读模型只读

### 波次 4 · `[P-4]`（零基线实跑）

- [ ] **`P17`**：opencode 原型四指标零基线实跑（`A_main_kernel`/100 吞吐/内存/崩溃）@ `test_reports/f34/prokaryon/baseline_run/`（装置/offset/代码级时间墙见 `topology §八 P17`）　依赖 `P3,P1`　判据 `FC6/FC18/FC16`　回退：报错/超时→`当前不可判定`

### 波次 5 · `[P-5]`

- [ ] **`P10`**：四指标 A/B 实验（同负载/同消费面/红先绿/独立基线）　依赖 `P3,P4,P5,P6,P7,P8,P9,P17`　判据 `FC6-FC8/FC16/FC19`　回退：回 P4 重开架构

### 波次 6 · `[P-6]`

- [ ] **`P11`**：F34 信号等价复验（解冻前置）　依赖 `P10,P2`　判据 `FC9`　回退：不解冻

### 波次 7 · `[P-7]`

- [ ] **`P12`**：renderer **R-U1+R-U2+R-U4**　依赖 `P11`　判据 `FC12/FC16/FC19`　回退：回 P11
- [ ] **`P13`**：R11 集成　依赖 `P12`　判据 `FC14`　回退：回 P12
- [ ] **`P14`**：F34 收口　依赖 `P13`　判据 `FC15`　回退：回 P13

### 持续 · `[P-x]`

- [ ] **`P15`（= P15a 执行侧审计 + P15b GN-004 独立复核）**：禁区与纪律审计（14 项）　依赖 `P0`　判据 `FC17`　回退：登记未闭合

> 勾选至多表示**动作完成**；**闭合须证据**（见 `checklist.md`）。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据（可复算） |
|---|---|
| `[P-0]` | 仅 P0，单点 |
| `[P-1]` | P1/P2/P3/P16 写面：spec 区段 / F34 ledger 新文件 / baseline_design 新目录 / 工程目录拓扑（owner 写，本支线只登记）——两两不相交；均依赖 P0，彼此无严格边 → 通过 |
| `[P-2]` | P4/P5/P7 写面：`modules/模块i_EurekaProkaryon/session/` / `.../event/` / `contracts 提案`——两两不相交；均依赖 P1（P4 另依赖 P16，P16 在 `[P-1]`）→ 通过 |
| `[P-3]` | P6/P8/P9 写面：`modules/模块i_EurekaProkaryon/reconcile/` / `.../compat/` / `.../readmodel/` + `test_reports/f34/prokaryon/wiring_proposal/`——两两不相交；依赖分别 P5、P7、P5+P7（均在前序组）→ 通过 |
| `[P-4]`/`[P-5]`/`[P-6]`/`[P-7]` | 单点，装置独占，串行（P17 → P10 → P11 → P12→P13→P14） |

> **MIS 对齐**：`topology.md §五` 的独立集为 `MIS-1={P1,P16}`、`MIS-2={P2,P3,P4,P5,P7}`、`MIS-3={P6,P8,P9}`；本表 `[P-1]` 可含 P2/P3（无严格前驱、写面不相交），故批次宽 4、结构宽 5，二者不矛盾（批次可跨独立集，只要逐对无边）。
> 装置共享（P9/P17/P10/P11/P14 同 dev 实例）→ **不并行**，由 §六 调度（`topology.md §六`）。

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> `actual agent id` 未启动时保持「待回填（启动后填入真实拉起 ID）」；**禁止填状态描述**。主线程内联执行注明「主线程（非 subagent）」。**禁止编造 ID**。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| P0 | [P-0] | —（主线程内联） | 四锚 + note 锻造（group lead 组级产物） | `topology §八 P0` | 五件路径 | `note.md §三` | `.trae/specs/eureka-prokaryon/` | 主线程（非 subagent） | 进行中 |
| R-A | （研究） | general | F34/R10/R11 事实抽取（只读） | 只读研究 brief | A-G 结构化报告 | 本表 + note | 报告缺失即重派 | `ses_e3cafa8cfffeFWo2sjZkUY4S0b` | 已完成 |
| R-B | （研究） | general | opencode 核源码结构抽取（只读） | 只读研究 brief | 1-7 结构化报告 | 本表 + note | 报告缺失即重派 | `ses_e3caf997affe3vTBgApFcRRiBh` | 已完成 |
| R-C | （研究） | general | 消费面 + 权威层级抽取（只读） | 只读研究 brief | 1-5 结构化报告 | 本表 + note | 报告缺失即重派 | `ses_e3caf888affeph962KpLxmcuQM` | 已完成 |
| R-D | （研究） | general | 理论 Prokaryon/Eukaryon 抽取（只读） | 只读研究 brief | 1-5 结构化报告 | 本表 + note | 报告缺失即重派 | `ses_e3caf7b6affeopJeHOV5Gm4vXt` | 已完成 |
| P1 | [P-1] | general | 权威层级（V1 定稿落账）+ 永久账单 + **阈值定义准备（不跑 live）** | `topology §八 P1` | 权威表 + 账单 + threshold 模板 | `note.md §四` | §8.1 V1 定稿 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P2 | [P-1] | general | F34 冻结包 | `topology §八 P2` | 冻结包 | F34 ledger（跨支线协同） | 未冻结可自由改 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P3 | [P-1] | general | 实验场基线设计（不跑 live） | `topology §八 P3` | baseline_design | `note.md` | 标 `当前不可判定` | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P16 | [P-1] | general | 工程目录拓扑登记（六项；owner = 隔壁主负责 agent） | `topology §八 P16` | 拓扑登记记录 | `.trae/specs/工程目录拓扑.md`（owner 写） | 登记 `阻塞` 上报 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P4 | [P-2] | general | 执行面最小核（P16 前不得开工） | `topology §八 P4` | 单一执行契约 | `modules/模块i_EurekaProkaryon/session/` | 上一有效契约 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P5 | [P-2] | general | 真相热面 | `topology §八 P5` | 事件契约 | `modules/模块i_EurekaProkaryon/event/` | 日志骨架 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P7 | [P-2] | general | 契约面提案 | `topology §八 P7` | 契约提案 | `.eureka/specs/eureka-prokaryon/contracts/` | 提案草案 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P6 | [P-3] | general | 真相冷面 | `topology §八 P6` | 对账/闭合 | `modules/模块i_EurekaProkaryon/reconcile/` | 仅热面 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P8 | [P-3] | general | 兼容接口 + 改名 | `topology §八 P8` | 兼容套件 + 映射表 | `modules/模块i_EurekaProkaryon/compat/` | 映射表草案 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P9 | [P-3] | general | 读模型 + 接线 | `topology §八 P9` | 对账表 | `modules/模块i_EurekaProkaryon/readmodel/` + `wiring_proposal/` | 读模型只读 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P17 | [P-4] | general | 零基线实跑（opencode 原型四指标） | `topology §八 P17` | baseline_report + threshold_manifest | `test_reports/f34/prokaryon/baseline_run/**` | 报错→`当前不可判定` | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P10 | [P-5] | general | 四指标 A/B 实验 | `topology §八 P10` | A/B 报告 | `test_reports/f34/prokaryon/ab/**` | 回 P4 重开架构 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P11 | [P-6] | general | F34 信号等价复验 | `topology §八 P11` | 等价矩阵 | `test_reports/f34/prokaryon/f34_equiv/**` | 不解冻 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P12 | [P-7] | general | renderer R-U1+R-U2+R-U4 | `topology §八 P12` | renderer 修复 | renderer 归属路径 | 回 P11 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P13 | [P-7] | general | R11 集成（跨支线协同） | `topology §八 P13` | 集成契约 | R11 输入包 | 回 P12 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P14 | [P-7] | general | F34 收口（跨支线协同） | `topology §八 P14` | 收口报告 | F34 锚点 | 回 P13 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| P15a | [P-x] | —（主线程内联） | 禁区与纪律审计（14 项，执行侧） | `topology §八 P15` | 审计原始记录 | `audit/**` | 登记未闭合 | 主线程（非 subagent） | 未开始 |
| P15b | [P-x] | GN-004 | 独立复核审计结论 | `topology §八 P15` | 独立复核结论 | `audit/**` + GN-004 记录 | 判 `当前不可判定` | 待回填（启动后填入真实拉起 ID） | 未开始 |

> **无编造 ID**：4 个研究 task_id 为本轮真实返回；其余「待回填」。**链式登记**：如执行期 P4 再拉叶，由 P4 拉起方捕获叶 `task_id` 并逐字上交本表（见 `note.md §七`）。

## 五、任务依赖

- **外部**：`opencode/` 参考源码（只读、冻结指纹）；F34 消费面与证据集；`R11_INPUT_PACKAGE`。
- **内部严格链**：`P0 → {P1,P2,P3,P16}`；`P16 → P4`；`P1 → {P4,P5,P7}`；`P5 → {P6,P9}`；`P7 → P8`；`{P5,P7} → P9`；`{P3,P1} → P17`；`{P3,P4,P5,P6,P7,P8,P9,P17} → P10`；`{P10,P2} → P11`；`P11 → P12 → P13 → P14`。
- **门**：`[V]` V1（**已定稿**，P1 落账）/ V2（契约/改名）/ V3（**基线先行**）/ V4（F34 解冻）/ V5（`R-U1/R-U2/R-U4` 范围）/ V6（交付）。
- **零基线测量门（V3 定稿，拆两段）**：① **P1 = 门槛设计 + 阈值定义准备（不跑 live）**；② **P17 = 零基线实跑**（opencode 原型四指标；装置/offset/代码级时间墙/证据落点见 `topology §八 P17`）→ 实测落 `threshold_manifest.json`；未测到/报错/超时 = `[UNMEASURED]` / `当前不可判定`；**禁止拍脑袋阈值、禁止推断当验收**；P10 未拿到 P17 基线不得开跑处理臂。
- **P16 前置门**：工程目录拓扑登记须 **P4 前闭合**；写权不在本支线 → 只登记工作包，不直接改。
- **三段交接**：由 `spec.md §十二` + `note.md` 承载。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

> 统一纪律：**唯一入口 = `test_reports/_harness/test_entry_adapter.py`（F40）**；代码级时间墙（case ≤120s / whole ≤300s / step ≤30s / stall ≤30s / 单轮 ≤5min，超需人类授权）；四值 `PASS/FAIL/BLOCKED/UNDECIDABLE`；证据契约齐（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）。

### 6.1 核侧四指标（P10；B_render 排除）

> **验收口径（V3 定稿：基线先行、数据驱动）**：**P1 只做门槛设计 + 阈值定义准备（不跑 live）**；**P17 实跑 opencode 原型四指标零基线**，据实测噪声/漂移定相对阈值（落 `threshold_manifest.json`）；**禁止拍脑袋阈值、禁止推断当验收**；`[UNMEASURED]` 必须保持到实测发生；P17 报错/超时/STALL ⇒ `当前不可判定`，不许判绿。

| 指标 | 通道 A（过饱和机械化） | 通道 B（MDLT 提示词注入 → 端到端逐环机判） | 证据落点 |
|---|---|---|---|
| **A_main_kernel（stop 确证，核侧）** | 事件契约：`interrupt` → 执行面停止发事实 + 终态事实发一次；断言 `seq` 单调、无 post-terminal 执行事件 | 注入"长任务执行中触发 stop" → 机判：`interrupt` 请求时间 → 核终态事实（SSE `session.*`/terminal）时间差；断言无终端后 new step、无 busy 残留；**器械自检**：注入内容核侧可检索 + 目标 PID/端口 owner 一致 | `ab/a_main/**` |
| **100 会话吞吐 / 队列深度** | in-process N=10/50/100 合成事件流；断言吞吐（事件/s）、`SessionInput` pending 深度、`run-coordinator` 队列深度、背压触发阈值；每会话 seq 连续 | synthetic/replay 100 路会话（不先跑 live）；机判：`/healthz bridgeCounters` + `/event` 计数 + 主进程 `pendingCount(sessionId)` 与注入速率对账；队列深度采样可复算 | `ab/throughput/**` |
| **每会话内存** | 核 Private 增量 / N（扣除基线）；断言 100 in-process ≤ 上限、无泄漏单调增长 | 起 N 会话后读进程 Private/WS；机判：N=1/10/50/100 内存增量；**器械自检**：目标 PID 与端口 owner 一致 | `ab/memory/**` |
| **崩溃隔离 / 恢复** | 杀核 PID → 断言：受影响面（共享核=全部实例）显式失败关闭、无静默假就绪；恢复 = guardian 重启 + 重连尝试有界 | 机器注入崩溃（kill 本实例核 PID，**禁按名杀**）→ 机判：fail-closed 信号、`MAX_RECONNECT_ATTEMPTS` 有界、会话态可重建 or 显式失败；**器械自检**：PID/端口 owner 前后变化 | `ab/crash/**` |

**红线（本实验）**：
- **B_render 不入核实验**；不得引用 `store→commit 170.4` 作为核指标。
- **同负载 / 同消费面**：基线与处理两条臂用同一注入脚本、同一会话数、同一事件集。
- **独立基线**：基线 = opencode 原型（独立提交/指纹）；不得用处理臂自测代替。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑都成立方判「非恒真」。
- **禁止推断冒充实测**：`[UNMEASURED]` 显式标；未跑到 = `当前不可判定`。

### 6.2 F34 信号等价（P11）

| 项 | 通道 A | 通道 B | 证据 |
|---|---|---|---|
| `last_activity` 等价 | 核 SSE 主 / 桥备 / DB 兜底三源各注入增量 → 断言"有活动"判定一致 | 注入真实子会话活动/静默 → 机判 hang 窗口判定与 F34 基线一致 | `f34_equiv/**` |
| fail-closed | 核不可达 → 断言 `undecidable`、**不做终止决策** | 断核 → 机判不产生终止决策、显式不可判定 | 同上 |

### 6.3 兼容 / 改名 / 读模型（P8/P9）

| 项 | 通道 A | 通道 B | 证据 |
|---|---|---|---|
| 兼容接口 | schema 双通过/双拒绝 + 签名匹配 + tool permission | 提示词注入真实工具调用 → 权限裁决与基线一致 | `compat/**` |
| 改名 | 产品面 opencode 名词扫描 0 命中（机判） | 注入 UI/事件流 → 机判产品面词表 | `rename/**` |
| 读模型对账 | `seq/event_id` 核→桥→IPC→renderer 逐跳对账 | 注入多会话 → 机判环/库/UI 三方一致 | `readmodel/**` |

> **计划无法执行时**（无装置窗口 / 无 live 分配）→ 如实登记 `当前不可判定` + 理由，**禁止用静态断言冒充实测**。

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| 追加批 1 | F34 冻结包定稿（P2） | V1 已定稿（P1 落账） | 冻结包 + 双签 |
| 追加批 2 | 工程目录拓扑登记（P16） | P0 完成；**P4 前闭合**；**P16 owner = 隔壁主负责 agent** 写权 | 拓扑登记记录（既有模块13 不动） |
| 追加批 3 | 基线设计 + 零基线实跑（P3→P17） | V3 基线先行（P1 准备 + P17 实测后定阈值）+ 资源门 | baseline_design + baseline_report + threshold_manifest |
| 追加批 4 | 解冻（P11 通过后） | V4 人类批准 | 解冻记录 |
| 追加批 5 | renderer **R-U1+R-U2+R-U4**（P12） | V5 范围确认 | renderer 修复 + 双通道 |
| 追加批 6 | R11 集成 + F34 收口（P13/P14） | R11 决策门 + 跨支线协同 | 集成契约 + 收口报告 |

## 八、交接（三段，强制）

- **(1) 工程过程**：F701 波次 0 → 4 路只读研究 → group lead 直验 → 落四锚 + note → 四项裁决定稿 → **T1 阻断 → v3 修 H-1..H-5 + S-1..S-14（18 点，新增 P16/P17，MIS 重算，模块i 落点）**。
- **(2) 交接状态**：F701 · P0 收口中 · 三值 = **未闭合**（待 GN-004 完整重审 + Homura 固定；V1/V3 已定稿）；P1-P17 = `未开始`。
- **(3) 最终结果**：四锚+note v3 完成（T1 修正已落）；未闭合项见 `note.md §二`；接续入口 = GN-004 全量重审 → Homura 固定 → 波次 1（P1/P2/P3/P16）。
