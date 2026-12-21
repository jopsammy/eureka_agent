# f27 · W1-INFRA · r8 · BEFORE / AFTER

> 人类裁决：**A = 真无 overlap**；reload ⇒ working；assistantText 接入 `hasProgress`。
> 变更档：`.trae/documents/20261103_模块12_CPV同帧收口与相位接线.md`（`module12-20261103-05`）。

## 一、同帧（r7 live 帧时间线回放）

| 量 | 改前（r7 planner，不 carry） | 改后（r8 planner，有界 carry） |
|---|---|---|
| ghost 可见 | 420–422（3 帧） | 420–422 + carry 423–426 |
| real 首现 | 427 | 427 |
| 空窗（ghost=0 & real=0） | **4 帧**（423–426） | **0 帧** |
| 同现（ghost=1 & real=1） | 0 | **0** |
| gapFrames | 5（最后 ghost 422 → real 427） | **1**（carry 末 commit 426 → real 427） |
| gapMs | 75.0ms（899818.7 → 899893.7） | **8.4ms**（899885.3 → 899893.7） |
| 替换标记 | 无（prevRendered 已空） | **有**（`data-r9-swap-gap-frames=1`） |

> 回放数据：`test_reports/f27/w1/live/r7/swap_frames_raw.json`（4000 帧）；
> 执行：真实 `planReplacement` + `composeRenderedPlacements`（`replay_r8.py` → vitest）。

## 二、相位

| 场景 | 改前（r7） | 改后（r8） |
|---|---|---|
| 纯文本回合（assistantText 已产出） | `preparing`（无 working） | `preparing → working` |
| 纯文本完整序列 | `idle → preparing → idle` | **`idle → preparing → working → idle`** |
| reload（`turnStartAtMs=null` + active） | `idle` | **`working`** |
| panel vs chip | 同源（r7 已达成） | 同源（不变） |
| assistantText 供源 | 仅 Panel 属性，未入 hasProgress | 入 `deriveRootPhase.hasProgress` |

## 三、测试/回归

| 项 | 改前（r7 收口） | 改后（r8） |
|---|---|---|
| RED | 3 failed（同现 1 / gap 常量 / Panel refine） | **3 failed**（空窗 4 / reload idle / assistantText preparing） |
| GREEN | 3 files / 25 | **6 files / 55** |
| module12 | 19 files / 245 | **20 files / 259** |
| tsc | exit=0 | **exit=0** |
| cherry 10 文件 | 9 pass / 1 fail（r9phase reload） | **10 pass**（r9phase 转绿） |
| 回放 | hole=0（无效判据，r7 GN-004 SB-B） | **hole=0（生产 planner 实测）** |

## 四、口径更正（重要）

- r7「hole 97→0」= **无效回放**：`replay_r7.py` 对 `[first_ghost, first_real)` 无条件返回
  ghost=true，且与自身 `first_real_i=816` 矛盾（GN-004 SB-B）。
- r7 live 实际 = **空窗 4 帧 / 75.0ms**（ghost 420–422、real 427）。
- r8 的 hole=0 / gap=8.4ms 是**生产 planner 对同一 r7 帧时间线的离线回放**；
  **产品 live 仍待 GL 合窗验证**（未观测不判绿）。
