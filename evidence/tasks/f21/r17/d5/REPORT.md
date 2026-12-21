# F21 R17 lane D5 证据报告——列表不自动刷新 + 智能体 tab 冷挂载不拉历史（含 K3 联动）

> 变更档：`.trae/documents/20261011_模块8_R17列表刷新与冷挂载历史修复.md`
> 任务：人类「列表+tab问题没问题，修」+「K 系列全做」（K3 = 回填后列表刷新联动）。
> 纪律：红先证两跑制（§4.13 I8）；§4.16（无窗 / 单跑 ≤290s runner deadline / 收尾清理）；**未启动 dev/核/桥**；只改渲染层/主进程取数面（零 public/、零 opencode/）。
> 结论一句话：**两缺口根因钉死并修复（列表键错位 + 挂载对账未拉先标/取消吞噬）；K3 消费 K lane 已就绪信号（onKernelMirrorRegistryUpdated → 新 IPC → useSessions 重拉）；红先证 7 红锚修前全红/修后全绿；全量 browser/main 回归零新增失败（残余失败集经 A/B 逐一归因基线）；typecheck 双绿。**

---

## 一、两缺口根因（file:line）

1. **列表不自动刷新**（R16 n4 实锤：20:33 建行 → 20:47 列表无 → 20:49 切子 tab 重载后现于首位）：
   - ①-1a（结构性）：`useCreateDefaultSession.ts:17` 内部 `useSessions(agentId)` **不带 workspaceKey**（键 `[…, null]`），而可见列表 `Sessions.tsx:60-72` 用 `useSessions(agentId, undefined, workspaceKey)`（键 `[…, 'd:\\eureka_agent']`，E62 工程仓键）⇒ `useSessions.ts` 的乐观插入（:77-90）写入无人观察缓存 ⇒ 新建会话不可见直到重挂载重拉。
   - ①-1b（事件面缺口）：`AgentSession_Changed` 仅 IM 渠道（`ChannelMessageHandler.ts:654`）/调度（`SchedulerService.ts:287`）广播；GUI 建行（`handlers/sessions.ts:30`）与核镜像登记无列表事件 ⇒ 无事件驱动刷新路径。
2. **智能体 tab 冷挂载不拉历史**（R15V §八：store=1 仅 carrier、重入不恢复、reload 直入正常）：`AgentSessionMessages.tsx:220-241` **未拉先标 + 取消吞噬**——先置 `didInitialSyncRef`/`markInitialSynced`（:221-222）、再 `clearSessionDirty`（:236）、`if (cancelled) return`（:237）才 thunk（:238）；挂载瞬间另一数据面写 store（count 变化）⇒ effect 重跑 cancelled 落于「clear 在飞、thunk 未发」窗 ⇒ 标记置位而拉取从未发生 ⇒ 重跑/重入（模块级标记 `sessionFlowIdempotency.ts:147-153`）永久走本地读。

## 二、修复摘要

| # | 文件 | 改动 |
|---|---|---|
| 1a | `useCreateDefaultSession.ts` | 键对齐：`useSessions(agentId, undefined, agent?.accessible_paths?.[0])` |
| 1b | `IpcChannel.ts` / `sessionStreamIpc.ts` / `preload/index.ts` / `useSessions.ts` / `handlers/sessions.ts` | 新 `AgentSession_ListChanged` 广播链：建行成功 `broadcastSessionsListChanged(agentId)`；渲染侧可选链订阅 ⇒ `mutate()`（异 agent 不打扰；null=全量） |
| ② | `sessionFlowIdempotency.ts` / `AgentSessionMessages.tsx` | `runInitialSnapshotSyncOnce`（per-session 单飞 + **成功才 mark**）；sync effect 改 await 单飞、成功落定后清疑云/置 ref（取消不再吞拉取；失败不置位 ⇒ 后续挂载自动重试） |
| ③ K3 | `sessionStreamIpc.ts`（订阅 K 口）+ 同 1b 链路 | `registerSessionStreamIpc()` 订阅 `onKernelMirrorRegistryUpdated`（K lane 已就绪，`EurekaAgentService.ts:4710`，仅 created>0，禁洪泛自带）→ 全量广播 ⇒ 回填/自愈完成后列表自动刷新。**零改 K 主文件**（接口消费，非"未就绪"分支） |

## 三、红先证（两跑制；修前红文件/修后绿文件）

- **RED（pre_snapshot 代码）**：
  - `red_main.txt`：3 failed（`sessionStreamIpc.r17d5` ×2 = 导出缺失红锚 + 订阅缺失；`sessions.test` ×1 = 建行无广播）；3 passed（既有 deleteSession ×2 + 失败不广播反事实预绿）。
  - `red_browser.txt`：4 failed（1a 列表不含新行 / 1b 零订阅 / D5-1 GetHistory=0 / D5-2 GetHistory=0）+ 1 passed（D5-3 防过修预绿）。
- **GREEN（修后）**：`green_main.txt` 6/6；`green_browser.txt` 5/5；终态复验 `final_main.txt` 6/6 + `final_browser.txt` 5/5。
- 红锚判据非恒真证据：RED 断言均为**行为级反事实**（列表包含/重拉计数/GetHistory 计数），修前输出 `expected undefined to be 'function'`、`Number of calls: 0`、`expected - 1 + 0`（两跑制成立）。

## 四、回归（全量 + A/B 归因）

| 面 | 运行 | 结果 | 基线 A/B |
|---|---|---|---|
| renderer-browser 全量 | `reg_browser_full.txt` | 3 failed files / 62 passed（65）——失败集 = `AgentSessionMessages.f19e5`(R2C) + `DelegationDrilldownE2E`(×2) + `DelegationGroup.f18a5`(×3) | 与 R15 `browser_full`（3 failed / 59 passed）**同 3 档同用例**；且 `ab_pre_failing.txt`（我方改动回装前跑这 2 档）失败完全相同 |
| main 全量（修后） | `reg_main_full.txt` | 8 failed files / 9 failed tests（1890 中） | — |
| main 全量（修前种子） | `reg_main_full_pre.txt` | 11 failed files / 13 failed tests——**含修后同 8 档 + 我方 2 档新测试（修前必红，预期）+ b6_6StopRetry（flaky）** | ⇒ 修后失败集 ⊆ 修前既有集，**零新增** |
| main 隔离复跑 A/B | `iso_mainsuspect_cur.txt` vs `iso_mainsuspect_pre.txt` | 6 档 × 失败用例**逐一相同**（e1e2/terminalFrame/e1e2abort/EurekaInstanceLauncher.r8/OpenCodeKernelManager.providersReadFailure/sessionBaseline） | 确凿基线 |
| main 家族（我方落点） | `reg_main_family.txt` | `sessions.test` + `sessionStreamIpc.r17d5` + `ChannelMessageHandler` + `kernelMirror×3` = **36/36 绿** | — |
| browser 家族子集 | `reg_browser_family.txt` | 139/142；3 红 = 基线（见上） | — |
| typecheck | `typecheck_web.txt` / `typecheck_node.txt` | rc=0 / rc=0 | — |

> 基线失败集（8 档）性质 = 跨支线在飞状态与环境依赖（其他 lane 在飞文件/sessionBaseline 文件系统窗/flaky 时序），本批零因果（A/B 两方向证据齐备）。

## 五、文件清单（证据索引）

- 脚本：`run_d5.py`（跑批器）/ `snapshot_pre.py`（改前快照+SHA256）/ `ab_swap.py`（渲染层 A/B 换装）/ `ab_swap_main.py`（main 面 A/B 换装）
- 改前快照：`pre_snapshot/`（10 文件 + `sha256_pre.json`）；修复版暂存：`post_work/`、`post_work_main/`
- 红先证：`red_main.txt` / `red_browser.txt` / `ab_pre_failing.txt`
- 绿：`green_main.txt` / `green_browser.txt` / `final_main.txt` / `final_browser.txt`
- 回归：`reg_browser_family.txt` / `reg_browser_full.txt` / `reg_main_family.txt` / `reg_main_full.txt` / `reg_main_full_pre.txt` / `iso_mainsuspect_cur.txt` / `iso_mainsuspect_pre.txt`
- typecheck：`typecheck_web.txt` / `typecheck_node.txt`
- 测试资产：`useSessions.r17d5.test.tsx`（2 用例）/ `AgentSessionMessages.r17d5.test.tsx`（3 用例）/ `sessionStreamIpc.r17d5.test.ts`（2 用例）/ `sessions.test.ts` 追加（2 用例）

## 六、未闭合项（如实登记）

1. **live 复验留收口批**（本 lane 禁启动 dev）：tab 冷挂载路径 + 列表刷新（建行/回填批）端到端留通道 B。
2. K3 对接语义：若 K lane 后续重构 `onKernelMirrorRegistryUpdated` 形态，对接点 = `sessionStreamIpc.ts` 订阅行（`broadcastSessionsListChanged()` 出口不变）。
3. 邻近登记（非本批范围）：`messageThunk.ts:383-402` rename 缓存写用字符串键 `paths.base`，与 infinite 数组键不匹配（改名后列表项名字需重挂载才刷新）——既有缺省行为，未动。
4. 基线 8 档 main 失败与 browser 3 档失败为本批外既有（详见 §四），未处置。
