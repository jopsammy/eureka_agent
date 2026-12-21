# f27 · W1-INFRA · r8 · RED FIRST（改前）

> 日期：2026-11-03 · 叶：GL-S5-W1-INFRA / f27「r8 同帧收口 + 相位接线」
> 人类裁决：**A = 真无 overlap**；reload 按设计 `:129`（reload ⇒ working）；assistantText 接入 `hasProgress`。
> 变更档：`.trae/documents/20261103_模块12_CPV同帧收口与相位接线.md`（`模块12-20261103-05`）。
> 红测文件：`src/__tests__/zzRedFirst.r8.red.test.ts`（跑完即删，不进入最终套件）。
> 命令：`python test_reports/f27/w1/design_gap_close/r8/run_module12_vitest.py RED_run src/__tests__/zzRedFirst.r8.red.test.ts`

## 一、判据（改前必须红）

| # | 断言 | 改前（r7）语义 | 证据 |
|---|---|---|---|
| RED-1 | r7 live 帧回放：替换窗口空窗=0 / 同现=0 | r7 planner 不 carry；start 即删 ghost ⇒ 4 帧空窗 | `RED_run.log` `expected 4 to be +0` |
| RED-2 | `deriveGeneratingForPhase(null + rootTurnActive)` = true（reload⇒working） | r7 返回 false ⇒ idle | `RED_run.log` `expected false to be true` |
| RED-3 | assistantText 证据应计入 `hasProgress` ⇒ working | Trigger `hasProgress` 未含 assistantText ⇒ preparing | `RED_run.log` `expected 'preparing' to be 'working'` |

## 二、红先证执行（改前）

**结果：3 failed / 3（全部 `AssertionError`）**。

### RED-1（真实 live 帧，非恒真构造）

回放数据源：`test_reports/f27/w1/live/r7/swap_frames_raw.json`（4000 帧）。
当前 r7 planner + 当前 Iso 组合（仅过滤 suppressed，无 carry）：

```text
[R8-RED] replay {"firstGhost":420,"firstReal":427,"holeFrames":4,"coexistFrames":0,"gapMs":75,"gapFrames":5}
AssertionError: 空窗帧数必须为 0: expected 4 to be +0
```

- 空窗 = **423–426 共 4 帧**；ghost 末帧 t=899818.7 → real 首帧 t=899893.7 = **75.0ms**。
- 同现 = 0（r7 已达成）；缺的是「start 后到 real 渲染前保持 ghost」。

### RED-2（reload）

```text
AssertionError: reload 必须视为生成中（working）: expected false to be true
```

### RED-3（assistantText 接线）

复刻 `ClusterTreeTrigger.tsx:917` 的 hasProgress 组合式（hasTurnProgress/childCount/toolCount，
不含 assistantText）：

```text
AssertionError: 纯文本回合 assistantText 已出现 ⇒ working: expected 'preparing' to be 'working'
```

## 三、GREEN 侧（改后）

- `GREEN_run.log`：**6 files / 55 tests passed**。
- 真实 planner 回放：`replay_r8.log` →
  `firstGhost=420 / firstReal=427 / holeFrames=0 / coexistFrames=0 / gapFrames=1 / gapMs=8.4`。
- DOM：`R8-carry {ghost:1, real:false, coexist:0}` →
  `R8-replacement {ghost:0, real:true, coexist:0, gapFrames:"1", gapMs:实测}`。
- 相位：纯函数序列 `idle→preparing→working→idle`；reload=working。

## 四、口径注记

- 回放 = **生产** `planReplacement` + `composeRenderedPlacements`；rAF 采样序列作为 commit 序列
  （分析口径，非新 live）。判据读真实帧时间戳，无硬编码。
- gap 改后为 **1 commit / 8.4ms**（ghost 最后渲染 commit 426 → real 首现 commit 427）；
  不再是 r7 的 4 帧 / 75ms，也不是 r7 错误回放的「97→0」。
- 本 RED 不证明 live；live 由 GL 合窗验证。
