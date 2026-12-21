# MB-2-live · Profiler live 段归属与 mark 实测映射（segment_map_live.md）

> 口径来源：`F701-a-MB/spec.md §3.1b`（Profiler）。段归属定义沿用 MB-2 fixture 轴
> `profiler/segment_map.md` 与 `profiler/analyze_trace.py`；本文件是 **live 臂**的实测增量页，
> **不覆盖** fixture 页。env：offset 52，`env_id=594cc592`（`env_manifest_live.json`）。

## 一、必需 mark → 产品源（实测行号，2026-11-15）

| # | mark | 产品源（只读插桩） | live 实测 |
|---|---|---|---|
| 1 | `frame_emit` | **主进程终端帧日志**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:5583` `logger.info('F20 terminal frame emitted', { childSessionId, ..., atMs })`；键=`childSessionId`，时间=`atMs`(epoch ms)。**不是** `__f02m` mark，须从 dev 日志外接合并。`dev52_stdout.log` 中 `F20 terminal frame emitted` 出现 **0** 次（实例 idle，无终止事件）；注意**不能**用字面 `frame_emit` 当 needle（会假阴性） | ❌ 未出现（无终止事件；源本身存在） |
| 2 | `stream` | `pages/agents/components/AgentSessionMessages.tsx:390` `f02Mark('stream', raw.childSessionId)` | 未出现（无终止事件） |
| 3 | `store_pre` | `pages/agents/hooks/useClusterTerminalFacts.ts:174`（另 `clusterTerminalFactsStore.ts:286`） | 未出现 |
| 4 | `store_post` | `useClusterTerminalFacts.ts:185`（另 `clusterTerminalFactsStore.ts:293`） | 未出现 |
| 5 | `render_start` | `pages/agents/components/ClusterTreeTrigger.tsx:1150` `f02Mark('render_start', r11TermId)` | 未出现 |
| 6 | `render_end` | `ClusterTreeTrigger.tsx:1693` | 未出现 |
| 7 | `label_end` | `modules/模块12_集群树可视化/src/view/LabelLayer.tsx:939` `r12Mark('label_end')` | 未出现 |
| 8 | `label_layout` | `LabelLayer.tsx:817` `r12Mark('label_layout')` | 未出现 |
| 9 | `iso` | 别名 = `ClusterTreeIso.tsx:610` `r12Mark('iso_end')`（采集器把 `iso_end` 归一为 `iso`） | 未出现 |
| 10 | `commit` | `ClusterTreeTrigger.tsx:1607` `f02Mark('commit', tid)` | 未出现 |
| 11 | `paint` | `ClusterTreeTrigger.tsx:1611` `requestAnimationFrame(() => f02Mark('paint', tid))` | 未出现 |

**mark 写入语义（器械关键事实）**：`f02Probe.ts:32-42` 与 `r12Marks.ts:11-27` 均写
`__f02m[stage][id] = performance.timeOrigin + performance.now()`，且 **`slot[id] == null` 才写 = first-only**。
`r12Mark` 的 id 固定取 `__f02TermId`；`f02SetTerm(id)` 在终止处理链设置（`useClusterTerminalFacts.ts:140`
/ `clusterTerminalFactsStore.ts:248` / `subagentTerminal.ts:276`）。开关 = `__eureka_f02_instrument === true`
（`f02Probe.ts:17-28` / `r12Marks.ts:18`），产品默认 OFF。

## 二、段归属（固定，沿用 analyze_trace.py）

| 段 | 边界 | 字段 |
|---|---|---|
| subtree render | `render_end → label_end` | `render_ms` |
| label solve | `label_end → label_layout` | `label_ms` |
| iso/canvas | `label_layout → iso` | `iso_ms` |
| layout effects | `iso → commit` | `layout_ms` |
| browser paint | `commit → paint` | `paint_ms`（单列，不并入 React commit） |

`commit_ms = label_ms + iso_ms + layout_ms`（复合量，不可与分项相加）。
段和校验：`sum = render+label+iso+layout == commit − render_end`，`abs_err ≤ 1.0ms`。

## 三、live 实测 mark 清单（本次唯一一次 live 采集）

采集：CDP 9385 → `Page.addScriptToEvaluateOnNewDocument` 置 `__eureka_f02_instrument=true`
→ `Page.reload` 到 `#/agents` → settle（7.47s，`timeOrigin` 已变、`readyState=complete`、锚点 trigger=1/panel=2）
→ 静置 426.7ms。

| 维度 | 实测值 |
|---|---|
| `timeOrigin` 前 → 后 | `1794739599566.8` → `1794739723279.2`（**已变 = reload 成立**） |
| 开关 | `__eureka_f02_instrument === true`（reload 后仍为 true） |
| `__f02TermId` | `null`（无终止目标） |
| `__f02m` 实到 stage | **0 个**（`mark_counts = {}`） |
| 必需 11 mark 实到 | **0 / 11** |
| 静置窗口新增 mark | **0**（`window_delta_marks = []`） |
| `commit_count` | **0**（noop 控制，真实无提交） |
| 差分判据红先证 | 注入假 `commit` mark → 判据报 `commit_delta=1`（RED）；删除 → `0`（GREEN） |

**结论**：live 窗口内没有任何产品 mark 发射——因为**没有真实终止事件驱动**（`__f02TermId=null`、
`stream/store_*/render_*` 全部不触发）。故 **live 段分解 trace 未取得**；noop 是**空控制**：
只证明「该窗口无状态变化」且判据经红先证可红可绿，**不证明** `f02Mark/r12Mark` 的产品接线
（sentinel / 假 commit 均为器械自检，绕过了产品插桩门）。

## 四、拼接方式（多片 trace 的拼接口径）

当前 `noop.trace.json` 单文件 2.0KB，无需分段；单文件硬门 = 50MB（超限 `BLOCKED(trace_too_large)`）。
若未来单事件 trace 超限需拼接：

1. **同源**：各片 `target_id` 相同且 `clock.timeOrigin` 相同；否则拒拼 → `UNDECIDABLE(trace_indistinguishable)`。
2. **单调衔接**：前片末 mark 时间 ≤ 后片首 mark 时间；逆序拒拼。
3. **mark 归并**：按 stage→id 归并；同 stage+id 因 first-only 只保留最早一条（重渲染不覆盖）。
4. **frame_emit 外接**：`frame_emit` 不是 `__f02m` mark，须从主进程日志 `F20 terminal frame emitted`
   （`EurekaAgentService.ts:5583`，字段 `atMs`，键 `childSessionId`）按 target 归键后**外接合并**；
   无该行（无终止事件）→ 该 trace 缺 `frame_emit`，按 spec 判 `UNDECIDABLE(trace_indistinguishable)`，不得硬凑。
   注意 needle 必须是 `F20 terminal frame emitted`，**不是**字面 `frame_emit`。

## 五、commit_count 口径（first-only 警示）

`__f02m` 的 `commit[stage][id]` 是 **first-only**：同一目标的多轮 commit 只留第一次。
因此 **`commit_count` 不能由 mark 条目数伪造成事件数**。本叶口径：

- `noop`：真实无提交 → `commit_count = 0`（合法）。
- `terminal` / `state_only`（若未来采到）：mark 仅能给出「该 id 至少 commit 过一次」，
  **应写 `null + reason("marks_first_only_not_countable")`**，除非另有独立 commit 事件源
  （如 `__f02seq` 且 `EUREKA_F02R9B_SEQ='on'`，上限 32 条）。
