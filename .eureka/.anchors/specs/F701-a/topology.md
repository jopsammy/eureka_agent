# F701-a · 结构面（topology.md）

> **锚位**：四锚点之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **定位**：F701-a 程序伞的**工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 委派结构 / 调度 / 回退**。读者 = 调度者、独立审查方。
> **同一拓扑纪律**：四个子支线 `MB/TX/BP/IS` **共用本 topology 与 `note.md`**；子支线只放自己的 `spec/checklist/tasks`，不得另立 topology/note。
> **拆点纪律**：点 = 最小可独立闭合交付单元；矩阵六列；矩阵 → 冲突图 → 独立集 → 调度可复算。

## 〇、单元定位

F701-a 是**程序伞**：把“核终止事务 / 桥语义投影 / 集群树增量场景”三条语义线 + 一条薄测量线，组织成同一程序、四个独立闭包子支线，最终合流验收，并保留 F34 R14 二次验收尾巴。

## 一、工作图总览

- **根**：主线程（程序所有者；人类信号 / G2 / 最终 [V]）
- **程序中层**：`F701-a-PL`（program lead；跨子支线契约、调度、残差、合流）
- **子支线（闭包单元）**：`MB` / `TX` / `BP` / `IS`
- **集成点**：`INT`（合流验收，不新增第五子支线）
- **当前工作包层**：7 个点（`MB` / `TX` / `BP` / `IS` / `INT` / `P0` / `TAIL`）

```mermaid
flowchart TD
  ROOT["主线程"]
  PL["F701-a-PL 程序中层"]
  MB["MB 薄测量基线"]
  TX["TX 终止事务"]
  BP["BP 桥语义投影"]
  IS["IS 增量场景"]
  INT["INT 合流验收"]
  TAIL["TAIL R14 二次验收"]
  ROOT --> PL
  PL --> MB
  PL --> TX
  PL --> BP
  PL --> IS
  MB -.-> TX
  MB -.-> BP
  MB -.-> IS
  TX --> BP
  TX --> IS
  BP --> IS
  TX --> INT
  BP --> INT
  IS --> INT
  MB --> INT
  INT --> TAIL
```

**图例**：实线 = 严格依赖；虚线 = 接口/基线输入（非阻断）；`TAIL` = 后置验收，不属于 F701-a 语义本体。

**拟委派树清单**：

```text
主线程（根 / 人类信号 / G2 / 最终 [V]）
└─ F701-a-PL（程序中层：契约、调度、残差、合流）
   ├─ MB（薄测量基线；只读）
   ├─ TX（终止事务；核权威）
   ├─ BP（桥语义投影；兼容 + 原生）
   ├─ IS（集群树增量场景）
   └─ INT（合流验收；PL 自持或独立叶）
```

## 二、从交付物反推拆点

**第 1 步 列交付物**：

| 交付物 | 候选点 |
|---|---|
| F701-a 主四锚 + 四子锚 | `P0` |
| 薄测量基线（N 扫描 / Profiler / 桥探针 / SLO） | `MB` |
| 终止事务契约与实现 | `TX` |
| 桥兼容/原生投影 | `BP` |
| 集群树增量场景 | `IS` |
| 四子支线合流 | `INT` |
| R14 二次验收 | `TAIL` |

**第 2 步 闭合检验**：每个候选点都能写出独立闭合判据；`INT` 与 `TAIL` 是程序级横切点，分别由 FC5/FC6 承载。

**第 3 步 粒度双界（E1）**：

- `L_min` = 可独立判定的最小语义单元（契约/端点/对象模型/测量证据）；
- `S` = 单子支线单上下文可稳定闭合；
- 四个子支线均落在 `[L_min, S]`；子支线内部再按 `subs/*/tasks.md` 拆叶。

**第 4 步 冲突面标注**：→ §三。

## 三、点级矩阵（六列）

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **P0** | `.eureka/specs/F701-a/**` | 无 | 人类冻结三重语义 | VB-0 | 可隔离 | 主四锚 + 四子锚齐；交叉引用完整；GN-004 无 HARD；`[V]`；Homura 固定 |
| **MB** | `test_reports/f701a/mb/**`（只读产品） | dev 实例 / renderer / 桥只读 | P0；只读（非阻断） | VB-1 | 可隔离 | N 扫描 + Profiler + 桥探针 + SLO 基线齐；不是 gate |
| **TX** | 核终止事务契约/实现（子 spec §五；实现写面 CP1 登记） | 核 / bridge / F40 | P0；F701 核 | VB-2 | 可隔离 | exactly-once、无 post-terminal、confirmedAt、scope/cascade、replay、fencing 全过 |
| **BP** | 桥/U0 投影层（子 spec §五；实现写面 CP1 登记） | 桥 / 核 / dev | P0；TX 契约 | VB-3 | 可隔离 | 兼容测试 + 原生 `/state`/terminal/replay/after_seq/active set；字段不丢；无双真相 |
| **IS** | 模块12 / cherry 渲染薄挂点（子 spec §五；实现写面 CP1 登记） | renderer-browser / dev / Profiler | P0；MB 基线（非阻断）；TX/BP 接口 | VB-4 | 可隔离 | 对象级脏传播；状态-only 不重建全 VM；最小终态；N SLO；无回归 |
| **INT** | 集成测试 / 对账 / 验收 | dev / 桥 / 核 | MB+TX+BP+IS | VB-5 | 可隔离 | terminal event 核→桥→UI 贯通；兼容不破；无第二真相 |
| **TAIL** | R14 记录 / 二次验收 | F34 dev / 人类 | INT；F34 R14 | VB-6 | 可隔离 | R14 结果归档；二次验收结论；F701-a 全局闭合判定 |

> 六列填满，不得留「待定」。

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 严格依赖（契约权威） | `TX → BP` | 串行边 | TX 契约冻结后 BP 才可进入实现 |
| 严格依赖（终止接口） | `TX → IS-P1` | 串行边（接口级） | IS-P0 可先用旧 terminal facts 做场景基线；IS-P1 原生终态必须等 TX 契约 |
| 严格依赖（原生事件） | `BP → IS-P1` | 串行边（接口级） | IS-P1 的最终终态路径接 BP 原生投影 |
| 基线输入（非阻断） | `MB → TX/BP/IS-P0/IS-P1` | 虚线/接口边 | MB 只提供基线，不阻断 |
| 共享写面（同目录不同文件） | `BP ↔ IS-P1` | 调度边 | 文件级隔离 + 接口占位；不串行化 |
| 共享装置（dev 实例 / 核 / 桥） | `MB ↔ BP ↔ IS-P0/IS-P1` | 调度边 | offset / 分时窗 / 只读优先 |
| 合流 | `TX/BP/IS/MB → INT` | 串行边 | 四子支线至少内部闭合后进入 INT |
| 后置 | `INT → TAIL` | 串行边 | INT 通过后才做 R14 二次验收 |

### 4.2 冲突图

```text
TX ──(契约)──> BP ──(原生事件)──> IS-P1
TX ──(终止接口)──> IS-P1
MB - - (基线) - -> TX / BP / IS-P0 / IS-P1
{MB, TX, IS-P0} ──(dev/核/桥装置)── 调度
{TX, BP, IS, MB} ──> INT ──> TAIL
```

## 五、最大独立集（MIS）+ 宽度声明

```text
MIS-1 = { MB, TX, IS-P0 }   （3 点：MB 只读；TX 契约；IS-P0 用旧 terminal facts 做场景基线）
MIS-2 = { BP, IS-P1 }       （2 点：TX 契约后；BP 投影与 IS-P1 增量可并行，文件隔离）
MIS-3 = { INT }             （1 点：合流）
MIS-4 = { TAIL }            （1 点：R14 后置）
```

- **逐对复算**：
  - `MB` 只读，写面不交；装置只读，可与 TX/IS 共存。
  - `TX` 写核契约/实现；`IS` 若只做场景基线与旧 facts，不写 TX 写面；接口风险标注。
  - `BP` 与 `IS` 写面不同（桥 vs UI），共享 terminal 接口；调度边，不串行化。
  - `INT` 依赖四子支线，独立。
- **B4 取最大核对**：MB/TX/IS-P0 三条可同时起步；BP 等 TX 契约；IS-P1 原生事件等 BP。未人为缩宽。

> **宽度声明**：结构可并行宽 = **3**（MB/TX/IS-P0）；实际宽度 = min(结构机会, 主线程注意力, 失效隔离, 资源护栏)。
> **MIS-2 并行范围**：仅覆盖 IS-P1 的非原生终态段；BP 原生 terminal 投影就绪（BP-CP1）后，终态段按 `BP → IS-P1` 串行接入。
> **资源纪律**：共享核/桥不随 F701-a 重启；dev 实例按 offset 领用；MB 只读优先；UI 测试与 bridge 测试错峰。

## 六、调度设计（共享装置 / 共享写面）

| 共享面 / 装置 | 调度设计 |
|---|---|
| 共享核 / 桥 | 只读优先；TX/BP 需写/重启时走跨支线协同；不得单方重启共享面 |
| dev 实例 | offset 领用；MB 只读；IS renderer-browser 与 live 分时；资源门 |
| 写面（桥 vs UI） | 文件级隔离；terminal 接口占位；不共享同一文件 |
| `note.md` 共享写面 | **仅 PL/主线程写**；子支线第二落点改为各自 `tasks.md`/`checklist.md`；PL 汇总到 note |
| `public/` 共享写面 | 仅 s0601 + 人类 `[V]`；`U0_kernel_adapter.pyi` 由 TX-1 一次冻结签名、BP-2 仅消费（或合并 s0601）；TX/BP 同文件写面串行令牌 |
| F40 / 测试入口 | 统一经 `test_entry_adapter.py`；分片；片墙/资源门；证据契约九件套齐 |
| 人类 `[V]` | V1–V5 由主线程出口；子代理不得直接 `question` |

## 七、委派结构与深度

**中层准入三问（PL 层）**：

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| PL | 持程序级 FC0/FC5/FC6；四子支线闭合判据 | terminal event / SLO / 集成接口全部入表 | 省主线程跨四线调度注意力 > 管理开销 | **建层** |
| MB/TX/BP/IS | 各自有独立 FC 集 | 跨子支线接口已入 §九 | 子支线独立闭合，避免主线程陷深 | **扁平到子支线 lead** |

**深度自定**：子支线内部按 `subs/*/tasks.md` 需要再拆叶；不设固定级数。  
**PL 责任**：持 `TerminalEvent` 接口、SLO、集成对账、残差；不得替子支线宣称闭合；不得写 `current-note.md`。

## 八、逐点委派就绪 brief

**P0（主线程 / PL）**
- 边界：`.eureka/specs/F701-a/**`。
- 接口：F701 核、F34 证据、桥/渲染审计。
- 判据：FC0。
- 禁区：不写 `public/`、`modules/`、`.anchors/`、`current-note.md`。

**MB**
- 边界：只读产品 + `test_reports/f701a/mb/**`。
- 接口：向 TX/BP/IS 提供 N 基线、Profiler、桥探针、SLO。
- 判据：`FC-MB-*`。
- 禁区：不改产品、不把测量当 gate。

**TX**
- 边界：子 spec 声明的核契约/实现写面。
- 接口：向 BP/IS 提供 `TerminalEvent` / `TerminalView`；向 INT 提供契约。
- 判据：`FC-TX-*`。
- 禁区：不让桥/UI 定义终止；不做 AEP 并行化单次终止。

**BP**
- 边界：子 spec 声明的桥/U0 写面。
- 接口：消费 TX 契约；向 IS 提供原生 terminal/state/replay。
- 判据：`FC-BP-*`。
- 禁区：不双写、不双真相；契约变更走 `[V]`/s0601。

**IS**
- 边界：子 spec 声明的模块12/cherry 薄挂点。
- 接口：消费 MB 基线、TX/BP 事件；向 INT 提供 UI SLO。
- 判据：`FC-IS-*`。
- 禁区：不把 memo 当增量；不先上 WebGL；不把 F34 R14 回归塞进本支线。

**INT / TAIL**
- 边界：集成测试/对账/R14 记录。
- 判据：FC5/FC6。
- 禁区：R14 未跑不得宣称 F701-a 全局闭合。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| MB | `test_reports/f701a/mb/**` | `subs/F701-a-MB/tasks.md` + `subs/F701-a-MB/checklist.md` | `tasks.md §四` |
| TX | `test_reports/f701a/tx/**` | `subs/F701-a-TX/tasks.md` + `subs/F701-a-TX/checklist.md` | `tasks.md §四` |
| BP | `test_reports/f701a/bp/**` | `subs/F701-a-BP/tasks.md` + `subs/F701-a-BP/checklist.md` | `tasks.md §四` |
| IS | `test_reports/f701a/is/**` | `subs/F701-a-IS/tasks.md` + `subs/F701-a-IS/checklist.md` | `tasks.md §四` |
| INT/TAIL | `test_reports/f701a/integration/**`、`test_reports/f34/r14/**` | `checklist.md` / `note.md` | `tasks.md §四` |

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| F701 核 → TX | 终止事务 schema/状态机 | 四平面、durable terminal、fencing | 核契约 |
| TX → BP | `TerminalEvent` / `confirmedAt` / state | TX 契约冻结 | 事件/状态接口 |
| BP → IS | 原生 `/state`、terminal、replay、active set | BP 投影实现 | 桥→UI 接口 |
| MB → 全员 | N 基线 / Profiler / 桥探针 / SLO | 只读 | 证据接口 |
| 四子支线 → INT | 各自闭合证据 | 子支线闭合 | 集成/对账 |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| P0 | 回退到 F701 核 spec / F34 现状；重开 F701-a 规划 |
| MB | 回退到只读现状；不阻断其他子支线 |
| TX | 回退到 TX 契约冻结前的接口草案；BP/IS 不得进入原生实现 |
| BP | 回退到兼容模式；原生模式关闭，旧语义不变 |
| IS | 回退到 IS 场景模型 P0；不进入大规模重写 |
| INT | 回退到四子支线最后已知闭合状态；不宣称全局闭合 |
| TAIL | R14 未跑/失败 → F701-a 全局 `当前不可判定`，呈人类裁决 |

## 十一、树级自检（A-E + F）

- **A 结构完整**：FC0–FC6 ↔ 点覆盖；六列填满；边标型。
- **B 并行合理性**：MIS-1/2 逐对复算；TX→BP/IS 串行边已归因；MB 虚线不阻断。
- **C 调度**：共享核/桥/dev/F40 有调度；验证批次合并。
- **D 可复算**：矩阵→冲突图→MIS→调度一致；假设清单分离。
- **E 风险**：每点回退；重开条件。
- **F 树级**：PL 准入三问；接口表完整；叶 = 子支线；无空壳层；四子支线共享拓扑/note；跨簇共享面有调度。

> 通过标准：A–F 全过 + 无「未归因项」。

## 十二、假设清单（推断项不得用于合并 / 拆分）

**已验证（实现层）**：
- F701 核实现层存在 durable terminal / `/state` / active set 能力（代码审计）。
- 桥未暴露 `/state`，terminal 被压成 idle（代码审计）。
- 默认 UI 路径为全树 render/commit；增量开关默认 OFF（代码审计）。
- label solver 中位 1.4ms；100.8ms 是 post-label commit residual（R13.5b/R13.5c raw 复算）。

**未验证（契约层）**：
- `/state` / active set / terminal 的公共契约尚未冻结；`public/interface_stub/U0_kernel_adapter.pyi` 与 `public/schema/**` 的 s0601 落点、版本号未定（V2/V3 处理）。
- proposed schema 不得作为下游编码依据，除非获 V2 批准。

**推断（不得用于合并/拆分）**：
- 大 N 下现默认路径会明显卡顿；需 MB N 扫描证实。
- 桥 500ms read coalescing 对 post_idle 尾部有实质贡献；需 BP/MB 探针。
- UI 对象级增量能在目标 N 档位达到 SLO；需 IS 实测。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| 三重语义被人类修改 | 重开 F701-a 定形与点级矩阵 |
| TX 契约无法同时满足兼容/原生 | 重评 BP/IS 接口；V3 呈裁 |
| MB N 扫描推翻“大 N 必卡” | 重评 IS 底座与优先级 |
| R14 结果与 F701-a 预期冲突 | F701-a 全局转 `当前不可判定`，呈人类 |
| 共享核/桥/资源门不可用 | 按跨支线协同；不得单方重启共享面 |

**伞级止损/降级**：TX 契约无法同时兼容/原生，或 IS 首版无法证明对象级增量 → F701-a 降级为 `TX+BP` 或 `TX+IS` 最小组合，呈人类裁决；不得以“全伞继续”掩盖局部失败。

## 十四、角色与裁决图（增强）

> 本节补**角色图与裁决权**；不改变 §一 工作图、§五 MIS、§六 调度、§七 委派结构。

### 14.1 角色图

```mermaid
flowchart TD
  HUMAN["人类（[V] / 最终裁决）"]
  ROOT["主线程（集群根 / G2 / 人类唯一出口）"]
  PL["F701-a-PL（程序中层）"]
  MBL["MB lead"]
  TXL["TX lead"]
  BPL["BP lead"]
  ISL["IS lead"]
  LEAF["叶（子支线内工作点）"]
  INT["INT（合流 / 报告 RPT）"]
  TAIL["TAIL（R14 提醒 / 二次验收）"]
  GN["GN-004（独立审查）"]
  HUMAN --> ROOT
  ROOT --> PL
  PL --> MBL
  PL --> TXL
  PL --> BPL
  PL --> ISL
  MBL --> LEAF
  TXL --> LEAF
  BPL --> LEAF
  ISL --> LEAF
  PL --> INT
  INT --> TAIL
  ROOT -.-> GN
```

### 14.2 裁决权表

| 决策 | 谁裁 | 不得越位 |
|---|---|---|
| 三重语义 / FC 编号 / R14 尾巴 | 人类 `[V]` | 任何执行者不得私改 |
| `public/` 契约 | s0601 + 人类 `[V]` | TX/BP 不得直接写 |
| `TerminalEvent` / `TerminalView` 接口 | TX 定义 + PL 登记 | BP/IS 不得私造 |
| 子支线内部工作顺序 | 子支线 lead | PL 不替其宣称闭合 |
| 跨子支线接口冲突（E2） | PL | 涉 public ⇒ 升级 `[V]` |
| 语义主权冲突（E1） | 主线程 `[V]` | PL 不得私裁 |
| 资源/装置冲突（E3） | 跨支线协同 + PL | 不得单方重启共享核/桥 |
| 闭合判定 | 独立证据 + GN-004 + 人类 | 实现者自述不算 |

> 子代理**不得直接 `question`**；越权/人类裁决点返回闸门包（证据 + 选项 + 待决问题 + `parent_task_id`）。判据与冲突级别见 `spec.md §十五/§十六`。

## 十五、跨子支线接口（增强，不漏不重）

> 与 `spec.md §十五 IA-2/IA-3` 同源；本表是**接口唯一登记处**。任何跨语义写入不在表内 = 越界。

| 接口 ID | 生产者 | 消费者 | 内容 | 冻结门 | 意图对齐检查点 | 变更升级 |
|---|---|---|---|---|---|---|
| **I-01** | TX | BP | `TerminalEvent` / `confirmedAt` / state | TX-CP1（V2） | 消费者能否证明"确认一次且仅一次"？ | E2 → PL；涉 public → V2/s0601 |
| **I-02** | BP | IS | `TerminalView` 最小终态语义（TX 权威、BP 唯一投影） | TX-CP1 + BP-CP1 | UI 能否只用已确认 terminal？ | E2 → PL |
| **I-03** | BP | IS-P1 | 原生 terminal / replay / after_seq / active set；IS 另经 BP `/state` 消费 `state`/`terminal_confirmed`（仅非终止增量分类；最小终态只用 `TerminalView`） | BP-CP1（terminal 投影就绪） | 是否同源、无第二真相？ | E2 → PL；V3 |
| **I-04** | MB | 全员 | N 基线 / Profiler / 桥探针 / SLO | MB-CP1/CP2 | 是否仍只是输入而非 gate？ | 非阻断 |
| **I-05** | MB/TX/BP/IS | INT | 各自闭合证据 | 各支线 CP | 证据能否复算？ | 走 INT |
| **I-06** | INT | TAIL | 合流结论 + R14 诉求 | FC5 | 是否显式提醒 R14？ | 走 FC6 |

**接口纪律**：

- 新增/改字段 = 先改本表 + 对应子 spec，再实现；不得先实现后补表。
- 消费者只能消费**已冻结**接口；未冻结而消费 = `spec.md §15 IA-3` 违规。
- 接口变更须通知所有消费者并在 `note.md` 留痕（PL 代写）。
- **唯一产品路径**：TX → BP（`TerminalEvent`/`TerminalView`）→ IS；TX→IS 直连仅限契约测试，不得成为第二产品路径。

## 十六、报告 / 验收节点（增强，不新增程序点）

> `RPT` **不是第八个程序点**，是 `INT` 的产出约束；`ACC` 是既有检查点的验收动作。

| 节点 | 挂靠 | 内容 | 判据 |
|---|---|---|---|
| **RPT-INT** | INT | 按 `spec.md §十七` 结构出报告 | R1–R6 齐；主张-证据-残余表；三值 |
| **VERIFY/REPORT** | INT 产出约束 / CP5b | 最终验收矩阵 + `test_reports/f701a/final/**` 人类汇报包 | `evidence_manifest.json` 自校验；未证明项登记；Q1–Q10 有机判依据；不新增第八点 |
| **ACC-INT** | INT / CP3 | FC5 合流验收 | 贯通 + 兼容不破 + 无第二真相 |
| **ACC-V5** | 主线程 / CP6 | 人类总验收 | 人类 `[V]` 记录 + CP5b 报告包 |
| **RPT-TAIL** | TAIL | R14 提醒 + 二次验收结论 | `TAIL-R14` 留痕；未跑 = 全局不可判定 |

- 报告缺 `spec.md §十七` 任一章节 ⇒ `RPT-INT` 不通过 ⇒ 不得进入 `ACC-V5`。
- `RPT-TAIL` 必须在 `INT` 通过后**显式**出现，不得静默跳过。

## 十七、反漂移检查点（增强，不改 MIS/波次）

| 检查点 | 挂靠既有节点 | 动作 | 不通过 |
|---|---|---|---|
| **AD-1** | 每个工作包开工前 | 服务 FC + 用户可观测结果 + 意图对齐问题答 | 不得开工 |
| **AD-2** | CP0–CP4 / 子 CP | 对照 `spec.md §14.4` N1–N8 | 停手回 PL |
| **AD-3** | BP/IS 交付前 | 单一真相对账 | 硬阻断 |
| **AD-4** | 每次优化后 | 用户可观测结果 vs 局部指标 | 标可疑重审 |
| **AD-5** | 任一硬触发 | `spec.md §16.5` | 停手呈裁 |

- AD 检查点是**属性**，不是新波次；不改变 `W0–W5`、`MIS-1/2`、27 叶点。
- 每个 AD 结论落 `note.md`（PL 代写）或子支线 `checklist.md` 的检查点行。

## 十八、结构边界声明（不改）

- 本增强**不改变**：程序 7 点、`MIS-1={MB,TX,IS-P0}`、`MIS-2={BP,IS-P1}`、`W0–W5`、27 叶点（MB 5 / TX 7 / BP 8 / IS 7）、R14 尾巴。
- 新增的 §十四–§十七 是**角色/接口/报告/反漂移的属性与约束**，不是新节点、不是新波次、不是新独立集。
- 结构变更提案见 `spec.md §十九`；任何结构变更须人类 `[V]`，执行者不得私改。
- 失败回退仍以 §十 为准；重开条件仍以 §十三 为准。

## 十九、变更区（append-only）

> v1（2026-11-15）：F701-a 初版拓扑；四子支线 `MB/TX/BP/IS`；PL 中层；INT/TAIL 后置；MIS-1 = {MB,TX,IS-P0}；MIS-2 = {BP,IS-P1}。
> v1.1（2026-11-15）：语义与意图对齐强化（只写 `spec/topology/note`）：新增 §十四 角色与裁决图、§十五 跨子支线接口表、§十六 报告/验收节点（RPT/ACC，不新增程序点）、§十七 反漂移检查点（AD-1…AD-5）、§十八 结构边界声明；原 §十四 变更区顺延为 §十九、原 §十五 交接顺延为 §二十。**未改** MIS-1/MIS-2、W0–W5、27 叶点、7 程序点、R14 尾巴。
> v1.3（2026-11-15）：五路增强整合；I-02 改为 BP 唯一投影 `TerminalView`；§十六 补 VERIFY/REPORT；§八 第二落点统一 sub tasks+checklist；组名主程序加 `F701a-` 命名空间；CP0 重新打开待 T3。

## 二十、交接（三段，强制）

- **(1) 工程过程**：已读 F701 核 spec、E0c、R13.5c、桥/渲染审计；已冻结三重语义与子支线代号；已建点级矩阵、冲突图、MIS、调度、接口表。
- **(2) 交接状态**：F701-a T5 警示放行（HARD 0）；CP0 `已闭合`；人类 `[V]` 已过；待 Homura 固定（CP0b）· 三值 = `未闭合（[V] 已过；待 Homura）`；W1 未启动。
- **(3) 最终结果**：F701-a 程序拓扑成立；未闭合项 = `[V]`/Homura、W1 叶级 brief、子支线闭合、契约裁决、R14 尾巴。
