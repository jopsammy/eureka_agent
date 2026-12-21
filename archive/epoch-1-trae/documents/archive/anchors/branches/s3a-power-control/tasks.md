# S3a「拦得住」（权力治理）——任务清单

> **【历史快照注记（2026-08-16）】**：本任务清单的 Task 1-12 已完成编码，但其 Task 6 的 `_APPROVED_WRITES`、Task 10.5/11 的「接口级完成」不足以支撑运行时闭合。后续真实运行时实测（Case 3/test31）已发现 submission 状态分散与主线程/U1 回执断裂。归档 [20260816_模块3_S3a_submission事务收敛策略_原始决策稿.md](file:///d:/eureka_agent/.trae/documents/20260816_模块3_S3a_submission事务收敛策略_原始决策稿.md)，本文件保留为历史执行证据，不得据此宣告 S3a 闭合。

> 对号入座 [spec.md](file:///d:/eureka_agent/.trae/specs/s3a-power-control/spec.md) §三（内部子步骤）。每 Task 完成后回填台账（rules-0 §四-11）+ 落盘 `.trae/documents/YYYYMMDD_S3a_*.md` 变更文档（rules-6：先写文档再改代码）。闭合判据 = 各 Task 内「验证」条目全过。

## 机械化管理原则（人类裁决 2026-08-13）

- **人类手动审查点只保留最后一个**：S3a 闭合前 §四 A 的 8 个 Case 由人类亲手执行；工程过程中间检查全部**机械化**。
- **冒烟测试**：每 Task 完成后跑冒烟命令（见 spec §四 B「冒烟测试」表），关键路径不崩才进入下一 Task。
- **闭合判据机械化**：每 Task「验证」条目 = 可自动判定断言；Task 9 汇总时用脚本逐 Task 输出「Task N：PASS/FAIL」，任何 FAIL 阻断进入人类手工验证。
- **端到端验证**：Task 9 从声明 DSL → Madoka 编译 → 核 ruleset → U3 求值 → 拦截生效五层链路机械化跑通（不依赖真实核）。
- **鲁棒性三原则（不降级）**：默认 deny / 纵深防御 / 检查点恢复（见 spec §五-17 + §六）——出 bug 靠设计兜底，不靠降级开关。

## 并行策略（s0203 / rules-0 §四-4）

- 单批最多 2 个 `parallel-sub-agent`，全局并行 ≤ 3；涉及 subagent 的并行组显式写明 `subagent_type` 并回填真实 agent id。
- **分支 A（U4）**：Task 1（模块4 独立）。
- **分支 B（U3 实拦）**：Task 2 → 3 → 4 → 5 模块3 内严格串行（Task 2 含 Madoka 编译注入）。
- **分支 C（U0 扩展 + 锚点格式）**：Task 7（模块0 + TS）+ Task 8（模块2 + public/schema），同属 [V] s0601 public/ 变更，彼此无硬依赖。
- Task 6（治理 agent 深化构筑）依赖 Task 5（E4）+ Task 8（锚点格式冻结后 Homura 提示词按新 schema 写入）。
- Task 9（阶段集成验证）依赖全部。

| 批次 | 任务 | 并行性 | 失败回退锚点 |
|------|------|--------|-------------|
| Batch 1 | Task 1 ‖ Task 2 ‖ Task 7/8（**[V] s0601 批准前置**；批准后实现**待 Task 1/2 收尾后启动**，避免名义 3 并行超限——subagent 额度按 Task 1+Task 2 计 2 个，s0601 人类批准为交互非 subagent） | [P]（模块4 ‖ 模块3 ‖ 模块0+TS+模块2，无硬依赖） | 各自独立验收；失败定位到分支回退点 |
| Batch 2 | Task 3（依赖 Task 2） | —（模块3 内串行） | 回退 Task 2（声明求值路径） |
| Batch 3 | Task 4（依赖 Task 3） | —（模块3 内串行） | 回退 Task 3（EC-7 通道） |
| Batch 4 | Task 5（依赖 Task 4） | [V]（E4 价值判断语义） | 回退 Task 4（分类路由） |
| Batch 5 | Task 6（依赖 Task 5 + Task 8） | —（治理 agent 深化构筑） | 回退 Task 5（E4 裁决先行）/ Task 8（锚点 schema） |
| Batch 6 | Task 9（依赖全部 Task 1-8） | —（阶段集成验证） | 按失败项回退对应 Task |

## Tasks

> **子项明细已于 2026-09-13 整体抽离**（原文保真、未改写）→ `archive/anchors/spec/07_S3a_power-control_tasks明细.md`。
> 下列 12 行为**任务级结论**（自原文件原样保留）；各 Task 的内部子步骤与 `验证` 行原文见该档。
> ⚠️ **行号口径**：本文件内既有的「台账 L162 / L163」「L108 / L114 / L111」等行号**一律指 2026-09-13 抽离前**的原文件行号，抽离后已不对应当前行数（内容未变，仅位置下移）。

- [x] Task 1: U4 契约层（模块4 首次启用）——A1 契约冻结与版本化 + A2 契约遵从投影 + C3 顺序约束校验 + B4 闭合判据实体校验 + B5 三段交接 schema 校验
- [x] Task 2: U3 A3 全生效 + bash run 拦截 + Madoka 编译注入（模块3 + TS a3Boundary）
- [x] Task 3: U3 C2 EC-7 请示闸门（模块3 + 桥接 + TS 表现层）
- [x] Task 4: U3 A5 拒绝理由分类 + 反馈路由（模块3 + TS）
- [x] Task 5: U3 D3 结论路由 + E4 横切约束（模块3 + TS）
- [x] Task 6: 治理 agent 深化构筑（Geass + Homura）+ 表现层接入（模块3 agent_config + 模块2 agent_config + 桥接 + 表现层）
- [x] Task 7: U0 契约扩展——interrupt/message 入桥接 + getSubagentSession 迁移（模块0 + TS + public/ 契约）
- [x] Task 8: 锚点格式完善（模块2 + 模块0 + 模块4 + public/schema，经 s0601 [V]）
- [x] Task 9: 阶段集成验证 + 端到端验证 + 人类闭合审查准备
- [x] Task 10: 人类闭合审查暴露缺口修复（bash 直写绕过 + 拒绝无信息反馈 + 沙箱治理，2026-08-14 现场修复）
- [x] Task 11: 治理上交 Tool + Madoka 编排（2026-08-14 人类裁决设计，从被动拦截重构为主动提交）
- [x] Task 12: U0 bridge 迁移新 API——治理工具核内接入（2026-08-15，Task 10.5 现象根因修复，方案 A）

# Task Dependencies

- [Task 2] 独立（依赖 S1 U3 骨架 + S2 声明条目，已闭合）
- [Task 3] depends on [Task 2]（ask 求值路径是 C2 挂起的前提）
- [Task 4] depends on [Task 3]（EC-7 治理性拒绝是分类之一）
- [Task 5] depends on [Task 4]（D3 接通 EC-7 裁决结论）；[V]（E4）
- [Task 6] depends on [Task 5]（E4 裁决先行）+ [Task 8]（锚点 schema 冻结后 Homura 提示词按新 schema 写入）；含 Homura 回溯深化（经人类授权）
- [Task 7] 独立于 [Task 1-6]（模块0+TS）；[V]（s0601 public/ 契约变更前置）
- [Task 8] 独立于 [Task 1-7]（模块2+public/schema）；[V]（s0601 public/ schema 变更前置）
- [Task 1] 独立（模块4，仅依赖 U3 register_decision_rule 挂载点——S1 已就绪）
- [Task 9] depends on [Task 1-8] 全部
- [Task 10] depends on [Task 3]（question 渲染链路）+ [Task 5]（E4）+ [Task 9]（E2E）；人类闭合审查暴露缺口（2026-08-14）
- [Task 11] depends on [Task 10]（缺口修复后提交语义才有意义）；人类裁决设计（2026-08-14）
- [Task 12] depends on [Task 10]（10.5 现象根因 = 旧 API 链路无 governance_submit）+ [Task 11]（governance_submit 自定义 tool 已注册，新 API 扫描链路是让它进入模型 tools 的通道）；2026-08-15 方案 A

# Subagent 执行台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---------|-------|---------------|---------|-----------------|---------|-----------|------|
| Task 1（U4 契约层） | Batch 1 | general_purpose_task | `modules/模块4_契约与校验器/u4_contract_validator.py` + `test_u4.py` | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：test_u4.py 38 passed + test_u3.py 21 回归无损（pytest 通道 60 passed 复核） | `.trae/documents/20260813_S3a_U4契约层.md` | S2 闭合点 | 已完成 |
| Task 2（U3 A3 全生效 + bash 拦截 + Madoka 编译） | Batch 1 | general_purpose_task | `a3_declaration.py`/`u3_control_plane_gate.py` ask+run 扩展 + `madoka_compiler.py` + `a3Boundary.ts` 同步 + 测试 | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块3 全套 102 passed（a3+u3+homura_boundary+madoka_compiler）+ TS 零诊断 | `.trae/documents/20260813_S3a_A3全生效_Madoka编译.md` | S2 闭合点 | 已完成 |
| Task 3（U3 C2 EC-7 请示闸门） | Batch 2 | general_purpose_task | U3 ask 挂起/结构化选项 + 桥接 question 通路 + TS 请示卡 + U1 闭环 | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块3 143 passed + 模块0 75 passed + 14 subtests（2026-08-14 复核） | `.trae/documents/20260813_S3a_EC7请示闸门.md` | Task 2 | 已完成 |
| Task 4（U3 A5 拒绝理由分类） | Batch 3 | general_purpose_task | 分类登记表 + 反馈组装 + 统一 reply 通道 + 测试 | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块3 全套 161 passed（基线 143 不破 +18）+ 证据链探针 + TS 零诊断 | `.trae/documents/20260813_S3a_拒绝理由分类.md` | Task 3 | 已完成 |
| Task 5（U3 D3 + E4） | Batch 4 | general_purpose_task | D3 路由表 + E4 硬约束 + 测试（[V] 经 GN-004 + 人类批准后执行） | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块3 全套 178 passed（2026-08-14 复核：Geass 直写→ask / subagent 直写→deny 断言锁定） | `.trae/documents/20260813_S3a_D3结论路由_E4.md` | Task 4 | 已完成 |
| Task 6（治理 agent 深化构筑 Geass+Homura） | Batch 5 | general_purpose_task | Geass/Homura 深度提示词 + AgentConfig + 拉起链路 + kind='authority' 委派展示 + 测试 | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块3 198 passed（178 基线 + 20 新增 test_geass_agent_config）+ 模块0 90 passed + 14 subtests（含 GeassApprovalTestCase 6 用例）+ 模块2 145 回归无损 + TS 零诊断 | `.trae/documents/20260813_S3a_治理agent深化构筑.md` | Task 5 / Task 8 | 已完成 |
| Task 7（U0 契约扩展） | Batch 1（[V] 批准后） | general_purpose_task | U0_kernel_adapter.pyi 扩展 + bridge 端点 + TS 迁移 + 测试 | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块0 84 passed + 14 subtests（2026-08-14 复核）+ RAW_KERNEL 零残留 | `.trae/documents/20260813_S3a_U0契约扩展.md` | S2 直连核过渡态 | 已完成 |
| Task 8（锚点格式完善） | Batch 1（[V] 批准后） | general_purpose_task | stage_seam_contract.schema.json 深化 + 模块0/2/4 锚点写入与校验逻辑 + S2 锚点迁移 v2 + 测试 | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块2 145 + 模块4 38 + 模块0 84 passed + S2 锚点 16 字段校验全过（2026-08-14 复核） | `.trae/documents/20260813_S3a_锚点格式完善.md` | S2 雏形锚点 | 已完成 |
| Task 9（阶段集成验证） | Batch 6 | parallel-sub-agent | E2E 验证报告 + 台账回填 + checklist 勾选 | 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：E2E 八门槛 34 passed + 机械化闭合判据 Task 1-9 全 PASS + 模块3 232（198 基线 + 34 E2E）+ 模块0 90+14 + 模块2 145 + 模块4 38 + 模块1 13 + 模块6 23 + flaky 根治 5 轮回归 + TS 零诊断 | `current-note.md` + `.trae/documents/20260813_S3a_阶段集成验证.md` | 按失败项回退 | 已完成 |
| Task 10（人类审查暴露缺口修复：bash 直写绕过 + 拒绝无信息 + 沙箱治理） | 人类审查现场（2026-08-14） | 主线程直修（无 subagent） | action 归一化（u3+TS）+ sandbox 声明（Python/schema/TS）+ 绝对路径归一化 + 回归用例 | 缺失（主线程直修无 subagent）+ 测试证据：test_a3 63 passed（+8 归一化用例）/ 模块3 216 passed / 模块0 124+14 subtests / TS 零诊断；**10.5 question 渲染修复待人类提供渲染现象** | `.trae/documents/20260814_S3a_绝对路径缺口修复_沙箱引导.md` | Task 3（question 链路） | 进行中 |
| Task 11（治理上交 Tool + Madoka 编排） | 人类裁决现场（2026-08-14） | 主线程直修（无 subagent） | （明细见下注〔台账 L162·第 4 列〕） | （明细见下注〔台账 L162·第 5 列〕） | `.trae/documents/20260814_S3a_治理上交tool_Madoka编排设计.md` | Task 10（缺口修复） | 已完成（接口级） |
| Task 12（U0 bridge 迁移新 API） | 2026-08-15 | general_purpose_task | （明细见下注〔台账 L163·第 4 列〕） | （明细见下注〔台账 L163·第 5 列〕） | `.trae/documents/20260815_模块0_Bridge迁移新API.md` | Task 11（接口级闭合点） | 已完成（模拟核协议路径；真实核补验留痕） |

> **〔台账 L162·第 4 列〕（自 tasks §台账 行 L162 单元格逐字外移，保留原文）**：
> `governance_submission.schema.json` + `madoka_orchestrator.py` + 桥接 2 端点（submit/reply）+ 
> `governance_submit.ts` 自定义 tool + TS 渲染层（renderGovernanceQuestionCard / resolveGovernanceQuestionResponse /
>  ipc `gq_`）+ 测试

> **〔台账 L162·第 5 列〕（自 tasks §台账 行 L162 单元格逐字外移，保留原文）**：
> 缺失（主线程直修无 subagent）+ 测试证据：test_madoka_orchestrator 15 passed / 模块0 51 passed 回归无损 / TS 零诊断 /
>  `GET /experimental/tool/ids` 实测含 `governance_submit` / 接口级 submit→reply 全链路通过（soft-deny / dispatch 双向）；**GUI
>  级待人类 Cherry 实测**

> **〔台账 L163·第 4 列〕（自 tasks §台账 行 L163 单元格逐字外移，保留原文）**：
> `u0_kernel_adapter.py` 迁移（8 函数新路径/载荷/响应 + 事件归一 + 消息投影归一 + 会话复用探测）+ `u0_http_bridge.py` 核对 + `test_u0*.py` 更新 
> + 废弃 MCP 绕路产物清理 + 变更文档

> **〔台账 L163·第 5 列〕（自 tasks §台账 行 L163 单元格逐字外移，保留原文）**：
> 缺失（平台未暴露 subagent 内部 UUID）+ 测试证据：模块0 103 passed + 14 subtests（含会话复用 GET 200/404、事件归一 properties→data +
>  heartbeat 过滤、消息投影归一倒序）+ 模块3 E2E 38 passed + 模块3 全套 153 passed + closure_summary Task 1-11 全 PASS + 桥接启动验证 + 
> 废弃 MCP 绕路产物零引用

> **口径更正登记（2026-09-13，T10 批 4b）**：本表器械扫描报 `task10` 互打（L108 标题行 `[x]` ↔ 本台账 Task 10 行状态「进行中」）——**二者非矛盾贴齐对象，而是同一事实的分层两面**：
> - Task 10 **主体**（10.1 人类审查暴露登记 / 10.2 action 与绝对路径归一化 + sandbox 治理 / 10.3 拒绝反馈 / 10.4 回归锁定）**已闭合**；
> - **10.5（question 渲染失败修复）与 Task 10 的「验证」行保持 `[ ]` 未闭合**——根因已由 Task 12（2026-08-15 U0 bridge 迁移新 API）修复，但 **GUI 级渲染实测「待人类在 Cherry 中实测」**（见 §Task 11 验证行、本台账 Task 10/11 行「GUI 级待人类 Cherry 实测」）。
> 故 **不得据标题 `[x]` 判定 Task 10 全闭合，亦不得据台账「进行中」判定 Task 10 未启动**；此为**真实的「主体闭合 / 尾项未闭合」分层态**，按「矛盾不静默贴齐」原位登记。
> 另：器械报的 `task3` 互打（L51 Task 3 `[x]` ↔ L114）系**引用假配**——L114 是 **Task 10 的验证行**，其正文以「Task 3 闭环」作判据引用，非 Task 3 自身状态行；Task 3 无真互打。
> S3a 整体闭合判定以 `.trae/specs/converge-s3a-runtime/` 为准（2026-08-21）。

