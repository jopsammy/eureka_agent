# f27 · W1-INFRA · r6 · IMPL NOTES

> 日期：2026-11-03 · 叶：GL-S5-W1-INFRA / f27
> 变更档：`.trae/documents/20261103_模块12_CPV真同帧与相位接线.md`（issue_id `模块12-20261103-03`）

## 一、写了什么

| 文件 | 性质 | 摘要 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/swapHold.ts` | 重写 | `planReplacement`：carry / marks / hold / overlap drop（纯函数） |
| `.../src/view/ClusterTreeIso.tsx` | 修改 | render 期 carry 派生；一帧 overlap；下一 rAF 撤下；hold 3s 上限 |
| `.../src/view/ClusterIntentGhost.tsx` | 修改 | 移除 `data-r9-swap-ghost` 第三态；ghost 一律 `data-r9-ghost="1"` |
| `.../src/view/ClusterTreeCanvas.tsx` | 修改 | 移除第三态守卫；`data-r9-pending-intents` = 渲染 ghost 数；真实节点 `data-r9-swap-*` 保留 |
| `.../src/view/index.ts` | 修改 | 导出 `planReplacement` / `GhostRecord` / `ReplacementMark` |
| `cherry-studio-v1.9/.../ClusterTreeTrigger.tsx` | 修改 | start 同 commit optimistic 真实节点注入 + `progressEvidence.assistantText` 透传 |
| `.../src/__tests__/cpvSwapPhase.r5.test.tsx` | 重写 | r6 真同帧 + 相位证据（7 tests） |
| `.../src/__tests__/swapHold.r5.test.ts` | 重写 | planner 纯函数（9 tests） |

**未写**：`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、f34/f36 锚点、未列名 cherry 文件；
未做 git 写；未重启/停止共享核 4096（owner 36228）与桥 8770（owner 39560）。

## 二、机制（为什么是同一 commit，而不是 hold）

1. **双状态源问题**：ghost 由 intent 桥驱动，真实节点由 `useDelegatedSessions` 驱动。
2. **start 帧同 commit 注入**：入口从 ghost 的 `intentKey` 记录 child kernel；start 帧在 intent 桥
   的**同一状态更新**里写入 `kernelToCherryId[childKernel]=childCherry`。入口据此在同一 render
   把 child 作为 optimistic `DelegatedSessionItem` 追加到面板宿主的 scoped delegated sessions ⇒
   `buildHostClusterTree` **立刻**产出真实节点。于是 ghost 撤下与真实节点上屏是同一次 commit。
3. **视图层 overlap**：`ClusterTreeIso` 保留上一 commit 实际渲染的 ghost 记录。ghost 从
   `intentGhosts` 消失且真实节点已在 VM 时，本 commit **仍以 `data-r9-ghost="1"` 渲染该 ghost**
   （overlap），并给真实节点输出 `same-frame` / `gap=0`；下一 rAF 撤下 ghost。
4. **gap=0 的真实性**：mark 产生时，ghost 与 real 在**同一 DOM 快照**同现（组件测试/回放均按此断言）；
   不是 hold 计数器自指。`data-r9-swap-mode` 只在 overlap commit 输出。
5. **非正常路径**：cancel/timeout 的 `removal` 命中 ⇒ planner 不 carry、不标记；restored 走同一
   start 注入路径 ⇒ 同帧 overlap + 标记后撤下；真实节点迟迟不上屏 ⇒ hold（`data-r9-ghost` 驻留）
   3s 后 fail-closed。

## 三、根相位 assistantText

- 宿主 `ClusterTreeEntry`：`rootTurn.endedAt !== null`（本回合 assistant 消息已产出）⇒
  `progressEvidence.assistantText=true`，经 `ClusterTreePanelShell` 透传 Panel。
- Panel 既有 `mergeEvidence` + `refineRootPhase`：`preparing + assistantText → working`；
  无证据保持 preparing；`idle` 不提升。
- 未改 `useClusterIntentBridge`（未列名）。

## 四、测试与回归

- module12：**18 files / 236 tests passed**（`module12_vitest.log`）。
- `tsc --noEmit`：**exit=0**（`tsc_module12.log`）。
- 红先证：`RED_run.log` 3 failed（改前语义）；`replay_before_fix.log` hole=97。
- 改后回放：`replay_after_fix.log` hole=0 / overlap=816 / gap=0。
- cherry：10 文件逐个跑；8 pass、1 fail（r9intent 旧契约）、1 文件不存在
  （`ClusterStateIntegration.r1.test.tsx` 已不在仓库/include）——见 `cherry_tests.log`。

## 五、残余 / 闸门

1. **闸门**：`ClusterTreeTrigger.r9intent.test.tsx:505`「无 seam ⇒ 同帧归零」是 r5 旧契约，
   与新契约冲突；未改未列名文件。最小修法见变更档第五章。
2. **live 未执行**：存在其它活跃 dev `dev-22`（任务硬门「无其它活跃 dev」不成立）；
   未占端口、未触碰共享面。
3. 三值：同帧替换 = **实现达成（离线 + 旧帧回放 hole=0）/ live 当前不可判定**；
   根相位 assistantText = **实现达成（供源已接线）/ live 当前不可判定**；
   CP-V-Design = **未闭合**（live 未执行 + cherry 旧契约闸门）。
