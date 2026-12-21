# f27 · W1-INFRA · r6 · RED FIRST

> 日期：2026-11-03 · 叶：GL-S5-W1-INFRA / f27「真同帧 + assistantText 供源」
> 人类裁决 B（真正同帧）；GN-004 `ses_e627d3c0bffe0Z69aNHhrEFBG4` 判 r5 hold 不成立。

## 一、判据（改前必须红）

| # | 断言 | 旧语义 | 证据 |
|---|---|---|---|
| RED-1 | 替换 commit：`[data-r9-ghost="1"]` = 1 且真实节点 = 1 | 旧实现 start 即删 ghost ⇒ 0 | `RED_run.log` `expected +0 to be 1` |
| RED-2 | 真实节点未上屏时 ghost 仍以 `data-r9-ghost="1"` 驻留 | 旧实现 ghost=0（r5 用第三态冒充） | `RED_run.log` `expected +0 to be 1` |
| RED-3 | `preparing + assistantText` ⇒ `working` | 宿主未接线 `assistantText` ⇒ preparing | `RED_run.log` `expected 'preparing' to be 'working'` |
| RED-4 | 旧 live 帧（97 帧空窗）判 hole=0 | 旧规则 hole=97 | `replay_before_fix.log` `hole_frames=97 / gap_ms=1242.2` |

## 二、红先证执行

- 临时红测（改前语义模拟）：`src/__tests__/zzRedFirst.r6.red.test.tsx`（跑完即删除，未进入最终套件）。
- 命令：`python run_module12_vitest.py RED_run src/__tests__/zzRedFirst.r6.red.test.tsx`
- 结果：**3 failed / 3**（全部 `AssertionError`）；日志 = `RED_run.log`。
- 旧 live 帧回放：`python replay_before_fix.py` → `hole_frames=97 / hole_span=[719,815] / gap_ms=1242.2`；退出 1（预期红）。

## 三、GREEN 侧

- `GREEN_run.log`：r6 组件 + planner + 相位证据 = **3 files / 23 tests passed**。
- 关键自检行：
  - `T1-replacement-frame {"ghost":1,"thirdState":0,"real":true,"mode":"same-frame","gapFrames":"0","gapMs":"0"}`
  - `T1-next-frame {"ghost":0,"thirdState":0,"real":true,"mode":null}`
  - `T2-hold {"ghost":1,"thirdState":0}` → `T2-resolved {"ghost":1,...,"mode":"same-frame"}`
  - `T3-cancelled {"ghost":0}` / `T3-timeout {"ghost":0}`
  - `CF-carry-disabled {"ghost":0}`（反事实，判据非恒真）
- 旧 live 帧回放（新规则）：`replay_after_fix.log` → `hole_frames=0 / overlap_frame=816 / gap_frames=0 / gap_ms=0`。

## 四、口径注记

- 替换帧采用**一帧 overlap**（ghost=1 且 real=1）以满足任务「替换帧 ghost=1/real=1、下一帧 ghost=0」；
  与 `CP_V_DESIGN.md:268`「无 overlap」字面存在口径差，已登记；**未改设计正本**。
- `gap=0` 的权威证据是**同一 DOM 快照 ghost 与 real 同现**（真实渲染路径），不是 hold 计数器自指。
