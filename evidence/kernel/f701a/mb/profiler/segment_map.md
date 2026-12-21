# MB-2 · Profiler 段归属与 mark 映射（segment_map.md）

> 口径来源：`F701-a-MB/spec.md §3.1b`（Profiler）。本文件是**段归属的唯一定义页**；`analyze_trace.py` 与 `profiler_*.json` 均以此为准。

## 一、必需 mark（缺一 → 该 trace 不可用于段分解）

| # | mark | 产品源（只读锚点） | 说明 |
|---|---|---|---|
| 1 | `frame_emit` | dev 主进程 stdout 日志（`frame_emit` 行，epoch ms） | 事件帧发出（主进程侧） |
| 2 | `stream` | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx:390` `f02Mark('stream')` | renderer 收到终态帧 |
| 3 | `store_pre` | `src/renderer/src/services/subagent/clusterTerminalFactsStore.ts:286`（另 `hooks/useClusterTerminalFacts.ts:174`） | setFacts 前 |
| 4 | `store_post` | `clusterTerminalFactsStore.ts:293`（另 `hooks/useClusterTerminalFacts.ts:185`） | setFacts 后 |
| 5 | `render_start` | `pages/agents/components/ClusterTreeTrigger.tsx:1150` | 子树 render 开始 |
| 6 | `render_end` | `ClusterTreeTrigger.tsx:1693` | 子树 render 结束 |
| 7 | `label_end` | `modules/模块12_集群树可视化/src/view/LabelLayer.tsx:932` `r12Mark('label_end')` | label 渲染完成（子树 render 边界） |
| 8 | `label_layout` | `LabelLayer.tsx:810` `r12Mark('label_layout')` | label solve 完成 |
| 9 | `iso` | `modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx:596` `r12Mark('iso_end')` | **别名**：采集器把 `iso_end` 归一为 `iso` |
| 10 | `commit` | `ClusterTreeTrigger.tsx:1607` `f02Mark('commit')` | React 提交后 layout effect |
| 11 | `paint` | `ClusterTreeTrigger.tsx:1611` `requestAnimationFrame(() => f02Mark('paint'))` | 下一帧（浏览器 paint） |

> 插桩均为**产品既有只读插桩**（`window.__f02m`，默认 OFF，`__eureka_f02_instrument===true` 才写）；MB-2 不改产品，只在采集时打开该只读开关。

## 二、段归属（固定）

| 段 | 边界 | 字段 | 归属 |
|---|---|---|---|
| subtree render | `render_end → label_end` | `render_ms` | React render（子树） |
| label solve | `label_end → label_layout` | `label_ms` | label 求解 |
| iso/canvas | `label_layout → iso` | `iso_ms` | iso / canvas 绘制准备 |
| layout effects | `iso → commit` | `layout_ms` | React commit 阶段（layout effects） |
| browser paint | `commit → paint` | `paint_ms` | **浏览器 paint，单独列，不并入 React commit** |

复合量：`commit_ms = label_ms + iso_ms + layout_ms`（React commit 侧总计，**不可与分项相加**；JSON 中带 `commit_ms_composite_note`）。

## 三、段和校验（`segment_sum_check`）

```text
sum_ms   = render_ms + label_ms + iso_ms + layout_ms
total_ms = commit - render_end            # React commit 侧总计（paint 不计入）
abs_err_ms = |sum_ms - total_ms|          # 必须 <= 1.0ms
```

- `paint_ms` 不进入 `sum_ms`：它发生在 commit 之后、属浏览器合成，混入会与 React commit 重复计量。
- 判据：`abs_err_ms <= 1.0`；超限 → `UNDECIDABLE(segment_sum_exceeds_tolerance)`。
- mark 逆序（非单调）或必需 mark 缺失 → `UNDECIDABLE(trace_indistinguishable)`。

## 四、`commit_count` 与 `noop`

- `commit_count` = trace 中 `commit` mark 的条目数（按 target id 归键），必须与 `commit_events` 一致；不一致 → `UNDECIDABLE(commit_count_mismatch)`。
- `noop` 类：`commit_count` 必须 = 0；非 0 → `UNDECIDABLE(state_tick_leak)`（状态 tick 泄露）。
- `noop` 不做段分解（物理上无 commit），`segments` 全 `null` 并带 `segments.reason`。

## 五、RED 反事实（段可区分性红先证）

`analyze_trace.py --red` 执行：

1. 正常算出五个分项；
2. 人为把 `layout` 与 `paint` 合并：`layout_ms = paint − iso`、`paint_ms = 0`；
3. 再跑同一 `check_distinguishable()`：要求每个分项**等于自身边界差**，且 `paint` 与 `layout` 分离。

合并后 `layout_ms = 8.710 ≠ commit − iso = 1.688` → `AssertionError`（实测见 `redfirst_profiler.json` 的 `red.evidence`）。
GREEN：三事件类 fixture（含 11/11 mark）全部 `check_distinguishable()` 通过、exit 0。

## 六、trace 体积与分段（50MB 门）

- 单文件上限 `50MB`（`TRACE_MAX_BYTES`）；当前实现为**硬门**：超限 → `BLOCKED(trace_too_large)`，不注入后续动作。
- **分段拼接（计划，未实现）**：若未来单事件 trace 超限，按 `commit` 窗口切分；拼接前置 = 同一 `target_id` + `clock.timeOrigin` 相同 + 各片首尾 mark 单调衔接；任一不满足 → `UNDECIDABLE(trace_indistinguishable)`，不得拼接。
- 现状：fixtures 单文件 1.8KB / 1.1KB；live 采集当前 `BLOCKED(no_dev_instance)`，未产生 trace。**分段拼接为已登记未实现项**（见 `report.md` §未闭合项）。

## 七、事件三类与采集

| 事件 | 触发 | 采集断言 |
|---|---|---|
| `terminal` | 提示词注入（textarea 原生 setter + `Input.insertText` + Enter）→ 终止帧 | 11 mark 齐全即可段分解 |
| `state_only` | 单节点状态 tick（一次短注入窗口） | `commit_count` 应为 1；段分解同上 |
| `noop` | 不注入，观测 300ms 静默窗 | `commit_count == 0` |

> live 当前全部 `BLOCKED(no_dev_instance)`（共享核 4096 / 共享桥 8770 DOWN，仅人类 Cherry 23333 pid 27940；无 dev 实例，未领 offset）。
