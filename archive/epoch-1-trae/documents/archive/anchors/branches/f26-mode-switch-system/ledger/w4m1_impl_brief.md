# W4-M1 · f26 madoka 实现 · 实施 brief（逐 WP 状态 / 改文件 / 证据 / 未落 / 测试计划）

> **角色**：W4-M1（f26 madoka 实现组 lead；S5_REPLAN_v2 §W4-M1：「f26 madoka 实现（WP1→WP2→WP3/5/6/7/9）」）。
> **本波边界（人类约束）**：**不跑 live、不起 dev、不改 `current-note` / `public/` / 用户 `DECISION_SHEET`**；最多拉 2 个叶（实际拉 2 个）；`模块3` madoka 单写；U0 TK-3 本支线使用；不写 cherry（W2-C2 占 TK-1）；不写 f28 token。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md`(328 行)/`topology.md`(458)/`tasks.md`(301)/`checklist.md`(433)+`note.md`；另读 `s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_03_alignment}.md`、`s5-finalization/ledger/branch_gap_audit.md`、`f26/ledger/{w2c_static_brief,s0601_q1_semantic_separation,w2c_brand_inventory}.md`、f25 `ledger/w1a_semantic_freeze.md`、madoka 现有代码/契约、`test_reports/f26/wp7_capability/madoka_manifest.json`。
> **叶 task_id（拉起方捕获、逐字）**：
> - 叶 A（module7 Q1 编译面）：`ses_e48a5e0f5ffe1FWVyWfHzAQ5UV`
> - 叶 B（prompt 段 + public patch）：`ses_e48a5c74cffedZQgqZ0orClypD`
> - 其余 = 主线程内联（`W4-M1 lead`）。
> **非声明**：本 brief **不宣称** f26 / C1–C9 / Q1 / Q14 / V3 / 坐签① 闭合；不把编译/单测写成 C5 或人类签收。三值以证据原文为准。

---

## 〇、首屏结论（逐 WP 状态）

> 编号说明：本节 WP 编号 = W4-M1 任务书编号（WP1 启闭 / WP2 自压缩 / WP3·5·6·7·9 见下），**不是** f26 原 topology 的 WP0–WP9 编号；映射列同时给出 f26 原 WP。

| W4-M1 WP | f26 原 WP | 状态 | 代码/产物 | 证据 |
|---|---|---|---|---|
| **WP1** madoka 开关/配置/状态机 | WP6+WP7（后端面） | **代码级已实现（静态）** | `模块3/madoka_state.py`；`模块0/u0_madoka_gate.py`；`模块0/u0_http_bridge.py` 新端点 | `test_reports/f26/w4m1/wp1_wp3_green/`、`u0_green/`、`u0_routes/` |
| **WP2** 自压缩 / 上下文保护 | WP3 | **代码级已实现（静态）** | `u0_madoka_gate.compaction_available` 组合 madoka 门；`madoka_state.context_preserved` | 同上 + `q1_prompt` |
| **WP3** 三档行为（Q1 语义） | WP1/WP2/WP9 | **代码级已实现（静态）** | 模块7 两字段；模块3 视图/编排消费；prompt 两段 | `wp1_u7/`、`wp1_wp3_green/`、`q1_prompt/` |
| **WP5** 权限/治理 | WP2 | **代码级已实现（静态）** | `madoka_orchestrator.is_human_review_required(..., strategy=)`；U0 传策略；chat 态治理上交拒绝 | `wp1_wp3_green/`、`u0_green/` |
| **WP6** UI 能力面 | WP7 | **后端面已实现 / UI 面未落** | 桥 `GET/POST /api/madoka/state` + 43 项能力快照；U0 治理/压缩/续跑门控 | `u0_routes/`；**cherry/kernel 30 项 open 无写权** |
| **WP7** 自动继续 | Q14 | **代码级已实现（静态）** | `u0_governance_consumer._maybe_auto_continue` + 护栏 + 终态接线 | `u0_green/`、`u0_red/` |
| **WP9** 事件/观测 | WP9/U1 | **代码级已实现（静态）** | `madoka_state` 审计/快照；U1 方案 A 前缀常量；Q1 prompt 段 | `wp1_wp3_red/`、`q1_prompt_red/`、`u0_red/` |

**public 越界**：**零**。`public/` 未改；U7 schema/pyi/presets 只出 patch（`ledger/patches/public_u7_semantic_separation.patch.md`）。

---

## 一、WP1 · madoka 开关 / 配置 / 状态机（关 eureka = 关 Madoka = 纯 chatbox）

### 实现
- 新增 `modules/模块3_控制面闸门/madoka_state.py`：
  - **单一状态源**：`enabled`（True=eureka / False=chatbox）+ `phase` + `tier` + `session_id` + `revision`；`MADOKA_ON="eureka"` / `MADOKA_OFF="chatbox"`。
  - **幂等**：同状态重复设置不增 revision、不写审计；切换写 append-only 审计（`ts/event/from/to/actor/revision`）。
  - **上下文保持**：`set_enabled(..., session_id=)` 只切层，不重置会话；`context_preserved(before, after)`。
  - **chat 态档位不生效且不报错**：`set_tier()` 接受；`effective_tier()` 在关闭态返回 `None`。
  - **配置持久化**：`madoka_state.json`（原子写；`EUREKA_MADOKA_STATE_PATH` 可覆盖），重启回放；默认 `enabled=True`（保持既有未接线行为）。
  - **43 项能力集合**（与 WP7 `madoka_manifest.json` 对齐）：`is_capability_available(id)`；启闭本体/挂点（`ALWAYS_AVAILABLE_CAPABILITIES`）在 chat 态仍可达；未知 id fail-closed。
- 新增 `modules/模块0_核适配层/u0_madoka_gate.py`：U0 侧唯一门控读取面（不复制状态/档位语义）。
- `u0_http_bridge.py` 新增：
  - `GET /api/madoka/state`（公开读）：状态 + 能力逐项布尔 + auto_continue/review_court/human_approval_required。
  - `POST /api/madoka/state`（`X-Eureka-Mode-Token` 机器令牌门，与 F3-A 同一令牌）：`{enabled, session_id?, tier?}`。
  - `GET /api/governance/mode` 增量字段：`madoka_enabled` / `effective_tier` / `decision_source` / `human_approval_required`；`self_compaction_exposed` 改由 madoka 组合门判定。
- 状态机测试：`modules/模块3_控制面闸门/test_madoka_state.py`（默认态 / 关闭态 / 幂等 / 审计 / 上下文 / 能力门 / 持久化回放 / 非法值 / 红先证）。

### 证据
- GREEN：`test_reports/f26/w4m1/wp1_wp3_green/01_python`（含 `test_madoka_state.py`）= PASS。
- 路由：`test_reports/f26/w4m1/u0_routes/01_python` = PASS（madoka 两路由存在）。
- RED：`test_reports/f26/w4m1/wp1_wp3_red/01_python` = FAIL（预期）；失败含 `test_red_first_chat_tier_effective`。

### 未落 / 边界
- **cherry 渲染层启闭 UI / 挂点**：无 TK-1 写权，未改；`MadokaSwitch` 仍以既有 `settings.madokaEnabled` 为渲染层单一源，后端状态需 UI 接通后同步（未接线）。
- **核配置门控**（`agent.eureka` / 三族注册 / 权限编译）未改（cherry 主进程/核侧写面）。
- 默认 `enabled=True` 是未接线时的兼容值，不等于产品默认 chat/eureka 口径。

---

## 二、WP2 · 自压缩 / 上下文保护

### 实现
- `u0_madoka_gate.compaction_available(mode_name, gate)`：**madoka 关闭 → 恒 False**；否则消费既有 `u0_capability_exposure.is_compaction_exposed`（门控仍由模块7 `self_compaction_gate` 单点注入，未复制档位语义）。桥 `GET/POST mode` 的 `self_compaction_exposed` 已改用该组合门。
- 上下文保护：`madoka_state.set_enabled` 不触碰会话；`context_preserved()` 提供启闭前后 session 连续性断言。
- 测试：`test_madoka_state`（上下文/幂等）+ `test_u0_madoka_gate`（chat 态压缩不可达）。

### 未落
- **真实压缩工具暴露链**（核→模型工具清单）未触核；仍以桥/能力面为准（f26 既有口径）。
- **live 上下文连续性**（消息序列连续）未取证（本波禁 live）。

---

## 三、WP3 / WP5 / WP9 · 三档行为 / 权限治理 / 事件观测（Q1 四表面）

### 表面① U7（public）—— **只出 patch，未写 public**
- patch：`.trae/specs/f26-mode-switch-system/ledger/patches/public_u7_semantic_separation.patch.md`
  - schema 1.1.0→1.2.0（可选 `decision_source` / `human_approval_required`，`required` 不变）
  - pyi 1.1.0→1.2.0（两 dataclass 字段 + `is_human_approval_required`）
  - presets 1.0.0→1.1.0（三档显式值；`review_court_active` 恒 true）
  - CHANGELOG 1.2.0 草案
- **过渡回落（pre-s0601）**：`u7_mode_configurator.load_preset` 对已知档位按契约语义回落——狂奔档 = `preauthorized`/`False`；常规/指挥 = `human_approved`/`True`；patch 后显式值优先。

### 表面② U1（事件）—— 方案 A（不改 schema）
- `u0_governance_consumer.MADNESS_PREAUTH_RATIONALE_PREFIX = "【疯狂档预授权】"`；疯狂档自动批准 rationale 使用该常量；`_decision_source_for_actor` 维持：人类 → `人类裁决`；madoka/skip/madness_preauthorized → `规则引擎`（**不冒充人类裁决**）。
- 未改 `public/schema/governance_event_log/...`；方案 B（结构化 `decision_source`）继续未选。

### 表面③ U3（策略 / 编排）—— 代码
- `u7_mode_runtime.U3StrategyView` 增 `decision_source` / `human_approval_required`；`coerce_strategy` 归一（缺失按 `mode_name` 回落：狂奔档 preauthorized/False，其余 human_approved/True）；新增 `is_human_approval_required()` / `get_decision_source()`。
- `madoka_orchestrator.is_human_review_required(payload, mode_name=None, strategy=None)`：**优先消费策略字段**（`human_approval_required=False` → 免裁决）；`True` 时仍按信封规则（`skip_human_review` 通路保持）；无 strategy 时回落硬编码档名（向后兼容）。
- `u0_governance_consumer.submit_governance` 传入 `_active_strategy()`；**chatbox 态直接拒绝治理上交**（`rejected=madoka_inactive`）。

### 表面④ prompt —— 代码资产
- `prompt_segments/command_discipline.py`：
  - 指挥段：「本档决策来源 = 人类批准：…不得把『自主执行』表述为『已获人类预授权』」。
  - 疯狂段：「本档决策来源 = 人类预授权（≠人类批准）：…不得把预授权写成『人类批准』」。
- 测试：`test_prompt_segments.py` 新增 D1 正向 3 条 + 红先证 1 条。

### 证据
- `test_reports/f26/w4m1/wp1_u7`（模块7 GREEN 34 passed/1 skipped/15 subtests；RED 1 failed 预期）
- `test_reports/f26/w4m1/q1_prompt`（GREEN 23 passed/8 skipped；RED 8 failed 预期）
- `test_reports/f26/w4m1/wp1_wp3_green`（66 passed/4 skipped/15 subtests）
- `test_reports/f26/w4m1/u0_green`（consumer/bridge/compaction/prompt 回归 = PASS）

### 未落
- **s0601 未提交 / public 未落**：U7 契约字段仍只在实现与 patch 中；`RulesetPreset`/`U3Strategy` 已比现行 `.pyi` 多两字段——`test_u7.py::test_dataclass_field_order_matches_stub` 已按「patch 后预期」调整，**patch 未应用前属显式契约领先偏差**，须 s0601 后重跑契约对位。
- 真实 U1 事件落账断言（B1/B2）未跑 live；仅常量/映射静态。
- 三档行为 MDLT（Q3：疯狂 0 question / 指挥关键分叉请示）未跑。

---

## 四、WP6 · UI 能力面（Q2/Q8 C5 全能力）—— 后端已门控，UI/核面未落

### 已实现（可写面内）
- 桥 `GET /api/madoka/state` 输出 **43 项能力逐项布尔** + `mode/enabled/tier/effective_tier`；chat 态非 always-available 项 = False。
- 真正消费门控的 U0 执行点：治理通路（`governance_available`：`u0-bridge-spawn` + `eureka-agent-routing`）、自压缩、auto_continue、审查庭。
- `capability_snapshot()` 明确标注「逐项布尔 = 状态源投影，不是门控点已实现证明」。

### 未落（无写权 / 需跨支线）
- **cherry 主进程 30 项 open**（`eureka-agent-routing` / `EurekaAgentService` / `kernel.ensureReady` / 三族注册 / 权限编译 / A3 / 桥 spawn / checkpoint / U6 / IDE / blackbox / 多开 / 委派森林 / 系统提示 / cwd / 空 model / topicPosition / 核镜像 / 看门狗 / dev-only / 自迭代等）：**未实现**（`w2c_static_brief §二` 逐项 owner 表；TK-1 被 W2-C2 占用）。
- **cherry 渲染层**：`MadokaSwitch` 现有 route guard 已覆盖部分 UI（WP7 13/43 covered），其余入口未改。
- 因此 **C5「关=一切 eureka 特有面不可达」仍不成立**；本波只落后端可写面，**不得称 C5 闭合**。

---

## 五、WP7 · 自动继续（Q14）

### 实现（本支线直接接线）
- `u0_governance_consumer._maybe_auto_continue(submission_id)`：
  - 触发条件：`execution_succeeded` 终态 + `session_id` 存在 + **madoka 开启** + `u7_mode_runtime.is_auto_continue_enabled()`。
  - 发送：同会话一条中性「继续」prompt（`agent="eureka"`，经 `_STATE.send_prompt_fn` 或 `u0_kernel_adapter.send_prompt`）。
  - 护栏：单 submission 1 次（`_AUTO_CONTINUE_DONE`）；单会话 ≤3（`AUTO_CONTINUE_MAX_PER_SESSION`）；chatbox 态 0；`human_approved`/`dispatch` 等中间态**故意不触发**（避免重复执行）；失败仅日志不改结算。
  - 接线点：`report_submission_execution` 成功终态后。
- 测试：`test_u0_madoka_gate.py::TestAutoContinue`（1 次 / chat 0 / 非成功 0 / 无会话 0 / 幂等 / 会话预算 3 / 红先证）。

### 双通道 / 红队计划（本波只设计，不跑）
- **通道 A（已落静态子集）**：上述单测 + 红先证（chat 态强制续跑应 AssertionError）。
- **通道 B（MDLT，待 live 窗）**：指挥档注入 → 检查点闭合后无人类消息仍继续；疯狂档 → 不暂停；常规档 → 等待人类；逐环机判（无人类消息、下一回合出现、`auto_continue` 桥回读）。
- **红队**：`auto_continue=false` 强制续跑 → 必须拒绝；chat 态续跑 → 必须拒绝；无界续跑 → 预算/墙早停；错误会话 → 拒绝。
- **前置**：Q1 契约口径一致；U3 消费点已落（本波）；live 窗 + F3-A 令牌门 + F40 适配器。

### 未落
- 非 `execution_succeeded` 终态（`human_approved` / `dispatch` / `question 已解决`）的自动续跑语义**未接线**——当前实现以「成功终态」为唯一触发，属保守子集；若人类要求更早续跑需另裁（避免重复执行）。
- **live 未跑**；`auto_continue` 在真实桥/核链路的端到端未取证。

---

## 六、WP9 · 事件 / 观测

- `madoka_state` 审计 append-only（`modules/模块3/data/logs/madoka_state_events.jsonl`；`EUREKA_MADOKA_AUDIT_PATH` 可覆盖）；`snapshot()` / `capability_snapshot()` 供桥读。
- 桥 `GET /api/madoka/state` 可观测；`GET /api/governance/mode` 增量字段可观测。
- U1 侧：疯狂档预授权前缀常量化；不扩展 U1 schema（方案 A）。
- 未落：U1 结构化 `decision_source`（方案 B）未做；事件级 live 观测未跑。

---

## 七、改文件清单（逐文件）

**新增**
- `modules/模块3_控制面闸门/madoka_state.py`
- `modules/模块3_控制面闸门/test_madoka_state.py`
- `modules/模块3_控制面闸门/test_madoka_q1_semantics.py`
- `modules/模块0_核适配层/u0_madoka_gate.py`
- `modules/模块0_核适配层/test_u0_madoka_gate.py`
- `.trae/specs/f26-mode-switch-system/ledger/patches/public_u7_semantic_separation.patch.md`
- `.trae/specs/f26-mode-switch-system/ledger/w4m1_impl_brief.md`（本文件）

**修改**
- `modules/模块7_档位配置器/u7_mode_configurator.py`（Q1 两字段 / 访问器 / 过渡回落；叶 A）
- `modules/模块7_档位配置器/test_u7.py`（Q1 测试；叶 A）
- `modules/模块0_核适配层/prompt_segments/command_discipline.py`（Q1 两句；叶 B）
- `modules/模块0_核适配层/test_prompt_segments.py`（D1 测试；叶 B）
- `modules/模块3_控制面闸门/u7_mode_runtime.py`（Q1 字段 / madoka 门控 / auto_continue 消费）
- `modules/模块3_控制面闸门/madoka_orchestrator.py`（策略消费 `strategy=`）
- `modules/模块0_核适配层/u0_governance_consumer.py`（Q14 auto_continue / U1 前缀常量 / 治理上交 madoka 门 / 传策略）
- `modules/模块0_核适配层/u0_http_bridge.py`（madoka 端点 / mode 增量字段 / 压缩组合门）
- `modules/模块0_核适配层/test_u0_bridge_f26_f28_routes.py`（madoka 路由断言）

**未改（越界声明）**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、cherry（TK-1）、f28 token、`opencode/`、rules/AGENTS。

---

## 八、测试 / 证据（全部经 F40 唯一入口）

| 运行 | evidence-dir | 结果 |
|---|---|---|
| 模块3 状态机 + Q1 + 运行期 + 模块7 GREEN | `test_reports/f26/w4m1/wp1_wp3_green` | `66 passed, 4 skipped, 15 subtests`；adapter PASS；wall 2.649s |
| 同上 RED（`F26_RED_FIRST=1`） | `test_reports/f26/w4m1/wp1_wp3_red` | `7 failed, 63 passed`；adapter FAIL（预期红）；wall 2.643s |
| 叶 A 模块7 GREEN / RED | `test_reports/f26/w4m1/wp1_u7` / `wp1_u7_red` | 34P/1S/15 sub；RED 1F 预期；wall ~1.6s |
| 叶 B prompt GREEN / RED | `test_reports/f26/w4m1/q1_prompt` / `q1_prompt_red` | 23P/8S；RED 8F 预期；wall ~2.1–2.6s |
| U0 新测 + consumer/bridge/compaction/prompt GREEN | `test_reports/f26/w4m1/u0_green` | PASS；wall 4.163s |
| U0 RED | `test_reports/f26/w4m1/u0_red` | `9 failed, 33 passed`；FAIL（预期）；wall 2.096s |
| U0 核心回归（u0/http/mode_control/e22） | `test_reports/f26/w4m1/u0_regression` | PASS；wall 43.477s |
| 路由 + madoka 门 GREEN | `test_reports/f26/w4m1/u0_routes` | PASS；wall 2.13s |
| **终态合并 GREEN**（8 文件） | `test_reports/f26/w4m1/final_green` | `104 passed, 13 skipped, 15 subtests`；adapter PASS；wall 2.098s |

- 适配器参数：`case=120s / whole=300s`，`--approved-overrun --approval-ref W4-M1-f26-static-20261108`（>120s 的 whole 上限，≤5min；未越过人类 >5min 授权门）。
- 红先证：模块3 / 模块7 / prompt / U0 各有反事实 RED；RED 侧失败测试名已落 stdout.log。
- **public 指纹（未授权改动 = 0）**：`governance_mode_preset.schema.json` 4190B `779E60B9…C82A`；`U7_mode_configurator.pyi` 2783B `AF8D156F…11D9`；`governance_mode_preset.presets.json` 1576B `08BA1AB7…616F` —— 与 pre-s0601 基线逐字节一致。
- **未跑**：live / dev / CDP / MDLT（通道 B）；接口 typecheck 未改 TS，无新增 typecheck 需求。

---

## 九、未落 / 残余（显式三值）

| # | 残余 | 三值 | 归属 |
|---|---|---|---|
| R1 | U7 s0601 未提交；public 未落；实现已领先契约两字段 | **未闭合（patch 已备）** | Geass/人类 + f26 |
| R2 | cherry 主进程 / 核侧 / 渲染层 30 项能力门控未实现 | **未闭合** | f26 WP7 + 各 owner（TK-1 被 W2-C2 占） |
| R3 | C5「全能力不可达」未成立（仅后端可写面） | **未闭合** | f26 WP7 / C5 |
| R4 | Q14 live / 通道 B / 红队未跑 | **未闭合** | f26 W5 live 窗 |
| R5 | 非成功终态的 auto_continue 语义未接线（保守子集） | **当前不可判定（待裁）** | 人类 / f26 |
| R6 | 启闭 UI↔后端状态同步未接线（cherry） | **未闭合** | cherry TK-1 |
| R7 | 共享桥 8770 未重启（新码生产生效需协同窗口） | **BLOCKED（协同窗口）** | 协同 |
| R8 | U1 方案 B（结构化 decision_source）未做 | **未做（方案 A 已落）** | f26（可选增强） |
| R9 | 上下文连续性 live 证据未取 | **未闭合** | live 窗 |

**不宣称**：Q1 / Q2 / Q8 / Q14 / C1–C9 / WP 闭合 / f26 闭合 / 坐签① 均未发生。

---

## 十、三段交接 + wall

- **(1) 工程过程**：读四锚 + 裁决对齐 + W2-C/Q1 包 + 现有 madoka 代码/契约 + WP7 manifest → 拉叶 A（module7 Q1）/ 叶 B（prompt + patch）→ 主线程落 `madoka_state`、U0 门控、桥端点、Q14、编排消费 → F40 双跑（GREEN/RED）→ 本 brief + 四锚/ledger append。
- **(2) 交接状态**：**未闭合**。WP1/2/3/5/7/9 静态代码面已落；WP6 仅后端面；R1–R9 显式登记；live/MDLT 未跑。
- **(3) 最终结果**：代码 + 测试 + patch + 本 brief；public/current-note/cherry 零改动。
- **wall**：测试装置累计 wall ≈ 60s（GREEN 2.65 + RED 2.64 + 叶A 3.2 + 叶B 4.7 + u0 4.16 + u0red 2.1 + 回归 43.5 + 路由 2.1，取整）；外加文档/代码编辑时间未仪器化；**无 live / 无 dev / 无端口占用 / 无共享核桥触碰 / 无无界循环**。所有正式测试经 F40；单次 ≤5min。
