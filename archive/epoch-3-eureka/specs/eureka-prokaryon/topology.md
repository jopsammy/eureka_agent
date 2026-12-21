# F701（eureka-prokaryon） · 结构面（topology.md）

> **锚位**：四锚之「结构面」（定形=`spec.md` / 结构=本文件 / 执行=`tasks.md` / 证据=`checklist.md`）。
> **定位**：工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 委派结构 / 调度 / 逐点 brief / 回退 / 证据落点。读者 = 调度者、独立审查方。
> **生命周期**：**滚动（高频变）**；变更走 append 区，不覆写已闭合结论。
> **拆点纪律**：点 = **最小可独立闭合交付单元**；从交付物反推；矩阵六列填满；矩阵→冲突图→独立集→调度 **必须可复算**。

## 〇、单元定位

`F701（eureka-prokaryon）` 是一个**规划—实验—构筑—接线**整体方案：先以 F34 最小消费面证明**核侧四指标**（`A_main_kernel` / 100 会话吞吐与队列深度 / 每会话内存 / 崩溃隔离恢复）不劣于并优于 opencode 原型，再全量构筑 clean-room 新核（fork + 重命名 + 双原核核心重构，落 **`modules/模块i_EurekaProkaryon/`**，`i` = 虚数 i / 独立族），最后解冻 F34、接 **R-U1+R-U2+R-U4**（R11 renderer 候选）、R11、F34 收口。它不是若干散件：**F34 冻结—实验—解冻**构成一条不可拆的证据链，核与 renderer 的账必须共用同一权威层级（V1 定稿：技术事实→`session.next`/事实源；治理→Eukaryon）。

## 一、工作图总览

- **根**：`F701 / eureka-prokaryon`（group lead = 中层语义层 / 主线程）
- **分支（闭包单元）**：G-A 架构/契约 / G-B 实验场·基准 / G-C 执行面 / G-D 真相面 / G-E 读模型·接线 / G-F 兼容·改名 / G-G F34 映射 / G-H renderer **R-U1+R-U2+R-U4**（后续） / G-I R11 集成
- **当前工作包层（单点工作包）**：**18 个**（P0–P17）
- **可选叶层**：各分支按需下钻（如 G-D 再拆热面/冷面叶）；不改变 18 的计数
- **新增（T1 修正）**：**P16** 工程目录拓扑登记（`模块i` 独立族；P4 前闭合）；**P17** 零基线实跑（opencode 原型四指标）

```mermaid
flowchart TD
  ROOT["F701 eureka-prokaryon"]
  P0["P0 四锚+note"]
  P1["P1 权威层级/账单"]
  P2["P2 F34 冻结包"]
  P3["P3 实验场基线设计"]
  P4["P4 执行面收敛"]
  P5["P5 真相热面"]
  P6["P6 真相冷面"]
  P7["P7 契约面"]
  P8["P8 兼容/改名"]
  P9["P9 读模型/接线"]
  P10["P10 四指标 A/B"]
  P11["P11 F34 信号等价"]
  P12["P12 renderer R-U1+R-U2+R-U4"]
  P13["P13 R11 集成"]
  P14["P14 F34 收口"]
  P15["P15 禁区审计"]
  P16["P16 工程目录拓扑登记"]
  P17["P17 零基线实跑"]

  ROOT --> P0 --> P1
  ROOT --> P2
  P0 --> P3
  P0 --> P16 --> P4
  P1 --> P4
  P1 --> P5
  P4 -.-> P5
  P5 -.-> P6
  P1 --> P7
  P7 --> P8
  P5 --> P9
  P7 -.-> P9
  P3 --> P17
  P1 --> P17
  P3 --> P10
  P4 --> P10
  P5 --> P10
  P6 --> P10
  P7 --> P10
  P8 --> P10
  P9 --> P10
  P17 --> P10
  P10 --> P11
  P2 --> P11
  P11 --> P12 --> P13 --> P14
  ROOT -.-> P15
```

**图例**：实线 = 严格依赖边；虚线 = 接口 / 协同边；装置调度边不入图（见 §六）。

**拟委派树清单**：

```
根 F701 eureka-prokaryon（group lead）
 ├─ G-A 架构/契约        → P7, P16          （写面：契约提案；工程目录拓扑登记〔P16 owner = 隔壁主负责 agent；本支线只登记〕）
 ├─ G-B 实验场·基准      → P3, P17, P10     （写面：test_reports/f34/prokaryon/baseline_design、baseline_run、ab）
 ├─ G-C 执行面           → P4               （写面：modules/模块i_EurekaProkaryon/session/）
 ├─ G-D 真相面           → P5, P6           （写面：modules/模块i_EurekaProkaryon/event/、reconcile/）
 ├─ G-E 读模型·接线      → P9               （写面：modules/模块i_EurekaProkaryon/readmodel/ + 接线提案）
 ├─ G-F 兼容·改名        → P8               （写面：modules/模块i_EurekaProkaryon/compat/ + 映射表）
 ├─ G-G F34 映射         → P2, P11, P14     （写面：F34 ledger 追加 + 等价/收口证据）
 ├─ G-H renderer R-U1+R-U2+R-U4 → P12       （**未建层**，P12 前；写面 renderer〔V5 确认归属〕）
 ├─ G-I R11 集成         → P13              （写面：R11 输入包追加 + 集成契约；跨支线协同）
 └─ 横切                 → P0, P1, P15      （group lead + 审计）
```

## 二、从交付物反推拆点

**第 1 步 列交付物**：

| 交付物 | 候选点 |
|---|---|
| 四锚 + note（`.eureka/specs/eureka-prokaryon/`） | P0 |
| 权威层级表 + 永久账单 + 未决项裁定包 | P1 |
| F34 冻结包（对象/基线/证据集/解冻判据/双签） | P2 |
| 实验场基线设计与装置 | P3 |
| 单一执行契约（执行面最小核） | P4 |
| 真相热面（append-only/seq/去重/fencing/ack/outbox） | P5 |
| 真相冷面（异步对账/闭合/审计） | P6 |
| 契约面（兼容字段提案） | P7 |
| 兼容接口 + 改名映射 + 兼容测试 | P8 |
| 读模型 + 端到端接线（seq/event_id 对账） | P9 |
| 四指标 A/B 实验报告 | P10 |
| F34 信号等价复验 | P11 |
| renderer R-U1+R-U2+R-U4 | P12 |
| R11 集成契约 | P13 |
| F34 收口报告 | P14 |
| 禁区与纪律审计报告 | P15 |
| 工程目录拓扑登记（`模块i` 独立族 + 模块级 AGENTS 生成时机） | P16 |
| 零基线实跑报告 + 阈值清单（opencode 原型四指标） | P17 |

**第 2 步 闭合检验**：每个候选点均能写出独立闭合判据（§三末列），无「写不出」项。**规划期本轮只执行 P0**（其余为执行期批次）。

**第 3 步 粒度双界（E1）**：`L_min = 可独立判定、可独立交付的最小语义单元`；`S = 单上下文可稳定完成量`。逐点判断：
- P4/P5/P6/P7/P8/P9 均为**单上下文可完成**的单一契约/单一平面修改（落在 [L_min, S]）。
- P10 为实验执行，拆为"基线跑 / 处理跑 / 对照归因"三叶（装置令牌串行），本身仍是单点。
- **P17 粒度**：单点单上下文可完成；**可选叶层** = **4 指标实跑叶**（`A_main_kernel` / 吞吐 / 内存 / 崩溃）+ **manifest 归因叶**（`threshold_manifest` 的 `derived_from`/统计），装置令牌串行；**不拆则明确为单上下文（推荐单点、叶层可选）**。
- P12/P13/P14 为闭包单元，可在子分支内再下钻，但不越过本点闭合判据。
- **无点超出 S**；若执行中发现某点超出（如 P5 热面+冷面耦合），按 §十三 重开：拆为叶。

**第 4 步 冲突面标注**：→ §三 六列矩阵。

**良构点五标准核对**：①每点有独立闭合判据（✓ §三）②产出可交付（✓ §二第1步）③写面单一或已声明（✓ OF-2 定稿 `modules/模块i_EurekaProkaryon/`，规划期不改代码）④上下文可隔离（✓ ①各点独立 brief §八）⑤粒度在界内（✓ 第3步）。

## 三、点级矩阵（六列）

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **P0** | `.eureka/specs/eureka-prokaryon/{spec,topology,tasks,checklist,note}.md` | 无 | STRATEGY | VB-0 | 可隔离 | 当五件齐备且 SP-01..SP-09 自检表逐条有结论，应可通过 GN-004 至少无 HARD，以便复算核对 |
| **P1** | 本 spec §八 / `checklist.md §十` / 裁定包（追加） | 无 | P0 | VB-1 | 可隔离 | 当权威表覆盖 4 行（技术事实→`session.next`/事实源；治理→Eukaryon；`SessionV1` legacy→只读兼容；读模型→非权威）+ 四本账差异逐条归因（无「未归因」）+ 永久账单子集落盘，应可被独立复算 |
| **P2** | `.trae/specs/f34-subagent-hang-guard/ledger/eureka_prokaryon_freeze.md`（新增，不覆写） | 无 | P0 | VB-2 | 可隔离 | 当冻结包含 冻结对象/基线 commit 指纹/证据集/禁改面/解冻判据/双签 六项，应可机器核对指纹一致 |
| **P3** | `test_reports/f34/prokaryon/baseline_design/**` + 设计追加 | dev 实例（设计期不跑） | P0 | VB-3 | 可隔离 | 当基线设计逐项给出观测面/基线来源/触发条件/复算命令，且四指标各有 `[UNMEASURED]` 标注，应可执行 |
| **P4** | `modules/模块i_EurekaProkaryon/session/*` | 核（执行期） | **P1,P16** | VB-4 | 可隔离 | 当单一执行契约（V1/V2 收敛）落地、stop/abort 语义有契约测试、回归无损（FC19），应可复算 |
| **P5** | `modules/模块i_EurekaProkaryon/event/*` | 核 | P1 | VB-5 | 可隔离 | 当 append-only 无硬删 + per-session seq + event_id 去重 + causation/correlation + fencing token + ack/outbox 各有契约断言 + 回归无损（FC19），应可复算 |
| **P6** | `modules/模块i_EurekaProkaryon/reconcile/*` | 核 | P5 | VB-6 | 可隔离 | 当冷面对账/闭合/锚点/GN-004/K2C 可并行可重放且**不阻塞执行路径**（阻塞断言为 0）+ 回归无损（FC19），应可复算 |
| **P7** | `.eureka/specs/eureka-prokaryon/contracts/**` + s0601 提案（**不写 public/**） | 无 | P1 | VB-7 | 可隔离 | 当契约提案覆盖 7 字段 + 保留的 opencode 契约清单，且 `public/` 零改动（MD5 不变），应可复算 |
| **P8** | `modules/模块i_EurekaProkaryon/compat/*` + 改名映射表 | 核 | P7 | VB-8 | 可隔离 | 当兼容测试全绿 + 产品面零 opencode 名词（可机判扫描 0 命中）+ 回归无损（FC19），应可复算 |
| **P9** | `modules/模块i_EurekaProkaryon/readmodel/*` + `test_reports/f34/prokaryon/wiring_proposal/**`（桥/renderer 只提契约） | dev 实例 | P5,P7 | VB-9 | 可隔离 | 当 `seq/event_id` 端到端可对账（核→桥→IPC→renderer）+ 读模型可重建且不作权威 + 回归无损（FC19），应可复算 |
| **P10** | `test_reports/f34/prokaryon/ab/**` | dev 实例 + 核 + 桥（**独占令牌**） | P3,P4,P5,P6,P7,P8,P9,**P17** | VB-10 | 可隔离 | 当四指标 A/B 同负载同消费面、红绿并排、红先证两跑齐、B_render 不在核实验内 + 回归无损（FC19），应可复算 |
| **P11** | `test_reports/f34/prokaryon/f34_equiv/**` + F34 ledger 追加 | dev 实例 | P10,P2 | VB-11 | 可隔离 | 当 `last_activity`（核 SSE 主/桥备/DB 兜底）语义等价矩阵全绿 + fail-closed 保持，应可复算 |
| **P12** | renderer（V5 确认归属，候选模块8/模块12） | dev 实例 | P11 | VB-12 | 可隔离 | 当 **R-U1+R-U2+R-U4** 各自判据满足、不改变核侧契约、回归无损（FC19），应可复算 |
| **P13** | `test_reports/f34/r10_1/wp6/R11_INPUT_PACKAGE.md`（追加）+ 集成契约 | dev 实例 | P12 | VB-13 | 可隔离 | 当 R11 输入消费点 + 输出契约明确且双向可追溯，应可复算 |
| **P14** | `.trae/specs/f34-subagent-hang-guard/`（追加收口） | dev 实例 | P13 | VB-14 | 可隔离 | 当 F34 收口按 R11 决策门口径（p50/p95/长任务预算）且不写「核单独 300ms」，应可复算 |
| **P15 = P15a（执行侧审计）+ P15b（GN-004 独立复核）** | `test_reports/f34/prokaryon/audit/**` | 无 | 全 | VB-15 | 可隔离 | 当禁区 **14 项**（归一清单）逐条审计为 0 违反 + 命令审计可复算 + P15b 独立复核结论在案，应可复算 |
| **P16** | `.trae/specs/工程目录拓扑.md` §一/§二/§三/§四/§五 + 模块级 AGENTS 生成时机 + `模块i` 独立族例外说明（**owner = 隔壁主负责 agent；本支线只登记，不直接改**） | 无 | P0 | VB-16 | 可隔离 | 当拓扑登记含**六项**（§一 模块树、§二 所有权、§三 依赖 DAG、§四 分阶段启用、§五 AGENTS 生成时机、`模块i` 独立族例外）且 **`modules/模块13_Homura-s-gun锚点契约/**` MD5 不变**，应可复算 |
| **P17** | `test_reports/f34/prokaryon/baseline_run/**` + `OFFSET_REGISTRY.md` 领用行 | dev 实例 + 核 + 桥（**独占令牌**）；`EUREKA_SPECTRUM_OFFSET` 领用；**代码级时间墙（case≤120s / whole≤300s / step≤30s / stall≤30s）**；证据落点 = `baseline_run/**` | P3,P1 | VB-17 | 可隔离 | 当四指标各 ≥N 样本、窗口/统计/噪声底齐、`threshold_manifest.json` 由实测落盘且 `derived_from` 回链；**任一步报错/超时/STALL ⇒ `当前不可判定`（不许判绿）**，应可复算 |

> **六列填满**：无「待定」。**OF-2 已定稿 = `modules/模块i_EurekaProkaryon/`**（`i` = 虚数 i / 独立族；禁落 `opencode/` 与 `public/`；既有模块13 不动）。
> **P16 写权边界**：`工程目录拓扑.md` 属 **隔壁主负责 agent（P16 owner）**，s0401 = `ASK_USER`；本支线**只登记工作包**，不直接改；写权不在本支线时登记 `阻塞` 并上报。

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 共享写面（同文件） | P4 ↔ P5（新核同仓不同目录） | **调度边**（目录级隔离） | 文件级隔离，禁同文件并行 |
| 共享写面（同文件） | P5 ↔ P6（真相面热/冷接线） | **接口边** | 先 P5 后 P6 |
| 共享写面（同目录，文件不相交） | P0 ↔ P1（同 specs 目录，文件不相交） | **调度边** | 文件级隔离 + 占位避让 |
| 严格依赖 | P7 → P8 | **串行边** | 阻断性门禁（先契约后改名） |
| 严格依赖 | P5 → P9 | **串行边** | P9 需 seq/event_id |
| 严格依赖 | P10 → P11 | **串行边** | 解冻前置 |
| 严格依赖 | P11 → P12 → P13 → P14 | **串行边** | 阶段门 |
| 非严格依赖 | P4 ↔ P7（执行契约用 schema） | **接口边 + 风险** | 契约先行；P7 未定则 P4 用临时内部契约（不得固化） |
| 共享装置 | P3 ↔ P10（同 dev 实例/核/桥） | **调度边** | **独占令牌 + 串行**；offset 领用 |
| 共享装置 | P9 ↔ P10 ↔ P11（同 dev 实例） | **调度边** | 令牌/错峰；单实例 |
| 共享写面（同 renderer 文件） | P9 ↔ P12 | **调度边** | P9 先，P12 后（V5 确认） |
| 无关系 | P1 ↔ P2；P2 ↔ P3；P6 ↔ P8；P16 ↔ P2/P3 | **并行边** | 进入独立集 |
| 严格依赖 | P0 → P16 → P4 | **串行边** | 拓扑登记须 P4 前闭合 |
| 严格依赖 | P3/P1 → P17 → P10 | **串行边** | 基线实跑先于 A/B |
| 共享写面（跨支线） | P2 ↔ P11 ↔ P14（F34 ledger/spec） | **调度边（协同）** | 先取令牌 + 跨支线协同锚点 |
| 共享写面（跨支线） | P13（R11 输入包） | **调度边（协同）** | R11 输入包写面登记 + 先协同后写 |

### 4.2 冲突图

```
P0 ──(严格)── P1
P0 ──(严格)── P2
P0 ──(严格)── P3
P0 ──(严格)── P16 ──(严格)── P4
P1 ──(严格)── P4,P5,P7
P7 ──(严格)── P8
P5 ──(严格)── P6,P9
{P3,P1} ──(严格)── P17 ──(严格)── P10
{P3,P4,P5,P6,P7,P8,P9,P17} ──(严格)── P10
P10 ──(严格)── P11
P2 ──(严格)── P11
P11 ──(严格)── P12 ──(严格)── P13 ──(严格)── P14
{P3,P9,P10,P11,P17} ══(装置·独占令牌·串行)══
P9 ══(同 renderer·先P9后P12)══ P12
P2 ══(F34 ledger·跨支线协同)══ P11,P14
```

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-1 = { P1, P16 }                     （2 点；P0 之后）
MIS-2 = { P2, P3, P4, P5, P7 }          （5 点；P1/P16 之后）
MIS-3 = { P6, P8, P9 }                  （3 点；P5/P7 之后）
MIS-4 = { P17 }                         （1 点；装置独占；P3/P1 之后）
MIS-5 = { P10 }                         （1 点；装置独占；P17 之后）
MIS-6 = { P11 } → { P12 } → { P13 } → { P14 }（串行阶段）
一直执行：{ P15 }（只读审计，不与其他点冲突）
```

**独立复算留痕（边清单 → 分组 → 组数）**：

1. **严格边清单**（取自 §四.2）：`P0→P1`、`P0→P2`、`P0→P3`、`P0→P16`、`P16→P4`、`P1→P4`、`P1→P5`、`P1→P7`、`P7→P8`、`P5→P6`、`P5→P9`、`{P3,P1}→P17`、`{P3,P4,P5,P6,P7,P8,P9,P17}→P10`、`P10→P11`、`P2→P11`、`P11→P12→P13→P14`。
2. **最长路径分层（拓扑序）**：`L0={P0}`；`L1={P1,P2,P3,P16}`；`L2={P4,P5,P7,P17}`；`L3={P6,P8,P9}`；`L4={P10}`；`L5={P11}`；`L6={P12}`；`L7={P13}`；`L8={P14}`；`P15` 持续。
3. **合并为独立集**（同层内两两无边；跨层按依赖推进）：`MIS-1={P1,P16}`；`MIS-2={P2,P3,P4,P5,P7}`；`MIS-3={P6,P8,P9}`；`MIS-4={P17}`；`MIS-5={P10}`；`MIS-6={P11}→{P12}→{P13}→{P14}`；`{P15}` 持续。
4. **组数** = **6 组串行阶段 + P15 持续**；**结构宽 = max(2,5,3,1,1) = 5**。
5. **着色说明（非唯一）**：P2/P3 无严格前驱（只依赖 P0），本可与 P1 同层；本表取与 GN-004 建议一致的分组（P2/P3 与 P4/P5/P7 同组），仍为合法独立集，宽度上限 5。

- **逐对复算（MIS-2，宽 5）**：
  - 写面：P2=F34 ledger 新文件；P3=`baseline_design/**`；P4=`modules/模块i_EurekaProkaryon/session/`；P5=`modules/模块i_EurekaProkaryon/event/`；P7=contracts 提案区。两两**不相交** ✓
  - 无内部严格依赖：P2/P3 只依赖 P0；P4/P5/P7 只依赖 P1（且 P4 依赖 P16，P16 已在前序集）——**P4/P5/P7 彼此无严格边** ✓
  - 装置：P2/P3/P7 无装置；P4/P5 同核但**目录级隔离**（调度边，可共存）；✓
- **B4 取最大核对**：结构宽 **5**，未人为缩宽（P2/P3 未被无依据地并入 MIS-1）。
- **宽度声明**：结构可并行宽 = **5**；实际宽度 = min(结构机会 5, 主线程注意力预算, 失效隔离（回滚波及面）, 资源护栏)。规划期实际宽 = 1（仅 P0）；执行期按资源动态。

## 六、调度设计（共享装置 / 共享写面）

| 共享面 / 装置 | 调度设计 |
|---|---|
| `.eureka/specs/eureka-prokaryon/` 同目录多文件 | 文件级隔离（P0/P1 各写各文件区段）；禁同文件并行 |
| `modules/模块i_EurekaProkaryon/` 同仓（P4/P5/P6/P8/P9） | **目录级隔离**（session/ vs event/ vs reconcile/ vs compat/ vs readmodel/）；接口先行、文件不交叠 |
| `工程目录拓扑.md`（P16） | **owner = 隔壁主负责 agent**；本支线只登记工作包，不直接改（s0401 `ASK_USER`）；P4 前闭合 |
| dev 实例（P9/P17/P10/P11/P14） | **独占令牌 + 串行**；`EUREKA_SPECTRUM_OFFSET` 领用 + `OFFSET_REGISTRY.md` 登记；单实例串行启动；代码级时间墙（P17 见 §八） |
| 核 / 桥（全机共享） | **不随 offset**；重启/替换前走跨支线协同（`cross-branch-coordination`）；禁按进程名杀 |
| F34 ledger / F34 spec（P2/P11/P14） | **跨支线共享写面**：先取令牌 + **落协同锚点**（`cross-branch-coordination`）；只追加，不覆写已闭合结论 |
| R11 输入包（P13） | **跨支线共享写面**：先协同后写（R11 owner ack + 避让窗口）；只追加集成契约段 |
| public/ 契约 | **禁直写**；P7 只产提案，走 s0601 + 人类批准 |

> **不靠减路回避**：冲突一律「排程」，不因共享而砍点。
> **跨支线协同（S-6）**：P2/P11/P14（F34 账本/规格）与 P13（R11 输入包）为跨支线共享写面，必须按 `cross-branch-coordination`：落协同锚点 → 逐级请示 → 未决面冻结 → 共识/呈人类；**不得单方写**。

## 七、委派结构与深度

**中层准入三问（每分支带证据）**：

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| **G-B 实验场·基准** | 有独立闭合判据（FC6/FC8/FC16） | 消费 P4-P9 产物，产出 A/B 报告给 P11/P13 | 省父层装置调度注意力 | **建层** |
| **G-D 真相面** | FC7/FC12 独立 | 与 P4/P7/P9 有接口 | 热/冷分离、可并行 | **建层**（可再拆热/冷叶） |
| **G-G F34 映射** | FC4/FC9/FC15 独立 | 冻结契约只读 | 证据链集中 | **建层** |
| **G-A 契约** | FC10/FC7 | 与 G-F/G-E 接口 | 契约单点 | **建层** |
| **G-C 执行面** | P4 有独立判据（FC7/FC19） | 与 P5/P7 接口 | 单 WP，建层净收益低 | **单 WP 直派叶** |
| **G-E 读模型·接线** | P9 有独立判据（FC12/FC19） | 与 P5/P7 接口 | 单 WP | **单 WP 直派叶** |
| **G-F 兼容·改名** | P8 有独立判据（FC10/FC11） | 与 P7 接口 | 单 WP | **单 WP 直派叶** |
| **G-I R11 集成** | P13 有独立判据（FC14） | 与 P12/R11 接口 | 后段单 WP | **单 WP 直派叶（跨支线协同）** |
| **G-H renderer（后续）** | FC12/FC16 | 与 G-E 接口 | 后续阶段才起 | **未建层（P12 前不建；P12 时再评）** |
| **P15 审计** | FC17 | 只读 | 横切 | **扁平（group lead + GN-004）** |

**组级产物 / 口径 / 收口包（S-7，命名冻结）**：

| 分支 | 组级产物（收口包） | 口径冻结 |
|---|---|---|
| G-A 架构/契约 | `contract_proposal@v1` + 字段兼容矩阵 | `seq/event_id/causation/correlation/fencing/schema_version/durable` 七字段 |
| G-B 实验场·基准 | `baseline_package`（设计+实跑+threshold_manifest） + `ab_report` | 同负载/同消费面/红先绿；`A_main_kernel` 核侧口径 |
| G-C 执行面 | `execution_contract@v1`（单一执行契约） | session-affine；不写裁决/终态/闭合 |
| G-D 真相面 | `truth_plane_contract@v1`（热+冷） | append-only / per-session seq / at-least-once + 幂等 |
| G-E 读模型·接线 | `readmodel_reconcile_report` | 读模型非权威；`seq/event_id` 端到端对账 |
| G-F 兼容·改名 | `compat_suite` + `rename_map` | 产品面零 opencode 名词；外部 API 兼容 |
| G-G F34 映射 | `f34_freeze_package` + `equiv_matrix` + `closure_input` | `last_activity` 三源等价；fail-closed |
| G-I R11 集成 | `r11_integration_contract` | 输入消费点 + 输出契约双向可追溯 |

**深度自定**：本支线默认深度 2（group lead → 分支 → 叶）。G-D 允许再下钻热/冷叶；G-B 允许下钻"基线设计/基线实跑/处理跑/归因"叶。每加一层净收益 = 省父层注意力 / 隔离失效；**不固定级数**。

## 八、逐点委派就绪 brief

**P0（本轮，group lead）**
- 边界：只写 `.eureka/specs/eureka-prokaryon/` 五件；零产品代码。
- 接口：消费 STRATEGY + 4 路研究结论；产出给 GN-004 / Homura。
- 判据：FC1-FC3。
- 禁区：不写 `public/` / 核 / 产品代码；OF-1/OF-2 已定稿、不重开。

**P1（执行期，架构组）**
- 边界：只写 spec §八 / checklist §十 / 裁定包；不改代码；**不跑 live**（只做门槛设计 + 阈值定义准备）。
- 接口：消费 §8.1 **V1 定稿** + R11 账单；产出权威表 + `threshold_definition_template` 给全体/ R11 / P17。
- 判据：FC5/FC13（**不含 FC6 实跑；FC6 由 P17 承载**）。
- 禁区：不得重开 V1 定稿；OF-1/OF-2 已闭合；不得在 P1 内跑基线。

**P2（执行期，G-G）**
- 边界：只写 F34 ledger 新文件 + 冻结包；不改 F34 四锚。
- 接口：消费 F34 消费面/证据集；产出冻结包给执行者。
- 判据：FC4。
- 禁区：不得覆写已闭合结论；不得改 hang 判据。

**P3（执行期，G-B）**
- 边界：只写 `baseline_design/**`；设计期**不跑 live**。
- 接口：消费核/桥/消费面代码；产出基线设计（观测面/触发/采样/命令）给 P17/P10。
- 判据：FC6（设计侧）。
- 禁区：不得把 B_render 纳入核实验；不得漏 `[UNMEASURED]` 标注。

**P4（执行期，G-C）**
- 边界：只写 `modules/模块i_EurekaProkaryon/session/*`（OF-2 定稿）；**P16 闭合前不得开工**。
- 接口：消费 opencode 执行面（只读）；产出单一执行契约给 P5/P10。
- 判据：FC7（执行面部分）。
- 禁区：不改 `opencode/`；不写裁决/终态/闭合。

**P5（执行期，G-D）**
- 边界：只写 `modules/模块i_EurekaProkaryon/event/*`。
- 接口：产出事件契约给 P6/P9/P10。
- 判据：FC7/FC12。
- 禁区：不得保留硬删；不得静默 fencing 冲突。

**P6（执行期，G-D）**
- 边界：只写 `modules/模块i_EurekaProkaryon/reconcile/*`。
- 接口：消费热面日志；产出对账/闭合给 P10。
- 判据：FC7。
- 禁区：不得阻塞执行路径。

**P7（执行期，G-A）**
- 边界：只写 `contracts/**` + s0601 提案；**不写 public/**。
- 接口：产出契约提案给 P4/P8/P9。
- 判据：FC7/FC10。
- 禁区：public/ 零改动；外部 API 变更走 [V] V2。

**P8（执行期，G-F）**
- 边界：只写 `modules/模块i_EurekaProkaryon/compat/*` + 映射表。
- 接口：消费 P7 契约；产出兼容套件给 P10。
- 判据：FC7/FC10/FC11。
- 禁区：产品面不得出现 opencode 名词。

**P9（执行期，G-E）**
- 边界：只写 `modules/模块i_EurekaProkaryon/readmodel/*` + `test_reports/f34/prokaryon/wiring_proposal/**`（桥/renderer 只提契约）。
- 接口：消费 P5/P7；产出对账表给 P10。
- 判据：FC12。
- 禁区：读模型不得作权威；不改桥主控。

**P10（执行期，G-B）**
- 边界：只写 `ab/**` 证据。
- 接口：消费 P3-P9 + **P17 基线实测**；产出 A/B 报告给 P11/P13。
- 判据：FC6-FC8/FC16/FC19。
- 禁区：B_render 不入核实验；禁推断冒充实测；未拿到 P17 基线不得开跑处理臂；F40 唯一入口。

**P11（执行期，G-G）**
- 边界：只写 `f34_equiv/**` + F34 ledger 追加。
- 接口：消费 P10 + P2；产出等价矩阵给解冻。
- 判据：FC9。
- 禁区：不解冻则不得宣称等价。

**P12/P13/P14（后续阶段）**
- 边界：renderer（V5 确认归属）/ R11 输入包追加 / F34 收口追加。
- 判据：FC12/FC14/FC15。
- 禁区：不得改核侧契约；不得写「核单独 300ms」。

**P15 = P15a（执行侧审计，主线程内联）+ P15b（GN-004 独立复核）**
- 边界：只读审计 + `audit/**`；P15b 只读复核。
- 判据：FC17（14 项）。
- 禁区：不得自我闭合（P15a 不得替代 P15b）。

**P16（执行期前置，owner = 隔壁主负责 agent）**
- 边界：登记 `工程目录拓扑.md` 六项（§一 模块树 / §二 所有权 / §三 依赖 DAG / §四 分阶段启用 / §五 AGENTS 生成时机 / `模块i` 独立族例外）；**owner = 隔壁主负责 agent；本支线只登记，不直接改**。
- 接口：消费人类裁决（`i`=虚数 i / 独立族）与 `spec.md §七`；产出拓扑登记记录给 P4。
- 判据：**FC20**（拓扑登记**六项**齐 + `modules/模块13_Homura-s-gun锚点契约/**` MD5 不变；见 §三 P16 行）；**P4 前闭合**。
- 禁区：不得改既有 `模块13_Homura-s-gun`；不得把 `i` 写成顺延编号/占位符。

**P17（执行期，G-B）**
- 边界：只写 `test_reports/f34/prokaryon/baseline_run/**` + `OFFSET_REGISTRY.md` 领用行。
- 接口：消费 P3 设计 + P1 阈值模板；产出 `baseline_report.json` + `threshold_manifest.json` 给 P10。
- 判据：FC6/FC18/FC16。
- **粒度**：单点单上下文；**可选叶层 = 4 指标实跑叶（A_main_kernel/吞吐/内存/崩溃）+ manifest 归因叶**（装置令牌串行）。
- 禁区：**报错/超时/STALL ⇒ `当前不可判定`，不许判绿**；不得用推断补样本；F40 唯一入口；代码级时间墙。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| P0 | `.eureka/specs/eureka-prokaryon/` | `note.md §三` | `tasks.md §四` |
| P1 | 本 spec §八 / `checklist.md §十` | `note.md §四` | `tasks.md §四` |
| P2/P11/P14 | F34 ledger 追加 | `note.md` | `tasks.md §四` |
| P3/P10 | `test_reports/f34/prokaryon/**` | `note.md` | `tasks.md §四` |
| P4-P9 | `modules/模块i_EurekaProkaryon/` 对应目录 + 契约测试 | `note.md` | `tasks.md §四` |
| P12/P13 | renderer / R11 输入包 | `note.md` | `tasks.md §四` |
| P16 | `.trae/specs/工程目录拓扑.md`（由 owner 写）+ 本文件登记记录 | `note.md` | `tasks.md §四` |
| P17 | `test_reports/f34/prokaryon/baseline_run/**` | `note.md` | `tasks.md §四` |

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| **F34** | 冻结包 / 信号等价复验 / 收口输入 | `last_activity` 判据、终止事实、证据集 | 消费面契约（冻结期只读） |
| **R11** | 核侧四指标 / 接线契约 | `R11_INPUT_PACKAGE`、`R-U1/R-U2/R-U4` 候选、决策门 | 渲染消费面 |
| **模块0 桥** | 事件契约（seq/event_id 出参要求） | 桥端点/容量/背压 | `u0_http_bridge.py` 接线点（不改桥主控） |
| **renderer** | 读模型契约、IPC 去重/seq | `SessionStreamBus`/`sessionStreamIpc`/`ClusterTreeTrigger` | IPC 通道（P9 先，P12 后） |
| **Eureka 治理层** | 事件流接入契约 | 模块1 ledger / 模块2 投影 / 模块4 校验 / `.anchors` | 权威层级（§8.1 V1 定稿） |
| **opencode 基线** | 无（只读） | 源码 | 无（零改动） |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| P0 | 回 `.trae/specs/eureka-prokaryon/` 开发侧草案；闸门包升级，不绕过 |
| P1 | 回 §8.1 V1 定稿（维度分权威）；落账冲突按定稿校正，不重开 V1 |
| P2 | 未冻结前可自由改；冻结后改须人类解冻 |
| P3 | 基线设计不可得 → FC6（设计侧）判 `当前不可判定`，不判绿 |
| P16 | 拓扑登记失败/写权不在本支线 → 登记 `阻塞` 上报人类；**P4 不得开工**；不得自行改拓扑 |
| P17 | 基线实跑报错/超时/STALL → FC6/FC18 判 `当前不可判定`；不得判绿、不得以推断补 |
| P4-P9 | 各自回上一个已知有效契约；不得局部补丁掩盖 |
| P10 | A/B 不达标 → 回 P4 重开架构（`STRATEGY.md §4（:65）`） |
| P11 | 信号不等价 → 不解冻；回 P4/P5/P9 |
| P12-P14 | 回 P11（已解冻态）；不得倒序 |
| **单元级** | 全面回退 = 停止新核构筑，保留 opencode 原型 + F34 冻结态；`note.md` 留痕 |

## 十一、树级自检（A-E + F）

- **A 结构完整**：A1 双向覆盖（FC1-FC20 ↔ P0-P17）✓；A2 六列填满 ✓；A3 边标型 ✓。
- **B 并行合理性**：B1 逐对复算（MIS-1..MIS-6，见 §五 留痕）✓；B2 串行边归因（P16→P4、P7→P8、P5→P9、P17→P10、P10→P11、P11→P12→P13→P14）✓；B3 前置真需（P10 需全部核面 + P17 基线）✓；**B4 未缩宽（结构宽 = max(2,5,3,1,1) = 5，且 P2/P3 未被无依据并入 MIS-1）** ✓。
- **C 调度**：C1 每共享面有调度（§六）✓；C2 验证批次合并（**VB-0..VB-17**，含 P16/P17）✓。
- **D 可复算**：D1 重算一致（点数 **18 = P0..P17**）✓；D2 假设清单（§十二）✓。
- **E 风险**：E1 回退点（§十）✓；E2 重开条件（§十三）✓。
- **F 树级**：F1 根唯一 ✓；F2 无环（DAG）✓；F3 叶有独立判据 ✓；F4 中层有组级契约 ✓；F5 台账可追溯（`tasks.md §四`）✓；F6 无空壳层（G-H 仅在 P12 起，前置门明确）✓。

> 通过标准：A-F 全过 + 无「未归因项」。

## 十二、假设清单（推断项不得用于合并 / 拆分）

**已验证（事实 + 证据）**：
1. opencode 事件面有 append-only **插入**（`core/src/event.ts:337`）+ per-aggregate seq + event_id + 重放；表定义 `event/sql.ts:10-24`；缺 causation/correlation/ack/outbox；fencing 仅 owner_id 且冲突静默跳过；`remove()` 可硬删。`event.ts:291-302,337,441-523`、`schema/src/event.ts:29-40`。**（S-14 复审确认：插入点 = `event.ts:337`；`event/sql.ts:10-24` = 表定义，非插入点）**
2. 双执行路径并存（V1 `prompt.ts:1090-1356` / V2 `run-coordinator.ts:67-101`）。
3. `task` 为**同进程独立会话**，非 fork；`hangWindow` 仅元数据、核内无消费方。`tool/task.ts:45-70,202-218`。
4. `SessionStreamBus.publish` 的 per-session seq **只进 dropRecord，不入帧载荷**；无去重。`SessionStreamBus.ts:52-54,83-99,112`。
5. 桥容量 24/48/32/128、SSE client 8；delta 有界丢弃、terminal 保序。`u0_capacity_params.py:82-165`；`u0_http_bridge.py:1982-2009`。
6. N=1 single：p50 363.4 / p95 757.1；**`A_main(renderer)` 119.0** / B_render 231.4 / `store→commit` 170.4 / commit→DOM 48.4。`R11_INPUT_PACKAGE.md` §2.1。**注**：119.0 是 renderer 侧，**不得作核侧 `A_main_kernel` 基线**。
7. N=10/50/100 的 p50/p95/队列深度/GC/CPU/GPU **全 `[UNMEASURED]`**。同上。
8. 核 WS 321.9 / priv 971.6MB 承载 7634 sessions ⇒ 0.1273MB/session（全局平均上限）；**0.9GB 是进程脚印**（实测 3 进程 WS 923.2–1456.4MB / Private 1312.0–2609.2MB）。`R11_INPUT_PACKAGE.md:381-383`。
9. F34 判据 = `last_activity`（非 seq）；信号源核 SSE 主/桥备/DB 兜底；核不可达 fail-closed。`F34 spec.md:18-26,37-39`。
10. F34 当前未闭合（CP-f34-2/CP-f34-final/T3-5/root-auto 未闭合或不可判定）。`closure_f34_20261104.md:43-47`、`F34 checklist.md:810,1026`。
11. 权威层级观察（**风险登记，非权威判据**）：`session.next` 上游标注 experimental/unshipped；桥现网消费 legacy `/event`，拿不到 `session.next.prompt.*`。`opencode/specs/v2/session.md:173`、`public/schema/blackbox/snapshot.schema.json:319-320`。→ **V1 定稿**仍把技术事实权威判给 `session.next`/事实源，故 P9 必须补事实源接线（否则 FC12 不成立）。
12. 理论不变量：I-1..I-5 各有原文锚（见 `spec.md §二`）。

**推断（不得用于合并 / 拆分 / 判绿）**：
1. **四平面划分**是工程推论，非论文原文（论文仅三层同心模型）。锚 `06:77`/`06:44`/`02:80-84`/`08:98`。
2. **eureka prokaryon 将在 `A_main_kernel` 与 100 会话吞吐上优于 opencode 原型**——未实证，是待检验假设（P10）。
3. **p50 250–300 / p95 380–520**——`[推断]` 投影带，**p95<300 不成立**。
4. **`R-U1/R-U2/R-U4` = R11 renderer 候选**（多车道/提交预算/跨会话合拍）——依据 `R11_INPUT_PACKAGE` §9 与 `STRATEGY.md §1/§2（:19,:35）`；**已定稿**（原 OF-3）。`STRATEGY.md §9（:125）` 的 `.anchors/U1/U3` = 治理面，**已消解**（原 OF-1）。
5. **新核落点**（原 OF-2）——**已定稿 = `modules/模块i_EurekaProkaryon/`**（`i` = 虚数 i / 独立族；既有模块13 不动）。
6. **100 in-process ≈7–246MB** —— **`[推断]`**：`wp4/report.md:277` 估（DB 冷数据 ×3–8 膨胀，重尾 36.38MB）；**非实测**，不得作已验证。
7. **process-per-agent 128.1–254.8GB** —— **`[推断]`**：`R11_INPUT_PACKAGE.md:50,383`；由 per-process 实测 1.3–2.6GB ×100 推得；**未做 100 进程实跑**。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| P10 四指标 A/B 不达标 | 重开 P4-P9 架构（`STRATEGY.md §4（:65）`）；不得局部补丁 |
| 四指标基线不可得/报错 | FC6/FC18 判 `当前不可判定`；回 P3/P17 重建观测面 |
| F34 信号不等价 | 不解冻；回 P4/P5/P9 |
| 权威层级落账与 §8.1 V1 定稿冲突 | 重评 P1 + §8.1 + P9 对账；**不得重开 V1** |
| P16 拓扑登记失败/被推翻 | 重评 P16 + P4 前置门；上报人类（写权不在本支线） |
| `modules/模块i_EurekaProkaryon` 落点被推翻（需人类重新裁决） | 重评 P4-P9 写面 + 委派树 |
| opencode 参考基线漂移 | 重评 P4/P7/P8 + 冻结新指纹 |
| 资源不足（avail<6144 / 单实例>2.6GB） | 减宽度/串行化/缩分片；**不删语义层** |
| R11 决策门改变（D3/U5/U6/U8） | 重评 P12/P13/P14 |

## 十四、变更区（append-only）

> v1（2026-11-10）：初版。16 点（P0-P15）、MIS-1 宽 5、9 分支 + 横切。研究 4 路 task_id 见 `tasks.md §四`。后续一律追加。（**v3 已扩为 18 点并重算 MIS**）
> v2（2026-11-10）：**四项裁决定稿**——F701；V1 维度分权威；OF-2 落点 `modules/模块13_Eureka原核/`（v3 已改为 `模块i_EurekaProkaryon`）；V3 基线先行。renderer 候选 rename `R-U1/R-U2/R-U4`。OF-1/OF-2/OF-3/OF-4 全部闭合。
> v3（2026-11-10，T1 阻断修正）：**H-1** 落点统一 `modules/模块i_EurekaProkaryon`（`i`=虚数 i/独立族；既有模块13 不动）+ 新增 **P16** 工程目录拓扑登记（P4 前闭合，写权不在本支线→只登记）；**H-2** 新增 **P17** 零基线实跑（装置/offset/代码级时间墙/证据）+ FC18；P1 改为只做门槛设计与阈值定义准备（不跑 live）；**H-3** MIS 独立重算（MIS-1={P1,P16}、MIS-2={P2,P3,P4,P5,P7}、宽 5，留边清单→分组→组数）；**H-4** 两项内存数移入推断区 + J11 `[推断]` + 推导链；**H-5** 等价变更留痕面（见 checklist §六）；SOFT S-1..S-14 全修。
> v4（2026-11-10，R2 警示放行收尾）：**S-1** FC19 载体收敛（P4/P5/P6 自查 + P8/P9/P10/P12 主承载）；**S-2** 禁区补「不得自行裁定 V2/V4/V5/V6」；**S-6** `VB-0..VB-17`；**S-8** FC20 六项 + MD5 对象 `modules/模块13_Homura-s-gun锚点契约/**`；**S-11** 降级声明；**S-3** SP-01..09 重跑通过；**S-4** `.anchors/U1/U3` → `STRATEGY.md §9（:125）`；**S-5** 跨点集统一；**S-7** P17 粒度；**S-9** G-C/E/F/I 准入；**S-10** P15=P15a+P15b；**S-14** 复审确认。人类裁决：**R2=V1/V3 半闸门**、**P16 owner=隔壁主负责 agent**、**H-5 等价留痕面接受**。

## 十五、交接（三段，强制）

- **(1) 工程过程**：STRATEGY → 加载 X4/popper/G0 → 4 路研究 → 直验关键数字 → 模板复刻 → 拆点（18）→ 冲突图 → MIS（独立重算）→ 委派树 → 四锚落盘 → T1 阻断 → **v3 修 H-1..H-5 + S-1..S-14（新增 P16/P17，MIS 重算，模块i 落点）**。
- **(2) 交接状态**：F701 规划期收口中 · 三值 = **未闭合**（待 GN-004 完整重审 + Homura 固定；V1/V3 已定稿）。
- **(3) 最终结果**：结构面 v3 完成（T1 修正已落）；未闭合项 = GN-004/Homura、四指标零基线（`[UNMEASURED]`，P17 未跑）、F34 未全闭合；接续入口 = GN-004 全量重审 → P1/P2/P3/P16 波次 1。
