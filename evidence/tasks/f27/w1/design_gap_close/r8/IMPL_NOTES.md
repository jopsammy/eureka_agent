# f27 · W1-INFRA · r8 · IMPL NOTES

> 日期：2026-11-03 · 叶：GL-S5-W1-INFRA / f27
> 变更档：`.trae/documents/20261103_模块12_CPV同帧收口与相位接线.md`（`模块12-20261103-05`）
> 人类裁决：**A = 真无 overlap**；reload ⇒ working；assistantText 接入 `hasProgress`。

## 一、写了什么

| 文件 | 性质 | 摘要 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/swapHold.ts` | 修改 | `suppressed` + **有界 carry**（`SWAP_CARRY_MAX_MS=1000`）+ `expired` + `composeRenderedPlacements` |
| `.../src/view/ClusterTreeIso.tsx` | 修改 | 渲染 = 状态机 ghost + 快照 carry，统一 suppressed 过滤；快照 frame/now 回写 |
| `.../src/view/rootPhase.ts` | 修改 | `deriveGeneratingForPhase`：`rootTurnActive ⇒ true`（reload=working） |
| `.../src/view/index.ts` | 修改 | 导出 `SWAP_CARRY_MAX_MS` / `composeRenderedPlacements` / `GhostPlacementLike` |
| `cherry-studio-v1.9/.../ClusterTreeTrigger.tsx` | 修改 | `hasProgress` 追加 `assistantTextEvidence` |
| `.../src/__tests__/swapHold.r5.test.ts` | 扩展 | r8 carry / 有界 / race / compose（17 tests） |
| `.../src/__tests__/cpvSwapPhase.r5.test.tsx` | 扩展 | carry DOM 路径 + 全序列空窗/同现（11 tests） |
| `.../src/__tests__/cpvPhaseSource.r7.test.ts` | 修改 | reload=working + 纯文本序列（10 tests） |
| `.../src/__tests__/r8SameFrameReplay.test.ts` | 新增 | r7 live 帧回放（生产 planner） |

**未写**：`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、f34/f36 锚点、未列名 cherry 文件；
未做 git 写；未起 dev / 未连 CDP / 未触碰共享核 4096（owner 36228）与桥 8770（owner 39560）。
**设计正本未改**；测试期望按人类 r8 裁决更正（reload working），保留红先证。

## 二、同帧机制（ghost 保持 → 同 commit 撤下）

### 1. 保持（空窗=0）

- `ingestStart` 仍按设计立即删除 ghost（状态机语义不变）。
- `ClusterTreeIso` 在 render 期持有 `prevRenderedRef`（上一 commit **实际渲染**的 ghost 快照，
  含 x/y/baseL/frame/nowMs）。
- `planReplacement` 对「prevRendered 有、本 commit `intentGhosts` 无、real 未到」的 ghost
  输出 `carried`；`composeRenderedPlacements` 将其加入渲染列表 ⇒ DOM ghost 不断档。
- **有界**：`nowMs − record.nowMs > SWAP_CARRY_MAX_MS (1000)` ⇒ `expired`，不 carry（fail-closed
  回 r7 行为）。

### 2. 撤下（同现=0，且同 commit）

- `realNodeIds = new Set(scopedVm.order)`（本 commit 实际会渲染的真实节点集合）。
- 只要 `resolveChild(intentKey) ∈ realNodeIds` ⇒ `suppressed`；`composeRenderedPlacements`
  同时对状态机 ghost 与 carry 快照过滤 ⇒ **real 首现的同一 commit ghost=0**。
- 即：不依赖 VM 预测以外的延迟；real 该 commit 会渲染 ⇒ 本 commit 不渲染 ghost。

### 3. 为什么不是 hold 计时器

- carry 的撤下时刻由 **real 实际渲染 commit** 决定，不由 ghost 状态机删除时刻决定；
  无额外定时器、无 overlap 窗口。
- 仅在 real 迟迟不到时由 1s 上限兜底（fail-closed）。

### 4. 竞态路径（补测）

- **race A**：real 已现、ghost 仍在 `intentGhosts` ⇒ suppressed（渲染 0）。
- **race B**：ghost 已离开 `intentGhosts`、real 未到 ⇒ carried（渲染 1）；real 到达同 commit
  ⇒ carried 空 + suppressed；两条路径均断言无空窗/无同现。

### 5. cancel / timeout / restored

- cancel/timeout：removing 语义不变；不 carry（有意消失）；real 在则撤下但不标记。
- restored：real 在 ⇒ 同帧撤下 + 标记；real 未到 ⇒ **不 carry**（不得留幻影）。

## 三、gap 复算来源（去自指）

| 量 | 来源 |
|---|---|
| `frame` | `replacementFrameRef`（每次 commit +1；`useLayoutEffect`） |
| `nowMs` | `performance.now()`（fallback `Date.now()`），按 frame 缓存 |
| `ghostFrame` / `ghostNowMs` | `prevRenderedRef` 中 ghost **最后实际渲染** commit 的记录 |
| `gapFrames` | `real 首现 frame − ghost 最后渲染 frame` |
| `gapMs` | 对应两次 `performance.now()` 差 |

- r7 live 回放结果：`gapFrames=1`、`gapMs=8.4`（899885.3 → 899893.7），由时间戳复算；
- 无 swap（无 ghost/无 prevRendered）⇒ 不输出 marks；
- 反事实单测：`gapMs=0` 硬编码会红（`mustThrowAssertion`）。

## 四、相位接线

- `ClusterTreeTrigger.tsx`：`hasProgress = hasTurnProgress || currentTurnChildCount>0 ||
  toolCount>0 || assistantTextEvidence`；`useMemo` 依赖补 `assistantTextEvidence`。
- `assistantTextEvidence` 门控不变：当前回合存在且 `endedAt >= turnStartAtMs` + 非空 `main_text`。
- `rootPhase.ts`：`deriveGeneratingForPhase` 改为 `running>0 || pending>0 || rootTurnActive`；
  `turnStartAtMs=null` 不再阻断 ⇒ `deriveRootPhase` 走 reload 回退 ⇒ **working**。
- Panel 不变：只消费 `rootPhase`，不二次 refine（panel/chip 同源）。

## 五、测试与回归

- RED（改前）：`RED_run.log` **3 failed / 3**（空窗 4 帧/75ms；reload idle；assistantText preparing）。
- GREEN：`GREEN_run.log` **6 files / 55 tests passed**。
- module12：`module12_vitest.log` **20 files / 259 tests passed**。
- `tsc --noEmit`：`tsc_module12.log` **exit=0**。
- cherry（10 文件逐个，`cherry_tests.log`）：**10 pass**，含
  `ClusterTreeTrigger.r9phase.test.tsx` **exit=0（reload 转绿）**、
  `ClusterTreeTrigger.r9intent.test.tsx` **exit=0（505 仍绿）**、`r9e2e` exit=0。
- 回放：`replay_r8.log`（真实 planner）`hole=0 / coexist=0 / gapFrames=1 / gapMs=8.4`。

## 六、残余 / 闸门 / 三值

1. **live 未执行**：本叶只做代码 + 单测；空窗=0 / 同现=0 / 纯文本序列 / reload=working
   的产品 live 由 GL 合窗机测。未观测不判绿。
2. **carry 超界路径**：real >1s 未到 ⇒ fail-closed（回 r7 行为）；离线已测，live 未观测 ⇒
   「当前不可判定」。
3. **pending 计数观察项**：carry 期间 DOM ghost=1 而 chip `data-r9-entry-pending=0`
   （chip 仍读状态机；不影响空窗/同现判据）。
4. **dist 未重建**：cherry 经 alias 直连模块12 `src`，测试/开发路径已生效；产物打包由构建流程负责。
5. 三值：
   - 同帧收口（离线）：**已闭合（实现达成）**；live：**当前不可判定**。
   - 相位接线（离线）：**已闭合（实现达成）**；live：**当前不可判定**。
   - CP-V-Design：**未闭合**（依赖 live）。
6. **闸门**：无新增测试闸门（cherry 10/10）；历史 r9phase reload 闸门已由人类裁「reload ⇒ working」解除。
