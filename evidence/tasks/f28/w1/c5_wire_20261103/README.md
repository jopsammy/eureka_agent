# f28 C5 Topics 状态数据链接线（dev-25 / offset 25）— 2026-11-03

- 承接：`test_reports/f28/w1/ui_live_20261103/`（C5-a/C5-b 产品红）、`ui_fix_20261103/`（C4-b/C4-c 已闭合，C5 待写面）
- 人类裁决：2026-11-03「f28 内接（需扩写面）」→ AGENTS §4.2.1 H 组批#5 补列
- 变更档：`.trae/documents/20261103_模块8_f28Topics状态数据链接线.md`

## 三值判定

| 项 | 判定 | 证据 |
|---|---|---|
| **C5 数据链**（桥能力 → 渲染层状态） | **已闭合** | UI revert/fork 桥 **200**；`window.store` 消息 `metadata.eurekaTopicState` 实测 `revert` / `fork`（`c5_live.json#after_revert.topicMeta` / `#after_fork.topicMeta`） |
| **C5 呈现链**（Topics → `data-eureka-topic-state`） | **已闭合**（home 挂载面） | home `.topics-tab=true`；注入真实 `agent-session:<cherrySessionId>` topic 后 anchor=**1**，两态 `revert`→`fork`（`c5_home_revert_badge.png` / `c5_home_fork_badge.png`） |
| **C5 agents 页 anchor > 0** | **未闭合（结构性阻塞）** | agents 页 `.sessions-tab=true` / `.topics-tab=false` / anchor=**0**；`SessionItem.tsx` / `Sessions.tsx` 不在 H 组授权写面 |
| f26 三档回归 | **未回退** | `tiers_observed=["command","madness","sage"]`；revert/fork 200 |

> **口径**：C5 不是「代码没接」——数据链/呈现链均已实测打通；剩余最后一跳是 **agents 页会话行（`SessionItem`）渲染面**，属授权缺口，不是本叶可自行扩写。按 §4.13「当前不可判定/结构阻塞」如实登记，**不冒充产品绿**。

## 红先证（两跑）

```
python test_reports/f28/w1/c5_wire_20261103/check_c5.py red    # 期望 rc=1，5 条反事实 AssertionError
python test_reports/f28/w1/c5_wire_20261103/check_c5.py green  # 期望 rc=0，20/20 PASS
```

- RED：`red_first_live_RED.txt`（5 条反事实失败 → 判据非恒真）
- GREEN：`green_live.txt`（G1–G20 全 PASS；其中 G14/G15 是**结构事实**断言，不是产品绿）

## 通道 A（选择器/接线）

```
python run_pnpm.py vitest run --project renderer src/renderer/src/hooks/__tests__/useTopicState.f28.test.ts
```

- RED：`red_first_RED.txt`（4 条反事实 `AssertionError`，rc=1）
- GREEN：`green.txt`（12/12 PASS，rc=0）
- `typecheck:web`：仅 2 条既有测试文件错误（与本改动无关）

## 器械自检

| 类 | 证据 |
|---|---|
| 注入类 | `c5_live.json#self_check`：`needle_in_dom=true`、`needle_in_kernel_http=true`、`needle_in_kernel_db=true` |
| DOM 类 | `dom_message_anchor_hits=5`、`dom_menubar_show=1`、`home_topics_root_observed=true`、`home_badge_revert/fork_observed=true` |
| 点击可信性 | 网络录制到真实 `POST .../revert|fork`（postData 原文 + 桥响应体，非合成） |
| 数据链 | `revert_meta_observed=true`、`fork_meta_observed=true` |
| 结构事实 | `agents_sessions_root_observed=true`、`agents_topics_root_observed=false` |

## 改动与回滚

| 文件 | 改前 SHA256 | 改后 SHA256 | 说明 |
|---|---|---|---|
| `R/hooks/useTopicState.ts` | （新增） | `65A8C7EB…` | 只读选择器 |
| `R/hooks/useMessageOperations.ts` | `EB637BAA…` | `87C31141…` | 能力成功 → metadata 投影 |
| `R/pages/home/Tabs/index.tsx` | `C50448AB…` | `84D2AB86…` | `useTopicState` + 透传 |
| `R/pages/home/Tabs/TopicsTab.tsx` | `6E60997E…` | `6F1DA544…` | Props 补 `getSessionState?` |
| `R/pages/home/Tabs/components/Topics.tsx` | `6CD02CE4…` | `6CD02CE4…`（不变） | 零改动 |

- 回滚：`pre/` 覆盖回原路径；删除 `useTopicState.ts` 即可。无 `public/` 改动、无契约变更、未改 `useTopic.ts`。

## 资源与清理

- 资源门：起前 avail **13.63GB**；运行后 **11.23GB**；复测期最低 **11.23GB**（≥6144MB）。
- 本实例树 RSS 峰值观测 **1.91GB**（10 进程，`resource_snapshot.json`）。
- 清理：`dev25_cleanup.json` — 自管 PID 精确停止（launcher 30276 + 树；未 /T、未按名）；5198/9358/23358 三口 closed；共享核 4096=30864 / 桥 8770=25880 / 人类 23333=3620 **前后 owner 不变**。

## 待裁决（C5 最后一跳）

| 选项 | 内容 | 代价 |
|---|---|---|
| **A（建议）** | 授权 `R/pages/agents/components/SessionItem.tsx`（单文件）：按 `buildAgentSessionTopicId(session.id)` 调 `useTopicState`，在会话行渲染 `data-eureka-topic-state` 徽标 | 1 文件 ~10 行；数据链已就绪 |
| B | 授权 `Sessions.tsx` + `SessionItem.tsx` | 2 文件；`Sessions` 仅透传 topic id |
| C | 维持 C5 未闭合 | 0 |

### 建议补丁（未应用，待授权）

```tsx
// R/pages/agents/components/SessionItem.tsx（片段）
import { useTopicState } from '@renderer/hooks/useTopicState'
// ...
const getTopicState = useTopicState()
const topicState = getTopicState({ id: sessionTopicId } as Topic)
// ... 在 <SessionNameContainer> 内：
{topicState && (
  <TopicStateBadge data-eureka-topic-state={topicState}>
    {topicState === 'revert' ? t('chat.topics.eureka.revertState') : t('chat.topics.eureka.forkState')}
  </TopicStateBadge>
)}
```

> `useTopicState` 已按 `topic.id` 读取既有 `messages` store 的 `metadata.eurekaTopicState`；`SessionItem` 已有 `sessionTopicId = buildAgentSessionTopicId(session.id)`，无需新增数据源。

## 复算

```
python test_reports/f28/w1/c5_wire_20261103/check_c5.py red
python test_reports/f28/w1/c5_wire_20261103/check_c5.py green
python run_pnpm.py vitest run --project renderer src/renderer/src/hooks/__tests__/useTopicState.f28.test.ts
```
