# F701-a · note（三段交接）

> **锚位**：跨断面状态接力锚点；与四锚并列的交接件。
> **性质**：承载**工程过程 / 交接状态 / 最终结果**三段；**不作规范性判据**（判据见 `spec.md §三`）。
> **同一 note 纪律**：四个子支线 `MB/TX/BP/IS` **共用本 note**；不得另立子 note。
> **纪律**：外置不占常驻；审查记录只追加不修改。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. 读取 F701 核 spec（四平面 / AEP / M1 语义）、F701 E0c 证据、R13.5c 直接分段、R10 数组、桥/U0 审计、渲染增量审计。
2. 冻结三重语义：核终止事务 / 桥语义投影 / UI 增量场景。
3. 冻结子支线代号：`MB`（薄测量基线）/ `TX`（终止事务）/ `BP`（桥语义投影）/ `IS`（增量场景）；采用语义化代号，避免数字序号与其他支线混淆。
4. 建立 F701-a 主四锚 + 四个子支线 `spec/checklist/tasks`；共用本 `note.md` 与 `topology.md`。
5. 建立程序级工作图、点级矩阵、冲突图、MIS、调度、接口表、委派树、双通道计划与 R14 尾巴。

**过程纪律**：先取证再判；先结构后策略；规划态只写 `.eureka/specs/F701-a/**`；只读审计使用了子代理，规划落盘未 spawn 产品写子代理；未改产品代码。

**V1 记录**：三重语义与 `MB/TX/BP/IS` 代号由人类在本轮对话中冻结；人类原话/时间/来源由主线程在 CP0b 前补写到本 note。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：F701-a 五路增强已落盘；GN-004 T3 阻断已修，T4/T5 均警示放行（HARD 0）；**人类 `[V]` 已批准（2026-11-15）**；待 Homura 固定（CP0b）。固定完成前不启动 W1。
- **本次增强（v1.1/v1.3）**：补读者契约 / 穿透意图 / 意图对齐不变量 / 优先序 / 汇报契约 / 自证框架 / 重入指引，以及 TX/BP/IS/MB 与最终验收包；**不改**三重语义、FC0–FC6、MIS-1/MIS-2、W0–W5、27 叶点、R14 尾巴；执行仍未启动。
- **三值状态**：
  - `F701-a` = **`未闭合（[V] 已过；待 Homura）`**
  - `MB/TX/BP/IS` = 全部 `未闭合`（规划已齐，执行未启动）
  - `INT/TAIL` = `未开始`（批次级；三值对应 `未闭合`）
  - `V1–V5` = `未开始`（V1 语义冻结已由人类口头给出；书面原话待 CP0b 前补）
- **子支线状态槽（细粒度）**：

  | 子支线 | 当前叶 | 三值 | 最后证据 | 下一入口 |
  |---|---|---|---|---|
  | MB | MB-1 未开始 | `未闭合` | 无 | `subs/F701-a-MB/tasks.md` |
  | TX | TX-1 未开始 | `未闭合` | 无 | `subs/F701-a-TX/tasks.md` |
  | BP | BP-1 未开始 | `未闭合` | 无 | `subs/F701-a-BP/tasks.md` |
  | IS | IS-1 未开始 | `未闭合` | 无 | `subs/F701-a-IS/tasks.md` |

- **未闭合项（显式列举，不得沉默）**：
  1. 四子支线执行未启动；叶级 27 个 brief 在 W1 派发前补齐；
  2. GN-004 T1/T2 已警示放行（无 HARD）；人类 `[V]` 未过；Homura 未固定；
  3. TX 契约（schema/状态机/confirmedAt/scope/cascade）未冻结；
  4. BP 事件契约 / list-children 侧门 / AEP 暴露需 `[V]`；
  5. IS 场景对象模型与 N 目标未冻结；
  6. R14 尾巴未执行，F701-a 全局不得闭合。
- **未决风险**：大 N 是否必然卡顿需 MB 扫描；桥 500ms TTL 影响需 BP 探针；UI 增量能否达 SLO 需 IS 实测。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**：
  - `.eureka/specs/F701-a/spec.md`（程序定形）
  - `.eureka/specs/F701-a/topology.md`（程序结构）
  - `.eureka/specs/F701-a/tasks.md`（程序执行）
  - `.eureka/specs/F701-a/checklist.md`（程序证据）
  - `.eureka/specs/F701-a/note.md`（本文件）
  - `subs/F701-a-MB/{spec,checklist,tasks}.md`
  - `subs/F701-a-TX/{spec,checklist,tasks}.md`
  - `subs/F701-a-BP/{spec,checklist,tasks}.md`
  - `subs/F701-a-IS/{spec,checklist,tasks}.md`
- **验证结论（已完成部分）**：程序结构、三重语义、四子支线边界、同一 note/topology、R14 尾巴均已落盘；尚未进入实现。
- **接续入口**：
  0. **第一步先读 §九「新 subagent 重入指引」**（新 subagent 必须）；
  1. 先跑 Kongming 自检 A–F；
  2. 提交 GN-004；无 HARD 后人类 `[V]`；
  3. 点名 Homura 固定 `.eureka/specs/F701-a/`；
  4. 进入 W1：`MB` / `TX` / `IS-P0` 并行起步，`BP` 等 TX 契约；`IS-P1` 接 TX/BP 接口。

## 四、认知分区

- **阅读记录**：F701 四平面与 AEP；E0c `A_main_kernel 31.5`；R13.5b/R13.5c raw `label solver 1.4ms` / `post-label commit residual 100.8ms`；桥审计“terminal 压成 idle、`/state` 未暴露、SSE 无 replay”；渲染审计“默认全树 render/commit、增量开关 OFF、N≤5 无大 N 证据”。
- **只读审计台账**：
  | 审计 | task_id | 状态 |
  |---|---|---|
  | 100ms 取证 | `ses_e28602951ffeZDZi7J6XSFpea5` | 已完成 |
  | 桥/U0 终止链 | `ses_e286018c8ffeenU87rHyx7qITn` | 已完成 |
  | 渲染 commit 面 | `ses_e286007a7ffele6TVkqF2OYHjf` | 已完成 |
  | 桥语义缺口 | `ses_e22d1039affexPCkY1b6mTsJ9h` | 已完成 |
  | 渲染增量/大 N | `ses_e22d0f156ffeIv8MBTTlasNJVu` | 已完成 |
  | GN-004 T1 初审 | `ses_e22925fb2ffe0Q7EaKA5izpx0z` | 警示放行；P1/P2 已修 |
  | GN-004 T2 复审 | `ses_e2289577affe5bsZ7EZCKYCP7j` | 警示放行；HARD 0 / SOFT 2；N1/N2 已修；仅覆盖增强前 |
  | GN-004 T3 增强复审 | `ses_e22439a34ffemXZXdBYIdGubXM` | 阻断；HARD 3（/state、第二落点、组名）；已修 |
  | GN-004 T4 限定复审 | `ses_e223bf49bffegeurdju4PvOr9e` | 警示放行；HARD 0 / SOFT 12 / INFO 7；建议 S1–S8 已修 |
  | GN-004 T5 终审 | `ses_e2237d060ffeAyldO53xZTjRg4` | 警示放行；HARD 0 / SOFT 4 / INFO 4；可呈裁；S-A..S-D 已修 |
- **诊断草稿**：
  - 终止语义是核的**跨平面一等事务缺口**，不是小功能；
  - 桥的问题是**跨语义投影缺口**，不是终止专属；
  - UI 的问题是**对象级增量缺失**，不是 label 算法；
  - 薄测量不是 gate；是设计输入与验收基线；
  - AEP 并行不解决单次终止；不要用核并行掩盖桥/UI 问题。
- **自检记录（Kongming A–F，2026-11-15）**：
  - A 结构完整：FC0–FC6 ↔ P0/MB/TX/BP/IS/INT/TAIL；四子支线各自 FC 覆盖；矩阵六列；写面门已补。
  - B 并行合理：MIS-1 `{MB, TX, IS-P0}`、MIS-2 `{BP, IS-P1}`；TX→BP、TX/BP→IS-P1 为串行接口边；MB 为非阻断虚线。
  - C 调度：共享核/桥/dev/F40 有调度；VB-0..VB-6 分批。
  - D 可复算：矩阵→冲突图→MIS→任务组一致；假设清单分离；无数字序号旧代号。
  - E 风险：每点有回退；重开条件在案；R14 冲突有降级。
  - F 树级：PL 中层有闭包/接口/净收益；四子支线共享 note/topology；无空壳层。
  - 残余：`[V]`/Homura 未过；R14 尾巴未执行；W1 叶级 brief 待补。
- **审查记录**：
  - 2026-11-15 GN-004 T1：警示放行，HARD 0 / SOFT 11 / INFO 8；P1/P2 已修。
  - 2026-11-15 GN-004 T2：警示放行，HARD 0 / SOFT 2 / INFO 9；N1/N2 已修；仅覆盖增强前版本。
  - 2026-11-15 GN-004 T3：**阻断，HARD 3 / SOFT 12 / INFO 9**；H-1 `/state` 契约、H-2 第二落点、H-3 组名冲突；已按 M1–M5 修正。
  - 2026-11-15 GN-004 T4：警示放行，HARD 0 / SOFT 12 / INFO 7；建议 S1–S8 文字修正；已修。
  - 2026-11-15 GN-004 T5：**警示放行，HARD 0 / SOFT 4 / INFO 4；可交付人类 `[V]`**；S-A..S-D 已修。
  - 呈裁前冻结：J1–J12、V1–V5 定义/落位、FC0–FC6、MIS/宽度、W0–W5、27 叶点、R14 尾巴、I-01..I-06 唯一路径、CP0–CP6/CP5b。
- **终态处理**：规划 T5 通过；待 `[V]`/Homura；未到执行终态。

## 五、降级声明（如有）

- 无。T5 警示放行（HARD 0）；CP0 `已闭合`；人类 `[V]` 已过；待 Homura 固定（CP0b）；未进入执行。

## 六、失败回退点

| 触发 | 回退到 |
|---|---|
| 三重语义被人类修改 | 回退到 F701 核 spec / F34 现状；重开规划 |
| TX 契约无法同时兼容/原生 | 回退到 TX 契约前接口草案；BP/IS 不进入原生实现 |
| MB N 扫描推翻大 N 假设 | 回退到 IS 场景 P0；重评底座 |
| R14 冲突 | F701-a 全局 `当前不可判定`；呈人类 |
| 共享核/桥/资源门不可用 | 跨支线协同；不得单方重启 |

## 七、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 主四锚 | `.eureka/specs/F701-a/**` | 本 note（PL 汇总） |
| 四子支线 | `.eureka/specs/F701-a/subs/**` | `subs/<sub>/tasks.md` + `subs/<sub>/checklist.md` |
| 实现证据 | `test_reports/f701a/{mb,tx,bp,is,integration}/**` | `subs/<sub>/checklist.md` + 主 `checklist.md` |
| R14 尾巴 | `test_reports/f34/r14/**` | 本 note |
| 规划变更留痕 | 各锚点 `§变更区`（append-only） | 如需独立变更档，CP0b 前补 |

## 八、R14 尾巴（显式提醒）

> F701-a 四子支线语义闭合后，主线程必须看到一句明确提醒：
>
> **F701-a 语义已完成；下一步是 F34 的 R14。F701-a 最终验收 = 本支线内部验收 + R14 二次验收；R14 未跑，F701-a 不得写“全局闭合”。**

## 九、新 subagent 重入指引（Re-entry Guide）

> 适用：上下文压缩后、被新拉起的 subagent、跨断面接续。**先读本节，再动任何文件。**

### 9.1 你是谁、你在哪

1. 先确认你的**子支线代号**：`MB` / `TX` / `BP` / `IS`（或程序级 `PL/INT/TAIL`）。**不得**用数字序号旧代号。
2. 确认你处于**规划态**还是**执行态**：当前 = **规划态，执行未启动**（见 §二）。规划态只写 `.eureka/specs/F701-a/**`。
3. 你的写面白名单 = 本子支线 `subs/F701-a-<代号>/**`；实现阶段写面在 CP1 由 PL/主线程登记，**未登记不得开工**。

### 9.2 必读三份（若只能读三份）

- **子支线执行者**：`spec.md` + `subs/F701-a-<代号>/spec.md` + 本 `note.md`。
- **程序级 / 审查 / 人类**：`spec.md` + `topology.md` + 本 `note.md`。
- 读完仍答不出「我是否在正确分支」⇒ **`未进入执行`**，先补读。

### 9.3 阅读顺序（与 `spec.md §13.3` 一致）

1. `spec.md §一/§二/§十四`（意图）→ 2. `spec.md §三/§十五/§十六`（判据/冲突）→ 3. `topology.md §三/§四/§五/§七/§十四`（结构）→ 4. 本子支线 `spec.md §一/§二/§三/§五`（边界）→ 5. 本 note `§二` + 本节（现状）。

### 9.4 正确分支自检（全过才开工）

沿用 `spec.md §13.4` 的 S1–S5：写面白名单 / 上游冻结 / 服务 FC / 不越语义 / 不引推断当事实。任一不过 ⇒ 停手，不自行补全。

### 9.5 当前执行前门（未过不得进实现）

| 门 | 状态 | 说明 |
|---|---|---|
| W0 四锚齐备 + GN-004 无 HARD | `已闭合`（CP0） | T5 警示放行（HARD 0）；CP0 已闭 |
| 人类 `[V]` + Homura 固定 | `未闭合（[V] 已过；待 Homura）`（CP0b） | 固定前不得执行 |
| CP1 基线/契约 + 写面白名单 | `未闭合` | MB 可消费或不可判定；TX 契约冻结；IS-P0 场景模型 |
| 27 叶级七项 brief | `未补齐` | W1 派发前补齐（rules-7-a §八） |

### 9.6 重入禁止

- 不得把本 note 当规范性判据（判据见 `spec.md §三`）；
- 不得写 `current-note.md`（主线程专属）、不得写 `.eureka/.anchors/**` / `public/` / `modules/`；
- 不得自行宣称子支线或 F701-a 闭合；
- 不得把 `topology §十二` 推断层当事实（见 `spec.md §13.5`）。

---

## 十、最终汇报入口（Final Report Entry）

> 何时用：`INT` 通过（FC5）后、F701-a 声称"内部闭合"时、以及 `TAIL` 提醒 R14 时。**缺 `spec.md §十七` 章节 = 不得向人类宣告完成。**

### 10.1 汇报必须包含

1. **结论 + 三值总状态**（`已证明 / 未证明 / 当前不可判定`，三值不得混写）；
2. **三重语义状态**：TX / BP / IS / MB 四行，各挂至少一个独立证据；
3. **主张-证据-残余表**（模板见 `spec.md §17.2`）；
4. **意图对齐自证**：逐条回答 `spec.md §17.4` Q1–Q10，不得空答；
5. **人类需裁决项**：选择题（选项 + 影响 + 推荐），不是填空题；
6. **R14 尾巴**：状态 + 下一步；未跑则 F701-a 全局 = `当前不可判定`。

### 10.2 五类证明（缺一即报告不完整）

`spec.md §十八`：Contract proof / Behavior proof / Evidence proof / Integration proof / Human acceptance。每类给证据落点与判定。

### 10.3 落盘与留痕

- 人类唯一入口：`test_reports/f701a/final/**`（`F701-a_FINAL_REPORT.md|html` + `evidence_manifest.json` + `decision_register.md` + `unresolved_register.md`）；`test_reports/f701a/integration/**` 是证据层，不是第二报告；
- 本 note 只登记**入口与结论摘要**（PL 代写），不替代报告；
- 人类裁决记录、未证明/不可判定清单必须同报告一并落盘。

### 10.4 汇报者禁止

- 不把 MB 测量写成产品红/绿；不把"测试通过"当"意图对齐"；不隐藏未证明项；R14 未跑不写"全局闭合"。

---

## 十一、增强记录（v1.1 语义与意图对齐强化）

- **动机**：原 spec 太薄——新无上下文 subagent 无法对齐**穿透意图**，容易各自最优/局部最优/意图漂移；且没有明确"最终向人类汇报什么、如何自证语义与意图对齐"。
- **改动范围（只写三份）**：`spec.md`、`topology.md`、本 `note.md`。**未改** `checklist.md`、`tasks.md`、四个子支线文件、任何产品代码。
- **spec.md 增强**：§十三 读者契约（三档阅读 / 只读三份 / 顺序 / S1–S5 自检 / F-1…F-7 禁止推断 / 越读越偏信号）；§十四 穿透意图（一句话意图 / 三条论证 / 三重语义映射 / N1–N8 非目标 / 三种漂移形态）；§十五 意图对齐不变量（IA-1…IA-8 + 每子支线必答问题 + L-1…L-6 禁止项 + E1–E4 升级 + PL/主线程裁决）；§十六 优先序（硬/可协商 + P1–P5 + TX/BP/IS 裁决矩阵 + AD-1…AD-5 + 停手硬触发）；§十七 汇报契约（R1–R6 + 主张-证据-残余表 + 三值定义 + Q1–Q10 + 裁决项模板 + 汇报禁止）；§十八 自证框架（PR-1…PR-5 + 反自证五规则）；§十九 结构边界与提案（S-1…S-3，只提不改）。
- **topology.md 增强**：§十四 角色与裁决图；§十五 跨子支线接口表（I-01…I-06，含冻结门与意图对齐检查点）；§十六 报告/验收节点（RPT/ACC，不新增程序点）；§十七 反漂移检查点（挂既有 CP）；§十八 结构边界声明。
- **保留不变量**：三重语义（TX/BP/IS 为主，MB 薄测量支撑）；子支线代号 `MB/TX/BP/IS`；FC0–FC6；MIS-1/MIS-2；W0–W5；27 叶点；R14 尾巴；工程点计量。
- **状态**：本次为**规划增强，不宣称闭合**；三值、`[V]`、Homura、W1 均未改变。

### 11.1 v1.2 五路增强记录（2026-11-15）

| 路线 | 写面 | task_id | 关键增强 |
|---|---|---|---|
| 全局意图/人审 | `spec.md` / `topology.md` / `note.md` | `ses_e227db71bffeo3KCZTHhCAsMfh` | 读者契约、穿透意图、意图对齐不变量、反漂移、最终人类汇报契约、自证框架、角色/接口/RPT 节点 |
| TX | `subs/F701-a-TX/**` | `ses_e227da78affe3tj6yJMreRLfBJ` | 五态终止事务、字段表、scope/cascade、confirmedAt/fencing、错误码、叶级 brief、验证矩阵 |
| BP | `subs/F701-a-BP/**` | `ses_e227d9b60ffetuAmDiGrlFyM9U` | 字段处置词表、terminal additive、SSE/after_seq/active set、V3 默认方案、无双真相、叶级 brief |
| IS | `subs/F701-a-IS/**` | `ses_e227d8dccffeo7VTIDSAI36Hp6` | 场景对象模型、脏传播/提交预算、R1–R10 状态-only 判据、最小终态、迁移 M0–M4、N 扫描、叶级 brief |
| 证据/最终汇报 | `subs/F701-a-MB/**` + 主 `checklist.md` / `tasks.md` | `ses_e227d7b74ffeD0HWVxyIkhb161` | 最终验收矩阵、人类汇报包、evidence manifest、自证协议、反局部最优、CP5b/CP6、VERIFY/REPORT 任务 |

- **统一入口**：人类最终报告 = `test_reports/f701a/final/**`；`integration/**` 仅证据层。
- **CP0 状态**：T5 警示放行（HARD 0）；CP0 `已闭合`；人类 `[V]` 已过；待 Homura 固定（CP0b）。
- **并发写风险**：五路并行写不同文件；T3–T5 已做跨文件一致性复核，剩余为文字级 SOFT。

---

## 十二、变更区（append-only）

> v1（2026-11-15）：F701-a note 初版；三重语义冻结；子支线代号 `MB/TX/BP/IS`；四子支线共用 note/topology；R14 尾巴显式保留。
> v1.1（2026-11-15）：语义与意图对齐强化（只写 `spec/topology/note`）：新增 §九 新 subagent 重入指引、§十 最终汇报入口、§十一 增强记录；§二 补"本次增强"；§三 接续入口加"先读 §九"；原 §九 变更区顺延为 §十二。**未改** 三值、FC0–FC6、MIS、W0–W5、27 叶点、R14 尾巴。
> v1.3（2026-11-15）：五路增强整合；最终报告入口统一 `test_reports/f701a/final/**`；CP0 重新打开待 T3；note 仍仅 PL/主线程写。
> v1.3.1（2026-11-15）：术语统一——全部旧术语改为“契约”；人类 `[V]` 批准规划；待 Homura 固定，固定后等待人类指示再启动工程。
> v1.4（2026-11-21）：Homura 按人类指令追加 §十三「R17 现状对齐与追加任务」（只追加、不闭合、不改产品代码）；同步 `tasks.md §十一` 与 `FIXED.json` gen3。**未改** §一–§十二 旧结论、`spec.md`/`topology.md`/`checklist.md`、三值、FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴。
> v1.5（2026-11-21）：Homura 按人类最终裁决追加 §十四「人类裁决落账与现场还原计划」（H-UI-1..4 落账 + W1 只读事实核查 + P0–P6 只规划不执行 + 修复顺序/红线 + 人类待裁 + 锚点维护）；同步 `tasks.md §十二` 与 `FIXED.json` gen4。**未改** §一–§十三 旧结论（含 §13.5 待裁表原样保留）、`spec.md`/`topology.md`/`checklist.md`、三值、FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本、未改产品代码、未写 `current-note.md`**。
> v1.6（2026-11-21）：Homura 按人类最新裁决追加 §14.6「H-UI-5/6/7 裁决落账」——`H-UI-5`=接受 W1 事实核查结论（已启动/部分执行/未闭合，旧句=gen2 快照滞后保留不改写）；`H-UI-6`=P0 同 run 双路径、`real_pointer`/`dom_click` 独立字段分标签、报告分列、PASS 必注路径、不混算；`H-UI-7`=P5 child-stop 直接以 `D_total<300ms` 为门（n≥21；不得用 root-stop；不得降门），与 H-UI-4 暂缓 R17 性能分层不互替；同步 `tasks.md §12.6` 与 `FIXED.json` gen5。**append-only / 未改** §14.1 原内容与 §一–§十四 旧结论、`spec.md`/`topology.md`/`checklist.md`/四个子支线、`public/**`/`modules/**`（产品代码）/`current-note.md`、三值、FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。
> v1.7（2026-11-21）：Homura 按人类最终确认追加 §14.7「最终确认（编号与分层）」——**编号保留 §14.6/§12.6、不重排旧编号**（人类自主处理裁决）；**确认 H-UI-7（P5 历史 child-stop `D_total<300ms` 为门）与 H-UI-4（P6 产品性能暂缓）分层生效**；**不改 H-UI-5/6/7 原语义**（仅确认，不移门、不降门、不改判据）；同步 `tasks.md §12.7` 与 `FIXED.json` gen6。**append-only / 未改** §14.1/§14.6 原内容与 §一–§十四 旧结论、`spec.md`/`topology.md`/`checklist.md`/四个子支线、`public/**`/`modules/**`（产品代码）/`current-note.md`、三值、FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

> v1.8（2026-11-22）：Homura 按人类指令追加 §十五「最终 E2E / MDLT / P5 结果落账」——P5 KPI 门 PASS（n=21、D p50 207.3 / p95 258.6、identity 21/21、root-stop=0）+ A–F/F6 7/7 PASS + 工具调度（`tool.call` 先写 / 无固定上限 / 6·8 并行全落账）+ renderer 结构改造与默认开关 + GN-004 PASS_WITH_CAUTION（SOFT-A/B）；同步 `tasks.md §十三` 与 `FIXED.json` gen7。**append-only / 未改** §一–§十四 旧结论、`spec.md`/`topology.md`/`checklist.md`/四个子支线、`public/**`/`modules/**`（产品代码）/`current-note.md`；**F701-a 仍 `未闭合`**（仅 E2E+MDLT+P5 KPI 门通过）；未执行新样本。

> v1.9（2026-11-23）：Homura 按人类批准的重跑指令追加 §十六「R17-RERUN-V4 V16 结果与 P5 对照落账」——**R17 root-stop V16 = PASS**（valid_n 21/23；D_total p50 1179.6 / p95 1357.7 / min 841.6 / max 1358.4；identity 21/21=0.0ms（instrument_consistency）；max_node 全 10；真实指针 23/23；KPI DOM click=0；valid 全 `interrupted`；kernel dropout=0；10048/SHARD_DOWN 本 run 0 新增；wall 1482.9s/3600）；失败=`dom_flip_missing`×2（DOM succeeded 不计 stop）、`natural_completion=0`；**P5 canonical 不变**（child-stop n=21 p50 207.3 / p95 258.6），root/child 5.69×/5.25× 属 target/flow scope 差、**不判 P5 回归**，C2 same-stack n=0 = `cannot_compare`、C3 = `no_data`；运行时修复 `event_port._get`→keepalive（根因 WinError 10048 临时端口耗尽 + 246 孤儿 shard）；CMP8 独立复核 21/21 逐样本一致、与旧 V4/V6/V7/V8/V12/V13/V14/V15 case_id 交集 0（未拼旧样本）；环境已清场（R17 六口全空 / shard_worker=0 / Cherry 23333 pid 28632 未动 / 共享核桥未起）；同步 `tasks.md §十四` 与 `FIXED.json` gen8。**append-only / 未改** §一–§十五 旧结论、`spec.md`/`topology.md`/`checklist.md`/四个子支线、`public/**`/`modules/**`（产品代码）/`current-note.md`；**F701-a 仍 `未闭合`**（V16 PASS 仅限「R17 root-stop KPI 重跑」）；未执行新样本。

> v2.0（2026-11-24）：Homura 按人类闭合指令追加 §十七「program-level 闭合」——状态`已闭合（program-level, human directive 2026-11-24）`；W1（已启动 / 部分执行）/ TX / BP / IS / R14 尾巴 / closeout ledger（total 52 / blocking 25，`STILL_NOT_ELIGIBLE` 原值保留）等转 **accepted residual**（接受 ≠ 已修复）；同步 `tasks.md §十五` 与 `FIXED.json` gen8→9。**append-only / 未改** §一–§十六 旧结论（含全部「未闭合」原句）、`spec.md`/`topology.md`/`checklist.md`/四个子支线、`public/**`/`modules/**`/`current-note.md`；**未宣称技术全绿**。

---

## 十三、R17 现状对齐与追加任务（2026-11-21；append-only；不闭合）

> **性质**：Homura 依据人类 2026-11-21 指令，对 F701-a 固定锚点做**现状对齐 + 追加任务**。本节**只追加**：不修改 §一–§十二 旧结论，不改 `spec.md` / `topology.md` / `checklist.md`，不写产品代码 / `public/` / `current-note.md`（main-thread 专属），**不将 F701-a 标为闭合**。数字均引自只读报告原文；未复核项标 `当前不可判定`。
> **只读来源**：`test_reports/r17_ui_falsify/{REPORT.md,MATRIX.json}`（2026-11-21）、`test_reports/r17_historical/REPORT.md`（2026-11-21）、`test_reports/r17_clean2/REPORT.md`（2026-11-20）、`test_reports/r17_notify/REPORT.md`（2026-11-20）、`current-note.md`、`.trae/specs/r16_6-dtotal-ddom-causal/spec.md`。

### 13.1 现状对齐（事实层）

| 项 | 现状 | 依据 |
|---|---|---|
| F701-a 三值 | **`未闭合`**（不得宣称产品有效 / 全局闭合 / 端到端有效） | 本节；§二；`current-note.md` 2026-11-15 / 11-17 |
| W1 / 规划执行 | **固定副本（gen2，11-16 冻结）记「W1 未启动」；全局现状记 W1 已启动且部分执行**。两处不一致，登记为**固定副本状态滞后**，**不修改旧结论** | 本 note §二；`current-note.md` 2026-11-15（`F701-a-PL=ses_e21f131a1ffekz9xVa5z8pNjWm`，MB/TX-1/IS-P0 三线并行）+ 2026-11-17（TX-3/4A/5/6/7、BP-2/3/7/8 等「完成未闭合」） |
| R14 尾巴 | **未跑** | §八；`current-note.md` |
| 启动 / 资源 / MDLT 修复 | start_dev / launch 已多轮修复（2026-11-20 startup 修复；2026-11-21 P1/P2 缺陷 D1–D6）；**这不是产品端到端有效的证据** | `current-note.md` `status_20261120_startup` / `status_20261121_startup_defects` |
| R17 `D_total` | **不能当产品结论**：本轮 UI-Falsify 明示不测量 / 不引用 KPI；clean2 `n=9<21`、notify `n=1<3`；`recipe_unknown` 诊断级 | `r17_ui_falsify §5`；`r17_clean2 §5/§12`；`r17_notify §3/§7` |
| root-stop vs 历史 child-stop | **不是同一流程**：root-stop = 输入栏 pause / stop-all 臂（树门 `node_count≥10`）；历史 child-stop = 集群树四步（gate `node≥4`）。**不得混用** | `r17_historical §1/§5`；`r17_clean2 §2` |
| root-stop 1002 / 1016 | **不可用于历史 child-stop 验收**：1002.5 为 clean2 p50（root 臂），1016.9 为 notify nf-007（root 臂） | `r17_clean2 §4`；`r17_notify §3`；`r17_historical §5` |

### 13.2 UI / Falsify 矩阵（2026-11-21，`r17_ui_falsify`；诊断级）

- **A 普通 UI**：**FAIL**。A8/A9/A10 真实指针点击后 **19.37–19.70s** 回合仍 `completed`（`terminal_delta_ms` 19701/19606/19372，`pointer_trusted_n=2`）；A6/A7 真实指针 **18s 无 terminal**，随后 DOM `button.click()` 在 **+0.20 / +0.21s** 产生 `interrupted`（对照）。
- **B 集群树四步**：**PASS（有缺陷）**。B1/B3/B9 四步（节点 → terminate → modal → confirm）全 `true`，confirm→kernel `interrupted`（+20/+28/+11ms）；但 `[data-cluster-node]` ownRect **0×0**，真实指针命中绝对定位的子 SVG（`inAnchor=true`）；B7 内核 `completed` **早于 confirm 208ms**、`interrupt_id=null` → 独立复核改判 **UNDECIDABLE**（假 PASS）。
- **C root 读取失败**：**FAIL（有失败事实）**。UI 显示「读取失败: Agent session history unavailable: fetch-error」；根因链 = **核会话生命周期 / 核重启 → 主进程 GetHistory fetch 502**；`agents.db` 行存在但 root 映射指针空（`kernel=""`，投影滞后）；**不是 UI 空态、不是 agents.db 行丢失**；UI 失败提示诚实。
- **D 核 / 桥 / agents.db / UI**：**FAIL**。同一终止 child：核 `/session/:id/state` **200** 且 event/seq 与核 truth 逐项一致，桥 `/api/session/:id/state` **503**（D1b/D4/D5）；核重启后历史会话核 / 桥均 **404**；UI DOM 与核终态语义一致，但 `data-run-id=null`（UI runId 未投影）。**桥层不适配，UI 不是主因**。
- **MDLT 手法**：大量 DOM `.click()` 可点击 **0×0** 锚点、绕过真实指针命中检验；`SVGElement.click()` 不存在。⇒ **真实指针为必要主路径，DOM click 仅对照**（本批已改）。

### 13.3 历史 child-stop 数据与口径校正

- **4 个 valid（PASS）**：`445.5 / 556.3 / 436.2 / 390.3 ms`；**p50 = 440.9**、p95 = 539.7、min = 390.3；**`<300ms` = 0/4 未达**；**n=4 < 21 = BLOCKED**（`r17_historical §3`）。
- **口径校正（重要）**：`36.0ms` 是 **`D_DOM`**，**不是 `D_total`**；R13.5c（R13 家族）`D_total = 352.1`。依据 `.trae/specs/r16_6-dtotal-ddom-causal/spec.md:25`（「R13.5c `D_DOM 36.0 / D_total 352.1`」）。
- **禁止**：把 36ms 当 `D_total`；把 root-stop 的 1002/1016 当 child-stop 历史验收；把本批诊断级样本当正式 KPI。

### 13.4 人类观察记录（原文级线索；未独立复核；不作产品判据）

> 来源 = 人类 2026-11-21 本轮指令 / 中枢观察。以下仅登记为**待刺探线索**，对应 `tasks.md §十一`。

1. MDLT 多次在子会话已经完成后才去点终止，导致没有可终止目标。
2. MDLT 多次在多个委派分叉中点击某个子委派，但不确定剧本是否如此；若目标是整个会话终止，则子委派终止不是同一语义。
3. MDLT 多次点击终止时，集群树 UI 直接显示 `读取失败: Agent session history unavailable: fetch-error`。
4. 历史正常流程（节点 → 详情 → 终止 → 确认）在 R13 看过；最近 root-stop 轮次没有该流程，**不能把两者当同一测量口径**。

**判读**：第 1/2 条指向「终止目标与语义错配」——须先证 busy child 存在且目标语义明确（`ADD-R17-01/02/06`）；第 3 条指向核 / 桥 / 主进程读取链（`ADD-R17-04/05`）；第 4 条为 root-stop 与 child-stop 口径分离的直接人类证词（与 §13.1/§13.3 一致）。

### 13.5 修复规划（排序 / 验收；仅规划）

1. **先修桥 / 核适配（D 组）与 root 502/404（C 组）**——否则 UI 结果不可用（`ADD-R17-04/05`）。
2. **再修集群树 hit-area 0×0 与真实指针命中（B 组）**（`ADD-R17-03`）。
3. **再修普通 UI 真实指针停止（A 组）**（`ADD-R17-02`）。
4. **MDLT 手法统一**为真实指针 + busy 四步；DOM click 只作对照（`ADD-R17-01`）。
5. **历史 child-stop n≥21**；通过后再重定 R17 性能目标（`ADD-R17-06/07`）。

**红线（任一即不得合流）**：不得以降低 gate、伪造样本、改历史数据、把 root-stop 当 child-stop 为代价；不得在桥 / 核未修前把 UI 结果当产品结论。

**人类裁决项（四选择题）**：

| ID | 问题 | 选项（单选） |
|---|---|---|
| `H-UI-1` | 真实指针是否为唯一主路径？ | A 唯一主路径（DOM click 仅对照）/ B 双路径均可 / C 其他（说明） |
| `H-UI-2` | 集群树 root 读取失败是否归核 / 桥？ | A 归核会话生命周期 + 主进程 GetHistory / B 归桥 / C 归 UI / D 当前不可判定 |
| `H-UI-3` | child-stop 与 session-stop 哪个是验收语义？ | A child-stop / B session-stop（root-stop）/ C 两者分列不同 KPI / D 其他（说明） |
| `H-UI-4` | 是否暂缓 R17 性能直到端到端恢复？ | A 暂缓 / B 并行但标注诊断级 / C 继续 |

### 13.6 本次写面 / 哈希 / 回滚

- **改动文件（仅 3 个）**：本 `note.md`（追加本节 + §十二 一行变更记录）、`tasks.md`（追加 §十一 + §十 一行变更记录）、`FIXED.json`（gen2 → gen3 manifest 同步）。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**` / 产品代码 / `current-note.md`。
- **回滚**：改前快照 = `test_reports/f701a/review/r17_status_align_20261121/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen2 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen2。
- **角色 / 纪律留痕**：本任务为单写面（仅 3 文件）、无组级共享产物 ⇒ 按 G0「中层 → 叶收缩」直接攻坚（理由：单一 write-surface；保留：固定锚点纪律与三值；集群影响：无；预期收敛：一次写入）。本中层自身已加载 G0 / popper-sword / popper-sword-coding；未 spawn 子代理（无需要外置的独立判决）；未改任何产品代码。
- **校验**：`anchor_validate` 对 `note.md` / `tasks.md` = **PASS / block=0 / warn=2（AH-MISSING legacy carrier，与 gen2 同口径）**；输出 `test_reports/f701a/review/r17_status_align_20261121/anchor_validate.json`。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴。

---

## 十四、人类裁决落账与现场还原计划（2026-11-21；append-only；不闭合）

> **性质**：Homura 依据人类 2026-11-21 最终裁决，对 F701-a 固定锚点做**裁决落账 + 现场还原计划追加**。本节**只追加**：不改 §一–§十三 旧结论（§13.5 的“待裁决”表原样保留），不改 `spec.md` / `topology.md` / `checklist.md`，不写产品代码 / `public/` / `current-note.md`，**不将 F701-a 标为闭合**，**不执行任何样本**。
> **只读来源**：`test_reports/r17_ui_falsify/REPORT.md`（2026-11-21）、`test_reports/r17_historical/REPORT.md`（2026-11-21）、`current-note.md`（2026-11-15 / 11-17 条）、`test_reports/f701a/**`（11-16~11-17 产物）、`.eureka/specs/F701-a/tasks.md`（§11.32–§11.35）。
> **纪律**：先布探针后判定；红归因锚三件套（缺陷栈 / 日志行 / 状态快照）；**不得把探测候选写成结论**；未取证项标 `当前不可判定`。

### 14.1 A. 裁决落账

#### 14.1.1 H-UI-1 = 真实指针 + DOM 双路径（分列，不混合）

- **裁决**：两条路径**都跑**；**必须分列 / 分标签**，**不得混合**。
- **定位**：**真实指针 = 用户路径**（主）；**DOM `click()` = 程序化对照 / 补充**。
- **硬约束**：任何 `PASS` **必须注明路径**（`real_pointer` / `dom_click`）；未注明路径的 PASS **无效**；把两路径汇总成一个 PASS **无效**。
- **对应 §13.5 裁决项**：`H-UI-1` = **B（双路径均可）**，并附加上述分列纪律（不是“任选一条即可”）。
- **口径变化**：§13.2/§13.5 的“真实指针为唯一主路径（DOM click 仅对照）”按本轮裁决**改为双路径并列、分列输出**；DOM click 仍**不得**用 0×0 锚点绕过命中检验。

#### 14.1.2 H-UI-2 = 不预判 root 读取失败归因（evidence-first，暂不归因）

- **裁决原文（逐字语义）**：“我怎么知道 root 读取失败的归因怎么定？肯定是刺探之后根据实验结果归因……实事求是还原真实现场，然后根据暴露出来的局面，修到端到端好使为止。”
- **落账**：root 读取失败归因 = **`当前不可判定`**；**由 `ADD-R17-04` 刺探后定**；**不得**写成核 / 桥 / UI 任一已定。
- **对应 §13.5 裁决项**：`H-UI-2` = **D（当前不可判定）**，并附 evidence-first 程序（先取证、后归因）。
- **口径降格（不改旧行，登记新口径）**：§13.2 C 行 / D 行中“根因链 = 核会话生命周期 / 核重启 → 主进程 GetHistory 502”“桥层不适配，UI 不是主因”等表述，按 H-UI-2 **降格为“待刺探候选（hypothesis）”**，**不作归因结论**，以本节为准。§13.3 的数据口径校正不受影响。

#### 14.1.3 H-UI-3 = child-stop 为 KPI；session-stop 另列

- **裁决**：**child-stop 为 KPI**；历史流程 = 节点 → terminate → modal → confirm（`t_decide = confirm`）。
- **分离**：**session-stop（root-stop）另列**，**不与 child-stop 混合**汇总、互借样本或互相换算。
- **对应 §13.5 裁决项**：`H-UI-3` = **C（两者分列不同 KPI）**，其中 child-stop 为验收 KPI。
- **硬约束**：root-stop 的 `1002 / 1016 ms` **永不作** child-stop 验收值；child-stop `n<21` 一律 `BLOCKED(n<21)`（不得外推）。

#### 14.1.4 H-UI-4 = 暂缓 R17 性能

- **裁决**：**暂缓 R17 性能**；先修端到端链；**全链稳定后**才恢复性能。
- **硬约束**：链未恢复前，**不得**用 root-stop `1002 / 1016` 判产品性能；**不得**以 `<300ms` 作为当前门（`<300ms` 仅在全链可信后再谈）。
- **对应 §13.5 裁决项**：`H-UI-4` = **A（暂缓）**。

#### 14.1.5 W1 事实核查（只读；结论 = 已启动 / 部分执行 / 未闭合）

- **核查对象**：固定副本 §二 / §九 / `tasks.md §九` 记“W1 未启动”，与全局现状是否一致。
- **只读证据**：
  1. `current-note.md` 2026-11-15 条：`F701-a-PL` = `ses_e21f131a1ffekz9xVa5z8pNjWm`，`MB` / `TX-1` / `IS-P0` 三线并行起步（W1 已启动）。
  2. `current-note.md` 2026-11-17 条：`TX-3/4A/5/6/7`、`BP-2/3/7/8`、adapter map 等“完成未闭合”；`V2` 落地包 MANIFEST 1.1.0；`E4b` live r5 2048 收敛。
  3. `test_reports/f701a/**`：`p0/` `tx/` `bp/` `is/` `integration/` `closeout/` `ops/` `s0601_w17_run_start_seq/` 均有 **2026-11-16 ~ 11-17** 产物（该窗口文件计数 8080）。代表性：`tx/V2_LANDING_PACKAGE/MANIFEST.json`、`bp/bp_runseq_w17_20261117/README.md`、`integration/int_w17_20261116/INT_W17_GATE_A_PRIME.md`、`s0601_w17_run_start_seq/evidence/finish_20261117/post_state.json`。
  4. `closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.json`（2026-11-17）：`items.total=52`、`blocking=25`、`closeout_input_verdict=STILL_NOT_ELIGIBLE`、`max_blocker = "R14 W21 spec violation (no_retry) + observed FAIL/UNDECIDABLE; R14 has no compliant successful campaign; F701-a cannot be closed"`。
  5. 源 `.eureka/specs/F701-a/tasks.md`（78,028B）已含 §11.32–§11.35 波次台账（W18/W19/W20/W21，含实际 `task_id`），显著大于固定副本 `tasks.md`（23,869B）。
- **结论**：**W1 = 已启动 / 部分执行 / 未闭合**。固定副本“W1 未启动” = **冻结期（gen2）快照滞后**，**不是事实**。
- **处置**：**不按偏好重写历史**——旧句保留原样；本节登记“固定副本滞后”与事实结论。**不得**据此宣称 W1 完成或 F701-a 闭合（ledger = `STILL_NOT_ELIGIBLE`；R14 无合规成功 campaign）。

### 14.2 B. 现场还原计划（P0–P6；只规划，不执行）

> **总纪律**：每阶段**先布探针 → 采证 → 再判定**；真实指针 / DOM 对照**分列**；**3 each 红先证**（每条判据先证明“能红”再用于判绿）；探测结果只产**异常候选**，结论须过红归因锚三件套。

| 阶段 | 目标 | 路径要求 | 核心判据 | 样本 | 前置门 / 回退 | 证据落点（拟） |
|---|---|---|---|---|---|---|
| **P0** | 手法冻结 + 基线现场 | 真实指针 + DOM 双路径**分列** | busy child 存在（`busy_at_click=true`）；四步 UI 证据逐项可见（节点 / terminate / modal / confirm）；`t_decide=confirm`；**双路径各 3 案红先证**（先证判据能红） | 各 ≥3 案 + 3 反事实 RED | 前置=栈 ready + provider 绑定；回退=`BLOCKED(infra)`，不得降门 | `test_reports/r17_add_r17_01/**` |
| **P1** | root 读取失败（**只取证，不归因**） | 只读探针 | 四层只读记录：**核会话生命周期 / 核重启 / 主进程 GetHistory / 桥 state**；区分“映射指针空（投影滞后）”与“UI 空态”；**先取证后归因** | 各侧 ≥3 案 | 前置=隔离核可受控重启（人类授权）；回退=只读复现，不改产品；**不预设结论** | `test_reports/r17_add_r17_04/**` |
| **P2** | 桥 state 适配 | 只读 + 对照 | 三案：**核 `/session/:id/state`=200** / **桥 `/api/session/:id/state`=503** / **核重启后核/桥=404**；判定桥路由 / 语义投影 / 生命周期 | ≥3 案 | 同 P1；回退=保留 503/404 证据，不改桥 | `test_reports/r17_add_r17_05/**` |
| **P3** | 集群树 | 真实指针 + DOM 对照 | 修 `[data-cluster-node]` ownRect **0×0**；真实指针命中 anchor 本身；详情 / terminate / modal / confirm；四步全 true；confirm→kernel `interrupted` | ≥3 案 | 前置=P0 手法冻结；回退=恢复旧 hit-area，登记 `current_undecidable` | `test_reports/r17_add_r17_03/**` |
| **P4** | 普通 UI 停止 | 真实指针 + DOM 对照 | 3 案真实指针停止；记录 click→terminal Δ、`pointer_trusted_n`、`abort_evidence.real_pointer_abort` | 3 案 | 前置=P0；回退=`BLOCKED(infra)` | `test_reports/r17_add_r17_02/**` |
| **P5** | 历史 child-stop | 真实指针（主）+ DOM（对照） | **同栈同树串行**；confirm → 目标终态 DOM；`D_total`；**child-stop 为 KPI**；**不混 root-stop** | **n≥21 valid** | 前置=P0/P3 通过 + `EUREKA_LEASE_TTL_MS=180000` + busy 窗稳定；回退=`BLOCKED(n<21)`，不得外推 | `test_reports/r17_add_r17_06/**` |
| **P6** | R17 性能恢复 | 按 P5 基线 | **仅在全链稳定后**启动：桥/核 200、root 读取 ok、真实指针停止可靠、child-stop n≥21；先指标可信，再谈 `<300ms` | 按 n≥21 基线 | 前置=P0–P5 全链稳定证据；回退=继续诊断级，不重定 KPI | `test_reports/r17_add_r17_07/**` |

### 14.3 C. 修复顺序与红线

**修复顺序（不得越序抢修下游）**：

1. **桥 / 核 / root**（先证后修；P1→P2）；
2. **集群树 hit-area**（P3）；
3. **普通 UI**（P4）；
4. **MDLT 双路径统一**（P0 冻结、P3/P4 复验）；
5. **child-stop n≥21**（P5）；
6. **性能**（P6；全链稳定后）。

**红线（任一即不得合流 / 不得采信）**：

1. **不降 gate**（不因样本难等而放宽窗口、判据或合格线）；
2. **不伪造样本**（不补造 case、不改 `result.json` / manifest）；
3. **不改历史数据**（不改旧报告、旧 sha、旧样本）；
4. **不把 root-stop 当 child-stop**（1002 / 1016 不得进 child-stop KPI）；
5. **不混合真实指针 / DOM 路径**（必须分列分标签；PASS 必注明路径）；
6. **不预判 root 归因**（H-UI-2：先证后归因，未证即 `当前不可判定`）。

### 14.4 D. 人类待裁

- **已裁（不再开）**：`H-UI-1` = B（双路径、分列）/ `H-UI-2` = D（暂不归因，evidence-first）/ `H-UI-3` = C（child-stop 为 KPI，session-stop 另列）/ `H-UI-4` = A（暂缓性能）。
- **新增待裁（3 项，均为选择题；无必要不扩项）**：

| ID | 问题 | 选项（单选） | 影响 |
|---|---|---|---|
| `H-UI-5` | W1 只读事实核查结论是否接受？ | A 接受（W1 = 已启动/部分执行/未闭合；旧“未启动”= 固定副本滞后）/ B 不接受（说明需补证的项）/ C 暂缓（保持 `当前不可判定`） | 决定固定副本状态口径是否以此为准 |
| `H-UI-6` | P0 双路径是否允许同一 run 并列出报告？ | A 允许同 run 并列、分标签输出 / B 必须分两次独立 run / C 其他（说明） | 决定 P0 证据目录与判据组织 |
| `H-UI-7` | P5 child-stop 验收门槛如何定？ | A 直接以 `D_total<300ms` 为门 / B 先建 n≥21 基线，再据基线与口径请示定门 | 决定 P5 是否在基线前就有硬门 |

### 14.5 E. 锚点维护

- **改动文件（仅 3 个）**：本 `note.md`（§十二 追加 v1.5 一行 + 本节 §十四）、`tasks.md`（§十 追加一行 + §十二）、`FIXED.json`（gen3 → gen4 manifest 同步）。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**` / 产品代码 / `current-note.md`。
- **sha256（改前 → 改后）**：`note.md` `60b836e0…→5273e39c…`；`tasks.md` `3c87543e…→4d64a113…`；`FIXED.json` `030dfa4c…→776a6d2c…`。完整值见 `FIXED.json.gen4_sync.hashes` 与 `test_reports/f701a/review/r17_human_ruling_20261121/gen4_sha256.txt`。
- **回滚**：改前快照 = `test_reports/f701a/review/r17_human_ruling_20261121/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen3 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen3。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注（legacy carrier 无 header 的 `AH-MISSING` 与 gen3 同口径）；输出 `test_reports/f701a/review/r17_human_ruling_20261121/anchor_validate.json`。
- **角色 / 纪律留痕**：本任务为**单写面（仅 3 文件）**、无组级共享产物；**锚点写入权为 Homura 专属**（执行者不写锚点）⇒ 按 G0「中层 → 叶收缩」直接攻坚，**不 spawn 写锚点子代理**（委派会把锚点写权交给非授权执行者，净收益为负）。理由：单一 write-surface；保留：固定锚点纪律与三值；集群影响：无；预期收敛：一次写入。本中层自身已加载 G0 / popper-sword / popper-sword-coding；只读核查为主线程脚本脚手架审计，未触发产品写。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

---

### 14.6 H-UI-5/6/7 裁决落账（人类指令编号 §14.2；append-only；2026-11-21；不闭合）

> **编号登记**：人类 2026-11-21 指令将本块标为「§14.2」。因 §14.2 已被「B. 现场还原计划（P0–P6）」占用，为守 append-only 与既有编号不被改写，本块落为 **§14.6**，语义即指令所指的「H-UI-5/6/7 裁决落账」。**§14.1 原内容（H-UI-1..4 + W1 事实核查）逐字保留，不改。**
> **性质**：本轮只落账 H-UI-5/6/7 三项裁决；不执行样本、不改产品代码、不写 `public/` / `current-note.md`、**不将 F701-a 标为闭合**。

#### 14.6.0 覆盖 / 不覆盖关系（先明确边界）

| 项 | 覆盖（本块生效） | 不覆盖（保持原状） |
|---|---|---|
| `H-UI-5` | W1 状态口径定为「已启动 / 部分执行 / 未闭合」；人裁**接受** §14.1.5 只读核查结论 | 不改 §14.1.5 结论；不改 §二/§九/`tasks §九` 旧句「W1 未启动」（保留原样，登记为 gen2 快照滞后）；不改任何 historical conclusion；不宣称 W1 完成 |
| `H-UI-6` | P0 允许**同一 run** 内双路径并列，但 `real_pointer` / `dom_click` 各**独立字段/标签**、报告**分列**、**不得混算**；PASS 必注路径 | 不放宽 H-UI-1「必须分列、不得混合」；不改变 §14.2 P0 行其余判据（四步可见、`t_decide=confirm`、双路径各 3 案红先证） |
| `H-UI-7` | P5 验收门 = child-stop 历史流程 `D_total<300ms`；n≥21；<300=PASS / ≥300=FAIL | 不覆盖 H-UI-4「暂缓 R17 性能」——`<300ms` 作为 **P5 历史 child-stop 验收门**，不等于恢复 R17 产品性能门（P6 仍须全链稳定）；不改 §14.1.4；不降门槛、不得用 root-stop |

**与既有条目的口径张力（显式登记，不改旧行）**：§14.1.4（H-UI-4）记「不得以 `<300ms` 作为当前门（`<300ms` 仅在全链可信后再谈）」。H-UI-7 将 `<300ms` 明确为 **P5 历史 child-stop 验收门**。二者分层不互替：H-UI-4 管 **R17 产品性能（P6）暂缓**；H-UI-7 管 **P5 历史流程验收**。§14.2 P5 行「`D_total`…child-stop 为 KPI」由 H-UI-7 落实为 `D_total<300ms` 硬判据（原行文字不改）。

#### 14.6.1 H-UI-5 = 接受 W1 事实核查结论（W1 = 已启动 / 部分执行 / 未闭合）

- **裁决**：`H-UI-5` = **A（接受）**。接受 §14.1.5 只读事实核查结论：**W1 = 已启动 / 部分执行 / 未闭合**。
- **固定旧句处置**：固定副本 §二 / §九 / `tasks.md §九` 记「W1 未启动」= **冻结期（gen2）快照滞后**，**不是事实**；**旧句保留原样，不改写**（不按偏好重写历史）。
- **不覆盖**：不改 §14.1.5 结论、不改 historical conclusion；**不得**据此宣称 W1 完成或 F701-a 闭合（ledger = `STILL_NOT_ELIGIBLE`；R14 无合规成功 campaign）。

#### 14.6.2 H-UI-6 = P0 双路径同 run、分标签、不混算

- **裁决**：`H-UI-6` = **A（允许同一 run 并列、分标签输出）**。在 **同一栈 / 同一树 / 同一输入** 下，`real_pointer` 与 `dom_click` 可在 **同一 run** 内并列采集。
- **硬约束**：
  1. 两条路径各自使用 **独立字段 / 独立标签**（`real_pointer` / `dom_click`），**不得合并为单一 PASS**、**不得混算**有效样本数或 KPI；
  2. 报告**分列**输出（各路径独立行 / 列）；
  3. 任何 `PASS` **必须注明路径**；未注明路径的 PASS **无效**；
  4. DOM `click()` 仍为程序化对照，**不得**用 0×0 锚点绕过命中检验。
- **对应关系**：`H-UI-6` 承接 `H-UI-1`（双路径分列），细化为 P0「同 run 允许、但仍分标签」；不改 H-UI-1。

#### 14.6.3 H-UI-7 = P5 直接以 `D_total<300ms` 为门（child-stop 历史流程）

- **裁决**：`H-UI-7` = **A（直接以 `D_total<300ms` 为门）**。
- **适用流程 / 口径**：
  1. 对象 = **child-stop 历史流程**（节点 → terminate → modal → confirm，`t_decide=confirm`）；**不得用 root-stop**；
  2. 样本 = **n≥21 valid**（不足即 `BLOCKED(n<21)`，不得外推）；
  3. 判定 = `D_total<300ms` 为 **PASS**，`D_total≥300ms` 为 **FAIL**；
  4. **不得降低门槛**（不因样本难等放宽到 `<300ms` 以外，不改判据）。
- **对应关系**：将 §14.2 P5 行的「`D_total`…child-stop 为 KPI」**落实为** `D_total<300ms` 硬判据（不改 §14.2 原行文字，语义补充登记于此）；与 H-UI-4（暂缓 R17 性能）分层不互替（见 §14.6.0）。

#### 14.6.4 本次写面 / 哈希 / 回滚（gen5）

- **改动文件（仅 3 个）**：本 `note.md`（§十二 追加 v1.6 一行 + 本节 §14.6）、`tasks.md`（§十 追加 v1.6 一行 + §12.6）、`FIXED.json`（gen4 → gen5 manifest 同步）。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（含产品代码）/ `current-note.md`；**未执行任何样本**。
- **回滚**：改前快照 = `test_reports/f701a/review/r17_hui567_ruling_20261121/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen4 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen4。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注（legacy carrier `AH-MISSING` 与 gen2–gen4 同口径）；输出 `test_reports/f701a/review/r17_hui567_ruling_20261121/anchor_validate.json`。
- **角色 / 纪律留痕**：单写面（仅 3 文件）、无组级共享产物；锚点写入权为 Homura 专属 ⇒ 按 G0「中层 → 叶收缩」直接攻坚，**不 spawn 写锚点子代理**（委派会把锚点写权交给非授权执行者，净收益为负）。本中层自身已加载 G0（Zero/lelouch）/ popper-sword / popper-sword-coding；只读核查为主线程脚本脚手架审计，未触发产品写。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

---

### 14.7 最终确认（编号与分层；人类 2026-11-21；append-only；不闭合）

> **性质**：本节为人类对 §14.6「H-UI-5/6/7 裁决落账」块的**最终确认**。**只确认、不改判据**：确认编号处置与 H-UI-7/H-UI-4 分层生效；原 §14.6 全文（含 H-UI-5/6/7 语义）逐字保留、不改写；不执行样本、不改产品代码、不写 `public/`/`current-note.md`、**不将 F701-a 标为闭合**。

#### 14.7.1 编号处置（人类自主处理 = 保留 §14.6/§12.6，不重排旧编号）

- **人类裁决**：H-UI-5/6/7 编号「自主处理，没有歧义即可」⇒ 采用 **保留 note §14.6 / tasks §12.6**，**不重排既有编号**。
- **依据**：§14.6/§12.6 系 gen5 为守 append-only 而为「人类指令编号 §14.2/§12.2」落的替代编号（§14.2/§12.2 已被既有小节占用，原文不改）；本确认**确认该替代编号成立**，不再迁回 §14.2/§12.2。
- **不覆盖**：§14.1/§14.2–§14.5 原编号与内容逐字保留；不重写任何历史标题。

#### 14.7.2 H-UI-7 与 H-UI-4 分层生效（确认）

| 项 | 门域 | 状态 | 判据（原样，不降门） |
|---|---|---|---|
| `H-UI-7` | **P5 历史 child-stop 验收门** | **生效** | child-stop 四步（`t_decide=confirm`）；n≥21；`D_total<300ms`=PASS / `≥300ms`=FAIL；**不得用 root-stop** |
| `H-UI-4` | **P6 R17 产品性能** | **暂缓（仍暂缓）** | 全链可信后再谈产品性能；本轮不改、不恢复 R17 性能门 |

- **分层不互替**：H-UI-7 的 `<300ms` 只作 **P5 历史流程验收门**，**不等于**恢复 R17 产品性能门（P6 暂缓不变）；**不得**以 P5 通过替代 P6 结论，**也不得**以 P6 暂缓否定 P5 验收。
- **root-stop 排除**：P5 门**仅**用 child-stop 历史流程；root-stop（历史 clean2 p50 1002.5 / notify 1016.9 等）**不进入** P5 门，`ADD-R17-06` 验收亦不含 root-stop。

#### 14.7.3 不改 H-UI-5/6/7 原语义（确认）

- 本确认**仅确认**分层与编号，**不改** §14.6.1（H-UI-5 = 接受 W1 事实核查结论）/ §14.6.2（H-UI-6 = P0 同 run、分标签、不混算）/ §14.6.3（H-UI-7 = P5 `D_total<300ms` 门）之原语义。
- 不宣称 W1/F701-a/产品/全局/端到端闭合；三值仍 `未闭合`。

#### 14.7.4 本次写面 / 哈希 / 回滚（gen6）

- **改动文件（仅 3 个）**：本 `note.md`（§十二 追加 v1.7 一行 + 本节 §14.7）、`tasks.md`（§十 追加 v1.7 一行 + §12.7）、`FIXED.json`（gen5 → gen6 manifest 同步）。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（含产品代码）/ `current-note.md`；**未执行任何样本**。
- **回滚**：改前快照 = `test_reports/f701a/review/r17_hui_final_20261121/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen5 manifest 一致）；回滚 = 还原三文件并将 `FIXED.json` 回 gen5。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注（legacy carrier `AH-MISSING` 与 gen2–gen5 同口径）；输出 `test_reports/f701a/review/r17_hui_final_20261121/anchor_validate.json`。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

---

## 十五、最终 E2E / MDLT / P5 结果落账（2026-11-22；append-only；不闭合）

> **性质**：Homura 依据人类 2026-11-22 指令，把 **F701-a 最终 E2E / MDLT / P5** 已发生结果 append 到固定锚点。本节**只登记事实与证据路径**：不改 §一–§十四 旧结论、不改 `spec.md` / `topology.md` / `checklist.md`、不改四个子支线文件，不写 `public/**` / `modules/**`（产品代码）/ `current-note.md`，**不关闭 F701-a、不宣称 F701-a / 产品 / 全局 / 端到端闭合**。
> **取证方式**：抽读 `test_reports/f701a/p5_20261121_final/{REPORT.md,samples.jsonl,runs/finalize-035511/p5-final/{result.json,summary.json}}`、`test_reports/f701a/e2e_final_20261122/REPORT.md`、`test_reports/f701a/e2e_backend_20261121/{TOOL_PROBE_6_REPORT.md,TOOL_SCHED_REPORT.md,A_MAIN_STALL_REPORT.md,EXECUTION_REPORT.md}`、`test_reports/f701a/p5_20261122_renderer/REPORT.md`，以及产品源码中的回滚开关（只读）。数字逐项引自报告原文；未复核项标 `当前不可判定`。

### 15.1 三值边界（先写结论边界）

| 项 | 三值 | 依据 |
|---|---|---|
| F701-a（整体） | **`未闭合`** | W1 / TX / BP / IS 未闭（§14.1.5、§14.6.1）；R14 尾巴未跑；closeout ledger `STILL_NOT_ELIGIBLE`（total 52 / blocking 25，§14.1.5 引） |
| 「E2E + MDLT + P5 KPI 门」 | **通过（限缩口径）** | §15.2–§15.5；仅此三门，不推导 F701-a / 产品 / 全局 / 端到端闭合 |
| 可再次重跑 R17 | **是** | P5 PASS（`p50=207.3 / p95=258.6`，§15.2；`REPORT.md §5`） |
| P6 R17 产品性能 | **仍暂缓** | H-UI-4 不变（§14.1.4 / §14.7.2）；P5 通过不替代 P6 |

### 15.2 P5 KPI 门（child-stop n≥21；终局）

> 证据：`test_reports/f701a/p5_20261121_final/REPORT.md`、`samples.jsonl`（22 行）、`runs/finalize-035511/p5-final/{result.json,summary.json}`（`--finalize` rc=0；`verdict=PASS`；`reason=p50_p95_below_300ms(p50=207.3,p95=258.6)`）。

| 项 | 值 |
|---|---|
| valid_n / denominator_n / samples_total | **21 / 21 / 22** |
| invalid_n | **0** |
| 结构性排除 | `excluded_other_n=1`（`b1#3`：未进入 child-stop 流程，**不是 root-stop**；不得计入分母） |
| root-stop 排除 | `excluded_root_stop_n=0`（P5 门仅 child-stop 历史流程） |
| `D_total`（ms） | min 156.6 / **p50 207.3** / **p95 258.6** / max 488.3；`<300` = 20/21 |
| `A_main`（ms） | min 47.4 / p50 80.3 / p95 143.9 / max **381.8（单点离群）**；`<300` = 20/21 |
| `B_render`（ms） | min 103.8 / p50 119.3 / p95 128.6 / max 156.3；`<300` = 21/21 |
| identity | **21/21 ok**（`\|D_total−(A_main+B_render)\| ≤ 2ms`） |
| 百分位 | nearest-rank(inclusive)；门槛看 p50 / p95，**max 488.3 不是门槛值** |

- **判定**：`D_total` p50 / p95 均 `<300` ⇒ **P5 KPI 门 PASS**（H-UI-7 门：n≥21、不降门、不用 root-stop）。
- **离群归因**：唯一 `D=488.3` = `A_main=381.8`（主进程 settle 慢）+ `B_render=106.5`（正常）⇒ **归 A（main），不归 renderer**；renderer 全部 `<300`。
- **SOFT-A（GN-004）**：`n=21` **恰卡下限**（无冗余样本）⇒ 结论对样本有效性敏感；重跑须同样满足 n≥21 且保持同一排除口径。

### 15.3 A–F + F6 最终回归（7/7 PASS）

| case | recipe / 模式 | verdict | 证据（`test_reports/f701a/e2e_final_20261122/runs/`） |
|---|---|---|---|
| A | `r17add_p0_four_step_dual` real（真实指针；DOM 分列对照） | **PASS** | `A-20261121T195939/r17add-p0-real` |
| B | `r17add_ui_normal_stop` real + 面板开 | **PASS** | `B-20261121T195954/r17add-normal-stop` |
| C | `r17add_cluster_hit_area` four_step v1.1.0 | **PASS** | `C-20261121T200006/r17add-hit-area-fourstep` |
| D | `r17add_bridge_kernel_state` core | **PASS** | `D5-20261121T200619/term-first` + `D6-20261121T200709/state-core` |
| E | `r17add_root_read_four_layer` ui_adopt | **PASS** | `E2-20261121T200911/r17add-root-read` |
| F | `r17add_multi_task_parallel` children=3 | **PASS** | `F-20261121T200923/r17add-multi-task` |
| F6 | 同上 children=6（v1.1.0） | **PASS** | `F6b-20261121T201259/r17add-multi-task6` |

- **A**：四步全 PASS；node ownRect 65.39×74.78、命中 `polygon.inAnchor`；`t_decide` = confirm 页面时钟；核 `interrupted`（`terminal_id` / `interrupt_id`）。
- **B**：面板 open（187,53,759,420）、`occluded=false`；trusted 2/2；**+12.6ms interrupted**。
- **C**：`[data-cluster-node]` ownRect 非 0；四步 PASS；modal open；核 interrupted（v1.1.0 checks 全 true）。
- **D**：核 `/state` 200 与桥 `/api/session/:id/state` 200；`terminal_event_id` / `reason` 一致；bridge `status=confirmed`；unknown 双方 404。
- **E**：durable-only root（`/state` 404、`/message` 200）真实指针选中（trusted 2）；详情卡无「读取失败」；adopt `/message` **200 n=2**。
- **F**：3×`tool.call`（seq 4-6）→ 3×`tool.result`（7-9，ok）→ terminal seq15 `completed`；DOM 全 `succeeded`；add enabled。
- **F6**：6×`tool.call`（seq 5-10）→ 6×`tool.result`（11-16，ok）→ terminal seq22 `completed`；`max(call.seq)=10 < min(result.seq)=11`；DOM **7 节点（6 子 + root）** 全 `succeeded`；add enabled。
- 首跑失败记录（握手 / 建树门）**保留不改写**；PASS 以 `REPORT.md §1` 表为准（`§4` 明示）。

### 15.4 工具调度（MDLT 侧）

- **`tool.call` 先写**：全部 `tool.call` 先落账，再 `dispatch`；`tool.result` 随后落（`record_before_execute=true`）。
- **无固定上限**：轮次 / 模型调用 / task 深度默认 `None`（guardian 侧强制剔除旧 env 上限键，防启动链重新注入）。
- **6 / 8 并行 task 全落账**：3/3、6/6、8/8 `tool.call` + `tool.result`，回合 `completed`。
- **根因三条（红归因锚）**：
  1. **shard stderr PIPE 未排空**：`aep/pool.py` 以 `stderr=PIPE` 起 shard，正常期无人读；64KB 填满后 shard 写 stderr 即冻结（`_probe` 每调用写 stderr 使其可达）→ 已加常驻排水线程。
  2. **阻塞 dispatch + 租约不续**：`task` 同步阻塞最长 600s，期间 lease（TTL 180s）过期 → 后续 append / terminal 被 fence 拒绝 → 已加 turn 级租约心跳 + 终态兜底 + reclaim 原子化。
  3. **SSE `: hb` 被丢弃**：桥把核 15s 注释心跳当注释行丢弃 → 长等待被判 `kernel_frame_stall` 断流重连 → 已加 `on_line` 上报 + `_sse_stream_alive` 先验流活性。
- **修复后实测**：38.95s 合法长等待 `kernel_frame_stall=0`；3 连续 6-task 回合 3/3 `completed`。
- 证据：`e2e_backend_20261121/{TOOL_PROBE_6_REPORT.md,TOOL_SCHED_REPORT.md,A_MAIN_STALL_REPORT.md,tool_sched_6_8_live.json,stall_long_task.json,three_rounds_6task.json}`。

### 15.5 renderer 结构改造、默认开关与术语区分

- **结构**：`store-before-VM` + `per-node facts store` + `narrow chat/canvas` + `detail defer`。
- **默认（`globalThis` 未设 = 代码默认 ON）**：`__eureka_p5_render_narrow` / `__eureka_p5_store_first` / `__eureka_p5_node_facts_store` / `__eureka_p5_detail_defer`。
- **回滚**：任一开关置 `false` ⇒ 逐字回旧行为（源码注释与单测对照臂为证）；`block-first` 保留 opt-in（实测更差，不设默认）。
- **当轮实测（n=7）**：store-first ON + narrow + defer-block ⇒ `B_render` p50 **121.4** / p95 136.4（7/7 `<300`）；`D_total` p50 **222.2**（6/7 `<300`，唯一 454.3 由 `A_main=350.1` 离群）。该轮 21 收口 **BLOCKED**（CDP 握手超时，仅 1 valid）⇒ **不作终局**。
- **终局口径**：以 §15.2 的 `p5_20261121_final`（n=21）为准，不用 renderer n=7 样本。
- **术语区分（GN-004 指出；登记不改报告原文）**：
  - 报告 §8 / §13 / §15 的「`frame inline` / `record deferred`」是 **详情卡与聊天块** 口径，**不是帧块模式的证明**。
  - `store-first` ON 时，帧块**实际走 `defer-block`**（块 `setTimeout(0)`、事件只 enqueue；`subagentTerminal.ts` 与 `REPORT.md §15.1`）。
  - 引用时必须写「详情卡口径」或「帧块实际 defer-block」，**不得把 `frame inline` 当作帧块模式**。
- **SOFT-B（GN-004）＝ 终局引用纪律**：终局必须引 `p5_20261121_final`；**不得引 `p5_20261122_renderer §6`**（该节是 n=23 轮次的「不满足重跑」结论，非终局）。

### 15.6 GN-004 独立复核（回执）

- **回执**：子会话 `ses_e003d6ceaffefQgll3Wb7CSE0J` = **`PASS_WITH_CAUTION`**；**未发现 HARD / 假闭合**。
- **核验状态**：回执为发起方转述；本轮 `governance_query` 不可达，**未能二次反查该子会话** ⇒ 该「反查」项 = `当前不可判定`（报告数据本身已由本锚点抽读复核，见 §15.2–§15.5）。
- **SOFT-A**：n=21 恰卡下限（§15.2）。
- **SOFT-B**：终局引用约束（§15.5）。
- **纪律**：GN-004 反馈为输入、非闭合凭据；本锚点不因 `PASS_WITH_CAUTION` 宣称任何闭合。

### 15.7 未闭合与下一步

- 仅「E2E + MDLT + P5 KPI 门」通过；**F701-a 整体仍 `未闭合`**：W1（已启动 / 部分执行 / 未闭合）、TX / BP / IS 子支线闭合、R14 尾巴、closeout ledger `STILL_NOT_ELIGIBLE` 均未变。
- **可以再次重跑 R17**（P5 PASS 为重跑前提）；**P6 产品性能仍暂缓**（H-UI-4），不得以 P5 通过替代 P6 结论。
- **禁止**：写 F701-a 闭合 / 全局闭合 / 端到端有效；把 P5 的 n=21 外推到其他流程；把 n=7 renderer 样本当终局。

### 15.8 环境残余（登记；不影响本次 PASS 判定）

- kernel guardian churn（多次重生）；CDP `/json/list` / ws 握手超时（`opening handshake timed out`）；`WinError 10048` 本地端口耗尽频发（无间隔连发 3/6/8 并行时）；`preflight:bridge_up` 偶发 false。
- 处置：缓存 page ws 重连 + `Page.reload` 恢复，**未杀进程、未重启栈**；因此不判为产品红。
- 证据：`p5_20261121_final/REPORT.md §0/§7`、`e2e_final_20261122/REPORT.md §4`、`e2e_backend_20261121/A_MAIN_STALL_REPORT.md §7`、`p5_20261122_renderer/REPORT.md §5`。

### 15.9 本次写面 / 哈希 / 回滚 / 校验（gen7）

- **改动文件（仅 3 个）**：本 `note.md`（§十二 v1.8 一行 + 本节 §十五）、`tasks.md`（§十 v1.8 一行 + §十三）、`FIXED.json`（gen6 → gen7 manifest 同步）。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（产品代码）/ `current-note.md`；**未执行任何样本**；**未关闭 F701-a**。
- **回滚**：改前快照 = `test_reports/f701a/review/r17_e2e_p5_final_20261122/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen6 manifest 一致：note `f84d84d6…`、tasks `93fe323e…`、FIXED `2bc12d68…`）；回滚 = 还原三文件并将 `FIXED.json` 回 gen6。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注（legacy carrier `AH-MISSING` 与 gen2–gen6 同口径）；输出 `test_reports/f701a/review/r17_e2e_p5_final_20261122/anchor_validate.json`。
- **角色 / 纪律留痕**：单写面（仅 3 文件）、无组级共享产物；锚点写入权为 Homura 专属 ⇒ 按 G0「中层 → 叶收缩」直接攻坚，**不 spawn 写锚点子代理**（委派会把锚点写权交给非授权执行者，净收益为负）。本回合已加载 G0（Zero/lelouch）+ popper-sword / popper-sword-coding；只读核查为脚本脚手架审计，未触发产品写。
- **三值**：本节不改变 F701-a `未闭合`；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

---

## 十六、R17-RERUN-V4 V16 结果与 P5 对照落账（2026-11-23；append-only；不闭合）

> **性质**：Homura 依据人类批准的重跑指令，把 **R17-RERUN-V4 的 `R17_ROOT_N21V16` 结果**与**P5 canonical 对照结论** append 到固定锚点。本节**只登记事实与证据路径**：不改 §一–§十五 旧结论、不改 `spec.md` / `topology.md` / `checklist.md` / 四个子支线文件，不写 `public/**` / `modules/**`（产品代码）/ `current-note.md`，**不关闭 F701-a、不宣称 F701-a / 产品 / 全局 / 端到端闭合**。
> **取证方式（只读）**：抽读 `test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/{SUMMARY.json,samples.jsonl,segments.jsonl}`、`_cmp8_recompute_v16.out.json`、`_cmp8/cmp8_recompute_v16.json`、`COMPARISON_REPORT_V4.md §V16`、变更档 `.trae/documents/20261123_模块0_kernel_10048_稳定化.md`，并现场复核端口/进程清场。数字逐项取自证据原文；未复核项标 `当前不可判定`。

### 16.1 三值边界（先写结论边界）

| 项 | 三值 | 依据 |
|---|---|---|
| F701-a（整体） | **`未闭合`** | §15.1 / §15.7 未变（W1 / TX / BP / IS 未闭、R14 尾巴未跑、closeout ledger `STILL_NOT_ELIGIBLE`） |
| 「R17 root-stop KPI 重跑」（V16） | **`PASS`** | §16.2；`SUMMARY.json verdict=PASS`（`valid_n=21>=21`）；CMP8 独立复算一致（§16.6） |
| P5 canonical（child-stop） | **`不变`**（p50 207.3 / p95 258.6） | §15.2；本轮未重跑 P5，P5 仍以 `p5_20261121_final` 为终局 |
| P5 回归判定 | **`不判回归`** | §16.4；root/child 5.69×/5.25× 属 scope 差（>2× 预期），非同流程等值量 |
| P6 R17 产品性能 | **仍暂缓** | H-UI-4 不变（§14.1.4 / §14.7.2）；V16 是 root scope 分布，不替代 P6 |

### 16.2 V16 root-stop PASS（run `R17_ROOT_N21V16`）

> 证据：`runs/R17_ROOT_N21V16/SUMMARY.json`（`recipe_id=r17add_ui_normal_stop`；`entry=test_entry_adapter.py --mdlt-gate hard`；`arm=root-stop`；实例 `dev-70`，offset 70，端口 vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342）、`samples.jsonl`（23 行）、`segments.jsonl`（4 段）、`_cmp8_recompute_v16.out.json`。

| 项 | 值 |
|---|---|
| attempts / valid_n / invalid_n | **23 / 21 / 2** |
| `D_total`（ms，valid n=21，nearest-rank） | min 841.6 / **p50 1179.6** / **p95 1357.7** / max 1358.4 / mean 1175.2 |
| identity | **21/21 = 0.0ms**（`identity_scope=instrument_consistency(t_ui-t_stop)`；**非跨进程 identity**） |
| `max_node` | **全 10**（per-case 全 23 attempts） |
| 真实指针 | **23/23** `pointer_mode=real` / `trusted_n≥2`（全 2）/ `hit_inAnchor=true` / `dom_click_used=false` |
| KPI DOM click | **0** |
| valid 终态 | **全 `interrupted`**（`terminal_count=1`）；root DOM `t_ui_basis=state:cancelled`（`root_dom_state_at_flip=cancelled`） |
| kernel dropout | **0**（`kernel_dropout_n=0`） |
| 10048 / SHARD_DOWN | **本 run 0 新增**（window 内 grep 命中 0；历史计数见 §16.5） |
| wall | **1482.9s / 3600s**（`budget.elapsed_s`） |
| 分段 | seg1 5/6、seg2 6/6、seg3 5/6、seg4 5/5（`target_met`）；`segments_n=4` |
| 资源 | `rss_peak` 55.3MB、`avail_min` 8131.5MB、startup gate ok（11542.2MB ≥ 7500） |

- **判定**：`valid_n=21 >= 21` ⇒ **V16 = `PASS`**（root-stop 四值裁决；`no_latency_threshold`：`<300ms` 属 P5 child-stop 臂，root-stop 只报分布，**不以 300ms 判 root**）。CMP8 独立复算 `compare_mismatches` 仅 `D_total_ms`(mean 精度) 与 `case_seconds`（1 位小数量化）⇒ 实质差异 0。
- **口径纪律**：`identity=0` 是**同进程仪器自洽**（`|D_total-(t_ui-t_stop)|`），**不作跨进程 identity 声明**。

### 16.3 失败与排除项（不回写成绿）

- **`invalid(dom_flip_missing)`×2**（`no_terminal_dom_flip_observed`：`R17ROOTV4-S1-06-…`、`R17ROOTV4-S3-04-…`）：该 2 例 DOM 自然收束（`succeeded`）、核 `interrupted`，**DOM succeeded 不计 stop** ⇒ 判 `UNDECIDABLE`，**未计 valid、未计入 stop KPI**。
- **`natural_completion = 0`**（`natural_completion_n=0`，无 completed 样本）——**单列**，不并入 stop 或 DOM-flip 缺口。
- `excluded_child_stop_n = 0`（root 臂不掺 child-stop）；`tree_short_n = 0`；`in_segment_reconnects = 0`；`product_anomaly_n = 0`。
- 归档首跑 `BLOCKED(resource_pressure)`（`_ARCHIVED_N21V16_blocked_resourcepressure_*`，valid_n=10）**未计入**本 21，仅留痕。

### 16.4 P5 对照与 scope 声明（不判回归）

| 项 | P5 canonical（child-stop） | R17 V16（root-stop） | 关系 |
|---|---|---|---|
| n | 21 | 21 | 各自独立分母 |
| `D_total` p50 / p95（ms） | **207.3 / 258.6** | 1179.6 / 1357.7 | 比值 **5.69× / 5.25×** |
| target / flow | child terminate + confirm（stop-one） | root composer pause（stop-all） | **不同 target/flow** |

- **scope 声明**：root-stop 与 child-stop 是**不同 target/flow**，5.69×/5.25× **>2× 预期 scope 差**，属 stop-all vs stop-one 的 scope 表现 ⇒ **不判 P5 回归、不作等值/比值回归证据**（CONTRACT_V4 §1/§3）。
- **C2（P5 same-stack 对照）**：`P5_SS_N21V4 valid_n=0` ⇒ **`cannot_compare`**（无同栈可比样本）。
- **C3（A_main / B_render 分解）**：root 臂无该分解字段 ⇒ **`no_data`**。
- **P5 canonical 未变**：仍以 `p5_20261121_final`（n=21、p50 207.3 / p95 258.6）为终局；本轮**未重跑 P5**，不得以 root V16 替代 P5。

### 16.5 运行时根因与修复（本 run 稳定性前提）

- **修复**：`event_port._get` 改为走 **keepalive 池**（`_get_pool().request(...)` → `HttpKeepAlivePool`），**不再每条 SSE 新建 TCP**。
- **根因**：`WinError 10048`（临时端口耗尽）+ **246 孤儿 shard**（手工 pre-smoke reap 246，`alive_after=[]`；批量起跑 reap 0 = 已清）。
- **tree**：`R17_TREE_CHILDREN=3` ⇒ 节点 **1(root)+3+6=10**，与 `max_node=10` 一致。
- **readiness**：新增 **shard owner** 判据（`kernel_shard_owner` ok，`orphan_shards_n=0`）。
- **历史 vs 本 run**：核日志 `kernel_r155f_70.log` 10048=18 / SHARD_DOWN=6（诊断期）；**V16 run 窗口 0 新增**；WinError 28→0，新增 12 为 10053/10054（客户端断连）。
- **产品改动核验**：`event_port.py` `_get`→`_get_pool`→`HttpKeepAlivePool`（sha256 `7cf240e6…d38b3ec`，与变更档红先证一致）；**`public/` 契约未改**（run 窗口 public/ 改动 0）。
- **变更档**：`.trae/documents/20261123_模块0_kernel_10048_稳定化.md`；**证据根**：`test_reports/r17_rerun_v4_20261122/**`。

### 16.6 独立复核（CMP8）

- **逐样本**：CMP8 从 `samples.jsonl` 逐行重算（不信 `valid` 标志），**21/21 与 SUMMARY 一致**；§5 谓词逐样本 `mismatch=0`；实质差异 0（仅 mean / case_seconds 四舍五入）。
- **禁拼样本**：V16 与旧 `V4/V6/V7/V8/V12/V13/V14/V15` **case_id 交集 = 0**；归档 V16（blocked）亦不重叠 ⇒ **未拼旧样本**。
- **纪律**：CMP8 为独立比较叶（只读证据，不自审）；其结论为输入，**非闭合凭据**；本锚点不因 CMP8 一致宣称任何闭合。

### 16.7 环境清场（现场复核）

- **R17 六口全空**：vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342 / 23404 均 `EMPTY`。
- **`shard_worker` 进程 = 0**；核 pid 42844 已退。
- **Cherry 23333 = pid 28632 未动**（未触碰）。
- **共享核 / 桥未起**：4096 / 4097 / 8780 均 `EMPTY`。

### 16.8 本次写面 / 哈希 / 回滚 / 校验（gen8）

- **改动文件（仅 3 个）**：本 `note.md`（§十二 v1.9 一行 + 本节 §十六）、`tasks.md`（§十 v1.9 一行 + §十四）、`FIXED.json`（gen7 → gen8 manifest 同步）。
- **未改**：`spec.md` / `topology.md` / `checklist.md` / 四个子支线文件 / `public/**` / `modules/**`（产品代码）/ `current-note.md`；**未执行任何样本**；**未关闭 F701-a**。
- **回滚**：改前快照 = `test_reports/f701a/review/r17_rerun_v4_v16_20261123/before/{note.md,tasks.md,FIXED.json}`（sha256 与 gen7 manifest 一致：note `a8fea3dd…`、tasks `bbc85ea0…`、FIXED `4c2843c4…`）；回滚 = 还原三文件并将 `FIXED.json` 回 gen7。
- **校验**：写入后运行 `anchor_validate`（模块13）；`block` 级即回滚 / 隔离；`warn` 级显式标注（legacy carrier `AH-MISSING` 与 gen2–gen7 同口径）；输出 `test_reports/f701a/review/r17_rerun_v4_v16_20261123/anchor_validate.json`。
- **角色 / 纪律留痕**：单写面（仅 3 文件）、无组级共享产物；锚点写入权为 Homura 专属 ⇒ 按 G0「中层 → 叶收缩」直接攻坚，**不 spawn 写锚点子代理**（委派会把锚点写权交给非授权执行者，净收益为负）。本回合已加载 G0（Zero/lelouch）+ popper-sword / popper-sword-coding；只读核查（SUMMARY / samples / CMP8 / 端口进程）为脚本脚手架审计，未触发产品写。
- **三值**：本节不改变 F701-a `未闭合`；V16 PASS 仅限「R17 root-stop KPI 重跑」；不涉及 FC0–FC6、MIS、W0–W5、27 叶、R14 尾巴；**未执行任何样本**。

## 十七、program-level 闭合（2026-11-24 · 人类指令；append-only）

> **闭合性质**：**program-level 闭合**（程序线收口），**不是技术全绿**。依据人类 2026-11-24 明确指令「F701 与 F701-a 闭合」，F701-a 状态正式化为 `已闭合（program-level, human directive 2026-11-24）`；`FIXED.json` gen8→9。
> **旧文保留**：§一–§十六 **逐字保留**，含「`未闭合`」「F701-a 仍为 `未闭合`」「W1 = 已启动 / 部分执行 / 未闭合」等原句——为其时点快照，不改写、不删除；本轮判定以本节为准。
> **写面**：仅 `.eureka/.anchors/specs/F701-a/**`；**未写** `current-note.md`、`public/**`、`modules/**`、`spec.md` / `topology.md` / `checklist.md` 正文与四个子支线文件。

### 17.1 闭合依据

| 项 | 内容 |
|---|---|
| 人类指令 | 2026-11-24「F701 与 F701-a 闭合」（program-level） |
| 主证据 | `test_reports/r18/R18_FINAL_REPORT.md`、`R18_FIX_ARM_RESULT.json`、`R18_FIX_CHILD_RESULT.json`、`R18_MEASUREMENT_STATUS.md` |
| 既有门（不改判） | E2E / MDLT / P5 KPI 门（gen7）、R17 root-stop V16（gen8）维持原判，不因本轮改写 |

### 17.2 R18 关键结果（引用，不改写）

- **root-stop**：旧核 993.5 / 1144.8 → 新核修复后 **811.4 / 976.0**（n=21；p50 CI **[−286.6, −98.2]**，**上界 < 0**；mean 823.2；A_kernel 268.7 / B_bridge 481.0 / C_render 73.5）。
- **child-stop**：p50 **209.8**（n=21，中枢稳定）；**p95 尾部如实**（392.3 / 2049.1 / 2814.1；3/21）⇒ 正式臂 **FAIL(p95)**，不判绿。
- **修复**：`interrupt()` **async join**；`test_cancel.py` + `test_terminal_route.py` + `test_run_revival.py` = **20 passed**。
- **无效对照**：`O-R-13n-808.2`（13 节点 / `waiting_children` 早 flip）**不是**有效 root 对照，**不得引用为 R18 结论**。

### 17.3 accepted residual（人类闭合指令 → 接受；技术状态未变）

| # | 残余 | 技术状态（**未变，不作已修**） | 证据 |
|---|---|---|---|
| A1 | W1（叶级波次） | **已启动 / 部分执行 / 未闭合**（H-UI-5 结论不改） | `note §14.1.5 / §14.6`；`current-note.md` 2026-11-15 / 11-17 条（只读引用） |
| A2 | F701-a-TX | 子支线未闭合 | `subs/F701-a-TX/**` |
| A3 | F701-a-BP | 子支线未闭合（BP-8 边界口径已同步，仅口径） | `subs/F701-a-BP/**`；gen2 同步段 |
| A4 | F701-a-IS | 子支线未闭合 | `subs/F701-a-IS/**` |
| A5 | R14 尾巴 | **未执行**（R14 无合规成功 campaign） | `note`（R14 尾巴显式保留）；ledger `max_blocker` |
| A6 | closeout residual ledger | **total 52 / blocking 25 / verdict `STILL_NOT_ELIGIBLE`**（未清零） | `test_reports/f701a/closeout/w18_residual_ledger/F701A_RESIDUAL_LEDGER.json` |
| A7 | child p95 尾部 | 3/21 尾样本；机制 = 资源压力 / 事件循环排队（器械侧 `hit_not_in_anchor`），**不判产品逻辑缺陷** | `R18_MEASUREMENT_STATUS.md` §5 / §5c |
| A8 | P6 产品性能 | **仍暂缓**（H-UI-4 不变） | `note §14.1.4 / §16.1` |

> **关键诚实点**：ledger 的静态判据原话是「`F701-a cannot be closed`」；本轮闭合是**人类 program-level 指令**对程序线的收口，**不推翻**该技术判据——故 A6 原值原样保留为 accepted residual，不改写为已清零。

### 17.4 三值与边界

- **F701-a 状态**：`已闭合（program-level, human directive 2026-11-24）`。该三值仅指**程序线收口**；技术残余见 §17.3。
- **不宣称**：产品全绿 / 端到端全绿 / 全局闭合（G2 归主线程 `current-note.md`）；不把 R18 root-stop PASS 外推到 child-stop p95。
- **不改判**：P5 canonical（207.3 / 258.6）、P6 暂缓、C2 `cannot_compare` / C3 `no_data` 原样有效。
- **不写**：`current-note.md`、`public/**`、`modules/**`、`spec.md` / `topology.md` / `checklist.md` 正文、四个子支线文件。

### 17.5 本次写面 / 校验（gen 9）

- 改动文件（仅 3 个）：`note.md`（§十二 v2.0 一行 + 本节）、`tasks.md`（§十 v2.0 一行 + §十五）、`FIXED.json`（gen8→9）。
- 校验：`anchor_validate`（模块13）；本目录为 **legacy carrier（无 `anchor-header`）** ⇒ 预期 `AH-MISSING` warn（与 gen2–gen8 同口径），**`block=0`**；输出 `test_reports/homura_closure_20261124/anchor_validate.json`。
- 回滚：改前快照 `test_reports/homura_closure_20261124/before/**`；回滚 = 还原三文件并将 `FIXED.json` 回 gen8。
