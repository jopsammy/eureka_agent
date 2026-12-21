---
timestamp: "2026-10-18 22:30:00"
issue_id: "模块4-20261018-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/public/schema/subagent/subagent_state.schema.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts"
  - "d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/p2_fv2_contract_patch_draft.md"
  - "d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/p2_fv2_patch_fragment.json"
affected_modules: ["模块4", "模块0", "模块8"]
---

# P2 草案：FV-2 `unknown→running` 契约补齐（s0601）

## 第一章：问题分析

- **问题现象**：`Fva2B3UnknownRunningEdge.test.ts` 有意红（活账）——subagent 状态转移表无 `unknown→running` 边；权威 `running` 注入在 `unknown` 态被 `driveTo` 静默 no-op（rendering 层维持 unknown）。
- **影响范围**：subagent 状态投影/委派区运行态呈现；不涉核执行正确性。
- **根因分析**：契约设计时未纳入「未知态获得新权威运行证据」的合法迁移；2026-10-13 人类批准口径 = 保持红（活账），待 s0601 专项授权。

## 第二章：修复方案（草案，待 s0601 与人类批准）

- `public/schema/subagent/subagent_state.schema.json` 转移表新增 `unknown → running`（条件：权威 running 证据在场）；渲染层 `isLegalTransition` 与 `ingestMadokaStatus` 同步放行；Fva2B3 测试转绿（去「预期红」标注）。
- 替代方案：维持现状 + 白名单（否决——人类裁定立 s0601 补契约）。
- 风险评估：MINOR add-only（新增合法边，不改既有边语义）；需核对投影端 `driveTo` 与消费端一致性。

## 第三章：实现步骤（草案）

- [x] 契约补丁草案：`ledger/p2_fv2_contract_patch_draft.md` + patch fragment（新增边定义）——2026-10-19 产出
- [ ] s0601 变更档：差异摘要 / 影响面分级 / 阻断项 / 同步顺序 / 回退锚点 / 重审节点（本文 §四）
- [ ] 上交走 s0601 流程（**动作留主线程**）

## 第四章：s0601 要素（草案）

- 差异摘要：转移表 `unknown` 行 +`running`；渲染层两处放行；测试去红。
- 影响面分级：MINOR（add-only）。
- 阻断项：无（消费端已支持 running 态呈现）。
- 同步顺序：契约 → 渲染层实现 → 测试 → 核配置（如有）→ 复跑。
- 回退锚点：改前快照 `public/schema` + `Fva2B3` 测试原样。
- 重审节点：s0601 人类批准 + GN-004 审查 + FV-2 转绿复跑。

## 第五章：精确补丁与本草案指针（2026-10-19 扩充）

> 本章为精确版；§四为初版脉络（原文保真保留）——两者不一致处**以本章与主草案为准**（如：§四「阻断项：无 / 渲染层两处 / 核配置（如有）」的初版口径，已由主草案 §四-4.3 / §二-2.4（三镜像 + 渲染/U0 守卫）修正为精确表述）。

- **草案主件（全文：定位/补丁/影响面/s0601 要素/风险/交接）** → [p2_fv2_contract_patch_draft.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/p2_fv2_contract_patch_draft.md)
- **可直接并入片段（目标路径注释 + append 条目 + 文本同步 find/replace）** → [p2_fv2_patch_fragment.json](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/p2_fv2_patch_fragment.json)

### 5.1 精确补丁要点（细节以主草案 §二 为准）

- **契约（MINOR `1.0.0 → 1.1.0`，add-only）**：`subagent_state.schema.json` 的 `properties.transitions.default`（现 L47-59，11 条）**末位追加**：
  `{ "from": ["unknown"], "to": ["running"], "note": "未知态获新权威运行证据（内核 busy / Madoka running / 桥反查 running）时允许回运行态；succeeded/failed/cancelled 终态不可逆语义不变。" }`
  —— 原末条（L58 `unknown→succeeded/failed/cancelled`）不动，L58 行尾补逗号；description（L5）与 `$comment`（L6）版本号及 unknown 语义括号同批同步；CHANGELOG 追加四要素条目。
- **镜像同步（同批，漏则漂移守护红）**：渲染 `subagentState.ts`（表 L92 后追加 + `driveTo` 守卫 L468-473 白名单扩 `running`）；主进程 `channels/subagentState.ts`（表 L68 后追加；无 driveTo）；U0 `u0_subagent_state.py`（表 L94 后追加 + `drive_to` 守卫 L362-366 扩 `running`）。
- **测试同步**：`subagentState.test.ts:119`（false→true）、`test_u0_subagent_state.py:126`（False→True）为必改旧负断言；`Fva2B3UnknownRunningEdge.test.ts` 双红预期转绿（标题/注释去「预期红」）。
- **显式边界**：仅 `unknown→running`；不含 `unknown→blocked` 等其余基态边、不含终态出边（主草案 §五-5.3）。
- **动作纪律**：`public/` 写入经治理通道（Geass，s0601 上交）；**本草案与本档均不含写入动作**；实施阻断于人类 s0601 批准（主草案 §四-4.3）。
- **回退**：本工作区无 git 提交史 → 文件级 SHA256 快照（七文件现状指纹见主草案 §四-4.5）；回退单元 =「契约 + 三镜像 + 测试」整组同进退。
