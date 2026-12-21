# f27 · W1-INFRA · r5 · RED FIRST（改前红先证）

> 日期：2026-11-03
> 判据文件：`modules/模块12_集群树可视化/src/__tests__/cpvSwapPhase.r5.test.tsx`
> 原始日志：`r5/RED_run.log`（**实现之前**运行；`exit=1` / `4 tests | 3 failed | 1 passed`）
> 实现基线（改前 SHA256）见变更档
> `.trae/documents/20261103_模块12_CPV同帧替换与相位修正.md §三`。

## 一、RED 与异常原文

### RED-1 · ghost 撤下后视图空窗（真实节点未上屏）

断言：`ghost` 从 `intentGhosts` 消失、真实节点尚未进入 VM 时，
`[data-r9-swap-ghost="1"]` 必须存在（禁 97 帧空窗）。

改前器械自检：

```text
[R5-SELFCHECK] T1-ghost-visible {"ghost":1,"swapGhost":0}
[R5-SELFCHECK] T1-ghost-consumed-real-absent {"ghost":0,"swapGhost":0}
```

异常原文：

```text
AssertionError: expected +0 to be 1 // Object.is equality
 ❯ src/__tests__/cpvSwapPhase.r5.test.tsx:138:30
```

> 观测动作已发生（ghost 命中 1 → 0），目标确有空窗；不是「锚点没命中」的器械假红。

### RED-2 · 真实节点无同帧可机判锚

断言：真实节点接管后必须带 `data-r9-swap-mode="same-frame"` +
`data-r9-swap-gap-frames ≤ 1` + `data-r9-swap-gap-ms ≤ 16.7`。
改前同一用例在 RED-1 已失败（未执行到 RED-2 的读取），但源码检索确认
`data-r9-swap-*` 系列锚点改前全不存在（`findstr` 0 命中）。

### RED-3 · `preparing` + 进度证据仍为 `preparing`（消费点未看证据）

断言：`ClusterTreePanel` 在 `rootPhase="preparing"` + 当前回合真实节点
证据下，`[data-cluster-panel-root] data-r9-root-phase` 必须为 `working`。

异常原文：

```text
AssertionError: 真实节点 ⇒ working: expected 'preparing' to be 'working' // Object.is equality
 ❯ src/__tests__/cpvSwapPhase.r5.test.tsx:190:73
```

工具块证据（`turn.tools=2`）同型：

```text
AssertionError: expected 'preparing' to be 'working' // Object.is equality
 ❯ src/__tests__/cpvSwapPhase.r5.test.tsx:201:55
```

## 二、上一轮 live 数据回放（真实数据 RED）

脚本：`r5/replay_live_hole.py`（只读 `test_reports/f27/w1/live/s2c15_frames_frames.json`）；
日志：`r5/replay_live_hole.log`。

```text
{"frames": 861, "first_ghost_i": 713, "last_ghost_i": 718, "first_real_i": 816,
 "hole_frames": 97, "hole_span": [719, 815], "gap_ms": 1242.2}
AssertionError: AssertionError: hole_frames=97 (expected 0), gap_ms=1242.2
```

⇒ 「ghost 与 real 之间无空帧」在改前真实数据上必抛 `AssertionError`（97 帧 / 1242.2ms）。

## 三、反事实（判据非恒真）

- `CF-swap-disabled`（`swapHoldOverride=false`）在改前即通过：
  它断言「关闭 hold ⇒ 必然空窗（`swapGhostCount === 1` 抛 `AssertionError`）」。
  该用例在改后仍通过 —— 证明**闭合空窗的是 hold 本身**，不是判据恒真。
- `idle` 不得被证据提升、`preparing` 无证据保持 `preparing`、
  历史终态子节点不得钉住 `working`：均在 GREEN 侧以 `mustThrowAssertion` 保留反事实。

## 四、诚实边界

- 本 RED 为 **jsdom 组件级**，不是 live 逐帧；live 因资源门未执行（见 `IMPL_NOTES.md §四`）。
- `assistantText` 证据的**供源**在宿主（cherry `useClusterIntentBridge`）；
  本叶未改 cherry（红线），故 live 的「纯 assistant 文本回合」仍不能在本叶闭合。
