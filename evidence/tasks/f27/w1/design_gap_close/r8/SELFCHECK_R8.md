# f27 · W1-INFRA · r8 · SELFCHECK（器械自检）

> 纪律：AGENTS §4.13「观测动作发生性断言」+ 红先证；0 命中不得直接判产品红/绿。
> 本源只覆盖离线（单测 / DOM / 生产 planner 回放）；**live 未执行**（GL 合窗）。

## 一、观测动作发生性

| 观测 | 命中 | 证据 |
|---|---|---|
| 回放 ghost 窗口 | `firstGhost=420`（>0） | `replay_r8.log` `[R8-REPLAY]` |
| 回放 real 首现 | `firstReal=427`（>firstGhost） | 同上 |
| DOM ghost（carry 前） | 1 | `GREEN_run.log` `R8-carry` |
| DOM real（替换 commit） | true（`[data-cluster-node]` 命中） | `GREEN_run.log` `R8-replacement` |
| 相位 evidence 锚 | `assistantText` | `GREEN_run.log` `P1-preparing` |

## 二、核心判据

| 判据 | 实测 | 三值 |
|---|---|---|
| 空窗（ghost=0 & real=0） | **0 帧** | ✅（离线） |
| 同现（ghost=1 & real=1） | **0 帧** | ✅（离线） |
| 替换 commit | `ghost=0 / real=true` | ✅ |
| carry commit | `ghost=1 / real=false` | ✅ |
| gapFrames | **1**（426→427，commit 序号差） | ✅ |
| gapMs | **8.4ms**（rAF 时间戳差，非常量） | ✅ |
| 下一 commit | `ghost=0`，无重复标记 | ✅ |
| 无 swap | 不输出 marks | ✅（单测） |
| 超界 carry | `expired` + 不渲染（fail-closed） | ✅（单测） |

## 三、相位自检

| 项 | 证据 |
|---|---|
| 纯文本序列 `idle→preparing→working→idle` | `cpvPhaseSource.r7.test.ts`（10 tests） |
| reload（null + active）⇒ working | 同上 + cherry `ClusterTreeTrigger.r9phase.test.tsx` **exit=0** |
| assistantText 计入 hasProgress | `wiring_r8.log`（静态接线 5/5 PASS；行为纯函数已测） |
| panel 与 chip 同源 | cherry `ClusterTreeTrigger.r9intent.test.tsx` **exit=0**（两锚相位一致） |
| Panel 不二次 refine | `cpvSwapPhase.r5.test.tsx`（preparing + assistantText 仍 preparing） |

## 四、回归

| 项 | 结果 | 证据 |
|---|---|---|
| module12 | **20 files / 259 tests passed** | `module12_vitest.log` |
| tsc --noEmit | **exit=0** | `tsc_module12.log` |
| cherry 10 文件 | **10 pass**（含 r9intent / r9phase / r9e2e） | `cherry_tests.log` |
| RED | **3 failed**（AssertionError） | `RED_run.log` |
| GREEN | **6 files / 55 tests** | `GREEN_run.log` |

## 五、已知边界（诚实登记）

- **live 未执行**：本叶资源纪律禁起 dev / 连 CDP；空窗=0 / 同现=0 / reload=working 的**产品 live**
  仍为「当前不可判定」，由 GL 合窗机测。
- **carry 超界**（real >1s 未到）：fail-closed 回 r7 行为，离线已测；live 未观测 ⇒ 三值当前不可判定。
- **pendingIntents 计数**：DOM ghost 数含 carry；chip `data-r9-entry-pending` 仍来自 bridge 状态机
  ⇒ carry 窗口内 chip=0 而 DOM=1（观察项，不影响空窗/同现判据）。
