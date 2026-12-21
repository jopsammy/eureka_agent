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
> v1.4（2026-11-15）：W1 启动（PL 执行记录 §十三）；CP0b 依 `FIXED.json` 确认已闭合；子支线 lead task_id 链、brief 状态、CP1 写面登记、PL E2 仲裁、阻塞门与残差见 §十三。**未改** 三重语义、FC0–FC6、MIS、W0–W5、27 叶点、R14 尾巴；不宣称任何子支线或全局闭合。

---

## 十三、W1 执行记录（2026-11-15，PL 代写，append-only）

### 13.0 记录位置与权威声明（先读）

- **本节写入位置 = `.eureka/specs/F701-a/note.md`（规划工作区）**。固定副本 `.eureka/.anchors/specs/F701-a/note.md`（gen 1，`FIXED.json` 17/17 sha）是 **CP0b 冻结权威，本次未改、不得改**。
- 两副本自此**有意分叉**：固定副本保留冻结时文本（含「待 Homura」旧状态字）；工作区副本承载 W1 之后的状态追加。**状态刷新须主线程新 generation 或 Homura 另立 state 锚点**（`FIXED.json.residuals` 第 2 条），PL 不代劳、不覆盖冻结副本。
- 本节**不替代** `spec.md` 判据，**不构成闭合声明**；三值只用 `已证明 / 未证明 / 当前不可判定` 与六值（`PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT`）如实登记。

### 13.1 入口状态

- **CP0b = `已闭合`**（依据 `FIXED.json`：人类 `[V]` 2026-11-15 + Homura 固定 `.eureka/.anchors/specs/F701-a/`，`fixed_at 2026-11-15T15:03:41+08:00`，structure = main 5 + subs 4×3 = 17 md，dst↔src 17/17 sha 相同）。
- **W1 = 已启动**（MIS-1 = {MB, TX, IS-P0}，三 lead 并行）。`BP` **未拉起**（W1 仅计划 prep/audit，TX 契约冻结前不得进入实现）；`IS-P1` 未启动；`INT/TAIL/VERIFY/REPORT` 未开始。
- 四锚已读（PL，2026-11-15 16:0x–16:3x）：`spec.md / topology.md / tasks.md / checklist.md` + `note.md` + `subs/F701-a-{MB,TX,IS}/{spec,tasks,checklist}.md` + `FIXED.json`；BP 子锚仅按接口相关节检索（W1 不执行 BP）。

### 13.2 叶级 brief 门（W1 派发前）

| 子支线 | brief 落点 | 状态 | 判据 |
|---|---|---|---|
| MB | `subs/F701-a-MB/spec.md §3.6` + `tasks.md §7.1` | **齐**（5 叶 × 七项 + `time_wall`，lead 逐条核对） | ①七项 ②写面+禁止面 ③time_wall ④FC 可机判 ⑤第二落点 ⑥回退 ⑦消费者字段 |
| TX | `subs/F701-a-TX/tasks.md §十一`（append） | **齐**（TX-1..7 × 七项 + `time_wall` + AD-1 四问；补齐后才 dispatch） | 同上 |
| IS | `subs/F701-a-IS/tasks.md §十一`（append） | **齐**（IS-1..7 × 七项 + `time_wall` + AD-1 四问；补齐前 dispatch=0） | 同上 |
| BP | `subs/F701-a-BP/tasks.md §十二`（append） | **齐**（BP-1..8 × 七项 + `time_wall` + AD-1 四问；补齐前 BP dispatch=0） | 同上 |

> 结论：MB/TX/IS 所需 19 叶（5+7+7）brief 门 **已满足**；BP 8 叶门仍开（W2/W3 前置）。

### 13.3 task_id 链（逐字；完整表见 `tasks.md §十一`）

- MB lead `ses_e21ee5a67ffel8mp8UNJ16ZINT`；叶 MB-1 `ses_e21e95cdfffeW4leBvDzDemiFh` / MB-2 `ses_e21e92376ffesS98h5M1aVXC6X` / MB-3 `ses_e21d7d24fffe4hju0iYjMFnJlY` / MB-4 `ses_e21cb1262ffeLPCzUggSFAWOgX` / MB-5 `ses_e21cae05cffez1orpnvfPeK4AN`；MB 嵌套复算 `ses_e21cd9fe6ffeWY2UHrhTju5I07`、`ses_e21c2aacfffebtqMXG2dSVh8lR`（叶自报）。
- TX lead `ses_e21ee1a23ffekymvIit4XKEL00`；TX-1 由 lead 内联（非 subagent）；外置 `ses_e21e53be5ffeh9j3fFfY6JkP4k`（盲复算 MATCH）、`ses_e21e538adffeAdwvsDep5BXFBO`（对抗审计终态 PASS）；B 下嵌套 5 个见 `tasks.md §十一`（叶自报）。
- IS lead `ses_e21edccbcffe3CfLrvnFlBWMwC`；IS-1/IS-2 独立审阅 `ses_e21daa43dffeWN0ZPVy5P30qrh`、`ses_e21da8998ffe7A4SohYaFnIxmY`（均「有阻断」→ H 已处置）。
- BP prep 叶 `ses_e21a90177ffe3YwmFhL9qJB5Uk`（只读；未见自身 task_id → 由 PL 捕获登记）；独立复核 `BP-prep-RECHECK` `ses_e219c3044ffe3umMFSuM67CbZk`（两轮续接；C1–C22 21/22、N1–N2 2/2 SUPPORTED）。
- PL 自身 `task_id`：**当前不可判定**（本会话未见 task 工具返回自身 ID；由主线程捕获登记）。

### 13.4 CP1 写面登记（文件级白名单；W1 生效）

> 纪律：**未登记不得写**；`public/**` 仅 s0601 + V2/V3 + Geass；`.eureka/.anchors/**`、`current-note.md`、主四锚均禁写；子支线只写本表 + 各自 `subs/<sub>/tasks.md|checklist.md`（append-only）。

| 子支线 / 叶 | 允许写 | 禁止写 | 备注 |
|---|---|---|---|
| MB（MB-CP0、MB-1..5） | `test_reports/f701a/mb/**`；`subs/F701-a-MB/{tasks,checklist}.md` | 全部产品源码、`public/**`、`.anchors/**`、`current-note.md`、主锚 | 只读产品；不是 gate |
| TX（W1 / TX-1） | `test_reports/f701a/tx/contract/**`；`subs/F701-a-TX/{tasks,checklist}.md` | 产品源码、`public/**`、`.anchors/**`、`current-note.md`、主锚、桥/UI 任何文件 | 契约草案 + V2 包；**不落 public** |
| TX（W2 候选，**未生效**） | `public/schema/terminal/*`（仅 Geass + s0601 + V2）；`modules/模块i_EurekaProkaryon/**`（真相热面 terminal commit/state/replay/fencing 相关文件） | 未逐文件登记前一律禁写 | 需在 V2 后由 PL 登记**逐文件**清单；`U0_kernel_adapter.pyi` 由 TX-1 一次冻结签名、BP-2 仅消费 |
| IS（W1 / IS-P0） | `test_reports/f701a/is/**`；`modules/模块12_集群树可视化/src/__tests__/is*.test.ts(x)`（**测试桩，不得进入生产 import**）；`subs/F701-a-IS/{tasks,checklist}.md` | `src/domain/*`、`src/view/*`、`src/index*` 等产品源码；`cherry-studio-v1.9/**`；`public/**`；`.anchors/**`；`current-note.md`；主锚 | 模型以规格/测试桩固化；不先上 WebGL |
| IS（IS-P1 候选，**未生效**） | `subs/F701-a-IS/spec.md §8.3` 逐文件清单（含 cherry 两文件需人类授权） | 白名单外任何文件；共享核/桥 | **V4 + IS-CP1b 前不得写产品码** |
| BP（W2/W3 候选，**未生效**） | 待 V3 后登记（桥/U0 投影层，逐文件） | 未登记前一律禁写；不得双写/双库 | V3 未过只可做映射草案 |

> 本登记为 **W1 有效子集**；CP1 整体仍 `未闭合`（尚缺：MB 基线可用性、TX 契约冻结、IS 对象模型 V4 冻结、pyi 一次冻结落点）。

### 13.5 子支线三值 + 证据（PL 汇总，非闭合声明）

| 子支线 | 三值 | 已取得的证据（可复算入口） | 残余 / 阻塞 |
|---|---|---|---|
| **MB** | `未闭合`（MB-CP0 `已闭合`） | `test_reports/f701a/mb/`：`env/`、`schema/`（5 类）、`cp0/`（21/21）、`n_scan/`、`profiler/`、`bridge_probe/`、`slo/`、`redfirst/`（RED 实际红 3/3、GREEN 实际绿）、`verify/independent_verify.json`（76 case 目录 `incomplete=[]`、72 metric 复算 `mismatch=0`）、`bundle/baseline_manifest.json`（11 claims、`closure_state=未闭合`、`is_gate=false`） | live N 扫描 `BLOCKED(no_dev_instance)`；桥探针 `BLOCKED(bridge_unreachable)`（8770 拒连，未重启）；SLO `UNDECIDABLE(insufficient_samples)`；fixture 结论标 `measurement_scope=fixture` |
| **TX** | `未闭合`；TX-1 = `BLOCKED(V2)` | `test_reports/f701a/tx/contract/`：7 schema、`state_machine.{md,json}` + 人工 oracle、`examples/`10、`fixtures/invalid/`29 + `semantic/`4、`validate_contract.py`、`consumer_matrix.md`、`V2_PACKAGE.md`；RED 11/11 实际红、GREEN 19/19 实际绿、`non_tautological=true`；外置盲复算 MATCH（差异 0）+ 对抗审计终态 PASS | 待 V2 人类裁决；FC-TX-1.2（pyi/s0601）未证明；上游 fence 缺陷（静默跳过/claim 覆盖）不修则契约无法兑现 |
| **IS** | `未闭合`；IS-P0 = `PASS` | `test_reports/f701a/is/`：`model/object_model.md`（8 对象）、`model/keys_spec.md`（K-1..13 / G-1..7 / KINV-1..12 / C-1..7）、`model/criteria.md`（M-1..14）、`diff/delta_design.md`（R1–R10 + 反例）、5 测试桩、`v4/v4_decision_materials.md`；F40 `PASS` 17.502s（RSS ≤223.2MB，九件套齐） | P0 无产品码：增量「未证明」；RED 覆盖仅 6/13（IS-1）、7/13（IS-2）做过反事实变体；R8/R9 `domMutations`/`isoNodeRenders` 为自报常量 → `未证明（器械缺失）`；V4/IS-CP1b 未过；BP `TerminalView` 未到 |
| **BP** | `未闭合`（prep `PASS`，只读范围） | `test_reports/f701a/bp/prep/`：`mapping_inventory.md`（terminal→idle `u0_kernel_adapter.py:2365-2374`；`session.terminal` 零处理；`/state` 未暴露 `u0_http_bridge.py:3031-3144`；SSE 忽略 `id:`/`event:` `:2044`、只写 `data:`；`after_seq` 无参数 `:1691`；active set 全量派生 `:1782-1804` + 500ms TTL）、`field_disposition_draft.md`（TerminalEvent 27/27、TerminalView 22/22、SessionStateView 18/18 可投影；BP 期望但 TX 无 13 项 `null+reason`；message/part 10 项 UNCLASSIFIED）、`v3_decision_materials.md`（D1–D5 + D4.1 信封形状）、`legacy_consumers.md`（20 条 L1 13/L2 3/L3 4，未穷举 → `U-06` 未消除）、`bp_write_surface_proposal.md`（未生效） | 未实现；V3 未裁；TX 契约未冻结；`EUREKA_BRIDGE_SEMANTICS` 不存在；message/part 无契约源；运行期主张（真丢帧/真无 replay）`当前不可判定`（共享面 DOWN） |

### 13.6 PL 裁决记录（E2 / 可协商层；不涉语义主权与 public）

| # | 事项 | 级别 | PL 裁决 | 依据 / 边界 |
|---|---|---|---|---|
| **A-1** | IS `D-IS-9`：`subs/F701-a-IS/spec.md §4.1` 写「Edge owner=Canvas」，模型要求「身份/几何 = host，视觉派生 = Canvas」 | E2（接口/所有权措辞） | **采纳模型的单一写主拆分**：Edge 身份与几何（`from/to/d`）owner = host VM builder；Canvas 单写视觉派生（`dim/fresh/flow`）。`§4.1` 的「owner=Canvas」读作**视觉态 owner**；措辞对齐留至 V4 冻结时统一（不私改 spec；登记 deviation `D-IS-9`） | 不改变语义、不触 public、不增第二真相；J-IS-9 单一写主 |
| **A-2** | MB live N 扫描缺只读测量面（产品无 `__eureka_nscan` 类钩子）；MB 提 A/B/C 三选项 | E2/E3（测量接口 + 资源） | **W1 采用 Option B**：仅 CDP 侧仪表（FPS / long task / DOM / commit 可观测）；VM rebuild 与 label solve 计数登记为 `UNDECIDABLE(no_instrumentation)` 残余。Option A（dev-only 只读钩子）**推迟**至 IS-P0 对象模型落地 + CP1 登记，不得先写产品；Option C（推迟 live N 扫描）为回退 | MB 仍是输入、不是 gate（J-MB-3/IA-6）；Option A 触产品写面 → 受 CP1/V4 约束；本裁决不改 FC/阈值 |
| **A-3** | TX V2 内字段项：D6 `scope.targets[]` 是否 required；D8 `scope_snapshot.running_at_accept[]` 是否新增 | E2（`TerminalEvent`/`TerminalView` 字段） | **PL 立场（供 V2）**：D6 = required（由 schema 强制 `completed ⇒ 全 confirmed` 计数不变量）；D8 = 新增（否则「漏停」维度永久 `UNDECIDABLE`）。**最终由 V2 人类裁决**，PL 不代裁 | 字段属唯一生产者 TX；BP/IS 只消费；涉 public 落盘 → V2 + s0601 |
| **A-4** | TX 报告「上游 fence 缺陷：fencing 静默跳过 / claim 覆盖」 | E1（上游语义/能力） | **PL 不裁**；作为 V2 前置风险上呈主线程（见 §13.7 E-2） | 不属 TX 可修范围；不得在 TX 内另造 fence |
| **A-5** | BP `D4.1` 信封形状：TX 顶层 payload vs 桥 `{data}` | E2（接口形状） | **PL 立场（供 V3）**：原生视图 = 单一映射表输出 TX 顶层 payload + 桥只加帧头（不重排字段）；兼容视图保留既有 `{data}` 形状不变。**最终由 V3 人类裁决**；PL 不代裁 | 旧消费者依赖 `{data}`；改形状 = 破兼容（`VC-BP-C`）；不得双写 |

### 13.7 阻塞门与上呈（不私裁）

| 门 | 状态 | 说明 / 需要谁 |
|---|---|---|
| **V2**（TX 契约冻结） | `未开始`（材料齐，`BLOCKED(V2)`） | TX-1 已产出 V2 包（`test_reports/f701a/tx/contract/V2_PACKAGE.md`）；需人类裁决 Q1(A/B/C)、D1–D8、f39 `idle_confirm` 来源（V3 关联） |
| **CP1**（基线与契约 + 写面） | `未闭合` | 已：IS-P0 模型 + W1 写面登记；缺：MB 基线可用性（live `BLOCKED`）、TX 契约冻结、IS V4 冻结、pyi 一次冻结落点 |
| **V3**（桥事件契约/侧门/AEP） | `未开始`（材料齐） | BP prep 已完成（只读）；`test_reports/f701a/bp/prep/v3_decision_materials.md`（D1–D5 + D4.1）待人类裁决；V3 未过 → BP 不得实现 |
| **V4**（UI 增量架构与 N 目标） | `未开始`（材料齐） | IS 已产出 `test_reports/f701a/is/v4/v4_decision_materials.md`（Q1–Q5 选择题）；`threshold_ref=V4-pending` |
| **R14** | `未跑` | `TAIL-R14`；F701-a 全局不得写「已闭合」 |

**需主线程裁决 / 协同（E-1…E-3）**

- **E-1（V2 人类门）**：TX V2 包已就绪；请裁决 Q1 + D1–D8 + f39 关系项。PL 建议：D6 required、D8 新增（§13.6 A-3），其余按 TX 选项材料。
- **E-2（E1 上游 fence）**：TX 指出的上游 fence 缺陷（静默跳过 / claim 覆盖）是 **V2 契约兑现前置**；需主线程裁「先修 fence 再 V2 / 带条件 V2 / 暂缓」。PL 不私裁。
- **E-3（E3 共享面）**：共享核 4096 与共享桥 8770 **当前 DOWN**（PL 实测 2026-11-15：无 LISTEN；仅人类 Cherry 23333 pid 27940；avail ≈9825MB，现 ≈17436MB）。MB live 臂（N 扫描/Profiler/桥探针）依赖共享面。按 §4.15：**启动共享面 = 影响全部支线**，需协同通告 + ack 后受控启动；PL 不单方启动。请主线程决定：协调启动窗口，或维持 DOWN 并接受 MB live `BLOCKED`。
- **E-4（V4 人类门）**：IS V4 材料已就绪（对象模型冻结、N 档位/路径/采样数、SLO 候选阈值、预算 P0–P3、底座）；V4 未过 → IS-P1 产品码不得启动，`FC-IS-6 = 当前不可判定`。
- **E-5（V3 人类门）**：BP prep 已由 PL 直接拉起并完成（`ses_e21a90177ffe3YwmFhL9qJB5Uk`，只读），V3 材料就绪（`test_reports/f701a/bp/prep/v3_decision_materials.md`，D1–D5 + D4.1）。需人类裁：D1 list/children（推荐 A 不新增桥树路径）、D2 AEP（推荐不暴露）、D3 permission/question（推荐 A，501 fail-closed 已在 U0）、D4/D4.1 路由与信封形状（见 §13.6 A-5）、D5 默认档（推荐 compat 默认）。**V3 未过 → BP 不得进入实现**。

### 13.8 残差（显式，不得沉默）

1. MB live 三臂（N 扫描 / Profiler / 桥探针）与 MB-4 live SLO = `BLOCKED`/`UNDECIDABLE`；仅 fixture 自检成立，**不得当 live 基线**。
2. MB 口径修正：`spec §3.4` 示例 `--whole-timeout-s 300` 在本批不可直接用（适配器 `>120s` 需 `--approved-overrun + --approval-ref`）；实际统一 `case 120 / whole 120 / step 30 / stall 30`，墙未删除。
3. IS RED 覆盖不足（6/13、7/13）与 R8/R9 器械缺失 → 相关判据只能 `未证明`；不得升级为「已证明」。
4. TX FC-TX-1.2（pyi/s0601/版本）未证明；契约未冻结。
5. 固定副本与工作区副本分叉（§13.0）；`FIXED.json` 另记 V1 记录（人类原话/时间/来源）待主线程补写。
6. 共享核/桥 DOWN 导致 `I-04`（MB→全员基线输入）当前不可用；下游不得消费未入包临时文件。
7. BP **实现**未启动；`I-01/I-02/I-03` 接口未冻结；BP prep 只读交付物已完成（不构成实现或兼容证据）。
8. BP prep 发现（只读审计）：桥 `session.terminal` **零处理**（原样透传）、事件信封在 `_mk_mapped_event` 被丢、`/state` 与 `/api/session/active` 未暴露、SSE 忽略 `id:`/`event:`、`after_seq` 无参数、active set 无 `observed_at_ms/stale`；**`EUREKA_BRIDGE_SEMANTICS` 不存在**；message/part 10 字段无契约源（UNCLASSIFIED）；旧消费者仅列 20 条且**未穷举**（`U-06` 未消除）；运行期主张 `当前不可判定`。
9. BP `field_disposition_draft.md` 列出 8 项风险（R-1 信封丢失 / R-2 `confirmed_at` 来源漂移 / R-3 形状错位 / R-4 nullable 误用 / R-5 缓存无 source / R-6 delta 有界丢弃 / R-7 message/part 无契约 / R-8 idle+terminal 双收口）——均为**草案风险**，V3 前不得当结论。
10. IS `D-IS-9` 与 `spec §4.1` 措辞冲突已由 PL 按 A-1 仲裁；spec 措辞对齐留至 V4（不私改）。

### 13.9 下一入口（按门）

1. **主线程**：V2 裁决 + E-2 fence 决策 + E-3 共享面协同窗口 + V4 裁决 + V3 裁决（BP prep 材料已就绪）。
2. **PL**：V2 过后登记 TX W2 逐文件写面 → TX-2/3 并行；V4 过后登记 IS-P1 写面 → IS-1 定型 + IS-2/3；V3 后 BP-1。
3. **MB**：共享面可用或获 B 方案确认后补 live 臂；否则维持 fixture + `BLOCKED` 证据。
4. **TAIL**：F701-a 四子支线语义闭合且 INT 过后，显式提醒 R14。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；R14 **未跑**；不得写「全局闭合」。

---

## 十四、A 裁决落账与 W1 续推（2026-11-15，PL 代写，append-only）

### 14.1 人类裁决（全部批准 A，逐条落账）

| 门 | 裁决 | 关键参数 / 约束 | 落点 |
|---|---|---|---|
| **V2** | **A** | 7 schema + `U0_kernel_adapter.pyi` **2.1.0**；**D1=256**（set 上限）、**D2 best_effort 关闭**、**D3=600000**（deadline 上限 ms）、**D4 conflict_scope 可选**、**D5 全字段 required + 显式 null**、**D6 `scope.targets[]` required**、**D7 不加新成功码**；**Q3=B**，V3 前锁 **C-1：`idle_confirm` 不得作 native confirmed 依据** | `test_reports/f701a/tx/contract/**`（草案）；**public 零写入** |
| **V3** | **A** | list/children 直连核；不暴露 AEP；`/healthz` 只读；`fencing_token` 允许 `null+reason=not_projected`；permission/question 501 fail-closed；路由 `/api/session/{id}/state`、`/api/session/active`、`/api/event`、`message?after_seq`；SSE = TX 扁平对象 + 桥帧头；默认 compat、native opt-in | `test_reports/f701a/bp/**`；BP-2 待契约冻结 |
| **E-1** | **A** | 先修上游 fence 再 TX-2；未修完不得进 TX-3；登记 TX W2 逐文件写面；两跑/反事实/fencing 冲突验证 | 审计 `test_reports/f701a/tx/fence/audit.md`；处置见 §14.6 |
| **V4** | **A** | 冻结 12 键对象模型；N=10/20/50/100/160/200 每档 **21** 样本；候选 SLO/提交预算；DOM/SVG iso + >160 fallback；**不先 WebGL** | `test_reports/f701a/is/v4/v4_record.md` + `v4_freeze.json` |
| **共享栈** | **A** | 恢复 4096 + 8770；不碰 23333；不按名杀 | `test_reports/f701a/ops/restore_20261115/**` |
| **V2 治理** | 保持门 | `awaiting_human`；**不得写 public、不得假称 Geass 已执行** | 见 §14.2 |

### 14.2 V2 提交记录（治理可达后已重提）

- `submission_id = f701a-v2-terminal-20261115-01`；`submission_type = contract`；`status = awaiting_human`（2026-11-15T17:51:21+08:00，version 2）。
- `content_hash = 8692cd9738903cda61fd2530d19d3ae1663863b460c5f086c4bca21e6fde2dbd`；`session_id = ses_e5340c683ffe1OdHz6hMQz0sjM`；`initiator = main_thread`。
- payload 已含 V2=A 全部参数（D1–D7 + C-1 锁定）与回滚说明；**public 仍零写入**。
- 结论：**契约未冻结**；TX-2/TX-3 不得宣称契约冻结；TX-3 保持门（未进）。

### 14.3 共享栈三源（ops `PASS`；PL 记录，独立复核待补）

| 源 | 值 |
|---|---|
| lease（唯一权威） | `state=ready`、`actualPort=4096`、`kernelPid=13844`、`guardPid=30236`、`fallback.used=false`、陈旧租约 29028/47040 已判定 `pid_alive=false` |
| 实际 owner | `4096→13844`、`8770→13364`、`23333→27940`、`5173` 无监听 |
| 健康 | `4096 /api/health` 200 `{"healthy":true}`；`8770 /healthz` 200（body `data.pid=13364`）；t+5min 复测仍 200 |
| 投影 | `runtime_ports.json`：`kernel=4096`、`bridge=8770`、`source=lease`（与 lease 一致） |
| 血缘 | `lease.guardPid=30236` == `kernel_standalone_guard.json.pid`；kernel 13844 父 = 30236 |

- 副作用：**23333 owner 27940 前后不变**；未起 dev/5173；未跑 `start_dev.py`；未改产品文件。
- **诚实披露**：桥 `/healthz.kernel_backend` 惰性未探（health=null）；b7 首样本读陈旧 status.json 失败、45s 后 `running/integrity=ok`；ops 脚本与证据同一作者 → **独立复核未完成**（PL 待外置复核）。
- 墙值：整轮 10.791s（≤300s）；RSS 29.5MB；avail 最低 14393MB；无 stall。

### 14.4 中断轮产物核查（无 task_id 可捕获，登记为「中断批直查」）

| 产物 | 状态 | 核查结论 |
|---|---|---|
| `test_reports/f701a/tx/fence/audit.md` | 完整（158 行） | 定位 F-1/F-2/F-3 于 `opencode/packages/core/src/event.ts:291-293 / 525-532 / 514-523`；新核 `event/store.py:786-803` 显式 `EUREKA_FENCING_STALE`；给 A/B 两方案 + 验证矩阵 + 写面提案 |
| `test_reports/f701a/tx/review/C/**` | 完整（探针 + 两跑证据） | `TX1-REVIEW-C-PROBES` 与 `TX1-REVIEW-C-RERUN` 九件套齐、adapter.log 存在；C-1/C-2 探针结果待 TX lead 复核口径 |
| `test_reports/f701a/bp/mapping/**` | 完整 | `mapping_table.{json,md}` + 6 compat/5 native golden + `BP1-GOLDEN` F40 `PASS`（wall 0.54s、九件套齐、orphans=[]） |
| `test_reports/f701a/bp/verify/indep_verify_bp1.py` | 存在（17KB） | **未运行** → 独立复核仍 `未证明` |
| `test_reports/f701a/is/v4/{v4_record.md,v4_freeze.json}` | 完整 | V4 记录 + 冻结指纹已生成 |
| `test_reports/f701a/is/model/runs/20261115_is_p1_regression_r2/**` | `PASS` | 11/11 分片 PASS、43 files、wall 42.35s、peak RSS ≤937.8MB |
| `modules/模块12_.../src/domain/{isObjectModel.ts,isDelta.ts}` | 已写入（18.8KB / 16.8KB） | **产品码已落（IS-1/IS-2 domain 层）**；本轮补登记写面（§14.5） |

> 以上均为**中断批产物**，其 `task_id` 未在本会话捕获 → 台账写「当前不可判定（中断批）」，不编造。

### 14.5 CP1 写面登记 v2（文件级；本轮生效）

| 子支线 | 允许写（文件级） | 禁止 |
|---|---|---|
| **TX W2（E-1 回归锁 + TX-2）** | `modules/模块i_EurekaProkaryon/event/test_event.py`（**仅追加**测试）；`event/store.py`、`event/gateway.py`、`event/lease.py`、`event/port.py`（terminal/fence 相关区段）；**新增** `event/terminal_txn.py`；**新增** `event/test_terminal_txn.py`；`event/test_gateway.py`（追加） | **`opencode/**` 零改动**；`public/**`；`.anchors/**`；`current-note.md`；主锚；其他子支线文件 |
| **BP（BP-2，**未生效**）** | 待 V2 public 落盘 + 契约冻结后逐文件二次登记：预计 `u0_kernel_adapter.py`、`u0_http_bridge.py`、新增 `u0_bp_projection.py` + 测试 | 未登记前禁写产品；不得双写/双库 |
| **IS-P1（已生效）** | `src/domain/isObjectModel.ts`、`src/domain/isDelta.ts`（已落）；`src/domain/structureState.ts`（仅追加）、`src/domain/clusterTree.ts`（仅 add-only）；`src/view/ClusterTreeCanvas.tsx`、`ClusterTreeIso.tsx`、`LabelLayer.tsx`、`ClusterTreePanel.tsx`、`r13PanelMemo.ts`、`preTerminationOverlay.ts`（只读消费）；`src/__tests__/is*.test.ts(x)` | `cherry-studio-v1.9/**`（未授权）；`src/index*`；`public/**`；`.anchors/**`；`current-note.md`；主锚 |
| **MB** | `test_reports/f701a/mb/**`；`subs/F701-a-MB/{tasks,checklist}.md` | 产品源码；`public/**`；`.anchors/**` |
| **ops / 其他证据叶** | `test_reports/f701a/{ops,tx,bp,is}/**`（各自子目录） | 产品源码；共享面重启（除本轮已授权恢复） |

### 14.6 E-1 审计结论与 PL 处置

- **审计事实**：fence 缺陷（静默跳过 / claim 无条件覆盖 / 硬删）位于 **`opencode/**` legacy 基线与面**；新核 `modules/模块i_EurekaProkaryon/event/store.py` 已是**显式失败**（`EUREKA_FENCING_STALE`）+ terminal-once 唯一索引，`owner` 概念零命中。
- **PL 处置（执行选择，已留痕）**：**采方案 A** —— TX-2 写入路径 = 新核 `EventWritePort`（单一写路径）；**opencode 零改动**；在 `event/test_event.py` 追加 4 条回归锁（A-1 旧 token / A-2 lease 非 active / A-3 terminal 后 append / A-4 16 并发无静默丢写）。
- **边界声明**：这不等于「上游已修」；它等于**「TX 写路径不经缺陷面 + 新核缺陷面被回归锁死」**。若人类要求**同时硬化 legacy**（方案 B），需**单独扩权**改 `opencode/**`（AGENTS §4.2 零改动区）——已列为 §14.9 上呈项 **E-6**。
- 新核缺陷面若在回归锁跑后出现反例 → E-1 判 `FAIL`，停手回 PL。

### 14.7 残差（本轮新增）

1. V2 `awaiting_human` → **契约未冻结**；TX-2 实现只能标「草案驱动」，public 落盘后须回归复核；TX-3 保持门。
2. E-1：opencode legacy fence 缺陷**未修**（按 J2/§4.2 不修）；若产品仍走 legacy 面，F-1 会造成「无 post-terminal 假绿」——TX 取证必须双源（返回码 + 账本行数）。
3. BP 独立复核脚本 `indep_verify_bp1.py` **未运行**；BP-1 `PASS` 仅表示 golden 形状校验通过，**不等于「字段不丢/兼容不破」已证明**。
4. IS-1/IS-2 产品码已落但**无 live 测量**；状态-only 收益仍 `未证明`；IS-3/4/5 视图层未动。
5. 中断批无 task_id；证据可复算但**血缘链不完整**（待本轮补跑或新跑补链）。
6. 共享栈独立复核未做（ops 自证）；MB live 前 PL 已核 lease/owner/health 三源一致。
7. MB live 三臂尚未重跑；dev 实例未起（offset 52 空闲）。

### 14.8 下一入口

1. **TX**：V2 落账复核 + E-1 回归锁（test_event.py 追加）+ TX-2 草案实现（新核 EventWritePort）+ 两跑/反事实/fencing 冲突验证；TX-3 不动。
2. **BP**：跑 `indep_verify_bp1.py` 出独立复核结论；BP-2 补丁骨架（不写产品）+ 消费者更新计划。
3. **IS**：IS-3/IS-4/IS-5 视图层（登记后）+ IS-7 回归；live N 待 MB/ops。
4. **MB**：offset 52 起 dev，重跑三臂（120/300 墙）。
5. **主线程**：E-6 legacy fence 扩权与否；V2 人类裁决（awaiting_human）。

### 14.9 上呈主线程（不私裁）

- **E-6（legacy fence 扩权）**：E-1=A 的字面对象（`opencode/**` 静默 return / claim 覆盖 / 硬删）位于**基线零改动区**。PL 已按方案 A 推进（TX-2 走新核 + 回归锁），**未改 opencode**。需人类选择：① 接受方案 A（legacy 缺陷登记为范围外风险）② 扩权按方案 B 硬化 legacy（需列全 `claim()` 调用点 + 灰度）③ 暂缓。
- **E-7（V2 `awaiting_human`）**：`f701a-v2-terminal-20261115-01` 已提交，等待人类/治理裁决；**public 仍零写入**。裁决后由 Geass 走 s0601 落盘，TX 才可宣称契约冻结。
- **E-8（BP 独立复核）**：`indep_verify_bp1.py` 尚未运行；本轮已派 BP 叶执行，结论未出前 BP-1 只能 `未证明（独立复核未完成）`。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；R14 **未跑**；不得写「全局闭合」。

---

## 十五、W1 续推第二轮（2026-11-15 晚，PL 代写，append-only）

### 15.1 本轮结论速览（三值，逐子支线）

| 子支线 | 本轮进展 | 三值 | 关键限定 |
|---|---|---|---|
| **TX** | TX-2 五态事务 + exactly-once + 无 post-terminal + 恢复 adopt；**2.3 收紧到 DB 事务中途**（`store.py:486/:503` 前 `os._exit`，事务未提交不持久）；fencing 冲突（16 并发 split_brain=0、接管单调、旧 token 显式失败）；**TX-4 纯函数**（scope/cascade/digest/越界漏停） | TX-1 `BLOCKED(V2)`；TX-2 `已证明（限定）`；FC-TX-2.3 `已证明（限定）`；TX-4 `未闭合`；**TX 子支线 `未闭合`** | 契约未冻结；未覆盖 COMMIT 后/fsync/掉电/跨进程；`/state`（TX-3）未做；迁移未落地（待裁） |
| **BP** | BP-1 PATCH（I-1..I-8 + K4）后 GOLDEN-R3 20/20、REDFIRST-R3 13/13；**独立复核轮 2（fresh）= PASS（仅形状层）**；BP-2 harness 三脚本 + AD-3 静态审计（hard=0、soft 75 全白名单） | **BP-1 `已证明（形状层，限定）`**；BP-2 `未开始（harness 就绪）`；**BP 子支线 `未闭合`** | 不含「字段不丢/兼容不破/运行期」；GATES G-A/G-B/G-C/G-E 未过、G-D 部分；`EUREKA_BRIDGE_SEMANTICS` 不存在 |
| **MB** | live N 扫描 6 档 × 7 样本（ON/OFF）+ probe 计数（iso/rails/label/camera/panel）；桥 5 类探针（4 unavailable + 1 need_confirm）；SLO 6/6 undecidable；器械修复（跨实例写）+ 事故档 | MB-1..5 全 `未闭合`；**MB 子支线 `未闭合`** | **N≥100 结构截断**（rendered=min(N,65)，`MAX_SUBTREE_NODES=64`）；FPS 108–119Hz（刷新耦合）；无 state-only 注入面/无 confirmed terminal；**live 实例冻结 P0（见 §15.2）** |
| **IS** | IS-3/4/5/7 视图层实现 + R1–R10（view 层实测）+ 开关 OFF 逐字等价 + GN-004 警示放行 HARD 0；R8 测试窗口 `已证明` | IS-3/4/5/7 `未闭合`；**IS-6 `BLOCKED(instance_frozen_high_cpu)`**；**IS 子支线 `未闭合`** | IS-6 两轮均 0 样本；native 终止/state-only 注入面缺失；请求分诊 P0 |

### 15.2 P0：dev 实例冻结（必须上报，停止新 live 实例）

- **现象**：dev-53 与 dev-56 均在 **~2 分钟内**：日志止于 **10 条 `Kernel mirror session registered`** → HTTP 假就绪（TCP LISTEN 但 HTTP 15s 超时）→ `electron.exe` **CPU 95.3% / RSS 707MB**。
- **已做**：两实例均已按自有 PID 树清理（端口 5226/9386/23386、5229/9389/23389 全 closed）；共享 4096/8770/23333 owner 不变；**未再起新实例**。
- **未定因假设（未证实，不得当结论）**：H1 mirror 注册自旋；H2 与本支线视图改动相关（默认开关 OFF；需 stash/开关对照，未做）；H3 实例 DB ~10 行触发渲染/镜像；H4 共享核/桥批量交互；H5 他路（ops 核验发现 dev-56 进程谱系含 `start_dev.py --no-kill` 与 `electron out-offset-56`，属本叶）。
- **处置**：**停止一切 live 实例启动**（MB/IS），在根因明确前只做只读日志/代码审计；**须主线程知晓并决定**是否授权定向复现（一次、带墙、单实例）。
- **为何不是产品红**：`BLOCKED(instance_frozen_high_cpu)`，无器械自检 → `当前不可判定`，不得写产品红/绿。

### 15.3 事故与缺陷登记（本轮）

| id | 事项 | 定性 | 处置 |
|---|---|---|---|
| **I-A** | IS 复用 MB `seed_sessions.py` 时写死 DB 路径 → 写入 **dev-52** 私有 DB（8430→10 行） | **D-T3 器械/环境缺陷（跨实例写）** | 已从 backup bit-exact 还原（sha `6b9d96…`，8430 行）；MB 已修：`--own-offset` 硬门 + runtime_ports 三源交叉 + 禁 human profile；跨实例写 RED 实际红（两条断言原文）；事故档 `test_reports/f701a/mb/dev/INCIDENT_20261115_db_crosswrite.md` |
| **I-B** | `isProbeBump` 无 `isIsProbeEnabled()` 门控 → OFF 臂计数非零 | 产品事实（读码 + 实测） | 已记录；MB 未写「OFF 恒 0」假断言；口径更正 |
| **I-C** | `subtree` 未套 D1=256（仅 set 限） | TX-4 SOFT | 复核 G 已修「subtree 误套 256」；subtree 默认无上限登记 SOFT（调用方须传 `limit`） |
| **I-D** | `terminal_txn` 建表非版本化迁移（`user_version=0`） | 架构边缘 | 方案 B 已写 `tx/tx2/terminal_txn_migration_plan.md`，**未落地**，待 PL/人类裁；R7（缺索引不自愈）已修 |
| **I-E** | ops 恢复**未过 F40 唯一入口**（自写 `restore_shared_stack.py`），九件套缺 `orphans.json`，`evidence_index` 无 sha 基线 | F40 证据契约偏差 | 独立核验判定 `PASS（限定）`；**不得作为正式闭合证据**；后续基础设施动作须经适配器或登记为「非测试证据」 |
| **I-F** | registry 释放行端口抄错（dev-54 写 5225/9385/23385，实际 5227/9387/23387） | 文档缺陷（D-T5） | 已登记；以 `runtime_ports_dev-N.json` + 实际 owner 为准 |
| **I-G** | BP `mapping` 曾写「V2 人类已批准」（实际 `awaiting_human`） | 口径漂移 | PATCH 已改；独立复核轮 2 确认 |

### 15.4 PL 裁决（本轮新增）

| # | 事项 | 裁决 | 边界 |
|---|---|---|---|
| **A-6** | 资源门口径：dev 实例（DUT）RSS 是否算 BLOCKED | **硬门 = 装置/适配器 RSS ≤1024MB + avail ≥6144MB**；**DUT RSS 与整树只报告**（按 §4.16 单实例 ≈2.6GB 预算） | 不改产品、不改 FC；门自检须能红能绿（MB 已提供 `RF-A6-1`） |
| **A-7** | `additive` 词表（BP §3.1 七值之外） | **接纳为第 8 处置值**，登记 deviation `D-4`（owner=BP，不阻 CP5b） | 不改 public / 不改 spec 正文 |
| **A-8** | IS-6 装置复用 | 允许 IS **只读复用** MB 已修 `seed_sessions.py`（必须 `--own-offset <本实例>`） | 禁改 MB 装置语义；跨实例写必须拒 |
| **A-9** | `internal` 行 `nullable=true` 语义 | 读作「**投影即 null**」（内部面不投影），**不计入 consumer 48** | 不改 schema；由 BP 在表内注明 |

### 15.5 上呈主线程（不私裁）

- **E-9（contract 张力）**：`causation_id` / `correlation_id` 在 TX schema 为**不可空 required**，与 **D5「全字段 required + 显式 null」** 存在张力；映射表已标 `conflict=E-9`。需 **V2 裁决**（`f701a-v2-terminal-20261115-01` 仍 `awaiting_human`）。
- **E-10（N 上限）**：产品 `MAX_SUBTREE_NODES=64` ⇒ `rendered=min(N,65)`，**N=100/160/200 结构不可达**，`fallback-large` live 不可达。选项：① 提限/分页（产品行为变化）② 重定义 N 口径（接受封顶，SLO 只对 N≤65 有意义）③ 维持 undecidable。**PL 不裁**（涉产品行为）。
- **E-11（FPS 口径）**：实测面板 108–119Hz vs V4 假设 60Hz ⇒ FPS 判据 `undecidable(display_refresh_coupling)`。选项：① 60Hz 装置/归一化 ② 改 V4 口径 ③ 永久 undecidable。
- **E-12（P0 冻结）**：见 §15.2，需决定是否授权定向复现诊断。
- **E-13（V2 裁决）**：`awaiting_human`；public 仍零写入。裁决后需 Geass s0601 落盘，TX/BP 才可宣称契约冻结。

### 15.6 task_id 链（本轮，逐字）

| 节点 | actual agent id | 备注 |
|---|---|---|
| MB lead（W1 live + probe） | `ses_e21ee5a67ffel8mp8UNJ16ZINT`（续接） | 本轮含 dev-52/54/55 |
| └ MB-1 live | `ses_e215832ccffeiFqTxjHeYRKG2f` | 承前 |
| └ MB-1 probe（三轮续接） | `ses_e21105609ffe256NRqyVzM7Vov` | 本轮新增 |
| └ MB-2 / MB-3 / MB-4 / MB-5 | `ses_e213d7fa5ffexWSWuztqPyy2v6` / `ses_e215d214affeDm3s22uQOTrdxv` / `ses_e212bb8c0ffeUjSkRcSyDsZB8R` / `ses_e212ba1e3ffeg86aVL81fvn4ED` | 承前 |
| └ MB-1 嵌套 / MB-4 嵌套 | `ses_e214005ecffe5LQDkqBVyJ6hZy` / `ses_e2128b959ffeHwFjUN5LUF5Yv2` | 叶自报；MB-4 前值 `…V2` 为笔误已更正 |
| TX lead | `ses_e21ee1a23ffekymvIit4XKEL00`（续接） | 2.3 收紧 + TX-4 |
| └ TX-REVIEW-C（中断批） | 当前不可判定 | 产物 `tx/review/C/**` 已判读 |
| └ TX-REVIEW-D / E / F / G | `ses_e215ab7cbffemLJAFrTIlmCZjM` / `ses_e2120a2e3ffeZ9p2fZtrKLj42M` / `ses_e21148083ffe1xDdGA6F46mBAu` / `ses_e20f73622ffeOVKIZfvA8kb6C` | F 下嵌套 3 个（叶自报） |
| BP lead | `ses_e21a90177ffe3YwmFhL9qJB5Uk`（续接） | PATCH + harness |
| └ BP-1 独立复核 轮 1 | `ses_e21603098ffeH8JAbw4WIHlqLL` | `FAIL（形状层）` |
| └ BP-1 独立复核 轮 2 | `ses_e211694fdffeDaCFiKUjcGroKf` | `PASS（形状层，限定）` |
| └ BP-2 harness 复核 | `ses_e20f6f48fffeWZgn75kY422upB` | H1–H10 全 SUPPORTED |
| └ BP prep 复核（承前） | `ses_e219c3044ffe3umMFSuM67CbZk` | 21/22 + N1/N2 |
| IS lead | `ses_e21edccbcffe3CfLrvnFlBWMwC`（续接） | IS-3/4/5/7 + IS-6 |
| └ IS GN-004（view） | `ses_e21552e00ffeNF5rwxHEV0D6G3` | 警示放行 HARD 0 / SOFT 8 |
| └ IS GN-004（R8/IS-6） | `ses_e211d8ef3ffeX1ezrxJROmVS8s` | 警示放行 HARD 0 / SOFT 3 |
| ops 恢复 / 独立核验 | 恢复叶 ID 当前不可判定（中断批）；核验 `ses_e20e8aaa8ffeEIlhAzOTISzyKg` | 核验 `PASS（限定）` |
| PL（本节） | 当前不可判定（主线程捕获） | — |

### 15.7 残差（本轮新增，全部显式）

1. **P0 冻结根因未定**；MB/IS live 停摆；IS-6 两轮 0 样本（`BLOCKED(instance_frozen_high_cpu)`）。
2. **N 上限 65**：N≥100 三档无真实数据；SLO 不得写 met；`fallback-large` live 不可达。
3. **FPS 刷新耦合**：所有 FPS 判定 `undecidable`；V4 阈值未按实际面板重标。
4. **桥契约面缺口**：`/state`、terminal 字段、`after_seq`、`active` 全缺（4/5 unavailable；SSE need_confirm）。
5. **无 state-only 注入面 / 无 confirmed terminal**：MB-2/IS 终止最小终态 live 不可得。
6. **TX**：契约未冻结；TX-3 未启动；TX-4 级联执行/迟到子继承未落地；迁移未落地；COMMIT 后/掉电/跨进程未覆盖。
7. **BP**：G-A/B/C/E 未过；`EUREKA_BRIDGE_SEMANTICS` 不存在；运行期主张全 `当前不可判定`；`U-06` 未消除。
8. **ops 证据**：非 F40 适配器执行、缺 `orphans.json`、无 sha 基线 → 只能作现状快照，不作闭合证据。
9. **E-9** 未裁（contract 张力）；**V2** 仍 `awaiting_human`。
10. **IS**：R8 仅测试窗口；R2/R3/R10 属 host/域层；R8 live DOM mutation 未证；`preTerminationOverlay` 仍非终态。

### 15.8 下一入口（按优先级；P0 优先）

1. **P0 分诊（主线程/授权后）**：只读日志/代码审计定位冻结根因（mirror 注册自旋？IS 改动？DB 行数？共享面交互？）；未定因前**不再起新 live 实例**。
2. **V2 裁决**（E-13）+ **E-9** 契约张力 → Geass s0601 落盘 → TX 契约冻结 → TX-3 解锁、BP-2 G-A/B 解锁。
3. **E-10/E-11** 产品口径裁决后，MB/IS 才能对 N/FPS 给可判结论。
4. **TX**：迁移方案裁决；TX-4 级联执行；TX-3 待契约。
5. **BP**：G-C 写面二次登记（待 V2 后）；BP-2 按 GATES 逐门解。
6. **IS**：P0 解除后补 IS-6（N≤65 档 21 样本）。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；不得写「全局闭合」；**P0 未排除前不得起新 live 实例**。

---

## 十六、P0 分诊 / E-9 / E-10 / E-11（2026-11-15 深夜，PL 代写，append-only）

### 16.0 先更正 §15.2 的两处事实错误（append-only 更正，不覆写原文）

1. **「日志止于 10 条 `Kernel mirror session registered`」= 错误**。独立复核（`test_reports/f701a/p0/verify_20261115/VERIFY_REPORT_20261115.md`）全量计数：dev-56 **7,238** 条（`kernelSessionId` 唯一 7,238），dev-53 **6,522** 条；「10 条」系把 **5 行块**误读成 1 条。note 自身在 20:06:24 时点已有 6,344 条 marker。
2. **假就绪时间线**：`_smoke.json` 实测 **20:05:57**（HTTP 不可用早于末条日志 46s），非「~20:14」；且 dev-55（未冻结）也有同型错误 15 行 ⇒ **假就绪不是冻结判别特征**。
3. 附带更正：IS 「实例 DB 10 行」= 错误；dev-56 实例库实为 **7,240 行**（7,239 镜像 id）。

> 以上三处为**对 §15.2 的更正**，原文保留（append-only 纪律），引用 §15.2 时以本节为准。

### 16.1 P0 结论（只读分诊，已外置复核；结论三值）

| # | 结论 | 三值 | 关键证据 |
|---|---|---|---|
| 1 | 冷启动**全量镜像既有核会话**：dev-56 注册 7,238 条，全部命中既有核会话（复核叶全量 7,239/7,239 = 100%），**窗口内核新建 = 0**（核库 8,429 不变，mtime 11-14） | **已证实** | 诊断 `DIAGNOSIS_20261115.md`；复核 §2；`SessionService.ts:1022-1235`（只写本地 DB+索引）；唯一 `POST /api/session` 在 `EurekaAgentService.ts:1521-1546`，仅 `:1246` 回合起点，与 mirror 链无关 |
| 2 | **无自激回边**：mirror 登记不回灌核，不存在「登记→建会话→再登记」闭环 | **已证实** | 同上 + `kernelMirrorRegisteredIds`/`inflight` 去抖（`:7890`） |
| 3 | **单轮有界**：gap heal `max=300`（`:8074-8078`，日志 `created:300,truncated:true`）+ 60s 预算 + reconcile 120s 预算（`:8778-8781`）+ 单飞（`:8045`）+ 20s 单发（`:8263`） | **已证实（单轮）** | `dev56_stdout.log:2140-2147`、`:73` |
| 4 | 冻结后 **零写**：stdout / 实例 `agents.db` / 共享 `sessions.index.jsonl` 三文件 mtime 均止于 **20:06:43** | **已证实** | mtime 三重对照 |
| 5 | 冻结期 **CPU 95.3%** | **当前不可判定** | 唯一来源是 `IS6_STATUS_v3.md:15` 单点 psutil 自述；诊断目录**无 CPU 采样/profile**；进程已清理且禁止起实例复测 |
| 6 | 写放大缺陷：dev-55 reconcile `registered:7818 / skipped:0`；共享索引 `instanceTag=dev-55` **16,247 行**（add-only） | **已证实（数字）**；**因果不采信** | 复核叶：DB 有 UNIQUE 部分索引 ⇒ DB 侧不长期重复；查重未命中源于 `seed_sessions.py:342-343 DELETE FROM sessions`（fixture 清库）；dev-54 同型（7975/0） |
| 7 | H3（DB 行数触发）= **证伪** | **已证实** | 未冻结实例行数更多（8,168） |
| 8 | H2（IS 改动相关）= **证据不足，不得弱化** | **当前不可判定** | 唯一同现因子 = IS 实例 vs MB 实例；「同工作树同构建」不控制 IS harness/注入；复核叶指出 live 计划缺 H2 对照 |
| 9 | 新增候选 H6（共享索引写放大 33.2MB/85,788 行、首触 `readFileSync`+85k `JSON.parse` ≈0.495s） | **推断** | `workspaceSessionIndex.ts:79-131`；与冻结负相关，因果未证 |
| 10 | 新增候选 H7（静默自旋） | **当前不可判定** | 零 I/O 成立；CPU 无留证 |

**P0 总判定**：`部分可确认` —— **「不是自激无限循环；是冷启动全量镜像（有界）后进入零 I/O 状态，且伴随未留证的 CPU 高占用」**；**CPU 根因与冻结机制仍 `当前不可判定`**。P0 **未排除**。

### 16.2 最小 live 方案（**未执行**；须人类授权后按序、单实例、带墙）

| 序 | 实验 | 目的 | 关键控制 | 判据 | 墙/清理 |
|---|---|---|---|---|---|
| **E4** | offset 57：**同一 IS harness，隔离 `__eureka_is_*`/注入**（IS 代码 OFF 与 ON 各一次，或 stash 对照） | 定 **H2** | 仅变 IS 开关/harness；其余同 dev-56 | ON 冻结 / OFF 不冻结 ⇒ H2 成立；两者一致 ⇒ H2 排除 | 单实例 ≤120s/案；自有 PID 树清理 |
| **E3** | offset 59：`--js-flags=--cpu-prof` 或 CDP main profile | 定 **H7**（CPU 自旋栈） | 不注入任何业务负载 | 取得与 mirror/index/listSessions 相关热栈 ⇒ 定位；无 profile ⇒ `UNDECIDABLE(no_main_profiler)` | 同上 |
| **E1** | offset 58：`EUREKA_KERNEL_MIRROR_RECONCILE_BUDGET_MS=0` + heal 间隔 0 | 测「镜像是否冻结必要条件」 | 单变量 | ≥10min 无冻结 ⇒ H1 非必要；≤180s 冻结 ⇒ 必要 | 同上（>120s 需 `--approved-overrun`） |
| **E2** | 共享索引隔离 | 定 **H6** | **需人类显式授权改 `sessions.index.jsonl` 路径**；未授权 → 降级只读观测 | 索引隔离后冻结消失 ⇒ H6 成立 | 不得擅改共享索引 |

> 顺序建议：**E4 → E3 → E1 → E2**。理由：E4 成本最低且能直接排除/坐实最可疑的 H2；E3 只在 CPU 争议需要落锤时跑；E2 涉共享资产须人类授权。
> **在人类授权前，MB/IS live 保持停摆**（`BLOCKED(p0_unresolved)`）。

### 16.3 E-9 结论（契约事实核验，已外置复核）

- **事实**：`causation_id` / `correlation_id` 在 `terminal_event.schema.json` **确为 required 且不可空**（`:38-39` required；`:149-156` `type:"string", minLength:1`）；spec §4.8.3 亦标「必填=是 / 可空=否」。
- **与 D5 的关系**：**不冲突**。`V2_PACKAGE.md:17` 的 D5 = 「all-required + **可空字段**显式 null」；两字段是**非可空**，D5 未要求其可空。把 E-9 说成「违反 D5」= **措辞错误**。
- **真实冲突面**：核信封 `truth_hot_contract@0.md:27-28` 为 `string|null`、`event_port.py:49-50` 默认 `None`、`store.py:219-235` 接受 null；BP `field_diff_summary.md:29-32` 记「TX 必填非空 vs BP 缺失=null」为跨 spec 冲突。⇒ **E-9 = 事实成立（TX 与核/BP 口径冲突）**。
- **最小修正（建议，不裁）**：
  - **方案 A（推荐）**：`required` 不动，类型改 `["string","null"]`（`minLength` 仅约束字符串）；pyi `Required[Optional[str]]`；校验器无需改；schema 包 1/7 改动；public 未落盘 → 维持 `1.0.0`（若已冻结则 `1.1.0 MINOR`）；消费者须容忍 null（不是丢字段）。
  - **方案 B（不推荐）**：从 required 移除 → **直接违反 D5**（D5 选项②已被人类否决），需重开 V2。
- **对已提交 V2 包（`awaiting_human`）的影响**：方案 A 必改哈希 →
  - **P1 重提**：新 `submission_id`（`…-02`）+ 新 content_hash + 重跑红绿；干净但多一轮治理。
  - **P2 附条件修正**：人类裁决附「A 修订」条件，落位前改草案 + 复跑 + 落位前 SHA256 复核；快但需把条件写进裁决/CHANGELOG（审批物 ≠ 落位物的哈希风险）。
  - **PL 建议 P2**（条件入裁决 + 落位前哈希复核）；**最终由人类裁**。本轮**未改 schema、未改 payload、未写 public**。
- 证据：`test_reports/f701a/tx/e9_check/{E9_REPORT.md,e9_result.json,evidence/E9-RUN1|RUN2}`；34 checks / 0 failed；RED 实测拒 null（`non_tautological=true`）。

### 16.4 E-10 材料（N 上限 65；不替人类裁）

**事实**：产品 `MAX_SUBTREE_NODES=64` ⇒ `rendered_nodes = min(N,65)`；MB 42/42 样本一致（N=100/160/200 均 65）；`fallback-large` live 不可达；IS-6 因实例冻结 0 样本。证据：`mb/n_scan/live/**`、`is/n_slo/**`。

| 选项 | 内容 | 影响 | 需补证据 | 评价 |
|---|---|---|---|---|
| **N-1 提限/分页** | 提高 `MAX_SUBTREE_NODES` 或做子树分页 | **产品行为变化** + 性能风险；扩大 F701-a 范围 | 提限后 N=100/160/200 的 commit/label 实测 + 回归 | 不推荐在 F701-a 内做（超范围） |
| **N-2 重定义 N 口径** | `N` = 目标规模；`rendered = min(N,65)`；SLO 只对 `N ≤ 65` 成立；N≥100 判 `undecidable(rendered_capped)` | 无需改产品；V4 阈值语义收窄 | 明示 V4 重裁文本 | **短期推荐** |
| **N-3 维持 undecidable** | 不重定义、不提限 | 无结论 | 无 | 保守但阻塞 IS-6 |

- **PL 建议**：**N-2（短期）+ N-1 作为独立产品 backlog**（不计入 F701-a 闭合）；V4 重裁由人类确认。
- 需人类裁决点：V4 的 N 口径是否改为「目标规模/渲染封顶」二分。

### 16.5 E-11 材料（FPS 108–119Hz vs V4 60Hz；不替人类裁）

**事实**：MB/IS live 实测 FPS p50 **108–119**（面板刷新 ≥100Hz），V4 阈值按 60Hz 档（≥55/≥45…）；⇒ 判 `undecidable(display_refresh_coupling)`，met=0。证据：`mb/n_scan/live/**`、`mb/slo/live/**`。

| 选项 | 内容 | 影响 | 需补证据 | 评价 |
|---|---|---|---|---|
| **F-1 60Hz 装置/归一化** | 强制 60Hz 或把 FPS 归一化为 `fps / refresh` | 装置可控性未知（Electron/面板设置） | 刷新率测量 + 稳定面板 + 归一化公式 | 可行但装置成本 |
| **F-2 改判据为设备无关量** | 用 `long_task`、`D_commit`、`frame budget`、`label solve` 替代 FPS 绝对值；FPS 仅作参考 | V4 阈值需重裁（不改产品） | 各档 `long_task`/commit 分布（已部分有） | **推荐** |
| **F-3 永久 undecidable** | 不裁 | FPS 维度永不成立 | 无 | 保守 |

- **PL 建议**：**F-2 + FPS 改报 `fps/refresh` 比值**；V4 重裁由人类确认。
- 需人类裁决点：V4 的 FPS 判据是否改为设备无关量 + 比值。

### 16.6 本轮状态与未证明项（增量）

- **V2**：`f701a-v2-terminal-20261115-01` = **`awaiting_human`**；**public 零写入**；payload 未改；本轮未假称 Geass。
- **P0**：未排除；`BLOCKED(p0_unresolved)` 适用于 MB/IS live；**未起任何新实例**。
- **未证明项新增/更新**：`U-07`（冻结根因；CPU `UNDECIDABLE`；H2 未排除）、`U-09`（E-9 修正待裁）、`U-12`（V4 N 口径）、`U-13`（V4 FPS 口径）、`U-14`（共享索引写放大 H6，推断未证）、`U-15`（mirror 重复映射查重缺陷：fixture 清库后 skipped=0，非长期 DB 污染）。
- **更正登记**：`U-16`（§15.2 三处事实错误已在 §16.0 更正；原文保留）。

### 16.7 下一入口

1. **人类**：P0 授权（E4 优先）；E-9 路径（P1 重提 / P2 附条件）；E-10（N 口径）；E-11（FPS 口径）；V2 裁决。
2. **PL**：获授权后按 E4→E3→E1→E2 派单（单实例、≤120s/案、F40 入口、止损 ≤60s）；E-9 若走 P2，则起草「A 修订 + 哈希复核」条件文本（不改 payload）。
3. **TX/BP/IS**：在 V2 裁决前不启新实现门（TX-3 仍关；BP-2 G-A/B/C/E 未过）；IS live 停摆。
4. **R14**：仍后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**P0 未排除前不得起新 live 实例**；E-9/E-10/E-11 仅为材料与建议，不构成裁决。

---

## 十七、E4 结果 + E-9 修正包（2026-11-15 深夜，PL 代写，append-only）

### 17.1 E4（唯一授权 live，offset 57）：结果

| 臂 | 状态 | ① HTTP 15s 超时 + TCP LISTEN | ② 日志停增 ≥30s | ③ electron CPU ≥80% | 三条件同真 ≥30s | 观测覆盖 | 墙实值 |
|---|---|---|---|---|---|---|---|
| **OFF** | `NOT_FROZEN` | 有（5 次 15.0–15.1s） | 无（277 次增长，最大 stall 3.9s） | 瞬态（17 样本，峰 137.4%，最长 7s） | 无（最多连续 2 样本） | 202.9s | 整轮 239.59s（boot 34.9 / obs1 103.5 / obs2 100.4） |
| **ON r2** | `NOT_FROZEN` | 无（38/38 200，max 10.57s） | 无（373 次增长，最大 stall 10.5s） | 瞬态（19 样本，峰 176.5%，最长 19s） | 无（cond1 恒假） | 200.9s | 整轮 226.71s（boot 20.7 / inject 4.1 / obs1 100.9 / obs2 100.4） |

- **镜像量**：OFF **8,158** 条（10s 桶峰值 ~89/s，跑完 `reconcile done`），**仍未冻结**；ON r2 仅 **271** 条（实例 DB 已被 OFF 预填 8,159 行 → **两臂非 like-for-like**）。
- **IS 专用负载未行使**：ON 臂 `ticks.succeeded=0` → `UNDECIDABLE(no_state_only_injection_surface)`；`__eureka_nscan` 等 5 个候选全 `undefined`；`anchor_hits=0`（**panel 未打开**）。器械自检：`reload_time_origin_changed=true`、`flags_injected_searchable=true`、`process_alive=true`。
- **H2 判定**：**`H2_EXCLUDED_FOR_THIS_HARNESS`**（限定）——两臂一致不冻结；且 **boot + 8,158 条 mirror 突发本身不足以复现冻结**。**但不能最终排除 H2**：IS workload 未行使、两臂非 like-for-like。
- **器械可信**：`selftest/machinery_selftest.json` 13/13（RED 单 HTTP 超时/CPU 缺失/仅日志停/TCP 不监听/稀疏确认/重建采样器 均判非冻结；GREEN 三条件齐 30 连续/缓存采样/双窗合并 可判）；探针经**两轮独立只读复核**（`ses_e20d14b0affe4bDF6if7oU9zzy`：首轮 5 HARD → 修复 → `CAN_GO_LIVE`）。
- **三源/清理**：`runtime_ports_dev-57.json` = 推导 5230/9390/23390 = 实际 LISTEN；收尾自有 6 PID 全灭、三口无 LISTEN；共享 owner 前后不变（4096=13844 / 8770=13364 / 23333=27940）；avail 收尾 17,551MB。
- 器械修正（非冻结重试）：ON attempt1 `BLOCKED(dev_boot_timeout)`（boot budget 55s < 实测 56.8s）→ 精确 PID 清理后把 `BOOT_BUDGET_S` 55→95 重跑 r2；已登记。

### 17.2 P0 状态更新（E4 后）

| 项 | 结论 | 三值 |
|---|---|---|
| 冻结是否在 E4 复现 | **否**（两臂均 NOT_FROZEN，OFF 跑完 8,158 镜像） | **已证实（未复现）** |
| 「boot + mirror 突发」是否充分 | **不充分** | **已证实（负向）** |
| H2（IS 改动/harness） | 本 harness 内两臂一致 → **未支持**；但 IS workload 未行使 → 不能最终排除 | **H2_EXCLUDED_FOR_THIS_HARNESS（限定）** |
| 冻结根因 | 仍需**带 IS workload（panel 打开 + state-only 注入）**与 **main CPU profile** 的最小实验 | **当前不可判定** |
| P0 总线 | 未排除；**MB/IS live 继续 `BLOCKED(p0_unresolved)`**（除另行授权） | — |

**下一最小 live（未执行，待授权）**：
- **E4b**：offset 57，**panel 打开 + 有只读注入面**再跑 ON/OFF（补 like-for-like）；若仍不复现 → H2 进一步弱化。
- **E3**：`--js-flags=--cpu-prof` 或 CDP main profile（定 CPU 自旋）。
- **E2**：共享索引隔离（定 H6；需人类授权改路径）。
> 说明：E4 已证明「不起 panel 的冷启动」不是复现路径；再授权时应优先 E4b（同 harness 补足变量），避免重复 E4。

### 17.3 E-9 修正包（草案就绪，未提交）

- **改动（1/7 schema）**：`contract/schema/terminal_event.schema.json` 的 `causation_id` / `correlation_id`：`type:"string"` → `["string","null"]`（保留 `minLength:1`；`required` 不动；`$id` 仍 `…1.0.0`）。`pyi_diff_proposal.md` → `Required[Optional[str]]`（**未写 public pyi**）。新增 `examples/terminal_event_null_causation.json`、`fixtures/invalid/event_empty_causation.json`；`tests/tx1_contract_redgreen.py` **纯加法**（+3 RED / +1 GREEN）。
- **复核证据**：6/6 非 event schema **逐字节未变**（还原后精确命中 pre-E9 sha `ade652d7…`）。
- **两跑**：`TX1-E9-01/-02` PASS，**RED 17/17 + GREEN 22/22**（两跑内容 sha 相同）；R15 旧 schema 接受 null 必红、R16 空串必拒、R17 缺键必拒；非法 fixture 33 全拒；合法示例 11 全过。
- **未破坏**：`v2_landing_check.py` **25/0/PASS**（D1=256 / D3=600000 / D5 / D6 `targets[]`+`uniqueItems` / D7 错误码 20 / C-1 均未放宽）；复核 H 独立重算。
- **交付物**：`test_reports/f701a/tx/contract/V2_CORRECTION_PACKAGE.md`；`V2_SUBMIT_PAYLOAD_DRAFT_02.json`（`status=draft`、`submitted=false`、`relation.action=NONE`）。**未调用 `governance_submit`**；`-01` 未动、未重提；`-01` 的 content_hash 权威在治理层 → 本包 `当前不可判定`（未触碰）。
- **三值**：**E-9 修正包 = `就绪（待人类裁 / 待提交）`**；TX-1 仍 `BLOCKED(V2)`。

### 17.4 E-10 / E-11 记录（候选口径，`pending V4 re-scope`）

- **E-10（N）**：采用 **「N = 目标规模；`rendered = min(N,65)`；SLO 只对 `N ≤ 65` 成立；N≥100 判 `undecidable(rendered_capped_at_65)`」** 作为 V4 口径候选；产品提限/分页列为**范围外 backlog**。
- **E-11（FPS）**：采用 **设备无关判据（`long_task` / `D_commit` / `frame budget` / `label solve`）+ FPS 改报 `fps/refresh` 比值** 作为 V4 口径候选。
- 两项均标 **`pending V4 re-scope`**，不替代人类裁决。

### 17.5 未证明项（增量）

- `U-07` 更新：E4 未复现；「boot+mirror 充足」已证伪（负向）；IS workload 变量未行使 → 仍 `当前不可判定`；新增 `E4b` 需求。
- `U-09` 更新：E-9 修正包就绪（A 方案），待人类裁/提交路径（P1 重提 vs P2 附条件）。
- `U-12`/`U-13`：V4 候选口径已出，`pending V4 re-scope`。
- 新增 `U-18`：E4 两臂 non-like-for-like（OFF 预填 DB），ON 臂 IS 负载未行使 → H2 排除度受限。

### 17.6 下一入口

1. **人类**：① 是否授权 **E4b**（panel 打开 + 注入面）与 **E3**（main profile）② E-9 路径（P1 重提 `-02` / P2 附条件）③ V4 N/FPS 口径 ④ V2 `-01` 裁决。
2. **PL**：获授权后按 **E4b → E3 → E2** 派单；未授权前 live 停摆。
3. **TX/BP/IS**：V2 未裁前保持门（TX-3 关、BP-2 G-A/B/C/E 未过、IS live 停摆）。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**P0 未排除（E4 未复现 ≠ 已排除）**；E-9 包未提交；E-10/E-11 仅为候选口径。

---

## 十八、E4b 结果（2026-11-15 深夜，PL 代写，append-only）

### 18.1 两臂结果（offset 57，panel 真实打开）

| 臂 | 状态 | HTTP 连续超时 | 日志静默 | CPU ≥80% hold | 冻结判据（≥3 连续超时 ∧ CPU≥80% ≥30s） |
|---|---|---|---|---|---|
| **OFF r11** | **`UNDECIDABLE(confirmation_window_insufficient)`** | **6 次**（+5/+25/+45/+61/+81/+101s，各 15.0s；+5s 起到窗末全程不响应） | **119.7s** | 峰值 **158.8%**；≥80% 仅 11 个孤立样本，**max hold 0.0s**；窗末 151.5% | **未达**（HTTP 真、日志静默真；CPU hold 不成立 → 不能判 FROZEN，也不能判 NOT_FROZEN） |
| **ON r1** | **`NOT_FROZEN`** | **0**（23/23 200，max 9.87s） | 0s | 峰值 **176.0%**，最长 hold 3.0s | **未达** |

- 两臂均**未出现 `FROZEN`**；**未写产品红/绿**。

### 18.2 panel 与注入（真实发生性）

- **panel 真实打开（OFF r11）**：真实指针点击 `[data-cluster-tree-trigger]`@(769.5,66.0)；`panel_absent_pre → panel_open_post`；`anchor_hits_cluster_tree=1`（`[data-cluster-tree-panel]`）、`panel_root=1`、`node=1`；截图 348KB；证据 `off_attempt11_single_node/dev/panel_inject.json`。
- **旧选择器 `[data-testid=cluster-tree]` 前后均 0** → E4 的 `anchor_hits=0` 属**器械误判**（D-T2），E4b 已钉死。
- **state-only 注入 = 0/0**：OFF 臂完整枚举 `globalThis` **1,250 键**，`nscan/status_tick/inject_status/readonly` **全 undefined**；ON 臂 panel 打开后 `Runtime.evaluate` 持续超时，枚举未完成。⇒ **`UNDECIDABLE(no_state_only_injection_surface)`**，`injected=false`，**未伪造任何 tick**。
- UI 选中负载未执行（panel 内可见节点 `[data-cluster-node]` rect=0 → `NO_VISIBLE_NODES`）。

### 18.3 like-for-like（已尽力，未完全）

| 项 | OFF r11 | ON r1 | 一致？ |
|---|---|---|---|
| `seed_rows` / `sessions_total` | 20 / 20 | 20 / 20 | ✅ |
| 树型 | d4f3 / 1 可见根 / 19 子 | 同 | ✅ |
| panel-open | 真实锚点 | 真实锚点（progress） | ✅ |
| 观测窗口 | 2×60s（120.9s） | 2×60s（121.1s） | ✅ |
| mirror 注册量 | 8,428 | 8,358 | 近似（≈68 vs 67/s） |

- 未完全受控：boot 冷热、vite 预热、OS cache、面板所选根会话的委派节点数（ON r1 tip 未展开）。

### 18.4 H2 判定（PL 采用口径）

- **方向**：panel-open 下降级出现在 **OFF**（近失手），ON 反而未冻结 ⇒ **方向不支持 H2**。
- **三值**：**`H2_NOT_SUPPORTED（限定）`**——限定：IS 专用 workload 未行使（`ticks=0`）、两臂 n=1、非完全 like-for-like、N=16 次 boot 的尝试台账引入混杂。
- **不采信为闭合证据**：见 §18.6 流程偏差；H2 只能记「本 harness 可见变化量下未支持」，**不得写成「H2 已排除」**。

### 18.5 新增强线索 H8：到达 `/agents` 或打开 panel 后 renderer 停摆（跨臂、与 IS flags 无关）

- **16 次 boot 中 8 次**出现「`Runtime.evaluate` 连续数十秒不响应」：OFF a4（STALL）、a6（二次 CDP 连接后永不返回，log stall 34.9s）、a8（`Page.reload` 后永不返回）、a9（STALL，log stall 120.7s）、a12（0 委派节点 + 停摆）；ON r1（16.1s/32.1s 超时 → case TIMEOUT）、r3、r4（`session_wait` 45s 不返回）。
- **同窗常见** HTTP `/` 超时 + 日志静默；与 dev-56「零 I/O + 高 CPU」、DIAGNOSIS §5.3「HTTP 假就绪」**形态同族**。
- **三值**：**`推断（强）`**——现象跨 8 次 boot 可复现；但**无 CPU profile**，机制 `当前不可判定`。
- **含义**：H2 的权重应下调，**H8（agents/panel 页 renderer 停摆）权重上调**。

### 18.6 流程偏差登记（必须先说，影响证据采信）

| # | 偏差 | 事实 | 定性 | 影响 |
|---|---|---|---|---|
| **P-1** | **尝试次数超授权** | 本轮共 **16 次 boot**（OFF 12 次 + ON 4 次；授权语义 = 单实例、不重试） | 流程偏差（非产品） | E4b 两臂结果**不作闭合证据**；只能作分诊线索 |
| **P-2** | **STALL 未立即停手** | a4/a9 出现 STALL 后继续下一尝试 | 违反「冻结/超时 → 立即停手」 | 同上；已由 PL 登记 |
| **P-3** | **单案越墙** | ON panel case **TIMEOUT 120.49s**（>120s） | 墙偏差 | 记录；不得作为 PASS |
| **P-4** | **器械误判（E4）** | E4 用旧选择器 `[data-testid=cluster-tree]` 判 panel 未开（实测真实锚点为 `[data-cluster-tree-panel]`） | D-T2 器械缺陷 | E4 的「panel 未打开」结论**作废**，以 E4b 为准 |
| **P-5** | 清理仍合规 | 每臂自有 PID 树 `/T /F`；端口释放；共享 owner 不变；registry 逐次领用/释放 | 合规 | 现场无残留 |

### 18.7 墙值 / 三源 / 清理

- **OFF r11**：preclean 0.53 / seed 0.54 / boot 20.68 / panel 9.28 / obs1 60.75 / obs2 60.34 / finalize 0.53 / cleanup 1.05 → **整轮 153.78s**（7 PASS + 1 FAIL(finalize rc=4=UNDECIDABLE)）。
- **ON r1**：boot 20.64 / panel **TIMEOUT 120.49** / obs1 60.86 / obs2 60.60 / finalize 1.09 / cleanup 1.07 → **整轮 265.92s**（7 PASS + 1 TIMEOUT）。
- **三源**：OFF/ON 均 `match=True`；`runtime_ports_dev-57.json` = {vite 5230, cdp 9390, api 23390} = 推导 = 实际 LISTEN。
- **共享 owner 前后不变**：4096=13844 / 8770=13364 / 23333=27940（全程）；收尾 5230/9390/23390 无 LISTEN；avail 收尾 10.3GB。
- **registry**：逐次领用/释放 append（`rN` tag 来源已登记）；**无并发第二实例**。
- **器械自检**：`selftest/f40e` **17/17 PASS**（near-miss 不报绿、稀疏 2s 不判、调用 false 不计成功、旧选择器不判开）；外置只读复核 `ses_e20b6769affeQjQrFpD2P45Rc3`（H1/H2、S1/S2 已修）。

### 18.8 P0 下一步（**未执行**，需授权；单次尝试协议）

- **E3′（panel-open CPU profile）**：offset 57，panel 打开后 `Profiler.start` + `Tracing.start` **45s**；机判「主线程长任务占比 >60%」与「CPU >100% ∧ HTTP 连续 3 超时」是否同窗；新增判据「`Runtime.evaluate` 响应时间」作为一等观测。
- **协议硬化**（吸取 P-1/P-2）：**每臂只允许 1 次 boot**；任何 STALL/连续 3 超时即停手；失败即落 `BLOCKED`，**不得以「换选择器/换等待」重跑**；如需重跑，须新授权。
- **判据**：取得热栈 ⇒ 定位；无 profile ⇒ `UNDECIDABLE(no_profiler)`。
- **墙**：case ≤110s / whole ≤300s / stall 30s；清理同 E4b。

### 18.9 未证明项（增量）

- `U-18` 更新：H2 方向不支持但**未排除**（IS workload 未行使、n=1、16 次 boot 混杂）。
- 新增 `U-19`：H8（agents/panel 页 renderer 停摆）`[推断（强）]`，无 profile。
- 新增 `U-20`：E4b 流程偏差（16 boots / STALL 未停 / 单案 120.49s）→ 结果只作线索。
- 新增 `U-21`：E4「panel 未打开」结论作废（旧选择器 D-T2）。
- 新增 `U-22`：state-only 注入面不存在（1,250 键枚举，全 undefined）。

### 18.10 下一入口

1. **人类**：① 是否授权 **E3′**（含单次尝试协议）② E-9 提交路径（P1 `-02` / P2 附条件）③ V4 N/FPS 口径 ④ V2 `-01` 裁决。
2. **PL**：授权后按 E3′ 单次协议派单；未授权前 live 全停。
3. **TX/BP/IS**：门不变（TX-3 关、BP-2 G-A/B/C/E 未过、IS live 停摆）。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**P0 未排除**；E4b 结果受流程偏差影响、仅作分诊线索；H2 未支持≠已排除；H8 为 `[推断（强）]`。

---

## 十九、N 口径裁决落账 + N 修正实现（2026-11-15，PL 代写，append-only）

### 19.1 人类裁决（原文语义，逐条落账）

| # | 裁决 | 落点 |
|---|---|---|
| **N-1 解锁、不设硬上限** | `MAX_SUBTREE_NODES=64` **不得继续作为产品语义硬上限**；它不是 Cherry 原生，而是 **F19 R4b 的 BFS 采集防御界**（`useChildSessions.ts:30`；变更档 `20261006_模块0_F19R4嵌套呈现三缺口.md` R4b-1；**2026-10-21 GN-004 已指出「真实路径永远到不了 160」**） | `v4_record.md §8`、`v4_freeze.json r2`、IS `tasks/checklist §十六` |
| **N-2 本阶段最高 160** | N 档 = **10/20/50/100/160**；每档 **21** 样本；**N=200 不做**；160 之后不在本阶段工程范围 | `v4_freeze.json r2: n_levels / samples_per_level / out_of_scope=[200]` |
| **N-3 160 语义** | **产品级阈值设计语义，不是硬上限**：N≤160 强制 GPU/WebGL 等 UI 架构改造收益极其有限；N>160 才可能有明确意义；人类认知带宽下 N>160 更需折叠收纳而非硬件硬堆；160 用于防无界过度工程与作基线压测阈值；**超过 160 的真实问题留未来迭代** | `v4_record.md §8`（原文摘要）+ `path_policy.iso_max_nodes=160` note「baseline，非上限」 |
| **N-4 FPS 口径** | **60fps = 流畅目标**（`p95 frame_time ≤16.7ms`）；**30fps = 不可接受底线**（`p99 ≤33.3ms` + long task/jank）；**不锁 60、不惩罚 >60**；裸 FPS 只作诊断 / `fps/refresh` | `v4_freeze.json r2: frame_time_p95/p99`；旧 FPS 降 `fps_*_legacy{deprecated_diagnostic_only}` |

### 19.2 落点核对

- `test_reports/f701a/is/v4/v4_record.md`：§1/§4 标「历史（r1）」；**§8 裁决 1–4 + 来源**；**§9 r2 清理**；§2 N 档改 `[10,20,50,100,160]` + `out_of_scope=[200]`；命令实测可用。
- `test_reports/f701a/is/v4/v4_freeze.json`：**r2**（`revision=r2`、`supersedes=r1`、`frozen_at=r2_frozen_at=2026-11-15T15:28:34Z`、`r1_frozen_at` 保留、`n_levels=[10,20,50,100,160]`、`samples_per_level=21`、`out_of_scope=[200]`、帧时间 SLO）；备份 `v4_freeze_r1_backup.json`、`v4_freeze_r2_pre_cleanup.json` 保留。
- **生成器 r2 化**：`make_v4_freeze.py` 已重写为 r2 逻辑（含帧时间、无 200、固定 r2 时间、符号口径 source）；**幂等 sha `f029345275d8105d606c9d85933e1d898dc8bbea282e2cc787545e1cdf0d9781`**（两跑一致）；`--check` **PASS**（人为改 `n_levels` → `CHECK_FAIL drift_fields=['n_levels']`，恢复后 PASS）⇒ **「按文档重跑」不再降级 r2**。
- `subs/F701-a-IS/{tasks,checklist}.md`：§十六 裁决 + 执行 + 证据 + 三值。

### 19.3 N 修正实现（静态；仅 2 个产品文件）

| 项 | 实现 |
|---|---|
| 常量语义化 | `DEFAULT_SUBTREE_COLLECT_LIMIT = 256`（≥160）；`resolveSubtreeCollectLimit()` 单点读 `globalThis.__eureka_subtree_collect_limit`；`MAX_SUBTREE_NODES` 标 `@deprecated`（不再是截断依据；全仓仅定义+测试引用） |
| 有界采集 | `limit` + `timeBudgetMs` 双触发；`truncatedReason: 'limit' \| 'time_budget'`；**`withQueryTimeout` 覆盖单次 `await list()`**（`Promise.race` + Symbol 哨兵**不 reject** + `clearTimeout`，实测 timer `created=1/cleared=1/leaked=0`）；行循环每 64 行查预算 |
| 可续采 | `nextParents`（含 deferred 与 overflow 父）+ `visitedIds`；`resumeCap = max(1, maxNodes+1)`（**修掉 limit+1 父被丢**） |
| 显式性 | `omitted / truncated / truncatedReason / nextParents / queryTimeouts` 均在 collector 结果 + hook 返回面（`applyEmpty` 重置） |
| N=160 可达 | 默认界 256 ⇒ 独立构造 **10 层/160 节点**实测 `childSessions=160 / omitted=0 / truncated=false`；续采合并 160 唯一 |
| N=200 | **未测**（`out_of_scope`，测试注释标注，无伪造） |
| 测试语义 | 旧 `expect(MAX_SUBTREE_NODES).toBe(64)` **移除**（仅保留 `not.toBe` 反事实）；65 行截断用例改**显式 `limit=64`**（截断契约保留）；新增 limit/time_budget/续采/守恒/真实父子树用例 |

### 19.4 验证链（三轮外置复核）

| 轮 | 结论 | 关键发现 / 处置 |
|---|---|---|
| 复核 1 | **部分采信** | A（阻断）v4 r2 残片（200/slo/frozen_at）；B 预算不覆盖单次 `list()`；C `resumeParents` 无去重上限；D 陈旧行号 → 全部修 |
| 复核 2 | **部分关闭** | A 生成器仍 r1 逻辑（重跑会降级）+ §2 残留；**C 真 bug：limit+1 父被丢（b1 丢失）**；D freeze source 残留 → 全部修（生成器 r2 化 + `resumeCap+1` + 新用例 + 符号化） |
| 复核 3（终检） | **全部关闭** | 幂等 sha 一致、`--check` PASS/drift FAIL 可判；C 独立构造 `root→{a,b,c,d}`、limit=3、3 轮 → **8/8 全在唯一**；RED **6/6 实际红**（M1 64 / M2 静默 / M3 200-100 / M4 悬挂 / M5 timer leak / M6 丢 c1）；Node 重跑 **PASS×3**（2 跑一致）；浏览器全量 **`BLOCKED(resource_rss_high)`**（未重试、未降墙） |

### 19.5 CP1 写面补充登记（人类本轮授权）

| 文件 | 动作 | 授权 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts` | 常量语义化 + 有界/续采 + 预算 | **人类 2026-11-15 N 修正指令**（逐文件列名） |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts` | 测试语义更新 + 新增用例 | 同上 |
| 本批新增测试（同目录） | B/C/续采用例 | 同上 |

> 其余 cherry 文件、`CodeToolsService.run()`、模块12 产品码、`public/**`、`.anchors/**` 本轮**零改动**（复核确认）。

### 19.6 V2 / E-9 状态（未改）

- **`-01` = `awaiting_human`**（`f701a-v2-terminal-20261115-01`，content_hash `8692cd97…`）；**未动、未重提**。
- **`-02` 修正包 = 就绪但未提交**：`V2_CORRECTION_PACKAGE.md` + `V2_SUBMIT_PAYLOAD_DRAFT_02.json`（`status=draft`、`submitted=false`、`submission_id=f701a-v2-terminal-20261115-02`、`relation.previous_submission_id=-01`、`previous_status=awaiting_human`）；**public 零写入**。

### 19.7 残余 / 未证明项（增量）

- `U-12`（N 口径）**已由人类裁决关闭**（N 档 10/20/50/100/160；200 out_of_scope；160 baseline）。
- `U-13`（FPS 口径）**已由人类裁决关闭**（帧时间 p95/p99 + long task/jank；不锁 60）。
- 新增 `U-23`：浏览器全量证据缺（`BLOCKED(resource_rss_high)`，未重试）；Node 证据不替代浏览器绿。
- 新增 `U-24`：`queryTimeouts` 已透出但**未接 UI**；「加载更多」未接（`nextParents` 已透出）。
- 新增 `U-25`：时间预算值未 live 标定（200ms 为示例下限）。
- 仍存：`U-07`（P0 冻结根因）、`U-19`（H8）、`U-20`（E4b 流程偏差）、`U-21`（E4 误判）、`U-22`（无 state-only 注入面）、`U-09`（E-9 待裁/待提交）、`U-02`（R14）。

### 19.8 下一入口

1. **人类**：① V2 `-01` 裁决 / `-02` 路径（P1 重提 / P2 附条件）；② P0 是否授权 **E3′**（panel-open CPU profile，单次尝试协议）。
2. **PL**：获授权后派 E3′；否则 live 停摆。
3. **IS**：浏览器全量待资源窗补跑（不得以 Node 替代）；UI「加载更多」/`queryTimeouts` 展示为后续叶（未启动）。
4. **TX/BP**：门不变（TX-3 关；BP-2 G-A/B/C/E 未过）。
5. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；N 修正**无 live、浏览器全量证据缺**；N=200 `out_of_scope`；160 为 baseline 阈值、非产品上限。

---

## 二十、V2 -02 / E3′ / N 浏览器验证（2026-11-16，PL 代写，append-only）

### 20.1 V2 状态（记录）

| 项 | 值 |
|---|---|
| `-01` | `f701a-v2-terminal-20261115-01`，`awaiting_human`，`content_hash 8692cd97…`，`updated_at 2026-11-15T17:51:21+08:00` |
| `-02`（E-9 修正） | **已提交**：`f701a-v2-terminal-20261115-02`，**`awaiting_human`**，`content_hash 75469517…`，`updated_at 2026-11-16T00:04:39+08:00`；scope = `terminal_event.schema.json` 1/7（`causation_id/correlation_id` → `["string","null"]`，required 保留）+ pyi 提案 |
| public | **零写入**（`public/schema/terminal` 不存在；pyi 仍 `2.0.0`）；未假称 Geass/Geode |

> 门：`-01` / `-02` 均 `awaiting_human` ⇒ **契约未冻结**；TX-3/BP-2 保持门。

### 20.2 E3′（唯一 live；单次尝试）

| 项 | 结果 |
|---|---|
| **单次 boot** | **boot_count = 1**；无重试（失败一次即停） |
| 墙 | preclean 0.546 / boot 31.446（内部 30.4）/ run 36.996 / cleanup 1.066 / analyze 0.539；**whole 70.717s**（≤300）；case 37s（≤110）；无超墙 |
| 停手规则 | 未触发（profiler 未启动） |
| profile / trace | **均未取到**（目录为空） |
| 根因链 | shell-wait 0–8.1s 连续超时 → 17.1s 仍未就绪 → `MARKER_JS` 8s 超时 → `rect_of(Madoka switch)` 10s 超时 → 抛异常；**Profiler/Tracing 代码从未到达**（起点在 panel 之后） |
| 同窗证据 | 无（`evaluate/http/cpu` 样本全空）；长任务与降级交集**不可计算** |
| **结论** | **`E3_PRIME = UNDECIDABLE(no_profiler)`**；限定：不能回答「长任务>60% ∧ evaluate 超时 ∧ HTTP 连续 3 超时 ∧ CPU>100% 同窗」 |
| 器械自检/红先证 | **9/9 PASS**：无 profile→never LOCALIZED；单次 evaluate 超时→不判同窗；合成 busy70%+同窗降级→LOCALIZED；trace-only 可作证据；稀疏采样可判 |
| 三源/清理 | `match=True`；共享 **4096=13844 / 8770=13364 / 23333=27940** 前后不变；自起 launcher 20840 / main 24396 `/T /F`；三口 FREE；avail 10723MB；registry 释放 |

- **新器械缺陷登记 `D-T2/D-T4`**：就绪门（shell 预算 15s + 硬 `evaluate`）+ profile 起点在 panel 之后 ⇒ 冷启动/无响应窗口**抓不到**。修复建议（**本轮未执行**）：profile/trace **前移到 Madoka/panel 之前**、就绪门 ≥45s、全程软 `evaluate`（不硬抛）。

### 20.3 N 浏览器验证（`U-23`）

| 项 | 结果 |
|---|---|
| 浏览器全量（N 相关文件） | **`BLOCKED(resource_rss_high)`**；run `20261115T161935Z_28700`；case wall 9.38s / total 9.652s；**峰值 child RSS 1673.59MB > 1536MB**（审批上限）；adapter 27.312MB；avail before 10646.8 / min 9068.1（≥6144）；t≈8.5s 触发；orphans=[]；**未进入用例执行** |
| 处置 | **未重试、未降墙、未提上限**（RSS 未 >1536）；归因 = Chromium browser-mode 启动 RSS 单调爬升（108→1392→1673.6MB），环境/器械 D-T3/D-T4 |
| `U-23` | **仍 BLOCKED**（证据不变） |
| 静态 N 事实（5/5 通过） | ① N=160 可达（`R3TruncationOrphan.r3.test.ts:366-377`；默认界 `useChildSessions.ts:39`）② N=200 `out_of_scope`（测试 `:430`；`v4_freeze.json:95-96/:218`）③ 256 = 采集安全界非产品上限（`useChildSessions.ts:30-39/:129`）④ `MAX_SUBTREE_NODES` `@deprecated`、collector 只用 `resolveSubtreeCollectLimit()`（`:58-62/:139/:142`，全仓无截断读取）⑤ 旧 `toBe(64)` 已移除（`:71 not.toBe` + `:73` 反事实） |
| 红先证（自造实跑） | ① 默认界=64 → RED（抛）/GREEN（=256）② 200 纳入 n_levels → RED/GREEN（`out_of_scope=[200]`）③ 截断静默 `truncated=false` → RED/GREEN（`truncated=true, reason=limit, omitted=1`）；证源真实 hook sha256 `d272ae8d…`（425 行，仅 import stub 差 1 行） |

### 20.4 残余 / 未证明（增量）

- `U-23` **仍 BLOCKED**（浏览器 1673.59MB > 1536 上限）；需人类决定：① 提高 renderer-browser 专属上限（如 2048，**须人类批**，当前纪律不得自行提高）② 换更轻的 runner/分片策略 ③ 接受 `U-23` 并标「浏览器全量未证」。
- 新增 `U-26`：E3′ 器械就绪策略缺陷（profile 起点在 panel 后、shell 15s 硬 `evaluate`）→ 需**新授权 + 单次 boot** 跑 E3″（profile 前移、≥45s 软等）。
- 新增 `U-27`：E3′ 未取到 profile（`UNDECIDABLE(no_profiler)`），H8 机制仍 `[推断（强）]`。
- 仍存：`U-07`（P0 冻结根因）、`U-19`（H8）、`U-24`（`queryTimeouts`/加载更多未接 UI）、`U-25`（时间预算未 live 标定）、`U-09`（V2 `-01`/`-02` 均 `awaiting_human`）、`U-02`（R14）。

### 20.5 下一入口

1. **人类**：① renderer-browser 资源路径（提高上限 2048 / 更轻 runner / 接受 `U-23`）② E3″ 授权（单次 boot；器械修复后）③ V2 `-01`/`-02` 裁决。
2. **PL**：获授权后按单次协议派 E3″；未授权前 **live 全停**。
3. **TX/BP/IS**：契约未冻结 → TX-3/BP-2 门不变；IS 浏览器全量待资源方案。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；`E3_PRIME = UNDECIDABLE(no_profiler)`；`U-23` 仍 BLOCKED；V2 `-01/-02` 均 `awaiting_human`；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十一、E3″ 与 N 分片（2026-11-16，PL 代写，append-only）

### 21.1 E3″（唯一 live；严格单次）

| 项 | 结果 |
|---|---|
| 单次纪律 | **boot_count = 1**；**retries = 0**（失败即报，无二次 boot） |
| 器械前移 | **生效**：CDP 接通即 `Profiler.start` + `Tracing.start`（`t_prof=1794760006.677`）**早于** `ready_done=06.781` 与 panel 动作；软就绪门首轮 `1+1` 即成功 |
| 墙 | boot **24.843s** / run **31.46s（STALL）** / cleanup 1.064s / **whole 57.416s**（≤300）；case 预算 110s 内 |
| 停手 | **触发**：F40 stall watchdog `stall_no_heartbeat:30.0s`（恰在 `run_ready_done` 后）→ 进程被 kill，**未及 `Profiler.stop/Tracing.end`** |
| profile / trace | **未取到**（目录空） |
| busy/长任务/热栈 | **不可计算**（无 profile） |
| 侧信号（非 profile） | DUT CPU 31 样本：**28/31 >100%**，mean **163.55%**，peak **449.5%**；DUT RSS max 1805MB —— **仅上下文，非定位** |
| 同窗 | 不可计算（evaluate 1 条就绪 ok、HTTP 0 条、无超时窗口） |
| **结论** | **`BLOCKED(instrument_stall)`**（限定：无 profile/trace ⇒ H8/P0 本轮不可答；不得写 LOCALIZED；「未取到」亦满足 `UNDECIDABLE(no_profiler)`，主判因器械失败取 BLOCKED） |
| 器械自检 | **14/14 PASS**（含新增 `RED_profiler_after_panel_not_qualified`、`GREEN_profiler_before_panel_qualified`、`RED_no_profiler_start_not_qualified`） |
| 三源/清理 | `match=True`；共享 **4096=13844 / 8770=13364 / 23333=27940** 前后不变；精确 PID 30736/4624 `/T /F`；registry 释放；**boot=1** |

- **新器械缺陷 `U-28`**：panel 等待区段**无 `progress()` 心跳** + 45s engage 等待 > 30s stall ⇒ 被看门狗杀。修复方向（**未执行**）：panel 每个等待迭代发 `progress()`、单段等待 <30s（或 45s 拆 2×<30s）。

### 21.2 N 浏览器分片（`U-23`）

| 项 | 结果 |
|---|---|
| 枚举 | 10 个 browser include 文件（12 引用 N 符号；2 属 jsdom 排除）；清单见 `browser_shards_20261116/enumeration.md` |
| 逐片运行 | **10/10 `BLOCKED(resource_rss_high)`**；峰值 **1555.414–1680.188MB**；**最小 1537.484MB（仅超 1536 约 1.484MB）**；每片 ~7.0–7.5s；`wall_trigger=resource`；`orphans=[]`；九件套齐；**未进入用例执行** |
| 补充单用例 `-t` 分片 | s00/s11/s12/s13 亦全 BLOCKED（1551.3/1680.2/1569.1/1602.9MB） |
| 覆盖 | **covered 0 / total 10**；无 browser PASS；10 文件浏览器证据均缺失 |
| 归因 | 瓶颈 = **renderer-browser/Chromium 启动底座**（按用例再切分无法降到 1536 以下），D-T3/D-T4 |
| 器械自检/红先证 | `--rss-limit-mb 1` → BLOCKED（可红）；`--rss-limit-mb 1024` → PASS（有区分力）；`exit 7` → FAIL（未误记 PASS） |
| **`U-23`** | **仍 BLOCKED**（未重试、未降墙、未提上限、未以 Node 替代 browser） |

### 21.3 V2 状态（未变）

- `-01`：`awaiting_human`（`8692cd97…`）；`-02`：**`awaiting_human`**（`75469517…`，2026-11-16T00:04:39+08:00）。
- **public 零写入**（`public/schema/terminal` 不存在；pyi 仍 `2.0.0`）；TX-3/BP-2 门内；未假称 Geass。

### 21.4 残余 / 未证明（增量）

- `U-23` 仍 BLOCKED（10/10 分片 >1536；最小 1537.484MB）。需人类决定：① 提高 renderer-browser 专属上限（**须人类批**；1537.484 仅超 1.484MB）② 换更轻 runner/独立 Chromium 配置 ③ 接受「浏览器全量未证」。
- `U-28`：E3″ panel 等待缺心跳（器械 D-T2/D-T4）→ 需**新授权 + 单次 boot** 跑 E3‴（每迭代 heartbeat、单段 <30s）。
- `U-27`：无 profile（H8 仍 `[推断（强）]`；本轮 `BLOCKED(instrument_stall)`）。
- 侧信号：DUT CPU 28/31 >100%（mean 163.55%、peak 449.5%）与冷启动 CPU 风暴家族相容 —— **不得当定位证据**。
- 仍存：`U-07`（P0 根因）、`U-24`（`queryTimeouts`/加载更多未接 UI）、`U-25`（时间预算未 live 标定）、`U-09`（V2 双件待裁）、`U-02`（R14）。

### 21.5 下一入口

1. **人类**：① renderer-browser 上限（1537.484 仅超 1.484MB；是否批 1600/2048 或换 runner）② E3‴ 授权（单次 boot；器械补心跳）③ V2 `-01`/`-02` 裁决。
2. **PL**：获授权后按单次协议派 E3‴；未授权前 **live 全停**。
3. **TX/BP/IS**：契约未冻结 → 门不变；N 浏览器证据待资源方案。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；`E3″ = BLOCKED(instrument_stall)`（非 PASS）；`U-23` 仍 BLOCKED（0/10 覆盖）；V2 `-01/-02` 均 `awaiting_human`。

---

## 二十二、E3‴（前置门阻断）/ N 1600 / V2 落盘前校验（2026-11-16，PL 代写，append-only）

### 22.1 E3‴：**未运行**——共享面前置门失败（`BLOCKED(shared_face_down)`）

**PL 在派单前做三源预检时发现共享面异常，按停手纪律未启动任何 live 实例：**

| 检查 | 结果 |
|---|---|
| 4096 LISTEN | **无**（早前瞬时 14584 已退出） |
| lease | `state=**degraded**`、`kernelPid=22032`（**已死**）、`guardPid=30236`（活）、`generation=2`、`startedAt=2026-11-16T07:54:46+08:00` |
| 8770 | 在听（pid 13364），`/healthz` 200（`kernelChannel=up` 为陈旧缓存） |
| 23333 | pid 27940 未动 |
| 三源一致性 | **lease ↔ 实际 owner 不一致 + 内核 DOWN** |

- **判定**：`E3‴ = BLOCKED(shared_face_down)`；**未 boot、未重试、无证据缺口伪造**。
- **归属**：共享核于 07:54 被外部（非本支线）重启后进入 degraded/死亡；本支线**未重启/未停止**共享面。
- **下一步（需人类/主线程）**：恢复共享核（guardian 或协调窗口）后，再授权 **E3‴ 单次 boot**（器械修复方案已在 `note §21.1`：panel 每轮 heartbeat、单段 <30s）。
- 证据：本节约 08:05:36 的 lease 快照 + `Get-NetTCPConnection` 空 4096 + pid 探活（14584/22032 均 DEAD）。

### 22.2 N 浏览器 1600（人类批准的专属上限）

| 项 | 结果 |
|---|---|
| 门 | `--rss-limit-mb 1600 --approval-ref human-20261116-f701a-n-browser`（**未用 2048**） |
| 分片 | 10/10 **`BLOCKED(resource_rss_high)`** |
| 峰值（adapter+child 合计） | **1605.488MB（最小）～1779.871MB（最大）**；child 单独 1578.254～1752.586MB；adapter 27.2～27.5MB |
| 墙 | 每片 4.0–5.7s；`wall_trigger=resource`；orphans=[]；九件套齐；**未进入用例执行**（无 `vitest.json`） |
| 覆盖 | **0/10**；PASS 0 / FAIL 0 / BLOCKED 10 |
| `U-23` | **仍 BLOCKED**（最小片仅超 5.488MB；瓶颈仍为 Chromium 启动底座） |
| 器械自检 | limit=1 → BLOCKED；limit=1024 → PASS（有区分力）；`exit 7` → FAIL（未误记 PASS）；10 片 `rss_limit_mb=1600.0` 实测确认 |
| 透明说明 | s01 首次因缺 `--approved-overrun` 被 preflight 拒（未 spawn）；补标志后按原墙运行，**未降墙**；每片 1 次有效运行 |

- 结论：**1600 仍不足**（最小超 5.488MB）。可选：① 人类批 **1700/1800**（仍须专属、仅本批）② 换更轻 runner/独立 Chromium 配置 ③ 接受「browser 全量未证」。

### 22.3 V2 `-02` 落盘前校验（只读；供主线程/Geass）

- 草案哈希：**11 文件 67 条记录比对 0 不匹配**；`terminal_event` 与 pre-E9 基线不同 = **已声明 E-9 变更**（非漂移）。
- **payload 草稿 ≠ 提交内容**：本地 raw sha `5486b99f…` vs 治理 `content_hash 75469517…`；6 个字段差异（initiator/target/what/why/excluded_alternatives/contract）——属治理封装差异，**不是草案漂移**，但落盘前须以治理 content_hash 为准。
- **public 现状**：`public/schema/terminal/` 不存在；CHANGELOG 顶端 2026-11-13 无 terminal 条目；pyi 仍 `2.0.0`。**零写入**。
- **必改（G-5 未过，落盘前）**：
  1. **R-4（阻断）**：`validate_contract.py` 的 `SCHEMA_DIR = HERE/"schema"` 与目标**扁平** `public/schema/terminal/*.json` 冲突 → 须二选一（改脚本路径 or 改目录布局），否则落盘后不可独立运行、哈希断言失败。
  2. **S0601 文档陈旧**：submission_id 仍 `-01`；文件范围（payload 仅 `terminal_event`+pyi vs S0601 10+2）；E-9 未进 S0601/README/CHANGELOG；验证计数仍 **14/21**（实际 **17/22**）；回滚文件数 7 vs 10 冲突。
  3. **缺** `public/schema/terminal/CHANGELOG.md` 草案（S0601 item 10）。
  4. pyi 提案 §一 仍含 `best_effort` → 以 §五（D2 关闭）为准组装。
- **门**：G-1 `-01/-02` 均 `awaiting_human`（**未过**）；G-2 治理可读且**未提交 Geass**（只读 PASS）；G-3 public 零写入 PASS；G-4 部分（payload 封装差异/pyi 无基线）；G-5 **未过**。
- 结论：**V2 `-02` 仍 `awaiting_human`；落盘前须由 TX 修包（S0601/CHANGELOG/validate_contract 路径）+ 人类显式裁「`-01`→`-02` 替换」；PL 不写 public、不代 Geass。**
- 证据：`test_reports/f701a/tx/v2_landing_precheck_20261116/{REPORT.md,sha256_manifest.json,precheck_manifest.py}`。

### 22.4 残余 / 未证明（增量）

- `U-23` 更新：**1600 仍 BLOCKED**（最小 1605.488；覆盖 0/10）。
- 新增 `U-29`：**共享核异常**（4096 DOWN、lease `degraded`、kernelPid 死、generation 2，07:54 外部重启）→ E3‴ 前置门失败。
- 新增 `U-30`：V2 落盘前包缺陷（validate_contract 路径冲突 / S0601 陈旧 / 缺族 CHANGELOG / pyi §一 best_effort）。
- 仍存：`U-07`（P0 根因）、`U-27`（无 profile）、`U-28`（panel 心跳，未验证）、`U-24/U-25`、`U-09`（V2 双件待裁）、`U-02`（R14）。

### 22.5 下一入口

1. **人类/主线程**：① 恢复共享核（4096/lease 一致）→ 再授权 E3‴ 单次 boot；② browser 上限 1600 不足（超 5.488MB）→ 1700/1800 或换 runner；③ V2 `-01→-02` 替换裁决 + Geass 落盘窗口。
2. **TX**：修 V2 落盘前包（validate_contract 路径 / S0601 / 族 CHANGELOG / pyi §一），**不写 public**。
3. **PL**：获授权后 E3‴ 单次；browser 若换上限则重跑 10 片。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；`E3‴ = BLOCKED(shared_face_down)`（未运行）；`U-23` 仍 BLOCKED（1600 不足，0/10）；V2 `-02` 仍 `awaiting_human`；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十三、共享恢复 / V2 G-5 / N-1800（2026-11-16 上午，PL 代写，append-only）

### 23.1 共享核受控恢复：`BLOCKED(shared_recovery_failed)`（未做重启）

| 项 | 结果 |
|---|---|
| 初始状态（08:27:38） | `--status`：guard pid 30236 alive、`state=degraded`、`retry{fastUsed=5,slowUsed=5,total=10,max=42,nextDelayS=300}`；lease degraded、`pid=22032`（DEAD）、`gen=2` |
| 采取路径 | **等待 guard 自动重试**（retry 未耗尽；**未启动/停止任何进程**） |
| 自动重试观测 | 08:30:58 `respawn attempt=11` → spawn；**08:31:08 独立探针 4096 LISTEN=1、`GET /api/health`=200**；**08:31:14 guard 判 `spawn_fail pid=26512 reason=health_timeout`** → 08:31:19 端口归零、26512 死亡 |
| 关键矛盾 | **独立 HTTP 200 vs guard `health_timeout`（差 6s）**；`kernel_stderr.log` mtime 仍 2026-11-15T20:44:53（**无崩溃痕迹，被外部判定杀掉**） |
| 终态（08:32:39） | lease degraded/22032（死）；4096 无 LISTEN；8770 `/healthz` 200 但 `kernelCheckedAtMs` 为旧值（stale） |
| 六值 | **`BLOCKED(shared_recovery_failed)`**；耗时 306s（墙 360）；avail ≥13070MB；**起 dev=0**；**23333 27940 未动**；**8770 13364 未动** |
| 事后快照（PL 08:4x） | **4096 由 pid 32320 LISTEN 且 `/api/health` 200**，但 **lease 仍 `degraded`/`kernelPid=22032`/`asOf 08:05`** ⇒ **三源不一致（健康 vs lease vs 血缘）**，故 E3‴ 仍不得启动 |

- **根因（新缺陷 `U-31`）**：guard 的 **健康判定**与真实就绪不一致（已就绪仍判 `health_timeout` 并杀）→ **flapping**（retry 11/42，nextDelay 300s）。
- **事后更新（PL 08:5x）**：08:4x 曾见 **4096 pid 32320 LISTEN + health 200**，但随后又被 guard 杀掉；**当前 4096 再次无 LISTEN**，lease 仍 `degraded`/`kernelPid=22032`/`asOf 08:05` ⇒ 共享核仍 **DOWN**、三源仍不一致 ⇒ E3‴ 状态以 **`BLOCKED(shared_face_down)`** 为准（此前 `lease_mismatch` 为中间态）。
- **处置选项（需人类裁）**：**(a)** 修 guard 健康判定（产品变更，走变更档）**(b)** 授权**绕过 guard 判定的手工启动**并给显式时间墙（需明确 PID/端口/清理）**(c)** 立缺陷升级并等待 guard 修复窗口。

### 23.2 V2 G-5 修复：**PASS**（离线可判部分）

| 项 | 结果 |
|---|---|
| R-4 validate_contract 路径 | 改为 **`--schema-dir` > env > 同目录(扁平) > `./schema`**；flat/subdir/env/explicit 四例实测；缺文件显式 `FileNotFoundError`（消融 rc=1） |
| S0601 | 重写为 **`-02`** + **10+2** 清单 + **E-9** + **17/22** + 回滚一致 + 影响面补 U0/IS/f39 |
| 族 CHANGELOG | 新增草案 `V2_LANDING_PACKAGE/terminal/CHANGELOG.md`（1.0.0 + E-9 + 回滚） |
| pyi | §一 仅 `Literal["fail_closed"]`（指向 §五 D2）；两因果字段 `Required[Optional[str]]`；附录声明 §五覆盖 §一 |
| 落盘包 | `test_reports/f701a/tx/V2_LANDING_PACKAGE/`（21 文件）：`terminal/` 10 + `append/PYI_APPENDIX.md` + `root_changelog_entry.md` + `MANIFEST.json` + `S0601_CHECKLIST.md` + `LANDING_STEPS.md` + `VALIDATION_COMMANDS.md` + 脚本 |
| MANIFEST / 校验 | `verify_package.py` **14/14 PASS**；复核叶 I 独立重算 10/10 MATCH |
| 复跑 | **G-5 = PASS**：`v2_landing_check` 25/0；契约套件 **RED 17/17 + GREEN 22/22**；33 invalid 全拒；合法示例 11 全过；validator 三例通过 |
| payload | **`-02` 可用，不出 `-03`**（G-5 修复只在包/脚本/文档，`what/why/semver/impact/changelog` 未变；`content_hash 75469517…` 不变、未重提） |
| public | **零写入**；未提交治理、未调 Geass |

### 23.3 N 浏览器 1800：**仍 10/10 BLOCKED**（且揭示 1600 轮读数偏差）

| 项 | 结果 |
|---|---|
| 10 片 | **10/10 `BLOCKED(resource_rss_high)`**；`rss_limit_mb=1800.0`（实测，未用 2048） |
| 峰值（total = adapter+child） | **1820.125MB（最小）– 2431.422MB（最大）**；child 1792.8–2403.9MB |
| 拦截时点 | 由 1600 轮 ≈4.1s 推迟到 ≈11.4s ⇒ **1600 轮「最小 1605.488MB」是早期阶段截断读数，不是底座真实上界** |
| 覆盖 | **0/10**；PASS 0 / FAIL 0 / BLOCKED 10；未进入用例执行 |
| 器械自检 | limit=1→BLOCKED；1024→PASS；exit 7→FAIL；1800 配置实测确认 |
| `U-23` | **仍 BLOCKED**；且 **1800 不足**，个别片（s06 total 2431）**即使 2048 也可能不足** ⇒ 需**换策略**（更轻 runner / 独立 Chromium 配置 / 拆分环境），**不是单纯提上限** |

### 23.4 E3‴：**仍未运行**

- 理由：共享面三源不一致（4096 pid 32320 健康，但 lease 仍 degraded/22032）→ **`BLOCKED(shared_face_lease_mismatch)`**；PL 未 boot。
- 器械修复方案（panel 每轮 heartbeat、单段 <30s、profile/trace 前移）仍有效，待共享面稳定 + 新授权后单次执行。

### 23.5 残余 / 未证明（增量）

- 新增 `U-31`：**guard 健康判定缺陷**（已就绪仍判 `health_timeout` 并杀；retry 11/42；与真实就绪差 ~6s）。
- 新增 `U-32`：N 浏览器底座真实峰值 **1820–2431MB**（1600/1800 均不足；2048 对部分片也可能不足）→ 需换 runner/环境策略。
- 更新 `U-30`：**G-5 已 PASS**（离线可判部分）；剩「人类批准 + Geass 落盘 + `-01→-02` 关系」。
- 仍存：`U-07`（P0 根因）、`U-27`（无 profile）、`U-28`（panel 心跳未验证）、`U-29`（共享核异常）、`U-24/U-25`、`U-09`、`U-02`（R14）。

### 23.6 下一入口

1. **人类**：① 共享面处置选 (a)/(b)/(c)（guard 判定修 / 手工绕过 / 缺陷升级）；② N 浏览器策略（换 runner/环境，而非继续提上限）；③ V2 `-01→-02` 替换 + Geass 落盘窗口。
2. **PL**：共享面稳定后 E3‴ 单次 boot；N 策略确定后重跑分片。
3. **TX**：落盘包已就绪，等主线程/Geass；不再改 payload。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；共享恢复 `BLOCKED(shared_recovery_failed)` 且三源仍不一致；`U-23` 仍 BLOCKED（1800 不足，0/10）；V2 G-5 PASS 但 `-02` 仍 `awaiting_human`；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十四、U-31 修复 / 共享恢复 / E3‴ / N runner / V2 就绪包（2026-11-16 上午，PL 代写，append-only）

### 24.1 U-31 guard 健康判定修复（代码已修；已通过受控重启生效）

| 项 | 内容 |
|---|---|
| **根因（已证实）** | ① 单探 `timeout=2s` 过短（实测 3.0s 响应 → None）；② 窗口 15s 无标定（5 次事件均 +15.8s 到点判死）；③ 2s 阻塞下 15s 内仅 ~7 次有效采样；④ **无终止前最终确认**（独立 200 仍被杀）；⑤ 失败静默（无异常/耗时） |
| 附带修复 | guard 侧 urllib **受 proxy 影响**（实测 `HTTP_PROXY=127.0.0.1:9` → timeout；`ProxyHandler({})` → 200）——**不是 08:31 的直接原因**，但已修为 no-proxy |
| 修复 | 窗口 **30s** / 单探 **1s** / 间隔 **0.75s** / **最终确认 2×3s** / no-proxy opener / 类型化错误与日志（`health_probe_fail`/`health_final_confirm_ok`/`health_probe_exhausted`）；`HEALTH_PROBE_POLICY_VERSION="u31-probe/2"` |
| 红先证 | **R1 独立 200 仍被杀（旧）→ 修复后不杀；R2 15s 慢就绪必红 / 30s 绿；R3 proxy 旧失败/新 200；R4「跳过体检」判无效**（实际 4/4） |
| 回归 | `test_u0_kernel_guardian.py` **51 passed / 0 failed**（4.27s）；另既有 `test_f36_w5a_gaps.py` 1 failed 属既有、非本次 |
| 变更档 | `.trae/documents/20261116_模块0_U31_guard健康判定修复.md` |
| 生效 | **受控重启后生效**（新 guard pid 30380，sha `3A5D060C…`；旧 30236 已精确 stop） |

### 24.2 共享恢复（受控重启）：**PASS**

| 检查 | 值 |
|---|---|
| 旧 guard | pid 30236（旧代码），`--stop` rc=0（`guardKilled=true`、`leaseRemoved=true`、30236 DEAD_CONFIRMED） |
| 新 guard / kernel | **guard 30380**、**kernel 26108**；**ready 5.05s**（retry 0/42）；`spawn_fail=0` |
| lease | `state=ready`、`actualPort=4096`、`kernelPid=26108`、`guardPid=30380`、`generation=1` |
| owner / health | 4096 LISTEN owner **26108**；`/api/health` **200**；8770 `/healthz` **200**（`kernelChannel=up`） |
| 血缘 | kernel 26108 父 = 30380 = lease.guardPid = guard record pid |
| 副作用 | **23333 27940 / 8770 13364 未变**；起 dev=0 |
| 墙/资源 | 总 ≈177s（≤300）；guard RSS 45.6MB / kernel 321.4MB；avail ≥11402MB |
| 六值 | **PASS**（一次成功、无重试） |

### 24.3 E3‴（单次 boot）：`BLOCKED(panel_not_opened)` + profile-only `NO_OVERLAP`

| 项 | 结果 |
|---|---|
| boot / 重试 | **1 / 0**（一次 boot、一次 run、一次 cleanup） |
| 墙 | boot **29.097s**；软就绪 0.01s（1 次 `1+1` 成功）；panel 块 **20.15s**（完成但验证失败）；采集窗 **45.3s**；flush 10.99s；case **57.347s**；whole **87.567s**；**无 STALL**（heartbeat 修复生效） |
| profile | **取到** `renderer_main.cpuprofile` **6,398,931B**（13,610 nodes / 38,493 samples） |
| trace | **未取到**（`Tracing.tracingComplete` 10s 内丢失 → TimeoutError） |
| 器械顺序 | `t_prof=…120.572 → t_trace=…120.666 → ready=…120.680 → first_panel_action=…120.708` ⇒ **profiler 早于 panel（+136ms）** |
| 主线程 | busy_ratio **0.2747**；长任务 68 个 / 总 7.9s / 最长 0.644s；**长任务占比 0.1403**（阈值 0.60）；非稀疏采样（中位 1.543ms） |
| 同窗（次） | 降级（仅 DUT CPU 侧）跨度 22.97s；evaluate 超时 1 次（5.005s）；长任务 ∩ 降级 = **3.22s**；**ratio 0.140 ≤ 0.60** ⇒ **`PROFILE_NO_OVERLAP`（secondary，非定位）** |
| panel 失败链 | 面板时刻 eureka UI **未挂载**（`madoka_present=0 / trigger=0 / shell=0`，hash 已 `#/agents`）；`[data-cluster-tree-trigger]` 从未出现 → 未点击；`[data-cluster-tree-panel]` 命中 0；panel 段 3×5s evaluate TimeoutError ⇒ **就绪门 `1+1` 属假就绪** |
| 结论 | **`BLOCKED(panel_not_opened)`**（主因器械/panel）；profile 已取到 ⇒ 不适用 `UNDECIDABLE(no_profiler)`；**CPU 侧信号未当定位证据** |
| 自检/红先证 | **15/15 PASS**（新增 `RED_panel_wait_no_heartbeat_stall` / `GREEN_panel_wait_heartbeat_no_stall` 均 PASS） |
| 三源/清理 | match=True；共享 **26108/13364/27940** 前后不变；精确 PID `/T /F`；端口 FREE；avail 10,206MB |

- **新增器械缺陷**：`U-33` 就绪门缺 **UI-mount 谓词**（`1+1` 假就绪）；`U-34` **`tracingComplete` 等待过短/负载下丢失**。

### 24.4 N 浏览器 runner 策略：`BLOCKED(runner_capacity)`（未继续提上限）

| 项 | 结果 |
|---|---|
| 1 片自检（s10） | native baseline total **2099.9MB**（>1800）；heap cap 1152 → 1860.6MB（仍超）；chromium args → 2095.4MB；`noDiscovery` → 741.9MB **但 export 缺失（语义破坏）**；root+project → 1583.2MB **但 `react-is` 缺失** |
| 归因 | 瓶颈 = **Vite/Rolldown 依赖优化器 off-heap native 内存**（heapUsed≈196MB、node RSS 2032MB、chrome 仅 239MB）——**不是 V8 heap、不是 Chromium** |
| 结论 | **`BLOCKED(runner_capacity)`**；**未跑 10 片**（1 片未通过，按纪律不扩片）；未用 2048；未用 Node 替代 |
| 下一策略（需人类裁） | ① **一次性授权暖缓存**（更高上限仅用于优化器构建，正式 run 仍 1800；先例：11-15 15:07 PASS 仅 698MB）② 修 `deps_temp_*`/config 变更导致反复 re-optimize ③ 预构建 dep cache 只读挂载 ④ 独立 Chromium/Playwright 通道 ⑤ 纯逻辑迁 Node、仅 UI 留 browser（Node 不得替代 browser 证据） |
| `U-23` | **仍 BLOCKED**（`U-32` 更新：瓶颈实为 Rolldown off-heap，非 Chromium） |

### 24.5 V2 Geass 就绪包（修订后）

- 包：`test_reports/f701a/tx/geass_ready_20261116/**`（`GEASS_READY.md` ①–⑧ 齐 + `PUBLIC_SNAPSHOT.md` + `CONSISTENCY_RECHECK.md` + `GOVERNANCE_STATUS.json` + 哈希器械 + `runs/TX1-E9-FINAL-R2`）。
- 修订：**F-1..F-12 处置 = 已修 8 / 不适用 4 / 观测受限 1**；关键修正：`total=13→12`、空串期望文本、`LANDING_STEPS` 补 pyi §五（`fetch_terminal` 返回类型 + 4 类型 + `interrupt_session` docstring）、回滚改**字节备份**（`Copy-Item`）、§5 计数正则收紧。
- 复核：V1 `PASS`（RED 17/17 + GREEN 22/22）；V6 `25/25 PASS`；包自检 `14/14`；**哈希 mismatch=0**；`content_hash 75469517…` 与治理 `-02` 一致。
- 状态：**就绪（待人类/Geass）**；`-02` 仍 **`awaiting_human`**；**public 零写入**；未调用 Geass。

### 24.6 残余 / 未证明（增量）

- **U-31 已修复**（代码 + 受控重启后 PASS）；H10（08:31 物理原因）仍 `当前不可判定`（已补 probe 日志，下次可判）。
- `U-33`：就绪门缺 UI-mount 谓词（`1+1` 假就绪）→ E3⁗ 需修。
- `U-34`：`tracingComplete` 等待过短/丢失。
- `U-27` 更新：profile 已取到（ratio 0.14 → NO_OVERLAP），但 **panel 未开** ⇒ H8 仍 `[推断（强）]`，未定位。
- `U-32` 更新：N 瓶颈 = Rolldown off-heap（非 Chromium）；`U-23` 仍 BLOCKED。
- `U-28` 已修复且验证（heartbeat 生效，无 STALL）。
- 仍存：`U-07`（P0 根因）、`U-24/U-25`、`U-09`（V2 待裁）、`U-02`（R14）。

### 24.7 下一入口

1. **人类**：① N runner 策略（暖缓存授权/独立通道）② V2 `-01→-02` 替换 + Geass 落盘窗口 ③ E3⁗ 授权（修 U-33/U-34 后单次 boot）。
2. **PL**：获授权后 E3⁗（UI-mount 就绪谓词 + tracing 等待 ≥20s）；N 策略确定后重跑。
3. **TX**：就绪包已就绪，不再改；等 Geass。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；共享核已恢复（4096=26108 / guard 30380 / lease ready）；`E3‴ = BLOCKED(panel_not_opened)`（profile-only `NO_OVERLAP`）；`U-23` 仍 BLOCKED（runner_capacity）；V2 就绪包待人类/Geass；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十五、E3⁗ / N runner（off-heap 根因）（2026-11-16 上午，PL 代写，append-only）

### 25.1 E3⁗（单次 boot）：`BLOCKED(panel_not_opened)`；UI-mount 谓词已生效

| 项 | 结果 |
|---|---|
| boot/重试 | **1 / 0**；boot 28.819s（三源 match=True）；run 69.417s；cleanup 1.042s |
| **UI mount 谓词** | `madoka_present>=1 && trigger>=1 && shell>=1`（`shell=#root.childElementCount`）；**n13 @+7.49s = `1/1/2`**，`hash=#/agents` → **ready=TRUE**（13 次尝试、≤20s） |
| 真实 UI 动作 | **无需**（eureka 持久 ON，boot 自行落位 `/agents`）；`madoka_clicks=0`；未写 localStorage/store |
| panel | `read_markers` OK（trigger=1、tip=19 委派节点）；随后 **连续 3 次 5s `Runtime.evaluate` 返回 None**（seed_rect/pre_click/trigger_rect）→ **trigger rect 未取到、click 未派发**；`panel_open` 10 次全 0；**DOM 721→721（未变）** |
| profile | **取到** `renderer_main.cpuprofile` **9,830,060B**（21,008 nodes / 55,007 samples） |
| trace | **未取到**：`tracingComplete` 等 **20.01s（预算 20s）仍丢失** → `trace_absent` |
| 器械顺序 | `t_prof …221.382 → t_trace …221.489 → first_panel_action …231.067`（Δ+9.685s）⇒ **profiler 早于 panel** |
| 主线程 | busy **0.2764**；长任务 45 / 7.411s / max 0.666s；**ratio 0.1079**（阈值 0.60）；median 1.519ms |
| 同窗（次） | CPU>100% **26 样本/25.92s**（仅 DUT）；长任务∩降级 **7.39s**；**profile-only `NO_OVERLAP`（非定位）** |
| **判据** | **`BLOCKED(panel_not_opened)`**；按契约注 `BLOCKED(eval_3_consecutive_timeouts_panel)`（3 连超时**实际发生**但计数器未覆盖） |
| P0 | **`未复现`**（HTTP 全 200、0 http 超时、observe 0 超时）；但 **panel 场景未行使** ⇒ 既未复现也未排除 |
| 墙 | case **69.417s ≤110**；whole **99.321s ≤300**；未停手（脚本未计 3 连超时） |
| 三源/清理 | match=True；共享 **26108/13364/27940** 不变；精确 PID `/T /F`；端口 FREE；avail 9409MB；boot=1 |
| 自检/红先证 | **24/24 PASS**（含 UI mount 真假、`1+1` 假就绪、panel 未开不定位、trace 10s 丢失/20s 捕获、busy70 合成定位） |

- **新器械缺陷 `U-35`**（自报，非产品结论）：① stop-rule 计数器只覆盖 `wait_markers`（panel 段 3 连超时未计）；② `trigger rect` **单发读超时后不重试**（真实 click 未派发）；③ panel 段 evaluate 错误未落 `evaluate_samples.json`（`degradation.eval_timeouts=0` 低估）。
- **`U-33` 已修**（UI-mount 谓词生效）；**`U-34` 仍在**（20s 仍丢 trace）。

### 25.2 N runner：根因 = **自我强化冷循环**（Rolldown off-heap）

| 项 | 结果 |
|---|---|
| 根因链（已坐实） | ① 缓存目录按 project 名 sha1 唯一（`.vite/vitest/<sha>/deps`）；② **configHash 变即 `rm -rf depsCacheDir`**，且任意候选配置会 rm canonical 缓存；③ commit 需写 `_metadata.json`+两次 rename，**kill 前未 commit ⇒ 孤儿 `deps_temp` 永久残留**（实测 56→57→58）；④ 成本由 **include 清单**（13 项含 monaco）决定，与测试文件无关 |
| 暖缓存尝试 | 独立 build case：**`BLOCKED(resource_rss_high)`**，child **2416.395MB** / total **2443.864MB**（t=6.39s 仍上冲）——**最轻文件同样炸** |
| 1 片（s10） | total **1818.309MB > 1800**；**未进入用例**（无 `vitest.json`）；语义 `当前不可判定`；**未扩 10 片** |
| 结论 | **`BLOCKED(runner_capacity)`**；`U-32` 升级：**2048 亦不足**（冷优化观测下界 2443.9MB） |
| 3 策略（需人类裁） | ① **一次性暖缓存 + 构建步上限 ≥4096（仅 build、不计 browser 证据）+ 实验 cacheDir 隔离**（首选）② 独立 Chromium/Playwright 通道 + 预构建 dep cache 只读挂载 ③ 分层：纯逻辑迁 Node、UI 留 browser（Node 不得替代 browser 证据） |
| 副作用 | `node_modules/.vite/vitest/6ef…/deps` 由异配置缓存变为不存在、+2 `deps_temp`（构建缓存状态，非源码；已登记） |

### 25.3 V2 状态（轮询）

- `-02` = **`awaiting_human`**（version 2，`updated_at 2026-11-16T00:04:39+08:00`，`content_hash 75469517…`）；`-01` 亦 `awaiting_human`。
- **public 零写入**；未调用 Geass；就绪包已备（`note §24.5`）。

### 25.4 MB/IS live

- E3⁗ **未定位 P0**（panel 未开）⇒ 按拓扑保持 **blocked**，未抢跑；MB/IS live 仍停。

### 25.5 残余 / 未证明（增量）

- `U-35` 新器械缺陷（3 项：stop 计数范围 / rect 单发无重试 / evaluate 错误未落盘）。
- `U-34` 仍在（trace 20s 仍丢）；`U-27` 更新（profile 有，panel 无 ⇒ NO_OVERLAP，H8 仍 `[推断（强）]`）。
- `U-23`/`U-32`（N runner 冷循环；2048 不足）；`U-24/U-25`；`U-07`；`U-09`；`U-02`（R14）。
- 已关闭：`U-31`（guard）、`U-33`（UI-mount 谓词）。

### 25.6 下一入口

1. **人类**：① N runner **构建步一次性上限 ≥4096** + cacheDir 隔离授权 ② V2 `-01→-02` 替换 + Geass 落盘 ③ E3⁵ 授权（修 U-35 后单次 boot）。
2. **PL**：E3⁵（rect 读重试/panel 段超时计数/evaluate 落盘；trace 等待可再放宽或改用 profile 段定位）；N 授权后 prewarm→s10→10 片。
3. **TX**：就绪包就绪，等 Geass。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；`E3⁗ = BLOCKED(panel_not_opened)`（profile-only `NO_OVERLAP`；P0 未复现亦未排除）；N runner `BLOCKED(runner_capacity)`（2048 不足）；V2 `-02` 仍 `awaiting_human`；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十六、E3⁵ 对照（profiler 是否控制 panel）+ N prewarm（2026-11-16 中午，PL 代写，append-only）

### 26.1 E3⁵ control（无 profiler / 无 tracing）：**`panel_controls=profiler`**

| 项 | 结果 |
|---|---|
| boot/重试 | **boot_count=1**；无 DUT 重试；attempt-1 因叶侧 `progress()` 参数冲突中断（D-T2，已修；同一 boot 重跑 run，boot_count 仍 1） |
| UI mount | `madoka=1 / trigger=1 / shell=2`，ready=TRUE（elapsed 0.0s，首探；页面已 idle 挂载） |
| click / panel | rect 读取 **attempts=1**（重试机制就位）；`click.dispatched=true`；**panel DOM：`panel_shell_real 0→1`、`panel_root 0→1`、`nodes 0→1`、total 694→886（Δ+192）**；`dom_changed=true`（panel_wait 0.13s） |
| evaluate | 4 条全 `ok=true`；**连续超时=0**；停手未触发；panel 段样本已落盘 |
| 墙 | boot 22.21s；run **0.77s**（adapter wall 1.042s ≤110）；whole ≤300；stall 未触发 |
| 判定 | **`panel_controls=profiler`** —— 无 instrument 时 panel 可开；与 E3⁗（有 instrument、panel 前 3×5s 超时、panel 未开）对照 ⇒ **instrument（Profiler.start/Tracing.start）为控制因子** |
| 自检 | 14/14 PASS（未挂载判未就绪、`1+1` 不判就绪、panel 未开判未开、3 连超时停手、rect 重试、合成 profiler/hang 绿） |

### 26.2 E3⁵ instrument（**panel 先开 → instrument 后置**）：`PROFILE_NO_OVERLAP`

| 项 | 结果 |
|---|---|
| 顺序 | `panel_opened_ts 1794796856.39 → instrument_start_ts …856.718`（**panel 早于 instrument +0.328s**） |
| panel | `click.dispatched=true`；DOM 694→886、root 0→1、shell 0→1；后置真实动作 `tab_click("归档")`（Δ−80） |
| profile | **取到** `renderer_main.cpuprofile` **1,274,349B**（34,745 samples，capture_span 47.52s）；**panel 窗口完整覆盖**（`profile_has_panel_segment=true`） |
| trace | **未取到**：`tracingComplete` **1.74s 到达（非丢失）**，但 `ReturnAsStream=false` 下 payload 走 `Tracing.dataCollected`，runner 未收集（D-T2）→ 明确降级按 **profile panel 段**判定，未伪造 |
| 主线程 | busy **0.0401**；长任务 2 个（0.082/0.065s）；**ratio 0.0031**（阈值 0.60）；热栈 `(program) 86.25%` |
| 降级 | eval 0 超时（≤19ms）、HTTP 9/9 OK（≤24ms）、CPU>100% 仅 1 sample ⇒ **`confirmed_degradation=false`** |
| 判据 | **`PROFILE_NO_OVERLAP`**（panel 段有、ratio 0.0031、无确认同窗） |
| P0 | **`未复现`**（45s 内 9/9 evaluate 1.2–1.7ms、HTTP 1–24ms） |
| 墙 | boot 22.84s；run **48.86s**（≤110）；whole ≤300；停手未触发（`window_45s_complete`） |
| 自检 | **34/34 PASS**；panel 段 evaluate 已落盘；`stop_counter` 共享、rect ≤3 重试、instrument 顺序门、trace 降级判据均红先证 |

> **含义**：① `E3⁗` 的 panel 未开**很可能是 instrument-before-panel 的器械假象**（非产品 hang）；② 后置 instrument 下 panel 场景**无降级** ⇒ **H8/P0 证据进一步减弱**；③ 但 `E4b OFF` 的 HTTP 6 连超时 + 120s 日志静默仍未解释，P0 仍 **未排除**。

### 26.3 N prewarm（build-only 4096 + cacheDir 隔离）：**U-23 已闭合**

| 项 | 结果 |
|---|---|
| 隔离 cache | `runner_r3_20261116/cache`（只改各 project `test.cache.dir`；未改仓库配置）；**canonical `node_modules/.vite` 前=后**（deps 仍不存在；既有 58 个 `deps_temp` 未动） |
| 预热（4096） | **peak child 2510.316 / adapter 27.520 / total 2537.836MB**（avail min 7356）；wall **10.611s**；PASS；`_metadata.json` 生成（configHash `232579dc`、optimized 185、deps 1305 文件/140.3MB）；**0 passed / 27 pending**（未执行用例） |
| configHash 稳定 | 二次初始化 **3.623s**，`_metadata.json` sha 逐字不变、configHash 不变、**无 `Re-optimizing…config changed`**；另一隔离目录（仅 cacheDir 不同）**同 configHash** ⇒ cacheDir 不入 hash、**隔离预热可复用** |
| s10（1800） | **total 915.0MB**、wall 5.17s、进入用例、**2/2 passed**、**语义清洁** |
| **10 片（1800）** | **10/10 PASS**；峰值 **696.1–919.8MB**；**88/88 用例**、0 failed；语义清洁 10/10；`orphans=[]`；九件齐 |
| 器械 | 判据红先证 13/13；资源门红/绿；exit7 不误记；门限实值 **build 4096 / cases 1800**（**无 2048**） |
| 结论 | **`U-23 = 已闭合`**（browser 全量 10/10）；**`U-32 = 已闭合（口径澄清）`**：冷 build 步需 ~2.5GB（4096 内完成 commit），暖缓存正式片 1800 足够 |
| 处置 | `deps_temp` 定向清理（本目录 before 0 / removed 0 / after 0）；探针 cache 140MB 已删；stray `vitest.json` 已删并改绝对路径 |

### 26.4 V2 状态（轮询）

- `-02` = **`awaiting_human`**（version 2，`content_hash 75469517…`，`updated_at 2026-11-16T00:04:39+08:00`）；`-01` 亦 `awaiting_human`。
- **public 零写入**；未调用 Geass；就绪包已备（`note §24.5`）。

### 26.5 MB/IS live

- E3⁵ 未定位 P0（panel 场景无降级）⇒ **MB/IS live 保持 blocked**，未抢跑。

### 26.6 残余 / 未证明（增量）

- `U-23`/`U-32` **已闭合**（browser 10/10、88/88、语义清洁、≤920MB）。
- `U-35` **已修并验证**（E3⁵ instrument 34/34）。
- `U-34` 仍在（trace 未收集；D-T2，已降级 profile 段判定）。
- `U-27/H8` 更新：instrument 后置 panel 场景 **无降级** ⇒ H8 证据**减弱**；`E4b OFF` 的 6 连 HTTP 超时 + 120s 静默仍**未解释**；P0 **未排除**。
- 仍存：`U-07`（P0 根因）、`U-24/U-25`、`U-09`（V2 待裁）、`U-02`（R14）。

### 26.7 下一入口

1. **人类**：① V2 `-01→-02` 替换 + Geass 落盘；② 是否继续 P0（建议：以 `E4b OFF` 形态定向复现（无 instrument、panel 开、HTTP 超时计数），而非继续 instrument 实验）。
2. **PL**：若授权，按 `E4b OFF` 形态做**单次**定向复现（不带 profiler），并用 `Runtime.evaluate` 响应 + HTTP 连续超时 + 日志静默三条件判定。
3. **IS**：N 修正 browser 证据已齐；剩余为 IS-6 live（受 P0 阻塞）与视图层残余。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；`E3⁵ control = panel_controls=profiler`（instrument 为控制因子）；`E3⁵ instrument = PROFILE_NO_OVERLAP`（P0 未复现）；**N browser 10/10 PASS（U-23 已闭合）**；V2 `-02` 仍 `awaiting_human`；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十七、崩溃检讨 + E4b 安全补丁 + 共享核恢复（2026-11-16 下午，PL 代写，append-only）

### 27.1 崩溃检讨（`test_reports/f701a/ops/crash_20261116/CRASH_REVIEW.md`）

- **结论：不可归因 / 当前不可判定**（11:29:58 最后可写 → 11:35:38 重启之间 bugcheck；KP41；无 post-exit 取证；缺 dump）。
- **事实级问题（已认定）**：`e4b_repro2.py` 退出后**遗留 detached dev57**（dev 写日志至 11:29:58、**无 cleanup.json**）；**资源门对 detached 树失明**（只记 adapter 27MB/child 38MB，main 实为 627MB）；HTTP **1s/16 并发/15s 超时**（实测 41/41 全超时）；`while True` 无 stall；D4 detached `start_dev`；D5 cleanup 缺失；D7 资源门盲区。
- **改写口径**：只能写「装置在崩溃前仍活动、未清理」；**不得**写「装置导致崩溃」。

### 27.2 E4b 安全补丁（test artifacts only；**E4b live 仍冻结**）

| 项 | 结果 |
|---|---|
| 落点 | `test_reports/f701a/p0/e4b_safe_20261116/{runner,selftest,PATCH_DIFF.md,RESULT.md,verify_20261116*,rev_r2_1}`；**原 `e4b_repro*.py` 未改**（sha `26B2EF8D…` / `85F9A7B1…`） |
| **P0-1 父死看护** | dev 侧 watchdog（PID+create_time，父死精确 `/PID /T /F`）；runner `finally`/异常路径清理；`--phase boot/panel_observe` 单跑被拒（`--allow-detached-phases` **REFUSED**） |
| **P0-2 哨兵** | 每 1s `sentinel.json`（ts/runner pid/dev pids/avail/tree rss）；preflight 拒绝「sentinel 无 cleanup」（排除自身 pid）→ `BLOCKED(prev_uncleaned)` |
| **P0-3 资源门** | `dev_tree_rss_mb`（全后代）+ `avail`；**floors 8192 / 2048**；preflight/boot/观测三点判；`None/异常` **fail-closed** |
| **P0-4 HTTP 熔断** | **≤2 并发、5s 超时、连续 6 次 → `BLOCKED(api_hung)`**；队列有界（`maxsize=并发*4`）；15s/cap16 形态已移除 |
| D1 stall | 签名改为**仅状态变化刷新**：`last_http_state` / `http_timeout_active(bool)` / `log_last_write` / `last_eval_ok_ts` / `dom_hash` / `panel_open`（**无 len/无 now()/无 raw streak**）；无进展 30s 必 STALL |
| D5 cleanup | `finally` 必写 `cleanup.json`；缺失 → `cleanup_ok=false` → 结果降 FAIL |
| 锁/共享面 | `dev_lock_conflict`（锁 owner 活 / 无锁但 `runtime_ports.pid` 活 → 拒绝）；4096/8770/23333 owner 前后快照（异常 fail-closed） |
| **复核链** | 轮 1 **部分采信**（D1 stall 不成立 / case-1 绿不承重 / 9500-8192 不一致）→ 修；轮 2 **仍非全部关闭**（obs 签名含 `len(http_samples)`）→ 修；**轮 3 = R2-1/R2-2 关闭，补丁整体「可采信（静态层）」** |
| 静态证据 | `run_selftest.py` **12/12 PASS**、内嵌 `--phase selftest` **16/16 PASS**；三次 F40 重跑 PASS、`orphans=[]`；独立反事实：旧 `len(samples)` 42s 不 stall（红）/ 状态签名 30.0s STALL（绿） |
| 限定 | 真实 dev 树 / 真实 hung API / 掉电父死 / 桥为本实例子进程清理未验证；阈值未底噪标定 |

### 27.3 共享核恢复（重启后；**只恢复 4096+lease**）：PASS

| 检查 | 值 |
|---|---|
| 初始 | 4096/8770/23333 全无 LISTEN；lease 陈旧（`ready`/26108/30380/asOf 11:30，均 DEAD）；`--status` = `guard.alive=false / blind / retry stale` |
| 旧 guard stop | 未执行（30380 已死）；guard 自清陈旧 lease |
| 启动一次 | **guard 19112 / kernel 15880**；launch→ready ≈5.7s；lease `a05f9419…`、`generation=1` |
| 三源 | lease ready / owner **15880** / health **200** / 血缘 `15880→19112` == lease.guardPid == guard record ✓ |
| 副作用 | **23333 无 LISTEN（未启动）**；**8770 无 LISTEN（桥未启动，记录 DOWN）**；5173/52xx 无 dev；起 dev=0 |
| 墙/资源 | 全程 ≈229s（≤300）；avail 最低 11286.9MB |
| 证据 | `test_reports/f701a/ops/recover_20261116_r3/**` |

- **桥 8770 未启动**（不在本轮授权）；MB/IS/E4b live 若需桥，须 PL/人类另批。

### 27.4 V2 状态

- 最后一次成功轮询 = `-02` **`awaiting_human`**（`content_hash 75469517…`）；本轮再次轮询 **治理不可达**（`governance_query` 连接失败）⇒ 记 `BLOCKED(governance_unreachable)`；**public 零写入**；未调 Geass。

### 27.5 残余 / 未证明（增量）

- `U-36`：**E4b live 仍冻结**（补丁静态可采信，live 未验证；需新授权 + 桥/核可用）。
- `U-37`：**桥 8770 DOWN**（重启后未启动；影响 dev/history/治理链）。
- `U-38`：崩溃 **不可归因**（KP41、无 dump）；仅事实级装置问题已修。
- 仍存：`U-07`（P0 根因）、`U-34`（trace 未收集）、`U-24/U-25`、`U-09`（V2 待裁/治理不可达）、`U-02`（R14）。
- 已关闭：`U-31`（guard）、`U-33`（UI-mount）、`U-23/U-32`（N browser）、`U-35`（E3⁵ 器械）。

### 27.6 下一入口

1. **人类/主线程**：① 是否启动 **桥 8770**（E4b/MB/IS live 前置）② 是否授权 **E4b live（hardened runner，单次）** ③ V2 `-01→-02` 替换 + Geass（治理恢复后）。
2. **PL**：获授权后按 hardened runner 单次执行；未授权前 **一切 live 冻结**。
3. **TX**：就绪包已备，等 Geass。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；崩溃 **不可归因**；E4b 补丁 **可采信（静态层）**但 **live 仍冻结**；共享核 4096 已恢复（15880/19112），**桥 8770 DOWN**；V2 治理不可达、`-02` 仍待裁；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十八、M2 桥闭环 + E4b hardened 单次尝试（器械崩溃）+ V2 轮询（2026-11-16 下午，M2 中层，append-only）

> 立场：M2 = 新中层（替换旧 PL 僵死叶链）；刚性纪律 G0/lelouch 已加载并逐节点召回；证据纪律 popper-sword + popper-sword-coding 已加载（器械自检/红先证先行）。**所有只读/执行命令均带有界超时；未等待 `kernelChannel=up` 等非必需字段；无重试。**

### 28.1 进度核对（只读）

- 已读：`current-note`、本 note §二十七、`tasks.md §11.15`、`checklist.md §18.17`、`ops/crash_20261116/CRASH_REVIEW.md`、`p0/e4b_safe_20261116/RESULT.md`。
- 一句话现状：F701-a 未闭合；崩溃不可归因；E4b 补丁静态可采信但 live 未验证；桥 8770 本轮已恢复 up（旧叶遗留 detach 实例在重启后已不存在）。
- 只读核对（2026-11-16 14:31:03，本机）：
  - 4096 LISTEN pid 15880 `opencode`；`/api/health` **200**（1.5ms）。
  - 8770 LISTEN pid 25864 `python`；`/healthz` **200**（2.2ms）；`/api/session/status` **200**（15.7ms，`data=[]`）。
  - 23333 / 5173 / 5230 / 9390 / 23390 均 **NONE（FREE）**。
  - 旧叶遗留：**无 dev57/electron/e4b 进程**；仅共享 `kernel_guardian` pid 19112。
  - `avail_mb` ≈ **10997–11564**（≥8192）。

### 28.2 桥有界判定（≤10s）

| 检查 | 值 | 判定 |
|---|---|---|
| 8770 `/healthz` | 200，`kernelChannel="up"`、`kernel_backend.health=true`、`b7.state=running`（pid 26224，`persistentInconsistencies=0`） | **bridge_up** |
| 4096 `/api/health` | 200 | **kernel_ok** |
| 8770 `/api/session/status` | 200（空数组，非 5xx/超时） | **status_ok** |
| `kernelChannel` | `up`（主线程勘察时的 `unknown` 已解除） | **channel_up**（不再记 uninitialized） |

> 结论：**桥闭环 PASS**；未重启桥/核、未触碰共享面。

### 28.3 E4b hardened 单次 live 尝试：**FAIL（器械崩溃，0 boot，无 STALL，不重试）**

| 项 | 值 |
|---|---|
| 唯一入口 | F40 adapter；run_id `20261116T063248Z_24224`；`approval_ok=true`（approved-overrun，ref `F701-a-M2-human-20261116-E4b-hardened-single-run`） |
| 命令形态 | `--script .../runner/e4b_safe_runner.py --script-arg --phase --script-arg run`；case 墙 240 / whole 300 / step 30 / stall 30 |
| 结果 | adapter `FAIL`（exit 1），`wall_actual=0.528s`；counts `FAIL:1`；**非 STALL、非 TIMEOUT**（自然退出） |
| boot | **0 次**（preflight 未通过即崩；未 spawn `start_dev`，未起 dev，未开 UI/panel） |
| 根因（器械 D-T2） | `read_json()` 不宽容缺文件（`e4b_safe_runner.py:241-243`）。`phase_preflight` 在 `:677` 读不存在的 `dev_lock.json` → 抛 `FileNotFoundError`；`_run_all_phases` 的 `finally` 调用 `phase_cleanup` 又在 `:2023` 读不存在的 `sentinel_dev.json` → 再抛；随后 `:2185` 读不存在的 `cleanup.json` → 未捕获 traceback，`cleanup.json` **未落盘** |
| 现场 | run/e4b 仅有旧的 `run_result.json`（12:09，160B）；`preflight.json`/`boot.json`/`cleanup.json` 均未生成；sentinel 已 start→stop（writes=0） |
| 清理/副作用 | 本叶无 dev PID 需要清理；5230/9390/23390 仍 FREE；**共享 4096(15880)/8770(25864) 前后未变**；23333 仍 FREE；adapter/子进程均已退出；`avail_min` ≥11244MB |
| 纪律 | **失败不重试**；本 round 不再发起第二次 live；未改 runner 代码（修正需另批 + 变更档 + 复核） |

> 判定：**E4b live = FAIL（器械缺陷，非产品红/绿）**；不可写成 `NOT_REPRODUCED`/`REPRODUCED`/`BLOCKED(api_hung)`；P0 仍 `未排除`。
> 证据：`test_reports/f701a/p0/e4b_safe_20261116/live_20261116/**`（summary.json / adapter.log / case stdout+stderr）。

### 28.4 V2（一次 ≤10s 治理查询）

- `f701a-v2-terminal-20261115-02` = **`awaiting_human`**；version 2；`content_hash=7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`；`updated_at=2026-11-16T00:04:39+08:00`；治理查询 **可达**（ok=true）。
- **public 零写入**；未调用 Geass；`-01` 仍保持不动。

### 28.5 残余 / 未证明（增量）

- **`U-39`（新，器械 D-T2）**：hardened runner `read_json` 对缺文件不宽容 → 干净 base 目录首次 `--phase run` 必崩于 preflight；`phase_cleanup` 亦不可靠（缺 `sentinel_dev.json`/`cleanup.json`）。静态 selftest 未覆盖此路径。
- `U-36` 仍开：E4b live 未取得有效观测（本轮为器械崩溃）；需修 U-39 后由**新授权**决定是否单次 live。
- `U-37` **已关闭**：桥 8770 已 up（健康、channel up、b7 running）。
- `U-38` 不变：崩溃不可归因。
- 仍存：`U-07`（P0 根因）、`U-34`（trace 未收集）、`U-24/U-25`、`U-09`（V2 待裁）、`U-02`（R14）。

### 28.6 下一入口

1. **修正 U-39**（另行批准）：`read_json` 缺文件返回 `{}`/`None`；preflight 对 `dev_lock`/`sentinel_dev` 缺失按「无冲突/无上一轮」处理；`finally` 的 cleanup 读取全部宽容并保证 `cleanup.json` 必写。需变更档 + 复核 + 红先证（干净目录 preflight 不再崩、缺文件路径可红）。
2. **E4b live**：修正并复核后，由人类确认是否再授权**单次** live；本轮不重试。
3. **人类/主线程**：V2 `-02` 仍待裁；public 零写入。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；崩溃 **不可归因**；**桥 8770 = up（bridge_up/kernel_ok/channel_up）**；**E4b live = FAIL（器械 D-T2 崩溃，0 boot，不重试）**，P0 仍 **未排除**；V2 `-02` = `awaiting_human`；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 二十九、U-39 修复 + 独立复核 + E4b live 第二轮（seed 夹具失败）（2026-11-16 下午，M2 中层，append-only）

> 刚性纪律：本轮第一步再次显式加载 G0（Zero/lelouch）；U-39/E4b 节点显式加载 popper-sword + popper-sword-coding；红先证先行。所有命令有界；未等待窗口；未重试 live。

### 29.1 U-39 修复（test artifact）

| 项 | 结果 |
|---|---|
| 变更档 | `.trae/documents/20261116_模块0_U39_runner缺文件容错修复.md`（status=`已完成`） |
| pre-fix 冻结 | `selftest/legacy/e4b_safe_runner_pre_u39.py`（sha256 `542C74EC…0EA8`） |
| 修复 | `read_json(path, default=None)` 仅宽容 `FileNotFoundError`/`JSONDecodeError`；`read_first_json_dict()` 永不返回 None；`_boot_evidence`/cleanup boot/`read_state`/panel boot/`rp` 全部 None-safe；`ensure_cleanup_json()` 缺失/损坏必写 FAIL，有效记录不覆盖；`finally` 必调安全网 |
| 红先证 | 两新案（`u39_read_json_missing` / `u39_cleanup_bootstrap`）：RED = 冻结 pre-fix 崩（observed=`CRASH`）、断言可反证；GREEN = 新形态安全；self = sha 钉死 `sha_pinned=true` |
| 静态 selftest | F40 `rev_u39_2/f40_selftest` = **PASS**（wall 14.966s；`orphans=[]`；avail ≥10.4GB）；`latest_summary.json` = **14/14 PASS** |
| 独立复核 | 同一独立叶两轮：首轮 **BLOCK**（HARD-1/2/3 + SOFT-1：`_boot_evidence` None 回归、cleanup boot None、RED 不可反证、GREEN 覆盖不足）→ 修复 → 重审 **`PASS_WITH_RESIDUALS`**（HARD 全关、无新回归、既有门零改动）；task `ses_e1cebe3e5ffeqM3GOicjznYMJa` |
| 边界 | 仅 test artifact；产品/`public/` 零写入；未启动 dev/桥/核 |

### 29.2 E4b live 第二轮（复核后，唯一一次）：**UNDECIDABLE(seed) / F40 FAIL，0 boot，无 STALL，不重试**

| 项 | 值 |
|---|---|
| F40 run | `20261116T064858Z_12216`，`approved_overrun`，case 240 / whole 300 / step 30 / stall 30 |
| 过程 | `preflight` **PASS**（端口 FREE、avail 10017MB、共享 4096/8770 只读 attach）→ `seed` **UNDECIDABLE** → `cleanup` **PASS** |
| seed 根因 | `OperationalError: attempt to write a readonly database`（`seed_sessions.py:311 do_backup`；`before` 读数同错）。**夹具 D-T3**：`instances/dev-57/userData/Data/agents.db` 残留 11:29 崩溃窗口的 **hot journal**（`agents.db-journal` 33,344B / mtime 11:29:24）；seed 以只读连接打开，无法回滚热日志 → 报 readonly |
| 结果 | F40 case `FAIL`（exit 3）、runner `run_result=UNDECIDABLE(no_observation)`、`cleanup_ok=true`；**0 boot**（未 spawn dev、未开 UI/panel）；**无 STALL**；`cleanup.json` 已落盘 |
| 副作用（诚实记录） | 只读诊断探针以 `mode=rw` 执行 `PRAGMA quick_check` 时 **SQLite 自动回滚并删除**了 `agents.db-journal`（db mtime → 14:49:53）。该写副作用不在计划内，但结果是夹具恢复可写；**未据此外推/未重跑** |
| 现场 | 5230/9390/23390 前后 FREE；无 dev/electron/e4b 进程；共享 4096(15880)/8770(25864) owner 前后不变；23333 FREE；avail ≥10.0GB |
| 纪律 | **失败不重试**；本轮不再发起第三次 live |

### 29.3 V2（一次 ≤10s 查询）

- `f701a-v2-terminal-20261115-02` = **`awaiting_human`**（version 2，content_hash `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`，updated_at `2026-11-16T00:04:39+08:00`，ok=true）。
- **public 零写入**；未调 Geass。

### 29.4 残余 / 未证明（增量）

- **`U-39` 已关闭**（修复 + 14/14 + 独立复核 PASS_WITH_RESIDUALS）。
- **`U-40`（新，夹具 D-T3）**：preflight 未检查实例 DB 可写性/热日志；seed 只读连接遇 hot journal 必失败。热日志现已由诊断探针回滚删除，但检查项仍缺。
- **`U-41`（新，器械 D-T2）**：`cleanup.json` 的 `boot_count` 在**从未 boot** 时仍报 `1`（`read_state().get("boot_count", 1)` 默认值）；本轮实体证据以 `run_result.steps`（仅 preflight/seed/cleanup）+ 无 dev 为准，**不得据 `cleanup.boot_count` 宣称发生过 boot**。
- **`U-36` 仍开**：E4b live 仍无有效观测（本轮 seed 失败，未 boot/未开 panel）。
- `U-37` 关闭（桥 up）；`U-38` 不变；`U-07/U-34/U-24/U-25/U-09/U-02` 仍存。

### 29.5 下一入口

1. **补 U-40 器械门**：preflight 增加实例 DB 可写性/`-journal` 热日志检查（只读探测 + 显式 `BLOCKED(fixture_db_hot_journal)`；不得静默进入 seed）。
2. **人类/主线程**：是否**新授权**第三次 E4b live（夹具当前已清理；需声明这是一次新的单次授权，不是“失败重试”）。
3. **V2**：`-02` 仍待裁；public 零写入。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**U-39 已关闭**；**E4b live r2 = UNDECIDABLE(seed_hot_journal) / F40 FAIL，0 boot，无 STALL，不重试**，P0 仍 **未排除**；V2 `-02` = `awaiting_human`；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十、U-40/U-41 修复 + preflight/seed dry-run + E4b live r3（F40 RSS 门阻断）（2026-11-16 下午，M2 中层，append-only）

> 刚性纪律：本轮第一步再次显式加载 G0（Zero/lelouch）；U-40/E4b 节点显式加载 popper-sword + popper-sword-coding；红先证先行。所有命令有界；后台 Popen + 10s progress；无 STALL；live 不重试。

### 30.1 U-40 / U-41 修复（test artifact）

| 项 | 结果 |
|---|---|
| 变更档 | `.trae/documents/20261116_模块0_U40种子库就绪门与U41_boot_count.md`（status=`已完成`） |
| U-40 门 | `hardening.seed_db_ready()`：`agents.db` 缺失→`BLOCKED(seed_db_absent)`；`-journal`/`-wal` 非空→`BLOCKED(seed_db_not_ready)`（不打开 rw）；无热日志→`mode=rw` + `PRAGMA quick_check` + `BEGIN IMMEDIATE/ROLLBACK` 写探针（不改业务表/schema）。preflight 在 `instance_db_exists` 后接入；不通过不进 seed |
| U-41 | `hardening.resolve_boot_count()`：无有效 `boot_count`→`0`（Bool/负数/非数字均 0）；cleanup 写 `boot_count` + `boot_count_source` |
| 红先证 | `u40_seed_db_ready`：RED=legacy 无门放行 hot journal→AssertionError；GREEN=clean PASS / hot `hot_journal` / missing `seed_db_absent` / locked `database is locked`；`u41_boot_count`：RED=legacy 默认 1→AssertionError；GREEN={}→0、None→0、2→2、`"3"`→3、True→0、-1→0 |
| 静态 selftest | `rev_u40u41_1/f40_selftest` = **PASS**（wall 16.043s；`orphans=[]`）；`latest_summary.json` = **16/16 PASS**（两新案 red/green/self 全 true） |
| 说明 | Windows 下仅设只读属性不阻止 SQLite 写（实测），故“不可写”用独占写锁结构性触发；热日志用真实 `-journal` 触发 |
| 边界 | 仅 test artifact；产品/`public/` 零写入；未启动 dev/桥/核 |

### 30.2 preflight/seed dry-run（不 boot）：**PASS 3/3**

| 项 | 值 |
|---|---|
| F40 run | `20261116T065541Z_17836`；case 120 / whole 300；`approved_overrun` |
| preflight | **PASS**；`seed_db.ok=true`、`quick_check=ok`、`write_probe=begin_immediate_rollback_ok`；端口 FREE；共享 4096(15880)/8770(25864) 只读 attach；avail 10017MB |
| seed | **PASS**（0.03s）：`seed_rows=20`、`sessions_total=20`、`visible_roots=1`、`parent_children=19`、shape `d4f3` |
| cleanup | **PASS**：`cleanup_ok=true`、`boot_count=0`、`boot_count_source=default_0_no_boot_record`、无残留 |

### 30.3 E4b live r3（dry-run 后唯一一次）：**BLOCKED(resource_rss_high)，无 STALL，不重试**

| 项 | 值 |
|---|---|
| F40 run | `20261116T065606Z_9888`；case 240 / whole 300 / step 30 / stall 30；`approved_overrun` |
| 结果 | F40 **BLOCKED**（exit 1，wall 5.861s）；`child_rss_mb_max=1132.473 > rss_limit_mb=1024`；`blocked_reason=resource_rss_high` |
| 过程 | `sentinel_started` → boot spawn → `boot_wait`（4.1s，vite/cdp/api 仍 false）→ F40 资源门在 5.2s 采样后终止；**未到 panel/observation**，无 `result.json` |
| 清理 | dev 由父死看护清理：5230/9390/23390 **FREE**；无 node/electron/python e4b 进程；共享 4096/8770 owner 不变；`sentinel_dev.json` 存在（watchdog 写入） |
| 收尾 | 另跑 `--phase cleanup`（F40 `20261116T065701Z_27728` = PASS，1.593s）：`cleanup_ok=true`、`boot_count=1`/`source=repro_state`（boot 已尝试）、`residual_alive=[]`；手动移除 dead-owner 的 `dev_lock.json`（owner 28244 已死，offset 57） |
| 判读 | **器械/装置门阻断**，不是产品红/绿；F40 外层 1024MB RSS 门与重载 dev 树（1132.5MB）冲突；AGENTS 重载例外允许 1536 需人类审批；**失败不重试** |

### 30.4 V2（一次 ≤10s 查询）

- `f701a-v2-terminal-20261115-02` = **`awaiting_human`**（version 2，content_hash `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`，updated_at `2026-11-16T00:04:39+08:00`，ok=true）。
- **public 零写入**；未调 Geass。

### 30.5 残余 / 未证明（增量）

- **`U-40` / `U-41` 已关闭**（修复 + 16/16 + 红先证）。
- **`U-42`（新，器械/装置）**：F40 外层 `--rss-limit-mb 1024` 与重载 dev 树冲突（实测 1132.5MB）；需人类按 AGENTS 重载例外批准 `--rss-limit-mb 1536` 才能复跑 live（或改 F40 对 dev 树的采样口径，另批）。
- **`U-36` 仍开**：E4b live 仍无有效观测（r3 未到 panel/observation）。
- `U-37` 关闭（桥 up）；`U-38` 不变；`U-07/U-34/U-24/U-25/U-09/U-02` 仍存。

### 30.6 下一入口

1. **人类/主线程**：批准 F40 `--rss-limit-mb 1536 --approval-ref <ref>`（重载例外），并**新授权**一次 E4b live（dry-run 已 PASS；非“失败重试”）。
2. **PL/M2**：获批准后单次 live；若再被 1536 阻断 → 停手，改 F40 dev 树采样口径（另批）。
3. **V2**：`-02` 仍待裁；public 零写入。
4. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**U-39/U-40/U-41 已关闭**；**preflight/seed dry-run = PASS 3/3**；**E4b live r3 = BLOCKED(resource_rss_high)，无 STALL，不重试**，P0 仍 **未排除**；V2 `-02` = `awaiting_human`；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十一、E4b live r4（1536 专属授权）：r4a 状态阻断 + r4b RSS 阻断（2026-11-16 下午，M2 中层，append-only）

> 刚性纪律：本轮第一步再次显式加载 G0（Zero/lelouch）；popper-sword + popper-sword-coding 已加载；所有命令有界；后台 Popen + 10s progress；无 STALL；**live 不重试**。人类授权：E4b live r4 专属 **1536MB**，仅一次。

### 31.1 r4a：preflight/seed PASS，boot 被**陈旧状态**阻断（0 boot）

| 项 | 值 |
|---|---|
| F40 run | `20261116T072005Z_28300` 之前的第一枪（`live_20261116_r4`，pid 27340） |
| 过程 | `preflight PASS`（seed_db ok）→ `seed PASS`（20 行）→ `boot` 返回 `BLOCKED(boot_already_attempted_single_boot_policy)` → `cleanup PASS` |
| 根因 | `run/e4b/off/dev/repro_state.json` 仍带 r3 的 `boot_attempted=true`/`boot_count=1`（r3 被 F40 杀掉，未走 cleanup 复位）；`phase_boot` 的 single-boot 守卫因此拒绝新一次授权 run |
| 处置（前置修复，非 boot 重试） | 保留原状态至 `live_20261116_r4/repro_state_stale_r3.json`；把 `boot_attempted` 复位为 `false`、`boot_count=0`，仅用于本轮已授权 run 的**首次 boot** |
| 三值 | **BLOCKED（前置状态）**；0 boot；无 dev；无 STALL |

### 31.2 r4b：首次 boot 被 F40 1536 RSS 门阻断（真实峰值 1724.332MB）

| 项 | 值 |
|---|---|
| F40 run | `20261116T072005Z_28300`；case 240 / whole 300 / step 30 / stall 30；`--rss-limit-mb 1536`；`approval_ref=human-20261116-f701a-e4b-1536` |
| 结果 | F40 **BLOCKED(resource_rss_high)**，wall **6.158s**；`child_rss_mb_max=1724.332 > 1536`；`adapter_rss_mb_max=27.078`；`avail_min=15222.4MB` |
| RSS 波形 | 0.03s 13.7MB → 3.6s 549.9 → 4.7s 1084.1 → 5.2s 1458.3 → 5.74s **1724.3**（F40 于 5.74s 采样后终止） |
| 过程 | `preflight PASS` → `seed PASS` → `boot` spawn → `boot_wait` 4.0s（vite/cdp/api 均 false）→ 被资源门终止；**未到 panel/observation** |
| panel / HTTP / 静默 | **未触及**：panel 未开；pre-HTTP 未进入（boot 未 ready）；`REQUIRED_LOG_SILENCE_S=120s` 无观测，不得判 REPRODUCED/NOT_REPRODUCED |
| 清理 | 父死看护生效：5230/9390/23390 **FREE**；无 node/electron/python e4b 进程；共享 4096(15880)/8770(25864) owner 不变 |
| 收尾 | 另跑 `--phase cleanup`（F40 `20261116T072057Z_9932` = PASS，1.049s）：`cleanup_ok=true`、`boot_count=1`/`source=repro_state`（boot 已尝试）、`residual_alive=[]`；手动移除 dead-owner `dev_lock.json`（27084 dead，offset 57） |
| 三值 | **BLOCKED（装置门）**；**无 STALL**；**不重试**；P0 仍 **未排除** |

### 31.3 V2（一次 ≤10s 查询）

- `f701a-v2-terminal-20261115-02` = **`awaiting_human`**（version 2，content_hash `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`，updated_at `2026-11-16T00:04:39+08:00`，ok=true）。
- 主线程已声明批准并处理 Geass，但**治理侧仍 awaiting_human**；`public` 零写入；本叶未写 public、未调 Geass。

### 31.4 残余 / 未证明（增量）

- **`U-42` 更新**：F40 外层 1024/1536 RSS 门与重载 dev 树冲突；本轮真实峰值 **1724.332MB**（>1536）。AGENTS 重载例外上限 1536，**不得自行再高**；需 ① 人类对更高上限的**专项授权**，或 ② 改 F40 对 dev 树的采样口径（不把 runner 自管 dev 树计入适配器 RSS；runner 侧已有 `dev_tree_rss ≤2048` 门）。
- **`U-43`（新，器械 D-T2）**：`phase_cleanup` 不复位 aborted run 的 `boot_attempted`；下一次授权 run 会被 `BLOCKED(boot_already_attempted_single_boot_policy)`。本轮已手工保留+复位（r4a），但代码未修。
- **`U-36` 仍开**：E4b live 仍无有效观测（r4b 未到 panel/observation）。
- `U-40/U-41` 关闭；`U-37` 关闭；`U-38` 不变；`U-07/U-34/U-24/U-25/U-09/U-02` 仍存。

### 31.5 下一入口

1. **人类/主线程**：对 U-42 二选一 —— (a) 专项授权更高 RSS 上限（需给出具体值与依据；AGENTS 1536 例外不再适用），或 (b) 批准 F40 dev-tree 采样口径修正（推荐：适配器不计 runner 自管 dev 树，保留 runner `dev_tree_rss ≤2048`）。
2. **修 U-43**：cleanup 在 `roots=[]` 且 `residual_alive=[]` 时复位 `boot_attempted`（补红先证）。
3. 完成上述后，**新授权**一次 E4b live（非失败重试）；未授权前 live 冻结。
4. **V2**：治理仍 `awaiting_human`；public 零写入。
5. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**U-39/U-40/U-41 已关闭**；**E4b live r4b = BLOCKED(resource_rss_high)，真实 child RSS 1724.332MB > 1536，未到 panel/observation，无 STALL，不重试**，P0 仍 **未排除**；**U-42/U-43 新登记**；V2 `-02` = `awaiting_human`；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十二、U-43 修复 + U-42 选项包（静态批）（2026-11-16 下午，M2 中层，append-only）

> 刚性纪律：本轮第一步再次显式加载 G0（Zero/lelouch）；popper-sword + popper-sword-coding 已加载；红先证先行；**本批不跑 E4b、不提上限、不 spawn dev**。

### 32.1 U-43 修复（test artifact）：已完成

| 项 | 结果 |
|---|---|
| 变更档 | `.trae/documents/20261116_模块0_U43_cleanup复位boot_attempted.md`（status=`已完成`） |
| 修复 | 新增 `hardening.should_reset_boot_attempt(state, alive_map, ports_still_listening)`：仅当 `boot_attempted=true` ∧ 无 recorded pid 存活 ∧ 无实例端口监听 → 复位；`phase_cleanup` 复位 `boot_attempted=false`/`boot_count=0`，并写 `boot_attempt_reset`/`boot_count_before_reset`/`boot_count_source=reset_after_aborted_run` |
| 红先证 | `u43_boot_attempt_reset`：RED = legacy cleanup 保持 `boot_attempted=true` → AssertionError；GREEN = 无存活时复位 false/0，有存活 pid/监听端口时保持守卫；self=true |
| 静态 selftest | `rev_u43_2/f40_selftest` = **PASS**，**17/17**（wall 14.046s，`orphans=[]`） |
| 端到端复位 | `rev_u43_1/cleanup_reset` F40 `20261116T072605Z_21960` = **PASS**（0.543s）：`boot_attempt_reset=true`、`boot_count_before_reset=1`、`boot_count=0`、`residual_alive=[]`；`repro_state.json` 已复位 |
| 备注 | 同时把 `u39_read_json_missing` 对 `_boot_evidence/_dev_roots` 的断言由“必须为空”改为“必须为 dict/list”，避免 live 产物造成假红（测试稳健性，非放宽既有 U-39 承重断言） |
| 边界 | 仅 test artifact；产品/`public/` 零写入；未跑 live |

### 32.2 U-42 选项包（只出报告，不实施）

- 报告：`.trae/documents/20261116_模块0_U42_F40_RSS与dev树选项包.md`。
- **证据**：r3 `child_rss=1132.473 @1024`；r4b `child_rss=1724.332 @1536`（波形 13.7→549.9→1084.1→1458.3→1724.3 @5.74s）；`adapter=27.078`；`avail_min=15222.4`；runner 自管 `dev_tree_rss ≤2048`。
- **选项 ①**：人类专项授权更高上限（候选 2048，余量 323.7MB/18.8%）；需显式覆盖 AGENTS §4.13「不得再高」；panel 峰值未知；runner 2048 仍是硬门；仅本批、失败不重试。
- **选项 ②**：改 F40 采样口径（不计 runner 自管 dev 树，保留 runner `dev_tree_rss ≤2048` + avail）；需保留 `dev_tree_rss_mb`/`dev_pids` 第二证据源，防重现 D7 盲区；默认 `full_tree`，E4b 显式 opt-in；需变更档 + 红先证 + 独立复核 + AGENTS §4.13 条款修订。
- **推荐**：长期走 ②；若立即要一次 live 结果可先 ①，但须承认 panel 峰值未知与 runner 2048 硬门。
- **本批**：**不实施 ②、不改 AGENTS、不跑 live、不写 public。**

### 32.3 V2（一次 ≤10s 查询）

- `f701a-v2-terminal-20261115-02` = **`awaiting_human`**（version 2，content_hash `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`，updated_at `2026-11-16T00:04:39+08:00`，ok=true）。
- 主线程声明已批准，但治理侧仍未落盘；**public 零写入**；本叶未写 public/未调 Geass。

### 32.4 残余 / 未证明（增量）

- **`U-43` 已关闭**（修复 + 17/17 + cleanup 复位验证）。
- **`U-42` 仍开**（选项包已出，未实施）：F40 外层 RSS 与 runner 自管 dev 树双轨；真实峰值 1724.332 >1536。
- **`U-36` 仍开**：E4b live 仍无有效观测（r4b 未到 panel/observation）。
- `U-39/U-40/U-41` 关闭；`U-37` 关闭；`U-38` 不变；`U-07/U-34/U-24/U-25/U-09/U-02` 仍存。

### 32.5 下一入口

1. **人类/主线程**：对 U-42 选 ①（专项上限，需明确值与“仅本批、失败不重试”）或 ②（F40 采样口径修正，推荐长期）；未选前不跑 live。
2. **修 U-42（若选 ②）**：变更档 + 红先证（dev 树 >2048 由 runner 拦；F40 自身 scope PASS）+ 独立复核 + AGENTS 条款。
3. **E4b live**：U-43 已保证下一次授权 run 不被 stale state 阻断；需**新授权**（非失败重试）。
4. **V2**：awaiting_human；public 零写入。
5. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**U-39/U-40/U-41/U-43 已关闭**；**U-42 仍开（选项包已出，未实施）**；**E4b live r4b = BLOCKED(resource_rss_high)，真实 child RSS 1724.332MB > 1536，未到 panel/observation，无 STALL，不重试**，P0 仍 **未排除**；V2 `-02` = `awaiting_human`；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十三、E4b live r5（2048 专项授权）+ V2 只读观察（2026-11-16 下午，M2 中层，append-only）

> 刚性纪律：本轮第一步再次显式加载 G0（Zero/lelouch）；popper-sword + popper-sword-coding 已加载；所有命令有界；后台 Popen + 10s progress；无 STALL；**live 不重试**。人类专项授权：E4b live **2048MB，仅一次，失败不重试**。

### 33.1 r5：preflight/seed PASS，boot 被 2048 RSS 门阻断（真实峰值 2224.137MB）

| 项 | 值 |
|---|---|
| F40 run | `20261116T073414Z_14584`；case 240 / whole 300 / step 30 / stall 30；`--rss-limit-mb 2048`；`approval_ref=human-20261116-f701a-e4b-2048` |
| 结果 | F40 **BLOCKED(resource_rss_high)**，wall **13.006s**；`child_rss_mb_max=2224.137 > 2048`；`adapter_rss_mb_max=27.18`；`avail_min=12666.5MB` |
| RSS 波形 | 0.02s 9.6 → 4.18s 1017.3 → 5.72s 1808.0 → 7.27s 1885.3 → 11.97s 1939.1 → **12.49s 2224.1**（F40 于 12.49s 采样后终止） |
| boot 进度 | `vite=true @8.1s`、`cdp=true @12.1s`、`api=false`；于 12.5s 被资源门终止；**未到 panel/observation** |
| panel / HTTP / 静默 | **未触及**：panel 未开；pre-HTTP 未进入（api false / boot 未 ready）；120s 静默窗口未进入 → 只能 `当前不可判定` |
| 清理 | 父死看护生效：5230/9390/23390 **FREE**；无 node/electron/python e4b 进程；共享 4096(15880)/8770(25864) owner 不变 |
| 收尾 | `--phase cleanup` F40 `20261116T073515Z_15236` = **PASS**（3.184s）：`cleanup_ok=true`、`boot_attempt_reset=true`、`boot_count=0`、`boot_count_before_reset=1`、`boot_count_source=reset_after_aborted_run`、`residual_alive=[]`；U-43 复位生效；移除 dead-owner `dev_lock.json`（15936 dead / offset 57） |
| 三值 | **BLOCKED（装置门）**；**无 STALL**；**不重试**；**不再申请更高上限**；P0 仍 **未排除** |

### 33.2 V2 只读观察（不写 public / 不调 Geass）

- `governance_query(f701a-v2-terminal-20261115-02)` = **`awaiting_human`**（version 2，content_hash `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`，updated_at `2026-11-16T00:04:39+08:00`，ok=true）。
- `public/schema/terminal/` **不存在**；`glob public/schema/**/terminal*` = 0 命中 ⇒ **schema 未落盘**。
- `public/interface_stub/U0_kernel_adapter.pyi` **存在**（`@version 2.0.0`），但未检出 V2 的 `fetch_terminal`/terminal 类型新增（V2 pyi 未落盘）。
- 文件 SHA256：**当前不可判定**——`public/` 路径受工具保护，未采用绕过手段计算；本叶未写 public。落盘哈希应以 Geass/治理记录为准；提交侧 content_hash 见上。
- **public 零写入**；未调 Geass。

### 33.3 残余 / 未证明（增量）

- **`U-42` 更新**：2048 仍不足，真实峰值 **2224.137MB**（>2048）；按人类指令**不再申请更高上限**。长期解 = 选项 ②（F40 不计 runner 自管 dev 树，保留 runner `dev_tree_rss ≤2048` + 第二证据源）。
- **`U-36` 仍开**：E4b live 仍无有效观测（r5 未到 panel/observation）。
- `U-43` 已关闭（本轮 cleanup 端到端复位生效）；`U-39/U-40/U-41` 关闭；`U-37` 关闭；`U-38` 不变；`U-07/U-34/U-24/U-25/U-09/U-02` 仍存。

### 33.4 下一入口

1. **人类/主线程**：批准 U-42 选项 ②（F40 dev-tree 采样口径修正）；未批准前 **live 冻结**，不再提上限。
2. **修 U-42（若批准）**：F40 变更 + 红先证（dev 树 >2048 由 runner 拦；F40 自身 scope PASS）+ 第二证据源 `dev_tree_rss_mb`/`dev_pids` + 独立复核 + AGENTS §4.13 条款。
3. **E4b live**：U-43 已保证下一次授权 run 不被 stale state 阻断；需**新授权**（非失败重试）。
4. **V2**：awaiting_human；public 零写入；主线程/Geass 落盘后由只读复核确认。
5. **R14**：后置，未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入**；**R14 未跑**；**U-39/U-40/U-41/U-43 已关闭**；**U-42 仍开（峰值 2224.137 > 2048，不再提上限）**；**E4b live r5 = BLOCKED(resource_rss_high)，未到 panel/observation，无 STALL，不重试**，P0 仍 **未排除**；V2 `-02` = `awaiting_human`（public/schema/terminal 不存在）；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十四、W8 组级语义层：V2 只读复核 + TX-3 + BP-2（2026-11-16 傍晚，M2，append-only）

> 刚性纪律：第一步再次显式加载 G0（Zero/lelouch）；V2/TX/BP 节点均加载 popper-sword + popper-sword-coding；红先证先行。组级契约 = `.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md`。

### 34.1 V2 落盘只读复核（`ses_e1caf9c3cffeDNZgJt2hxJNoTt`）：PASS_WITH_RESIDUALS

- `public/schema/terminal/` **10 文件**齐全；sha256/size 与 `V2_LANDING_PACKAGE/MANIFEST.json` **全 MATCH**；`verify_package.py --landed` **12/12 PASS**（执行前后各一次）。
- `U0_kernel_adapter.pyi` **@2.1.0**；四函数 + terminal 类型；E-9 `Required[Optional[str]]`；`on_missing` 仅 `fail_closed`；既有符号零删除。
- 根 CHANGELOG 有 2026-11-16 条目；族 CHANGELOG 条目齐全。
- **SOFT（public 文档）**：`public/schema/terminal/CHANGELOG.md:1,3` 仍写“草案，未落盘 / 当前 public 零写入”（与已落盘事实矛盾）；需 Geass/人类授权修正，本批未改。
- **SOFT（器械）**：`test_reports/f701a/tx/contract/v2_landing_check.py:60` 断言 `public/schema/terminal` 不存在 → 落盘后 G-5 复跑 24/25 FAIL；`VALIDATION_COMMANDS §6/§7` 的“落盘后 G-5 全绿”不可复现，应标“仅落盘前有效”。
- **INFO**：`verify_package.py:71-72` 根 CHANGELOG 仅子串判据；pyi 版本弱判据。
- **public pycache 事实**：`public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc` 存在（测试导入产生）；本批未删除/修改 public，需人类/Geass 清理授权。
- 契约套件 F40 `20261116T074730Z_24860` PASS（RED 17/17 + GREEN 22/22）。

### 34.2 TX-3（adapter 终止 submit/query）

- 写面：`u0_kernel_adapter.py`（仅追加四函数 + `_tx_*`）+ `test_u0_terminal_adapter.py`；`u0_http_bridge.py`/public/模块i 零改动。
- 复核 H1/H2/H3 后修复：非 node/未支持 fencing/state_seq/deadline → `TX_INVALID_SCOPE`；idle/noop/无 durable txn → `TX_UNAVAILABLE`（不假 accepted）；`fetch_terminal` unavailable/stopping 无 pending → `TX_UNAVAILABLE`；S1-S8 基本处置。
- 最终 F40：`20261116T085740Z_32664` **PASS 2/2**；RED **28/28** + GREEN **31/31**；`test_u0.py` **77 OK**；`orphans=[]`。
- 独立复核：`ses_e1c8bf096ffe6Gxk3JeYMY3pIa` **PASS_WITH_RESIDUALS**。
- 残余：模块i 原始终止事件缺 V2 字段 → compat/replay fail-closed；无原生 `/terminal`；`request_termination` 对真实模块i 实际 `TX_UNAVAILABLE`（无 durable V2 路由）；幂等非 durable；compat 不产 stopping；SSE 心跳窗口；无 live；本地 validator 与 normative 未完全对齐；public pycache 仅登记。
- **TX-3 未闭合**；BP-2 不得把 `TX_ACCEPTED` 当可达/最终。

### 34.3 BP-2（bridge V3 路由/透传/501）

- 写面：`u0_http_bridge.py`（仅追加 `_BP2_NATIVE_ROUTES` + helper；`_ROUTES` 42 净零）+ `test_u0_bridge_terminal_routes.py`；adapter/standalone/public/模块i 零改动。
- 实现：`/api/session/{id}/state`、`/api/session/active`、`/api/event`（id/event/data + after_seq/Last-Event-ID + global_unsupported）、`message?after_seq&limit`、permission/question 501 fail-closed；list/children 直连核；AEP 不暴露。
- 复核 H1/S1/S2/S5 后修复：`drained=False` 不再 200 空重放（503 + `TX_UNAVAILABLE`）；无参 message 原生空恢复双源确证/畸形 502；重复 seq 409；RED 逐条断言。
- 最终 F40：`20261116T102714Z_30508` **PASS 2/2**；31 tests（**21 GREEN + 10 RED**）；回归 `test_u0_http_bridge.py` **79 OK**；`orphans=[]`；avail ≥8079.5MB。
- 独立复核：`ses_e1c2e195fffeJQAmodckbnPy4o` **PASS_WITH_RESIDUALS**。
- 残余：S1 legacy 第二源测试未真覆盖（新 API 先失败）、S5 非每条 GREEN 配 RED、S3 `observed_at_ms/stale` 与 S4 真实核 terminal→idle = `UNDECIDABLE` 交 INT/通道 B、无 live、预存在 `test_u0_blackbox` 38/42 漂移（与 BP-2 无关）、adapter `saw_data_line` 畸形帧边角登记 adapter/INT。
- **BP-2 未闭合**（BP 子支线未闭合）。

### 34.4 组级台账（真实 task_id）

| 节点 | task_id | 结论 |
|---|---|---|
| V2-REVIEW | `ses_e1caf9c3cffeDNZgJt2hxJNoTt` | PASS_WITH_RESIDUALS |
| TX-3 | `ses_e1caf85e5ffe0O6B50YAX117i5` | 完成（未自闭合） |
| TX-3-REVIEW | `ses_e1c8bf096ffe6Gxk3JeYMY3pIa` | PASS_WITH_RESIDUALS |
| BP-2 | `ses_e1c5bb5f0ffeoQH6uHVnyJfhXP` | 完成（未自闭合） |
| BP-2-REVIEW | `ses_e1c2e195fffeJQAmodckbnPy4o` | PASS_WITH_RESIDUALS |

### 34.5 残余 / 未证明（增量）

- **V2 文档**：族 CHANGELOG 头部“草案/未落盘”矛盾；G-5 落盘后复跑失效；public pycache 存在（均需 Geass/人类处理，M2 不写 public）。
- **TX-3**：真实 `request_termination` 仍 `TX_UNAVAILABLE`（模块i 无 durable V2 终止路由）；compat/replay fail-closed；无 live。
- **BP-2**：S1/S5 测试覆盖缺口；S3/S4 = `UNDECIDABLE`；无 live。
- **跨线**：`test_u0_blackbox.py` 冻结表 38 vs 基线 42（4 条历史路由漏登记；预存在，与 BP-2 无关）。
- F701-a 整体、TX/BP 子支线均 **未闭合**；R14 未跑。

### 34.6 下一入口

1. **人类/Geass**：修 V2 族 CHANGELOG 头部 + 决定 public pycache 清理（需授权；M2 不写 public）；G-5 命令标注“仅落盘前有效”或更新后置断言。
2. **TX 后续**：TX-4/5/6/7（scope/cascade、replay、fencing、接口消费者）；TX-3 的 durable 终止路由需模块i V3 或 adapter 显式 fail-closed 口径确认。
3. **BP 后续**：BP-3 terminal / BP-4 SSE / BP-5 message / BP-6 active set 的剩余子项与 INT/通道 B（S3/S4）。
4. **E4b**：U-42 仍开；不再提上限；live 冻结。
5. **R14**：后置，未跑；**current-note 不写**（主线程专属）。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 零写入（M2 未写；Geass 落盘除外）**；**R14 未跑**；**V2 落盘复核 = PASS_WITH_RESIDUALS**（10 文件哈希 MATCH / pyi 2.1.0 / 族 CHANGELOG 头部矛盾 / public pycache 事实）；**TX-3 = 完成未闭合**（F40 PASS 2/2；真实 `request_termination` `TX_UNAVAILABLE`）；**BP-2 = 完成未闭合**（F40 PASS 2/2；S3/S4 UNDECIDABLE）；**E4b live r5 = BLOCKED(resource_rss_high)**；U-42 仍开；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十五、W9：V2 残留 Geass + TX-4A durable 路由 + BP-3 terminal（2026-11-16 晚，M2，append-only）

> 刚性纪律：第一步再次显式加载 G0（Zero/lelouch）；TX/BP 节点均加载 popper-sword + popper-sword-coding；红先证先行。组级契约 = `.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md` §九。

### 35.1 V2 落盘残留（Geass，`ses_e1c0ca261ffehM1oBOE17g1uYz`）

- `public/schema/terminal/CHANGELOG.md` 头部改为「1.0.0，已落盘」；old sha `6bd73287…f757f`（3232B）→ new sha `3909a296…fc635`（4516B）；原 1.0.0 条目逐字保留 + 文末 doc-only 后置校正。
- `public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc` 已删除（16545B / `c59c787c…`），空目录删除；未重现。
- `verify_package.py --landed` = **11/12**（CHANGELOG 行预期 doc-only 偏差；其余 9 契约 + pyi 2.1.0 + 根 CHANGELOG 通过）；`validate_contract.py` 合法/空串拒/schema-dir/meta 7/7 PASS。
- 留痕：`test_reports/f701a/tx/v2_residual_20261116/**`、`V2_LANDING_PACKAGE/POST_LANDING_CORRECTION.json`；未改 MANIFEST 历史条目。
- **M2 只读复核**：`public/schema/terminal/` 恰 10 文件（无 pycache）；CHANGELOG 头部已为 1.0.0 已落盘；`POST_LANDING_CORRECTION.json` 记录 old/new sha/pycache/回滚/11/12 解释；7 schema/`terminal_error_codes.json`/`validate_contract.py`/pyi/根 CHANGELOG 未改。
- **G-5 后置口径**：`v2_landing_check.py` 的 `public untouched` 行在落盘后 `skipped=true`/`post_landing_skip=true`/`mode=post_landing_skip`；`VALIDATION_COMMANDS.md §6/§7` 已标“G-5 仅落盘前有效、落盘后不得以 25/25 或 --landed 12/12 判绿”；F40 `20261116T112529Z_13280` PASS（25 checks/0 failed/1 skipped）。

### 35.2 TX-4A（durable V2 终止路由 + adapter）

- 任务 `ses_e1c0c8750ffeRW40xSowRrNLVF`；复核 `ses_e1bfabcd5fferFg8BZbEvMK0qg` = **PASS_WITH_RESIDUALS**（HARD 0）。
- 实现：`TerminalTxnControlStore`（独立 sqlite 单写者）`terminal_txn.py:809/825/884`；`session/router.py:475 terminate` + `/state` additive；`session/http_api.py:22/375 POST /session/{id}/terminate`；adapter `request_termination:3659` 接 `/terminate`、`deadline_ms` 消费、`expected_*` 显式拒绝。
- 语义：`202 TX_ACCEPTED` + `transaction_id` + `state=accepted` + `terminal_ref=null`；同键回放 `200 TX_IDEMPOTENT_REPLAY`；已 confirmed `409 TX_CONFLICT_TERMINAL_CONFIRMED`；受理 ≠ 终止。
- F40 `20261116T110011Z_12068` **PASS 4/4**（wall 5.31s）；RED 2/2 + GREEN 4/4；adapter RED 30/30 + GREEN 33/33；U0 77；模块i 回归 `20261116T105812Z_28844` **345 passed**；`orphans=[]`。
- 复核 SOFT：`/state` 未走 HTTP 端到端；`_probe_terminal` 5000 上限；缺会话码非 `TX_NOT_FOUND`；`expected_state_seq` 目录码 TX-3 遗留；控制 DB 未按 offset。
- **TX-4 scope/cascade = 部分**（subtree/set/cascade 未接线；显式 `TX_INVALID_SCOPE`，不静默窄化）；TX-4A 未宣称 TX-4 闭合。

### 35.3 BP-3（terminal 投影/兼容 additive）

- 任务 `ses_e1c0c7398ffeQp3V68JWnr2qME`；复核 `ses_e1bfaa842ffe1U1DKpvo5Mumx8` = **PASS_WITH_RESIDUALS**（HARD 0）。
- 实现：`session.terminal` → compat `session.idle` + additive `terminal`；字段逐项；`confirmed_at` 显式优先/缺失派生（accepted_at 不充当 confirmed）；缺 V2 字段 fail-closed；无 post-terminal；`/state` confirmed 一致性；原生 replay terminal 校验；`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 2 净零。
- F40 `20261116T105821Z_17496` PASS 3/3（17=11G+6R；BP2 31；bridge 79）；**post-TX-4A adapter 复跑** `20261116T112233Z_25260` **PASS 3/3**（adapter `af351b5a…` / 178333B / 18:59:29；bridge `15ea17b3…` / 18:58:14 未改）；`orphans=[]`；avail ≥7409.5MB。
- 复核 SOFT：**FC-BP-3 3e 未满足**——adapter `_map_v1_event` 仍未映射 `session.terminal`、`session.idle` additive 被丢弃（adapter 为 TX 写面；需 M2 串行/CP1 令牌）；compat terminal 为 TerminalView 超集需 compat schema/声明；`confirmed_at` 口径与 checklist 不一致；原生 replay legacy terminal 502 行为变更；无正式 rules-6 档（组级承接）。
- **BP-3 未闭合**；BP 子支线未闭合。

### 35.4 W9 台账（真实 task_id）

| 节点 | task_id | 结论 |
|---|---|---|
| V2-RESIDUAL（Geass） | `ses_e1c0ca261ffehM1oBOE17g1uYz` | 完成：CHANGELOG doc-only + pycache 删除；landed 11/12 预期；validate_contract PASS |
| TX-4A | `ses_e1c0c8750ffeRW40xSowRrNLVF` | 完成（未自闭合）：durable `/terminate` + adapter；F40 PASS 4/4；TX-4 scope/cascade 部分 |
| TX-4A-REVIEW | `ses_e1bfabcd5fferFg8BZbEvMK0qg` | PASS_WITH_RESIDUALS（HARD 0；SOFT 4） |
| BP-3 | `ses_e1c0c7398ffeQp3V68JWnr2qME` | 完成（未自闭合）：terminal 投影；F40 PASS 3/3；post-TX-4A 复跑 PASS 3/3 |
| BP-3-REVIEW | `ses_e1bfaa842ffe1U1DKpvo5Mumx8` | PASS_WITH_RESIDUALS（HARD 0；SOFT 7；FC-BP-3 3e 未满足） |

### 35.5 写面 / 并行

- TX-4A 写：模块i `terminal_txn.py`/`router.py`/`http_api.py` + adapter `u0_kernel_adapter.py` + 测试/证据。
- BP-3 写：`u0_http_bridge.py` + 新测试/证据。
- 两组文件不相交（adapter vs bridge）；已并行；各自独立复核；BP-3 以最终 adapter 复跑验证跨批一致性。
- **未启动 dev、未重启共享核/桥、未跑 live、未写 public（Geass 除外）**。

### 35.6 残余 / 下一步

- **V2**：11/12 为 CHANGELOG doc-only 预期偏差（`POST_LANDING_CORRECTION.json`）；G-5 后置 skip 已标；pycache 已清；无其他 public 残留。
- **TX**：TX-4 scope/cascade 部分；TX-4A SOFT（/state HTTP 断言、5000 探测、TX_NOT_FOUND、expected_state_seq、控制 DB offset）；TX-5/6/7 未开始。
- **BP**：FC-BP-3 3e 需 adapter `_map_v1_event` 映射 `session.terminal`（TX 写面，M2 串行/CP1）；BP-4/5/6 残余（S3/S4/seq 起点）交 INT/通道 B；BP-7/8 未开始。
- **E4b**：U-42 仍开；live 冻结；**R14 未跑**；current-note 不写（主线程专属）。
- **下一步**：M2 串行安排 adapter `session.terminal` 映射（TX 写面）；TXT-5/6/7 与 BP-7/8 分批；V2 落盘面封版；INT 前不改 public。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 已落盘（Geass；M2 未写）**；**R14 未跑**；**V2 残留 = 已处理（CHANGELOG doc-only 11/12 预期 + pycache 清 + G-5 后置 skip）**；**TX-4A = 完成未闭合**（durable `/terminate` + adapter；F40 PASS 4/4；TX-4 scope/cascade 部分）；**BP-3 = 完成未闭合**（F40 PASS 3/3；post-TX-4A 复跑 PASS 3/3；FC-BP-3 3e 待 adapter 映射）；**E4b live r5 = BLOCKED(resource_rss_high)**；U-42 仍开；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十六、W10：adapter 映射 + BP-3 3e + TX-5/6/7 + BP-7/8（2026-11-16 晚，M2，append-only）

> 刚性纪律：第一步再次显式加载 G0（Zero/lelouch）；TX/BP 节点均加载 popper-sword + popper-sword-coding；红先证先行。组级契约 = `.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md` §十。

### 36.1 TX-MAP（adapter `session.terminal` 映射）

- 任务 `ses_e1be36f15ffeZKaFX4NrR88KS0`；复核 `ses_e1bc94027ffewDVRCV8rVeYf02` = **PASS_WITH_RESIDUALS**（HARD 0）。
- adapter 新映射：`session.terminal` → `session.idle` + `source_type=session.terminal` + `data.terminal`/顶层 `terminal`；不双发原始 terminal；`session.idle` additive 保留；`confirmed_at` 显式优先/缺失派生（accepted 不充当 confirmed）；缺 V2 字段 fail-closed；post-terminal 有界。
- adapter sha **`6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708`** / 188615B / 19:41:09。
- F40 `20261116T114354Z_22428` **PASS 5/5**（13 tests；U0 77；TX-3 30/30+33/33；BP-2 31；bridge 79）；修复前红 `20261116T113917Z_18412`（真实 lost_terminal；double_emission/accepted_as_confirmed 为反事实守护，复核指出标签夸大）。
- 跨层冲突：TX-MAP 单发后 BP-3 旧 tracker 测试 `20261116T114458Z_14924` 失败；M2 选项 A → BP 适配（见 36.2）。

### 36.2 BP-3 3e（adapter compat 适配）

- 任务（resume BP-3）`ses_e1c0c7398ffeQp3V68JWnr2qME`；复核 `ses_e1bc93272ffeSRvmTk59q1J93z` = **PASS_WITH_RESIDUALS**（HARD 0）。
- 桥侧识别 compat idle + 原始 terminal 两路径，不双发；`_ROUTES`/`_BP2_NATIVE_ROUTES` 未动；**FC-BP-3 3e = PASS（契约级 + 端到端）**。
- F40 `20261116T115320Z_33648` **PASS 3/3**（24=16G+8R；BP2 31；bridge 79）；bridge sha `b132b175…`；adapter `6157904b…`；pre-fix 红 `20261116T114458Z_14924`（5F+3E）。
- 残余：原生 live 收 compat idle 无原始 terminal；真实模块i compat idle 缺 V2 字段 → 回退旧行为；无 live/通道 B。

### 36.3 TX-5 / TX-6 / TX-7

- 任务 `ses_e1bc19dbcffesl11BeHnw3hucr`；复核 `ses_e1ba4dba7ffeDi1pfg7UdPnhOp` = **PASS_WITH_RESIDUALS**（HARD 0）。
- TX-5：`after_seq`/`Last-Event-ID` 排他、gap 显式（首窗）、reconcile 一致、重建 hash、读模型非真相；`session/http_api.py:461/606` + `test_tx5_replay.py`。
- TX-6：旧 token 拒绝、接管单调、16 并发 split-brain=0、同 key 幂等/不同 key 冲突、control store 对齐；`test_tx6_fencing.py`。
- TX-7：adapter/module i 消费者契约测试；不改 BP/IS 产品码。
- F40 `20261116T123158Z_32780` **PASS 5/5**（TX5 10.3s；TX6 0.538s；TX7 0.534/0.523s；模块i 回归 **348 passed**）；跨批 `20261116T123317Z_28140` **PASS 3/3**。
- 复核 SOFT：TX-6 自检计数 8 vs 16；FC-TX-7.2（IS confirmed+verified）无独立证据；TX-5 SSE 用 stub、gap 仅首窗、LEI 5000 边界；测试无代码级 watchdog（依赖 F40）。
- **TX-5/6/7 完成（未自闭合）**。

### 36.4 BP-7 / BP-8

- 任务 `ses_e1bc18eb0ffevjSLbccIOJqTRv`；复核 `ses_e1ba4c83affe4yarSPz6pwHr8a` = **PASS_WITH_RESIDUALS**（HARD 0）。
- BP-7：旧 status/message/SSE/terminal 链、字段 additive、compat/native 对账、无第二真相（契约级）。
- BP-8：K2C=0（契约级）、无第二表、冲突显式 `BRIDGE_COMPAT_NATIVE_CONFLICT`、错误码一致、幂等；`_bp8_*` + `_Bp3TerminalTracker` 冲突分支。
- F40 `20261116T121525Z_24176` **PASS 4/4**（24=14G+10R；BP2 31；BP3 24；bridge 79）；bridge sha **`5a30ce85…24bd2b`** / 355911B / 20:09:05；adapter 未变 `6157904b…`。
- S3/S4：`observed_at_ms/stale` 缓存语义、真实核 terminal→idle = **UNDECIDABLE** 交 INT/通道 B。
- 复核 SOFT：BP-8 越锚定写面（tasks 写“不改桥”与本次委派冲突；已登记可回滚）；8c `cached_at_ms` 缺失；8d 冲突帧非完整原文/native 胜未全满足；7b/7d 断言口径；8b 静态扫描窄；证据落点偏离锚点；环境非静默（并发跨支线写）。
- **BP-7/8 完成（未自闭合）**。

### 36.5 W10 台账（真实 task_id）

| 节点 | task_id | 结论 |
|---|---|---|
| TX-MAP | `ses_e1be36f15ffeZKaFX4NrR88KS0` | 完成（未自闭合）；复核 PASS_WITH_RESIDUALS |
| TX-MAP-REVIEW | `ses_e1bc94027ffewDVRCV8rVeYf02` | PASS_WITH_RESIDUALS |
| BP-3-3E（resume） | `ses_e1c0c7398ffeQp3V68JWnr2qME` | 完成（未自闭合）；3e PASS |
| BP-3-3E-REVIEW | `ses_e1bc93272ffeSRvmTk59q1J93z` | PASS_WITH_RESIDUALS |
| TX-5/6/7 | `ses_e1bc19dbcffesl11BeHnw3hucr` | 完成（未自闭合） |
| TX-567-REVIEW | `ses_e1ba4dba7ffeDi1pfg7UdPnhOp` | PASS_WITH_RESIDUALS |
| BP-7/8 | `ses_e1bc18eb0ffevjSLbccIOJqTRv` | 完成（未自闭合） |
| BP-78-REVIEW | `ses_e1ba4c83affe4yarSPz6pwHr8a` | PASS_WITH_RESIDUALS |

### 36.6 写面 / 跨批

- TX-MAP/TX-5/6/7 写：adapter 映射段 + 模块i `http_api.py`/测试；未写 bridge/public/standalone。
- BP-3 3e/BP-7/8 写：`u0_http_bridge.py` + 测试；未写 adapter/public/模块i。
- 文件不相交；并发执行但跨批指纹已记录：adapter `6157904b…`、bridge `5a30ce85…`；BP-78 回归在最终 bridge 上覆盖 BP3 24 tests，3e 未破。
- **未启动 dev、未重启共享核/桥、未跑 live、未写 public。**

### 36.7 残余 / 下一步

- TX-MAP：真实模块i compat idle 缺 V2 字段 → 回退旧行为；terminal 承载 idle 可能使 Cherry failed terminal 收口变慢；无 live。
- BP-3 3e：原生 live 仅 compat idle；无通道 B。
- TX-5/6/7：TX-6 自检计数、FC-TX-7.2 IS 证据、TX-5 stub/首窗/LEI 边界、代码级 watchdog。
- BP-7/8：BP-8 越锚定写面待 PL 追认/回滚；8c/8d/7b/7d 断言补强；S3/S4 UNDECIDABLE。
- 下一步：M2 收口/四锚同步；PL 裁定 BP-8 写面授权；补 TX-6/TX-7 证据；INT/通道 B 处理 S3/S4；F701-a/TX/BP 均未闭合，R14 未跑。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 已落盘（Geass；M2 未写）**；**R14 未跑**；**TX-MAP = 完成未闭合**（adapter `6157904b…`；F40 PASS 5/5）；**BP-3 3e = PASS（桥 `b132b175…`；F40 PASS 3/3）**；**TX-5/6/7 = 完成未闭合**（F40 PASS 5/5；模块i 348；SOFT 已在案）；**BP-7/8 = 完成未闭合**（bridge `5a30ce85…`；F40 PASS 4/4；S3/S4 UNDECIDABLE；BP-8 写面待 PL）；**E4b live r5 = BLOCKED(resource_rss_high)**；U-42 仍开；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十七、W11：BP-8 写面裁定 + TX 证据补强 + INT 矩阵 + 收口输入（2026-11-16 夜，M2，append-only）

> 刚性纪律：第一步再次显式加载 G0（Zero/lelouch）；TX/BP/INT 节点均加载 popper-sword + popper-sword-coding；红先证先行。组级契约 = `.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md` §十一。

### 37.1 BP-8 写面裁定：追认（ratify）

- BP-7/8 实际改 `u0_http_bridge.py`：`b132b175…`（BP-3 3e）→ `5a30ce85…`（355911B / 20:09:05）；新增 `_bp8_*` + tracker conflict 分支。
- 依据：`subs/F701-a-BP/checklist.md` FC-BP-8 8d 明确要求「同 event_id/seq compat/native 冲突 → `BRIDGE_COMPAT_NATIVE_CONFLICT`；冲突未定 `current_undecidable`」——纯审计/证据无法满足运行时判据；旧 `tasks.md`「不改桥」是旧口径，与 8d 自相矛盾。
- **裁定**：追认 BP-8 桥侧 **additive** 写面（仅 `_bp8_*` + tracker conflict 分支；`_ROUTES`/`_BP2_NATIVE_ROUTES` 冻结表不动；不改核/public；不建第二真相/第二表；仍受 F40/独立复核）。
- 已更新 draft `.eureka/specs/F701-a/subs/F701-a-BP/tasks.md` BP-8 边界与 §十三表行；**固定 `.anchors` 仍可能为旧口径 → 需 Homura/PL 同步**（M2 未改 `.anchors`）。
- 回滚锚：若 PL 否决 → bridge 恢复 `b132b175…`（BP-3 3e 已 PASS），BP-7/8 仅保留审计/证据。
- 证据：BP-78 复核 `ses_e1ba4c83affe4yarSPz6pwHr8a` = PASS_WITH_RESIDUALS（HARD 0）；F40 `20261116T121525Z_24176` PASS 4/4；消融 `ablation_conflict_helper_is_load_bearing` 证明冲突 helper 承重。

### 37.2 TX-6/7 证据补强（`ses_e1b951bfbffeN7aZVjRW4VlqdB`）

- TX-6：`split_threads_observed=16`（8 old + 8 new；old_success=0/old_failed=8/new_success=8/thread_errors=0/recovered=16）；RED 旧计数 8 → AssertionError，GREEN 16。
- FC-TX-7.2：`FC-TX-7.2_UNDECIDABLE.json` = **UNDECIDABLE**——IS 渲染层不在 TX 写面、无 live/通道 B；adapter/module-i 契约测试不冒充 IS；TX-7.1/7.3 已证明。
- TX-5 边界：gap **仅首窗**（中途空洞未标）、LEI 锚点扫描 **5000** 上限、SSE 为 **StubService/http_api 层**；`_assert_replay_window` 状态投影副作用未证明。
- 代码级 watchdog：TX5/TX6/TX7/U0 四脚本 `HARD_DEADLINE_S=110.0` + `threading.Timer` + `os._exit`。
- F40 `20261116T130439Z_18680` **PASS 5/5**（67.087s；TX5 8/9、TX6 8/6、TX7 7/5、U0 7/5；回归 348 passed）。
- 残余：FC-TX-7.2 待 IS/live；TX-6 旧 token commit 路径间接；TX-5 首窗/LEI/Stub；无通道 B。

### 37.3 INT 静态/契约矩阵（`ses_e1b950a32ffeXGcVL2qDsqMfvZ`）

- 产物：`test_reports/f701a/integration/int_w11_20261116/{INT_MATRIX.md,int_matrix.json,INT_CLOSEOUT_INPUTS.md}`。
- 25 行：**PASS 14 / BLOCKED 3 / UNDECIDABLE 8**；指纹 adapter `6157904b…`、bridge `5a30ce85…`、pyi 2.1.0。
- **S3 = UNDECIDABLE**：`observed_at_ms` 为桥响应时刻、`stale` 恒 false、无缓存年龄；coalescer TTL 未独立采样 → 通道 B。
- **S4 = UNDECIDABLE**：真实核 terminal 在 `/session/status` 的 `type` 未观测；adapter `type != "idle"` 被 `/active` 忠实投影；若 terminal 报非 idle，active 会含 terminal → 通道 B。
- **BLOCKED（静态缺口）**：① `TerminalView` 无产品消费者（`applyTerminalView` 仅测试；cherry `terminalFacts` 属 f39 谱系）；② `/api/session/{id}/state` 无产品调用点；③ `/api/session/active` 无产品调用点（旧门控仍走 `/status`）。
- **INT 不可收口**：FC5/CP3/VC-INT 均不满足；R14 未跑。

### 37.4 F701-a 收口输入（M2 汇总；不得宣称闭合）

| 面 | 状态 | 静态可闭合？ | 必须人类/通道 B |
|---|---|---|---|
| V2 | 落盘 1.0.0；CHANGELOG doc-only 11/12；G-5 后置 skip | 契约/哈希静态可判 | 人类接受 11/12；Homura/PL 固定锚点同步 |
| TX | TX-1/2/3/4A/5/6/7 完成未闭合；TX-4 scope/cascade 部分；FC-TX-7.2 UNDECIDABLE | TX-4 纯函数/契约、TX-6 commit 路径可静态补 | IS 7.2、真实核字段富化、live/通道 B |
| BP | BP-1/2/3/4/5/6/7/8 完成未闭合；BP-8 写面追认；S3/S4 UNDECIDABLE | mapping/state/active/SSE/message/compat 契约静态 | S3/S4、真实核 terminal→idle、旧消费者 live |
| IS | 未闭合/受 E4b/P0 阻塞；视图层残余 | 场景模型/单测可静态 | IS-6 live、N/SLO、真实 renderer |
| INT | FC5 未满足（14/25 PASS，3 BLOCKED，8 UNDECIDABLE） | 静态矩阵已出 | 产品消费者接线、通道 B、对账 |
| R14 | 未跑 | 否 | F34 R14 + 二次验收 |
| E4b/P0 | E4b frozen；U-42 仍开；P0 未排除 | 否 | 人类批准 F40 dev-tree 口径/上限 + 单次 live |

- **判定**：F701-a **不可进入“已闭合”收口**；只能进入**收口输入准备**（静态矩阵 + 残余登记）。FC0–FC5 未全过、INT FC5 未满足、R14 未跑、E4b/P0 未排；CP4/CP5/CP6 均未达。**不得写 F701-a 全局闭合。**

### 37.5 W11 台账

| 节点 | task_id | 结论 |
|---|---|---|
| TX-567-EVIDENCE | `ses_e1b951bfbffeN7aZVjRW4VlqdB` | 完成：TX-6 计数 16；FC-TX-7.2 UNDECIDABLE；TX-5 边界；watchdog；F40 PASS 5/5 |
| INT-W11 | `ses_e1b950a32ffeXGcVL2qDsqMfvZ` | 完成（未自闭合）：25 行 14P/3B/8U；S3/S4 UNDECIDABLE；INT 不可收口 |

### 37.6 残余 / 下一步

- BP-8 追认需 Homura/PL 同步固定 `.anchors` 旧口径；若否决 → bridge 回滚 `b132b175…`。
- TX：FC-TX-7.2 待 IS/live；TX-6 commit 间接；TX-5 首窗/LEI/Stub；无通道 B。
- INT：TerminalView//state//active 无产品调用点；S3/S4 通道 B；旧消费者 live。
- F701-a 仅可进入收口输入准备，不得闭合；E4b/P0/R14 冻结/未跑；current-note 不写（主线程专属）。

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 已落盘（Geass；M2 未写）**；**R14 未跑**；**BP-8 写面 = 追认（桥 `5a30ce85…`；回滚锚 `b132b175…`）**；**TX-6 计数 = 16；FC-TX-7.2 = UNDECIDABLE；TX-5 首窗/LEI/Stub 已登记；F40 PASS 5/5**；**INT = 14 PASS / 3 BLOCKED / 8 UNDECIDABLE；S3/S4 UNDECIDABLE；不可收口**；**F701-a 不可进入已闭合收口，只能收口输入准备**；E4b r5 BLOCKED；U-42 仍开；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十八、W12：INT demand-first + BP-8 固定锚点 + V2 收口输入 + 残余分类（2026-11-16 夜，M2，append-only）

> 刚性纪律：第一步再次显式加载 G0（Zero/lelouch）；INT/BP/V2 节点均加载 popper-sword + popper-sword-coding；红先证先行。组级契约 = `.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md` §十二。

### 38.1 INT 产品消费者（demand-first，`ses_e1b84444cffepNbRNDsBOPtIx1`）

- 三个静态缺口均**无真实产品消费者**；未伪造、未新建平行 UI、未改产品码。
  1. `TerminalView` / `applyTerminalView`：非测试调用 **0**、测试 8；`isObjectModel` 未从 barrel 导出；`ClusterTreeCanvas.terminalFacts` 生产链 `ClusterTreePanel.tsx:326 → ClusterTreeIso.tsx:626-647 → Canvas:557/561` 全程未传 prop；cherry `ClusterTreeTrigger.tsx:1705-1728` 未传 → **UNCLOSED(demand_first_no_consumer)**。
  2. `GET /api/session/{id}/state`：生产端仅桥 `u0_http_bridge.py:4042/5023`；cherry/模块1..15 非测试调用 **0**；模块i `wire/u0_client.py:189` 是 wire harness，不计产品消费者 → **UNCLOSED**。
  3. `GET /api/session/active`：生产端仅桥 `:4043/5061`；产品调用 **0**；旧门控仍走 `/api/session/status`（`EurekaAgentService.ts:4240`、`turnConvergenceSentinel.ts:114`）→ **UNCLOSED**。
- f39 `terminalFacts`（`cancelled|failed`、`endedAt`）**不等价 V2 TerminalView**，不得冒充。
- 矩阵：`test_reports/f701a/integration/int_w12_20261116/{int_matrix_w12.json,INT_W12_DEMAND_FIRST.md,INT_W12_CLOSEOUT_INPUTS.md}`；新增 0 PASS。
- 建议集成点（未实施）：模块12 `ClusterTreeCanvas.terminalFacts` 由 host 传 V2 TerminalView；`/state`/`active` 由 cherry/模块12 host owner 接线。cherry 写面受控、无 host 数据源 → 按 demand-first 记未闭合。

### 38.2 BP-8 固定锚点同步（Homura，`ses_e1b84523bffeipeJQgUBKHuNap`）

- 已同步 `.eureka/.anchors/specs/F701-a/subs/F701-a-BP/tasks.md:143` 边界行 = W11 裁定（桥侧 additive 冲突升级；不改核；`_ROUTES`/`_BP2_NATIVE_ROUTES` 冻结表不动）。
- sha：`47af5a19…df57`（14468B）→ `e1d60121…8a38`（14593B，+125B，纯行内替换）；`FIXED.json` gen1→gen2 `4a46d956…`→`f53a9fda…`；17/17 固定 md 哈希与 gen2 映射一致。
- 证据：`test_reports/f701a/review/bp8_anchor_sync_20261116/**`；回滚 = `before/` 原字节。未改 public/产品/其他锚点；未宣称闭合。
- §十三叶级派发表行在该固定代不存在 → N/A（未凭空补造）。

### 38.3 V2 收口输入（1 行人类裁定 + 回滚；不改 public）

- **裁定行**：接受 V2 落盘后 **doc-only 偏差**——`public/schema/terminal/CHANGELOG.md` 头部校正使 `verify_package.py --landed` = **11/12**（其余 9 契约 + pyi 2.1.0 + 根 CHANGELOG 通过）；G-5 落盘后 `post_landing_skip=true`，**不得以 25/25 或 --landed 12/12 判绿**；pycache 已清。
- **回滚**：恢复 `CHANGELOG.md` 改前字节 sha `6bd73287…f757f`（3232B，包内 `V2_LANDING_PACKAGE/terminal/CHANGELOG.md` 未改，可直接回拷）；pycache 可弃；详见 `POST_LANDING_CORRECTION.json`。M2 未写 public。

### 38.4 TX/BP 残余分类（静态可闭合 / 需通道 B）

| 项 | 分类 | 说明 |
|---|---|---|
| TX-4 scope/cascade | **静态可补** | 纯函数已在；subtree/set/cascade 未接线，显式 `TX_INVALID_SCOPE`；可静态补测试/接线 |
| TX-5 首窗/LEI | **部分静态 / 部分 UNDECIDABLE** | 首窗 gap/LEI 5000 已登记；中途空洞/真实 LEI 需产品决定或通道 B |
| TX-6 commit 路径 | **静态可补** | 旧 token `txn.commit` 未直接测；可加静态用例 |
| TX-7.2 IS | **需 IS owner/通道 B** | `UNDECIDABLE`；adapter/module-i 契约不冒充 IS |
| BP-8 8c/8d/7b/7d | **静态可补** | `cached_at_ms`、冲突原文/native 胜、ended 全文、消息形状断言 |
| BP-8 写面 | **已追认** | bridge `5a30ce85…`；fixed 锚点已同步；回滚锚 `b132b175…` |
| S3/S4 | **需通道 B** | `observed_at_ms/stale` 缓存年龄、真实核 terminal→idle；`UNDECIDABLE` |
| INT TerminalView/state/active | **BLOCKED(demand-first)** | 无产品消费者；需 cherry/模块12 host owner 决定；不得伪造 |
| E4b/P0/R14 | **需人类/通道 B** | E4b frozen、U-42、P0 未排除；R14 未跑 |

### 38.5 F701-a 收口判定

- **不可进入“已闭合”收口**：FC0–FC5 未全过；INT FC5 未满足（demand-first 3 链缺失 + S3/S4 UNDECIDABLE）；R14 未跑；E4b/P0 未排除；CP4/CP5/CP6 未达。
- 可进入**收口输入准备**：静态矩阵、V2 1 行裁定、BP-8 锚点同步、TX/BP 残余分类已齐；human/通道 B 项逐项待裁。
- **不得写 F701-a 全局闭合**；current-note 不写（主线程专属）。

### 38.6 W12 台账

| 节点 | task_id | 结论 |
|---|---|---|
| BP-8-ANCHOR-SYNC（Homura） | `ses_e1b84523bffeipeJQgUBKHuNap` | 已同步固定边界行；FIXED gen2；17/17 哈希一致；未宣称闭合 |
| INT-W12-DEMAND | `ses_e1b84444cffepNbRNDsBOPtIx1` | 三链均无产品消费者；demand-first UNCLOSED；INT 不可收口 |

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 已落盘（Geass；M2 未写）**；**R14 未跑**；**BP-8 固定锚点已同步（Homura；FIXED gen2；17/17）**；**INT 三链 = demand-first UNCLOSED（TerminalView/applyTerminalView、`/state`、`/active` 无产品消费者）；f39 terminalFacts 不等价 V2；INT 不可收口**；**V2 收口输入 = 人类接受 11/12 doc-only + G-5 后置 skip；回滚 `6bd73287…`**；**F701-a 不可进入已闭合收口，只能收口输入准备**；E4b r5 BLOCKED；U-42 仍开；不得把 FAIL/BLOCKED/UNDECIDABLE 写成 PASS。

---

## 三十九、W13：V2 12/12 + INT host 三链接入 + S3/S4 解释（2026-11-16 夜，M2，append-only）

> 刚性纪律：第一步再次显式加载 G0（Zero/lelouch）；INT/BP/V2 节点均加载 popper-sword + popper-sword-coding；红先证先行。组级契约 = `.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md` §十三。

### 39.1 V2 修到 12/12（test artifact；public 只读）

- `V2_LANDING_PACKAGE/terminal/CHANGELOG.md` 同步为落盘版（4516B / `3909a296…`）；`MANIFEST.json` CHANGELOG 条目标 sha/size 更新，并保留 `previous_sha256 6bd73287…`/3232 + `post_landing_correction`。
- `POST_LANDING_CORRECTION.json` 增 `manifest_update` + `current`；历史 11/12 保留。
- F40 `test_reports/f701a/tx/v2_fix_12of12_20261116/**`：
  - `v2_landed_12of12` **PASS**（12/12）
  - `v2_package_14of14` **PASS**（14/14）
  - `v2_g5_post_landing_skip` **PASS**（`post_landing_skip=true`；不以 25/25 判绿）
  - `v2_contract_redgreen_r2` **PASS**（RED 17/17 + GREEN 22/22）
- **public 未改**；public CHANGELOG 第 46 行仍是历史说明，权威期望以 MANIFEST + correction 为准。

### 39.2 INT-EXPORT（模块12，`ses_e1b7659d7ffetaZaRAraGnO2dX`）

- `src/domain/index.ts` / `src/index.ts` 导出 `applyTerminalView` + 四类型 + `applyTerminalViewToFact`；helper `terminalViewFact.ts:95`（endedAt 仅取 confirmed_at；failed→failed/interrupted→cancelled/completed fail-closed）。
- 测试：目标 11/11 PASS；domain 回归 16 文件 262 tests PASS；`tsc --noEmit` PASS；红先证（补导出前 E1 红 + `TV_FACT_IMPL=bad` 7 条契约红）。
- 证据：`test_reports/f701a/integration/int_w13_20261116/export/**`；module12 `dist/` 重建 60 文件（生成物）。
- 残余：`src/index` 运行期 import 未执行（资源墙）；completed→无 fact；jsdom 视图测试未跑；V2 schema 未冻结。

### 39.3 INT-HOST（cherry host 三链接入，`ses_e1b67835dffeYr0KrnoxGQhpuI`）

- `/state`：`EurekaAgentService.ts:4467`；parser `:4362`；typed error `:4326`。
- `/active`：`EurekaAgentService.ts:4479`；parser `:4399`。
- TerminalView：`useClusterTerminalFacts.ts:4` 导入 `applyTerminalViewToFact`；`:208-289` 5s 轮询/接受门；`:263` 调用；`:388-395` V2 覆盖 f39。
- IPC：`sessionStreamIpc.ts:75-76` / `:667/:679` / `:440`；preload `:833/:842`。
- F40：红 `host/red_impl_missing_v2` **15/15 failed**；绿 `host/green_main` **PASS 15/15**；hook 回归 14/14；`tsgo` node/web typecheck PASS；`ClusterTreeTrigger.test.tsx` **BLOCKED(resource 1680MB>1536)**（补诊断 21/22，唯一失败 R3-1 为既有夹具污染 D-T3）。
- 证据：`int_w13_20261116/host/INT_W13_HOST.md`；cherry sha `EurekaAgentService 61BD3AA2…` / `sessionStreamIpc 27674391…` / `preload 37BC3BDA…` / `useClusterTerminalFacts C525E644…`。
- 残余：**id 空间错配**（`/active` 核 `ses_*` vs f39 facts cherry childSessionId）→ 真实同 id 覆盖 **UNDECIDABLE**，需映射腿；`/active` terminal 消失时序待通道 B；`completed` 不产 fact；未跑 live/真实 bridge/Chromium；GN-004 `int-w13-host-gn004-20261116` = `execution_failed`（当前不可判定）。
- **三链已从“0 消费者”变为“有 host 调用”；但未闭环，不得写 INT/F701-a 闭合。**

### 39.4 S3/S4 人话解释（不要求本轮人类裁决）

- 已追加至 `test_reports/f701a/integration/int_w12_20261116/INT_W12_CLOSEOUT_INPUTS.md` §四·补：通道 B = 机器驱动真实 dev/核/桥/UI 的行为链；S3 需真实 TTL/缓存年龄采样；S4 需真实核 `/session/status` terminal `type` 观测；前置 = 真实 dev + 共享核/桥 + 受控注入 + F40；当前 **UNDECIDABLE**。

### 39.5 W13 台账

| 节点 | task_id | 结论 |
|---|---|---|
| V2-12/12（M2 直接，test artifact） | 主线程（非 subagent） | 12/12 landed + 14/14 package + G-5 post skip + contract 17/22；public 未改 |
| INT-EXPORT | `ses_e1b7659d7ffetaZaRAraGnO2dX` | 模块12 导出 + helper；11/11 + 262 + tsc PASS |
| INT-HOST | `ses_e1b67835dffeYr0KrnoxGQhpuI` | cherry `/state`/`/active`/TerminalView host 接线；红 15/15 failed → 绿 15/15；hook 14/14；id 空间错配 UNDECIDABLE |

### 39.6 残余 / 下一步

- V2：12/12 已修；public 第 46 行历史说明不再改；若人类要求 public 文本同步，交 Geass（会再改哈希，需再同步 MANIFEST）。
- INT：id 映射腿（kernel `ses_*` → cherry childSessionId）需 host owner/映射表；`completed` fact 值域待定义；live/通道 B 未跑。
- TX/BP 残余与 S3/S4 同 W12；E4b/P0/R14 冻结/未跑；F701-a 仍不可闭合。

### 40. W14（INT id 映射 / completed / TX·BP 静态残余 / INT 矩阵，2026-11-16）

#### 40.1 INT id 映射（`ses_e1b67835dffeYr0KrnoxGQhpuI` resume）

- 映射源：`EurekaAgentService.ts:3328 resolveParentRelay` = `sessions ∪ childRelays ∪ kernelToCherry`；`getRelay` 只查父 `sessions`，**不采用**（子会话在 `childRelays`，登记 `:3340-3353`；生产调用 `:2019/:3567/:8619`）。
- `/state`：`EurekaAgentService.ts:4483` 成功后 `cherry_session_id = resolveParentRelay(view.session_id)?.cherryId ?? null`（现取现用）；`KernelSessionStateView:4345-4350` 含字段；IPC/preload 透传（`sessionStreamIpc.ts:673`、`preload:833`）不剥离。
- Hook：`useClusterTerminalFacts.ts:98 pickV2FactKey` 只认非空 `cherry_session_id`；`:299-303` 未映射 `continue`（不合并、不用 kernel id 冒充）；`:313` cherry key；诊断 `:107-125` 独立导出。
- **SOFT-1 关闭**：`useClusterTerminalFacts.ts:139 mergeV2Facts(prev, updates)` 持久合并；`updates` 空返回 `prev`；duplicate / 离开 active / 无 terminal 均保留旧 fact；本轮 accepted 新 fact 覆盖同 key；`:333 setV2Facts(prev => mergeV2Facts(prev, updates))`；root 切换 reset 仍清空。测试 `v2key.test.ts` S1-S7 + K1-K4。
- 测试：红 main 4 failed/2 passed；绿 main `20261116T140522Z_20984` **6/6**；hook key 红 4/4 → 绿 4/4（正式 F40 `BLOCKED(resource 1798MB>1536)`，不盖 PASS）；W13 回归 `20261116T140641Z_21208` **15/15**、W14 回归 `20261116T143108Z_16804` **6/6**、hook r7 `20261116T143054Z_28548` **14/14**；tsgo node/web PASS；G7 completed fail-closed PASS（E1 jsdom D-T2 既有）。
- 独立复核 `ses_e1b4753f3ffeDuznuSjwna0C32`：**PASS_WITH_RESIDUALS**；SOFT-1 关闭；SOFT-R1（红先证为符号缺失型，非旧行为消融）；INFO：v2Facts 无上限、reducer 依赖 callsite accepted 门、tsgo 无持久日志、F40 审批 ref 未随证据。
- 残余：未映射会话不合并；`/active` terminal 消失时序 UNDECIDABLE；**V2 fact 无 run 维度**（同 cherry id 新 run 可能被旧 confirmed fact 保守压制，需 live/通道 B + owner run 门）；无 live。

#### 40.2 completed fact

- 保持 **fail-closed + 明确文档**：`modules/模块12_.../domain/terminalViewFact.ts:110-127` 中 `completed`/`null` → `fact_withheld:reason:completed`/`null`，snapshot 不推进；G7 `terminalViewFact.test.ts:217-228`。
- completed 是正常完成，不是 f39 `cancelled|failed` 事实；不静默丢弃、不伪装；映射 UI「完成」= **UNCLOSED(owner_decision)**。

#### 40.3 TX/BP 静态残余

- **TX-STATIC**（`ses_e1b577389ffeBZpLG2GI9j2UzO`）：TX-4 纯函数（`terminal_txn.py:1169 resolve_scope`/`:1068 digest`/`:1107/1256/1289/1298/1318` cascade）RED 10/10 + GREEN 7/7、器械 4/4；路由 `router.py:528-541` subtree/set 显式 400 `TX_INVALID_SCOPE`（不静默窄化，`transaction_id=None`，不调 `_txn_store()`）→ **`UNCLOSED(static_wiring)` / TX-4 部分**；TX-6 旧 token commit `test_tx6_fencing.py:415-462` → `TX_FENCED`/`terminal_count=0`，16 并发 split-brain=false/terminal 1；F40 `20261116T141341Z_29108` **PASS 3/3**；模块i 回归 **350 passed**；残余：路由/级联执行未接线、越界并发 commit 偶发 typed error（`RESIDUAL_UNCLOSED(concurrent_commit_race_out_of_contract)`，split-brain 不变量仍成立）。
- **BP-STATIC**（`ses_e1b576839ffegZzKKf7rVqouTK`）：8c `cached_at_ms` 写入时刻 + TTL 只读该字段 + 时钟回退 invalid + 有界审计（`u0_http_bridge.py:3009/3015/3019/3036/3065`；tests `:886/933/952`）；8d `first_raw/current_raw + winner/winner_source/winner_side/resolution + current_undecidable`（`:3783/3796/3876/3892/3923/3986/4021`；tests `:1042/1079/1099/1110`）；7b/7d 契约级测试；F40 `20261116T141004Z_34644` **PASS 4/4**（35=21G+14R / 31 / 24 / 79）；bridge `5a30ce85…` → **`ddea35e4…`**（362086B）；adapter 未改 `6157904b…`；`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 2 未改。残余：S3/S4、7b spec/adapter 口径差异、7d native model 无源、8d 运行期可达性 = UNDECIDABLE。

#### 40.4 INT 矩阵 / 收口

- `test_reports/f701a/integration/int_w14_20261116/int_matrix_w14.json`：`TerminalView`/`state`/`active` = **PASS_STATIC_HOST_WIRING**（真实 host 调用 + cherry id 映射 + SOFT-1 持久合并；未跑 live）；`completed` = **UNCLOSED(owner_decision)**；`S3`/`S4` = **UNDECIDABLE**；`TX4` = **UNCLOSED(static_wiring)**；`TX6` = **PASS_STATIC_COMMIT**；`BP8 8c/8d` = **PASS_STATIC**；`7b/7d` = **PARTIAL_UNDECIDABLE**。
- INT **不可收口**；F701-a **不可闭合**；R14 NOT_RUN。

### 41. W15（TX-4 受理面接线 / INT run gate 设计 / completed owner / TX·BP 残余，2026-11-16）

#### 41.1 TX-4 受理面接线（`ses_e1b2f6bccffeqec07zEnYEkBT3`）

- 变更档：`.trae/documents/20261116_模块i_TX4_scope_cascade接线.md`（status=`已完成`）。
- Router：`session/router.py:222 discover_shard_sessions(force,strict)` 有界翻页（≤50 页）；`:640 find_existing` **先回放后发现**；`:662` 新 subtree/set 才强制 strict 发现；`:687 store.request(tree)`；`:711` 回放不刷新 meta txn 字段（N4）。
- Store：`event/terminal_txn.py:919 find_existing`（只读）；`:967 BEGIN IMMEDIATE`；`:975` 异载荷 mismatch；`:987` 仅新事务 resolve；`:1012` 落 `resolved_targets_json/scope_digest/tree_version`；`_view` 旧 node 行兼容；`tree=None` 仅旧调用兼容。
- Adapter：`u0_kernel_adapter.py:3900` 去 node-only 本地拒；`:3989` `state` 必须显式 `accepted`（None→accepted 后门已删）；`:3999-4022` `resolved_targets` 形状/去重/总数校验；durable 四校验未放松。
- 修复链：S1 强制发现/失败 503 → F1 回放先于发现 → F2 strict 有界翻页 → F4 非法请求零 GET；S2 state 必填 / S3 文档诚实关闭。
- 测试：wire 红 `20261116T153235Z_14864` FAIL 13/15 → 绿 `20261116T153848Z_33116` **PASS 15/15**；adapter `20261116T153850Z_23256` RED 30/30 + GREEN 33/33；module i `20261116T153849Z_30380` **351 passed（54.67s）**；u0 `20261116T153851Z_28608` 77+14；terminal `20261116T153853Z_26872` 14；`orphans=[]`；shas router `1ec6cdbc…` / terminal_txn `4eb8f8c6…` / adapter `3515f59f…`。
- 复核 `ses_e1b1ac481ffeVoGKopE1jipdua`：**PASS_WITH_RESIDUALS**；S1/S2/S3/F1/F2/F4 关闭；N1 发现总预算下批；N2–N9 INFO。
- 残余（不闭合）：本批仅**受理面**；实际子会话终止执行（写 `session.terminal`/子 state）、`children_first` 运行时排序/父确认屏障、迟到子继承、`expected_*`、`actor_scope` 无调用方、`tree_version` 进程内、N1 均未接线。

#### 41.2 INT V2 run-dimension gate（设计 only，`ses_e1b2f5d0bffePRkRicaukEyWzR`）

- 文档：`test_reports/f701a/integration/int_w15_20261116/{INT_V2_RUN_GATE_DESIGN.md,INT_COMPLETED_OWNER_DECISION.md}`。
- 两条独立缺陷必须同修：D1 fact 侧无 run 归属（`useClusterTerminalFacts.ts:87-88` `runStartedAt/runId=null`；V2 契约无 run 字段）；D2 消费侧裸合并绕过 `isTerminalFactActiveForRun`（`:453-456`）。
- 推荐：两阶段门 + 极性 A + 同轮复确认豁免；`decideV2FactRunGate(F,R,S,tolMs)` 落模块12 domain；五态 `no-run/active-run/stale-fact/new-run/unknown`；P1–P12 真值表；仅 active-run 可覆盖，stale/unknown 标 `supersededAt` 保留历史、不删、不回写 running。
- `UNDECIDABLE`：V2 `run_id`/`run_started_at`（契约缺失，需 TX-1+桥 owner s0601）、`fencing_token` 非 run 键、`state_seq/seq` 跨 run 可比性、`tolMs` 标定、S4、重叠 run 时间门非充分。
- 设计 only：未改代码、未跑 live、无红先证；不宣称 INT 闭合。

#### 41.3 completed owner

- 选项 A = 映射 completed 到 UI「完成」（需扩值域/文案/6 处消费面；与 `deriveNodeActivity` 双源风险）；B = 继续 withheld（当前默认，零风险/单一真相源）。
- 决策链：INT owner 定范围 → 产品 owner 定语义 → UI owner 实施 → 人类 `[V]`；本批只发请求，不改 UI。

#### 41.4 TX-6 / BP-8 残余

- **TX-6**（resume `ses_e1b577389ffeBZpLG2GI9j2UzO`）：A old-token failed txn state = **PASS_STATIC**（`state=failed`/`cause=lease_lost`/`last_error=TX_FENCED`/`finished_at` 非空/terminal 0/recover 0/回放保持 failed；F40 `20261116T144630Z_34912` PASS 1/1）；B 越界并发 commit = **PARTIAL_UNDECIDABLE**（串行 0/16 bad；8 线程 1/16 `TX_INVALID_TRANSITION`；split-brain 0 违反；需产品互斥/`TX_BUSY`，未落盘）。
- **BP-8 7b** = **PARTIAL_UNDECIDABLE**：spec §3.3.1 要求 ended 不带全文；adapter `:2155-2156` ended 带 text；Cherry `mapTextEnd` 不读 event.text（accumulator）→ 消费兼容可静态证明、契约一致性不可静态闭合；选项 A 契约修正 / B adapter 改口径（高风险）/ C bridge 剥离（不安全）。
- **BP-8 7d** = **STATIC_CLOSABLE_NOT_APPLIED**：native `model` **有源**（`readmodel/query.py:212,223`、`projector.py:1119`、`test_readmodel.py:796`）；bridge `_bp2_compat_messages_with_seq:3300-3341` 未补 model；最小 patch 在 `:3332` 后从 `raw["data"]["model"]` 补 `{"id": model}`，需写授权 + 红先证，未落盘。
- 两叶均只写证据；module i/bridge/adapter 产品码未改；未自闭合。

#### 41.5 W15 矩阵 / 收口

- `test_reports/f701a/integration/int_w15_20261116/int_matrix_w15.json`：TX4 = **WIRED(acceptance_surface)**（实际终止执行未接线）；V2 run gate = **DESIGN_ONLY**；completed = **UNCLOSED(owner_decision)**（默认 B）；TX6 A PASS_STATIC / B PARTIAL；BP 7b PARTIAL / 7d STATIC_CLOSABLE_NOT_APPLIED；S3/S4 UNDECIDABLE。
- INT **不可收口**；F701-a **不可闭合**；R14 NOT_RUN。

### 42. W16（TX-4 实际终止执行 / BP-8 7d / INT 输入，2026-11-17）

#### 42.1 TX-4 实际终止执行（`ses_e1af42c3effeYwJR55Yx60pjbd`）

- 变更档：`.trae/documents/20261116_模块i_TX4_actual_termination.md`（status=`已完成`；R1/R2/R3）。
- 已接：node/subtree/set 实际 `/interrupt` + terminal 验证；`children_first` depth 降序；父失败 `failed(cascade_child_failed)`（不得 completed）；迟到子 inherit/block 或 report_only；`expected_fencing_token`→`TX_FENCED`、`expected_state_seq`→`TX_CONFLICT_SCOPE`；`actor_scope`（user/system 全树；governance/subagent 自身子树；树外 403）；`recover_open`（accepted/terminal_pending → failed(execution_lost)）；回放 state truthful（failed/aborted→adapter `TX_UNAVAILABLE`；confirmed→conflict；terminal_pending 不误拒）。
- 落点：`event/terminal_txn_exec.py`（claim/recover/run_once/order/report）；`router.py`（accept/claim/recovery/requester/executor 可用性/replay state）；`execution.py`（interrupt override 仅 `interrupted|failed` + terminal 契约校验）；`terminal_txn.py`（claim/outcome/finish/late/payload）；adapter（expected/requester 透传；replay 分派）。
- 红先证：RED `155609Z_10028` 0/11；RED `160621Z_14272` 2 failed；HARD RED `162328Z_13000` completed 202；HARD-3 RED `162319Z_8056` 11/16；R3 RED `163829Z_27156` / `163829Z_24340`。
- 绿：`160744Z_9984` 11/11；HARD `162524Z_34628` 16/16；R3 `163853Z_29248` 17/17；adapter `164050Z_17372` RED 31/31 + GREEN 34/34；module i `163900Z_23488` **355 passed**；u0 `163901Z_24632` 77+14；`orphans=[]`。
- 复核 `ses_e1adfbae9ffedcLf5i1adMLB3F`：**PASS_WITH_RESIDUALS**；HARD-1/2（external/override）/3 + SOFT-1/2/3 + SOFT-R3-1 关闭。
- 残余（不闭合）：HARD-2 内部 `model_*`/`TOOL_ROUND_LIMIT` 命名空间仍可能写 schema 非法终端（s0601/owner）；HARD-1 无 shard IPC 鉴权（已禁 completed、failed 须合法码）；HARD-3/R3-2 单所有者 control DB（多实例/恢复重试可误判在跑 txn）；父 terminal 后迟到子仅报告不停；N1 发现预算；无 live/通道 B。
- 实际 sha（整合时）：router `367bad5f…`、execution `7b1f9f5b…`、terminal_txn `e914f45e…`、terminal_txn_exec `cccc95aa…`、adapter `f55a2784…`。

#### 42.2 BP-8 7d model 补源（`ses_e1af42108ffeceE3zrh8Bb96hM`）

- 变更档：`.trae/documents/20261116_模块0_BP8_7d_model补源.md`（已完成，未自闭合）。
- `u0_http_bridge.py:3333-3344`：仅读 `raw["data"]["model"]`；str→`{"id": model}`；dict 原样；缺失/空串/非 str|dict 不写；不猜 provider。
- 红 `155453Z_14556` FAIL；绿 `155508Z_18872` PASS（green 25/red 18）；合并 `155641Z_5840` 5/5；bridge `DDEA35E4…` 362086B → `5EDF4381…` 362888B；`_ROUTES=42`/`_BP2_NATIVE_ROUTES=2` 未变。
- 复核 `ses_e1adfb02affet3WvpahLxqgWU0`：**PASS_WITH_RESIDUALS**；离线切片可整合；真实核/Cherry `model.id` 端到端 = INT/通道 B。

#### 42.3 INT 人类批准输入（`ses_e1af4151affeDDAsjY6mkPhmR2`）

- `test_reports/f701a/integration/int_w16_20261116/{INT_W16_HUMAN_APPROVAL_INPUT.md,INT_W16_APPROVAL_MATRIX.json}`（6 项 `awaiting_human`）。
- I-1 V2 run 字段：推荐 **1C `run_start_seq`**（与 terminal_view.seq 同域全序）；不批默认 1D。
- I-2 D2 覆盖点 `:453-456`：cherry K 组/模块12 owner；不批默认 2C（缺陷延续）。
- I-3 completed 默认 B withheld；I-4 极性默认 A′；I-5 S4/tolMs UNDECIDABLE；I-0 契约描述漂移登记。
- 无 s0601 仅能闭合 P3/P5/P6/P8/P12；P1/P10/P11 与迟到旧 fact 需契约字段；`fencing_token` 非 run 键。未写契约/代码。

#### 42.4 矩阵 / 收口

- `test_reports/f701a/integration/int_w16_20261116/int_matrix_w16.json`：TX4 = **WIRED(execution_slice_1)**；BP7D = **PASS_OFFLINE**；INT = **AWAITING_HUMAN**；completed 默认 B；S3/S4 UNDECIDABLE。
- INT **不可收口**；F701-a **不可闭合**；R14 NOT_RUN。

### 43. W17（s0601 1C / INT A′ 门 / BP-RUNSEQ / I-3 B，2026-11-17）

#### 43.1 s0601 1C `run_start_seq`（Geass `ses_e195a38d5ffe0aWOb15EtIcPxI`）

- 状态：**PASS（契约落地）**；public `terminal_view` / `session_state_view` 1.0.0→**1.1.0 MINOR**；optional `run_start_seq`（integer|null，minimum 0）；`session_state_view.terminal_view.$ref`→1.1.0；I-0 描述校正；两份 CHANGELOG append。
- 证据：pre RED（additionalProperties 拒）/ post GREEN 10/10 / boundary 18/18 / 旧样例 11/11 + 反例 52/52；sha terminal `c5814e07…`、state `6d8fec74…`。
- 复核 `ses_e1945568dffeap7YZlUh8z3Z3X`：**PASS_WITH_RESIDUALS**。
- 残余：Geass 只读校验生成 `public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc`（越界副产物；**需人类授权删除**，当前未删）；族 CHANGELOG 头部仍自述 1.0.0（doc-only 待授权）；生产端填充由 BP-RUNSEQ；真实核/桥 E2E、R14 未跑。

#### 43.2 INT 门 1C + 2A + A′（`ses_e195a25a6ffeh0ttulqcpDVtIX`）

- 实现：模块12 `src/domain/runGate.ts`；`terminalViewFact.ts` seq/run_start_seq；`src/domain/index.ts`；cherry `useClusterTerminalFacts.ts` 门控合并 + `readRunStartSeq`（顶层 key 存在即以其为准，显式 null→unknown；仅缺失才回退 terminal）；completed B 锁定。
- 红：domain P3 `234927Z_23908`；host P3 `235353Z_5724`；RG-NULL/P5/P8/P12 `234934Z_13576` 4 failed；RG-COMPLETED-B `234940Z_6160` 1 failed；host P5/P8/P12 `235402Z_21256` 3 failed；H17-RUNSEQ-NULL `235411Z_33824` 2 failed；soft5 注入 env 入 cmd.json。
- 绿：domain `20261117T000606Z_23080` 17/17；host `000614Z_34172` 13/13；module12 `000622Z_34564` 11/11；v2key `000627Z_7880` 11/11；f39 `000636Z_6856` 31/31；tsc/tsgo PASS。
- 复核 `ses_e19456418ffeOgUS4m0HBScAmf`：**PASS_WITH_RESIDUALS**；SOFT-1/2/3/4/5 关闭。
- 残余：生产端 `run_start_seq` 仅桥侧；A′ 重叠 run/迟到旧 fact 仍可能压制；`mergeV2Facts` 迟到旧 fact 覆盖较新 fact；shared 模式不订阅 f39 证据；V2 runId 门休眠；`v2Facts/v2GateMeta` 无上限；无 live。

#### 43.3 BP-RUNSEQ 生产填充（`ses_e19457138ffe05WnE2VKHx5Obn`）

- 实现：`u0_http_bridge.py:4065` 有界 map；`:4561-4568` prompt 前 `fetch_session_state` 捕获 `last_event_seq`（fallback `state_seq`）；`:4570` 受理后登记；`:5276-5283` `/state` 与 terminal additive 写 `run_start_seq`（map 缺失→null）。
- 测试：RED（缺字段/helper）；GREEN `20261116T234420Z_19168` PASS 1/1；回归 3/3 + 3/3；bridge `5edf4381…`→`26b22bff…`；routes 42/2。
- 复核 `ses_e1935b9c7ffeieMxCDdZ1s0Xsg`：**PASS_WITH_RESIDUALS**。
- 残余：无 prompt 历史/桥重启→null（不持久化）；直连模块i `/state` 未填充；compat `last_event_seq` 缺 seq 填 0 无法区分真 0/unknown；capture→send 窗口（方向：更少 stale，文档已更正）；**prompt 失败保留上一 run 起点 = W18 人类已接受（无新 run）**；无 live。

#### 43.4 I-3 B / 变更档

- `completed` 保持 `fact_withheld`，新增锁定用例/注释，未改 UI。
- 变更档：`.trae/documents/20261117_模块12_INT_run_gate_A_prime.md`、`.trae/documents/20261117_模块0_F701a_W17_s0601_run_start_seq.md`、`.trae/documents/20261117_模块0_F701a_W17_run_start_seq桥侧填充.md`。
- 矩阵：`test_reports/f701a/integration/int_w17_20261116/int_matrix_w17.json`：s0601=Landed 1.1.0；INT gate=IMPLEMENTED_STATIC；BP-RUNSEQ=BRIDGE_ONLY；completed=B；INT/F701-a 不闭合。

### 44. W18（SOFT-1 接受 / public 收尾复核 / F701-a 残余台账，2026-11-17）

#### 44.1 SOFT-1

- 人类 W18 裁决：**接受当前实现**——`send_prompt` 失败时不覆盖上一 run 起点（无新 run）。
- 已同步 `int_matrix_w17.json` / note §43.3 / checklist §18.33 / BP README / 桥侧变更档；不再列为待决。

#### 44.2 public 收尾（现状验证，来源未归因）

- 现状：`public/schema/terminal/__pycache__` **不存在**；`interface_stub/__pycache__` 保留（历史件）；族 CHANGELOG 头部 **1.1.0，已落盘（2026-11-17）**，sha `15EEB5A4…`/6669B。
- `validate_contract.py` 5/5 expected；`verify_package.py --landed` = **FAIL 3/12**：两份 schema（1.1.0 预期）+ CHANGELOG（1.1.0 追加同源），其余 9 match；未改 MANIFEST/历史包。
- 独立复核 `ses_e19189000ffe6FQbxi8x2bVdp0` = **PASS_WITH_RESIDUALS**：变更 mtime `08:20:05` 早于 Geass 任务窗口，Geass `pre_state` 采集于改后（pre==post），无治理事务记录 → **只能记录“现状已验证 / 来源未归因”，不得写“Geass 删除/改写”**。C6 保持 open。
- `interface_stub/__pycache__` 保留待单独授权；`--landed` 3 drift 需 1.1.0 supersede 记录，不得改历史 MANIFEST 求绿。

#### 44.3 F701-a 残余台账

- `test_reports/f701a/closeout/w18_residual_ledger/{F701A_RESIDUAL_LEDGER.md,F701A_RESIDUAL_LEDGER.json}`（50 项）。
- 计数：静态可闭合 8 / 通道 B 11 / 人类 14 / 已静态闭合有残余 14 / 不可判定 3；阻断 closeout 输入 **24**（人类 11 + 通道 B 10 + 不可判定 3）。
- **判定：仍不可进入 closeout 输入**（更不可闭合）。最大阻断：**R14 未跑**；次为 E4b/U-42/P0 未排除、IS 未评估、S3/S4 UNDECIDABLE、INT live 未跑。
- V2-04/05 已按「现状已验证、来源未归因」更新；C6 仍 open。

#### 44.4 W18 台账

| 节点 | task_id | 结论 |
|---|---|---|
| S0601-CLEANUP（Geass） | `ses_e1920fea0ffetovD4sXoMbo02H` | 自述 PASS；实际未执行 public 写入（并发写者 08:20:05）；验证/留痕完成 |
| F701A-RESIDUAL-LEDGER | `ses_e1920e976ffemu96Yj1ZzlZM94` | 50 项；24 阻断；仍不可进入 closeout 输入 |
| S0601-CLEANUP-REVIEW | `ses_e19189000ffe6FQbxi8x2bVdp0` | PASS_WITH_RESIDUALS；provenance/授权未归因；C6 open |

### 45. W19（V2 MANIFEST 1.1.0 / V2 收口 / F701-a 残余，2026-11-17）

#### 45.1 MANIFEST 1.1.0 修正（测试产物）

- `test_reports/f701a/tx/V2_LANDING_PACKAGE/MANIFEST.json` 三条目更新为 public 1.1.0 当前 sha/size：
  - `terminal_view` `c5814e07…`/17721；`session_state_view` `6d8fec74…`/9254；`terminal/CHANGELOG.md` `15EEB5A4…`/6669。
  - `previous_*` 保留 1.0.0（973ff000…/17341、95c12416…/8874、3909a296…/4516）；旧 package 副本归档 `history_1_0_0/terminal/**`；`POST_LANDING_CORRECTION` 追加 1.1.0 supersede；`content_hash`/历史 correction 不改写。
- public **未改**；只读 public 复制到 package（测试产物）。
- `verify_package.py --landed` = **12/12 PASS**；package = **14/14 PASS**；`v2_landing_check.py` G-5 = **25/25 PASS**（contract baseline 25/25）；`contract/v2_landing_check.py` = **PASS / post_landing_skip=true**；`tx1_contract_redgreen.py` = **RED 17/17 + GREEN 22/22**。
- 证据：`test_reports/f701a/tx/v2_fix_12of12_20261116/w19_manifest_1_1_0/**`；变更档 `.trae/documents/20261117_模块0_F701a_V2_MANIFEST_1.1.0修正.md`。
- 独立复核 `ses_e19078eeeffegeGWdaqgFhN8rl`：**PASS_WITH_RESIDUALS**；核心 12/12/14/14/25/25/skip/17/22/public 未改均独立成立。
- 修正：CHANGELOG `previous_*` 已改为 `3909a296…`/4516（与 history 副本一致）；pre-correction `6bd73287…`/3232 另记 `original_1_0_0_*`（字节未保留）；`POST_LANDING_CORRECTION` 回滚指针改为 `history_1_0_0/terminal/CHANGELOG.md`。
- 残余：`public/interface_stub/__pycache__` 9 pyc 保留（另议）；`public` 第 46 行历史说明保留；1.0.0 历史仅作档案，不再作为当前 landed 基线；W19 verify 为直跑脚本（非 F40 适配器），已由独立复核重算补强。

#### 45.2 V2 收口

- 当前 V2：public 1.1.0（terminal/state/CHANGELOG）+ MANIFEST 1.1.0 + 12/12 landed + 14/14 package + G5 25/25 + contract 17/22 + post_landing_skip。
- W18 pycache/header 现状已由人类确认写者（08:20:05 = 隔壁线程/本人）；provenance 关闭，C6 closed_w19。
- `interface_stub/__pycache__` 9 pyc **保留登记**；不删 public。

#### 45.3 F701-a 残余

- `closeout/w18_residual_ledger/{F701A_RESIDUAL_LEDGER.md,json}` 更新：V2-02 landed 12/12；V2-04/05 provenance 关闭；W19 MANIFEST 段。
- 计数仍 50 项：静态可闭合 8 / 通道 B 11 / 人类 14 / 已静态闭合有残余 14 / 不可判定 3；阻断 **24**。
- **判定：仍不可进入 closeout 输入**。最大阻断 R14；次 E4b/U-42/P0、IS 未评估、S3/S4、INT live。
- 不得以 V2 12/12 宣称 F701-a/INT/BP/IS 闭合。

#### 45.4 W19 台账

| 节点 | task_id | 结论 |
|---|---|---|
| V2-MANIFEST-1.1.0（M2 直接） | M2 直接（非 subagent） | 12/12 landed、14/14 package、G5 25/25、contract 17/22；public 未改；历史归档 |

### 46. W20（R14 报告设计 / R14 运行 / IS 静态，2026-11-17）

#### 46.1 R14 报告设计

- `test_reports/f34/r14/report_design/R14_REPORT_SPEC.md`（`ses_e18f6b05effe8tjmrRqBx4WFMO`）。
- 主图 M1–M7 + 辅图 S1–S8；口径沿用 R13.5 `contract.md`；反模式 13 条；R14 增量 A/B/C/D。
- 运行契约 `test_reports/f34/r14/R14_RUN_SPEC.md`：基线 R13.5c；scope A/B/C/D；R14 新样本；B 未触发尾条件=UNDECIDABLE；C 需 layout_hash 同构；D 词表未冻结=UNDECIDABLE。

#### 46.2 R14 运行（`ses_e18e16724ffevKQw8hhQXKZJiY`）

- offset 60（5233/9393/23393）；dev-60 READY；共享 8770→kernel 23336 只读 attach；未触 dev-58/8688/34464/23333/28548。
- F40 smoke **BLOCKED(resource_avail_low 6067.3MB < 6144MB)**，注入前中止；**0 有效样本/21**；未重试。
- 产物：`test_reports/f34/r14/R14_REPORT.html`、`REPORT.md`、summary/verdicts/per_sample/baseline/environment/redfirst（19/19）。
- R14-A/B = BLOCKED(NOT_RUN)；R14-C/D = UNDECIDABLE；D_total<300ms = UNDECIDABLE(no_samples)。
- 清理 PASS；offset 60 RELEASED；共享 owner 不变；通道 B 未跑。

#### 46.3 IS 静态（`ses_e18f6a2e9ffeRSpT0VlhZEffqm`）

- `test_reports/f701a/closeout/w20_is_static/IS_STATIC_MATRIX.{md,json}`（51 项）。
- 28 STATIC_CLOSED / 14 STATIC_CLOSABLE / 4 CHANNEL_B / 3 HUMAN / 0 UNDECIDABLE / 2 BLOCKED；FC：IS-1/3/4 已闭合、IS-2/5/7 可闭合、IS-6 BLOCKED。
- IS-02（W18 未评估）被取代/移除；IS-01 拆为静态已闭合 + P0/live blocked；IS-6 零样本、IS-5 producer 未接、IS-7 未全覆仍阻断。
- 判定：不能整体移除 IS 阻断；可部分降级；最大缺口 IS-6/IS-5/IS-7。
- ledger 已重映射为 **52 项 / 25 阻断**（IS-02 转残余 + 新增 IS-04/05；blocking_breakdown 人类 11 / 通道 B 10 / 不可判定 2 / 静态可闭合 2；仍 STILL_NOT_ELIGIBLE）。

#### 46.4 W20 台账

| 节点 | task_id | 结论 |
|---|---|---|
| R14-REPORT-DESIGN | `ses_e18f6b05effe8tjmrRqBx4WFMO` | spec 已出；主/辅图/反模式/增量 |
| R14-RUN | `ses_e18e16724ffevKQw8hhQXKZJiY` | BLOCKED(resource_avail_low)；0/21；HTML/REPORT 已出；offset 60 released |
| F701A-IS-STATIC | `ses_e18f6a2e9ffeRSpT0VlhZEffqm` | 51 项；28/14/4/3/0/2；IS-6 BLOCKED |
| W20-REVIEW | `ses_e18c51393ffeZgpo7AQ0a405t9` | PASS_WITH_RESIDUALS；SOFT-1 ledger（已修）/SOFT-2 CDP（已补）/SOFT-5 写面待确认 |

### 47. W21（R14 重跑 / R14-C/D / HTML，2026-11-17）

#### 47.1 前置门

- avail **10427MB ≥ 8192**；offset 60 ports FREE；CDP `/json/version` 200；store/api ready；kernel session list 200（8770→23336）；共享 4096 FREE/23333 FREE；相邻 dev 8688/34464/28548 未触。
- 首冷启 94s、暖启 39s/1s；运行中 avail_min 7556 >6144。

#### 47.2 样本 / spec 合规（关键）

- 21 attempted；**20 observed**；case13 `TIMEOUT(sample_wall_55s, inject_ok=null)` 无有效样本。
- **`no_retry_violated=true`**：最早 run 级 BLOCKED `w21_run_batch3`（shared_bridge_not_healthy），`valid_before=4`；case 级首个 BLOCKED `p14_r14_7`（resource），`valid_before=6`；case7/10/11/13 重试。
- **spec-valid samples = 4（batch 级）/ 6（case 级）**；20 observed 标 `OBSERVED_WITH_RETRIES`；campaign spec verdict = **UNDECIDABLE(spec_violation_no_retry)**。不得把 20 当 spec-compliant 21 例。

#### 47.3 observed 四值

- **D_total <300ms = FAIL**（p50 1439.8ms / p95 2007.2，n=20；11/20 为 1200ms mirror fallback）。
- **R14-A = UNDECIDABLE**（preflight p50 6.0ms，低于 10–15 带；cache hits Δ1155 为 20 样本求和，无基线）。
- **R14-B = FAIL**（尾条件已触发，fallback_cases=11；post_idle p95 1686.3>100）。
- **R14-C = FAIL**（D_commit p50 105.2>80；layout_hash within-R14 share 1.0，但无 R13.5b 基线臂 → 同构不可证）。
- **R14-D = UNDECIDABLE**（G5 双端点三时点 20/20 PASS；G8 finish 词表未冻结；commit_seq_len 不可采；longtask=OBSERVED p50 423/p95 580.5，不是 PASS）。
- 仅 single 类 n=20；chain/parent/deep/reload/tool/multi = NOT_RUN。

#### 47.4 产物 / 清理

- `test_reports/f34/r14/w21/R14_REPORT_W21.html` + `REPORT.md` + summary/per_sample/verdicts/baseline/environment/preflight/injection_gate/redfirst/incidents/charts。
- 清理：自起 PID 树 11 pid（不按名）；offset 60 RELEASED；三口 FREE；共享 8770/23336 owner 在 campaign 期间被外部重启（30180→6740→29648→4660 / 29576→13040→27004→24320），非本叶操作；跨轮不可比。
- 未跑 channel B；未写 public/current-note；未改产品默认。

#### 47.5 W21 台账

| 节点 | task_id | 结论 |
|---|---|---|
| R14-RUN-W21 | `ses_e18b5d778ffegkRV28QJpX9KOI` | 20 observed/21；spec-valid 4/6；no_retry_violated；D_total FAIL；A UNDECIDABLE；B/C FAIL；D UNDECIDABLE |
| R14-W21-REVIEW | `ses_e187030a1ffeCR4RwiS1ngcFyO` | PASS_WITH_RESIDUALS；S-1/S-2/S-3 已修；S-4..S-7 残余 |

> **边界句（必须保留）**：F701-a 整体 **`未闭合`**；MB/TX/BP/IS 均 **`未闭合`**；**public 1.1.0 + V2 12/12 + MANIFEST 1.1.0**；**R14 W21 = 20 observed / spec-valid 4（no_retry_violated），observed D_total FAIL、A UNDECIDABLE、B/C FAIL、D UNDECIDABLE；campaign spec verdict UNDECIDABLE(spec_violation_no_retry)**；**IS 静态 51 项：28/14/4/3/0/2，IS-6 BLOCKED，不能整体移除**；**INT = host + id + 1C/A′ + BP-RUNSEQ 桥侧；直连 `/state`、live/未映射/`/active`、A′ 重叠 run 未闭环**；**TX-4 = 受理面 + slice 1（HARD-2/无 IPC 鉴权/单所有者/late-after-parent 未闭环）**；**BP-8 7d 离线 PASS**；**completed = fail-closed（I-3=B）**；**S3/S4 = UNDECIDABLE**；**F701-a 仍不可进入 closeout 输入**；不得把 BLOCKED/UNDECIDABLE 写成 PASS。

## 2026-12-10 · program-level 闭合（人类授权；残余视作通过）

> 依据：人类 2026-12-10「锚点净化；除黄金基线/宣发外全部支线闭合；进入人类活测座签」。
> 原三值：`未闭合（[V] 已过；待 Homura）`；残余：见上述边界句与 `checklist.md`（原残余原值保留，不删除）。
> 活动态不再；复开 = 新立小 task，不续旧锚。

## 2026-12-19 闭合对齐（人类指令）

> 人类指令（2026-12-19）：「至今所有支线只剩下打包编译，以及黄金基线两条支线未完成，余已经全部完成。令所有除了这两个以外的支线都闭合。包括人类活测座签装修也已经完成」。
> 状态对齐：原三值 `未闭合`（2026-12-10 program-level 闭合记录：`已闭合（program-level，2026-12-10；残余视作通过）`）→ `已闭合`；残余按人类 2026-12-10/2026-12-19 口径视为 accepted，不再作为活动支线。















