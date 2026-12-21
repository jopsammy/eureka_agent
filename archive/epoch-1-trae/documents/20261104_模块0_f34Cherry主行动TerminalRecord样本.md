---
timestamp: "2026-11-04 18:05:00"
issue_id: "模块0-20261104-06"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f34/w1/cherry_mainaction_20261104/canonical/result.json"
  - "d:/eureka_agent/test_reports/f34/w1/cherry_mainaction_20261104/canonical/terminalAttribution_records.json"
  - "d:/eureka_agent/test_reports/f34/w1/cherry_mainaction_20261104/canonical/analysis_cm.json"
  - "d:/eureka_agent/test_reports/f34/w1/cherry_mainaction_20261104/canonical/red_first_cm.json"
  - "d:/eureka_agent/test_reports/f34/w1/cherry_mainaction_20261104/resource_blocked_1800/result.json"
  - "d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/spec.md"
  - "d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/tasks.md"
  - "d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/checklist.md"
  - "d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/topology.md"
  - "d:/eureka_agent/test_reports/f34/mechanism_table.md"
affected_modules: ["模块0", "模块3", "模块5p"]
---

# f34 C-f34-3：真实 Cherry 主行动 / TerminalRecord 样本

## 第一章：问题分析

- **问题现象**：f34 的 `C-f34-3` 仍缺「root-auto 严格级终止 + 真实 Cherry main-action `TerminalRecord`」样本；上一叶 `redteam_20261104` 只取得 kernel-direct 终止（`terminatedBy=f34d_hang_guard`），无 record。
- **影响范围**：f34 支线闭合判据（C-f34-3 / CP-f34-2 / CP-f34-final）；T3-4 已有子会话 record 样本，但未覆盖「guard 作用域根」与 eureka 根两条路径的差异。
- **根因分析**：
  1. **eureka 根无 Cherry parent**：`EurekaAgentService.ts:5782-5784` 明确 `if (!parentSessionId) return {ok:true,state,...}`——不生成 `TerminalRecord`（R-M13-21）。
  2. **eureka 根无祖先 actor**：主行动 `/terminate` 的 §5.5 越权门要求 actor 是 target 的祖先；根自身作 actor 被 403 拒绝（`assertClusterMessageAuthorized` / `stopGovernanceChild` 同口径）。
  3. 目标挂起 provider 时**无 tool part**，核侧 `cancelReason.terminal` 只能落在**父会话 task tool part**；若目标为 eureka 根（无父）则核侧四路之一天然缺失。
- **结论**：`eureka root + main-action TerminalRecord` 是**产品结构边界**，不是可修的执行缺陷；但「guard 作用域根（Cherry 子会话）」可以完整产出四路同帧 record，可作为机制证据，不能冒充 eureka 根。

## 第二章：修复方案

- **不改产品代码**（f34 本叶仅取证）。
- **样本 A**：真实 Cherry dev-40 + main-action + 受控 provider 挂起，驱动 eureka 根 strict 终止，记录：
  - 主行动 403（§5.5，actor=target）→ kernel-direct 降级；
  - 无 record / terminal / terminalAttribution（R-M13-21）；
  - 起搏与根恢复仍成立。
- **样本 B**：在同一个真实 dev 中，让 eureka 根通过 `task` 派生一个 Cherry 子会话（`subagent_type=f34cm`，临时 agent 配置 model=受控 provider），子会话模型调用挂起且无 tool part；guard 以 `--root-session-id=<child>` 将其作为**作用域根**（depth=0）执行 root strict，主行动终止并产出真实 record。
- **受控替换**（唯一）：provider 上游 `127.0.0.1:1234`（攻击回合永不响应 / continuation 回合返回 SSE）+ 临时 `provider.lmstudio` + 专用 `agent.f34cm.model` + dummy credential；全部按字节精确还原并 reload。
- **替代方案与否决**：直接改 `agents.db` 给 eureka 根伪造 parent（否决：伪造账本，非真实路径）；改产品代码为根生成 record（否决：越权改产品语义，且与 M13 R-M13-21 冲突，须人类裁决）。

## 第三章：实现步骤

- [x] offset 领用：原计划 33，因 `start_dev` API 候选段与 dev-34 的 23367 冲突而 fail-loud；改用 **offset 40**（vite 5213 / cdp 9373 / api 23373），登记 OFFSET_REGISTRY。
- [x] 拉起 dev-40：首启 API 落在缓存口 23334 与谱口 23373 不一致（renderer Network Error / engage 失败）→ 精确停止本实例后二次启动，API 落到 23373，engage 成功（`state=eureka`、`#/agents`）。
- [x] 抓取私有 sidecar（dev-40 main pid 34808 / `baseUrl 127.0.0.1:8803`），隔离共享单文件面。
- [x] 注入受控 provider + `agent.f34cm` + dummy credential；`/config/reload` 后双栈（legacy/v2）与 agent 列表均可见。
- [x] 样本 A：legacy prompt（model=lmstudio、agent=eureka）+ guard strict；记录 403 → kernel-direct、无 record、起搏/恢复。
- [x] 样本 B：UI 注入 task 指令（f34cm）+ guard `--root-session-id=<child>` strict；记录 main-action 200 + 四路同帧 + 起搏/恢复。
- [x] 红先证 23 组 + 器械自检 18 项；DOM 复观测；核 DB frame 检索。
- [x] 精确还原 config / 删除 credential / 停 provider / 停 guard / 精确清理 dev-40。

## 第四章：预期效果

- **验证方式**：
  - `python test_reports/f34/w1/cherry_mainaction_20261104/analyze_cm.py --base .../canonical --dom-file .../canonical/dom_reobserve.json`
  - 复核 `canonical/terminalAttribution_records.json` 四路 frame 相等、`mismatch=false`、`terminatedBy=cherry_main_action`；`canonical/analysis_cm.json` `red_green_ok=true`、`selfcheck_ok=true`。
  - 复核样本 A `CASE_ROOT/guard/events.jsonl` 的 `main_action_fallback`（403 forbidden）与 `result` 无 record。
- **回滚方案**：本批无产品代码变更；回滚 = 删除本证据目录与四锚 append 段（或按 note 回退点撤销）。dev-40 已清理，配置已还原 SHA256 `76959c13…982086c`。

## 结果

| 项 | 结果 |
|---|---|
| 样本 A（eureka root） | root strict + 起搏 + 根恢复成立；主行动 **403（§5.5 无祖先）** → kernel-direct；**无 TerminalRecord**（R-M13-21）⇒ 结构阻断 |
| 样本 B（guard 作用域根） | **成立**：`record=guard/failed/arbitrated`、`mismatch=false`、`terminatedBy=cherry_main_action`、四路同帧 `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e`；起搏 + `F34-CM-RECOVERED`；零裸 prompt；guard 窗口父/根 user delta=0 |
| 红先证 / 自检 | 23/23 RED+GREEN；selfcheck 18/18 |
| 资源 | canonical 首跑 avail ≥6144；二次复跑 avail <6144 → BLOCKED(resource)（另存，非产品红） |
| C-f34-3 | **未闭合**（eureka root 路径结构阻断；样本 B 不冒充 eureka 根） |
| CP-f34-2 / CP-f34-final | **未闭合** |

## 经验教训

1. **共享 sidecar 必须私有化**：多开时 `f34e_main_action.json` 单写面会被邻居改写；守卫启动前复制私有副本，避免主行动被重定向。
2. **eureka 根 ≠ guard 作用域根**：record 生成依赖 Cherry parent，验收措辞必须区分两者，防止用子会话样本冒充 root-auto。
3. **API 谱口首启不一致**：新 userData 首启会用缓存默认 23333 → fallback 23334，而 renderer 读谱口 23373；首次启动后若 engage 报 `Failed to get models`，应精确重启本实例而非改代码。
4. **无 tool 挂起时核侧 record 在父 task part**：四路同帧检索必须包含父会话。
