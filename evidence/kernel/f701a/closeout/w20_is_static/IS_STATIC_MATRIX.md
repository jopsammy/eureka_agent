# F701-a-IS · 静态矩阵（W20 / F701A-IS-STATIC，只读静态评估）

> **叶**：`F701A-IS-STATIC`（**只读静态评估，不跑 live**；角色 = 叶，由上游显式指定）
> **日期**：2026-11-17
> **输出目录**：`test_reports/f701a/closeout/w20_is_static/`
> **本文件不宣称** IS / INT / F701-a 闭合，**不宣称** F701-a 可进入 closeout；只回答「IS 各 FC/检查项的静态状态」与「IS 能否从 closeout 阻断项降级/移除」。
> **纪律**：不把既有 `BLOCKED` / `UNDECIDABLE` / `未闭合` 写成 `PASS`；不跑 live；不伪造证据。所有证据附 `file:line` 或 `run_id`；缺观测面显式写出。

---

## 〇、边界与口径

| 项 | 内容 |
|---|---|
| 允许写面 | 仅 `test_reports/f701a/closeout/w20_is_static/**` |
| 未写 | `public/**`、`modules/**`、cherry 产品码、`.eureka/**`、`.trae/**`、`current-note.md` |
| 未跑 | live / dev 实例 / MDLT 通道 B / F40 适配器测试执行 / 任何产品测试 |
| 已跑 | 只读文件读取 + `Get-ChildItem` / `Select-String` + 一个只读静态探针 `probe_static_checks.py`（均 < 30s） |
| `task_id` | 本叶未见 → **由拉起方捕获**；当前不可判定（不伪造） |
| 加载 | G0（Zero/lelouch）已召回；`popper-sword` + `popper-sword-coding` 已加载 |
| 过程披露 | 开发期有 1 次递归列举误入 `node_modules`，被 120s 工具超时终止（**无产出、无写入、未用于任何证据**）；其后全部命令 < 30s。 |

### 0.1 六类判定（互斥）

| 类别 | 含义 |
|---|---|
| **已静态闭合**（STC） | 该判据所需静态证据（代码 / 契约 / 单测红先证 / V4 指纹）齐备且无未接线的生产缺口；残余观察面只登记、不改判静态结论。**不等于锚点闭合**（锚点三值由 IS owner 回写）。 |
| **静态可闭合**（SC） | 无需人类裁决、无需真实 dev/live；缺口明确，可用静态改动或**通道 A**（renderer-browser / browser 用例）补齐；**当前未实施**。 |
| **通道 B**（CB） | 按设计只能由真实 dev/核/桥/DOM/真实测量判定；当前未执行（并受 live 前置门限制）。 |
| **人类**（H） | 需人类 `[V]` / owner / 架构裁决（默认开关、架构取舍、解冻授权）。 |
| **不可判定**（U） | 观测面缺失、触发不可行或证据不足，且无已知可执行路径。 |
| **BLOCKED**（X） | 存在**活动外部阻断**（P0 实例冻结 / E4b frozen / 资源门），当前不可执行；**不得当产品红/绿**。 |

> 与 W18 ledger 的关系：W18 的五档中「已静态闭合但有残余」在本矩阵按「已静态闭合 + 残余字段」表达；「不可判定」在本矩阵经评估后**未使用**（原 IS-02 被本矩阵消解，见 §六）。

---

## 一、输入（已读原文）

| 类 | 文件 |
|---|---|
| IS 三件 | `.eureka/specs/F701-a/subs/F701-a-IS/{spec.md,checklist.md,tasks.md}`（IS 无独立 `note.md`，共用主 `note.md`） |
| 主四锚 | `.eureka/specs/F701-a/{spec.md,tasks.md,checklist.md,note.md}`（IS 相关段） |
| 集成输入 | `test_reports/f701a/integration/int_w12_20261116/INT_W12_CLOSEOUT_INPUTS.md`（S3/S4/IS） |
| 残余台账 | `test_reports/f701a/closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.{md,json}`（IS-01/02/03） |
| 契约（只读） | `public/schema/terminal/terminal_view.schema.json`（1.1.0）、`session_state_view.schema.json`（1.1.0） |
| 产品码（只读） | `modules/模块12_集群树可视化/src/**`、`cherry-studio-v1.9/src/renderer/src/{pages/agents,services/subagent}/**` |
| 证据 | `test_reports/f701a/is/**`（model/diff/node_edge/label_camera/terminal_ui/v4/n_slo/n_fix/gn004） |

---

## 二、方法（popper-sword 静态适配）

本叶**不注入故障、不跑 live**，只做静态观测层 + 判定层：

1. **定标尺**：以 IS spec 的 `FC-IS-1..7` 子判据 + checklist 的检查点/回归矩阵为不变量；把「需要真实运行」的判据显式归入通道 B/BLOCKED。
2. **布探针（静态）**：选三个观测面——①生产代码调用点/导入面；②测试与红先证产物；③冻结指纹（V4/exe）。
3. **证据勘察**：逐条读 spec/checklist/code，推断实现者意图（如 `preTerminationOverlay` 显式非终态、`terminalFacts` 的 fail-closed 门）。
4. **注入设计**：本叶不注入；以「静态缺口 + 最小补证路径」替代。
5. **先红 + 归因**：对本矩阵新增的两个静态判据（C-A/C-B）做两跑制（见 §七）。
6. **收口**：不宣称闭合；把结论交主张者/IS owner；本矩阵自身接受 GN-004 观察。

> **静态观测的局限（诚实）**：静态只能证明「代码/契约/测试产物的存在与形状」，不能证明「真实运行路径上的行为」。故凡涉及真实核/桥/DOM/真实测量的判据，一律不写 STC。

---

## 三、总览

### 3.1 子项计数（41 项 = FC 子判据）

| 类别 | 数量 |
|---|---:|
| 已静态闭合（STC） | **26** |
| 静态可闭合（SC） | **13** |
| 通道 B（CB） | 0 |
| 人类（H） | 0 |
| 不可判定（U） | 0 |
| BLOCKED（X） | **2** |
| **合计** | **41** |

> 通道 B / 人类不出现在 41 个子判据中——它们出现在**顶层**（检查点、live 层、人类门），见 3.2。

### 3.2 顶层计数（17 项 = 7 FC 聚合 + 4 检查点 + 3 live 层 + 3 人类门）

| 类别 | 数量 | 具体 |
|---|---:|---|
| 已静态闭合（STC） | **5** | FC-IS-1、FC-IS-3、FC-IS-4、IS-CP1、IS-CP1b/V4 |
| 静态可闭合（SC） | **4** | FC-IS-2、FC-IS-5、FC-IS-7、IS-CP2 |
| 通道 B（CB） | **4** | IS-CP3、VERIFY-B1、VERIFY-B2、VERIFY-B3 |
| 人类（H） | **3** | H-1 默认开关、H-2 isDelta 路线、H-3 P0 解冻/live 授权 |
| BLOCKED（X） | **1** | FC-IS-6 |
| 不可判定（U） | 0 | — |
| **合计** | **17** | — |

### 3.3 合并计数（51 个登记条目，用于返回口径）

> 51 = 41 子判据 + 4 检查点 + 3 live 层 + 3 人类门。7 个 FC 聚合为**派生结论**，不重复计入，避免双算。

| 类别 | 数量 |
|---|---:|
| 可闭合（STATIC_CLOSABLE） | **14** |
| 已闭合（STATIC_CLOSED） | **28** |
| 通道 B（CHANNEL_B） | **4** |
| 人类（HUMAN） | **3** |
| UNDECIDABLE | **0** |
| BLOCKED | **2** |
| **合计** | **51** |

### 3.4 FC 聚合判定

| FC | 判定 | 一句话理由 |
|---|---|---|
| **FC-IS-1** 对象模型冻结 | **已静态闭合** | 对象表/键/提交矩阵/传播表齐；V4 r2 冻结 12 键（sha `f0293452…`）；单测 14/14 + RED 6 |
| **FC-IS-2** 状态-only 不重建全 VM | **静态可闭合** | R1–R10 与反例 RED 已过；但 `isDelta` 脏集合/批处理/预算**仅测试导入**（生产导入 0） |
| **FC-IS-3** 节点/边增量 | **已静态闭合** | **开关 ON 前提下**：iso/rails 缓存 + 门控 + jsdom 探针（R4/R5/R9 实测）；真实 browser 计数为残余 |
| **FC-IS-4** 标签/相机独立 | **已静态闭合** | **开关 ON 前提下**：placement/state 分离、cameraV/fit 门控、per-label bail 已实测（jsdom） |
| **FC-IS-5** 最小终态 | **静态可闭合** | 机制与组件级顺序断言已过；但**生产链路未接线**（IsTerminalFact 无 producer、`terminalFacts` 无 prop 透传）+ 级联未实现 |
| **FC-IS-6** N 档位 SLO | **BLOCKED** | V4 阈值已冻结、路径/指纹可静态判定；但**零有效样本**，live 被 P0 冻结 |
| **FC-IS-7** 回归 | **静态可闭合** | OFF/ON 结构 parity 已过；键盘/焦点/aria/reduced-motion/视觉基线未覆盖 |

> **结论先行**：7 个 FC 中 **3 个已静态闭合、3 个仅静态可闭合、1 个 BLOCKED**。IS **未闭合**。
>
> 注：这里的「已静态闭合」指**静态判据满足**，不是锚点三值闭合；IS spec/checklist 仍写「未闭合」的部分属**状态漂移**，需 IS owner 按本矩阵回写（见 §5.5 / C1）。

---

## 四、逐项矩阵

### 4.1 FC 子判据（41 项）

> **覆盖口径**：`checklist.md §四` 的逐叶勾选项按同一 `FC-IS-x.y` 归并，不重复列举；41 项 = 5+6+6+6+6+6+6 个 FC 子判据。
> 列：`id`｜判定｜证据（`file:line` / `run_id`）｜缺口 / 最小补证（阻断 closeout 时标 **阻断**）

| id | 判定 | 证据 | 缺口 / 最小补证 |
|---|---|---|---|
| FC-IS-1.a | 已静态闭合 | `subs/F701-a-IS/spec.md:93-102`；`isObjectModel.ts:61-118`（OWNER_TABLE 8 类）；`v4_freeze.json` | — |
| FC-IS-1.b | 已静态闭合 | `isObjectModel.ts:242-455`；`isObjectModel.test.ts:162-333`；`v4_freeze.json`（`is-keys/1.0.0`） | — |
| FC-IS-1.c | 已静态闭合 | `isObjectModel.ts:128-195`（COMMIT_MATRIX 9 行）；`isObjectModel.test.ts:334-353`；`spec.md:162-174` | — |
| FC-IS-1.d | 已静态闭合 | `spec.md:136-151`；`isDiff.test.ts:187-191` | — |
| FC-IS-1.e | 已静态闭合 | `checklist.md:311-324/352-367`；P0 `run_id=20261115T075127Z_12452` PASS | — |
| FC-IS-2.a | 静态可闭合 | `isDelta.ts:149-164`；`isDelta.test.ts:61-93`；探针 C-B=0 | `isDelta` 未接线生产（**阻断**）：接线或 owner 重划 2.a–c |
| FC-IS-2.b | 静态可闭合 | `isDelta.ts:273-317`；`isDelta.test.ts:107-139` | 同上（**阻断**） |
| FC-IS-2.c | 静态可闭合 | `isDelta.ts:175-195`；`isDelta.test.ts:177-194` | 同上（**阻断**） |
| FC-IS-2.d | 已静态闭合 | `isDelta.ts:395-490`；`isDiff.test.ts:162-216`；`checklist.md:397-409` | 真实 Profiler 未做（残余） |
| FC-IS-2.e | 已静态闭合 | `checklist.md:352-367`（反例命中 AssertionError）；`isDiff.test.ts:163-186` | — |
| FC-IS-2.f | 已静态闭合 | `isDiff.test.ts:187-191`（M-14；非终止复跑） | — |
| FC-IS-3.a | 已静态闭合 | `structureState.ts:85-113`；`ClusterTreeIso.tsx:267-274`；`checklist.md:397-409` | 以开关 ON 为前提（默认 OFF，见 H-1） |
| FC-IS-3.b | 已静态闭合 | `ClusterTreeCanvas.tsx:1307-1340`；`checklist.md:404`（railRebuildDelta=0） | — |
| FC-IS-3.c | 已静态闭合 | `ClusterTreeCanvas.tsx:1342-1363/487`；`checklist.md:407` | — |
| FC-IS-3.d | 已静态闭合 | `ClusterTreeCanvas.tsx:615`；`ClusterTreeIso.tsx:254-274` | — |
| FC-IS-3.e | 已静态闭合 | `ClusterTreeCanvas.tsx:240`；`structureState.ts:173-187`；`checklist.md:408`（isoNodeRenderDelta=1） | 真实 browser 计数未复核（残余） |
| FC-IS-3.f | 已静态闭合 | `ClusterTreeIso.tsx:257-274`；`checklist.md:403`（iso/points ref 复用） | — |
| FC-IS-4.a | 已静态闭合 | `isObjectModel.ts:367-403`；`isObjectModel.test.ts:206-211` | — |
| FC-IS-4.b | 已静态闭合 | `LabelLayer.tsx:733-780`；`checklist.md:405`（labelSolveDelta=0） | — |
| FC-IS-4.c | 已静态闭合 | `isObjectModel.ts:429-439`；`ClusterTreeCanvas.tsx:660-680`；`isObjectModel.test.ts:251-259` | — |
| FC-IS-4.d | 已静态闭合 | `ClusterTreeCanvas.tsx:762-810`；`checklist.md:406`（fitDelta=0） | — |
| FC-IS-4.e | 已静态闭合 | `ClusterTreeCanvas.tsx:660-680`；`checklist.md:406`（cameraApplyDelta=0） | — |
| FC-IS-4.f | 已静态闭合 | `LabelLayer.tsx:773`；`checklist.md:405`（labelReuseDelta=1） | — |
| FC-IS-5.a | 静态可闭合 | `isObjectModel.ts:479-507`；`terminalViewFact.ts:120-172`；`ClusterTreeCanvas.tsx:619-630`；`checklist.md:440-441` | **IsTerminalFact 无生产 producer；Panel/Iso/Trigger 未向 Canvas 透传 `terminalFacts`（探针 C-A=0）（阻断）** |
| FC-IS-5.b | 静态可闭合 | `ClusterTreeCanvas.tsx:632-653`；`isTerminalPriority.test.tsx:120-135`；`checklist.md:393` | 真实链路顺序待 5.a 接线后通道 B（**阻断**） |
| FC-IS-5.c | 静态可闭合 | `checklist.md:393/441`；`terminalViewFact.ts:105-109` | 级联/scope 未实现；依赖 TX 接口（**阻断**） |
| FC-IS-5.d | 已静态闭合 | `preTerminationOverlay.ts:8`；`isTerminalPriority.test.tsx:167-176` | — |
| FC-IS-5.e | 静态可闭合 | `ClusterTreeCanvas.tsx:632-653`（只打标记，不调 fit）；`LabelLayer.tsx:733-780` | 缺终端场景 label/fit 断言用例（**阻断**） |
| FC-IS-5.f | 已静态闭合 | `ClusterTreeCanvas.tsx:639-652`；`isTerminalPriority.test.tsx:120-135` | 组件级可复算 |
| FC-IS-6.a | **BLOCKED** | `IS6_STATUS_v3.md:18-30`；`checklist.md:524`；探针 C-C（无 SLO 样本） | **0 有效样本；live 受 P0/E4b 冻结（阻断）** |
| FC-IS-6.b | 已静态闭合 | `ClusterTreeArchive.tsx:28`；`ClusterTreeIso.tsx:312/595-598`；`ClusterTreeViewport.tsx:188` | — |
| FC-IS-6.c | **BLOCKED** | `structureState.ts:173-187`；`IS6_STATUS_v3.md:27`；`checklist.md:524` | 探针在但无采集；live 探针未暴露 globalThis（**阻断**） |
| FC-IS-6.d | 已静态闭合 | `v4_freeze.json`（N=10/20/50/100/160、21 样本、sha `f0293452…`）；`v4_record.md:27-43` | checklist §七仍列 N=200（V4 r2 已 out_of_scope；**文档漂移**，非判据缺陷） |
| FC-IS-6.e | 静态可闭合 | `v4_freeze.json`（`slo_judgement=pending`）；`spec.md:413-423` | 随 6.a/6.c 测量落地（**阻断**） |
| FC-IS-6.f | 已静态闭合 | `v4_freeze.json`（`out_of_scope=[200]`、path_policy）；`spec.md:436-445` | — |
| FC-IS-7.a | 已静态闭合 | `isRegression.test.tsx:125-156`（OFF/ON 深相等） | — |
| FC-IS-7.b | 静态可闭合 | `checklist.md:229`；`isRegression.test.tsx:84-87`（仅 aria 快照） | 无 keydown/focus 用例（**阻断**） |
| FC-IS-7.c | 静态可闭合 | `checklist.md:230-232`；`ghostHover.r9.test.tsx`；`isNodeEdgeIncremental.test.tsx` | 有分散用例、无 IS parity（**阻断**） |
| FC-IS-7.d | 静态可闭合 | `checklist.md:233`；`labelSolver.ts` | 无 IS 数值/属性 parity（**阻断**） |
| FC-IS-7.e | 静态可闭合 | `checklist.md:234`；`ghostHover.r9.test.tsx:232-251` | 有非 IS reduced-motion；无 IS parity（**阻断**） |
| FC-IS-7.f | 静态可闭合 | `checklist.md:236`；`spec.md:508` | 无截图/结构对比基线（**阻断**） |

### 4.2 检查点 / live 层 / 人类门

| id | 判定 | 证据 | 说明 |
|---|---|---|---|
| IS-CP1 | 已静态闭合 | `checklist.md:80/311-339` | P0 桩级两跑制 + 独立审阅已处置 |
| IS-CP1b / V4 | 已静态闭合 | `v4_freeze.json`（r2，human approved 2026-11-15）；`v4_record.md:1-43` | **锚点仍写「未闭合」→ 需回写**（checklist.md:81） |
| IS-CP2 | 静态可闭合 | `checklist.md:82/445-451` | IS-5 接线 + 级联未完成 |
| IS-CP3 | 通道 B | `checklist.md:83/524`；`checklist.md:450` | IS-6 零样本 + IS-7 细项；进 INT 需 live |
| VERIFY-B1 | 通道 B | `spec.md:509` | 真实 dev 提示词注入；P0/E4b 冻结 |
| VERIFY-B2 | 通道 B | `spec.md:510` | 相机/hover UI 动作；P0/E4b 冻结 |
| VERIFY-B3 | 通道 B | `spec.md:511`、`checklist.md:524` | 大 N live；P0/E4b 冻结 |
| H-1 默认开关 | 人类 | `structureState.ts:146-152`；`checklist.md:368-374` | 默认 OFF；改默认须 V4/人类（不阻断判据，阻断产品生效） |
| H-2 isDelta 路线 | 人类 | `isDelta.ts`（仅测试导入）；`AGENTS.md §4.11` | 接线 vs 重划 2.a–c（**阻断 FC-IS-2**） |
| H-3 P0 解冻/live | 人类 | `note.md:1939/1942`；`IS6_STATUS_v3.md:32-45/62-66` | P0 未排除，E4b frozen（**阻断 live 面**） |

---

## 五、关键静态发现（本矩阵新增）

### 5.1 IS-5 生产链路缺件（最重要）

- `ClusterTreeCanvas` 接受 `terminalFacts?: Record<string, IsTerminalFact>`（`ClusterTreeCanvas.tsx:557`），并只接受 `confirmed + integrity=verified + source=kernel`（`:619-630`）。
- 但全仓非测试代码**没有 `IsTerminalFact` 的生产赋值**（探针 C-A：`terminalFacts={` 透传 0 处；`IsTerminalFact` 仅出现在 Canvas 类型定义 1 处）。
- `ClusterTreeIso` props（`ClusterTreeIso.tsx:218-246`）、`ClusterTreePanel`（`ClusterTreePanel.tsx:326-354`）、`ClusterTreeTrigger`（`ClusterTreeTrigger.tsx:1705-1728`）**均未传 `terminalFacts`**。
- 同时，W13/W14 的 V2 facts hook（`useClusterTerminalFacts.ts:485`）把事实落成 **f39 形状**（`toClusterTerminalFact`，`:109-124`），只额外带 `terminalId/seq`，**不含 `confirmed/integrity/source`**。
- ⇒ IS-5 的「最小终态」机制当前只在**组件/测试级**成立；**生产链路未接**。这是 IS 最明确的静态功能缺口。

### 5.2 FC-IS-2 的脏集合引擎未接入生产

- `isDelta.ts` 实现完整（normalize/classify/dirty/budget/verify），测试 13/13 + RED。
- 但**非测试导入数 = 0**（探针 C-B）；生产增量实际由视图层结构键门控实现（`structureState.ts:15/32` + Canvas/Iso/Label/Panel 的 memo/缓存）。
- ⇒ 两条路线的语义不同：`isDelta` 有显式脏集合/批处理/预算；视图门控是「按结构键复用 + 属性 diff」。FC-IS-2.a–c 若要求前者，则未接线；若允许后者，则应**重划判据**（人类/owner 决策 H-2）。

### 5.3 冻结键与生产键是两套实现

- V4 冻结的 K-1/K-2 来自 `isObjectModel.ts:242/258`；生产视图用 `structureState.ts:15/32` 的另一套序列化（字段覆盖相同、字符串格式不同）。
- 不构成语义冲突（都只用于相等比较），但「冻结键 = 生产键」的等式**不成立**；若审查要求「冻结物即生产物」，需统一或登记为有意分离。

### 5.4 V4/runner 状态与 W18 台账不一致（需纠正）

- V4 r2 **已冻结**（`v4_freeze.json`，human approved 2026-11-15，sha `f029345275d8105d…`）。
- N browser runner **已 10/10 分片 PASS、88/88**（`runner_r3_20261116/coverage_summary.json`），`U-23`/`U-32` 已闭合（`checklist.md:1052-1060`）。
- 这两点**不是** IS-6 通过：它们只证明「测量装置可用」；IS-6 仍**零有效样本**（`IS6_STATUS_v3.md:18-30`；探针 C-C）。
- `INT_W12_CLOSEOUT_INPUTS.md:47` 把 `INT-FC5-25`（I-05 四支线证据齐备）留给 IS/MB 原文；本矩阵只接 IS 面，**不代判 MB/TX/BP**。

### 5.5 锚点漂移（文档级，非产品缺陷）

| 漂移 | 位置 | 现行事实 |
|---|---|---|
| IS spec 三值仍写「草案；未进入 IS-P0」 | `spec.md:17` | P0/P1 已执行、V4 已冻结 |
| checklist CP1b 仍写「未闭合」 | `checklist.md:81` | V4 r2 已冻结 |
| checklist §七 N 扫描仍列 N=200 | `checklist.md:207-214` | V4 r2 `out_of_scope=[200]` |
| IS spec FC-IS-6/§7 仍列 200 | `subs/F701-a-IS/spec.md:86`、`:391-397/415-421` | V4 r2 移出 200 |
| 主 checklist `U-01/U-12/U-13` 仍记「未裁/未冻结」 | `checklist.md:521/530-531` | V4 r2 已裁 N 档与 FPS 帧时间口径 |
| 主 checklist `U-23` 多处仍 BLOCKED | `checklist.md:591/605/616/699` | §25 已闭合（10/10 PASS） |

> 这些漂移不影响本矩阵的静态判定，但会误导后续 closeout 阅读；建议 IS owner 一次性回写（不改产品/契约）。

---

## 六、与 W18 residual ledger 的 IS 3 项对齐 / 纠正

> 台账：`test_reports/f701a/closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.json`（IS 域 3 项：`channel_b 2 / undecidable 1`）。

### 6.1 IS-01（IS-6 live / N / SLO）

| 项 | W18 台账 | 本矩阵 |
|---|---|---|
| 分类 | `channel_b`，阻断 | **保持**（live）+ `BLOCKED(p0)` |
| 证据 | `IS6_STATUS_v3.md`；`checklist.md:878-890/941-964` | 同上，**补** `checklist.md:1024-1070`（§25：10/10 PASS、88/88） |
| 纠正 1 | 未提 V4 冻结 | **V4 r2 已冻结**（sha `f0293452…`）；不是未冻结 |
| 纠正 2 | next_step 含「N runner 需容量/口径（U-23）」 | **过时**：U-23/U-32 已闭合（§25.3/§25.5；`coverage_summary.json` 10/10、88/88、峰值 ≤919.8MB） |
| 纠正 3 | 零样本归因含糊 | 零样本 = **IS-6 N/SLO 未测 + P0/live 冻结**，不是 runner 容量 |
| 结论 | 阻断 | **仍阻断**（6.a/c = BLOCKED；B3 = 通道 B），但**阻断面缩小** |

### 6.2 IS-02（本波无 IS 评估证据）

| 项 | W18 台账 | 本矩阵 |
|---|---|---|
| 分类 | `undecidable`，阻断 | **SUPERSEDED**（本矩阵完成静态评估；不再作独立阻断项） |
| 事实 | 「本波无 IS 评估证据」 | **不成立为当前事实**：静态证据大量存在——§12 P0 桩、§13 P1 视图、§14–15 IS-6 尝试、§16–25 N/N-runner、V4 r2、r4 回归 PASS（本叶复算 12 分片 468/468；`checklist.md:429` 记 47 files/470 tests） |
| 纠正 | — | 改为：IS 静态面**已评估**；剩余 = IS-5 接线/级联、IS-2 引擎接线、IS-6 测量、IS-7 细项 |
| 结论 | 阻断 | **移除**（内容并入 IS-01/IS-03 与 FC 级残余） |

> 注：`IS-02` 的**波次事实**（W18 当波没有 IS 批次）仍成立；但作为 **closeout 阻断项**它已被本矩阵取代。这是「口径纠正」，不是「宣布 IS 闭合」。

### 6.3 IS-03（P0 实例冻结/高 CPU）

| 项 | W18 台账 | 本矩阵 |
|---|---|---|
| 分类 | `channel_b`，阻断 | **保持** `channel_b` + `BLOCKED(p0)` |
| 纠正 1 | 「~12 分钟后冻结」 | **~2 分钟**：dev-56 `20:04:32→20:06:24`（`IS6_STATUS_v3.md:3/34`）；dev-53 亦约 2 分钟 |
| 纠正 2 | 未区分「未定因」与「产品缺陷」 | P0 **未排除 ≠ 已确认产品缺陷**；E3⁵ instrument 场景未复现（`note.md:1312`） |
| 纪律 | — | P0 未排除前**不得起新 live 实例**（`IS6_STATUS_v3.md:64`） |
| 结论 | 阻断 live | **仍阻断 live**；不阻断静态面 |

---

## 七、器械自检 + 红先证（观测动作确实发生）

> 本叶为只读静态矩阵，不使用注入判据；但仍须证明「观测动作发生」且新增静态判据「能红」。

### 7.1 器械自检（实际执行）

| # | 检查 | 实际结果 | 判定 |
|---|---|---|---|
| S1 | 输入根存在 | `modules/模块12.../src`、`cherry-studio-v1.9/src` 均存在 | 成立 |
| S2 | V4 指纹 | `sha256(v4_freeze.json)=f029345275d8105d606c9d85933e1d898dc8bbea282e2cc787545e1cdf0d9781` | 成立 |
| S3 | `terminalFacts={` 生产透传 | **0** 处 | 成立（观测到「不存在」） |
| S4 | `isDelta` 生产导入 | **0** 处 | 成立 |
| S5 | N/SLO 样本产物 | `n_slo/**` 无 SLO 样本 JSON | 成立 |
| S6 | 观测动作发生性 | `IsTerminalFact` 在非测试代码命中 1 处（Canvas 类型定义） | 成立（非空扫） |
| S7 | runner 覆盖摘要 | 10/10 PASS；88/88；峰值 919.774MB；limit 1800 | 成立 |
| S8 | 未跑 live | 未 spawn dev / 未调 F40 执行测试 / 未起浏览器 | 成立 |

> **器械自检全部成立**。S3/S4/S5 是「确认不存在」的正向观测（探针先证明扫描面非空，再报 0）。

### 7.2 红先证（两跑制）

对两个**新增静态判据**做反事实 + 正向两跑（脚本：`probe_static_checks.py`）：

| 判据 | RED（反事实断言，期望 `AssertionError`） | GREEN（正向断言） | 结论 |
|---|---|---|---|
| C-A：生产透传数 = 0 | 断言 `count >= 1` → **已抛 AssertionError** | 断言 `count == 0` → **通过** | 判据非恒真 |
| C-B：isDelta 生产导入 = 0 | 断言 `count >= 1` → **已抛 AssertionError** | 断言 `count == 0` → **通过** | 判据非恒真 |

> 复算：`python test_reports/f701a/closeout/w20_is_static/probe_static_checks.py`

---

## 八、IS 能否从 closeout 阻断项降级 / 移除

### 8.1 明确判定

> **不能整体移除；可部分降级。**

理由：
1. **FC4 要求 FC-IS-1..7 全过**（主 `spec.md:66`）。当前 **3 个 FC 已静态闭合、3 个仅静态可闭合、1 个 BLOCKED** ⇒ IS 仍缺必需面。
2. **IS-6 零样本**（FC-IS-6.a/c）且 live 受 P0/E4b 冻结 —— 这是**整 FC 级别**的阻断，不是一条残余。
3. **IS-5 生产链路未接线**（5.a/5.b/5.e）—— 最小终态是 IS 的核心用户可见行为，当前只在组件级成立。
4. **IS-7 细项未覆盖**（键盘/焦点/reduced-motion/视觉基线）。

### 8.2 可降级项（明确）

| 项 | 动作 | 依据 |
|---|---|---|
| **IS-02** | **从阻断项移除** | 本矩阵已给出静态评估；其「无评估」前提被证伪 |
| **IS-01** | **拆分降级**：6.b/6.d/6.f = 已静态闭合；6.a/6.c = BLOCKED(p0)；B3 = 通道 B | §四矩阵；§25 证明 runner 容量已闭合 |
| **IS-03** | **保持**，但仅阻断 live 面 | P0 未排除；静态面无阻断 |
| **FC-IS-3/4** | 判定为**已静态闭合**（残余：真实 browser 计数/Profiler） | 判据本身可由引用/计数/门控静态判定 |

> **不可降级**：FC-IS-6（零样本）、FC-IS-5（生产链路）、FC-IS-7（细项）、IS-CP3（进 INT 需真实链路）。

### 8.3 最小补证路径（并列必要条件）

| # | 动作 | 关闭 | 谁 | 证据落点 |
|---|---|---|---|---|
| C1 | 回写锚点三值（CP1b/V4 冻结、N=200、U-01/U-12/U-13、U-23） | 文档漂移 | IS owner | `subs/.../checklist.md`、主 `checklist.md` |
| C2 | IS-5.a 接线：`/state.terminal` → `IsTerminalFact` → Panel→Iso→Canvas | FC-IS-5.a/b/e | 模块12 host + cherry host | `ClusterTreeCanvas.tsx:557/619`、`Panel.tsx:326`、`Iso.tsx:218` |
| C3 | IS-5.c 级联（scope/cascade） | FC-IS-5.c | IS owner + TX owner | `terminalViewFact.ts:105` |
| C4 | FC-IS-2 路线裁决（isDelta 接线 或 重划 2.a–c） | FC-IS-2.a/b/c | 人类/owner（H-2） | `isDelta.ts` |
| C5 | IS-6 N 扫描（10/20/50/100/160 × 21 样本，V4 阈值）；P0 分诊后 B3 live | FC-IS-6.a/c/e、IS-CP3 | IS owner / 通道 B | `n_slo/` |
| C6 | IS-7 parity 细项（键盘/焦点/aria/reduced-motion/视觉） | FC-IS-7.b–f | IS owner | `isRegression.test.tsx` |

> 上述任一未完成，IS **保持阻断**；全部完成后也只能进入「IS 可进 INT / closeout 输入」，**不等于 F701-a 闭合**（R14 未跑）。

---

## 九、最大缺口

1. **最大阻断（整 FC 级）**：**IS-6 零有效样本**——V4 阈值与装置已就绪，但没有一条 N/SLO 测量；live 受 P0/E4b 冻结。这是 IS 唯一 **BLOCKED** 的 FC。
2. **最大静态功能缺口**：**IS-5 最小终态生产链路未接线**——`IsTerminalFact` 无 producer，`terminalFacts` 无 prop 透传；IS 的核心用户可见行为当前只在组件/测试级成立。
3. **次级静态缺口**：**FC-IS-2.a–c 脏集合/批处理/预算引擎仅测试导入**，生产增量走视图门控（语义不同），需 owner 裁决路线。

---

## 十、不宣称清单（防误读）

1. **不宣称** IS 闭合、FC-IS-1..7 全过、IS-CP3 达成、IS 可进 INT。
2. **不宣称** F701-a 闭合或可进入 closeout。
3. **不把** `BLOCKED` / `UNDECIDABLE` / `未闭合` 写成 `PASS`。
4. **不把** §25 的「10/10 browser 分片 PASS」当成 IS-6 N/SLO 通过——前者是 runner 容量/既有分片，后者是 N 档位 SLO 测量。
5. **不把** jsdom/组件级证据当成真实链路/真实 renderer 证据。
6. **不把**「V4 已冻结」当成「SLO 已达标」。
7. **不把**「IS-02 移除」当成「IS 已评估完毕、可闭合」——它只是把「未评估」纠正为「已评估、残余明确」。
8. **不写** `current-note.md`（主线程专属）、产品码、`public/`、`.eureka/.anchors/**`。

---

## 十一、复算（只读，均 < 30s）

```powershell
# 1) 静态探针（器械自检 + 红先证 + 计数）
python test_reports/f701a/closeout/w20_is_static/probe_static_checks.py

# 2) 矩阵 JSON 合法性 + 计数
python -c "import json;d=json.load(open(r'test_reports/f701a/closeout/w20_is_static/IS_STATIC_MATRIX.json',encoding='utf-8'));print(d['summary'])"

# 3) V4 冻结指纹
python -c "import hashlib;print(hashlib.sha256(open(r'test_reports/f701a/is/v4/v4_freeze.json','rb').read()).hexdigest())"

# 4) runner 覆盖摘要（10/10、88/88）
python -c "import json;d=json.load(open(r'test_reports/f701a/is/n_fix/runner_r3_20261116/coverage_summary.json',encoding='utf-8'));print(d['totals'])"

# 5) IS 回归 r4（最终 PASS）
python -c "import json;d=json.load(open(r'test_reports/f701a/is/model/runs/20261115_is_p1_regression_r4/f40/is_p1_regression/result.json',encoding='utf-8'));print(d['status'],d['reason'],d['wall_actual'])"
```

---

## 十二、接续入口

- 本矩阵 JSON：`test_reports/f701a/closeout/w20_is_static/IS_STATIC_MATRIX.json`
- 静态探针：`test_reports/f701a/closeout/w20_is_static/probe_static_checks.py`
- 上一轮基线：`test_reports/f701a/closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.{md,json}`（IS-01/02/03 已按 §六纠正）
- IS 锚点：`.eureka/specs/F701-a/subs/F701-a-IS/{spec,checklist,tasks}.md`
- 本叶 `task_id`：**由拉起方从 task 工具返回结果捕获**（本叶未见 → 当前不可判定，不伪造）。

> **边界句（必须保留）**：IS **`未闭合`**；7 FC = **3 STC / 3 SC / 1 BLOCKED**；**IS-6 零样本（P0/E4b 冻结）**；**IS-5 生产链路未接线**；**FC-IS-2 脏集合引擎未接入生产**；**V4 r2 已冻结**；**N runner 10/10、88/88（U-23/U-32 已闭合，但不等于 IS-6 通过）**；**IS-02 已由本矩阵取代（移除独立阻断）**；**R14 未跑**；F701-a **不可进入已闭合收口**；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。
