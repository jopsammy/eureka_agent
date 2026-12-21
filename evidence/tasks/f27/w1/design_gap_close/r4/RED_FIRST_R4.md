# f27 r4 · RED FIRST（改前红先证）

> 日期：2026-11-02
> 判据文件：`modules/模块12_集群树可视化/src/__tests__/cpvRootBreathing.r4.test.tsx`
> 原始日志：`r4/RED_run.log`（改前、回滚与实现之前运行；exit=1 / 3 failed）
> 人类裁决：③-01 原义 = **根立方体** preparing 呼吸（解释 A）；r3 chip 实现须回滚。

## 一、三条 RED 与异常原文

### RED-1 · 根 preparing 的根呼吸锚不存在

断言：根节点在 `rootPhase='preparing'` 时应存在 `[data-cluster-node="root"] [data-r9-root-breathing="1"]`。

改前自检：`[R4-SELFCHECK-RED1] {"nodeAnchors":2,"rootAnchors":0}`

异常原文：

```text
AssertionError: expected +0 to be 1 // Object.is equality
❯ src/__tests__/cpvRootBreathing.r4.test.tsx:123:25
```

### RED-2 · 根 preparing 的 `.iso-right` 动画不含 ×1.30 振幅

断言：根 preparing 时 `.iso-right` 的 computed animation 为 3.2s，且对应 keyframes 含 `scale(1.026)`（= 0.02 × 1.30）。

改前自检（CSSOM 原文）：

```json
{"faceHits":1,"styleSheetRuleCount":117,"animation":"bvstCw 3.2s ease-in-out infinite","keyframeName":"bvstCw","keyframesHit":1,"keyframes":"@keyframes bvstCw { \n  0%,100% {fill-opacity: .92;} \n  50% {fill-opacity: 1;} \n}"}
```

异常原文：

```text
AssertionError: expected '@keyframes bvstCw { \n  0%,100% {fill…' to contain 'scale(1.026)'
❯ src/__tests__/cpvRootBreathing.r4.test.tsx:167:23
```

> 说明：改前该面命中的是既有 running 呼吸 keyframes（`fill-opacity .92→1`），证明「根 preparing 没有独立的 ×1.30 振幅」。

### RED-3 · chip 仍承载入口呼吸（设计正本冲突）

断言：`ClusterTreeTrigger.tsx` 的呼吸只由 `active` 驱动；不得含入口呼吸锚 / 派生调用。

异常原文：

```text
AssertionError: expected false to be true // Object.is equality
❯ src/__tests__/cpvRootBreathing.r4.test.tsx:202:47
```

## 二、红先证纪律

- 三条断言在**回滚 + 实现之前**运行，均真实失败（非 skip / 非 mock 绕过）。
- 红先在 GREEN 侧保留反事实：
  - 根锚：`working` / `idle` 渲染下断言「锚非空」必须抛 `AssertionError`；
  - 振幅：断言 keyframes 含 `scale(1.03)` 必须抛；
  - chip：把 r3 接线 token 注入源码副本后，判据必须为 false 并抛。
- 器械自检：RED-1 节点锚命中 2、根锚命中 0（观测动作发生，目标确实缺失）；RED-2 `.iso-right` 命中 1、CSSOM 规则 117 条、keyframes 命中 1（观测动作发生）。

## 三、测试自身勘误（诚实登记）

首次 GREEN 运行有 1 条失败，原因在**判据自身算错**，不是产品红：

```text
AssertionError: expected 0.04600000000000001 to be close to 1.046, received difference is 1
```

算式应为 `1 + (1.02 − 1) × 1.30 = 1.026`；已改为：

```ts
expect(1.02 - 1).toBeCloseTo(0.02, 6)
expect((1.02 - 1) * 1.3).toBeCloseTo(0.026, 6)
expect(1 + (1.02 - 1) * 1.3).toBeCloseTo(1.026, 6)
```

修正后 GREEN 3/3 通过（`r4/GREEN_run.log`）。未放宽任何产品判据。
