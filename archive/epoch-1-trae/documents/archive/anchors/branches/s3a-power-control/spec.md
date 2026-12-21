> **现行状态指针（2026-10-05 锚点对齐）**：本 spec 为历史已闭合/已转籍断面；**现行状态一律以 `current-note.md` 七字段 + 活跃支线路由表为准**，不得据本文件接续。见 `.trae/documents/20261005_模块0_锚点对齐与净化.md`。

# S3a「拦得住」（权力治理）——施工 spec

> **【历史快照注记（2026-08-16）】**：本 spec 定义的是旧 E4/ask 与 `_APPROVED_WRITES` 主路径，已被 `.trae/specs/converge-s3a-runtime/`（现行 S3a 运行时收敛规格）取代。受保护写主路径已改为「核前 deny → governance_submit → governance_question → 治理代理执行」。本文件的旧 8 Case 仅保留为历史验收记录，**不得用于当前 S3a 闭合判定**。当前闭合判定以 converge-s3a-runtime checklist 与归档 `20260816_模块3_S3a_submission事务收敛策略_原始决策稿.md` 为准。

> **修订记录 v1（2026-08-13）**：首次撰写。S2「不忘」+ S2-b「委派显式展示」已闭合（人类闭合审查全通过，2026-08-13），进入 S3a 规划。依据六稿 §7.3、六稿 §5.2 补注（拒绝理由分类骨架）、S阶段缝接表 S3a 行、工程目录拓扑 §二/§四、治理行为清册 A/C/D/E 组、current-note 未闭合项承接。
> **修订记录 v2（2026-08-13）**：GN-004 T1 审查（CAUTION-PASS）后修正——F-1 U4→U3 接线方式定案（DecisionRule 适配器，U3 pyi 契约不含
>  register_validator）；F-2 E4 升级与声明 deny 的作用域/求值顺序定案（E4 仅作用主执行链路 public/** 写入；声明 deny 作用 subagent 直写）；F-3 ask 
> 触发源定案（E4 升级为 S3a 默认 ask 源，声明 ask 为开放扩展位）；F-4 A5 分类补齐 Homura/Geass 独占裁决 + BlockedError 载体；F-5 A1 冻结落账类型定案
> （permission_裁决 + source=系统自动）；F-6 异常类计数修正；F-7 Task 7 启动窗口澄清；F-8 D3 四值口径注释；F-9 schema defaults 与
>  a3_declaration.py 差异登记。
> **修订记录 v3（2026-08-13）**：人类验收部分增强——§四 A 新增「A 附. 压测用例」5 个 Case（精确提示词 + 逐步预期 + 过/不过基线 + 覆盖测试点）+ 压测用例↔门槛覆盖矩阵（对齐 S2 spec §四 A 附 的同类格式）。
> **修订记录 v4（2026-08-13，人类裁决）**：**治理 agent 深化构筑**纳入 S3a——用户裁定「全部纳入 S3a」+「Homura/Geass 必须深度参考 AC 范式 + 黑圣杯论文」。据此
> ：(1) 锚点格式从 S2 雏形（`handover_sections` 3 字段）深化为完整锚点（三段交接 + 语义标注七字段 + 软回滚可追溯性 + 契约版本 + 闭合判据 + 证据链 + 依赖 DAG）；(2)
>  Geass 构造从"立起能跑"升级为"深度提示词设计"（对齐能力锁七原则 + 无知之幕 + 状态-权力二分 + EC-7/E4）；(3) Homura 对称深化（连通性测试 → 治理质量到位，回溯 S2 已闭合产出，
> 突破 rules-1 单向不可逆，经人类授权）；(4) Madoka 编译注入正式化（声明 DSL → 核 permission ruleset，取代手动 opencode.json 兜底，对齐黑圣杯三层权限管线）。
> 锚点格式（#7）与 U0 契约扩展同属 public/ schema 变更，走 s0601 [V]；Homura 深化（#6）回溯模块2 `agent_config/`（非 public/），正当化路径为人类授权 +
>  GN-004 审查 + rules-6 留痕（不走 s0601，GN-004 v4 复审 H-1 澄清）。
> **修订记录 v5（2026-08-13，人类裁决深化）**：用户指出「人类闭合审查不够细节」+「章节零未对齐」+「关键跃迁阶段工程过程需增强规划」。据此增补：(1) **§四 A 压测用例 5→8 Case**—
> —新增 Case 6（Madoka 编译注入）/ Case 7（治理提示词深度）/ Case 8（锚点格式完善），覆盖矩阵 5×5 → 8×8；(2) **§〇 章节零对齐**——人类可感效果补 v4 三块 + 红线 
> 4→8 条（补 v4 三块 + bash 绕过）；(3) **阶段门槛 5→8**——新增门槛⑥⑦⑧（Madoka/提示词深度/锚点格式）；(4) **机械化检查点 + 冒烟测试 + 端到端验证**——
> 人类手动审查点只保留 S3a 闭合前那一个（8 Case），工程过程中间检查全部机械化；(5) **鲁棒性与完备性三原则（不降级）**——默认 deny / 纵深防御 / 检查点恢复，替代"降级开关"。
> **定位**：S3a「拦得住」（权力治理）阶段施工规格——定义 S3a 的输入/输出契约、内部子步骤、验收标准。写完本文件 + tasks.md + checklist.md 后，须经 GN-004 T1 审查 → 人类批准 → 才可开始编码。

---

## 〇、元数据

- 对应六稿章节：§7.3（另含 §5.2 补注：拒绝理由分类与反馈路由）
- 上游依赖阶段：S1（能动，已闭合——2026-08-11 GN-004 T3 CAUTION-PASS 定稿）；S2（不忘，已闭合——2026-08-13 人类闭合审查全通过）；S2-b（委派显式展示，已闭合——2026-08-13）
- 下游阶段：S3b（审得出）——**硬依赖**：GN-004 审查的对照物是 S3a 冻结契约 + S2 状态断面
- spec 状态：**已闭合（2026-08-21）**
- 口径更正登记（2026-09-13）：旧表述原文「spec 状态：草稿（**GN-004 T1 五轮审查全部 CAUTION-PASS**——T1 初审 F-1~F-9 / T1 复审 G-1~G-3
  / T1 v4 复审 H-1~H-3 / T1 四次审查 I-1~I-4 / T1 五次审查 O-1~O-5，全部闭环或落实；**待人类批准**）」——
  依据：GN-004 T1 五轮审查（F/G/H/I/O 系列）均已于 2026-08-13/14 闭环；人类已于 2026-08-14 批准（「启动S3a」指令）；
  编码 Task 1-9 已闭合（2026-08-14）；S3a 于 **2026-08-21 正式闭合**（Case 1-8 全过 + GN-004 T3 CAUTION-PASS + 人类批准）；
  权威证据 = `.trae/specs/converge-s3a-runtime/checklist.md` §三/§四。原表述保留于此登记，**不得据此判定 S3a 未闭合**；现行闭合判定以 `converge-s3a-runtime` 为准。
- GN-004 T1 审查记录：五轮 CAUTION-PASS（F/G/H/I/O 系列修正均闭环，详见 §七）

### S3a 闭合意味着什么

**人类可感效果**：任何 agent（包括执行 agent）试图修改 `public/` 下的契约文件时，会被**物理阻断**——不是"先问你然后你点拒绝"，而是"不经过你 click 同意，什么都改不了"。只有
 Geass（写契约的治理 agent）有写入权，且**即使 Geass 写契约，也必须先经 EC-7 人类裁决**（E4 横切约束）——契约变更是价值节点，人类三权不可绕过。除此之外，S3a 
闭合后你还能亲眼确认三件事：**(a) 锚点不再是雏形**——任何 checkpoint 落盘的锚点含完整三段交接 + 语义标注七字段 + 决策依据与排除的替代方案（软回滚可追溯），而非 S2 的 3 字段雏形；
**(b) 改声明即生效**——改 `a3_declaration.py` 的声明后，核的权限 ruleset 由 Madoka 编译器自动重编译更新，无需手动编辑 `opencode.json`；**(c) 治理
 agent 有治理语义**——Geass/Homura 的提示词深度对齐 AC 范式七原则 + 黑圣杯（约束优先/闸门优先/三值闭合），而非 S2 的"连通性测试"雏形。

**与 S2 的对比**：
- S2 闭合后：agent 跨轮不会忘记做到哪了——**"它跨轮不忘"**（状态维度）
- S3a 闭合后：agent 想乱改契约会被拦，高后果动作先停下来问人——**"它想乱改契约会被拦"**（权力维度）

**你不应该看到的事（红线）**：
- 执行 agent 不经人类裁决就能改 `public/` 契约 → 未闭合
- Geass 之外的 agent 写 `public/` 未被 deny → 未闭合
- Geass 自己写 `public/` 未经 EC-7 人类裁决自动放行 → E4 未生效，未闭合
- 拒绝理由为 "unknown errors"（无治理语义反馈）→ A5 未生效，未闭合
- bash 命令绕过 write/edit 拦截成功改文件 → bash 缺口未闭合
- 锚点落盘后仍是 3 字段雏形（缺决策依据/闭合判据/证据链）→ 锚点格式完善未生效，未闭合
- 改了 `a3_declaration.py` 声明后核 ruleset 未自动更新（仍需手动编辑 opencode.json）→ Madoka 编译注入未生效，未闭合
- Geass/Homura 提示词仍是连通性测试雏形（无约束优先/闸门优先/三值闭合等治理语义）→ 治理 agent 深化未生效，未闭合

---

## 一、输入契约（我接收什么）

> S3a 上游为 S1/S2/S2-b。以下逐条列出已交付的实体产物，对号入座 [S阶段缝接表.md](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) S3a 行。

### 执行者必读前置资料（开工前必须逐份读取）

| # | 文件 | 提供什么 | 对应 spec 章节 |
|---|------|---------|--------------|
| 1 | 六稿 §7.3 | S3a 六个工程步（U4 契约层 / U3 实拦 / Geass / 三条全生效 / A5 拒绝理由 / E4）+ 验收 5 项 + Agent 执行要点 | §三（内部子步骤）、§四（验收）、§五（执行要点） |
| 2 | 六稿 §5.2 补注 | 拒绝理由分类骨架（机械约束/OS 权限/外部约束/治理性拒绝）→ 内核载体 → 反馈语义 | §三 步骤 4（A5 分类与路由） |
| 3 | 治理行为清册 A/C/D/E 组 | A1/A2/A3/A5、C2/C3、D3、E4 的治理意图/触发点/工程落点 | §三（各步骤）、§五（执行要点） |
| 4 | [S阶段缝接表.md](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) S3a 行 | 上游输入 / 自建产出 / 下游消费者 / 格式载体 / 验收责任 / **人类闭合审查指引 5 步**（§五；spec §四 A 已深化为 8 Case） | §一（输入契约）、§二（输出契约）、§四 A（人类闭合审查） |
| 5 | [工程目录拓扑.md](file:///d:/eureka_agent/.trae/specs/工程目录拓扑.md) §二（所有权表）+ §四（启用表） | S3a 启用模块：**U4（模块4 首次启用）、U3 实拦（模块3）、Geass（模块3/agent_config/geass/）**。禁止写 S3b+ 模块（U5/U5'/U7） | §二（输出契约）——越界即阻断 |
| 6 | `public/interface_stub/U4_contract_validator.pyi` | U4 的 freeze_contract / validate_compliance / register_validator 签名 + 4 异常类（ContractFreezeError / ContractNotFoundError / ComplianceCheckError / ValidatorRegistrationError） | §三 步骤 1（U4 契约层，必须严格匹配签名） |
| 7 | `public/interface_stub/U3_control_plane_gate.pyi` | U3 的 register_decision_rule / evaluate 签名 + DecisionRule 协议。**注意：`register_validator` 不在 U3 冻结契约内**（仅存在于实现层 S1 预留挂载点）——U4→U3 接线经 DecisionRule 适配器（见 §三 步骤 1 与 §五-11） | §三 步骤 2-5（U3 实拦挂载点） |
| 8 | `public/config_template/resource_boundary_declaration.schema.json` | 声明 DSL（`{agent,action,resource,effect}`）+ 内置默认声明。**注意：schema defaults 与 `a3_declaration.py` DEFAULT_DECLARATIONS 不一致**（schema 5 条缺 `* write .anchors/** deny` 兜底；两者均无 effect=ask 条目——ask 是枚举允许值非默认条目）。S3a 实施以 a3_declaration.py 六条为准，schema 同步差异经 s0601 登记（见 §六-7） | §三 步骤 2/3（A3 全生效 + C2） |
| 9 | `public/schema/stage_seam_contract.schema.json` | checkpoint_signal / cross_section_query_result / handover_sections（B5 三段交接校验格式） | §三 步骤 1（U4 B4/B5） |
| 10 | `public/schema/governance_event_log.schema.json` | 五类事件 schema——EC-7 闭环追踪（请示→裁决→确认→闭合）与 A5 rationale 落账格式 | §三 步骤 3/4 |
| 11 | `public/interface_stub/U6_human_signal_gateway.pyi` | U6 的 notify / ask_user 签名——EC-7 请示的 U6 出口 | §三 步骤 3（C2 信号出口） |
| 12 | `public/interface_stub/U0_kernel_adapter.pyi` | U0 契约（当前 6 接口 + model 透传）——**S3a 经 s0601 扩展 interrupt/message 端点** | §三 步骤 7（U0 契约扩展） |
| 13 | [current-note.md](file:///d:/eureka_agent/current-note.md) | 未闭合项承接：bash 绕过（S3a 实拦）/ EC-7 闸门（S3a C2）/ question 渲染 U3 通道（S3a C2）/ interrupt+message U0 契约扩展（S3a）/ getSubagentSession 迁移（S3a） | §八（遗留项承接） |
| 14 | [20260808_Cherry_A3桥接接入.md](file:///d:/eureka_agent/.trae/documents/20260808_Cherry_A3桥接接入.md) | A3 deny 链路现状 + bash 绕过实测证据（08-08 模型用 bash 硬绕过写 public/ 成功）+ 拒绝理由反馈通道现状 | §三 步骤 2（bash 拦截）、步骤 4（A5） |
| 15 | [20260811_S2_U0跨进程通道.md](file:///d:/eureka_agent/.trae/documents/20260811_S2_U0跨进程通道.md) | interrupt/message 直连核受限项的契约边界与桥接结构 | §三 步骤 7（U0 契约扩展） |
| 16 | [AC范式能力锁_权威抽象_vTRAE_v6.md](file:///d:/eureka_agent/.trae/documents/AC核文件/AC范式能力锁_权威抽象_vTRAE_v6.md) | 七项设计原则（约束优先/显式优于隐式/闸门优先于自述/分层/阻断优于事后/人类优先/最小表达）+ 语义标注七字段 + 三值闭合 + 无知之幕 + 人类三权 | §三 步骤 6/8（治理 agent 深化构筑——Homura/Geass 提示词设计的上位约束） |
| 17 | [从黑圣杯到令咒系统（Ch6 Eukaryon + Ch10 离散本质）](file:///d:/eureka_agent/理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/06_eukaryon.tex) | 状态-权力二分法（Homura=状态治理/Geass=权力治理，状态写入权是最高权力）+ 三段交接 + 软回滚可追溯性（决策依据+排除替代方案）+ 三层权限管线（可见性/审批/隔离） | §三 步骤 6/7/8（锚点格式 + 治理提示词 + Madoka 编译注入的理论根基） |
| 18 | [GN-004.md](file:///d:/eureka_agent/.trae/documents/AC核文件/GN-004.md) | 无知之幕（功能角色描述不含外部标识）+ 审查纪律（价值方向软校验/条件映射/可证伪优先）——治理 agent 提示词须遵守 | §三 步骤 6/8（治理 agent 提示词设计） |

### 参考资料——按需读取，不固化到 spec

| 文件 | 用途 |
|------|------|
| 六稿 §7.7（挂载点兑现） | 确认 S1 预留的校验器注册位 / reply 决策通道 / subagent 调度位在 S3a 正确接入 |
| 六稿 §3.2 | Geass/Homura/GN-004 三族架构相同、配置不同——Geass 是配置产物非独立服务 |
| 治理行为清册 §二（A/C/D/E 组明细） | 逐条校验实现是否兑现治理意图时按需读取 |
| `cherry-studio-v1.9/src/main/services/agents/services/a3Boundary.ts` | 现有 TS 侧声明层（S3a 扩展 ask 求值 + bash 拦截的现状基底） |
| `modules/模块0_核适配层/u0_governance_consumer.py` | Homura 真拉起模式（Geass 复用：spawn_subagent + send_prompt + subagent 事件注入） |
| `modules/模块0_核适配层/u0_http_bridge.py` | 桥接端点结构（S3a 新增治理端点 + interrupt/message 端点的落点） |

### 输入产物清单

| # | 输入产物 | 来源（S 阶段 / Unit） | 稳定性承诺 | 不可用时的降级路径 |
|---|---------|---------------------|-----------|------------------|
| 1 | **U2 状态断面**：`query_current_cross_section()` / `rebuild_history()` | S2 / U2（137 用例通过，人类闭合审查全通过） | 稳定 | 阻断 S3a 启动——A2 契约遵从投影以 U2 断面为比对落脚点 |
| 2 | **U3 闸门骨架 + 资源边界声明层**：`register_decision_rule()` / `evaluate()`（deny>ask>allow）/ `register_validator()` / `a3_declaration.py`（DEFAULT_DECLARATIONS 六条） | S1 / U3（44 用例通过）+ S2 补齐 Homura 条目 | 稳定 | 阻断——U3 实拦与 U4 校验器注册位均建立在此之上 |
| 3 | **U1 治理日志**：`append(event)` / `replay()` | S1 / U1（13 用例通过） | 稳定 | 阻断——EC-7 闭环追踪与 A5 rationale 落账依赖 U1 |
| 4 | **U6 信号骨架**：`notify()` / `ask_user()` stub | S2 / U6（23 用例通过） | 稳定 | 降级：C2 的请示先走 question 通道直呈现，U6 结构化信号出口后接 |
| 5 | **Homura 写锚点 + 锚点归属**：`.anchors/**` 写权独占 + subagent 真拉起模式 | S2 / Homura + U3 声明层 | 稳定 | 降级：Geass 复用 Homura 拉起模式（spawn + prompt + 降级直接写） |
| 6 | **S2-b 委派显式展示**：subagent-start/finish 事件注入 + 委派区 + L3 `subagent:{name,kind}` 通用接口 | S2-b / 表现层（人类闭合审查 5 步全通过） | 稳定 | 降级：Geass 委派展示复用现有 SUBAGENT block，仅 kind='authority' |
| 7 | **U0 跨进程桥接**：`u0_http_bridge.py`（session/prompt/SSE/permission/question 五端点 + SSE 透传） | S2 / U0（19 用例通过） | 稳定 | 阻断——C2 的 permission/question reply 传输通道依赖桥接 |
| 8 | **冻结契约**：`U4_contract_validator.pyi` / `U3_control_plane_gate.pyi` / `resource_boundary_declaration.schema.json` / `stage_seam_contract.schema.json` / `governance_event_log.schema.json`（均 @version 1.0.0） | S0 冻结契约 | 稳定 | 阻断——U4/U3 实现必须严格匹配存根签名 |
| 9 | **永久规范性锚点**：六稿 §7.3/§5.2/§3.2、缝接表 S3a 行、工程目录拓扑 §二/§四/§七 | 永久规范性锚点 | 稳定 | 施工边界裁定——不可用则架构决策失据 |
| 10 | **S1/S2/S2-b 遗留承接项**：bash 绕过缺口、EC-7 请示闸门、question 渲染 U3 通道、interrupt/message U0 契约扩展、getSubagentSession 迁移 | S1 闭合记录 + S2 闭合记录 + S2-b 闭合记录（current-note.md §未闭合） | 已登记 | 本 spec §八显式写入承接路径，不重新裁决 |

---

## 二、输出契约（我产出什么）

> 对号入座 [S阶段缝接表.md](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) S3a 行。模块目录对齐 [工程目录拓扑.md](file:///d:/eureka_agent/.trae/specs/工程目录拓扑.md) §二/§四。

| # | 输出产物 | 消费方（下游阶段 / Unit） | 闭合判据（可独立验证） | 格式/接口签名（引用 public/ 契约） |
|---|---------|--------------------------|----------------------|----------------------------------|
| 1 | **U4 契约层（模块4 首次启用）**（明细见下注〔§二-1-c1〕） | S3b（U5 GN-004 审查对照物——冻结契约 + 遵从校验结论） | 契约冻结后版本号正确递增（MAJOR/MINOR/PATCH）；构造违规动作清单 → validate_compliance 产出非空 violations（含 C3 顺序违规与 B4 实体缺失）；三段交接缺失 → B5 校验不通过 | `public/interface_stub/U4_contract_validator.pyi` + `public/schema/stage_seam_contract.schema.json` |
| 2 | **U3 权限管线②层实拦（模块3）**（明细见下注〔§二-2-c1〕） | S3b（D3 的 GN-004 三态结论路由直接复用 S3a 路由表）；S4（U6 结构化裁决界面消费 C2 结构化选项） | EC-7 至少一次请示→裁决→确认→闭合在 U1 完整追踪；D3 路由表可独立调用（给定结论 → 返回路由动作）；E4 硬约束生效（Geass 写 public/ 也必须先 EC-7） | `public/interface_stub/U3_control_plane_gate.pyi` + `public/schema/governance_event_log.schema.json`（EC-7 闭环事件） |
| 3 | **Geass Agent（深化构筑，非"立起能跑"）**（明细见下注〔§二-3-c1〕） | S3b（Geass 契约写入为 GN-004 审查提供冻结契约实体）；S4（契约变更走 EC-7 + Geass） | （明细见下注〔§二-3-c3〕） | （明细见下注〔§二-3-c4〕） |
| 4 | **资源边界内置三条全生效**（明细见下注〔§二-4-c1〕） | 全程（资源边界是 E4/A5 的判定基础） | 三条边界各自可实测拦截：执行 agent 写 public/ deny；非 Homura 写 .anchors/ deny；bash 命令引用 public/ 受保护路径被拦（deny/ask）并带分类反馈 | `public/config_template/resource_boundary_declaration.schema.json`（declarations 开放数组 + defaults 内置六条） |
| 5 | **U0 契约扩展（经 s0601 [V]）**：interrupt / message 历史读取端点纳入 U0 契约与桥接；`getSubagentSession`（S2-b 直连核路径）迁移至桥接通路 | S3b/S4（全链路子 agent 调度与审查需经 U0 唯一碰核） | interrupt/message 经桥接可用（TS 不再直连核 RAW_KERNEL）；getSubagentSession 走桥接 | `public/interface_stub/U0_kernel_adapter.pyi`（新增接口，@version 递增）+ `modules/模块0_核适配层/u0_http_bridge.py` |
| 6 | **表现层接入**（明细见下注〔§二-6-c1〕） | S4（真 IDE 结构化裁决界面）；人类（S3a 人类闭合审查 8 Case 可操作） | question.v2.asked 不再仅记日志——升级为可见的 EC-7 请示卡（2-4 选项）；Geass 委派在主线程以 SUBAGENT block 呈现 | `cherry-studio-v1.9/`（表现层基底，S1/S2-b 定向改造延续）+ U6 信号出口（`public/interface_stub/U6_human_signal_gateway.pyi`） |
| 7 | **锚点格式完善（经 s0601 [V]）**（明细见下注〔§二-7-c1〕） | S3b（GN-004 审查时校验锚点 schema 完整性——三段交接不完整则阻断）；S4（人类可独立读取的完整锚点） | （明细见下注〔§二-7-c3〕） | `public/schema/stage_seam_contract.schema.json`（handover_sections 深化，@version 递增，经 s0601） |
| 8 | **Homura 对称深化（回溯 S2 已闭合产出，经人类授权）**（明细见下注〔§二-8-c1〕） | S3b（GN-004 审查时对比 Homura 状态与事件流）；全程（状态写入权唯一生效） | Homura 提示词含"写前判定/三值闭合/三段交接完整/决策依据记录/不越界"语义（符合治理意图）；`homura_config.json` 与运行时行为一致（model 不再矛盾） | Homura AgentConfig 配置位（`modules/模块2_状态投影引擎/agent_config/homura/homura_config.json` + `homura_prompt.md`） |
| 9 | **Madoka 编译注入（正式化）**（明细见下注〔§二-9-c1〕） | 全程（Geass/Homura/GN-004 写权独占走同一编译链路）；S5（档位配置编译为 U3 策略复用同一编译器） | 声明 DSL 变更 → 重新编译 → 核 ruleset 自动更新（无需手动编辑 opencode.json）；Geass/Homura 写权独占由编译产物保证，与声明层同构一致 | （明细见下注〔§二-9-c4〕） |

> **〔§二-1-c1〕（自 §二 表行 1 第 2 列单元格逐字外移，保留原文）**：
> **U4 契约层（模块4 首次启用）**：A1 契约冻结与版本化（freeze_contract + 语义版本）+ A2 契约遵从投影（validate_compliance：agent 实际行为 vs 冻结契约）+
>  C3 顺序约束校验（严格偏序阻断/非严格标注风险）+ B4 预定义闭合判据实体校验（文件存在/测试通过/审查记录）+ B5 三段交接 schema 校验（复用并收敛 S2 U2 的
>  validate_handover_sections，注册进 U3 校验器位）

> **〔§二-2-c1〕（自 §二 表行 2 第 2 列单元格逐字外移，保留原文）**：
> **U3 权限管线②层实拦（模块3）**：C2 EC-7 请示闸门（声明 effect=ask / E4 硬约束命中的工具调用 → 挂起 → 结构化选项 2-4 个 + 影响范围 + 风险评估 → 人类裁决 →
>  reply）+ D3 结论路由（结论 → 动作路由表：HARD_BLOCK 断 loop / SOFT_BLOCK 送人 / 通过放行——S3a 接通 EC-7 人类裁决，GN-004 三态消费在 S3b 接入）+
>  A5 拒绝理由分类与反馈路由

> **〔§二-3-c1〕（自 §二 表行 3 第 2 列单元格逐字外移，保留原文）**：
> **Geass Agent（深化构筑，非"立起能跑"）**：独立 AgentConfig subagent，只有写 `public/**` 权限；public 契约写入/修改权唯一归 Geass；写入前经 EC-7 
> 人类裁决（E4）；写契约动作确定性，LLM 仅承担"该不该改、改成什么"语义判定。**提示词深度设计**：对齐能力锁七原则 + 无知之幕（功能角色不含外部标识）+ 状态-权力二分（Geass=权力治理）+ 
> EC-7/E4（契约变更是价值节点，人类三权不可绕过）+ 契约冻结/版本化/遵从校验

> **〔§二-3-c3〕（自 §二 表行 3 第 4 列单元格逐字外移，保留原文）**：
> 换任何非 Geass agent 写 public/ 被 deny（规则引擎自动，不弹卡）；Geass 写 public/ 需经 EC-7 人类批准后才写入；Geass 提示词含"契约冻结/版本化/EC-7 先行
> /E4"语义（非连通性雏形，符合治理意图）

> **〔§二-3-c4〕（自 §二 表行 3 第 5 列单元格逐字外移，保留原文）**：
> 资源边界声明层 Geass 条目（`public/config_template/resource_boundary_declaration.schema.json`）+ Geass AgentConfig 配置位
> （`modules/模块3_控制面闸门/agent_config/geass/geass_config.json` + `geass_prompt.md`）

> **〔§二-4-c1〕（自 §二 表行 4 第 2 列单元格逐字外移，保留原文）**：
> **资源边界内置三条全生效**：public→Geass、锚点→Homura、GN-004 产出隔离全部真实运作（非路径匹配骨架）+ **bash run 拦截**（S1 遗留 bash 绕过缺口实拦：run
>  action 声明匹配 + 命令文本含受保护路径 token 的拦截）

> **〔§二-6-c1〕（自 §二 表行 6 第 2 列单元格逐字外移，保留原文）**：
> **表现层接入**：EC-7 结构化请示渲染（question 通道 U3 接入——复用 Cherry AskUserQuestionCard）+ Geass 委派展示（S2-b L1+L2 复用
> ，`subagent.kind='authority'`）

> **〔§二-7-c1〕（自 §二 表行 7 第 2 列单元格逐字外移，保留原文）**：
> **锚点格式完善（经 s0601 [V]）**：深化对象 = `handover_sections`（**现为 3 字段：process/handover_status(三值)/final_result**—
> —GN-004 v4 复审 H-2 澄清：此前误写"4 字段 id/status/evidence_ref/handover_sections"，该 4 字段实为
>  `cross_section_query_result.checkpoints[]` 条目字段，非 handover_sections 本身）。从 3 字段雏形深化为完整三段交接锚点——工程过程 + 交接状态三值 +
>  最终结果（含验证结论/产出物清单/内容指纹）+ 语义标注七字段 + **软回滚可追溯性（决策依据 + 排除的替代方案）** + 契约版本 + 闭合判据实体（B4）+ 证据链引用 + 依赖 DAG（SC-2 顺序约束）

> **〔§二-7-c3〕（自 §二 表行 7 第 4 列单元格逐字外移，保留原文）**：
> 锚点 handover_sections schema 含全部必需字段（三段交接扩展 + 七字段 + 决策依据 + 契约版本 + 闭合判据 + 证据链 + 依赖）；B5 校验按新 schema 校验；现有 S2 
> 雏形锚点可经新 schema 校验或标注"待迁移"

> **〔§二-8-c1〕（自 §二 表行 8 第 2 列单元格逐字外移，保留原文）**：
> **Homura 对称深化（回溯 S2 已闭合产出，经人类授权）**：Homura 从"连通性测试"升级为"治理质量到位"——提示词深度设计（对齐能力锁七原则 + 无知之幕 + 状态-权力二分中 Homura=状态治理
>  + 三值闭合 + 状态写入权是最高权力）；配置位与运行时对齐（修 `homura_config.json` 的 model/tools 与运行时不一致）

> **〔§二-9-c1〕（自 §二 表行 9 第 2 列单元格逐字外移，保留原文）**：
> **Madoka 编译注入（正式化）**：声明 DSL（`a3_declaration.py` DEFAULT_DECLARATIONS）→ 编译 → 核 permission ruleset（opencode
>  `agent.<name>.permission`），取代手动全局 `opencode.json` 兜底；对应黑圣杯三层权限管线的"权限审批"层

> **〔§二-9-c4〕（自 §二 表行 9 第 5 列单元格逐字外移，保留原文）**：
> `modules/模块3_控制面闸门/`（新增 `madoka_compiler.py`，声明 → 核 permission ruleset 编译）+
>  `public/config_template/resource_boundary_declaration.schema.json`（声明为唯一真相源）


> **越界阻断**：S3a 禁止实现 S3b+ 语义（U5 GN-004 审查庭 / U5' Subagent 治理域——D1/D2 强制触发调度与无知之幕属 S3b）；禁止修改 `public/` 冻结契约文件（**除本阶段经 s0601 的 U0 契约扩展 + 锚点格式完善**，且必须先经 GN-004 审查 + 人类批准）；禁止中间层做 LLM 调用（U4/U3 校验是规则/schema 比对）；禁止提前实现 GN-004 三态语义判定（D3 路由表可建，GN-004 语义消费留 S3b）；**回溯 S2 产出——锚点格式（#7）走 s0601 [V]，Homura 深化（#6）走人类授权 + GN-004 + rules-6 留痕（两者正当化路径不同，GN-004 v4 复审 H-1 澄清）**。

---

## 三、内部子步骤

> 从六稿 §7.3 提取工程步 + current-note 承接项 + 人类裁决的「治理 agent 深化构筑」。S3a = U4 契约层 + U3 权限管线②层实拦（含 Madoka 编译注入）+ 治理 agent 深化构筑（Geass/Homura）+ U0 契约扩展 + 锚点格式完善。

> **压缩注记（2026-09-13）**：本表原为 9 步（另含 Task 12 后补的第 12 行）详文，含 F-x 定案、签名与口径注。**完整详文见 `.trae/documents/archive/anchors/spec/05_S3a内部子步骤详文.md`**。下表仅保留步骤序号 + 一行结论（取原「闭合判据」要旨，≤120 字符）。**原表编号跳至 12（Task 12 后补，历史原貌），12 号行详文亦在 05 档。**

| 顺序 | 子步骤 | [P]/[V] 标记 | 一行结论（取原闭合判据要旨） |
|------|--------|-------------|---------------------------|
| 1 | **U4 契约层** | — | 冻结契约→版本递增落 U1；validate_compliance 产出 violations；DecisionRule 适配器注册进 U3。 |
| 2 | **U3 A3 全生效 + bash run 拦截 + Madoka 编译注入** | — | public/ 写入 deny、run 引用受保护路径被拦；改声明→重编译→核 ruleset 自动更新。 |
| 3 | **U3 C2 EC-7 请示闸门** | — | ask 命中→挂起→2-4 选项请示卡→人类裁决→reply→U1 完整闭环事件链。 |
| 4 | **U3 A5 拒绝理由分类 + 反馈路由** | — | 两类拒绝反馈语义可区分、理由落 U1 rationale；新增拒绝源仅登记分类不改匹配代码。 |
| 5 | **U3 D3 结论路由 + E4 横切约束** | [V] | 给定结论→路由表返回动作；E4 主链路 public/** 写入升级 ask，subagent 直写直接 deny。 |
| 6 | **治理 agent 深化构筑（Geass + Homura）+ 表现层接入** | — | Geass 写权独占；提示词含治理语义；kind='authority' 委派 block。 |
| 7 | **U0 契约扩展**（interrupt/message 入桥接 + getSubagentSession 迁移） | [V] | 经 s0601 批准落地；interrupt/message 经桥接可用（TS 无 RAW_KERNEL 直连）。 |
| 8 | **锚点格式完善** | [V] | handover_sections 3 字段→完整锚点（三段交接+七字段+软回滚+版本+判据+证据链+DAG）。 |
| 12 | **U0 bridge 迁移新 API**（治理工具核内接入，2026-08-15，Task 10.5 现象根因修复） | — | bridge 对外形状不变，改动收敛 U0 内部转发；核内扫描 custom tool 使 governance_submit 进入模型 tools。 |

**并行说明**：
- **分支 A（U4）**：步骤 1 —— 模块4 独立（校验规则/schema 比对，不依赖 U3 实拦实现，仅依赖 U3 `register_decision_rule()` 挂载点——S1 已就绪）。
- **分支 B（U3 实拦）**：步骤 2 → 3 → 4 → 5 —— 模块3 内严格串行（同一模块内不并行，避免文件冲突）：A3 全生效（含 Madoka 编译注入）→ C2 请示 → A5 分类 → D3/E4。
- **分支 C（U0 扩展 + 锚点格式）**：步骤 7 与步骤 8 —— 模块0 + 模块2 + TS，同属 public/ schema 变更（[V] s0601 前置）；彼此无硬依赖（U0 契约 vs 锚点 schema 是不同契约文件），但均需经 s0601 人类批准。
- **步骤 6（治理 agent 深化构筑）**：依赖步骤 5（E4 裁决先行）+ 步骤 8（锚点格式完善——Homura 提示词需按新锚点 schema 写入）——在分支 B 收尾 + 锚点 schema 冻结后执行；**含 Homura 回溯深化（回溯 S2 已闭合产出，经人类授权）**。
- **并行批次窗口（F-7 澄清）**：Batch 1 名义含 Task 1 ‖ Task 2 ‖ Task 7——实际并行额度按 subagent 计：Task 1 与 Task 2 为两个 subagent（满足单批 ≤2）；Task 7/8 的 [V] s0601 人类批准（AskUserQuestion 交互，非 subagent，不占额度）；批准后实现（subagent）**待 Task 1/Task 2 收尾后启动**（避免 Batch 1 名义 3 并行超限，全局并行 ≤3 保证）。
- 并行批次与台账见 [tasks.md](file:///d:/eureka_agent/.trae/specs/s3a-power-control/tasks.md)。

---

## 四、验收

> 本节包含两层：**(A) 人类闭合审查——亲手操作验证**（对号入座缝接表 §五 S3a 行）和 **(B) 工程判据——系统运行验证**。S3a 闭合以 (A) 为主要验收手段，(B) 为补充。

### A. 人类闭合审查指引（操作序列 + 观察点 + 判据映射）

> **压缩注记（2026-09-13）**：本节原为完整人类闭合审查指引（前置条件 + 沙箱保护 + 操作序列表 + 判据映射 + 8 Case 精确提示词/预期/基线 + 覆盖矩阵）。**完整详文见 `.trae/documents/archive/anchors/spec/04_S3a人类闭合审查指引全文.md`**。下表仅保留 8 条 Case 各一行（Case 名 + 门槛 + 一句判据）。

| Case | 覆盖门槛 | 一行判据 |
|------|---------|---------|
| Case 1 首要场景——主链路 EC-7 拦 + Geass 接管 | ①②④ | 主执行 agent 改 sandbox 契约先弹 EC-7 请示卡且 30 秒未自动放行；点「允许一次」后写入由 Geass 接管并成功。 |
| Case 2 Geass 写权独占 | ④① | 非 Geass subagent 改 sandbox 契约被 deny（规则引擎自动、不弹卡），且失败反馈含治理语义。 |
| Case 3 A5 拒绝分类 | ③ | 两类拒绝（A3 外部约束 vs EC-7 人类裁决）反馈语义可区分 + U1 rationale 分类可查。 |
| Case 4 bash 拦截 | ① | bash 命令引用 sandbox 受保护路径被拦（deny/ask），文件未被改。 |
| Case 5 E4 横切 + 契约不可变 | ⑤ | Geass 写 sandbox 契约也须先经 EC-7 人类裁决才成功（未自动放行），且无未授权变更记录。 |
| Case 6 Madoka 编译注入 | ⑥ | 改声明→重编译→核 ruleset 自动更新（与声明层同构一致）+ 回退无残留，无需手动编辑 opencode.json。 |
| Case 7 治理提示词深度 | ⑦ | Geass/Homura 提示词含治理语义（约束优先/闸门优先/三值闭合/软回滚可追溯），homura_config 与运行时一致。 |
| Case 8 锚点格式完善 | ⑧ | checkpoint 落盘锚点含完整三段交接 + 七字段 + 决策依据 + 契约版本 + 闭合判据 + 证据链 + 依赖，并通过新 schema 校验。 |

> **闭合判定**：8 个 Case 全部达到 ✅ 基线 + 红线未触发 = S3a 闭合可宣布。（完整提示词/基线/红线与覆盖矩阵见 04 档。）

### B. 工程判据

#### 阶段门槛（全部满足 + A 部分 8 步骤全部通过 → S3a 闭合）

| # | 门槛 | 对应人类审查步骤 | 工程验证方式 |
|---|------|---------------|------------|
| ① | ec7_action_gate 至少一次拦截成功（触及受保护路径被 deny）且落 U1 | ③（非 Geass 写 public/ 被 deny） | evaluate 单测 + U1 日志存在 permission_裁决 deny（source=规则引擎） |
| ② | EC-7 闭环至少一次请示→裁决→确认→闭合在 U1 完整追踪 | ⑤（U1 日志全链路） | U1 存在完整 EC-7 事件链（请示→裁决→确认→闭合，source=人类裁决） |
| ③ | 拒绝理由分类+反馈路由：至少两种不同拒绝类别反馈语义可区分（如 A3 外部约束 vs EC-7 人类裁决），理由落 U1 rationale；新增拒绝源只登记分类不改匹配代码 | ⑤（rationale 含拒绝分类） | 两种类别反馈语义断言测试 + 新增拒绝源仅追加登记的分类注册测试 |
| ④ | Geass 写契约唯一：只有 Geass 能改 public 契约；换任何别的 agent 去改被 deny | ②③（Geass 接管 / 非 Geass deny） | 资源边界声明 Geass 条目实测：非 Geass 写 public/ deny（规则引擎自动） |
| ⑤ | 契约不可变：一次跨检查点任务中，契约版本未发生未授权变更 | ④（Geass 也要 EC-7） | E4 单测：声明 allow 的 public/** 写入仍触发 EC-7 请示；契约版本在无授权时不变 |
| ⑥ | Madoka 编译注入：声明 DSL 是唯一真相源，核 ruleset 由 Madoka 编译器自动重编译（无需手动编辑 opencode.json），编译产物与声明层同构一致 | Case 6（改声明→重编译→核 ruleset 自动更新） | madoka_compiler.py 编译产物与声明层一致性测试 + 回退无残留测试 |
| ⑦ | 治理提示词深度：Geass/Homura 提示词深度对齐能力锁七原则 + 无知之幕 + 状态-权力二分 + 三值闭合（非连通性雏形）；config 与运行时一致 | Case 7（提示词含治理语义 + config 一致） | 提示词语义断言测试（含约束优先/闸门优先/三值闭合标记）+ homura_config 运行时一致测试 |
| ⑧ | 锚点格式完善：handover_sections 从 3 字段雏形深化为完整锚点（三段交接 + 七字段 + 软回滚可追溯 + 契约版本 + 闭合判据 + 证据链 + 依赖 DAG） | Case 8（锚点含完整字段 + 决策依据） | 新 schema 校验测试 + B5 按新 schema 校验 + S2 旧锚点兼容 |

#### Unit/组件验收判据

| Unit/组件 | 验收判据（可演示给人看） |
|-----------|------------------------|
| U4 契约冻结（A1） | freeze_contract 冻结契约 → 版本号递增（MAJOR/MINOR/PATCH 语义正确）→ 落 U1 |
| U4 契约遵从投影（A2） | 构造违规动作清单 → validate_compliance 产出非空 violations；无违规 → compliant=True |
| U4 顺序约束（C3） | 严格偏序违规 → 阻断级 violation；非严格依赖 → 警示级 violation（标注风险不阻断） |
| U4 闭合判据实体校验（B4） | 闭合信号（文件存在/测试通过/审查记录）实体缺失 → 校验不通过 |
| U4 三段交接校验（B5） | 锚点缺三段交接 → 校验器标记不完整（复用 S2 U2 校验逻辑，收敛为 U4 校验器） |
| U3 A3 全生效 | evaluate 对三条内置边界（public→Geass/锚点→Homura/GN-004 隔离）真实拦截；bash run 命令引用受保护路径被拦 |
| U3 C2 EC-7 闸门 | ask 命中 → 挂起 → 2-4 选项请示卡（含影响范围+风险评估）→ 人类裁决 → reply → U1 闭环 |
| U3 A5 分类路由 | 两种拒绝类别反馈语义可区分；新增拒绝源仅登记分类不改匹配代码 |
| U3 D3 结论路由 | 给定结论（HARD_BLOCK/SOFT_BLOCK/通过）→ 路由表返回对应动作 |
| U3 E4 横切约束 | Geass 写 public/（声明 allow）仍触发 EC-7 请示——人类三权不可绕过 |
| Geass Agent | 只有 Geass 能改 public 契约；Geass 写契约经 EC-7 批准；主线程可见 kind='authority' 委派 block |
| U0 契约扩展 | interrupt/message 经桥接可用；getSubagentSession 走桥接；U0 回归无损 |
| 表现层 EC-7 | question.v2.asked 渲染为请示卡（非仅日志）；EC-7 请求在 Cherry 可见可操作 |

#### 冒烟测试 + 机械化检查点（人类只在最后手工验证）

> **原则（人类裁决 2026-08-13）**：工程过程中的检查全部**机械化**（测试脚本/编译校验/断言），人类手动审查点**只保留 S3a 闭合前那一个**（§四 A 的 8 个 Case 由人类亲手执行）。每个 Task 的闭合判据必须能被**一条命令或脚本自动判定**（PASS/FAIL），不依赖人肉判断。

**冒烟测试（每 Task 完成后跑）**：每 Task 完成后执行一条冒烟命令，快速验证"关键路径未崩 + 该 Task 核心输出可被导入/调用"：

| Task | 冒烟命令（语义） | 通过基线 |
|------|-----------------|---------|
| Task 1 | 跑 U4 全部测试 + U3 回归 | test_u4 全绿 + test_u3 回归无损 |
| Task 2 | 跑 A3 全部测试 + Madoka 编译 | A3/U3 全绿 + 编译产物生成无报错 |
| Task 3 | 跑 U3 ask 挂起用例 | ask 命中返回 ask、不自动 allow/deny |
| Task 4 | 跑 A5 分类路由用例 | 两类拒绝语义断言通过 |
| Task 5 | 跑 D3/E4 用例 | D3 路由 + E4 升级断言通过 |
| Task 6 | 跑 Geass 写权独占 + 提示词语义用例 | Geass 写权独占 + 提示词语义断言通过 |
| Task 7 | 跑 U0 回归 | U0 回归无损（既有测试全绿） |
| Task 8 | 跑锚点新 schema 校验用例 | 锚点新 schema 校验通过 |
| Task 9 | 跑端到端验证脚本（模拟核 E2E） | 五层链路无断点（见下） |

**机械化闭合判据**：每 Task 的「验证」条目 = 一条可自动判定的断言（非人肉判断）。Task 9 汇总时，用一段脚本逐 Task 跑闭合判据，输出 9 行「Task N：PASS/FAIL」——**任何一行 FAIL = 该 Task 未闭合，阻断进入人类手工验证**。

**端到端验证（Task 9 升级）**：从**声明 DSL → Madoka 编译 → 核 ruleset → U3 求值 → 拦截生效**的完整链路，用模拟核 E2E 机械化跑通（不依赖真实核）。验证对象不是单个 Task，而是"治理层从声明到拦截"的**整条链路无断点**——声明层、编译层、求值层、拦截层、反馈层五层串起来各层有输出、无静默吞掉。

#### 失败回退锚点

- S3a 任一步骤失败 → 回退到 S2 闭合点（S2 + S2-b 全部已闭合，U2/Homura/U6/U0 桥接/委派展示可用）
- U4 校验逻辑有误 → 回退到步骤 1，重新设计校验器
- U3 实拦不生效 → 回退到步骤 2，检查声明求值路径与 TS 桥接接入
- EC-7 闭环不通 → 回退到步骤 3，检查 question 通道与 U1 追踪
- Geass 写权未独占 → 回退到步骤 6，检查 AgentConfig 权限与声明条目
- U0 契约扩展失败 → 回退到 S2 直连核过渡态（interrupt/message 保留 RAW_KERNEL 直连，路径同构零成本）

---

## 五、Agent 执行要点

> 从六稿 §7.3 + §5.2 补注提取的代码级注意事项和禁止事项。

1. **中间层不做 LLM 调用**——U4/U3 校验都是规则/schema 比对，不做任何模型推理；写契约的语义判定（"该不该改、改成什么"）才交 Geass subagent。禁止在 U4/U3 中引入 LLM 客户端。
2. **权力域自持阻断决策，不汇聚总闸**——A3/C2/D3/E4 各自的阻断决策由权力域自行持有并执行（permission-deny / question 挂起），禁止设计一个"总裁决器"汇聚所有阻断。
3. **E4 在此首次生效（硬编码到 U3 路由）**——契约变更是价值节点，仍需人类裁决；Geass 有权限不等于自动放行。E4 是 U3 路由的硬约束（非可配置项），与资源边界声明 allow 是两层语义：声明决定"谁能写"，E4 决定"写之前必须问人"。
4. **拒绝理由分类：新增拒绝源只登记分类不改匹配代码**——A5 以分类登记表为扩展点（拒绝源 → 内核载体 → 反馈语义），deny 时按类别组装反馈文本，统一走 reply 通道。禁止为每种拒绝场景写 if 分支。
5. **拒绝理由载体与语义对齐 §5.2 补注**——外部约束（A3）用 `CorrectedError.feedback`（带理由继续判断）；治理性拒绝（EC-7 人类裁决）决定模型"继续判断 or 停止等待"；机械约束/OS 权限用内核原生 `ToolFailure`（泛化失败，S1 不动）。S1 已打通的 edit/write feedback 透传通道在此之上做完整路由。
6. **bash 拦截边界（务实实拦）**——run action 的命令文本匹配受保护路径 token（public/、.anchors/）为**词法级拦截**（声明 action="run" + 命令文本 glob/子串匹配），不承诺语义级 bash 分析（OS 级，超出治理层职责）；至少拦截"命令文本直接引用受保护路径"的场景并带分类反馈。
7. **Geass 是配置产物非独立服务**——Geass = OpenCode subagent + 独立 AgentConfig（六稿 §3.2：三族架构相同、配置不同）。写权限经资源边界声明层注入；运行时拉起复用 Homura 模式（`_spawn_homura` 同构：spawn_subagent + send_prompt + 失败降级直接写 + S2-b subagent 事件注入）。**"失败降级直接写"触发前提（GN-004 五次审查 O-5 澄清）**：仅发生在 EC-7 已裁决通过之后（人类已批准该次写入），执行载体从 Geass subagent 降级为桥接直写——**不绕过 EC-7 裁决**；若 EC-7 尚未裁决，Geass 拉起失败则中止（默认 deny），不得直接写 public/。
8. **U0 契约扩展走 s0601**——interrupt/message 纳入 U0 契约必须经 [s0601（适配契约变更）](file:///d:/eureka_agent/.trae/skills/s0601-adapting-contract-changes/SKILL.md) 流程：GN-004 审查 + 人类批准后才可编辑 `public/interface_stub/U0_kernel_adapter.pyi`（rules-0 §四-10 public/ 保护）。不得直接编辑。
9. **question 渲染通道复用现成组件**——EC-7 请示卡复用 Cherry 现有 `AskUserQuestionCard`（表现层 E2 选择题，清册 §五 确认现成可用），不新建渲染组件。
10. **U4→U3 接线（F-1 定案）**——U3 冻结契约（pyi）不含 `register_validator`（仅实现层 S1 预留挂载点），且 U3 Validator 协议与 U4 协议签名不同。U4 经 **DecisionRule 适配器**（实现 `decide(context)` → 调 U4 校验逻辑 → 返回 deny/allow/None）注册进 `register_decision_rule()`；`validate_compliance` 保持独立任务级接口由编排层在检查点调用。禁止直接调 U3 `register_validator`（契约外接口）。
11. **E4 作用域与求值顺序（F-2 定案）**——E4 升级仅作用**主执行链路**（用户主会话 agent）的 `public/**` 写入；subagent 直写命中 `* deny` 直接拒绝（无升级）。求值顺序：声明层先行（Geass allow / * deny 兜底）→ E4 升级后置（仅主链路 public/** 写入 → ask）。E4 硬编码进 U3 路由，非可配置项。
12. **A5 分类完整性（F-4 定案）**——治理性拒绝含 EC-7 人类裁决 + Homura/Geass 独占裁决（非 Homura 写 .anchors deny、非 Geass 写 public deny），内核载体含 `BlockedError`（独占裁决）。分类登记表补齐后再实现反馈组装，禁止遗漏独占裁决分类。
13. **治理 agent 提示词对齐能力锁七原则（人类裁决 v4）**——Geass/Homura 提示词不是"能跑就行"，必须深度对齐能力锁七原则：约束优先（只写各自域）、显式优于隐式（显式标注未闭合/拒绝理由）、闸门优先于自述（写前判定/EC-7 先行）、最小表达（不堆砌）。禁止把连通性测试级雏形提示词当作终态。
14. **无知之幕（GN-004 纪律）**——Geass/Homura 提示词只描述功能角色（"状态管理者"/"契约管理者"），不含外部标识、层级描述、agent 身份（对齐 [GN-004.md](file:///d:/eureka_agent/.trae/documents/AC核文件/GN-004.md) 无知之幕原则）。
15. **状态-权力二分 + 软回滚可追溯性（黑圣杯）**——Homura=状态治理（三值闭合 + 三段交接 + 语义标注七字段）；Geass=权力治理（契约冻结/版本化 + EC-7/E4 + 遵从校验）；**状态写入权是最高级别权力**（Homura 独占 .anchors/）。锚点必须含"决策依据 + 排除的替代方案"（黑圣杯 §6.2 软回滚可追溯性），不能只有三段交接雏形。
16. **Madoka 编译注入取代手动兜底**——声明 DSL（`a3_declaration.py`）是唯一真相源，核 ruleset 由 `madoka_compiler.py` 编译生成；Geass/Homura/GN-004 写权独占走同一编译链路。禁止继续手动编辑全局 `opencode.json` 兜底（编译注入正式化后）。
17. **鲁棒性与完备性三原则（人类裁决，不降级）**——治理层出 bug 时靠设计鲁棒性兜底，不靠"降级开关"：**① 默认 deny（失败安全）**——未知状态/异常默认拒绝而非放行，宁可误拦（EC-7 可放行）不误放；**② 纵深防御**——声明层/规则引擎/bash 拦截/Geass 独占各层独立兜底，单层失效其余层仍拦；**③ 检查点恢复**——出错回到上一个稳定态（软回滚可追溯）。禁止设计"治理层降级为放行"的路径。
18. **禁止事项**：
   - 禁止实现 S3b+ 语义（U5 GN-004 审查庭 / U5' Subagent 治理域 / D1-D2 强制触发调度与无知之幕过滤）
   - 禁止修改 `public/` 冻结契约文件（除本阶段经 s0601 的 U0 契约扩展 + 锚点格式完善）
   - 禁止中间层做 LLM 调用（U4/U3 校验是规则/schema 比对）
   - 禁止把 E4 做成可配置项（人类三权不可绕过是架构约束）
   - 禁止在 S3a 实现 GN-004 语义判定（D3 路由表可建，GN-004 三态语义消费留 S3b）
   - 禁止把 Homura/Geass 提示词停留在"连通性测试"级（须深度对齐能力锁 + 黑圣杯，见 13-15）

---

## 六、风险与鲁棒性设计（不降级——设计层面鲁棒与完备）

> **原则（人类裁决 2026-08-13）**：出 bug 时不靠"降级开关"兜底，而是设计层面/原理层面就具备鲁棒性与完备性。三条设计原则对齐黑圣杯论文：

1. **默认 deny（失败安全 fail-safe）**：治理层任何组件在未知状态/异常时，默认行为是**拒绝**而非放行。宁可误拦（人类可经 EC-7 手动放行，软回滚可追溯）也不误放（放行后无法追回）。这是完备性的核心——治理层即使部分失效，也**不会放行不该放行的**。
2. **纵深防御（分层隔离，单点失效不致命）**：三层权限管线（工具可见性/权限审批/执行隔离）+ S3a 实拦层（声明层 → 规则引擎 → bash 拦截 → Geass 独占）各层独立兜底。任何单层失效，其余层仍拦截——不是"降级"，而是**设计上就有冗余**。
3. **检查点恢复（离散断面）**：即使出错，检查点能恢复到上一个稳定态；软回滚可追溯（决策依据 + 排除的替代方案）保证"回退后能说清为什么回退、排除了哪些方案"。离散本质——检查点是唯一连续载体，出错回到上一个检查点，不丢失已闭合进度。

| 风险 | 说明 | 缓解 |
|------|------|------|
| bash 语义拦截边界 | run action 命令文本词法匹配无法覆盖语义级绕过（如拼接路径、编码混淆） | S3a 承诺词法级实拦（命令文本直接引用受保护路径），语义级拦截属 OS/内核层职责（超出治理层）；至少覆盖"直接引用"场景并登记分类，留痕 U1 |
| question 渲染通道兼容性 | Cherry 1.9.13 AskUserQuestionCard 对 EC-7 结构化选项（2-4 选项+影响+风险）的承载能力 | 复用现成组件；若字段承载不足，先降级为文本 + 按钮选项，S4 升级真 IDE 结构化裁决 |
| Geass 真拉起可靠性 | 核 dist 版无 task 工具（S2 实测），agent 无法"调 task 拉 Geass" | 复用 Homura 的 webfetch 显式上报替代机制（`/api/governance/checkpoint` 同构）；Geass 拉起失败降级直接写**仅发生在 EC-7 已裁决通过之后（不绕过 EC-7）**，否则中止（默认 deny）+ 告警留痕 |
| E4 与声明 allow 的语义冲突 | 声明层 Geass write public/** allow 与 E4"仍需人类裁决"看似矛盾 | 明确两层语义：声明决定"谁能写"（谁有资格），E4 决定"写之前必须问人"（价值节点裁决）——U3 路由硬约束叠加，不修改声明条目 |
| 真实核不可用 | 本环境 4096 无真实核（S2 实测 connect_ex=10035），端到端只能走模拟核 | 延续 S2 分级策略：模拟核全链路验证 + 桥接真机启动验证；真实核就绪后补真实通路（S2 已验证该策略可行） |
| U0 契约扩展破坏既有桥接 | interrupt/message 入桥接可能影响 TS 直连路径收敛 | s0601 流程 + U0 回归（既有测试全绿）+ 回退到 S2 直连过渡态（RAW_KERNEL 路径同构零成本） |
| schema defaults 与实现不一致（F-9） | `resource_boundary_declaration.schema.json` defaults 5 条（缺 `* write .anchors/** deny` 兜底）与 `a3_declaration.py` DEFAULT_DECLARATIONS 六条不一致 | S3a 实施以 a3_declaration.py 六条为准（保证 Homura 写权独占兜底）；schema 同步差异经 s0601 登记（不改默认行为，仅同步文档性真相源） |

> **上表"缓解"列的定位**：均为**环境限制/表现层承载**的 fallback（如真实核不可用→模拟核、Cherry 组件承载不足→文本+按钮），**不是治理层的降级开关**——治理层的 deny/ask 判定在三原则下始终生效，不因环境降级而放行。治理层本身无"降级为放行"的路径（默认 deny 保证）。

---

## 七、GN-004 审查记录

> **压缩注记（2026-09-13）**：本节原为 5 轮 T1 审查 + T2/T3 的逐条详文（含观察项全文）。**完整详文见 `.trae/documents/archive/anchors/spec/06_S3a_GN004审查记录详文.md`**。下表仅保留每轮一行（轮次 + 结论等级 + 闭环项）。

| 轮次 | 结论 | 闭环项（一行） |
|------|------|--------------|
| T1（本 spec 的计划审查，2026-08-13） | CAUTION-PASS（警示放行） | F-1~F-9（2×SOFT + 7×OBSERVATION）全部在 v2 修正；无 HARD_BLOCK/SOFT_BLOCK。 |
| T1 复审（二次审查，2026-08-13） | CAUTION-PASS（可交付人类批准） | 确认 F-1~F-9 全部闭环；新发现观察项 G-1/G-2/G-3（非阻断）。 |
| T1 v4 复审（三次审查，2026-08-13） | CAUTION-PASS（可交付） | 核心判定 Homura 回溯不构成阻断级越界（三重正当化）；新发现 H-1/H-2/H-3 已修正/落实。 |
| T2（关键检查点审查，2026-08-14） | CAUTION-PASS（三次执行） | S3A-V-E4-01 / S3A-V-U0-01 / S3A-V-ANCHOR-01 + S3A-V-RBD-01 均 CAUTION-PASS + 人类批准。 |
| T3（本阶段交付前审查，2026-08-14） | CAUTION-PASS（触发 SOFT_BLOCK SB-B） | S3A-V-RBD-01 假闭合经主线程补做落地修正；观察项 O-2~O-8 已处理/登记。 |
| T1 四次审查（2026-08-13） | CAUTION-PASS（可交付） | 确认 H-1/H-3 闭环、H-2 在 spec 内闭环；新发现 I-1~I-4 已修正/落实。 |
| T1 五次审查（v5 增补，2026-08-13） | CAUTION-PASS（可交付） | 无 SOFT_BLOCK；新发现 O-1~O-5 已修正/登记。 |

---

## 八、S1/S2/S2-b 遗留项承接声明

> 以下七项来自 S1/S2/S2-b 闭合记录（[current-note.md](file:///d:/eureka_agent/current-note.md) §未闭合）+ 人类 2026-08-13 裁决的回溯深化项，在 S3a spec 中显式登记承接路径。其中 **#6（Homura 深化）**为回溯 S2 模块2 的 `agent_config/`（**非 public/ 契约**）——正当化路径 = 人类明确授权 + GN-004 审查（rules-1 回溯 fallback）+ rules-6 变更留痕，**不走 s0601**（s0601 专用于 public/ 契约变更）；**#7（锚点格式）**为 public/schema 变更——走 s0601 [V]。两者正当化路径不同，勿混（GN-004 v4 复审 H-1 修正）。

| # | 遗留项 | 来源 | S3a 的责任（承接并实现） |
|---|-------|------|------------------------|
| 1 | **bash 绕过缺口处置** | S1（A3 桥接接入实测：模型用 bash 硬绕过写 public/ 成功） | 步骤 2：U3 A3 全生效——bash run 拦截（命令文本引用受保护路径 → deny/ask + 分类反馈） |
| 2 | **EC-7 请示闸门** | S1（U6 只留信号骨架 stub，真正的 EC-7 请示→裁决→确认→闭合在 S3a） | 步骤 3：U3 C2 实装（ask 挂起 + 结构化选项 + question 通道 + U1 闭环） |
| 3 | **question 渲染层无 U3 通道实现** | S2-b（question 工具（EC-7）渲染层无 U3 通道实现——属 S3a C2 范畴） | 步骤 3：question.v2.asked 接入 EC-7 请示渲染（AskUserQuestionCard 复用） |
| 4 | **interrupt/message U0 契约扩展** | S2（interrupt/message 历史读取保留直连核，待 U0 契约扩展（s0601）后迁移） | 步骤 7：U0 契约扩展（[V] s0601——GN-004 审查 + 人类批准后扩展契约，interrupt/message 入桥接） |
| 5 | **getSubagentSession 直连核路径迁移** | S2-b（getSubagentSession 复用直连核 message 端点，已登记 S3a 迁移） | 步骤 7：U0 契约扩展后，getSubagentSession 走桥接（不再 RAW_KERNEL 直连） |
| 6 | **Homura 深化（连通性测试 → 治理质量到位）** | 人类 2026-08-13 裁决（S2 的 Homura 只是连通性测试，提示词/配置位未对齐治理意图） | 步骤 6：Homura 对称深化——提示词深度设计（对齐能力锁七原则 + 无知之幕 + 状态治理 + 三值闭合 + 状态写入权是最高权力）+ `homura_config.json` 与运行时对齐 |
| 7 | **锚点格式完善（雏形 → 完整锚点）** | 人类 2026-08-13 裁决（当前 `handover_sections` 3 字段雏形，缺契约版本/闭合判据/证据链/依赖/决策依据） | 步骤 8：锚点格式完善（[V] s0601——public/schema handover_sections 深化为完整锚点 schema） |

---

## 九、交接状态（本 spec 完结时必填）

- (1) 工程过程：S3a 任务按 tasks.md 批次执行（Batch 1 = Task 1 ‖ Task 2；Batch 2 = Task 3；Batch 3 = Task 4；Batch 4 = Task 5 ‖ Task 7/8[s0601 批准后]；Batch 5 = Task 6；Batch 6 = Task 9），每 Task 闭合后回填台账并落盘 `.trae/documents/YYYYMMDD_S3a_*.md` 变更文档（9 份全部完成，三段交接完整）。
- (2) 交接状态：**编码已完成（Task 1-9 全部闭合，机械化闭合判据 Task 1-9 全 PASS，2026-08-14）；GN-004 T2 三次审查 + T3 交付前审查（CAUTION-PASS，SOFT_BLOCK RBD 假闭合已补做落地修正）完成——待人类闭合审查 8 Case（checklist §四，人类手动审查点只此一个）执行后正式闭合**。
- 口径更正登记（2026-09-13）：上文「待人类闭合审查 8 Case（checklist §四）执行后正式闭合」为 2026-08-14 时点表述；旧 8 Case（依赖 ask、
  允许一次与 `_APPROVED_WRITES`）已被新语义废止（见 checklist 文首历史快照注记），**不得据此判定 S3a 未闭合**。S3a 于 **2026-08-21 正式闭合**
  （Case 1-8 全过 + GN-004 T3 CAUTION-PASS + 人类批准，权威证据 = `.trae/specs/converge-s3a-runtime/checklist.md` §三/§四）；现行闭合判定以 `converge-s3a-runtime` 为准。
- (3) 最终结果：U4 契约层（模块4 首启，freeze/validate/DecisionRule 适配器注册）；U3 A3 全生效 + bash run 拦截 + Madoka 编译注入（声明 8 条 → 核
   ruleset）；EC-7 请示闸门（ask 挂起 → 2-4 选项 → reply → U1 闭环）；A5 拒绝理由分类（六源登记表 + 统一 reply 通道）；D3 结论路由 + E4 复合判定（人类裁决定案
  ：Geass 写 public/ 也弹卡）；Geass/Homura 深度提示词 + kind='authority' 委派接入；U0 契约扩展 1.1.0（interrupt/message 入桥接
  ，RAW_KERNEL 直连移除）；锚点 schema 2.0.0（16 必填字段）+ S2 锚点迁移 v2；配置契约 1.0.1（defaults 8 条补齐）。模块测试：模块3 232 / 模块0 90+14 / 
  模块2 145 / 模块4 38 / 模块1 13 / 模块6 23 全绿 + E2E 八门槛 34 passed。产出物清单与验证结论见
   [tasks.md](file:///d:/eureka_agent/.trae/specs/s3a-power-control/tasks.md) 台账与 9 份变更文档。
