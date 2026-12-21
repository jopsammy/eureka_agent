# f27 r4b · 器械自检（观测动作发生性断言）

> 日期：2026-11-03
> 纪律：`AGENTS.md §4.13`（器械自检纪律 + 红先证全案强制）。每案报绿/红前先证「观测动作确实发生」。

## 一、DOM 类观测

### S1 · 根锚命中（RED-1）

runner stdout 原文（`r4b/GREEN_run.log` 同值）：

```text
[R4B-SELFCHECK-RED1] {"nodeAnchors":2,"rootAnchors":1}
```

- `[data-cluster-node]` 命中 **2**（= root + session_child_1），非 0 ⇒ 渲染确实发生；
- `[data-cluster-node="root"] [data-r9-root-breathing="1"]` 命中 **1** ⇒ 锚确实挂在根上；
- 非根节点 `session_child_1` 无该锚（断言通过）。

### S2 · 根 `.iso-right` 面命中（RED-2）

```text
[R4B-SELFCHECK-RED2] {"faceHits":1,"styleSheetRuleCount":120,"keyframeName":"kFjMaA","keyframesHit":1,...}
```

- `.iso-right` 命中 **1** ⇒ 目标面存在（不是「锚点 0 命中被误报成渲染缺陷」）；
- CSSOM 可读规则 **120** 条 ⇒ styled-components 的 `<style>` 已被 jsdom 解析。

## 二、CSSOM / getComputedStyle 原文

### S2' · GREEN 态（r4b 实现后）

```json
{"faceHits":1,"styleSheetRuleCount":120,
 "animation":"kFjMaA 3.2s ease-in-out infinite",
 "keyframeName":"kFjMaA","keyframesHit":1,
 "keyframes":"@keyframes kFjMaA { \n  0%,100% {fill-opacity: 0.896;} \n  50% {fill-opacity: 1;} \n}"}
```

判读：**同一 `fill-opacity` 通道**、周期 `3.2s ease-in-out infinite`、低位 `0.896`（振幅 0.104），**无 `transform` / `scale`**。

### S2'' · RED 态（改前 r4 scale 版）

```json
{"faceHits":1,"styleSheetRuleCount":120,
 "animation":"cdEvHu 3.2s ease-in-out infinite",
 "keyframeName":"cdEvHu","keyframesHit":1,
 "keyframes":"@keyframes cdEvHu { \n  0%,100% {transform: scale(1);} \n  50% {transform: scale(1.026);} \n}"}
```

判读：改前命中的是 r4 新增的第二通道（`transform: scale`），证明「既有 running 的 fill-opacity 呼吸被覆盖」为事实，不是推测。

### S2''' · 反事实 B（删 preparing 规则）回落证据

```text
→ expected '@keyframes bvstCw { \n  0%,100% {fill…' to contain '0.896'
```

判读：删掉 preparing 规则后，根 preparing 回落到 **既有 running 的 `g4BreatheRight`**（其低位是 `.92`，非 `0.896`）—— 由此反证：
① preparing 的 ×1.30 确实来自新增规则；
② 既有 running 呼吸规则**仍然存在且未被删除**（回落路径观测到了 `bvstCw`）。

## 三、源码事实观测（RED-3）

```json
{"sourceLength":24057,"runningKeyframesHit":1,"rootKeyframesHit":1,"preparingRuleHit":1,
 "runningBody":"\n  0%, 100% { fill-opacity: .92 }\n  50% { fill-opacity: 1 }\n",
 "rootBody":"\n  0%, 100% { fill-opacity: 0.896 }\n  50% { fill-opacity: 1 }\n"}
```

- 两段 keyframes 均命中（`runningKeyframesHit=1` / `rootKeyframesHit=1`）⇒ 解析器确实读到源码正文；
- preparing 规则块命中 1 ⇒ 源码扫描确实定位到规则；
- 振幅由 `runningBody` 解析（`1 − 0.92 = 0.08`）再算 `×1.30 = 0.104`，**不硬编码 0.08** —— oracle 绑定设计事实。

## 四、判据能红（两跑制）

| 判据 | 红侧证据（期望 AssertionError） | 绿侧 |
|---|---|---|
| 通道 = fill-opacity 且低位 0.896 | 改前 `to contain 'fill-opacity'` / 反事实 A `to contain '0.896'` | GREEN 通过 |
| 振幅 = 0.08 × 1.30 | 改前 `expected false to be true`（`rootBreathIsAmplifiedFillOpacity`） | GREEN 通过 |
| preparing 规则只挂 animation | 改前 `preparingRuleIsAnimationOnly` false / 反事实 B false | GREEN 通过 |
| chip 仅 active 驱动 | r3 接线 token 注入副本 → false + `mustThrowAssertion` 通过 | GREEN 通过 |

> 全部判据均同时具备红/绿两跑，且反事实 A/B 使用**真实产品源码变异**（`counterfactual_r4b.py`），非仅纸面预期。

## 五、未观测面（诚实边界）

- **live 视觉呼吸**：本轮全离线（未启 dev / 未连 CDP），「人眼可见的呼吸节奏」不在本轮取证范围 ⇒ 三值维持「待 live」。
- **`prefers-reduced-motion`**：本轮零改动（沿用 `CubeNode.tsx` 既有 `&, & * { animation: none !important }`），未新增运行时观测。
