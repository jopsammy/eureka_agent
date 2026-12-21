# f27 r4 · 器械自检（观测动作确实发生）

> 日期：2026-11-02
> 证据源：`r4/GREEN_run.log`（module12 jsdom + styled-components CSSOM；**离线，非 live**）
> 纪律：先证明观测动作发生，再报红/绿（AGENTS §4.13 器械自检纪律）。

## 一、DOM / CSSOM 自检

| 项 | 观测值 | 来源 |
|---|---|---|
| 节点锚命中数 | `nodeAnchors = 2` | `[R4-SELFCHECK-RED1]` |
| 根呼吸锚命中数 | `rootAnchors = 1`（根 preparing） | 同上 |
| 根 `.iso-right` 命中数 | `faceHits = 1` | `[R4-SELFCHECK-RED2]` |
| CSSOM 可读规则数 | `styleSheetRuleCount = 120` | 同上 |
| animation 字符串原文 | `cdEvHu 3.2s ease-in-out infinite` | 同上 |
| keyframe 规则命中 | `keyframesHit = 1` | 同上 |
| keyframes 原文 | `@keyframes cdEvHu { \n  0%,100% {transform: scale(1);} \n  50% {transform: scale(1.026);} \n}` | 同上 |
| 非根节点根呼吸锚 | `null`（`session_child_1` 无锚） | RED-1 断言 |
| working / idle 根呼吸锚 | `null`（两次渲染均无锚） | RED-1 断言 |
| chip 源文件大小 | `> 1000` 字符且含 `data-cluster-tree-breathing` | RED-3 断言 |
| chip 呼吸锚 / 派生调用 | 0 命中（判据 `chipBreathingOnlyByActive === true`） | RED-3 断言 |
| 渲染帧数 | **当前不可判定（jsdom 无真实合成帧）** | 离线替代证据 = React `act()` 渲染成功 + DOM 锚点命中 + CSSOM 规则可读；帧级留待 live |

> **诚实边界**：jsdom 不产生 Chromium 合成帧，故「渲染帧数 > 0」无法在离线层观测。本叶不以 DOM 命中冒充帧数；该子项标记为**当前不可判定**，live 批补取。

## 二、红先证反事实（GREEN 侧复验）

| 判据 | 反事实 | 结果 |
|---|---|---|
| 根呼吸锚仅 preparing | 在 `working` / `idle` 下断言锚非空 | ✅ 抛 `AssertionError` |
| 振幅必须是 1.026 | 断言 keyframes 含 `scale(1.03)` | ✅ 抛 `AssertionError` |
| chip 已回滚 | 把 r3 接线 token 注入源码副本 | ✅ 判据 false 并抛 `AssertionError` |

## 三、边界

- 本自检为 **DOM/CSSOM 层**：证明锚点产出、类名匹配、animation 声明与 keyframes 文本；**不证明**真实 Chromium 合成帧的视觉观感（live 待后续）。
- 未启 dev / 未连 CDP / 未碰共享核 4096 / 桥 8770。
- `prefers-reduced-motion`：`CubeNode.tsx` 既有 `@media (prefers-reduced-motion: reduce) { &, & * { animation: none !important } }` 覆盖根呼吸，本批未改该规则。
