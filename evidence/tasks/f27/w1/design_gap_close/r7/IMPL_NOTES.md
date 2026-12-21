# f27 · W1-INFRA · r7 · IMPL NOTES

> 日期：2026-11-03 · 叶：GL-S5-W1-INFRA / f27
> 变更档：`.trae/documents/20261103_模块12_CPV无overlap与相位单源.md`（`模块12-20261103-04`）
> 人类裁决：**A = 真无 overlap**；`r9intent:505` 保留不改。

## 一、写了什么

| 文件 | 性质 | 摘要 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/swapHold.ts` | 重写 | `planReplacement`：`suppressed` + 实测 `marks`；无 carry/hold |
| `.../src/view/ClusterTreeIso.tsx` | 修改 | 用 `suppressed` 过滤 ghost；按 commit 记录 frame/now；删 overlap/hold 定时器 |
| `.../src/view/ClusterTreePanel.tsx` | 修改 | 删除二次 `refineRootPhase`；相位只消费 `rootPhase` prop |
| `.../src/view/rootPhase.ts` | 修改 | 新增 `deriveGeneratingForPhase`（null 伪脉冲门控） |
| `.../src/view/index.ts` | 修改 | 导出 `deriveGeneratingForPhase` / `RootPhaseGeneratingInput` |
| `.../src/domain/assistantText.ts` | 新增 | `hasAssistantTextInCurrentTurn`（不进公开 barrel） |
| `cherry-studio-v1.9/.../ClusterTreeTrigger.tsx` | 修改 | render 期记录 child kernel；相位生成态门控；assistantText 证据门控 |
| `.../src/__tests__/swapHold.r5.test.ts` | 重写 | planner 9 tests（suppressed / gap 复算 / cancel/restored） |
| `.../src/__tests__/cpvSwapPhase.r5.test.tsx` | 重写 | 组件 9 tests（真无 overlap / 竞态 / 相位单源） |
| `.../src/__tests__/cpvPhaseSource.r7.test.ts` | 新增 | 7 tests（generating 门控 / assistant 文本门控） |

**未写**：`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、f34/f36 锚点、未列名 cherry 文件；
未做 git 写；未起 dev / 未连 CDP / 未触碰共享核 4096（owner 36228）与桥 8770（owner 39560）。

## 二、同帧机制（real 出现即撤 ghost）

### 1. 判定入口（`swapHold.ts:planReplacement`）

- 对 `prevRendered ∪ nextGhosts` 的每个 `intentKey`：
  - `resolveChild(intentKey) ∈ realNodeIds` ⇒ **本 commit 加入 `suppressed`**；
  - 真实节点首次出现（`!markedChildren.has(child)` 且 `!prevRealNodeIds.has(child)`）⇒ 输出 `marks`；
  - `cancel/timeout` ⇒ 抑制但不标记；`restored` ⇒ 抑制 + 标记（不留幻影）；
  - 真实未出现 ⇒ 不抑制、不标记（由调用方正常渲染；**不 carry / 不 hold**）。

### 2. 为什么「real 出现即撤」覆盖 ghost 仍在 `intentGhosts` 的路径

- `ClusterTreeIso.tsx` 的 `renderedGhosts = ghostPlacements.filter(p => !suppressed.has(p.ghost.intentKey))`。
- 无论 ghost 是否仍在 `intentGhosts`，只要 real 已在 VM，`suppressed` 命中 ⇒ **同一 commit 不渲染**。
- live 竞态（real 来自 `useDelegatedSessions` 先到、start 后到）：real 首现 commit 即抑制；
  start 后续到达只把 ghost 从状态机删除（视觉无变化），不会出现 ~500ms 同现。

### 3. start 同 commit 注入

- `ClusterTreeTrigger.tsx` 在 **render 期**同步把 ghost 的 child kernel 写入 `childKernelsRef`
  （不再依赖 `useEffect`），start 帧写入 `kernelToCherryId` 的同一 render 追加 optimistic child
  ⇒ `buildHostClusterTree` 立刻产出真实节点。start 先到、real 晚到的路径不产生 hole。

## 三、gap 复算方式（非常量）

| 量 | 来源 |
|---|---|
| `frame` | `replacementFrameRef`（每次 commit +1；`useLayoutEffect`） |
| `nowMs` | `performance.now()`（fallback `Date.now()`），按 frame 缓存在 `frameNowRef` |
| `ghostFrame` / `ghostNowMs` | `prevRenderedRef` 中上一 commit 实际渲染 ghost 的 `GhostRecord` |
| `gapFrames` | `frame - ghostFrame` |
| `gapMs` | `nowMs - ghostNowMs` |

- 同一 commit 首次同现 ⇒ `ghostFrame=frame` / `ghostNowMs=nowMs` ⇒ `0/0`（同 commit 定义值）；
- 相邻 commit ⇒ `gapFrames=1`；`gapMs` 为真实墙钟差（GREEN_run 137.0ms；全量跑 330.5ms，随测试调度变化）；
- 反事实测试：`frame 差 2 / 时间差 20 ⇒ 2/20`；旧硬编码 `0/0` 会红。

## 四、相位单源实现

### 1. 触发点（`ClusterTreeTrigger.tsx`）

- `deriveGeneratingForPhase({ turnStartAtMs, rootTurnActive, runningChildren, pendingIntents })`：
  `turnStartAtMs === null` 且无 running child / pending intent ⇒ `false`（idle），消除伪 working 脉冲。
- `rootPhase = deriveRootPhase({ generating, turnStartAtMs, hasProgress, hasPendingIntent, restored:false })`。
- `assistantText` 证据：
  - `turnStartAtMs !== null` 且 `rootTurn.endedAt !== null` 且 `endedAt >= turnStartAtMs`；
  - 当前回合 assistant 消息存在**非空 `main_text`**（`hasAssistantTextInCurrentTurn`）；
  - 不再用「assistant 消息壳存在」单独成立。

### 2. 消费点（`ClusterTreePanel.tsx`）

- 删除 `mergeEvidence` + `refineRootPhase`；`data-r9-root-phase = rootPhase ?? 'idle'`。
- `data-r9-root-phase-evidence = progressEvidenceKinds(progressEvidence)`（仅宿主证据，不改相位）。
- chip（trigger）与 panel 消费同一 `rootPhase` ⇒ 同源一致。

## 五、测试与回归

- RED（改前）：`RED_run.log` **3 failed / 4**（全部 `AssertionError`）。
- GREEN：`GREEN_run.log` **3 files / 25 tests passed**。
- module12：`module12_vitest.log` **19 files / 245 tests passed**。
- `tsc --noEmit`：`tsc_module12.log` **exit=0**。
- cherry（10 文件逐个，`cherry_tests.log`）：
  - **9 pass**，含 `ClusterTreeTrigger.r9intent.test.tsx` **exit=0（505 绿）**、
    `ClusterTreeTrigger.r9e2e.test.tsx`（start 后 ghost=0）、`ClusterTreeStateIntegration.r1.test.tsx`（本轮修正 typo 后实跑）；
  - **1 fail**：`ClusterTreeTrigger.r9phase.test.tsx` 的
    `reload（turnStartAtMs=null）⇒ working`（`expected 'idle' to be 'working'`）。
- 回放：`replay_before_fix.log` `hole=97 / gap_ms=1242.2`；
  `replay_r7.log` `hole=0 / overlap=0 / gap_frames=1 / gap_ms=233.7`。
- cherry `typecheck:web`（tsgo）：`cherry_typecheck.log` exit=2，仅 2 条**既有**错误
  （`R2C1DetailSafe.r2c1.test.tsx` 引用不存在的 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR`），
  **无 `ClusterTreeTrigger.tsx` 类型错误**（非 r7 引入）。

## 六、残余 / 闸门

1. **闸门（有）**：`ClusterTreeTrigger.r9phase.test.tsx:187-193` reload 断言与 r7 B3 冲突。
   - 未改未列名 cherry（写面红线）；需人类裁 reload 语义或授权改该断言。
   - 不影响 505 / 相位单源 / 真无 overlap 的离线结论。
2. **live 未执行**：本叶资源纪律禁起 dev / 连 CDP；live 合窗由 GL 下一阶段排程。
3. **gapMs 口径**：组件 harness 的 commit 间隔包含测试调度开销（137ms）；
   产品 live 的 rAF 帧间隔由 GL 下一阶段测量。判据只钉「由 frame/时间差产生」，不写死数值。
4. **pendingIntents 计数**：DOM ghost 数 = 过滤后 `intentGhosts.length`；chip pending 仍来自 bridge 状态机，
   竞态窗口内可能大于 DOM 数（观察项，不影响相位单源）。
5. 三值：
   - 真无 overlap（离线）：**已闭合（实现达成）**；live：**当前不可判定**（未执行）。
   - 相位单源（离线）：**已闭合（实现达成）**；live：**当前不可判定**（未执行）。
   - CP-V-Design：**未闭合**（live 未执行 + r9phase reload 闸门）。

---

## 七、r8 口径更正（2026-11-03，append-only）

> §五「回放 hole 97→0」为**无效判据**（GN-004 SB-B：`replay_r7.py` 判定恒真，且与自身
> `first_real_i=816` 矛盾）。r7 live 实际 = **空窗 4 帧 / 75.0ms**（ghost 420–422、real 427）。
> r8 以生产 planner 重做回放：hole=0 / coexist=0 / gapFrames=1 / gapMs=8.4；**live 待 GL 合窗**。
> 详见 `r8/` 证据组与四锚 r8 段。
