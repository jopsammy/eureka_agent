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
