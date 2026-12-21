# f27 r4b · RED FIRST（oracle 修正后的改前红先证）

> 日期：2026-11-03
> 判据文件：`modules/模块12_集群树可视化/src/__tests__/cpvRootBreathing.r4.test.tsx`（oracle 已改绑 fill-opacity 振幅）
> 原始日志：`r4b/RED_run.log`（**改代码之前**运行；exit=1 / 2 failed / 2 passed）
> 变更档：`.trae/documents/20261102_模块12_CPV根呼吸口径修正.md`

## 〇、时间戳顺序（证明 RED 先于实现）

| 阶段 | 命令 | 起始 → 结束 | exit |
|---|---|---|---|
| **RED**（改前） | `python r4b/run_module12_vitest.py RED_run src/__tests__/cpvRootBreathing.r4.test.tsx` | **2026-11-03T00:25:33 → 00:25:36** | 1（2 failed） |
| 实现 | 编辑 `CubeNode.tsx`（keyframes + 规则 + 注释） | ~00:25:40 | — |
| GREEN（首次，编译期失败） | 同上，`GREEN_run` | 00:25:48 → 00:25:51 | 1（CSS 注释含反引号 → esbuild 解析失败，非产品红） |
| GREEN（第二次，测试自身正则缺陷） | 同上 | 00:25:57 → 00:26:00 | 1（判据自身 `[^{}]*` 无法跨 `${...}`） |
| **GREEN（终态）** | 同上 | **2026-11-03T00:26:22 → 00:26:25** | **0（4 passed）** |

> 注：`RED_run.log` / `GREEN_run.log` 头部只写 `# end=`；真实起始时刻取自 runner stdout（上面的表）。

## 一、RED 两条异常原文（产品判据）

### RED-2 · 根 preparing 的 `.iso-right` 未走 fill-opacity 通道

断言：根 preparing 时 `.iso-right` 的 computed animation 周期 3.2s，keyframes 含 `fill-opacity` + 低位 `0.896`，且不含 `transform` / `scale(`。

改前器械自检（CSSOM 原文）：

```json
{"faceHits":1,"styleSheetRuleCount":120,"animation":"cdEvHu 3.2s ease-in-out infinite","keyframeName":"cdEvHu","keyframesHit":1,"keyframes":"@keyframes cdEvHu { \n  0%,100% {transform: scale(1);} \n  50% {transform: scale(1.026);} \n}"}
```

异常原文：

```text
AssertionError: expected '@keyframes cdEvHu { \n  0%,100% {tran…' to contain 'fill-opacity'
 ❯ src/__tests__/cpvRootBreathing.r4.test.tsx:221:23
```

### RED-3 · 振幅基准未绑定既有 running 呼吸（0.08 × 1.30 = 0.104）

断言：`g4RootBreathe` 的振幅 = `g4BreatheRight` 基准 0.08 × 1.30 = 0.104（低位 0.896），且 preparing 规则块只挂 `animation`。

改前器械自检（源码原文）：

```json
{"sourceLength":24057,"runningKeyframesHit":1,"rootKeyframesHit":1,"preparingRuleHit":1,
 "runningBody":"\n  0%, 100% { fill-opacity: .92 }\n  50% { fill-opacity: 1 }\n",
 "rootBody":"\n  0%, 100% { transform: scale(1) }\n  50% { transform: scale(1.026) }\n"}
```

异常原文：

```text
AssertionError: expected false to be true // Object.is equality
 ❯ src/__tests__/cpvRootBreathing.r4.test.tsx:258:54
```

### RED-1 / RED-4（改前即绿，非本轮修复目标）

- RED-1（根锚存在性）改前已绿：`{"nodeAnchors":2,"rootAnchors":1}` —— r4 的实现面（根 + preparing）本来就是对的，本轮只改机制。
- RED-4（chip 回滚）改前已绿 —— r4 已完成 chip 回滚，本轮不回归。

## 二、GREEN 结果

```text
Test Files  1 passed (1)
     Tests  4 passed (4)
  Duration  2.09s
exit=0  (2026-11-03T00:26:22 → 00:26:25)
```

## 三、反事实（产品级两跑制，改真实源码 → 跑 → 复原）

脚本：`r4b/counterfactual_r4b.py`；日志：`r4b/CF_A_keyframes_092.log` / `r4b/CF_B_no_preparing_rule.log`。

| 反事实 | 变异 | 结果 |
|---|---|---|
| **A** | `0%, 100% { fill-opacity: 0.896 }` → `0.92`（= 未放大） | **exit=1；2 failed**（RED-2 `to contain '0.896'` 失败；RED-3 振幅断言 false） |
| **B** | preparing 规则选择器 `[data-r9-root-breathing='1']` → `'X'`（等价删除规则） | **exit=1；2 failed**（RED-2 回落到 running 的 `.92` 通道；RED-3 规则块缺失） |

复原校验：

```text
[cf] baseline sha256=7D67E25C0A325062DAAEC6F4D91E15263310DEFF4722DAEFF731385D73DC03C6
[cf] restored sha256=7D67E25C0A325062DAAEC6F4D91E15263310DEFF4722DAEFF731385D73DC03C6 ok=True
```

## 四、测试自身勘误（诚实登记，非产品期望放宽）

1. **CSS 注释含反引号**：`CubeNode.tsx` 的 styled-components 模板内注释写了 `` `g4BreatheRight` ``，反引号提前终止模板字符串 → esbuild `Expected ";" but found "g4BreatheRight"`。改为不带反引号的写法，语义未变。
2. **判据正则 `[^{}]*` 无法跨 `${g4RootBreathe}`**：`preparingRule` 捕获到 `animation: $` 即止 → `preparingRuleIsAnimationOnly` 恒 false。改为 `\{\n([\s\S]*?)\n  \}`。这是**判据自身的解析缺陷**，不是产品期望调整。
3. **反事实 A 只替换首个 0.896**：源码中 `0.896` 同时出现在注释与 keyframes 中，`String.replace` 只替首个（注释），未变异到关键帧 → 反事实假绿。改为 `split/join` 全量替换。

以上三处均在实现侧/判据侧修正后重跑；RED 的两条产品断言（RED-2 / RED-3）在**任何一版判据**下都是真实失败（见 §一 的 `scale(1.026)` 原文）。
