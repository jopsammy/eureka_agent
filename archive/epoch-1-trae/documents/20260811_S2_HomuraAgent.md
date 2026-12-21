---
timestamp: "2026-08-11"
issue_id: "S2-Task5-20260811-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块2_状态投影引擎/agent_config/homura/homura_config.json"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/agent_config/homura/homura_prompt.md"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/u2_upgrade_reconcile.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/__init__.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/test_u2_write_before_decision.py"
  - "d:/eureka_agent/modules/模块3_控制面闸门/a3_declaration.py"
  - "d:/eureka_agent/modules/模块3_控制面闸门/test_homura_boundary.py"
  - "d:/eureka_agent/.anchors/.gitkeep"
  - "d:/eureka_agent/.trae/specs/s2-continuity/tasks.md"
  - "d:/eureka_agent/public/interface_stub/U0_kernel_adapter.pyi"
  - "d:/eureka_agent/public/config_template/resource_boundary_declaration.schema.json"
affected_modules: ["模块2_状态投影引擎", "模块3_控制面闸门"]
---

# 20260811 S2 Task 5 Homura Agent 立起实现记录

> 对应 tasks.md Task 5（Homura Agent 立起），subagent_type=parallel-sub-agent，
> [P]-1 并行组（与 Task 6 U6 骨架并行，互不引用）。依赖 Task 3（B3 三值闭合
> 判定就位）。产出物为配置产物（非独立服务，六稿 §3.2）：独立 subagent 配置
> + 资源边界声明 + U2 写入前判定集成。

## 第一章：问题分析

### 问题现象

S1 三门槛已就位（A3 声明层 + U3 闸门 + 事件落账），Task 3 后 U2 已能对
checkpoint 做 B3 三值闭合判定，但 Homura Agent（状态管理者 agent 族）未立起：

1. **无独立 subagent 配置**：`modules/模块2_状态投影引擎/agent_config/homura/`
   下仅 .gitkeep，无 AgentConfig（对齐 U0 pyi 形状：id/permissions/tools/
   model）也无 system prompt。"未闭合→已闭合"状态变迁写入权唯一归属者没有
   权限 ruleset 与角色描述。
2. **A3 声明层锚点兜底缺失**：S1 内置声明仅含 Homura 写 `.anchors/**` allow
   单边条目，**缺 `*` deny `.anchors/**` 兜底**——非 Homura agent 写锚点文件
   会落入 U3 透传档被放行，"状态变迁写入权唯一归属 Homura"的语义不成立
   （tasks.md Task 5 5.3 要求的兜底条目缺失）。
3. **无写入前判定**：Homura 写状态前缺少"该不该改、改成什么"的判定闸门——
   事件流中是否有对应 agent 操作支撑此次写入无从比对，状态写入只能依赖
   Homura 自述，违反"S2 阶段以 U2 投影器规则级比对替代 GN-004 语义审查"
   （tasks.md Task 5 5.4）的要求。

### 影响范围

- 模块2_状态投影引擎（U2）：Homura 配置位（agent_config/homura/）+ 写入前
  判定 `produce_write_before_decision`（B3 之上的前置闸门，供 Homura 写状态
  前消费）。
- 模块3_控制面闸门（U3/A3）：DEFAULT_DECLARATIONS 补 `*` deny `.anchors/**`
  兜底条目（非 Homura agent 写锚点被硬拦）。
- 项目根 `.anchors/`：S2 锚点落盘目录（Homura 的写入域），本次创建（含
  .gitkeep 占位）。
- 下游：S2 集成验证阶段由编排层注入 U1 ledger 后，Homura 经
  produce_write_before_decision 判定"该不该改、改成什么"再写锚点；S3a（Geass
  契约域）与 S3b（GN-004 语义审查）在 S2 阶段与 Homura 无交叉（public/ 只读
  deny、GN-004 未立起）。

### 根因分析

Task 5 属 S2 既定演进（[P]-1 并行组）：Task 3 判定就位后即可立起 Homura。
三个问题分别对应三项缺口：

1. 配置产物缺口——Homura 是"带治理配置的 subagent 特例"（六稿 §3.2），
   S1 只立了 Geass 配置位（agent_config/geass/ 仅 .gitkeep），Homura 位空白；
2. 声明兜底缺口——S1 三条骨架声明只覆盖 public 契约（Geass allow + *
   deny）与 GN-004 隔离，锚点域仅 Homura 单边 allow，未配 * deny 兜底；
   任务 5.1 描述的目标状态即含该兜底条目（"若缺失则补上"）；
3. 判定闸门缺口——B7 对账（Task 4）是事后检测"锚点变了但无对应操作"，
   写入前判定是事前闸门"写状态前先确认有支撑"，两者职责不同，需新增。

## 第二章：修复方案

### 方案描述

1. **homura_config.json**（落 `agent_config/homura/`）：对照 U0 pyi AgentConfig
   形状（id/permissions/tools/model）。permissions 为 {agent, action,
   resource, effect} 四元组、agent 统一 "homura"（subagent 内部身份）：
   - `.anchors/**` read/write allow（状态锚点读写域）；
   - `public/**` 与 `modules/**` read allow、write/delete deny（只读；
     public/ 是 Geass 域，Homura 严禁写入）；
   - model 取项目测试惯例 "gpt-4o"；tools 白名单为基本文件操作工具
     （Write/Read/Grep/Glob/SearchReplace/SearchCodebase/LS/GetDiagnostics
     等）+ 状态管理/交互工具（TodoWrite/Skill/NotifyUser/AskUserQuestion
     等）。
2. **homura_prompt.md**（落 `agent_config/homura/`）：功能角色描述——状态
   管理者，负责"未闭合→已闭合"状态变迁写入，写前必须依据 U2 写入前判定
   记录（supported=True 才写、False 拒绝写入等待支撑事件）；**不写入外部
   标识 "Homura" 或层级描述**（prompt 内部不出现该名字本身）。
3. **A3 声明层补兜底**（5.3）：`a3_declaration.py` DEFAULT_DECLARATIONS 补
   `{"agent": "*", "action": "write", "resource": ".anchors/**", "effect":
   "deny"}`——Homura allow 条目（大写 Homura，与声明层既有约定一致）+
   * deny 兜底，格式对齐 schema 四元组 + wildcard + deny>ask>allow。
4. **U2 写入前判定**（5.4）：`u2_upgrade_reconcile.py` 新增
   `produce_write_before_decision(checkpoint_ref, claimed_state)`——经
   set_ledger 注入的 ledger replay(checkpoint_ref) 事件流中是否存在治理性
   来源事件（人类裁决/规则引擎/GN-004，系统自动标注不算）且其
   closure_status == claimed_state；返回 WriteBeforeDecision
   （checkpoint_ref/claimed_state/supported/evidence_refs/decision：
   通过/不通过）。无支撑 → supported=False、decision="不通过"，**不阻断**
   （不抛阻断类异常，仅返回判定记录）。零跨模块导入；`__init__.py` 导出。
5. **测试**：
   - `test_u2_write_before_decision.py`（U2 侧，13 例）：有支撑→True；
     无支撑（空列表/CheckpointNotFoundError/系统自动事件/claimed_state
     不匹配）→False 不阻断；GN-004 审查结论支撑（S3b 预留）；边界
     ValueError/ProjectionNotReadyError；导出检查。
   - `test_homura_boundary.py`（U3 侧，13 例）：A3 边界拦截（executor 写
     .anchors→deny、Homura 写 .anchors→allow、** 跨层、Homura 写 public→
     deny、compile_declarations+evaluate 双入口、DEFAULT_DECLARATIONS 含
     Homura 锚点条目）+ homura_config.json 结构合法性（U0 pyi 形状字段
     齐全、effect/action 枚举合法、deny/allow 覆盖正确、tools 白名单）。
6. **.anchors/**（项目根）：创建 S2 锚点落盘目录（含 .gitkeep）。

### 替代方案

- 写入前判定直接跨模块 import GN-004 语义审查 → **否决**：违反"禁止跨
  模块导入"硬约束；S2 阶段 GN-004 未立起，语义审查属 S3b 范围。采用 U2
  投影器规则级比对（set_ledger 注入 ledger replay），S3b 接入后 GN-004
  结论事件（source=GN-004）自动纳入支撑来源，无需改代码。
- 锚点兜底 deny 只放 AgentConfig 层（homura_config.json 的 permissions）
  → **否决**：AgentConfig 是 Homura 单 agent 的自我约束，A3 声明层是全局
  控制面硬拦（S1 已验证路径）；非 Homura agent 写锚点必须由 A3 层 deny，
  不能依赖 Homura 自己的配置自觉。
- 写入前判定并入 B7 reconcile_anchors（复用三方对账）→ **否决**：B7 是
  事后对账（锚点已变后检测"无对应操作→人类介入标记"），写入前判定是事
  前闸门（写前确认"有对应操作→允许写入"），时机与语义不同，分开实现职责
  清晰；复用 `_replay_events` 归一逻辑避免重复。
- 写入前判定对无支撑场景抛阻断异常 → **否决**：tasks.md Task 5 5.4 要求
  "无事件支撑 → supported=False（不阻断）"——判定记录是供 Homura 消费的
  语义输入，阻断由 Homura/编排层决定，U2 投影器只产出不裁决。

### 风险评估

- **schema 与模块侧声明不一致**：`public/config_template/resource_boundary_
  declaration.schema.json` 的 defaults.declarations 未含 `*` deny
  `.anchors/**`（S1 冻结时未补），本次因 public/ 只读约束**不修改 schema**，
  实际生效声明以 a3_declaration.py DEFAULT_DECLARATIONS 为准。差异在
  S2 阶段可接受（a3 是实现层），待 S7/契约流程经人类授权后同步 schema
  （未闭合项）。
- **test_a3.py 注释过时**：`test_installed_rule_count` 注释仍写"5 条内置
  声明"，实为 6 条——断言只查 installed==1 与规则名，不受影响；注释未改
  避免触碰既有测试文件（回归风险零）。
- **进程级状态**：判定依赖 set_ledger 注入的 _LEDGER（进程级），未注入 →
  ProjectionNotReadyError（素材不足，非阻断场景，对齐 B7 既有行为）。
- **model 占位**：homura_config.json 的 model 用 "gpt-4o"（项目测试惯例），
  实际拉起时由编排层按需替换。
- 全部新增逻辑零跨模块导入、零 public/ 写操作。

## 第三章：实现步骤

- [x] 1. 读取既有结构：a3_declaration.py（A3 声明层/compile/install/evaluate
      惯例）、U0_kernel_adapter.pyi（AgentConfig 形状）、resource_boundary_
      declaration.schema.json（声明 DSL 约束）、u2_upgrade_reconcile.py
      （set_ledger/set_gateway 注入惯例、_replay_events）、u2_state_projection.py
      （GovernanceEvent/Ledger）、u2_closure_validation.py（B3 三值常量）、
      __init__.py（导出惯例）、exceptions.py、test_a3.py 与 test_u2_b8b7.py
      （测试惯例）、tasks.md Task 5 原文、opencode 仓库 agent permission
      结构（只读参考）。
- [x] 2. 创建 `d:/eureka_agent/.anchors/`（S2 锚点落盘目录，含 .gitkeep）。
- [x] 3. 新建 `homura_config.json` + `homura_prompt.md`（agent_config/homura/）。
- [x] 4. 修改 `a3_declaration.py`：DEFAULT_DECLARATIONS 补 `*` deny
      `.anchors/**` 兜底条目 + 更新声明说明注释。
- [x] 5. `u2_upgrade_reconcile.py` 新增 WriteBeforeDecision 类型 +
      produce_write_before_decision（复用 _replay_events/CLOSURE_STATUSES）；
      更新 docstring；`__init__.py` 导出 2 个新公开 API。
- [x] 6. 新建 `test_u2_write_before_decision.py`（13 例）。
- [x] 7. 新建 `test_homura_boundary.py`（8 例 A3 边界 + 5 例 config 结构）。
- [x] 8. 验证：U2 四个既有测试 + 新增 + U3 test_a3 回归 + 新增 + 编辑器
      诊断零错误 → 写本第二落点文档。

## 第四章：预期效果

### 验证方式

- U2 回归（在 `d:\eureka_agent\modules\模块2_状态投影引擎`）：
  - `python test_u2.py` → Ran 34 tests OK（B1 回归无损）；
  - `python test_u2_b2.py` → Ran 33 tests OK（B2 回归无损）；
  - `python test_u2_b3b5.py` → Ran 34 tests OK（B3B5 回归无损）；
  - `python test_u2_b8b7.py` → Ran 23 tests OK（B8B7 回归无损）；
  - `python test_u2_write_before_decision.py` → Ran 13 tests OK（新增）。
- U3 回归（在 `d:\eureka_agent\modules\模块3_控制面闸门`）：
  - `python test_a3.py` → Ran 31 tests OK（S1 路径回归无损）；
  - `python test_homura_boundary.py` → Ran 13 tests OK（新增）。
- 核心路径用例：
  - `test_non_homura_write_anchor_denied`——executor 写 `.anchors/task1.md`
    → deny（* 兜底生效）；
  - `test_homura_write_anchor_allowed`——Homura 写 `.anchors/task1.md` →
    allow（具体 agent 优先于 * 兜底）；
  - `test_human_decision_supports_write`——事件流有 source=人类裁决 +
    closure_status=已闭合 → supported=True、decision="通过"；
  - `test_no_events_unsupported_not_blocked`——无事件 → supported=False、
    decision="不通过"，不阻断。
- 编辑器诊断（GetDiagnostics）零错误。

### 回滚方案

- 回退点：Task 3 闭合点（B3 判定就位版本）。
- 若判定语义需调整，仅需修改 `u2_upgrade_reconcile.py` 的
  `_SUPPORTING_SOURCES` 与比对规则，不触及 B1 投影管线、B2 检测、B3B5
  判定与既有公开签名（新增为向后兼容扩展）。
- 若声明兜底需回退，仅移除 a3_declaration.py DEFAULT_DECLARATIONS 的
  `*` deny `.anchors/**` 条目并重装——但将恢复"非 Homura 写锚点透传
  allow"缺口（不建议，测试会失败）。
- homura_config.json / homura_prompt.md 为纯配置产物，删除即可回退；.anchors/
  为空目录（仅 .gitkeep），删除无副作用。

---

## 三段交接

### (1) 工程过程

- 已按顺序完成：s0401 写前闸门判定（本次写入目标均为 modules/ 免检通行区
  + .trae/documents/ 交接锚点，不触碰 public//.trae/rules//AGENTS.md →
  ALLOWED）→ 读取 a3_declaration.py / U0_kernel_adapter.pyi /
  resource_boundary_declaration.schema.json / u2_upgrade_reconcile.py /
  u2_state_projection.py / u2_closure_validation.py / __init__.py /
  exceptions.py / test_a3.py / test_u2_b8b7.py / tasks.md Task 5 / opencode
  agent permission 结构 → 创建 `.anchors/` → 新建 homura_config.json +
  homura_prompt.md → 修改 a3_declaration.py（补 * deny .anchors/** 兜底）→
  u2_upgrade_reconcile.py 新增 produce_write_before_decision +
  __init__.py 导出 → 新建 test_u2_write_before_decision.py（13 例）+
  test_homura_boundary.py（13 例）→ 运行 U2 回归（34/33/34/23 OK）+
  新增（13 OK）+ U3 回归（test_a3 31 OK）+ 新增（13 OK）+ 编辑器诊断零错误
  → 写入本第二落点文档。

### (2) 交接状态

- Task 5（Homura Agent 立起）：**已闭合**（8 项交付物全部落盘；U2 回归
  34+33+34+23 例无损 + 新增 13 例全过；U3 回归 test_a3 31 例无损 + 新增
  13 例全过；编辑器诊断零错误；零跨模块导入；零 public/ 写操作）。
- 未闭合项：
  - U6 信号网关真实接入（Task 6 做 U6 stub 后由编排层 set_gateway 注入，
    B8 升级信号从"降级日志"切换为真实 notify）——与 Task 5 无硬依赖；
  - S3b GN-004 语义审查接入（GN-004 立起后事件流出现审查_结论事件，
    source=GN-004 自动纳入写入前判定支撑来源，produce_write_before_decision
    无需改代码）；
  - `resource_boundary_declaration.schema.json` defaults 与模块侧声明的
    同步（public/ 只读约束下未改 schema，待人类/契约流程经 s0601 授权后
    补 `*` deny `.anchors/**` 默认条目）；
  - S2 集成验证：编排层注入真实 U1 ledger 后，Homura 经
    produce_write_before_decision 判定"该不该改、改成什么"再写锚点的端到端
    通路（Task 7 跨进程通道 + 集成验证承接）。

### (3) 最终结果

- 产出物清单：
  - `d:/eureka_agent/modules/模块2_状态投影引擎/agent_config/homura/homura_config.json`
    （AgentConfig：permissions 四元组 + tools 白名单）
  - `d:/eureka_agent/modules/模块2_状态投影引擎/agent_config/homura/homura_prompt.md`
    （状态管理者角色 prompt，不含外部标识）
  - `d:/eureka_agent/modules/模块2_状态投影引擎/u2_upgrade_reconcile.py`
    （新增 produce_write_before_decision + WriteBeforeDecision）
  - `d:/eureka_agent/modules/模块2_状态投影引擎/__init__.py`（公开 API
    35 → 37 个，新增 2 个）
  - `d:/eureka_agent/modules/模块2_状态投影引擎/test_u2_write_before_decision.py`
    （13 例）
  - `d:/eureka_agent/modules/模块3_控制面闸门/a3_declaration.py`
    （DEFAULT_DECLARATIONS 补 * deny .anchors/** 兜底，5 → 6 条）
  - `d:/eureka_agent/modules/模块3_控制面闸门/test_homura_boundary.py`
    （13 例：A3 边界拦截 + config 结构合法性）
  - `d:/eureka_agent/.anchors/.gitkeep`（S2 锚点落盘目录）
  - 本文档（第二落点）
- 验证结论：
  - `python test_u2.py` → Ran 34 tests OK；`python test_u2_b2.py` → Ran 33
    tests OK；`python test_u2_b3b5.py` → Ran 34 tests OK；
    `python test_u2_b8b7.py` → Ran 23 tests OK（U2 既有测试全部无损）；
  - `python test_u2_write_before_decision.py` → Ran 13 tests OK；
  - `python test_a3.py` → Ran 31 tests OK（S1 回归无损）；
  - `python test_homura_boundary.py` → Ran 13 tests OK；
  - 编辑器诊断零错误；未触碰 public/ 契约；零跨模块导入（U1 回放经
    set_ledger 注入的 ledger replay）；Homura AgentConfig 的 public/**
    modules/** 写操作全部 deny（Geass 域保护）。
- 下一步接续：Task 6（U6 信号骨架 stub）并行中（[P]-1 组）；Task 7（U0
  跨进程通道）串行收尾；S2 集成验证时经 produce_write_before_decision 验证
  "状态变迁写入有事件流支撑"门槛。
