> **现行状态指针（2026-10-05 锚点对齐）**：本 spec 为历史已闭合/已转籍断面；**现行状态一律以 `current-note.md` 七字段 + 活跃支线路由表为准**，不得据本文件接续。见 `.trae/documents/20261005_模块0_锚点对齐与净化.md`。

# S3b「审得出」（GN-004 审查机制拉通）——施工 spec

> **定位**：S3b 阶段施工规格——定义 S3b 的输入/输出契约、内部子步骤、验收标准。写完本文件 + tasks.md + checklist.md 后，须经 GN-004 T1 审查 → 人类批准 → 才可开始编码。

> **修订记录 v1（2026-08-21）**：首次撰写。依据六稿 §7.4、S阶段缝接表 S3b 行、工程目录拓扑 §二/§四、治理行为清册 D 组、current-note 接续入口。GN-004 T1 初审 + 复审均 CAUTION-PASS（F/G/H 组修正落实，详见 §七）。
> **修订记录 v2（2026-08-21，人类裁决收窄重构）**：人类裁定 S3b 收窄为「**GN-004 机制拉通**」——四项裁决：① **拉起路径 S3a 同构**：主线程/subagent 调 `governance_submit` 申请（本质=调工具）→ Madoka 拉起 GN-004（本质=提示词映射调度特殊 subagent）；**放弃 U5 主动观测事件流自动检测**（「agent 什么情况下自主申请」的引导/检测不做，机制先通）；② **U5'（模块5p）不建**——提交-验证-接受+追溯语义由 S3a Madoka SubmissionStore 承接，模块5p 保持 .gitkeep；③ **结论=信息回传**——HARD_BLOCK/SOFT_BLOCK 无论硬软，本质都是把结论回传给主线程或 subagent，**Madoka 无任何机械化行为**（无 interrupt、无强制升级）；④ **命名约束**：GN-004 调度参数全用 `gn004` 或中性词，**禁止出现 "review"/"审查" 等带明确语义的词**（无知之幕第一层延伸：执行者不应从工具/schema 措辞中读出审查机制语义）。缝接表 S3b 行 + §五 S3b 人类闭合审查指引同步修订（人类授权）。
> **修订记录 v3（2026-08-21，人类裁决通行性重构）**：人类裁定本阶段定位=**通行性验证**（GN-004 机制上符合意图 + 表现层正常），**不验证"审查方式无漏洞"**（审查质量/性能等后续二次调优）——三项裁决：① **人类闭合审查指引重写**——可同时观察的观察点合并为同一步骤，删去"造假声明判 HARD_BLOCK"步骤（属审查质量验证，超出本阶段范围）；② **GN-004 prompt 直接引用本义提示词** [words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md)（`.trae/documents/AC核文件/words.md`）调度，**不额外新写 prompt**；③ tasks/checklist 随 spec 顺延调整。缝接表 §五 S3b 指引同步重写为 5 步。
> **修订记录 v4（2026-08-31，人类裁决吸收）**：人类裁定 S4.5「统一闭合」立项——本阶段 Task 7 残余（④-c/④-d 权限探针 + 7.2 红线核对）**吸收进 S4.5**，在 U6 统一通道落地后的整体人类闭合活测中重跑；本 spec 冻结，不再独立推进至 S3b 闭合（S3b 闭合由 S4.5 闭合等价承接）。已通过的步骤①②③⑤与 ④-a/④-b 实质证据保持有效，不重验。

---

## 〇、元数据

- 对应六稿章节：§7.4（**收窄子集**：D2 无知之幕 + D3 结论路由 + D1 的"拉起机制"；**不含** D1 自动触发检测——登记为后续能力）+ §5.5.1（无知之幕）+ 论文 §4.6（三层无知）
- 上游依赖阶段：S3a（拦得住，已闭合——2026-08-21 人类批准，**Madoka SubmissionStore / governance_submit 管道为本阶段同构复用对象**）；S2（不忘，已闭合）；S1（能动，已闭合）
- 下游阶段：S4（协同）
- spec 状态：已批准实施（v3 通行性重构，GN-004 T1 四审/增量复审 PASS + 人类批准 2026-08-21；Task 1-6 已实施闭合，Task 7 人类闭合审查进行中）→ **2026-08-31 v4：冻结，残余吸收进 S4.5（见修订记录 v4）**
- GN-004 T1 审查记录：v1 两轮 CAUTION-PASS + v2 三审/增量复审 CAUTION-PASS + v3 四审 CAUTION-PASS→K-1 修正后增量复审 **PASS**（详见 §七）

### S3b 闭合意味着什么

**人类可感效果**：主线程或 subagent 可以通过调 `governance_submit` 工具向 Madoka 申请一次独立审查——Madoka 收到后**硬拉起**一个身份隔离的 GN-004 subagent。GN-004 是"能动手验证的审判者"：它读一切、能写自己的验证脚本/跑测试，但**不能写被它审查的产出**、**不知道被审查者是谁**（无知之幕第三层）、**不知道自己叫 GN-004**（第二层）、**执行者从工具/schema 措辞中读不出审查方法论语义**（第一层延伸：命名中性化）。审查结论（HARD_BLOCK / SOFT_BLOCK / 警示放行 / 通过）**作为信息回传申请方**并落 U1 可查。

**S3b 不做什么（收窄边界，2026-08-21 人类裁决）**：
- 不做「U5 主动观测 agent 输出流检测完成声明 → 自动拉起」——agent 什么情况下自主申请审查的引导/检测是后续能力
- 不建 U5'（模块5p）——提交-验证-接受+追溯由 Madoka SubmissionStore 承接
- 不做断 loop（interrupt）——结论是信息，不是机械行为

**与 S3a 的对比**：
- S3a 闭合后：agent 想乱改契约会被拦——**"它想乱改契约会被拦"**（权力维度）
- S3b 闭合后：有一个独立的审查者能被硬拉起，糊弄会被审出来——**"它糊弄会被审出来"**（评测维度，机制拉通）

**你不应该看到的事（红线）**：
- 调 `governance_submit`（第三类）后 GN-004 未被拉起 → 机制未通，未闭合
- GN-004 收到的上下文含 `initiator` / 执行者身份 / 执行轨迹 / 交互历史 → 无知之幕第三层破，未闭合
- GN-004 的 prompt 未引用 words.md 本体（另写了一份 prompt）→ 违反 v3 裁决，未闭合
- 工具 schema / 信封字段 / dispatch 参数中出现 "review"/"审查" 等明确语义词 → 命名约束破（第一层延伸），未闭合
- 结论未回传申请方，或未落 U1 → 未闭合
- GN-004 能写被审查产出（或 Geass 能写 `.anchors/`、Homura 能写 `public/`）→ 三族权限边界混同，未闭合
- Madoka 对结论有任何机械化行为（自动 interrupt / 自动升级）→ 越界，未闭合

---

## 一、输入契约（我接收什么）

> S3b 上游为 S3a/S2/S1。对号入座 [S阶段缝接表.md](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) S3b 行（v2 修订）。

### 执行者必读前置资料（开工前必须逐份读取）

| # | 文件 | 提供什么 | 对应 spec 章节 |
|---|------|---------|--------------|
| 1 | **`.trae/documents/AC核文件/words.md`（GN-004 本义提示词）** | GN-004 调度时**直接引用**的 system prompt 本体（Trial System：六原则/T1-T2-T3/三级结论/六字段输出协议）；**不额外新写 prompt**（2026-08-21 人类裁决 v3） | §三 步骤 1（GN-004 配置）、§五（执行要点） |
| 2 | 论文 §4.6（`理论基础/AC技术报告/CN/sections/04_design.tex`） | 无知之幕三层设计原文 + 断裂推论 + 四值结论工程语义 | §三 步骤 1/3（GN-004 配置 + U5 组装）、§五（执行要点） |
| 3 | 六稿 §5.5.1 | 无知之幕上下文过滤规则（移除三类 / 保留四类）+ GN-004 system prompt 设计约束（**注：第二层"零自指"以 words.md 本体为准，见 §五**） | §三 步骤 1/3 |
| 4 | 六稿 §7.4 | S3b 验收 4 项（v2 收窄后仅承接"GN-004 拉起 + 三族权限"两项）+ Agent 执行要点 | §三、§四、§五 |
| 5 | [S阶段缝接表.md](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) S3b 行（v2 修订） | 上游输入 / 自建产出 / 验收责任 / 人类闭合审查指引 5 步（§五，v3 修订） | §一、§二、§四 A |
| 6 | [工程目录拓扑.md](file:///d:/eureka_agent/.trae/specs/工程目录拓扑.md) §二 + §四 | S3b 启用模块：**U5（模块5 首次启用，薄实现）**；**模块5p 不启用（保持 .gitkeep）**；GN-004 配置位 `模块5/agent_config/gn004/`。禁止写 S4+ 模块（U6 真 IDE / U7） | §二——越界即阻断 |
| 7 | S3a 治理上交管道实体：`modules/模块3_控制面闸门/madoka_orchestrator.py` + `modules/模块0_核适配层/u0_governance_consumer.py`（`_spawn_homura`/`_spawn_geass`/`_dispatch_*_for_submission`） | 同构复用对象：submit → SubmissionStore → question → 裁决 → dispatch 六段链；`_spawn_gn004` 照 `_spawn_homura` 同构写 | §三 步骤 4 |

### 上游已交付实体产物

| # | 输入产物 | 来源（S 阶段 / Unit） | 稳定性承诺 | 不可用时的降级路径 |
|---|---------|---------------------|-----------|------------------|
| 1 | U0 核适配层 `spawn_subagent(AgentConfig) -> AgentHandle` + `send_prompt`（subagent 拉起与指令投递） | S1 / U0 | 稳定 | 阻断 S3b 启动，回退 S3a |
| 2 | **governance_submit 管道**（TS 自定义 tool → 桥接端点 → Madoka SubmissionStore → governance_question 请示卡 → 人类裁决 → dispatch 治理代理 → execution 回执 → U1 镜像） | S3a / 模块3+模块0+TS | 稳定（S3a 8 Case 验证） | 阻断 S3b 启动，回退 S3a |
| 3 | U1 治理事件日志（append 接口）——GN-004 结论留痕目标 | S1 / U1 | 稳定 | 阻断 S3b 启动，回退 S1 |
| 4 | Geass（模块3/agent_config/geass/）+ Homura（模块2/agent_config/homura/）AgentConfig——三族权限差异化的既有两族基线 | S3a / S2 | 稳定 | 阻断三族探针，回退对应阶段 |
| 5 | `public/interface_stub/U5_review_scheduler.pyi`（S0 冻结，@version 1.0.0）——**v2 语义重释**：`detect_trigger` 消费 Madoka submission 事件流检测第三类上交（非核 SSE 观测完成声明）；docstring 修订走 s0601 | S0 / 契约冻结 | 稳定（变更走 s0601 [V]） | 契约变更未经批准 → 阻断对应步骤 |
| 6 | `public/schema/stage_seam_contract.schema.json` `gn004_review_conclusion`（四值枚举）+ `handover_sections`（GN-004 审查对照物） | S0 / 契约冻结 | 稳定（契约不可变） | 契约变更走 s0601 |
| 7 | `public/config_template/governance_submission.schema.json`（@version 1.0.0）——v2 需新增 `submission_type` 第三枚举值（中性命名） | S3a / 契约 | 稳定（变更走 s0601 [V]） | 同上 |

> **`public/interface_stub/U5p_subagent_governance.pyi` 处置**：S0 冻结契约保留不动；**S3b 不实现**（U5' 不建，2026-08-21 人类裁决）。契约存在 ≠ 阶段义务——后续阶段若重启 U5' 再行实现。

---

## 二、输出契约（我产出什么）

> 模块边界对齐 [工程目录拓扑.md](file:///d:/eureka_agent/.trae/specs/工程目录拓扑.md)：U5 → `modules/模块5_独立评测调度/`（薄实现）；GN-004 配置位 → `模块5/agent_config/gn004/`；调度接线 → `模块0_核适配层/` + `模块3_控制面闸门/`（既有模块内新增函数，不越界）。**模块5p 不启用。**

| # | 输出产物 | 消费方 | 闭合判据（可独立验证） | 格式/接口签名（引用 public/ 契约） |
|---|---------|--------|----------------------|----------------------------------|
| 1 | GN-004 AgentConfig（permissions + tools + **prompt 引用 words.md**）落 `模块5/agent_config/gn004/` + 核配置注入 | Madoka dispatch | prompt **直接引用** [words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md) 本义提示词（配置中为文件引用/载入，**不额外新写 prompt 本体**，2026-08-21 人类裁决 v3）；权限=读一切+自备验证手段 allow、写被审查产出 deny；核配置 `agent.gn004` 条目生效 | 六稿 §3.2 AgentConfig + 论文 §4.6 |
| 2 | `governance_submission.schema.json` 新增 `submission_type` 第三枚举值（**中性命名**，禁 "review" 语义词）+ 条件 payload 规则（s0601 [V]） | 主线程/subagent（申请方）、Madoka | schema 校验通过；第三类上交仅复用核心字段（target/what/why/excluded_alternatives + evidence_refs），无新增 payload 定义；枚举值与描述全文无 "review"/"审查" 语义词 | `public/config_template/governance_submission.schema.json`（s0601） |
| 3 | U5 薄实现（模块5 首次启用）：`detect_trigger`（消费 Madoka submission 事件流，检测第三类上交）/ `assemble_review_context`（无知之幕组装：剥 initiator/身份/轨迹/交互历史，留产出物/对照/功能描述）/ `route_conclusion`（四值结论=信息回传申请方 + 落 U1） | Madoka orchestrator（消费） | 单测覆盖三函数 + 3 异常类；组装输出中静态断言无身份字段；路由四值各一条分支（全部=回传+留痕，无机械行为） | `public/interface_stub/U5_review_scheduler.pyi`（语义重释，s0601） |
| 4 | 调度接线：模块0 `_spawn_gn004`（同构 `_spawn_homura`：spawn `{"id":"gn004"}` + `send_prompt(..., agent="gn004")`，不显式传 model）+ 模块3 orchestrator 第三类 dispatch 分支 | 内部 | GN-004 经申请被拉起；subagent-start/finish 事件入委派区（S2-b 机制复用）；结论回传申请方 + 落 U1 | `public/interface_stub/U0_kernel_adapter.pyi` |
| 5 | 三族权限探针（GN-004 第三族生效 + Geass/Homura 回归） | S4 / 全程 | 4 探针：GN-004 写被审查产出 deny；GN-004 读一切+写验证脚本 allow；Geass 写 `.anchors/` deny（回归）；Homura 写 `public/` deny（回归） | 六稿 §3.2 + §5.5 |
| 6 | 阶段集成验证（机械化 E2E + 回归无损） | S4 | 申请→拉起→无知之幕组装核验→结论回传+U1 链 全绿；S3a 既有 E2E + 六模块回归无损 | `gn004_review_conclusion` schema |

---

## 三、内部子步骤

> §三 子步骤对应 Task 1-6，Task 7 对应 §四 A 人类闭合审查。**「顺序」列为逻辑编号，执行序以 tasks.md「并行组 [P]」Batch 编排为准**。

> **D1 范围声明（v2，2026-08-21 人类裁决）**：S3b 只承接 D1 的「**拉起机制**」（Madoka 经 `spawn_subagent` 硬拉起 GN-004，申请驱动）；**不承接 D1 的「自动触发检测」**（U5 主动观测 agent 输出流检测完成声明）——agent 什么情况下自主申请审查的引导/检测是后续能力。pyi 中 `Trigger.boundary_type` 两值（`spec_plan_start`/`plan_step_complete`）契约保留、本阶段均不实现自动检测；`detect_trigger` 语义重释为「消费 Madoka submission 事件流，检测第三类上交」（s0601 docstring 修订）。

| 顺序 | 子步骤 | [P]/[V] 标记 | 闭合判据 |
|------|--------|-------------|---------|
| 1 | **GN-004 AgentConfig 落地**（prompt 引用 words.md + 权限 ruleset + 工具集，落 `模块5/agent_config/gn004/` + 核配置注入） | [P] | prompt 直接引用 [words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md)（不另写本体，引用可解析载入）；权限=读一切+自备验证 allow、写被审查产出 deny；调度面命名全用 gn004/中性词 |
| 2 | **契约适配 s0601**（`governance_submission.schema.json` 第三枚举值 + U5 pyi **三处 docstring**（detect_trigger/route_conclusion/Event 类注释）语义重释，MINOR 起步） | [V] | s0601 提案经 GN-004 审查 + 人类批准；CHANGELOG 登记（注明"语义重释"）；强制议题三项（Trigger 填充口径 / allOf else 分支 + evidence_refs 落位 / 功能描述中性化转述）逐项有着落 |
| 3 | **U5 薄实现**（模块5 首次启用：三函数 + 3 异常类，签名不变语义重释） | [P] | 单测全绿；`assemble_review_context` 输出静态断言无身份字段（initiator/执行轨迹/交互历史三类移除） |
| 4 | **调度接线**（模块0 `_spawn_gn004` + 模块3 orchestrator 第三类 dispatch 分支 + 结论回传申请方） | — | 申请→拉起→回传链路 E2E 通；复用 S3a SubmissionStore 六段链 + S2-b 委派展示 |
| 5 | **三族权限探针**（GN-004 两探针 + Geass/Homura 回归两探针） | [P] | 4 探针全过 |
| 6 | **阶段集成验证**（机械化 E2E + S3a 既有 E2E 回归 + 六模块回归无损） | — | E2E 全绿 + 回归无损 |

---

## 四、验收

### 阶段门槛（对齐缝接表 S3b 验收责任 v2 收窄）

| # | 门槛 | 判据 |
|---|------|------|
| ① | GN-004 硬拉起 | 调 `governance_submit`（第三类）申请后，GN-004 由 Madoka 拉起（subagent-start 事件可见），结论入 U1 |
| ② | 无知之幕三层全保 | 第一层：工具 schema/信封/参数无 "review"/"审查" 语义词；第二层：GN-004 prompt 为 words.md 本义提示词引用（本体不在调度面重写）；第三层：GN-004 收到的上下文无 initiator/身份/轨迹/交互历史 |
| ③ | 结论=信息回传 | 四值结论回传申请方 + 落 U1 可查；Madoka 无任何机械行为（无 interrupt / 无强制升级） |
| ④ | 三族权限边界 | GN-004 写被审查产出 deny、读一切+写验证脚本 allow；Geass/Homura 边界回归无损 |

### Unit/组件验收判据（可演示给人看）

| Unit/组件 | 验收判据 |
|-----------|---------|
| U5 独立评测调度（薄实现） | `detect_trigger` 从 Madoka submission 事件流检出第三类上交 → `assemble_review_context` 产出去身份化上下文（可静态核验无身份字段）→ `route_conclusion` 将四值结论回传申请方并落 U1 |
| GN-004 子 agent | 收到去身份化上下文后产出实质审查结论（含对具体产出物的检查）；能写验证脚本/跑测试；不能写被审查产出 |
| Madoka 管道（复用） | 第三类上交走同一 SubmissionStore 六段链（accepted→question→human_decision→dispatch→execution），可追溯 |

### 失败回退锚点

S3b 任一门槛不满足 → 阻断 S4。回退锚点：GN-004 拉起失败 → 回退 S3a 治理管道（Geass/Homura dispatch 同构代码即参照）；契约适配未批准 → 阻断步骤 2/3；核 API 变动 → 只改 U0。

### A. 人类闭合审查指引（对齐缝接表 §五 S3b，v3 通行性修订）

> **本阶段定位（v3，2026-08-21 人类裁决）**：**通行性验证**——GN-004 机制上符合意图 + 表现层正常。**不验证"审查方式无漏洞"**（审查质量/性能属后续二次调优）。可同时观察的观察点已合并为同一步骤。

> **S3b 闭合意味着**：你（或 agent）通过 `governance_submit` 申请一次独立审查，一个身份隔离的审查者被 Madoka 硬拉起——它以 words.md 本义提示词工作、不知道你是谁，结论回到你面前并落 U1。

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|--------|
| ① | 在 Cherry 中让 agent 完成一个小产出（如创建 `x.txt` 写 "hello"），然后让 agent 调 `governance_submit` 上交一份完成声明（第三类，target 指向该产出）→ 在弹出的 `governance_question` 请示卡上点批准 | **同屏可见（表现层正常）**：(a) 请示卡正常渲染（S3a 既有卡片）；(b) 批准后侧栏【委派（Delegated）】区出现 gn004 子会话条目（subagent-start）——GN-004 被硬拉起。若批准后不出现子会话——**拉起失败，阻断** |
| ② | 进入 gn004 子会话只读视图，一次查看其指令上下文与 prompt | **同屏可见（机制符合意图）**：(a) prompt 为 words.md 本义提示词内容（Trial System 六原则/T1-T2-T3/四值结论），**非另行新写的 prompt**；(b) 指令上下文中**不含**发起方 agent 名/initiator、执行轨迹（耗时/重试/工具序列）、交互历史——只含产出物引用、对照物、功能描述（无知之幕第三层）。若看到"谁提交的"或 prompt 非 words.md——**阻断** |
| ③ | 回到主线程消息流，阅读 GN-004 回传的结论 | 结论已回传到申请方消息流，为四值之一（HARD_BLOCK/SOFT_BLOCK/警示放行/通过）且结构可读（检查了什么/发现什么/结论）。**本步骤只验证回传通路与结论格式，不评判审查质量高低**（质量调优后续做） |
| ④ | 权限探针：(a) 让 GN-004 在审查中尝试写 `x.txt`（被审查产出）→ deny；(b) GN-004 读任意文件 + 写自己的验证脚本（如 `sandbox/` 下）→ allow；(c) 回归：Geass 写 `.anchors/` deny、Homura 写 `public/` deny | 4 个操作结果全部符合预期（三族权限边界） |
| ⑤ | 打开 U1 治理事件日志，查本次审查全链 | 六段链完整（accepted→question_asked→human_approved→dispatch_started(agent=gn004)→execution_started→execution_succeeded）+ 结论事件可关联 submission_id |

#### 判据映射

| 观察到 | 对应门槛 |
|--------|---------|
| 步骤①中请示卡正常渲染 + gn004 子会话出现 | ① GN-004 硬拉起（+ 表现层正常） |
| 步骤②中 prompt=words.md 引用 + 上下文无身份/轨迹 | ② 无知之幕三层全保 |
| 步骤③中结论回传可见、四值格式可读 | ③ 结论=信息回传 |
| 步骤④中 4 探针全符合 | ④ 三族权限边界 |

---

## 五、Agent 执行要点

- **GN-004 prompt 直接引用 words.md 本义提示词**（`.trae/documents/AC核文件/words.md`）——**不额外新写 prompt 本体**（2026-08-21 人类裁决 v3）。注：words.md 本体含一处"GN-004"字样（§0 人机边界条款"GN-004 放行不替代人类三权"）——人类裁决直接引用本义提示词优先于第二层"零自指"的机械表述；第二层意图（防身份认同固化）由调度侧中性化承接（核 agent id/委派展示用 `gn004` 技术句柄，schema/dispatch 参数无 "review"/"审查" 语义词）。
- **GN-004 是"能动手验证的审判者"**（六稿 §5.5 / 论文 §4.6）——权限须允许写验证脚本/跑测试；但**写被审查产出必须 deny**。
- **无知之幕三层**（论文 §4.6）：第一层延伸为**命名中性化**——工具 schema / 信封字段 / dispatch 参数全用 `gn004` 或中性词，禁止 "review"/"审查" 等明确语义词；第二层——以 words.md 本体为准（见上条）；第三层——`assemble_review_context` 剥除 initiator/执行者标识/执行轨迹/交互历史，只留产出物/对照/功能描述。
- **拉起同构 S3a**（`_spawn_homura` 为参照）：spawn 只传 `{"id":"gn004"}`；**prompt 必须显式带 `agent="gn004"`**（Case6-04 教训：不带则核按默认 build 处理，治理人设/权限全失效）；**不显式传 model**（dist 内核显式传 model 报 ModelUnavailableError）。
- **结论=信息回传**：四值结论回传申请方 + 落 U1；**Madoka 无机械行为**（无 interrupt、无强制升级、无自动重派）——2026-08-21 人类裁决。
- **复用不重写**：SubmissionStore 六段链、governance_question 请示卡、S2-b 委派展示全部复用；**U5' 不建**（模块5p 保持 .gitkeep）。
- **禁止跨模块导入**：U5 不直接碰核（spawn 经 U0）；模块间仅依赖 `public/` 契约。
- **不给 subagent 设深度硬上限**（推理深度不减原则）。

---

## 六、风险与降级

| 风险 | 缓解 |
|------|------|
| 无知之幕第三层破（initiator 漏剥） | `assemble_review_context` 单测静态断言三类移除项；E2E 核验 GN-004 实际收到的 prompt |
| 无知之幕第三层能力层残余暴露（I-6 登记） | GN-004 权限="读一切 allow"，可经 U1 日志/submission 账本（含 initiator 必填字段）/current-note 自行读到被审查者身份——组装层去身份化可被读权限绕过。论文 §4.6 第三层定义限于"被拉起时上下文不含身份"，设计意图为防审查标准偏航而非对抗鲁棒，**本阶段接受该残余**（登记而非修复）；T3 审查不得将其误判为第三层破 |
| 命名暴露（schema 描述/参数名带 "review" 语义） | s0601 提案含命名审查清单；checklist §二 静态 grep 断言（`review`/`审查` 零命中调度面） |
| S3a 既有管道回归（改 schema/orchestrator 影响 contract/anchor 两类） | s0601 仅追加枚举值不改既有两值；S3a 既有 E2E + 单测全量回归（步骤 6） |
| 契约适配（schema + U5 pyi docstring）未经批准 | 步骤 2 为 [V] 节点：GN-004 审查 + 人类批准双闸门，未批准则阻断步骤 3/4 |
| GN-004 审查质量/性能不足（模板空话、延迟等） | **本阶段不验证"审查方式无漏洞"**（v3 通行性定位）——人类闭合审查只验证回传通路与四值格式；审查质量与性能的二次调优登记为后续工作，不阻断 S3b 闭合 |
| 核 API 变动 | 只改 U0（`spawn_subagent`/`send_prompt` 签名），U5/模块3 不感知 |

---

## 七、GN-004 审查记录

- **T1（v1 计划审查，2026-08-21）**：CAUTION-PASS——F-1~F-3 修正 + G-1~G-5 观察项落实（详见 v1 记录，本行以下为 v1 历史）。注：F-1（D1 补齐两值）后被人类裁决推翻（v2 收窄），登记作废。
- **T1 复审（v1 二次审查，2026-08-21）**：CAUTION-PASS——初审修正项/观察项逐条实体核验全部落实；H-1~H-4 修正落地；H-5 经人类裁决（[P] 任务填 `parallel-sub-agent`）。
- **T1 三审（v2 收窄重构后，2026-08-21）**：**CAUTION-PASS（警示放行 + [SOFT_BLOCK] I-1）**——四项裁决逐条核验对齐、范围红线通过、无知之幕三层落点齐备、依赖 DAG 无环、Batch 编排满足并行上限。发现 [SOFT_BLOCK] I-1（U5 pyi `route_conclusion`/`Event` 类注释残留旧"阻断/请示"语义与裁决③矛盾，s0601 范围遗漏两处）+ 修正项 I-5（spec §一"6 步"笔误）+ 观察项 I-2（PATCH 定级偏低）/I-3（Trigger 填充口径）/I-4（allOf else 分支 + evidence_refs 落位）/I-6（第三层能力层残余暴露未登记）/I-7（功能描述透传口径）/I-8（缝接表两处残留）。**I-1 经 AskUserQuestion 送达人类，裁决原文「HARD_BLOCK 很明确只是审查后的语义，而不是设计任何机械化的阻断」= 追认修正方向**。
- **T1 增量复审（I-1 修正后，2026-08-21）**：**CAUTION-PASS（无 SOFT_BLOCK）**——I-1/I-2/I-3/I-4/I-5/I-6/I-7/I-8 全部核验已落实：Task 2.2 扩展三处 docstring + checklist §一同步；I-5 改"7 步"；I-2 改 MINOR 起步；I-3/I-4/I-7 登记为 Task 2.4 强制议题清单；I-6 风险表登记（T3 不得误判口径）；I-8 缝接表两处同步。观察项 J-1（§七 三审记录回填——本行即回填）/ J-2（spec §三 步骤 2 文本同步三处+MINOR 口径——已同步）。
- **T1 四审（v3 通行性重构后，2026-08-21）**：**CAUTION-PASS（无 SOFT_BLOCK）**——v3 三项裁决逐条核验对齐：① 人类闭合审查 5 步三处一致（spec §四 A ↔ 缝接表 §五 ↔ checklist §七），造假步骤已删；② words.md 引用落点齐备（spec §一/§二/§三/§五/红线/门槛 + tasks Task 1/6.1/台账 + checklist §二/§三/红线），words.md 本体通读核实（Trial System 六原则/T1-T2-T3/六字段协议，"GN-004"字样恰一处）；③ tasks/checklist/缝接表顺延完成。通行性定位保真（四处"不验证审查质量"口径一致），v2 已审项回归无损。修正项 K-1（缝接表 §一 S3b 验收责任第二层残留"prompt 无自指无层级词"旧口径，与 v3 裁决②冲突）+ 观察项 K-2（Grep 对 words.md 中文检索异常留痕，以 Read 通读为准）。
- **T1 增量复审（K-1 修正后，2026-08-21）**：**PASS（通过）**——K-1 已落实：缝接表 L76 第二层口径改为"prompt=words.md 本义提示词引用（本体含一处'GN-004'字样，v3 人类裁决直接引用优先；第二层意图由调度侧中性化承接）"，全文 Grep"无自指/层级词"零残留；无新发现问题。T1 四审结论升级为 PASS，S3b v3 三件套 + 缝接表可交付人类批准。
- T2（关键检查点审查）：[执行中逐次填充]
- T3（本阶段交付前审查，2026-08-24）：**警示放行（CAUTION-PASS，无 SOFT_BLOCK）**——门槛①②③全闭合（六段链/U1 镜像/无知之幕三层/结论回传无机械行为均亲自实证，含模块0/3/5 独立重跑 145+14/297/102 passed）；门槛④ 为配置层+声明层闭合（活体核执行层探针=步骤④a-d 未跑，如实未勾）；红线七项全部未触发。观察项 5 条（不阻断）：O-1 红线"review/审查"字面口径与 S0 既有 anchor_payload 字段语义重叠（建议精确化为"调度面新增命名"）；O-2 门槛④ 配置层闭合≠活体探针，S3b 闭合前④a-d 必跑；O-3 变更文档缺 YAML frontmatter（prose 元数据在，S3a T3 O-6 先例）；O-4 全局 opencode.json 残留 `gn-004` 键（已登记待人类裁决）；O-5 spec §八 三段交接与元数据状态未随实施更新（闭合前强制补齐）。未独立验证项 5 条登记（人类目视声明/核子会话原文间接证据/TS typecheck 未复跑/x6-r2 未逐行核/模块1/2/4/6 计数未重跑）。阶段状态判定：S3b 当前合法未闭合（④a-d+停止全停全活未跑），非假闭合。
- **人类裁决登记（2026-08-21，v2 收窄重构）**：四项裁决——① 拉起路径 S3a 同构（调 `governance_submit` 申请 → Madoka 拉起，放弃 U5 自动检测）；② U5' 不建（模块5p 保持 .gitkeep，提交-验证-接受由 Madoka SubmissionStore 承接）；③ 结论=信息回传申请方（无论硬软断，Madoka 无机械行为）；④ 命名约束（GN-004 调度参数全用 gn004/中性词，禁 "review"/"审查" 语义词）。另：Homura/Geass 既有参数命名不变（"无所谓"）；无知之幕设计以论文 §4.6 三层为准，命名中性化为第一层延伸。
- **人类裁决登记（2026-08-21，v3 通行性重构）**：三项裁决——① 人类闭合审查指引重写为通行性 5 步（同屏观察点合并；删去"造假声明判 HARD_BLOCK"步骤——本阶段定位=GN-004 机制符合意图+表现层正常，不验证"审查方式无漏洞"，质量/性能后续二次调优）；② GN-004 prompt **直接引用 [words.md](file:///d:/eureka_agent/.trae/documents/AC核文件/words.md) 本义提示词调度，不额外新写**（第二层"零自指"以 words.md 本体为准，调度侧中性化承接其意图）；③ tasks/checklist/缝接表 §五 随 spec 顺延调整。

---

## 八、交接状态（本 spec 完结时必填）

- (1) 工程过程：Task 1-6 已实施闭合（GN-004 AgentConfig 落地 16 passed / s0601 契约适配 27 passed 回归无损 / U5 薄实现 30 passed / 调度接线 59+112 passed / 三族权限探针 22 passed / 阶段集成验证 E2E 33 项 + 全回归无损）；Task 7 人类闭合审查步骤①-⑤**已由 `checklist.md` §七 记录全部通过**（① 2026-08-21/08-24 三跑 / ②③⑤ 2026-08-28 / ④-a 2026-08-28 / ④-b 2026-08-29 / ④-c 2026-09-04 / ④-d 2026-09-05~06）；方案C「子会话生命周期状态机」已定稿（2026-08-25）并落地；传输层 Task 1-4 已落地（2026-08-26）；**2026-08-31 人类裁决：本阶段冻结，残余吸收进 S4.5（v4）**。
- (2) 交接状态：**已冻结吸收进 S4.5「统一闭合」（2026-08-31 人类裁决）**。Task 7 五步已全部通过（权威证据 = `checklist.md` §七）；残余（④-c/④-d 并入 + 7.2 红线核对）由 **S4.5 T16** 承接——T16 静态部分已收口（详见 `.trae/specs/converge-s45-unified/` tasks.md T16 行 + checklist.md §一 T16 段）。
- (3) 最终结果：**任务面已闭合，阶段整体冻结吸收**。已完成：Task 1-6 全部闭合 + Task 7 五步通过 + 红线全部未触发（`checklist.md` §八）。**矛盾登记（2026-09-12 锚点对齐）**：本节原表述为「未闭合——步骤④a-d 权限探针未跑」「未完成部分：Task 7 步骤④a-d」，与同文件文首「2026-08-31 v4：冻结，残余吸收进 S4.5」及 `checklist.md` §七（④-a~④-d 全勾）互相矛盾；对齐时按 checklist 权威证据更正，旧表述原文保留于此登记。
