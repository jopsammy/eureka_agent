---
timestamp: "2026-11-03 12:20:00"
issue_id: "模块8-20261103-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/SessionItem.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/useTopicState.ts"
  - "d:/eureka_agent/test_reports/f28/w1/c5_agents_20261103/"
affected_modules: ["模块8"]
---

# f28 C5 最后一跳：agents 页会话行渲染 Topics 状态徽标

## 第一章：问题分析

- **问题现象**：C5 接线叶（`.trae/documents/20261103_模块8_f28Topics状态数据链接线.md`）已打通「桥 → 渲染层 metadata」（revert/fork 200 + `metadata.eurekaTopicState` 实测）与「home Topics → `data-eureka-topic-state`」（anchor=1，两态可辨）；但 **agents 页 `[data-eureka-topic-state]` 恒为 0**（`c5_live.json#agents_structural`：`.sessions-tab=true` / `.topics-tab=false` / `topicStates=0`）。
- **影响范围**：f28-C5「渲染层会话栏融汇」中「回滚/分叉态在会话栏呈现」判据的 **agents 页半边**；不影响已闭合的数据链、home 呈现链与 f26 三档。
- **根因分析**：agents 页会话列表由 `Router.tsx (/agents)` → `AgentPage` → `AgentSidePanel` → `Sessions.tsx:550` → `SessionItem.tsx` 承载，**该页不渲染 `Topics` 组件**（无 `.topics-tab` 根）。徽标与状态解析此前只存在于 `Topics.tsx:679-684`，`SessionItem` 从未消费 `useTopicState` —— 属**授权缺口 + 未接线**，不是数据链缺陷。人类 2026-11-03 裁「授权 SessionItem.tsx 仅徽标渲染区段」（AGENTS §4.2.1 H 组批#5）。

## 第二章：修复方案

- **方案描述（最小补丁，仅徽标渲染区段）**：
  1. `SessionItem.tsx` 内消费既有只读选择器 `useTopicState()`，以 `buildAgentSessionTopicId(session.id)`（该文件既有 `sessionTopicId`）构造 topic 引用读取状态；`useMemo` 固定依赖，避免每次渲染新建对象。
  2. 在**非编辑态**的会话名行内、`SessionName` 之后渲染 `data-eureka-topic-state` 徽标；`topicState` 为 `null` 时**不渲染任何节点**（无条件包裹不产生空壳），因此**无状态会话的行内布局零变化**。
  3. 文案**复用**既有 i18n key `chat.topics.eureka.revertState` / `chat.topics.eureka.forkState`（`topics.*` 区段，已存在），**不新增、不改动**任何 key。
  4. 徽标样式与 `Topics.tsx` 既有 `TopicStateBadge` 对齐（同色值/尺寸），保证两处呈现一致。
- **替代方案**：① 改造 `Sessions.tsx` 透传（2 文件，超最小面）——未采用；② 在 `SessionItem` 里自造数据推断（违反 f28 I5「只接线不自造业务逻辑」）——否决；③ 维持 C5 未闭合——人类已授权本跳，否决。
- **风险评估**：`useTopicState` 订阅 `messages` store，虚拟列表内每个 `SessionItem` 会随之重算，但仅在消息变化时触发且为纯读选择器，无写副作用；徽标仅在非编辑态、有状态时出现，不改变无状态行高（虚拟列表 `estimateSize` 未改）。`useTopic.ts` 零改动（f29 命名链不受影响）；无 `public/` 改动、无契约变更。

## 第三章：实现步骤

- [ ] `R/pages/agents/components/SessionItem.tsx`：新增 `useTopicState` 导入 + `Topic` 类型导入（仅类型）。
- [ ] 同文件：在 `sessionTopicId` 之后新增 `getTopicState` / `topicState`（`useMemo`）。
- [ ] 同文件：`SessionName` 之后插入条件徽标节点（`data-eureka-topic-state`）。
- [ ] 同文件：新增 `TopicStateBadge` styled 组件（与 `Topics.tsx` 对齐）。
- [ ] 证据：`test_reports/f28/w1/c5_agents_20261103/`（pre/post 字节 + SHA256 + diff + 通道 A 静态断言两跑 + live 探针 + 红先证 + 器械自检 + 资源快照 + cleanup）。
- [ ] 锚点回填：f28 `checklist.md` §十八 / `note.md` §十八 / `tasks.md` f28 行 / `current-note.md`。

## 第四章：预期效果

- **验证方式**：
  - 通道 A：源码级静态断言（`SessionItem.tsx` 含 `useTopicState` / `data-eureka-topic-state` / `buildAgentSessionTopicId`，且不含新 i18n key 写入）；红先证两跑（RED 反事实期望 `AssertionError` + GREEN 正向全 PASS）。`typecheck:web` 无新增错误。
  - 通道 B（dev-25 / offset 25）：真实回合 → UI `revert` → **agents 页 `[data-eureka-topic-state]` 命中 > 0 且值 = `revert`**；UI `fork` → 值 = `fork`（DOM dump + 截图）；回归 home 两态、无状态会话行几何不变、f26 三档。
- **回滚方案**：`test_reports/f28/w1/c5_agents_20261103/pre/SessionItem.tsx` 为改前字节（SHA256 `F78FF30C…`），直接覆盖回退即可；无新增文件、无 `public/` 改动。

## 第五章：实际修改与验证结果（2026-11-03）

- **实际修改**（单文件，AGENTS §4.2.1 H 组批#5 授权面内）：
  - `R/pages/agents/components/SessionItem.tsx`（`F78FF30C…`/10683 B → `F53A0391…`/11696 B）。
  - 区段 1：导入 `useTopicState`；类型导入补 `Topic`。
  - 区段 2：`sessionTopicId` 之后新增 `getTopicState`（`useTopicState()`）与 `topicState`（`useMemo`，依赖 `[getTopicState, sessionTopicId]`）。
  - 区段 3：`SessionName` 之后、`DeleteButton` 之前插入 `{topicState && <TopicStateBadge data-eureka-topic-state={topicState}>…}` —— `null` 时不渲染节点。
  - 区段 4：新增 `TopicStateBadge` styled 组件（与 `Topics.tsx` 同色值/尺寸）。
  - **未新增 i18n key**：复用既有 `chat.topics.eureka.revertState` / `forkState`。
  - **未触碰**：`useTopic.ts`（`D940EF5C…`）、`Topics.tsx`（`6CD02CE4…`）、`Tabs/index.tsx`、`TopicsTab.tsx`、`useTopicState.ts`（`65A8C7EB…`）。无 `public/` 改动。
- **通道 A**：`typecheck:web` 仅 2 条**既有**测试文件错误（`R2C1DetailSafe.r2c1.test.tsx`），本次改动零错误；静态接线断言见证据 `diff.patch`。
- **通道 B（dev-25 / offset 25）**：
  - 真实回合 needle `S5W1C5A-20261103`：DOM / 核 HTTP / 核 SQLite 均可检索。
  - **agents 呈现链（本次闭合点）**：真实 UI `revert` → 桥 **200** → agents 页 `[data-eureka-topic-state]` 命中 **1**、值 `revert`、文案非空；真实 UI `fork` → **200** → 命中 **1**、值 `fork`。徽标**仅落在活动会话行**（15 行中 1 行）。
  - **回归**：home 两态 `revert` → `fork` 仍可见；无状态会话行几何前后逐行一致（34×190）；f26 三档 `sage/command/madness` 均观测。
  - 红先证两跑：`check_c5_agents.py red` = 6 条反事实 `AssertionError`（rc=0）；`green` = 25/25 PASS（rc=0）。
  - 器械自检：`page_is_agents` / `sessions_root` / `session_rows=15` / `badge_dom_anchor_hits=1` / needle 三面 / `ui_round_id_observed` 全 true。
- **三值**：**C5 agents 页 anchor = 已闭合**；C5 数据链、home 呈现链维持已闭合；整体 **C5 三面全部闭合**（f28 支线整体闭合仍由上级/人类裁定）。
- **资源与清理**：起前 avail **18.76GB** → 运行 **16.13~16.33GB**；树 RSS **1.89GB / 10 进程**；单次 live **42.2s**。清理按自管 PID 树 + 本实例端口 owner 精确停止（未 `/T`、未按名）：5198/9358/23358 closed；共享核 4096=30864 / 桥 8770=25880 / 人类 23333=3620 **前后 owner 不变**。
- **回滚**：`test_reports/f28/w1/c5_agents_20261103/pre/SessionItem.tsx` 覆盖回原路径。
- **证据**：`test_reports/f28/w1/c5_agents_20261103/`（README / `c5_agents_live.json` / `check_c5_agents.py` / 两跑文本 / 截图 ×4 / pre + diff + SHA256 / `resource_snapshot.json` / `dev25_cleanup.json`）。

