# P5 复跑（A_main 修复后）：B_render 收口判定（dev-77，2026-11-22）

> 角色：P5 复跑 lead。纪律：G0（lelouch）→ popper-sword / popper-sword-coding → mdlt-machinery；
> F40 唯一入口；`--mdlt-gate hard`；四值；真实指针；不改 kernel/bridge/public/current-note。
> 证据根：`test_reports/f701a/p5_20261121_afterfix/`（`samples.jsonl` 唯一追加流；`runs/a1..a11`；`finalize/`）。

## 0. 一句话结论

- **P5 KPI 仍 FAIL**：n=21 valid，`D_total` p50 **536.8ms** / p95 **1426.4ms**（阈值 300；p50/p95 均未达）。
- **A_main 修复生效**：p50 **91.4ms**、p90 175.2、19/21 <300（仅 2 个 938/1018 离群 = guardian/kernel churn）——不再是 p95 主因。
- **B_render 成为唯一主项**：p50 **437ms**、p95 640.6、max 754（仅 7/21 <300）。分布双峰：`t_ui−event` ≈55ms（7 例）vs ≈160–532ms（14 例）。
- 已按任务 4 实施一个最小优化（帧路径默认 `after-facts`，事件先 flush、块 inline）：5 样本探针 B 由 p50 437/max 754 → **p50 333.3 / max 366**（尾部显著收敛），但仍 >300 ⇒ **D 仍 FAIL**。
- 本轮**不满足重跑 R17 条件**；且窗口内 kernel guardian 反复重启（412→8780→24064）、CDP 瞬时不可达、1 次 30s stall，进一步 n≥21 复测不稳定。

## 1. 前置核对（只读）

| 项 | 值 |
|---|---|
| kernel | `/api/health` 200；窗口内 pid **412 → 8780 → 24064**（守护重启 3 次；ready=true） |
| bridge | pid **29824**，`kernelChannel=up`，`kernelBaseUrl=127.0.0.1:23349`，terminalPumpSubscribers=1 |
| A_main 修复在位 | `u0_http_bridge.py` mtime 2026-11-22 00:00:37；bridge 启动 00:02:56（**晚于**文件）⇒ 运行新码；`u0_kernel_adapter.py` 有 SSE 活性时间戳（任意行含 `: hb`） |
| renderer 新码 | vite 服务端确认：`__eureka_terminal_block_mode` / `__eureka_terminal_frame_block_mode` / `measureLabelFollowError` 均在 |
| CDP / vite | 9410 / 5250（Chrome 146） |
| recipe | `r17add_dtotal_child_stop_n21` v1.0.0；manifest 存在；`--mdlt-gate hard` |
| avail | 7.7–11GB（≥6144） |

## 2. 逐批（严格串行，F40，每批 ≤110s）

| 批 | 实际样本 | valid | 备注 |
|---|---|---|---|
| a1 | 3 | 2 | 1 例 flow_missing（modal 未开） |
| a2 | 3 | 2 | 1 例 node_click 失败 |
| a3 | 3 | 2 | 1 例 flow_missing |
| a4 | 3 | 3 | — |
| a5 | 3 | 2 | — |
| a6 | 3 | 3 | A_main 离群 1018 |
| a7 | 3 | 2 | — |
| a8 | 3 | 0 | 全 flow_missing（该树 target 非 busy） |
| a9 | 3 | 3 | — |
| a10 | 3 | 2 | — |
| a11 | — | 0 | STALL（30s 无进展；未计） |
| **合计** | 30 | **21** | `valid_n=21` 达标（KPI 分母） |

## 3. 终局（F40 hard finalize）

`test_reports/f701a/p5_20261121_afterfix/finalize/p5-final/case_result.json`：
```
verdict = FAIL
reason  = threshold_exceeded(p50=536.8, p95=1426.4, threshold=300ms)
valid_n = 21；invalid_n = 6；denominator_n = 27；root-stop excluded = 0
D_total : min=304.7 p50=536.8 p95=1426.4 max=1578.9  (<300 = 0)
A_main  : min=53.2  p50=91.4  p95=938.3  max=1018.4  (<300 = 19/21)
B_render: min=217.1 p50=437.0 p95=640.6  max=754.0   (<300 = 7/21)
identity 21/21 ok；t_main_source = eureka:cluster-terminal.endedAt
```

## 4. 分解（无仪器，用样本内 `flip.notify_cluster`）

`delivery = event − t_main` ≈ **164–332ms**（中位 ~190）；`render = t_ui − event` 双峰 **≈53–57ms（7 例）vs 162–532ms（14 例）**。
- 快峰：帧路径/聊天提交先落，facts 提交只做 panel 增量（B≈217–247）。
- 慢峰：facts 落在块渲染同一提交（B≈354–754）。
⇒ **70% 样本命中慢峰**，是 p50/p95 的直接来源（race：事件 MessageChannel 与 React Scheduler MessageChannel 谁先谁后）。

## 5. 已实施的最小优化 + 复测

- 变更：`subagentTerminal.readTerminalFrameBlockMode()` 默认 `'inline'` → **`'after-facts'`**（事件先同步 flush、块仍 inline；独立开关 `__eureka_terminal_frame_block_mode` 可回滚）。
- 单测：`subagentTerminal.{test,f2batch.r15,serialization,flushSync}` **34/34 passed**（deferred 显式 / inline 对照臂保留）。
- 复测（无仪器 5 样本，`probe_afterfacts_default/run2`，同一栈）：
```
A_main  n=5 min=71.7 p50=81.9 max=141.4  (<300 = 5)
B_render n=5 min=316.1 p50=333.2 max=366.0 (<300 = 0)
D_total n=5 min=398.0 p50=442.6 max=498.6  (<300 = 0)
```
⇒ B 尾部 754→366（显著收敛），但中位仍 333 >300 ⇒ **D 仍 FAIL**（该 5 样本仅探路，不构成 KPI）。

## 6. 分层 FAIL 归因

| 层 | 状态 | 证据 |
|---|---|---|
| A_main（main/kernel/bridge） | **已修好**（p50 91；19/21 <300） | `kernel_timing.a_main_kernel_ms` ≈19；2 个离群 coincident with kernel churn（412→8780） |
| delivery（main endedAt → renderer event） | ~190ms | 帧路径提交（聊天块 + registry）阻塞事件宏任务 |
| B_render 慢峰（facts 提交与块渲染合并） | 160–532ms | 14/21；`after-facts` 后收敛为 ~330 |
| 环境 | 不稳定 | kernel pid 3 次重启、CDP 瞬时不可达（2 次 `cdp_unreachable`）、1 次 30s stall |

## 7. 下一个最小优化候选（未实施，需稳定窗口）

**确定性「block-first + flushSync」**：帧路径先以 `flushSync` 提交块渲染（聊天），再派发 facts 事件（或直接按 `after-facts` 但强制 flushSync 块），消除「55 vs 160–532」race，目标 B ≈ 190（帧提交）+ 55（facts 增量）≈ **245**，D p50 ≈ 82+245 = **327**（仍略超 300）。
配套更深项：facts 提交只更新目标节点（避免整 panel/label/canvas 重渲染）。二者都需在 kernel/bridge 稳定窗口下重新 A/B + n≥21。

## 8. 是否满足可重跑 R17

**不满足。** P5 条件 = `valid_n≥21 且 p50<300 且 p95<300`；本轮 `p50=536.8 / p95=1426.4` ⇒ FAIL，R17 重跑门不放行。

## 9. 代码/测试 hash（本轮改动）

```
82F0929B4AB23F315E7B6AC03B2BF558F87E5512EFC9C4A9EF650E40E99F1A4A  cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts
45D6D7954A19E41F0BD3E8A5ECB85992EF64D456244D3C1AD6F7EA6A2DC40BF8  test_reports/r17_add_r17/_harness/r17add_case_child_stop.py
```
（未改 B_render 其它文件；`useClusterTreeActions.ts` / `LabelLayer.tsx` / `ClusterTreeCanvas.tsx` 保持上轮 hash。）

## 10. 台账

- 本 lead：当前不可判定（发起方可见）。
- 复跑/取证均在 F40 适配器内执行；未直跑探针作证据。
