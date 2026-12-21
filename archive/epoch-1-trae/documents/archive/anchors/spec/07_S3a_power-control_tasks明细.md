# S3a「拦得住」（权力治理）· tasks.md 子项明细原文（Task 1~12）

> **来源**：`d:/eureka_agent/.trae/specs/s3a-power-control/tasks.md`（2026-09-13 抽离时点）的 `## Tasks` 整节。
> **抽取日期**：2026-09-13（全范围锚点净化，批 E）。**原文搬运、未改写**（含全部子项 `- [x] N.M`、`验证` 行与多行续行）。
> **覆盖范围**：Task 1~12 的内部子步骤明细与验证判据全文。**任务级结论、Task Dependencies、Subagent 执行台账、口径更正登记仍留在原文件**。
> **权威源提示**：S3a 整体闭合判定以 `.trae/specs/converge-s3a-runtime/` 为准（2026-08-21）；本档为**历史执行证据**，不得据此宣告 S3a 闭合。

---

## Tasks

- [x] Task 1: U4 契约层（模块4 首次启用）——A1 契约冻结与版本化 + A2 契约遵从投影 + C3 顺序约束校验 + B4 闭合判据实体校验 + B5 三段交接 schema 校验
  - [x] 1.1 s0401 写前闸门判定（写入目标 = `modules/模块4_契约与校验器/` 免检通行区 + `.trae/documents/` 交接锚点）
  - [x] 1.2 读取必读文件：`U4_contract_validator.pyi`（只读契约）、`stage_seam_contract.schema.json`、`governance_event_log.schema.json`、U3 `register_decision_rule` 挂载点、S2 模块2 的 `validate_handover_sections`（复用不重写）、六稿 §7.3 步骤 1
  - [x] 1.3 实现 `u4_contract_validator.py`：`freeze_contract`（A1 冻结 + 语义版本 MAJOR/MINOR/PATCH + 落 U1——**定案：event_type=permission_裁决，source=系统自动，decision 描述冻结动作，不新增事件枚举**）+ `validate_compliance`（A2 遵从投影，以 U2 断面为比对落脚点）+ 校验器（C3 顺序约束：严格偏序阻断/非严格标注风险；B4 闭合判据实体校验：文件存在/测试通过/审查记录；B5 三段交接校验）
  - [x] 1.4 **U4→U3 接线（F-1 定案）**：实现 **DecisionRule 适配器**（`decide(context)` → 调 U4 校验逻辑 → 返回 deny/allow/None）经 U3 `register_decision_rule()` 注册进裁决链路；`validate_compliance` 保持独立任务级接口由编排层在检查点调用。**禁止直接调 U3 `register_validator`（不在 U3 冻结契约内）**
  - [x] 1.5 新建 `test_u4.py`：冻结/版本递增/遵从违规清单/顺序违规/实体缺失/交接不完整/适配器注册用例；回归 `python test_u3.py`（不破坏 U3）
  - [x] 验证：`python test_u4.py` 全绿 + `python test_u3.py` 回归无损（38 + 21 全绿，pytest 通道 60 passed 复核）
- [x] Task 2: U3 A3 全生效 + bash run 拦截 + Madoka 编译注入（模块3 + TS a3Boundary）
  - [x] 2.1 s0401 写前闸门判定（`modules/模块3_控制面闸门/` 免检通行区）
  - [x] 2.2 读取：`a3_declaration.py`（现状基底）、`u3_control_plane_gate.py`、`a3Boundary.ts`、`resource_boundary_declaration.schema.json`、[20260808_Cherry_A3桥接接入.md](file:///d:/eureka_agent/.trae/documents/20260808_Cherry_A3桥接接入.md)（bash 绕过实测）、[黑圣杯 §6.3 三层权限管线](file:///d:/eureka_agent/理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/06_eukaryon.tex)
  - [x] 2.3 Python 侧：声明求值路径升级——effect=ask 命中时 `evaluate` 返回 ask（不再透传 allow）；三条内置边界（public→Geass/锚点→Homura/GN-004 隔离）真实拦截。**实施以 `a3_declaration.py` DEFAULT_DECLARATIONS 八条为准（GN-004 复核实证：声明层 8 条 = 5 基础 + `* write .anchors/** deny` 兜底 + run 拦截两条；schema defaults 5 条缺 3 条，差异经 s0601 登记——提案三）**
  - [x] 2.4 bash run 拦截：声明 action="run" + 命令文本含受保护路径 token（public/、.anchors/）→ deny/ask（词法级实拦，spec §五-6）
  - [x] 2.5 **Madoka 编译注入（正式化，人类裁决）**：新增 `madoka_compiler.py`——声明 DSL → 核 permission ruleset（opencode `agent.<name>.permission`）编译，取代手动全局 `opencode.json` 兜底；Geass/Homura/GN-004 写权独占由编译产物保证，与声明层同构一致
  - [x] 2.6 TS 侧 `a3Boundary.ts` 同步扩展（ask 求值 + run 拦截），`EurekaAgentService.handleControlRequest` 接入 ask 分支（挂起不自动回复）
  - [x] 2.7 测试：`test_a3.py`/`test_u3.py` 扩展 ask 与 run 用例 + `madoka_compiler.py` 编译产物与声明层一致性用例 + TS 零诊断（IDE 语言服务，node 被环境策略拒绝）
  - [x] 验证：`evaluate('eureka','write','public/**')` deny；`evaluate('eureka','run', 含 public/ 命令)` deny/ask；ask 命中返回 ask；**声明 DSL 变更 → 重新编译 → 核 ruleset 自动更新（无手动编辑 opencode.json）**（模块3 全套 102 passed + CLI 编译探针复核）
- [x] Task 3: U3 C2 EC-7 请示闸门（模块3 + 桥接 + TS 表现层）
  - [x] 3.1 s0401 写前闸门判定
  - [x] 3.2 读取：`u0_http_bridge.py`（question reply 端点现状）、`EurekaAgentService.ts` handleControlRequest / question 分支、`U6_human_signal_gateway.pyi`、[s2-b spec](file:///d:/eureka_agent/.trae/specs/s2-b-delegation/spec.md)（question 渲染无通道遗留）、六稿 §7.3 步骤 2（C2）
  - [x] 3.3 Python U3：**ask 触发源（F-3 定案）**——① E4 升级：主执行链路 public/** 写入无论声明结果升级为 ask（默认 ask 源）；② 声明 effect=ask（开放扩展位）。ask 命中 → 挂起（不自动 allow/deny）→ 组装结构化选项（2-4 个选项 + 影响范围 + 风险评估）
  - [x] 3.4 桥接：permission ask → question 事件（复用 `/api/session/:sid/question/:rid/reply` 端点语义）→ TS 呈现为请示卡（复用 Cherry `AskUserQuestionCard`）
  - [x] 3.5 U1 闭环追踪：请示→裁决→确认→闭合完整事件链（source=人类裁决，复用既有枚举不新增）
  - [x] 3.6 测试：Python 结构化选项组装单测 + 桥接 question 通路 E2E（mock 核）+ TS 零诊断
  - [x] 验证：触发 ask → 人类看到 2-4 选项请示卡 → 裁决 → reply 生效 → U1 闭环事件链
- [x] Task 4: U3 A5 拒绝理由分类 + 反馈路由（模块3 + TS）
  - [x] 4.1 s0401 写前闸门判定
  - [x] 4.2 读取：六稿 §5.2 补注（分类骨架）、`EurekaAgentService.ts` rejectPermission、内核 edit/write feedback 透传（S1 定向修复）
  - [x] 4.3 分类登记表（**F-4 补齐**）：拒绝源（机械约束/OS 权限/外部约束 A3/**治理性拒绝：EC-7 人类裁决 + Homura/Geass 独占裁决**）→ 内核载体（CorrectedError.feedback/DeclinedError/**BlockedError**/ToolFailure）→ 反馈语义（带理由继续/停止等待/泛化失败）
  - [x] 4.4 反馈组装 + 统一 reply 通道：deny 时按类别组装反馈文本，reason 落 U1 rationale（含独占裁决分类归属）
  - [x] 4.5 扩展点验证：新增拒绝源仅追加分类登记（不改 evaluate 匹配代码）即生效
  - [x] 4.6 测试：两种类别反馈语义断言 + 独占裁决分类归属 + 分类注册扩展用例
  - [x] 验证：至少两种拒绝类别反馈语义可区分，理由落 U1 rationale；新增拒绝源只登记分类（模块3 全套 161 passed：基线 143 不破 +18，TS 零诊断）
- [x] Task 5: U3 D3 结论路由 + E4 横切约束（模块3 + TS）
  - [x] 5.1 s0401 写前闸门判定
  - [x] 5.2 读取：六稿 §7.3 步骤 2/6（D3/E4）、清册 D3/E4 条目
  - [x] 5.3 D3 结论路由表：结论（HARD_BLOCK/SOFT_BLOCK/通过）→ 动作（断 loop/送人/放行）；S3a 接通 EC-7 人类裁决结论；**四值口径注释（F-8）**：schema gn004_review_conclusion 四值（含"警示放行"），路由表注释标注"警示放行"S3b 归属，避免 S3b 重新裁决
  - [x] 5.4 **E4 横切约束（[V]，F-2 定案 + 人类裁决 2026-08-14 S3A-V-E4-01）**：作用域 = 复合判定「agent∈主链路（主会话 agent）∨ public/** 写声明 allow」的写入（无论声明结果升级 ask——**Geass 直写 public/ 也弹卡，Case 5 机械化可达成**）；求值顺序 = 声明层先行 → E4 升级后置；subagent（非主链路且非 Geass）直写 public/** 命中 `* deny` 直接拒绝（无升级）；**批准后 Geass 接管写入不重复弹卡由桥接/TS 运行时机制落实（Task 6 + Task 9 E2E）**。硬编码进 U3 路由（非可配置项）
  - [x] 5.5 测试：D3 路由表单测 + E4 单测（声明 allow 的 public/** 写入仍触发请示；subagent 直写直接 deny）+ 人类审查①③行为自洽用例
  - [x] 验证：给定结论 → 路由表返回动作；Geass 写 public/（allow）仍触发 EC-7；subagent 直写 public/** 直接 deny 不弹卡（模块3 全套 178 passed：161 基线 + 17 新增，TS 零诊断）
- [x] Task 6: 治理 agent 深化构筑（Geass + Homura）+ 表现层接入（模块3 agent_config + 模块2 agent_config + 桥接 + 表现层）
  - [x] 6.1 s0401 写前闸门判定
  - [x] 6.2 **回溯确认（GN-004 v4 复审 H-3）**：本 Task 修改模块2（S2 启用域）的 Homura `agent_config/`，属 rules-1 回溯 S2 冻结产出。在变更文档 `.trae/documents/20260813_S3a_治理agent深化构筑.md` 显式登记回溯授权链——「回溯模块2 Homura agent_config 经人类明确授权（2026-08-13 current-note L24）+ GN-004 v4 复审确认（非 s0601，Homura config/prompt 非 public/ 契约）」；确认后进入实现
  - [x] 6.3 读取：`模块2_状态投影引擎/agent_config/homura/`（Homura 现状基底）、`u0_governance_consumer.py` `_spawn_homura`（拉起模式复用）、s2-b L3 kind 机制、[AC范式能力锁_权威抽象](file:///d:/eureka_agent/.trae/documents/AC核文件/AC范式能力锁_权威抽象_vTRAE_v6.md)（七原则 + 语义标注七字段）、[GN-004.md](file:///d:/eureka_agent/.trae/documents/AC核文件/GN-004.md)（无知之幕）、[黑圣杯 §6](file:///d:/eureka_agent/理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/06_eukaryon.tex)（状态-权力二分 + 三段交接 + 软回滚可追溯性）
  - [x] 6.4 **Geass 深度提示词设计**（非"立起能跑"）：`geass_config.json`（只有写 public/ 权限）+ `geass_prompt.md`——对齐能力锁七原则（约束优先/显式优于隐式/闸门优先于自述/最小表达）+ 无知之幕（功能角色不含外部标识）+ 状态-权力二分（Geass=权力治理）+ EC-7/E4（契约变更是价值节点）+ 契约冻结/版本化/遵从校验
  - [x] 6.5 **Homura 对称深化**（回溯 S2，经人类授权 + 6.2 回溯确认）：`homura_prompt.md` 深度设计——对齐能力锁七原则 + 无知之幕 + 状态治理（三值闭合 + 三段交接 + 语义标注七字段）+ 状态写入权是最高权力 + 软回滚可追溯性（决策依据 + 排除替代方案）；`homura_config.json` 与运行时对齐（修 model/tools 不一致）
  - [x] 6.6 运行时拉起（复用 spawn_subagent + send_prompt，核无 task 工具时 webfetch 上报替代；失败降级直接写**仅发生在 EC-7 已裁决通过之后，不绕过 EC-7**，否则中止默认 deny + 告警留痕）
  - [x] 6.7 S2-b L3 接入：subagent `{name:'geass', kind:'authority'}` 事件注入 → 主线委派 block + 侧栏委派区展示
  - [x] 6.8 写契约经 E4 EC-7 裁决先行验证
  - [x] 6.9 测试：Geass 写权独占用例（非 Geass 写 public/ deny）+ 委派展示事件用例 + 提示词语义对齐用例（Geass/Homura 提示词含治理意图语义，非连通性雏形）+ homura_config 与运行时一致用例
  - [x] 验证：只有 Geass 能改 public 契约；Geass 写契约经 EC-7 批准；主线程可见 kind='authority' 委派 block；**Geass/Homura 提示词含治理意图语义（非连通性雏形）；homura_config.json 与运行时一致**
- [x] Task 7: U0 契约扩展——interrupt/message 入桥接 + getSubagentSession 迁移（模块0 + TS + public/ 契约）
  - [x] 7.1 **[V] s0601 前置**：经 [s0601（适配契约变更）](file:///d:/eureka_agent/.trae/skills/s0601-adapting-contract-changes/SKILL.md) 流程——GN-004 审查（CAUTION-PASS）+ 人类批准（2026-08-14 s0601 三提案全部批准，S3A-V-U0-01 闭合）后才可编辑 `public/interface_stub/U0_kernel_adapter.pyi`
  - [x] 7.2 契约扩展：`U0_kernel_adapter.pyi` 新增 `interrupt_session` / `fetch_session_messages` 接口（+ KernelMessage TypedDict + 异常契约），@version 1.0.0→1.1.0（CHANGELOG 登记）
  - [x] 7.3 `u0_kernel_adapter.py` 实现两接口 + `u0_http_bridge.py` 新增端点（POST /api/session/:sid/interrupt、GET /api/session/:sid/message）
  - [x] 7.4 TS `EurekaAgentService`：interruptKernelSession / fetchKernelSessionMessages / getSubagentSession 迁移至桥接（RAW_KERNEL 直连移除——Grep 仅剩说明性注释，零代码残留）
  - [x] 7.5 测试：桥接新端点测试（模拟核扩展 interrupt/message 路径）+ U0 回归 + TS 零诊断（模块0 84 passed + 14 subtests，2026-08-14 复核）
  - [x] 验证：interrupt/message 经桥接可用（模拟核 E2E）；getSubagentSession 走桥接；U0 回归无损
- [x] Task 8: 锚点格式完善（模块2 + 模块0 + 模块4 + public/schema，经 s0601 [V]）
  - [x] 8.1 **[V] s0601 前置**：经 [s0601（适配契约变更）](file:///d:/eureka_agent/.trae/skills/s0601-adapting-contract-changes/SKILL.md) 流程——GN-004 审查（CAUTION-PASS）+ 人类批准（2026-08-14 s0601 三提案全部批准，S3A-V-ANCHOR-01 闭合）后才可编辑 `public/schema/stage_seam_contract.schema.json`
  - [x] 8.2 读取：`stage_seam_contract.schema.json`（handover_sections 现状）、`.anchors/S2_步*.json`（S2 雏形锚点）、[黑圣杯 §6.2 三段交接 + Ch10 离散本质](file:///d:/eureka_agent/理论基础/从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界/CN/sections/06_eukaryon.tex)、[能力锁 §9.4 语义标注七字段 + §9.5 三值闭合](file:///d:/eureka_agent/.trae/documents/AC核文件/AC范式能力锁_权威抽象_vTRAE_v6.md)
  - [x] 8.3 锚点 schema 深化：handover_sections **从 3 字段**深化为 16 必填字段完整锚点（final_result→object 含验证结论/产出物清单/内容指纹=MD5 + 语义标注七字段 + 软回滚可追溯（决策依据+排除替代方案）+ 契约版本 + 闭合判据实体（B4）+ 证据链引用 + 依赖标注 DAG 轻量化 SC-2），@version 2.0.0（CHANGELOG 登记）
  - [x] 8.4 锚点写入逻辑按新 schema：`u0_governance_consumer.py` `_write_checkpoint_anchor`/`_homura_write_prompt` 按新字段写入 + 模块2 `u2_state_projection.py` B1 推导补新字段（单一真相源 `_build_handover`）+ **两处 B5 校验器适配**（u4_contract_validator.py + u2_closure_validation.py，O-ANCHOR-02）
  - [x] 8.5 测试：新 schema 校验用例 + B5 按新 schema 校验 + **S2 雏形锚点迁移 v2（人类裁决 2026-08-14：迁移改写为 v2）**——3 锚点过新 schema（jsonschema 复核 schema_errors=0，16 必填字段全过）
  - [x] 验证：锚点 schema 含全部必需字段（16 字段复核）；B5 按新 schema 校验；S2 锚点迁移 v2 通过校验（模块2 145 + 模块4 38 + 模块0 84，2026-08-14 复核）
- [x] Task 9: 阶段集成验证 + 端到端验证 + 人类闭合审查准备
  - [x] 9.1 读取：[spec.md](file:///d:/eureka_agent/.trae/specs/s3a-power-control/spec.md) §四（阶段门槛 8 项 + A 部分人类闭合审查 8 Case）
  - [x] 9.2 端到端验证（五层链路无断点）：模拟核 E2E 从声明 DSL → Madoka 编译 → 核 ruleset → U3 求值 → 拦截生效五层串起来机械化跑通；覆盖八门槛（EC-7 闭环 + Geass 写权独占 + A5 两种分类 + E4 + bash 拦截 + Madoka 编译注入 + 治理提示词 + 锚点格式）全绿（`test_s3a_e2e_gates.py` 34 passed）
  - [x] 9.3 机械化闭合判据汇总：脚本逐 Task 1-9 输出「Task N：PASS/FAIL」，任何 FAIL 阻断进入人类手工验证（`tests/s3a_task_closure_summary.py`）
  - [x] 9.4 桥接真机启动验证（4096 不可达时按 S2 分级策略走模拟核，如实标注）——127.0.0.1:8770 启动 + cross-section/reconcile 健康端点 200（S2:步1 三方一致）
  - [x] 9.4b 修复性编码：ask 请示卡渲染层点击交互闭环（EurekaAgentService.ts + ipc.ts + AskUserQuestionCard.tsx，TS 零诊断）+ Task 7 flaky 根治（test_u0_governance_consumer setUp/tearDown 清理全局状态，5 轮回归全绿）
  - [x] 9.5 回填 tasks.md 台账（actual agent id，平台未暴露则标注"缺失（平台未暴露……）+ 测试证据"）+ 更新 current-note.md 七字段 + README/AGENTS.md/缝接表状态同步
  - [x] 9.6 准备人类闭合审查：检查清单输出（8 Case 操作 + 观察点），提示人类执行（人类手动审查点只此一个）
  - [x] 验证：八门槛全过（机械化 test_s3a_e2e_gates.py 34 passed）+ 机械化闭合判据汇总 Task 1-9 全 PASS + 桥接启动验证记录 + 遗留修复回归无损（模块0 90+14 / 模块3 232 / 模块2 145 / 模块4 38 / 模块1 13 / 模块6 23）——**人类闭合审查 8 Case（checklist §四）由人类亲手执行后勾选**
- [x] Task 10: 人类闭合审查暴露缺口修复（bash 直写绕过 + 拒绝无信息反馈 + 沙箱治理，2026-08-14 现场修复）
  - [x] 10.1 人类审查暴露登记（2026-08-14 14:16 会话实证）：① 核 permission action 是工具名（bash/edit），声明层用语义动作（run/write）——**action 名不匹配 → bash 直写绕过全部 write/edit 拦截**（Case 4 红线，S2 已发生同类问题）；② sandbox 未纳入治理 → 沙箱成为自由写入点（实测透传 allow）；③ 拒绝反馈无信息（agent 不知道拒绝理由）
  - [x] 10.2 根因修复：**action 归一化**（u3 `_normalize_action`：bash→run、edit/create→write + TS `normalizeAction` 同构）——bash 命中 run 词法拦截、edit 命中 write 声明（subagent 用 edit 直写 public 漏洞同时闭合）；**sandbox 治理**（声明 +3 条：`* run sandbox/** deny` + Geass sandbox/public allow + `* sandbox/public deny`，Python DEFAULT_DECLARATIONS + schema defaults 1.0.2 + TS 同构同步）；**绝对路径归一化**（u3 `_normalize_resource` 剥离项目根 + TS `normalizeResource` 同构，run token 逐项归一化）
  - [x] 10.3 拒绝反馈信息保障：TS deny 路径 buildDenyFeedback 分类模板（外部约束 A3 带理由 / EC-7 人类裁决 / Homura/Geass 独占）——bash 归一化后 deny 走该通道，agent 收到治理语义理由（红线 4 不触发）；Python rejection_classifier 同构
  - [x] 10.4 回归锁定：test_a3.py `TestAbsolutePathNormalization` 新增 8 用例（bash 归一化 deny / edit 归一化 deny / sandbox run deny / 无受保护路径 bash 放行等），模块3 全套 216 passed + test_a3 63 passed；模块0 124+14 subtests
  - [ ] 10.5 **question 渲染失败修复（关键组件，待人类提供渲染现象）**：14:16 会话 ask 落账成功（Python 侧"EC-7 请示挂起"）+ 字段对齐（Python format_ask_payload origin=permission.ask/options/context_summary ↔ TS isAskCardEvent 判定）——但人类反馈请示卡未渲染/渲染失败。待运行时现象（卡未出现 / 选项未显示 / 点击无响应）定位：TS onControlEvent 通道 / 渲染层 AskUserQuestionCard / 桥接 SSE 事件通路
  - [ ] 验证：bash 直写被 deny 且反馈含治理语义（Case 4 重验）；沙箱写经 EC-7 + Geass 接管（Case 1/5 重验）；**question 请示卡渲染正常（2-4 选项 + 影响范围 + 风险评估，Task 3 闭环）**
- [x] Task 11: 治理上交 Tool + Madoka 编排（2026-08-14 人类裁决设计，从被动拦截重构为主动提交）
  - [x] 11.1 设计定案（[设计文档](file:///d:/eureka_agent/.trae/documents/20260814_S3a_治理上交tool_Madoka编排设计.md)）：三态模型（draft→submitted→frozen）+ 统一信封 + 分类 payload + 双拒绝（硬拒绝=边界 deny / 软拒绝=人类带理由）+ 独立事件类型 governance_question + 工具调用形态 + Madoka 直调 Geass/Homura
  - [x] 11.2 统一信封 schema：`public/config_template/governance_submission.schema.json`（新增 1.0.0，MINOR 登记 CHANGELOG）——envelope（submission_type/submission_id/initiator/target/what/why/excluded_alternatives + 系统推导 timestamp/status）+ contract payload（semver/impact/changelog）+ anchor payload（handover_status 三值/闭合判据/证据链）——**完备覆盖契约+锚点两类，agent 手填仅核心 3 字段**
  - [x] 11.3 Madoka 编排模块：`模块3_控制面闸门/madoka_orchestrator.py`（validate_submission 信封校验 + build_submission_question 组装独立请示 + route_submission_decision 双拒绝分流），纯逻辑可单测（test_madoka_orchestrator.py 15 passed）
  - [x] 11.4 桥接接线：`u0_governance_consumer.submit_governance`（上交→校验→注入 governance_question 事件→登记 pending）+ `resolve_submission_decision`（裁决→软拒绝/直调）+ `u0_http_bridge` 新增 `POST /api/governance/submit` + `POST /api/governance/submission/:sid/reply` 端点（模块0 51 passed 回归无损）
  - [x] 11.5 硬拒绝语义：A3 拒绝反馈模板改「你不能直接写受保护资源，请通过治理上交（governance_submit）机制」+ 系统提示词改「被拒→上交→裁决→治理代理执行」完整流程（TS 零诊断 + 模块3 236 passed）
  - [x] 11.6 **渲染层（t6，方案B 人类裁决 2026-08-14：自定义 tool = 特种 question）**——`~/.config/opencode/tool/governance_submit.ts`（Zod args + execute 调 `POST /api/governance/submit`，registry 扫描 `tool/*.ts` 注册，`GET /experimental/tool/ids` 实测含 `governance_submit`）+ TS `renderGovernanceQuestionCard`（`gq_${submissionId}` toolCallId + AskUserQuestionCard 复用，`governance_question.v2.asked` 独立事件类型）+ `resolveGovernanceQuestionResponse`（含「批准」→allow / 否则 deny）+ ipc.ts `gq_` 前缀 handler（TS 零诊断）
  - [x] 11.7 **冒烟测试代表性补齐（2026-08-14 二次确认暴露测试盲区，人类裁决全补）**：① 模块0 编排接线集成测试
     [test_u0_governance_submission.py](file:///d:/eureka_agent/modules/模块0_核适配层/test_u0_governance_submission.py)
    （8 passed：三态流转 / 硬拒绝无副作用 / 软拒绝带理由不拉起代理 / contract→Geass 直调 / anchor→Homura 直调 / 未知 id）；② 最新意图 E2E
     [test_s3a_e2e_submission.py](file:///d:/eureka_agent/modules/模块3_控制面闸门/test_s3a_e2e_submission.py)（4 passed：
    硬拒绝兜底→上交→governance_question 注入→allow 直调 / deny 软拒绝闭环）；③ 
    [s3a_task_closure_summary.py](file:///d:/eureka_agent/tests/s3a_task_closure_summary.py) 纳入 Task 10/11 + 
    定位明确为「证据链完整性检查（非行为验证）」
  - [x] 验证（接口级 + 集成 + E2E）：接口级 Python urllib `submit→reply(deny)→reject(软拒绝)` / `submit→reply(allow)→dispatch(geass)` 全链路通过；编排接线集成 8 passed；最新意图 E2E 4 passed；全量 pytest **557 passed + 14 subtests**（无回归）；closure_summary **Task 1-11 全部 PASS**；**GUI 级（请示卡渲染 + 点击批准/拒绝闭环）待人类在 Cherry 中实测**
- [x] Task 12: U0 bridge 迁移新 API——治理工具核内接入（2026-08-15，Task 10.5 现象根因修复，方案 A）
  - [x] 12.1 前置读取：`20260815_治理工具核内接入_现状与下一步.md`（根因与方案 A）+ 新 API 源码锚点（`opencode/packages/opencode/src/server/routes/instance/httpapi/groups/{session,permission,question,event,config,global}.ts` + `handlers/event.ts` + `middleware/workspace-routing.ts` + `packages/schema/src/{session,session-message,permission,model,question}.ts`）+ 旧 protocol SDK 对照（`packages/protocol/src/groups/session.ts` message.ts event.ts）
  - [x] 12.2 `u0_kernel_adapter.py` 迁移（核心）：`_request_json` 增 `not_found_ok`（404 返回 None 走新建分支）；create_session
     复用语义改两步（`GET /session/:id` 探测 200 复用 / 404 `POST /session` 新建，CreateInput `{agent, model}` 无 id，响应裸
     Session.Info）；send_prompt → `POST /session/:sid/prompt_async`（`{parts:[{type:"text",text}]}`，204）
    ；reply_permission → `POST /permission/:rid/reply`（`{reply, message?}`，决策三值不变）；reply_question →
     `POST /question/:rid/reply`（无 sessionID）；interrupt_session → 
    `POST /session/:sid/abort`；fetch_session_messages → `GET /session/:sid/message` 返回 `Array({info,parts})` **U0
     归一为旧投影** `[{id,type,content,time,model}]`（info→id/type/time/model，info.content 或 parts→content，保持旧投影倒序语义）
    ；connect_event_stream → `GET /event`，**事件归一 `{id,type,properties}` → `{id,type,data:properties}`** + 过滤
     `server.heartbeat`；get_default_model 路径不变（`GET /config` ConfigV1.Info.model 兼容）；模块 docstring 端点映射注释更新
  - [x] 12.3 `u0_http_bridge.py` 适配：端点路由不变（对外 URL/载荷/响应形状不变）；`_handle_create_session` model 透传核对（`{id, providerID}` ↔ Model.Ref `{id, providerID, variant?}` 兼容，无需归一）；SSE 心跳过滤在 U0 层（桥接 `_stream_events` 无需改）；docstring 更新
  - [x] 12.4 测试更新：`test_u0.py` MockTransport 路径断言 → 新路径（/session、/session/:id/prompt_async、/permission/:rid/reply、/question/:rid/reply、/session/:id/abort、/session/:id/message、/event）+ 响应形状（裸 Session.Info / 204 / Boolean / 数组）+ 会话复用（GET 200 复用 / 404 新建）+ 事件归一（properties→data、heartbeat 过滤）+ 消息投影归一（info/parts→投影）；`test_u0_http_bridge.py` mock 核端点 → 新端点 + 投影归一断言；`test_u0_governance_consumer.py` / `test_u0_governance_submission.py` / `test_s3a_e2e_*.py` 回归
  - [x] 12.5 清理废弃 MCP 绕路产物（20260815 文档 §1.3 已排除的弯路）：删除 `_mcp_govprobe.py` / `_mcp_govprobe.log` / `scan_check.ts` / `scan_check2.ts` + `opencode.json` 的 `mcp.govprobe` 配置（Grep 确认零引用后删）
  - [x] 12.6 验证闭环：模拟核 E2E 协议路径断言全过（新路径 + 复用 + 归一）；全量 pytest 557+14 回归无损；TS 零改动零诊断（桥接 URL/载荷/响应不变，仅核对）；桥接启动验证（127.0.0.1:8770 + 健康端点）；**验收标准 1（新会话 eureka tools 含 governance_submit/governance_query）**：**真实核补验已闭合（2026-08-15 22:5x）**——真实 serve + 真实模型对话，模型可见 tools 17 项含 governance_submit/governance_query 且实际调用成功（桥接日志 submit 200），详见变更文档第四章「真实核补验」；更新 tasks 台账 + current-note 七字段 + AGENTS.md 状态行
  - [x] 验证：模拟核 E2E 新路径断言全过（模块0 103 passed + 14 subtests：含会话复用 GET 200/404、事件归一 properties→data + heartbeat 过滤、消息投影归一倒序断言）+ 模块3 E2E 38 passed + 模块3 全套 153 passed + closure_summary Task 1-11 全 PASS + 桥接启动验证（cross-section 200 + /api/event 500 符合 4096 不可达分级策略）+ 废弃 MCP 绕路产物零引用清理；**验收标准 1（governance_submit/governance_query 进入模型 tools）已真实核补验闭合（2026-08-15 22:5x）**——**Task 10.5 现象根因由此闭合（旧 API 链路无 governance_submit → 模型退化原生 question → 卡死），渲染实测待人类 Cherry 验证**

