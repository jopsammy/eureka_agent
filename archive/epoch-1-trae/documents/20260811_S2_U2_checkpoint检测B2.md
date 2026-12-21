---
timestamp: "2026-08-11"
issue_id: "S2-Task2-20260811-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块2_状态投影引擎/u2_checkpoint_detection.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/u2_state_projection.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/__init__.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/test_u2_b2.py"
  - "d:/eureka_agent/public/interface_stub/U2_state_projection.pyi"
  - "d:/eureka_agent/public/schema/stage_seam_contract.schema.json"
  - "d:/eureka_agent/public/schema/governance_event_log.schema.json"
  - "d:/eureka_agent/.trae/specs/s2-continuity/tasks.md"
affected_modules: ["模块2_状态投影引擎"]
---

# 20260811 S2 Task 2 U2 checkpoint 边界显式检测（B2）实现记录

> 对应 tasks.md Task 2（U2 填肉——checkpoint 边界显式检测 B2），
> subagent_type=general_purpose_task。在 Task 1（B1 状态断面投影）之上实现两种
> checkpoint 边界信号的显式检测与信号输出（投影管线 + U1 落账）。

## 第一章：问题分析

### 问题现象

Task 1 完成后 U2 已有投影管线（feed_event → StateProjectionProjector → CrossSection），
但 checkpoint 边界无从产生：没有"spec/plan 模式启动"与"agent 声称步骤完成"的
信号检测入口，事件流中的完成声明不会被投影为 checkpoint 状态。S2 spec §五-2 要求
U2 检测 `spec_plan_start` 与 `plan_step_complete` 两种信号（六稿 §5.6），格式对齐
`stage_seam_contract.schema.json` 的 `checkpoint_signal` definition。

### 影响范围

- 模块2_状态投影引擎（U2）：B2 是 B3 三值闭合判定的触发源（checkpoint 信号 → 判定），
  也是 S2 压测门槛②（步骤完成 → checkpoint 边界被检测到）的直接实现者。
- 下游 S3b（GN-004 审查对照物）依赖 B2 产生的 checkpoint 信号序列。

### 根因分析

B2 属 S2 既定演进：Task 1 只交付投影（被动消费事件），Task 2 补检测（主动识别
边界）。信号来源分两路：模式标记字段（Madoka 拼入上下文）与事件流完成声明文本。

## 第二章：修复方案

### 方案描述

新建 `u2_checkpoint_detection.py`（B2 检测器），修改 `u2_state_projection.py`
（落账辅助 + Ledger 协议扩展），更新 `__init__.py` 导出，新增 `test_u2_b2.py`：

1. **`detect_spec_plan_start(stage_id, mode_marker, timestamp=None)`**：
   mode_marker 规范化（去空白/小写/'-'归一 '_'）命中标记集合
   {spec, plan, spec_plan, specplan, plan_mode, spec_mode} → 信号
   `{stage_id, step_id: "start", boundary_type: "spec_plan_start", timestamp}`；
   未命中 / stage_id 空 → None。
2. **`detect_plan_step_complete(stage_id, event, timestamp=None)`**：
   事件 type 为 `session.next.text.ended` / `session.next.step.ended` 且载荷文本
   （优先 data.text / data.delta，回退顶层 text，对齐 U0 sse_mapper 字段惯例）命中
   步骤完成声明的显式正则（"步骤 N 已完成" / "第 N 步完成" / "第1/5步完成" /
   中文数字"第一步已完成"）→ 信号 `{stage_id, step_id: "步N",
   boundary_type: "plan_step_complete", timestamp}`。
3. **`signal_to_event(signal)`**：信号 → 治理事件——event_type=状态_标注、
   source=系统自动、closure_status=当前不可判定（S2 无 GN-004 默认不可判定，对齐
   B3 语义）、checkpoint_ref 从信号 step_id 推导为 `"{stage_id}:{step_id}"`
   （如 "S2:start" / "S2:步2.1"）、id 为 UUID、timestamp 透传。
4. **`emit_checkpoint_signal(signal)`**：信号输出入口——同一治理事件经
   `feed_event` 流入投影管线（新 checkpoint 条目）+ `append_event_to_ledger`
   落入 U1 日志（set_ledger 注入的 ledger append，禁止跨模块导入 U1）。
5. **`u2_state_projection.py` 扩展**：`Ledger` Protocol 增补 `append` 方法声明；
   新增 `append_event_to_ledger(event)`——ledger 未注入 / 缺 append 时记录 warning
   降级（不阻断投影管线），正常时 `ledger.append(event)`。
6. **timestamp 契约**：显式传入的 timestamp 经 `datetime.fromisoformat` 校验
   （ISO 8601 且含时区），非法抛 ValueError；缺省取当前本地时间
   （`datetime.now().astimezone().isoformat()`）。

### 替代方案

- 把 B2 并入 `u2_state_projection.py` → **否决**：检测与投影职责分离，独立文件
  内聚更清晰；tasks.md 允许新增文件（`__init__.py` 导出新 API 即可）。
- 用 ML/统计分类识别边界 → **否决**：spec §五-2 硬约束——显式边界检测，禁止
  机器学习/事件模式分类器。
- `emit` 内部强制要求 ledger append（缺省抛错）→ **否决**：B1 阶段注入的仅回放
  ledger（`_MockLedger` 等）无 append，强约束会破坏 B1 34 例且阻断投影管线；
  采用"降级不阻断"（warning + 照常投影），真实 U1 接入后 append 自然生效。

### 风险评估

- jsonschema 4.19+ 默认 `FormatChecker` 已移除 date-time 格式检查——测试中显式注册
  date-time checker（`datetime.fromisoformat` 实现）确保 `checkpoint_signal`
  definition 的 timestamp format 约束可被校验；检测函数对显式 timestamp 的
  ISO 校验（含时区）保证信号格式契约不依赖调用方自觉。
- 完成声明正则覆盖 S2 压测用例全部声言形式（Case 1"第N步/第X步已完成"、Case 2
  "第1/5步完成"）；若 S3b 后出现新声言形式，仅需扩展 `_STEP_COMPLETE_PATTERNS`
  元组，不影响检测流程。

## 第三章：实现步骤

- [x] 1. 修改 `u2_state_projection.py`：文件头 docstring 更新；`Ledger` Protocol
  增补 `append` 方法声明；`set_ledger` 之后新增 `append_event_to_ledger(event)`
  （落账 + 降级策略）。
- [x] 2. 新建 `u2_checkpoint_detection.py`：CheckpointSignal 类型、边界类型常量、
  spec/plan 模式标记集合、完成声明显式正则、`detect_spec_plan_start` /
  `detect_plan_step_complete` / `signal_to_event` / `emit_checkpoint_signal`。
- [x] 3. 更新 `__init__.py`：导出 CheckpointSignal、detect_spec_plan_start、
  detect_plan_step_complete、signal_to_event、emit_checkpoint_signal、
  append_event_to_ledger（公开 API 共 21 个）。
- [x] 4. 新建 `test_u2_b2.py`：TestDetectSpecPlanStart（9 例）、
  TestDetectPlanStepComplete（10 例）、TestSignalToEvent（4 例）、
  TestEmitCheckpointSignal（4 例）、TestSignalSchemaAlignment（5 例），共 33 例。
- [x] 5. 验证：`python test_u2.py`（34 例 OK）+ `python test_u2_b2.py`（33 例 OK）
  + `modules/` 目录包导入检查（21 个公开 API）+ 编辑器诊断零错误。

## 第四章：预期效果

### 验证方式

- 在 `d:\eureka_agent\modules\模块2_状态投影引擎` 目录运行
  `python test_u2.py`——34 例全过（B1 回归无损）；`python test_u2_b2.py`——
  33 例全过（"Ran 33 tests / OK"）；
- 在 `d:\eureka_agent\modules` 目录运行
  `python -c "import 模块2_状态投影引擎"`——包导入成功；
- 核心路径用例：
  - `test_emit_feeds_projection_and_appends_ledger`——信号 → 投影器新 checkpoint
    + mock ledger append 被调用且事件字段正确（2.3 完整链路）；
  - `test_spec_plan_start_signal_matches_schema`——信号通过 checkpoint_signal
    definition 校验（含 date-time format）；
  - `test_text_ended_step_complete_signal`——text.ended"步骤 2.1 已完成" →
    step_id=步2.1。

### 回滚方案

- 回退点：Task 1 闭合点（B1 投影管线 + 34 用例版本）。
- 若检测语义需调整，仅需修改 `u2_checkpoint_detection.py` 的模式/标记集合与
  `_STEP_COMPLETE_PATTERNS`，不触及 B1 投影管线与公开签名（新增函数不违反 pyi）。

---

## 三段交接

### (1) 工程过程

- 已按顺序完成：读取 B1 实现 / 接口存根 / stage_seam_contract checkpoint_signal
  definition / governance_event_log schema / U0 事件流形状 / S2 spec 压测用例 →
  扩展 `u2_state_projection.py`（Ledger 协议 append + append_event_to_ledger）→
  新建 `u2_checkpoint_detection.py`（两种信号检测 + 信号→事件转换 + emit 输出）→
  更新 `__init__.py` 导出 → 新建 `test_u2_b2.py`（33 例）→ 运行 test_u2.py（34 例）
  + test_u2_b2.py（33 例）全过 + 包导入检查 + 诊断零错误 → 写入本第二落点文档。

### (2) 交接状态

- Task 2（U2 checkpoint 边界显式检测 B2）：**已闭合**（33 例全过；含两种信号
  检测、事件转换、U1 落账链路、checkpoint_signal schema 对齐校验四类场景；
  B1 34 例回归无损）。
- 未闭合项：与 U0 事件流的运行时集成（U0 收到 text.ended → 调
  detect_plan_step_complete → emit）在 S2 集成验证中执行（非本 Task 范围）；
  spec/plan 模式标记字段（mode_marker）的 Madoka 拼入约定待 S2 集成时对齐；
  完成声明正则集合在 S3b GN-004 立起后按新声言形式增强（spec §六风险缓解路径）。

### (3) 最终结果

- 产出物清单：
  - `d:/eureka_agent/modules/模块2_状态投影引擎/u2_checkpoint_detection.py`
    （B2 检测器完整实现）
  - `d:/eureka_agent/modules/模块2_状态投影引擎/u2_state_projection.py`
    （Ledger 协议 append 扩展 + append_event_to_ledger 落账辅助）
  - `d:/eureka_agent/modules/模块2_状态投影引擎/__init__.py`（导出 21 个公开 API）
  - `d:/eureka_agent/modules/模块2_状态投影引擎/test_u2_b2.py`（33 例）
  - 本文档（第二落点）
- 验证结论：`python test_u2.py` → Ran 34 tests OK（B1 回归无损）；
  `python test_u2_b2.py` → Ran 33 tests OK；包导入成功；编辑器诊断零错误；
  未触碰 public/ 契约；零跨模块导入（U1 落账经 set_ledger 注入的 ledger append）。
- 下一步接续：Task 3（U2 三值闭合判定 B3 + 三段交接校验 B5），依赖 Task 2 的
  checkpoint 信号作为触发源。
