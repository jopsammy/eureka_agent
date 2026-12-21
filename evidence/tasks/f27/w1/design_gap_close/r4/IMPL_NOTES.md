# f27 r4 · IMPL NOTES

> 日期：2026-11-02
> 叶：GL-S5-W1-INFRA / f27「r4 根立方体呼吸修正」
> 人类裁决：③-01 原义 = 根立方体 preparing 呼吸（解释 A）；r3 chip 实现回滚。
> 设计正本**未改**：`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md` 一字未动。

## 一、二选一：`deriveEntryBreathing` 处置 = `@deprecated`（不删除）

- 任务要求：删除，或标 `@deprecated` 且无消费者；若删除会破坏既有测试则取后者。
- 事实：`cpvBreathingFade.r3.test.tsx` 原第 ③-01 节直接读取并断言 `deriveEntryBreathing`（`typeof derive === 'function'` 等），删除导出会破坏该测试。
- 选择：**保留导出并标 `@deprecated`**（`rootPhase.ts:56-69`），同时把该测试的 r3 chip 断言移除（该断言已被人类裁决废弃）。移除后函数**无消费者**。
- 未在 `view/index.ts` 移除导出（与 `@deprecated` 兼容分支一致）；若后续确认无外部消费者，可另行删除并走导出变更流程。

## 二、振幅算式与实现口径（须 GN-004 注意）

- 本轮人类给定：`running 现振幅 = scale(1.02) → 幅度 0.02；×1.30 ⇒ 0.026 ⇒ scale(1.026)`。
- 实际代码现状（只读核对）：
  - `CubeNode.tsx:451-454` 的 running 呼吸 `g4BreatheRight` 是 **fill-opacity `.92 → 1`**（幅度 0.08），不是 scale；
  - `CubeNode.tsx:470-473` 的 `g4SettleIn` 才是 `translateY(-2px) scale(1.02) → scale(1)`，且是**一次性** settle 动画（`animation-iteration-count: 1`），不是 running 循环呼吸。
  - 即「`CubeNode.tsx:471` = running 呼吸」的引用与当前源码不符；471 行是 `g4SettleIn` 的关键帧。
- 本叶处置：**按人类给定的振幅算式与 `.iso-right` 选择器实现**——
  - 新增 `g4RootBreathe`：`scale(1)` ↔ `scale(1.026)`；
  - 作用于根 `preparing` 的既有 `.iso-right`（`CubeNode.tsx:649-654`）；
  - 时长/缓动复用既有 running 呼吸 `3.2s ease-in-out infinite`；
  - 不新增几何、外环弧、第二指示器。
- 副作用（显式登记）：根 preparing 期，`.iso-right` 的既有 running `fill-opacity` 呼吸被本规则的 `scale` 动画覆盖（同一 `animation` 属性）。preparing 结束锚消失后自动回落既有 running / 静止。
- 若审查认为必须同时保留 running 的 `fill-opacity` 呼吸，可改为双动画组合；本叶未擅自扩写，避免超出人类给定口径。

## 三、传递链路（最小、全在模块12 内部）

```
ClusterTreePanel.rootPhase
  → ClusterTreeIso（:174 解构，:450 仅 current Canvas 透传）
    → ClusterTreeCanvas（:360 prop，:1158 传 IsoNode）
      → IsoNode（:165 prop，:271 仅 isRoot 传 Cube）
        → Cube（:204 prop，:216 派生，:283 锚，:649 CSS）
```

- 未再改 cherry 的其他文件；cherry 仅回滚 `ClusterTreeTrigger.tsx`（§4.2.1 B 组列名）。
- replay / archive 场景不传 `rootPhase`：历史回放不产生根 preparing 呼吸。

## 四、测试改动（透明登记）

1. **新增** `cpvRootBreathing.r4.test.tsx`：3 条判据 + 反事实 + 器械自检。
2. **修改** `cpvBreathingFade.r3.test.tsx`：删除已回滚的 r3 ③-01 chip 断言与相关 import/守卫；
   ③-05 淡入判据**原样保留**（未改期望）。
3. 测试自身勘误：RED-2 的算式原写成 `1.02 - 1 + 0.026 → 1.046`（常数写错），首次 GREEN 1 条失败；
   改为 `1 + (1.02 - 1) * 1.3 → 1.026`。这是**判据自身修正**，未放宽产品期望。
4. 未改 `ClusterTreeTrigger.test.tsx` / `r9phase` / `r9intent` / `r9e2e` 的任何期望；四文件全绿。

## 五、未改 / 边界

- 未改：`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、未列名 cherry、`vitest.config.ts`、设计正本。
- 未启 dev / 未连 CDP / 未碰共享核 4096 / 桥 8770 / 未执行 git 写。
- preparing **不是第 7 桶**：未触碰 VM `nodes/order/stats`；`data-r9-root-breathing` 只影响 `.iso-right` 动画。
- `prefers-reduced-motion: reduce`：`CubeNode.tsx` 既有 `&, & * { animation: none !important }` 覆盖根呼吸，本批零改动。
- **既有 running 弧的边界**：根 preparing 期根状态仍按既有 `rootStateOf(generating)` 落 `running`，因此 running 的既有高光/外环弧保持（既有状态几何，非本批新增）。SUP-R9-01「不渲染任何外环弧」按「**不为 preparing 新增任何弧**」执行——本批未新增弧、未改 `data-iso-state`、未删既有 running 弧。若后续要求 preparing 期连既有 running 弧也隐藏，属新的设计取舍（须 GN-004 / 人类裁），不在本批擅自扩写。

## 六、三值

| 项 | 三值 |
|---|---|
| ③-01（根立方体呼吸） | **实现达成（离线）/ 待 live** |
| ③-05（淡入） | **实现达成（离线）/ 运行态当前不可判定**（本批未动） |
| CP-V-Design | **未闭合**（须 GN-004 r4 复审 + live） |

## 七、证据索引

`r4/RED_FIRST_R4.md`、`r4/RED_run.log`、`r4/GREEN_run.log`、`r4/SELFCHECK_R4.md`、
`r4/BEFORE_AFTER_R4.md`、`r4/module12_vitest.log`、`r4/tsc_module12.log`、`r4/cherry_tests.log`。
