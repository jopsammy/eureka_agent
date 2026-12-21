# f27 · W1-INFRA · r7 · BEFORE / AFTER

> 人类裁决 **A = 真无 overlap**；`r9intent:505` 保留不改（`CP_V_DESIGN.md:267-268`）。

## 一、BEFORE（r6）

| 面 | 行为 |
|---|---|
| ghost 替换 | ghost 离开 `intentGhosts` 后仍 carry 一帧（overlap）；ghost 仍在 `intentGhosts` 时**跳过** carry |
| 同现 | live real 首现 462、ghost 493 才撤 ⇒ **32 个 rAF 采样 ≈500ms 同现** |
| gap | `gapFrames=0 / gapMs=0` **硬编码**；`swapFrame=swapGhostFrame=input.frame` 自指 |
| hold | 真实节点未上屏时 ghost 以 `data-r9-ghost` 驻留（3s 上限） |
| 505 | `start 同帧归零` 失败（overlap 使 ghost=1） |
| 相位 | Panel 二次 `refineRootPhase`；assistantText = `endedAt !== null`（消息壳）；`turnStartAtMs=null` → working 脉冲 |
| panel/chip | panel `preparing 0`；chip `preparing 411/411`（分裂） |

## 二、AFTER（r7）

| 面 | 行为 | 文件 |
|---|---|---|
| real 出现即撤 | 只要 `resolveChild(intentKey) ∈ realNodeIds`，本 commit 不渲染该 ghost（含 ghost 仍在 `intentGhosts`） | `swapHold.ts` / `ClusterTreeIso.tsx` |
| 无 carry/hold | ghost 离开状态机且 real 未到 ⇒ 不驻留；无第三态 | `swapHold.ts` / `ClusterTreeIso.tsx` |
| gap 复算 | `gapFrames = frame - ghostFrame`；`gapMs = performance.now() - ghostLastNow`；按 commit 缓存 | `swapHold.ts` / `ClusterTreeIso.tsx` |
| start 同 commit | render 期同步记录 child kernel ⇒ optimistic 真实节点同 commit 注入 | `ClusterTreeTrigger.tsx` |
| cancel/timeout | 不延长、不标记；restored 不留幻影 | `swapHold.ts` |
| 相位单源 | Panel 只消费 `rootPhase` prop；evidence attr 仅展示宿主证据 | `ClusterTreePanel.tsx` |
| assistantText | 当前回合 `main_text` 非空 + `endedAt >= turnStartAtMs` | `ClusterTreeTrigger.tsx` / `domain/assistantText.ts` |
| null 脉冲 | `deriveGeneratingForPhase`：null 且无 child/pending ⇒ idle | `rootPhase.ts` / `ClusterTreeTrigger.tsx` |
| 505 | **绿**（start 后 ghost=0） | `cherry_tests.log` |

## 三、数字对照

| 指标 | BEFORE（r6） | AFTER（r7） |
|---|---|---|
| 同现帧数（ghost=1 & real=1） | 32（live）/ 1（组件 overlap） | **0** |
| 替换 commit ghost | 1（overlap） | **0** |
| 替换 commit real | 1 | **1** |
| gap-frames | 硬编码 0 | **1（frame 差实测）** |
| gap-ms | 硬编码 0 | **实测（组件 137.0ms / 旧帧回放 233.7ms）** |
| 第三态 / hold | hold（3s） | **无** |
| 旧 live 帧 hole | 97 帧 / 1242.2ms | **0 帧**（r7 规则回放） |
| panel `preparing` | 0 | **由 trigger 单源供给（同 chip）** |
| module12 | 18/236 | **19/245** |
| tsc | 0 | **0** |
| cherry r9intent 505 | fail | **pass（15/15）** |
| cherry r9phase | pass | **1 fail（reload null 断言，设计变更闸门）** |

## 四、闸门

- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx:187-193`
  「reload（turnStartAtMs=null）⇒ working」与 r7 B3「null 应保持 preparing/idle」冲突。
  **未改未列名 cherry**（写面红线）⇒ 闸门；需人类裁「reload 语义」或授权改该断言。
- `ClusterTreeTrigger.r9intent.test.tsx:505` **已绿**，不再是闸门。
