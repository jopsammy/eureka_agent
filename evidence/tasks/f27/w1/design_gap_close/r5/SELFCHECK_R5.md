# f27 · W1-INFRA · r5 · SELFCHECK（器械自检）

> 日期：2026-11-03 · 器械 = module12 vitest(jsdom) / node.exe via Python subprocess。
> 纪律：AGENTS §4.13「观测动作发生性断言」+ 红先证；0 命中不得直接判产品红/绿。

## 一、RED 侧（改前，`r5/RED_run.log`）

| 观测 | 命中 | 说明 |
|---|---|---|
| `[data-r9-ghost]`（初始 ghost） | **1** | 器械能观测 ghost（非空） |
| `[data-r9-ghost]`（start 消费后） | **0** | 观测到 ghost 真被撤下 |
| `[data-r9-swap-ghost]`（同刻） | **0** | 空窗确实存在（目标缺失） |
| `[data-cluster-panel-root]` | **≥1** | 相位判据的观测面可达 |

异常：`AssertionError: expected +0 to be 1`（RED-1）/
`expected 'preparing' to be 'working'`（RED-3）→ 观测动作发生，结论有效。

真实数据回放（`r5/replay_live_hole.py` / `replay_live_hole.log`）：
`hole_frames=97 / hole_span=[719,815] / gap_ms=1242.2` →
`AssertionError: hole_frames=97 (expected 0)`。

## 二、GREEN 侧（改后，`r5/GREEN_run.log`）

```text
[R5-SELFCHECK] T1-ghost-visible {"ghost":1,"swapGhost":0}
[R5-SELFCHECK] T1-ghost-consumed-real-absent {"ghost":0,"swapGhost":1}
[R5-SELFCHECK] T1-real-visible {"ghost":0,"swapGhost":0}
[R5-SELFCHECK] T1-real-attrs {"ghost":0,"swapGhost":0,"mode":"same-frame","frame":"2","ghostFrame":"1","gapFrames":"1","gapMs":"16.67","child":"session_child_1"}
[R5-SELFCHECK] CF-swap-disabled {"ghost":0,"swapGhost":0}
```

器械自检项：

| 项 | 值 | 判定 |
|---|---|---|
| ghost 命中（初始） | 1 | 观测动作发生 |
| swap hold 命中（ghost 撤下后） | **1** | 空窗被兜住 |
| `data-r9-ghost` 在 hold 期 | **0** | hold 不冒充 pending intent |
| 真实节点命中 | 1（`data-cluster-node="session_child_1"`） | 上屏观测发生 |
| swap 帧号 | ghost 1 → real 2 | 相邻 commit |
| `gapFrames` | **1** | ≤1 |
| `gapMs` | **16.67** | ≤16.7 |
| swap child | `session_child_1` | 与真实节点一致 |
| 反事实（hold 关闭） | swapGhost 0 → 断言抛 `AssertionError` | 判据非恒真 |

## 三、相位侧

| 渲染 | `data-r9-root-phase` | `data-r9-root-phase-evidence` | 判定 |
|---|---|---|---|
| `preparing` + 无证据 | preparing | — | 保持（反事实成立） |
| `preparing` + 真实节点 | **working** | 含 `realNode` | 证据提升 |
| `preparing` + `tools=2` | **working** | 含 `toolBlock` | 工具块证据 |
| `idle` + 证据 | idle | 含证据 | 不得提升（反事实） |
| `preparing` + 历史终态子节点 | preparing | 不含 realNode | 历史不钉住 |

## 四、回归

- module12 `vitest run`：**18 files / 233 tests passed**（`r5/module12_vitest.log`）。
- `tsc --noEmit`：**exit=0**（`r5/tsc_module12.log`）。

## 五、live

- **未执行**：起 dev 前复测 `FreePhysicalMemory=6902MB < 8500MB`（AGENTS §4.16）。
  按任务指令跳过 live；未占端口、未起进程、未触碰共享核 4096 / 桥 8770。
