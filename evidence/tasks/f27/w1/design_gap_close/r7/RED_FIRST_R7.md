# f27 · W1-INFRA · r7 · RED FIRST

> 日期：2026-11-03 · 叶：GL-S5-W1-INFRA / f27「真无 overlap + 相位单源」
> 人类裁决 **A = 真无 overlap**；`ClusterTreeTrigger.r9intent.test.tsx:505` 保留不改
> （设计契约 `CP_V_DESIGN.md:267-268`）。
> 变更档：`.trae/documents/20261103_模块12_CPV无overlap与相位单源.md`（`模块12-20261103-04`）。

## 一、判据（改前必须红）

| # | 断言 | 改前（r6）语义 | 证据 |
|---|---|---|---|
| RED-1 | ghost 仍在 `intentGhosts`、real 已进入 VM ⇒ 同一 commit `ghost=0` | r6 在 ghost 仍在状态机时跳过 carry，ghost 继续渲染 ⇒ `ghost=1` | `RED_run.log` `expected 1 to be +0` |
| RED-2 | `gapFrames/gapMs` 由 frame / 时间差复算 | r6 硬编码 `0/0`，`swapFrame=swapGhostFrame=input.frame` 自指 | `RED_run.log` `real 存在 ⇒ ghost 必须被抑制: expected false to be true` |
| RED-3 | Panel `preparing + assistantText` 仍为 `preparing`（不二次 refine） | r6 Panel `refineRootPhase` 提升为 `working` | `RED_run.log` `expected 'working' to be 'preparing'` |
| RED-4 | 旧 live 帧（97 帧空窗）在新规则下 `hole=0` | 旧规则 `hole_frames=97` | `replay_before_fix.log` `hole_frames=97 / gap_ms=1242.2` |

## 二、红先证执行（改前）

- 临时红测：`src/__tests__/zzRedFirst.r7.red.test.tsx`（跑完即删除，未进入最终套件）。
- 命令：`python run_module12_vitest.py RED_run src/__tests__/zzRedFirst.r7.red.test.tsx`
- 结果：**3 failed / 4**（全部 `AssertionError`；第 4 条为对照「panel 相位 === 输入相位」改前已绿）。
- 关键输出：
  - `真无 overlap：real 出现即撤 ghost: expected 1 to be +0`
  - `real 存在 ⇒ ghost 必须被抑制: expected false to be true`
  - `Panel 不得二次 refine: expected 'working' to be 'preparing'`
- 旧 live 帧回放（判据有区分力）：`replay_before_fix.log` →
  `hole_frames=97 / hole_span=[719,815] / gap_ms=1242.2`（退出 1，预期红）。

## 三、GREEN 侧（改后）

- `GREEN_run.log`：planner + 组件 + 相位纯函数 = **3 files / 25 tests passed**。
- 关键自检行：
  - `[R7-SELFCHECK] T1-pre {"ghost":1,"real":false,"coexist":0}`
  - `[R7-SELFCHECK] T1-replacement {"ghost":0,"real":true,"coexist":0,"gapFrames":"1","gapMs":"137.0044..."}`
  - `[R7-SELFCHECK] T1-next {"ghost":0,"real":true,"coexist":0}`
  - `[R7-SELFCHECK] T3-real-first {"ghost":0,"real":true,"coexist":0}`
  - `[R7-SELFCHECK] P1-preparing {"phase":"preparing","evidence":"assistantText"}`
- 旧 live 帧回放（r7 规则）：`replay_r7.log` → `hole_frames=0 / overlap_frame_count=0 / gap_frames=1 / gap_ms=233.7`。
- module12：**19 files / 245 tests passed**（`module12_vitest.log`）。
- `tsc --noEmit`：**exit=0**（`tsc_module12.log`）。
- cherry（10 文件逐个）：**9 pass / 1 fail**——`r9intent` **exit=0（505 绿）**；
  `r9phase` 的 reload 断言 `expected 'idle' to be 'working'` 为 r7 设计变更闸门（见 IMPL_NOTES §五）。

## 四、口径注记

- 真无 overlap：替换 commit 为 `ghost=0 + real=1`；上一 commit 为 `ghost=1 + real=0`；
  **不存在** `(ghost=1, real=1)` 采样（`coexist=0`）。
- `gapMs` 为**实测**：组件 harness 的 commit 间隔（137.0ms）包含测试调度开销；
  产品 live 的 rAF 帧间隔由 GL 下一阶段合窗测量。判据不写死数值，只断言「由 frame/时间差产生」。
- 旧 live 帧回放 `gap_ms=233.7` 是旧时间线最后一个 ghost-only 采样到 real 首采样的间隔
  （长帧），不是产品新运行值；用于证明判据非恒真。
