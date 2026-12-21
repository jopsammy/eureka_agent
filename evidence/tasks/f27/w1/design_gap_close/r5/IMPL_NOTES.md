# f27 · W1-INFRA · r5 · IMPL NOTES

> 日期：2026-11-03 · 叶：GL-S5-W1-INFRA / f27（CP-V 同帧替换 + 根相位 working）
> 变更档：`.trae/documents/20261103_模块12_CPV同帧替换与相位修正.md`

## 一、写了什么

证据附：`r5/replay_live_hole.py` + `replay_live_hole.log`（上一轮 live 数据回放：
`hole_frames=97 / gap_ms=1242.2` → 断言必红）。

| 文件 | 性质 | 摘要 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/swapHold.ts` | 新增（纯函数） | `planSwaps` / `mergeResolvedMarks` / `childSessionOfIntentKey` / 常量 |
| `modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx` | 修改 | render 期 swap hold 派生 + 透传（add-only） |
| `modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx` | 修改 | hold 锚 + 不占 `data-r9-ghost`（add-only） |
| `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | 修改 | 真实节点 `data-r9-swap-*` + hold 渲染 + 点击守卫 |
| `modules/模块12_集群树可视化/src/view/rootPhase.ts` | 修改 | `ProgressEvidence` + `deriveRootPhaseFromEvidence` + `refineRootPhase` |
| `modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx` | 修改 | 消费点证据合并 + `data-r9-root-phase` / `-evidence` |
| `modules/模块12_集群树可视化/src/view/index.ts` | 修改 | 新导出（add-only） |
| `src/__tests__/cpvSwapPhase.r5.test.tsx` | 新增 | RED/GREEN + 反事实（5 tests） |
| `src/__tests__/swapHold.r5.test.ts` | 新增 | 纯函数覆盖（8 tests） |
| `src/__tests__/rootPhaseEvidence.r5.test.ts` | 新增 | 相位证据覆盖（7 tests） |

**未写**：cherry、`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、f34/f36 锚点；
未做 git 写；未重启/停止共享核 4096 / 桥 8770。

## 二、机制（为什么不空窗）
1. ghost 状态机（`intentGhosts.ts`）**零改动**：`subagent-start` 仍同帧删除 ghost，
   `pendingIntents` 语义不变，cherry 既有测试不受影响。
2. `ClusterTreeIso` 在 **render 期**（不是 `useEffect`）比较上一 commit 的可见 ghost
   与当前 `intentGhosts`：
   - ghost 消失、真实节点未进 VM ⇒ 生成 `SwapHold`（保留最后位置/外观），
     以 `data-r9-swap-ghost` 渲染；
   - 真实节点进入 VM 的那个 render ⇒ **同一次 React commit**
     撤 hold + 上节点（不经过中间空 commit）。
3. 帧号：`useLayoutEffect` 每次 commit +1；hold 每次渲染刷新 `ghostFrame`；
   解析时 `resolveFrame - ghostFrame` 即间隙（相邻 commit = 1 帧 = 16.67ms）。
4. 兜底：hold 3s 上限、节点消失后 `SwapMark` 剪除；无真实节点不会永久占 DOM。

## 三、为什么相位能 working

- `refineRootPhase` 只做**单向提升**（preparing → working）；
- 模块12 可见的「当前回合进行中真实节点 / pending intent / 工具块」任一出现即提升；
- `assistantText` 作为可选输入，宿主可注入（本叶未改宿主）；
- 历史终态节点被 `bucketOfState` 过滤，避免新回合被旧节点永久钉住。

## 四、live：未执行（资源门）

- 起 dev 前复测：`FreePhysicalMemory = 6902MB`（< 8500MB，任务硬门）。
- 按任务指令**只做代码 + 单测**；未占用 offset 端口、未起 dev、未触碰共享核/桥。
- `OFFSET_REGISTRY.md` 已 append「未启用（资源门）」行（append-only）。
- 下一步（下一波资源达标时）：
  1. offset 24（vite 5197 / cdp 9357 / api 23357）；
  2. 页内 rAF 采样 `[data-r9-swap-ghost]` / 真实节点 `data-r9-swap-*`；
     断言 ghost 末帧与 real 首帧 `gapFrames ≤ 1` / `gapMs ≤ 16.7`，且无
     「ghost=0 / swapGhost=0 / 非根节点=0」的进行中帧；
  3. 相位序列 `idle → preparing → working → idle`；纯文本回合另需宿主
     `assistantText` 供源（见 §五）。

## 五、残余 / 未闭合

1. **assistant 文本供源**（宿主侧）：本叶红线禁止改 cherry。
   建议宿主最小修法（供上级裁决）：
   - `useClusterIntentBridge` 的 `lastProgressAt` 同时把 `chunk.type === 'raw'`
     的 assistant/text/tool 帧计入（当前只计 typed chunk）；或
   - `ClusterTreeTrigger` 将「本回合 assistant 消息存在」映射为
     `progressEvidence={{ assistantText: true }}` 传给 Panel。
2. **live 未执行**：同帧/相位的运行态证据留待下一波。
3. 三值：同帧替换 = 实现达成（离线，当前不可判定 live）；
   根相位 = 部分达成（模块12 证据路径已修；assistant 文本供源未接线）；
   CP-V-Design = 未闭合。
