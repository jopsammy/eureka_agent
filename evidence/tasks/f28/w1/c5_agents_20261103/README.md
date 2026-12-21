# f28 C5 最后一跳：agents 页会话行 Topics 徽标（dev-25 / offset 25）— 2026-11-03

- **承接**：`test_reports/f28/w1/c5_wire_20261103/`（数据链 + home 呈现链已闭合；agents 页 anchor=0 结构性阻塞）
- **人类授权（2026-11-03）**：f28 内接（需扩写面）+ 授权 `SessionItem.tsx` 仅徽标渲染区段 → AGENTS §4.2.1 H 组批#5
- **变更档**：`.trae/documents/20261103_模块8_f28agents会话行Topics徽标.md`
- **改动面**：`R/pages/agents/components/SessionItem.tsx`（单文件，仅徽标渲染区段）

## 三值判定

| 项 | 判定 | 证据 |
|---|---|---|
| **C5 数据链**（桥能力 → 渲染层 metadata） | **已闭合**（沿用上一叶） | UI revert/fork 桥 **200**；`metadata.eurekaTopicState` 实测 `revert`/`fork`（`c5_agents_live.json#after_revert.topicMeta` / `#after_fork.topicMeta`） |
| **C5 home 呈现链** | **已闭合（未回退）** | `#home_revert.after.topicStateValues=["revert"]` / `#home_fork.after.topicStateValues=["fork"]` |
| **C5 agents 页 anchor** | **已闭合** | 真实 UI revert → agents 页 `[data-eureka-topic-state]` 命中 **1**、值 `revert`；真实 UI fork → 命中 **1**、值 `fork`；且**只落在活动会话行**（`c5_agents_revert.png` / `c5_agents_fork.png`） |
| f26 三档回归 | **未回退** | `tiers_observed=["command","madness","sage"]`；revert/fork 均 200 |
| 无状态会话行布局 | **未变化** | 15 行几何前后逐行一致（`inactive_geo(pre)==inactive_geo(final)`：全部 34×190）；仅活动行新增 1 枚徽标 |

> **口径**：C5 三个面（数据链 / home 呈现 / agents 呈现）**全部闭合**；agents 页锚点此前为 0 的原因是 `SessionItem` 未接线，本叶以最小补丁补齐，非数据链缺陷。

## 红先证（两跑）

```
python test_reports/f28/w1/c5_agents_20261103/check_c5_agents.py red    # 期望 rc=0，6 条反事实 AssertionError
python test_reports/f28/w1/c5_agents_20261103/check_c5_agents.py green  # 期望 rc=0，25/25 PASS
```

- RED：`red_first_RED.txt`（R1~R6 六条反事实全部 `AssertionError` → 判据非恒真）
- GREEN：`green.txt`（G1~G25 全 PASS，rc=0）

## 通道 A（静态 / 类型）

```
python run_pnpm.py run typecheck:web
```

- 结果：仅 2 条**既有**测试文件错误（`R2C1DetailSafe.r2c1.test.tsx` 的 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`，与本改动无关）；本次改动文件零错误。
- 接线静态事实：`SessionItem.tsx` 含 `useTopicState` / `data-eureka-topic-state` / `buildAgentSessionTopicId`（`diff.patch`）。

## 器械自检（观测动作发生性断言）

| 类 | 证据（`c5_agents_live.json#self_check`） |
|---|---|
| 页面类 | `page_is_agents=true`（`hash=#/agents`） |
| DOM 类 | `sessions_root_observed=true`、`session_rows_observed=15`、`badge_dom_anchor_hits=1`、`active_row_count=1`、`active_row_badges=1` |
| 注入类 | `needle_in_dom=true`、`needle_in_kernel_http=true`、`needle_in_kernel_db=true` |
| 数据链类 | `revert_meta_observed=true`、`fork_meta_observed=true`、`ui_round_id_observed=true` |
| 点击可信性 | 网络录制到真实 `POST .../revert` / `.../fork`（200，`postData` 含 `msg*` messageID，非合成） |

## 回归

| 项 | 结果 |
|---|---|
| home 两态 | `revert` → `fork` 均可见（注入真实 `agent-session:<cherrySessionId>` topic，`c5_home_revert.png` / `c5_home_fork.png`） |
| agents 无状态行 | 15 行几何前后逐行一致（34×190）；除活动行外 `badgeCount=0` |
| f26 三档 | `sage` / `command` / `madness` 均观测；`/api/governance/mode` 同步 |

## 改动与回滚

| 文件 | 改前 SHA256 | 改后 SHA256 | 说明 |
|---|---|---|---|
| `R/pages/agents/components/SessionItem.tsx` | `F78FF30C…`（10683 B） | `F53A0391…`（11696 B） | 徽标渲染区段 + `useTopicState` 接线 + `TopicStateBadge` 样式 |

- **diff 范围**：4 处——① 新增 `useTopicState` 导入；② 类型导入补 `Topic`；③ `sessionTopicId` 后 `getTopicState`/`topicState`（`useMemo`）；④ `SessionName` 后条件徽标节点 + 文件末尾区新增 `TopicStateBadge` 样式（见 `diff.patch`）。
- **未触碰**：`useTopic.ts`（`D940EF5C…` 不变）、`Topics.tsx`（`6CD02CE4…` 不变）、`Tabs/index.tsx`、`TopicsTab.tsx`、`useTopicState.ts`（`65A8C7EB…` 不变）；无 `public/` 改动、无契约变更、无新增 i18n key。
- **回滚**：`pre/SessionItem.tsx` 覆盖回原路径即可（字节级改前备份）。

## 资源与清理

- 资源门：起前 avail **18.76GB** → 启动后 **16.00GB**；运行采样 **16.13 / 16.22 / 16.33 / 16.24GB**（≥6144MB）。
- 本实例树 RSS：**1.89GB / 10 进程**（单进程峰值 0.61GB，`resource_snapshot.json`）。
- 单次 live 时长 **42.2s**（≤5min）。
- 清理（`dev25_cleanup.json`，按自管 PID 树 + 本实例端口 owner 精确停止，未 `/T`、未按名）：5198/9358/23358 **closed**；共享核 4096=30864 / 桥 8770=25880 / 人类 Cherry 23333=3620 **owner 前后不变**；free 16.38→17.86GB。

## 复算

```
python test_reports/f28/w1/c5_agents_20261103/check_c5_agents.py red
python test_reports/f28/w1/c5_agents_20261103/check_c5_agents.py green
python test_reports/f28/w1/c5_agents_20261103/launch_dev25.py      # 需人工确认资源门/端口
python test_reports/f28/w1/c5_agents_20261103/c5_agents_live.py
python test_reports/f28/w1/c5_agents_20261103/cleanup_dev25.py
```
