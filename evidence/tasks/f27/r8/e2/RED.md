# f27 R8 E2 — pre-fix RED（子树终止不全停）

> 叶 = E2（subtree 终止不全停）。本文件只闭合 E2，不宣称 R8 / T3 / 全闭合。
> 运行时间：2026-10-26 02:42（本地，log 02:43）/ `pre_fix.json.run_at=2026-10-26T02:42:41.654`。
> 脚本：`test_reports/f27/r8/e2/live_e2_subtree.py --phase pre --mode ui`（同一 harness 可复跑）。
> 共享面：只连本实例 CDP 9333 page websocket；未杀/重启核 4096、桥 8770；`with live_lock('E2')`。
> 本轮 token：`E2R8-1792953761654`；`elapsed_s=92.0`。

## 1. 器械自检（先于结论）

| 项 | 证据 | 结论 |
|---|---|---|
| CDP page websocket | `selfcheck.href=http://127.0.0.1:5173/#/agents`、`timeOrigin=1792949144223.2` | 观测动作发生 |
| store / preload | `hasStore=true`、`hasApi=true` | 真实渲染层路径 |
| 注入类 | `injection_verified=true`（token `E2R8-1792953761654` 在 `root_kernel` 消息中可检索） | 注入确实到达核 |
| DOM 类 | `pre_terminate_nodes_matched={middle:true,grand:true}`，`nodes.length=3` | 节点锚点命中 > 0 |
| 进程/端口 | 4096/5173/8770 连通；未触碰共享核桥 | 一致 |
| 真三层树 | kernel chain：`root ses_e8c5437b6…` → `middle ses_e8ba09c92f…` → `grand ses_e8ba070aef…`；DB 映射：middle `session_1792953770954_4jaqohzgu`、grand `session_1792953782157_tj55fo9cn` | **真实构造**（非伪造） |

## 2. 操作路径（真实 UI）

1. 真实 dev 注入提示词，构造 `root → child → grandchild`（两级 `task` 委派，grandchild 跑 `sleep 240`）。
2. 打开集群树面板（`[data-cluster-tree-trigger]`）。
3. 选中 **middle** 节点（真实 Stage pointerdown/up → `handleSelect`；`ui_steps.card.id = middle`）。
4. 卡片点「终止」→ 弹层 `[data-terminate-modal]` → `[data-terminate-scope=subtree]` → 预设 `direction_drift` → `[data-terminate-confirm]`。
5. `ui_steps`：`terminate_clicked=true`、`modal=true`、`scope_subtree=true`、`confirm=true`、`modal_closed=true`、`error=null`。
   ⇒ **确实由 UI 走 `useClusterTreeActions.terminateNode(middle, 'subtree')`**（不是只调 IPC）。

## 3. 三件套（缺陷栈 / 日志行 / 状态快照）

### 3.1 状态快照（`pre_fix.json.checks`）

| 判据 | 结果 | 观测 |
|---|---|---|
| kernel middle idle | ✅ | `bridge /api/session/status` 不含 `ses_e8ba09c92f…` |
| kernel grand idle | ✅ | 不含 `ses_e8ba070aef…`（核原生子树级联已打停） |
| node middle cancelled | ✅ | tree `data-cluster-state=cancelled` |
| **node grand cancelled** | ❌ | **仍非 cancelled**（`succeeded`/`running` 形态） |
| fact middle | ✅ | localStorage `eureka:cluster-terminal-facts:*` 含 middle |
| **fact grand** | ❌ | **无 grand 事实** |
| event middle once | ✅ | `eureka:cluster-terminal` 计数 = 1 |
| **event grand once** | ❌ | **计数 = 0** |
| block middle cancelled | ✅ | store `messageBlocks` 块 status=cancelled |
| **block grand cancelled** | ❌ | **块未收敛** |
| **record.affected covers grand** | ❌ | **`affected=[]`** |

> 关键：grand 在核侧已 `busy=false`（要求 1 成立），但 UI/facts/事件/record 均未覆盖（要求 2/3/4 不成立）。
> 这正是人类复测的「子树终止不全停」。

### 3.2 主进程日志行（`e2/log_excerpt.txt`，原文）

```text
[EurekaAgentService] f27 WP-D subtree cascade completed {
  sessionId: 'session_1792953770954_4jaqohzgu',
  actorSessionId: 'session_1792941968740_hp8tr6bkf',
  children: [],
  outcomes: [],
  affected: []
}
```

同轮另有 `F20-E1 cascade stop`（tree 含 middle + grand，`children: []`、`outcomes: []`）与
`affected excludes unconfirmed descendant { state: 'absent' }`（grand）。
`pre_fix.json.dev_log_cascade` 由脚本独立解析该块（`affected_source=dev_log`），不依赖 UI 返回值。

### 3.3 缺陷栈（pre-fix）

1. `EurekaAgentService.ts` `terminateClusterNode`（pre-fix L5441-5477）：
   `resolveRegisteredDescendantPairs` 在停止前快照后代对（正确），但随后**先停 target**
   （L5457），再调用 `stopSessionCascade`（L5461）。
2. `stopSessionCascade`（pre-fix L5697 / L5746-5752）在 **target 停止之后**取核 busy 快照，
   并以「当前 busy」作为停止面过滤。
3. 核原生 task 子树级联（同文件 L5677 注释 / FI-3）已在 target abort 时把后代打停 ⇒
   级联轮看到的后代已 idle ⇒ `busyFace=false` ⇒ 后代不进 `report.children/outcomes`。
4. `affectedFromOutcomes`（L5270-5303）只保留 `outcomes` 中确证的后代 ⇒ grand 被排除 ⇒
   `record.affected=[]`。
5. 渲染层 `useClusterTreeActions.ts`（pre-fix L257-266）仅按 `record.affected` 广播
   `eureka:cluster-terminal` / 落 terminal facts / 更新块 ⇒ grand 完全不被通知。
6. 次生：`subagentStateRegistry.driveTo` 只对 target（pre-fix L245）；跨视图无块映射时
   `applyTerminalToParentBlocks` 静默跳过（无留痕）。

### 3.4 归因论证（为什么不是「UI 没刷新」）

- 日志显示主进程自己就判定 `affected: []`、`children: []`、`outcomes: []`——缺陷在**主进程
  受影响面判定**，不是渲染层延迟。
- 同一轮 middle 的 fact/event/块全部正常收敛，证明渲染层通路本身工作；唯一缺失的是
  grand 的 id（因为 record 没带它）。
- grand 在核侧已 idle（bridge 真相），所以「未终止」不是核侧漏停，而是**停止面漏计 + 传播面
  无 id 可传播**。

## 4. 红先证（判据非恒真）

- 主进程单测 `EurekaAgentService.f27ClusterActions.test.ts` 新增 R8-E2 用例：修前 RED
  （`自检：至少一次核 busy 快照: expected 1 to be >= 2`；说明 pre-stop 快照缺失）；
  修后 GREEN（`EXIT_CODE=0`）。
- 渲染层 `R2TerminateAction.r2.test.tsx` 新增 E2-R1/R2：修前 RED
  （`grandchild registry must converge: expected 'running' to be 'cancelled'`；
  `missing block mapping must be explicit`），修后 GREEN（15/15 passed）。
- 反事实断言（故意断言旧形态）均按预期抛错，见测试内 `expect(() => expect(...)).toThrow()`。

## 5. 当前不可判定项

- 真实 UI 路径的 IPC 返回值不可直接捕获：preload `window.api.agentSessionStream` 是
  `Object.freeze`（实测 `apiFrozen=true`、`clusterTerminateNode` `writable=false`），
  故 `record.affected` 改由主进程结构化日志独立读取（`dev_log_cascade`），不伪造。
- 第一次尝试时共享 dev page 曾被前序错误边界打断，已 `Page.reload` 校正（`timeOrigin`
  1792948851808 → 1792949144223.2）；未触碰核/桥。
- 兄弟叶（E1）同期持有 `LIVE.lock`，本叶按锁等待后执行；未并发写入同一 textarea
  （发送 = 单 JS tick set+click）。
