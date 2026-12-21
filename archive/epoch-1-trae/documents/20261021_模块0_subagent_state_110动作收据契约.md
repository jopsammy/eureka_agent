---
timestamp: "2026-10-21 23:10:00"
issue_id: "模块0-20261021-22"
status: "已完成"
related_files:
  - "d:/eureka_agent/public/schema/subagent/subagent_state.schema.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_subagent_state.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_task_subagent_synthesizer.py"
affected_modules: ["模块0", "模块8"]
---

# subagent_state 1.1.0：动作收据与晚到终止证据（s0601 适配）

## 一、变更摘要

- 契约：`public/schema/subagent/subagent_state.schema.json` **1.0.0 → 1.1.0（MINOR）**。
- 新增合法转移：`succeeded | failed | cancelled → failed`，仅当同时携带证据
  `action_receipt`（主进程动作收据）或 `cancel_reason`（桥侧同流晚到终止原因）。
- 新增顶层 `evidenceKinds`（可选，默认两值）与 `StateTransition.evidence`（可选）。
- 终止不可逆原则保留：**无证据的终态→failed 仍然非法**；`succeeded/failed/cancelled → running`
  等复活路径仍非法。

## 二、差异与影响面

| 面 | 旧 | 新 | 影响 |
|---|---|---|---|
| 契约转移表 | 终态不可逆 | 终态→failed 增加**证据门** | 所有镜像必须同步 |
| 渲染状态机 `services/subagent/subagentState.ts` | `remove` 后重走路径（绕过契约） | `apply` 带证据 + `lastEvidence` 审计；不再 `remove` | hook/ClusterTreeTrigger 观察 |
| 主进程镜像 `channels/subagentState.ts` | 无该边 | 同步转移表 | 漂移测试 |
| 桥 Python `u0_subagent_state.py` | 无证据参数 | 转移表 + `evidence`/`reconcile_terminal` | synth / 生产注册表 |
| 桥合成器 | cause 先于 idle 才生效 | 晚到 cause 发 correction finish；no-busy idle 不再永久 settling | f27/F34 |
| 渲染 finish | 终态一律不反转 | `correction=true` + 证据时允许 failed | f27 状态显示 |

### 必须立即阻断

- 任何仍以 `remove`/重置 registry 实现动作收据的路径（当前 `reconcileTerminalFromAction`）。
- 任何未携带 `evidence` 就构造 `succeeded→failed` 的调用。

### 必须同步更新

- 契约漂移测试（renderer / main / Python 三侧）。
- f27 hook 动作收据、callbacks finish 纠正、synth late-cause。
- `.trae/specs/f27`、`.trae/specs/f34` 的未闭合项与证据。

### 可延后复核

- F34 root repacing、F4 真实留言、F6/WP-E（本轮契约变更不改变其未闭合状态）。

## 三、同步顺序

1. 契约 schema + CHANGELOG（本档先行）。
2. Python 镜像 + synth（桥侧先能产出证据）。
3. Renderer/Main TS 镜像 + 审计字段。
4. Hook / callbacks 动作收据与 correction。
5. 三侧契约测试 + f27/f34 回归。
6. 真实 UI 复验 + GN-004。

## 四、回退锚点

- 契约回退：`subagent_state.schema.json` 1.1.0 → 1.0.0；同步撤回 `evidenceKinds`/`evidence`/终态边。
- 代码回退：`u0_subagent_state.py` / `subagentState.ts` / `channels/subagentState.ts` /
  `u0_task_subagent_synthesizer.py` / `useClusterTreeActions.ts` / `subagentCallbacks.ts`
  回到 A+C 前的 `20261021_模块0_A+C_GN004阻断与再裁.md` 所列版本。
- 证据回退：`test_reports/f27/live_iso/` 保留原报告；新证据另立 `live_iso_v2/`。

## 五、未闭合项

- F4 真实留言未测；F6/WP-E 未接；F34 root repacing/主进程真实链未跑。
- 本变更只解决 A 时序与 C 契约绕过节；不宣称 f27/W1-β 闭合。

## 六、接续入口

- 状态：**影响面已冻结，主体已落地；GN-004 终审 CAUTION-PASS（两项 P0 已闭环）**。
- 已跑：Python state 27 / synth 21 / renderer state 41 / main state 11 / hook 10 + callbacks 8 / 主进程 mapper 4 / typecheck web+node 0。
- 下一步：真实 UI 复验 + GN-004 复审；残余见 A+C 文档 §六。
