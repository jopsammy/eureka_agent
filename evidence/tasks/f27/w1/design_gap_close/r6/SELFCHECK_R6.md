# f27 · W1-INFRA · r6 · SELFCHECK（器械自检）

> 纪律：AGENTS §4.13「观测动作发生性断言」+ 红先证；0 命中不得直接判产品红/绿。

## 一、组件观测（`GREEN_run.log`）

| 观测 | 命中 | 说明 |
|---|---|---|
| `[data-r9-ghost="1"]`（初始 ghost） | 1 | 器械能观测 ghost |
| `[data-r9-ghost="1"]`（替换 commit） | **1** | overlap 帧 ghost 仍可见 |
| `[data-cluster-node="session_child_1"]`（替换 commit） | 1 | 真实节点命中 |
| `data-r9-swap-mode`（替换 commit） | `same-frame` | 同帧标记 |
| `data-r9-swap-gap-frames` / `gap-ms` | `0` / `0` | 真实渲染路径（同 DOM 快照） |
| `[data-r9-swap-ghost]`（全程） | **0** | 第三态锚已移除 |
| `[data-r9-ghost="1"]`（下一帧） | **0** | 替换帧后撤下 |
| `data-r9-swap-mode`（下一帧） | absent | 只在该 commit 输出 |
| hold 期 ghost | 1 | 真实节点未上屏时不空窗 |
| cancel / timeout 后 ghost | 0 | 不延长可见期 |
| 反事实（carry disabled） | 0 | 判据非恒真 |

## 二、帧序列（自检口径）

```text
ghost=1 (pre)  →  ghost=1 + real=1 + mode=same-frame + gap=0  (replacement commit)
               →  ghost=0 + real=1 + mode=absent             (next commit)
```

- 无 `(ghost=0, real=0)` 帧；无第三态锚；`data-r9-pending-intents` = 渲染 ghost 数。

## 三、回放自检（`replay_after_fix.log`）

- 数据源：`test_reports/f27/w1/live/s2c15_frames_frames.json`（861 帧；上一轮真实 live）。
- 旧规则：`hole_frames=97`（判据有区分力）。
- 新规则：`hole_frames=0` / `overlap_frame=816` / `gap_frames=0` / `gap_ms=0`。
- 注：这是**旧帧时间线在新渲染规则下的回放**，不是新一轮 live。

## 四、live

- **未执行**：起 dev 前复测 `avail=9571MB`，但存在其它活跃 dev `dev-22`
  （`electron-vite dev` node pid 35244 / user-data-dir `test_reports/instances/dev-22`）；
  任务硬门「无其它活跃 dev」不成立。未占端口、未触碰共享核 4096（owner 36228）/ 桥 8770（owner 39560）。
