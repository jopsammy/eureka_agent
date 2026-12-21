# f27 · W1-INFRA · r7 · SELFCHECK（器械自检）

> 纪律：AGENTS §4.13「观测动作发生性断言」+ 红先证；0 命中不得直接判产品红/绿。

## 一、DOM 观测（`GREEN_run.log`）

| 观测 | 命中 | 说明 |
|---|---|---|
| `[data-r9-ghost="1"]`（替换前） | 1 | 器械能观测 ghost |
| `[data-cluster-node="session_child_1"]`（替换 commit） | 1 | 真实节点命中 |
| 替换 commit `ghost` | **0** | real 出现即撤 ghost（真无 overlap） |
| 同现帧数（`ghost=1 & real=1`） | **0** | 不存在同一 intentKey 同现 |
| 替换边界帧数 | **1** | `T1-replacement`（一次替换） |
| `data-r9-swap-gap-frames` | `1` | 由 commit frame 差复算（前帧 ghost-only → 本帧 real） |
| `data-r9-swap-gap-ms` | `137.0044...`（GREEN_run）/ `330.54...`（全量跑） | 由 `performance.now()` 差复算；数值随测试调度变化，非常量 |
| 下一 commit ghost | 0 | 标记只在该 commit 输出 |
| real 先于 ghost | ghost=0，无伪造标记 | `T3-real-first` |
| 反事实（real 未出现） | ghost=1 | 抑制判据非恒真 |

## 二、帧序列（自检口径）

```text
commit frame N-1: ghost=1 + real=0
commit frame N  : ghost=0 + real=1 + swap-gap-frames=1 + swap-gap-ms=<measured>
commit frame N+1: ghost=0 + real=1 + swap 标记 absent
```

- 无 `(ghost=1, real=1)` 帧；无第三态 `[data-r9-swap-ghost]`；无 hold 驻留。
- `data-r9-pending-intents` = 过滤后 `intentGhosts.length`（DOM ghost 数一致）。

## 三、gap 复算来源（非常量）

| 量 | 来源 | 位置 |
|---|---|---|
| `frame` | `replacementFrameRef`（每次 commit +1） | `ClusterTreeIso.tsx` r7 block |
| `nowMs` | `performance.now()`（fallback `Date.now()`），按 frame 缓存 | `ClusterTreeIso.tsx:nowMs` / `frameNowRef` |
| `ghostFrame` / `ghostNowMs` | 上一 commit 实际渲染 ghost 的 `GhostRecord.frame/nowMs` | `ClusterTreeIso.tsx` `prevRenderedRef` |
| `gapFrames` | `frame - ghostFrame` | `swapHold.ts:planReplacement` |
| `gapMs` | `nowMs - ghostNowMs` | `swapHold.ts:planReplacement` |

- 反事实：planner 测试 `frame 差 2 / 时间差 20 ⇒ gapFrames=2 / gapMs=20`；
  同一 commit 首次同现 ⇒ `0/0`（同 commit 定义值，不是常量）；
  `mustThrowAssertion` 证明 `gapFrames=0` / `gapMs=0` 的旧硬编码会红。

## 四、panel-vs-chip 相位一致

| 观测 | 证据 |
|---|---|
| Panel 不再二次 refine | `ClusterTreePanel.tsx` 直接 `effectiveRootPhase = rootPhase ?? 'idle'` |
| `preparing + assistantText` | `[R7-SELFCHECK] P1-preparing {"phase":"preparing","evidence":"assistantText"}` |
| panel 相位 === 输入相位 | 组件测试 `idle/preparing/working` 三值逐项断言 |
| trigger 生成态门控 | `deriveGeneratingForPhase`：`turnStartAtMs=null` 且无 child/pending ⇒ false（idle） |
| assistantText 证据 | 当前回合 `main_text` 非空 + `endedAt >= turnStartAtMs`（`hasAssistantTextInCurrentTurn`） |

## 五、回放自检（`replay_before_fix.log` / `replay_r7.log`）

- 数据源：`test_reports/f27/w1/live/s2c15_frames_frames.json`（861 帧；旧 live 时间线）。
- 旧规则：`hole_frames=97 / gap_ms=1242.2`（判据有区分力）。
- r7 规则：`hole_frames=0 / overlap_frame_count=0 / gap_frames=1 / gap_ms=233.7`（实测）。
- 注：这是**旧帧时间线在新渲染规则下的回放**，不是新一轮 live。

## 六、live

- **未执行**（本叶只做代码 + 单元/DOM 测试；资源纪律禁起 dev / 连 CDP）。
- 未触碰共享核 4096（owner 36228）/ 桥 8770（owner 39560）。

---

## 七、r8 口径更正（2026-11-03，append-only，原文保留）

> GN-004 `ses_e61d76c4effepumx3uPsljRIVp` 判定本节 §五 的「r7 规则 hole=0 / gap_ms=233.7」
> 为**无效回放**（SB-B：判据对 `[first_ghost, first_real)` 无条件返回 ghost=true）。
>
> **正文更正**：r7 live 实际 = ghost 420–422、real 首现 427 ⇒ **空窗 4 帧 / 75.0ms**
> （同现 0；无替换标记）。「hole 97→0」结论**撤回**。
> r8 以生产 planner 重做回放：hole=0 / coexist=0 / gapFrames=1 / gapMs=8.4
> （证据 `r8/replay_r8.log`）；**live 仍待 GL 合窗验证**。
