# f27 R8 E4——同子会话重激活：红先证 / 绿证据 / live 结论

> 叶 E4（group lead = 父代理）。组级契约：`test_reports/f27/r8/GROUP_CONTRACT.md` §1/§2。
> 本文件只闭合 E4；不宣称 R8/T3/全闭合。变更档：`.trae/documents/20261026_模块0_R8E4同子会话重激活.md`。

## 0. 结论速览

| 项 | 状态 | 证据 |
|---|---|---|
| 根因定位 | 已达成 | §1 file:line |
| 纯函数红先证两跑 | 已达成 | `logs/e4_pure_red.log`（1 failed / 12 passed）→ `logs/e4_pure_green.log`（13/13） |
| hook 红（旧 fact 压制新 run） | 已达成 | `logs/e4_pre_fix_hook.log`（E4.1 failed）→ `logs/e4_final_all4.log`（7/7） |
| callbacks 红（live 不重开 / restored 无门） | 已达成 | `logs/e4_pre_fix_callbacks.log`（4 failed）→ `logs/e4_final_all4.log`（9/9） |
| live 发现 `updatedAt` 误判回归 | 已发现并修复 | `live_postfix_snapshot.json`（17:25:54Z）+ `logs/e4_e43d_red.log` → `logs/e4_callbacks_after_e43d.log` |
| post-fix live（终止→反馈→再委派→运行/成功） | **未执行（当前不可判定）** | E1 持有 `LIVE.lock`；脚本就绪 `live_postfix.py --mode flow` |
| 回归 | 无回退 | 8 files / 26 tests；typecheck:web RC=0 |

## 1. 根因（file:line）

1. `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts:10-18,102-103`
   `TerminalFact` 只有 child 级 `endedAt`；`terminalFactOf` 存在即压制，无 run 维度。
2. `cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts:66-70,100`
   见 fact 即 `reconcileTerminalBlock(..., force=true)`；运行集合直接排除任何 fact。
3. `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Blocks/SubagentBlock.tsx:73-74`
   fact 优先渲染已终止，无 run 有效性门。
4. `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts:759-798`
   live `subagent-start`（`restored!==true`）同 child 已有块时 duplicate 早退：不刷新 run 起点、
   不 supersede 旧 fact、不重开 registry、不把块写回 WRITING。
5. `.../subagentCallbacks.ts:498-519`
   `consumeRestoredAuthorityStatus` 对 `status==='running'` 无条件 `reopenMadokaStatus`：
   历史 restored running 帧可复活已终止 run（**无证据门**——红先证主锚）。
6. `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts:45-103`
   返回 localStorage 全量 fact（无 run 过滤）⇒ 树图例/详情/活动继续按终止显示。

## 2. pre-fix 红（测试）

### 2.1 hook（`logs/e4_pre_fix_hook.log`，exit=1）

```
FAIL renderer-browser ... > R8 E4 同 child 重激活（run 维度） > E4.1（RED）
AssertionError: expected false to be true
  src/renderer/src/hooks/agents/__tests__/useSubagentRunning.r7.test.tsx:86
```

- 场景：fact `endedAt=2026-10-25T10:00:00Z`，块 `createdAt=10:05:00Z`（新 run）、`status=writing`。
- 现状：运行集合 `has('e4-child')===false`（被旧 fact 压制）。

### 2.2 callbacks（`logs/e4_pre_fix_callbacks.log`，exit=1，4 failed / 8 tests）

| 用例 | 反事实断言 | 修前实测 |
|---|---|---|
| E4.2 | live start ⇒ 块回 WRITING / fact 变历史 / registry running | 块仍 cancelled / fact 仍有效 |
| E4.3a | restored running 证据 09:00 < fact 10:00 ⇒ 不复活 | registry `isRunning=true`（**误复活**） |
| E4.3b | restored running 证据 10:05 > fact 10:00 ⇒ 新 run | registry running，但 fact 仍有效、块仍 cancelled |
| E4.3c | 证据时刻不可解析 ⇒ fail-closed 不复活 | registry `isRunning=true`（**误复活**） |

### 2.3 live pre-fix（`pre_fix.json`，只读快照；`timeOrigin=1792940402617.3`）

自检：CDP 页可达（`http://127.0.0.1:5173/#/agents`）、`window.store` 存在、面板打开、DOM 锚点命中 2 个 cluster node。

| childSessionId | fact.endedAt | block.createdAt | block.status | 判定 |
|---|---|---|---|---|
| `session_1792942044192_lvejxna1p` | 15:28:00.993Z | 15:28:23.914Z | writing | **新 run 被旧 fact 压制（缺陷现场）** |
| `session_1792942045409_vtwxr8ooi` | 15:28:58.847Z | 15:28:23.941Z | writing | 同 run，fact 应有效 |
| `session_1792942103916_ral13r9q9` | 15:30:20.027Z | 15:30:26.477Z | writing | **新 run 被旧 fact 压制（缺陷现场）** |
| — | — | — | — | 树 tip：`0 运行`；amber=null；runningIndicators=0 |

核侧取证：三个 `childSessionId` 均为 **cherry 键**，`GET :4096/session/{id}/message` 返回 404
（不是核会话 id；当前无 cherry→kernel 映射入口） ⇒ 核侧新 run 证据「当前不可判定」，
仅以块 `createdAt` 作为 run 起点证据（GROUP_CONTRACT §1 来源 1）。

## 3. 红先证（新判据）

- `isTerminalFactActiveForRun`（纯函数）：
  - RED：故意断言 superseded fact 仍有效 → `AssertionError: expected false to be true`（`logs/e4_pure_red.log`）。
  - GREEN：改回正确期望 → 13/13（`logs/e4_pure_green.log`）。
- `E4.3d`（live 回归发现）：`updatedAt` 晚于 `endedAt`、`createdAt` 早于 `endedAt` ⇒ 不得复活。
  - RED：`logs/e4_e43d_red.log` —— `expected true to be false`（修前用 `updatedAt ?? createdAt`）。
  - GREEN：`logs/e4_callbacks_after_e43d.log` 9/9。

### 3.1 live 发现的真实回归（重要，已修复）

`live_postfix_snapshot.json`（2026-10-26T01:35:42，`timeOrigin=1792949144223.2`，reload 后）：

- `eureka:terminal-run-start:session_1792942014064_qdcfc9lb4 = 2026-10-25T17:25:54.129Z`
- `eureka:terminal-run-start:session_1792942016678_1wln91q18 = 2026-10-25T17:25:54.672Z`

这两个 child 的 fact `endedAt` 分别为 15:27:22.573Z / 15:29:25.951Z，块 `createdAt` 为
15:26:54.097Z / 15:26:56.973Z（**同 run**）。首版实现用 `updatedAt ?? createdAt` 作 restored
证据，reload 后 `updatedAt` 被无关写入刷为 17:25:54Z ⇒ 误判「新 run」→ fact 被 supersede、
块被写回 WRITING/`run 重激活…`（**历史 restored running 复活已终止 run**）。
修正：restored 证据只认 `block.createdAt`（run 起点）；`updatedAt` 仅用于同 run asOf 残留卫生。
已清理两个误写 run-start 键并 reload（清理脚本 `live_postfix.py --mode reload`；因 page
websocket 在导航后 detach，首跑超时，已改为重连式探测）。

## 4. 修复后绿（测试数字）

- `logs/e4_final_all4.log`：**8 files / 26 tests passed**（R7 相关 5 文件 + 2 个 E4 宿主文件 +
  f20b4 帧戳文件；含 reload 一致性 E4.1d）。
- `logs/e4_final_pure.log`：**13/13**。
- `typecheck:web`：**RC=0**（`run_pnpm.py typecheck:web`）。
- 未跑：完整 build / module12 / typecheck:node（组级 G5 负责）。

## 5. post-fix live（E4.4）

### 5.1 已就绪

`test_reports/f27/r8/e4/live_postfix.py`

| mode | 作用 | 纪律 |
|---|---|---|
| `snapshot` | 只读：核对 run-start 证据、有效 fact、store/DOM | `live_lock('E4-post-snapshot')`，≤280s |
| `reload` | 受控 reload（非 dev 重启）：清理误写 run-start 键 → 重连探测 | `live_lock('E4-post-reload')`，≤280s |
| `flow` | 真 MDLT：委派 → 终止（主进程 IPC + 同形 CustomEvent）→ 反馈 → 同 `task_id` 再委派 → 逐环断言 | `live_lock('E4-post-flow')`，≤280s |

`flow` 判据：
1. 新块出现（child 非空）；
2. terminate 返回 `ok` + record，块落 cancelled/failed；
3. 再委派后出现 `eureka:terminal-run-start:<child>` 且 **run 起点 > fact.endedAt**（或新块
   `createdAt > fact.endedAt` 且 status ∈ {writing,done}）；
4. 同 child 块回 writing/done，不再被旧 fact 压制。

### 5.2 已执行：受控 reload（非 dev 重启）——`live_postfix_reload.json`

`live_postfix.py --mode reload`（2026-10-26T02:04:16，`LIVE.lock` 空闲窗口）：

| 观测 | 结果 |
|---|---|
| 器械自检 | `timeOriginChanged=true`（reload 确实发生）；store 存在；CDP 页可达 |
| 误写 run-start 键 | 移除 2 个后 **未再生成**（`run_start_present=false`）——修正后的 `createdAt` 证据不再误判 |
| `qdcfc9lb4` / `1wln91q18` 块 | **仍为 writing**（见 §6-6，当前不可判定：该 root 非活动会话视图，未触发有效 fact 对账） |

### 5.3 真 MDLT `--mode flow`：**未执行 / 当前不可判定**

- 执行窗口内 `LIVE.lock` 先后被 **E1**（pid 22784）/ **E2**（pid 26916）持有——按 §4.15 不抢共享页面窗。
- 需 group lead 在共享 dev 空闲（或重启后）执行：
  ```
  python D:\eureka_agent\test_reports\f27\r8\e4\live_postfix.py --mode snapshot
  python D:\eureka_agent\test_reports\f27\r8\e4\live_postfix.py --mode flow
  ```

## 6. 残余 / 需重启项 / 风险

1. **reload 后 live 快照未取得**（lock 被 E1 持有）：需 group lead 复跑 `--mode snapshot`。
2. **relay 路径 `restored` 打标缺口（契约级，超出 E4 写面）**：
   `EurekaAgentService.ts:1761` 注明「relay 路径无 turn 语义不传，不打标」⇒ relay 重放的
   `subagent-start` 在渲染层看起来是 live（`restored!==true`），理论上可能被 live-start 规则
   当成新 run。本次 live 实证的误复活来自 `updatedAt` 证据（已修），但该上游分类缺口仍在。
   → 建议 group lead 评估是否由主进程在 relay 路径补 `restored`/时间戳（E2 写面）。
3. **`updatedAt ?? createdAt` 口径偏离 GROUP_CONTRACT §2**：restored 证据改为仅 `createdAt`，
   理由与 live 证据见 §3.1。属契约解释细化，请 group lead/GN-004 复核。
4. **同 child 多块**：新 run 证据成立时同 child 全部终态块回 WRITING（契约第 3 条），
   旧 run 的块不作为独立历史节点保留（终止 fact 历史仍保留在 `terminalFacts` 内有界历史）。
5. **未改**：`subagentState.ts`（TRANSITIONS/schema 零改动，仅调用 `reopenMadokaStatus`）、
   主进程/核/桥/public/、E2/E3 写面（`hostDetailOf`、`useClusterTreeActions`、
   `useClusterChildDetail`、模块12、`EurekaAgentService.ts`）。
6. **首版误写的持久化残留（需 group lead 复验）**：`qdcfc9lb4` / `1wln91q18` 两块在首版
   （updatedAt 证据）被写成 `status=writing` + `decision=run 重激活…` 并落 Dexie。run-start
   键已清除、修正后不再误判；但这两个 child 属于**非活动会话视图**，reload 时
   `useRunningChildSessions` 不对其块做对账，故快照仍见 writing。**预期**：打开该 root
   会话时，`useRunningChildSessions` 以仍有效的 terminal fact（block.createdAt < endedAt）
   将两块回退为 cancelled——**待 group lead 打开该会话复验**（当前不可判定）。

## 7. 叶 R 补充：委派区 run 门补齐（2026-10-26）

E4 的 run 门只覆盖主会话卡/树/回执；**左栏委派区** `useRunningDelegatedSessions.ts` 仍只用
`terminalFactOf(child)`（仅已持久化 run 起点），忽略 `entry.block.createdAt` ⇒ 新 run 在
委派区仍被旧 fact 压制。叶 R 补齐同口径 run 起点门 + supersede/合法 reopen，并新增红先证：

| 用例 | 修前 | 修后 |
|---|---|---|
| `R8-R.1` 新 run 块（新 block id，createdAt > endedAt）⇒ 委派区 running、旧 fact 历史保留 | 红（`logs/r8r_pre_fix_hook.log` 1 failed） | 绿（`logs/r8r_post_fix_hook.log` 11/11） |
| `R8-R.2` 同 run 块 createdAt <= endedAt ⇒ 仍压制 | 绿（对照） | 绿 |
| `R8-R.3` run 起点不可得 ⇒ fail-closed 仍压制 | 绿（对照） | 绿 |
| `E4.5` localStorage 同 key + 新 block id ⇒ 树 fact 失效、主会话 running、旧记录历史保留 | 绿（既有 E4 门） | 绿 |

**防反向补充（本叶同时修 E4 首版遗留）**：restored **新建**块的 `createdAt` 是重放建块
时刻，E4 首版拿它作新 run 证据 ⇒ 终止后 reload 的任意 restored running 帧可复活旧 run。
现新增 `terminalFacts.isRestoredReplayBlock`（`metadata.eurekaRestored` + stale decision
回退），并在以下面忽略 replay `createdAt`：restored 建块路径不再 supersede、`childEvidenceMs`
过滤、registry ingest 按 active fact 落终态、`useSubagentRunning` / `SubagentBlock` /
`useRunningDelegatedSessions` 的 run 起点计算。

| 反向用例 | 关闭 replay 门（红） | 修复后（绿） |
|---|---|---|
| `R8-R.4` replay 块 createdAt > endedAt ⇒ 主会话/委派区不复活 | `logs/r8r_pre_fix_reverse.log` 3 failed | `logs/r8r_post_fix_final.log` |
| `E4.3f` 重复 restored running × replay 块 ⇒ 不复活 | 同上 | 同上 |
| `R8-R.5` 主会话卡 replay 块即使 createdAt 晚于 fact 也显示已终止 | 同上 | 同上 |
| `E4.3e` restored 新建块 + active fact ⇒ 不复活（建块/ingest 守卫） | —（不依赖 helper） | 同上 |

**GN-004 叶子内审查 BLOCKER-1（同 run 毫秒错位）已修**：live start 用 `Date.now()`
登记 run 起点（`t_live`），首块 `createdAt`（`t_block`）可晚数毫秒；旧门
`fact.runStartedAt >= runMs` 会把同 run 误判成新 run ⇒ supersede + 复活已终止 run。
现改为 **`runMs <= fact.endedAt ⇒ 同 run 有效`**（新 run 必须在旧 run 终止之后开始）。
红先证：`logs/r8r_pre_fix_blocker.log`（1 failed / 18 passed）+ 
`logs/r8r_pre_fix_blocker_hook.log`（1 failed / 12 passed，`R8-R.6`）；修后
`logs/r8r_hook_warningb.log` 14/14 + `logs/r8r_pure_final3.log` 21/21。
同时补 replay 真值表、replay 标记清标、`useClusterTerminalFacts.blockCreatedAtOf` 排除
replay 块；GN-004 复评 WARNING-B（两套同 run 判据）已统一，红先证
`logs/r8r_pre_fix_warningb.log`（2 failed / 19 passed），并补委派区 jitter 直测 `R8-R.7`。

GN-004 叶子内审查第 3 轮 = **警示放行**（WARNING-B / OBS-D / OBS-F 解除；无新增 blocker）；
契约 §2 口径追认、组级锚点补登、真 live flow 归 group lead。本叶不宣称 R8/T3 全闭合。

相关面回归：`logs/r8r_final_all2.log` **9 files / 46 tests**；纯函数
`logs/r8r_pure_final3.log` **21/21**；`typecheck:web` **RC=0**。变更档：
`.trae/documents/20261026_模块0_R8叶R重激活幂等补充.md`。未跑真 live（纪律：不重启 dev），
flow 仍待 group lead 执行。组级 tasks/topology/checklist/ledger 尚未登记叶 R（group lead 补齐）。
