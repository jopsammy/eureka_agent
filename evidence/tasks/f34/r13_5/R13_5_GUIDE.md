# R13.5 执行指引：B_render 因果分解 + F701 接线 + 核队列/帧突发检验

> **读者**：隔壁主执行线程。
> **性质**：**一次过的诊断实验（causal attribution campaign）**，不是性能验收，不是 N++ 第二轮，不是 7 tier 大矩阵。
> **目标**：在一次 campaign 内尽可能多地获得**足以决策 R14** 的因果信息：B_render 的 170ms 未归属段是什么、D_commit/D_DOM 由谁构成、F701 是否真正接线、H8（旧核排队/帧突发）是否成立、慢模式是产品还是测量。
> **方法底座**：波普尔之剑六步——定标尺 → 布探针 → 假设先行 → 结构性触发 → 先红/红归因锚 → 收口；探测模式只产异常候选，不直接产结论。

---

## 0. 先读什么

| 文档 | 用途 |
|---|---|
| `test_reports/f34/r13/F02_TERMINATION_REPORT_ROUND13.html` | R13 原始结果、ON/OFF、快慢模式、A_main、fallback |
| `test_reports/f34/r13/R13_SUMMARY.json` | R13 七项指标、fast/slow、A/B 切臂缺陷 |
| `.trae/documents/20261113_模块0_F02第十三轮N++工程落地与R13.md` | R13 变更、默认 OFF、残余 |
| `test_reports/f34/r12_equiv3/decision/DECISION_NPLUSPLUS_R13.md` | 为何选 N++、R13 目标、A_main 缺口 |
| `.trae/documents/20261110_模块0_F02第十轮renderer主线程减负与配对AB.md` | R10 P1–P4、唯一保留 P4、回滚理由 |
| `.trae/documents/20261112_模块0_F02第十一轮B_render收口与入口窄化.md` | R11 P5 失败、B_render 151/子组件 136.5 |
| `.trae/documents/20261112_模块0_F02第十二轮子组件RenderCommit优化.md` | R12 Cube memo 失败、默认 OFF |
| `test_reports/f34/r12_equiv2/report.md` / `r12_equiv3/report.md` | Phase 2/3 的 O/G/N 与 GPU 数据（背景，不是 R13.5 主对象） |

---

## 1. 已确认事实（不要在 R13.5 重复踩）

1. **R10–R13 生产默认只有 R10-P4（mirror 唤醒）是 ON**；R10-P1/P2/P3、R11-P5、R12-Cube memo、R13-N++ 全部默认 OFF/回滚。R13 不是 R12+N++ 的累积实验。
2. **R12 Cube memo 没有继承**：它是默认 OFF 的失败实验臂；R13 N++ 是另一条路径；不要假设 R13 ON = R12 ON + N++。
3. **R13 仍是旧核**：shared kernel 4096 / bridge 8770 / opencode-dev.db；`HARNESS.md` 明确不改 F701。R13 的 A_main 117.9ms 是旧 F34 主进程，不是 F701 `A_main_kernel`。
4. **R13 ON/OFF 不是干净 A/B**：同实例 OFF→ON 切臂后目标 DOM flip 未观测（`waiting_flip STALL`）；ON 慢样本 9/21 vs OFF 5/22；ON 439.6 / OFF 263.8 不能作 N++ 因果结论。
5. **R13 的“低 300ms”是 OFF 263.8，不是 N++**；N++ ON 439.6 NOT_MET。R12 OFF 451.3 是 9 个小样本；R13 22 个样本，不可直接比。
6. **B_render 现在没有被解释完**：R13 ON `B_render 303.1`，`D_commit 110.5 + D_DOM 22.5 = 133.0`，**约 170.1ms 未归属**；OFF `148.7` 中 `106.6 + 28.7 = 135.3`，约 13.4ms 未归属。p50 相加不是严格可加，但 170ms 的缺口必须按逐样本分解，不能继续用 p50 混过去。
7. **简单 SVG 的绘制不是 150–300ms 的物理上限**。B_render 包含 frame→store、store→commit、commit→DOM；成本可能在 IPC/SSE/队列、React commit/DOM/layout、post-commit 流式竞争、observer 延迟、帧配对/时钟/切臂，而不是 SVG 像素。

---

## 2. R13.5 必须回答的 6 个问题

1. **F701 新核是否真正接线？** session/agent/DB/日志/端口/feature flag 读回是否证明新核在路径上，且旧核不在？
2. **A_main 是否移动？** 旧核 vs F701 新核，在 F34 同一事件语义下；若不动，F701 收益没有转移到 F34。
3. **B_render 的 170ms 未归属段是什么？** 逐样本拆成 frame→store、store→commit、commit→DOM；不能再用 p50 单值。
4. **D_commit 110ms 由谁构成？** React render/reconcile/commit、DOM mutation、layout effects、styled-components、dev build/Profiler，还是主线程等待？
5. **D_DOM 慢簇 200–300ms 是什么？** post-commit 流式竞争、二次 commit、observer 延迟、paint/GC，还是帧配对/切臂/时钟？
6. **H8（旧核排队/轮询/帧突发）是否成立？** 直接形态 vs 间接形态；核队列/帧突发/SSE 周期是否与 A_main/B_render/D_DOM 周期相关；新核是否让周期消失？

**R13.5 的合格产物不是“通过/未通过”，而是一张“段 → 归属 → 证据 → 置信 → R14 动作”的因果账本。** 若仍有 >30ms 未归属，R13.5 = `UNDECIDABLE`，不得进 R14 优化。

---

## 3. 度量边界与 H8 的正确形态

### 3.1 边界

```text
A_main  = t_frame_emit − t_decide
B_render = t_ui − t_frame_emit
frame_to_store = t_store_post − t_frame_emit
D_commit = t_commit − t_store_post
D_DOM    = t_ui − t_commit
B_render = frame_to_store + D_commit + D_DOM
D_total  = A_main + B_render
```

- 旧核排队/单线程轮询/stop 调度，**直接**应落在 `A_main`。
- `B_render` 从 frame emit 之后开始；若 `t_frame_emit` 准确，核排队不应直接进入 B_render。

### 3.2 H8 两种形态

| 形态 | 内容 | 先验 | 判定 |
|---|---|---|---|
| **H8-direct** | 旧核排队直接导致 B_render 周期 | 与度量边界冲突，低 | A_main 周期与核 poll 对齐；B_render 的 frame→store 不随核变化 |
| **H8-indirect** | 核排队 → 帧突发/SSE 批量/主线程竞争/帧配对 → B_render 周期 | 合理，需测 | 170ms 落在 frame→store，且与核 poll/帧突发/SSE 批量对齐；新核后消失或减弱 |
| **H8-false** | 核队列与 B_render 无关 | 可能 | 新核只改 A_main；B_render/D_DOM 周期仍在 renderer/流式/observer/测量 |

**不要默认 H8 成立。** 先看 170ms 落在哪一段；若落在 `store→commit`/`commit→DOM`，旧核直接排队解释不了，优先 H2/H3/H9/H4。

---

## 4. 假设登记（H1–H10）

| ID | 假设 | 主要预测 | 结构性触发/对照 | 若成立，R14 方向 |
|---|---|---|---|---|
| **H1** | frame→store / IPC / SSE / 队列 | 170ms 落在 frame_to_store；CPU 空闲/等待；frame/stream 时间戳有 gap | frame-only 对照；frame/stream 时间戳；trace 空闲段 | 修 frame/SSE/store 路径 |
| **H2** | React commit / DOM / layout | D_commit 110ms 主要由 commit/layout；mutation/长任务高 | 静态微基准；feature-off（labels/rails/动画/usage/actions）；React Profiler | 修 commit/layout/减少 DOM 或换渲染底座 |
| **H3** | post-commit 流式/二次 commit/observer | D_DOM 慢簇 200–300；commit 后有长任务/流式事件；observer 回调晚 | quiescent 对照；停止流式；trace commit 后；observer 时间 | 终态串行化/隔离 observer/流式 |
| **H4** | 测量/帧配对/时钟/A-B 切臂 | frame_emit 旧帧/配错；clock skew；慢样本跟顺序/臂走 | frame/turn id 对账；clock skew；随机顺序、独立实例、无切臂 | 先修器械，重跑 R13.5 |
| **H5** | N++ 实现副作用 | ON 在 commit 后增加 label/camera/observer/第二次 commit | ON/OFF 同一样本、无切臂；代码 diff；trace | 修 N++ 或禁用 |
| **H6** | dev profiling build / Profiler / styled-components | 生产 build 明显低于 dev/Profiler | dev vs production A/B；关 Profiler | 生产 build 重测，不作产品结论 |
| **H7** | 旧核/新核接线 | A_main 117.9 是旧核；F701 未进路径 | 新核 A/B；session/agent/DB/日志核验 | 修接线/验收；不优化 renderer |
| **H8** | 旧核队列/轮询/帧突发耦合 | 见 §3.2 | 核队列/poll/帧突发/SSE 周期；新核 A/B | 核→renderer 调度/批量/优先级 |
| **H9** | renderer event loop / rAF / GC / paint 周期 | D_DOM 与 rAF/16.7ms/GC/paint 对齐；与核无关 | trace/periodogram；quiescent；新核 | renderer 调度/observer/paint |
| **H10** | labels/rails/camera/全树 commit | D_commit 随 feature-off 下降；DOM/labels/rails 计数高 | feature-off；React Profiler；DOM 计数 | 减 DOM/增量/渲染底座 |

每个假设必须有**可证伪断言**；探测阶段只登记异常候选，结论必须走红归因锚 + 先红后绿。

---

## 5. R13.5 臂设计（一次 campaign，分阶段停止）

> 所有 live 臂必须走真实 Cherry/Electron dev 路径；静态微基准可用 headless Chromium。所有臂同 fixture/同树/同 viewport/DPR/同模型；随机顺序；独立实例/不复用同实例切臂；串行；记录环境。

### 阶段 0：接线硬门（不过门不跑性能）

- **A0-wiring**：F701 新核接入 F34/cherry 路径；核验：
  - session/agent/kernel id 来自 F701，不是旧 opencode；
  - 端口/DB/日志/feature flag 读回；
  - 旧核进程/连接不在路径；
  - `A_main_kernel` 与 F34 `A_main` 同时记录，事件语义不混。
- 若接线不成立：**停止**，R13.5 = `WIRING_FAIL`；不要跑后续臂。

### 阶段 1：地板与对照（先建参照）

| 臂 | 内容 | 目的 |
|---|---|---|
| **A0-static** | 同一 SVG 树，一个节点状态变化，无核、无流式、无 observer 竞争 | 测 React commit/DOM 地板；回答“简单 SVG 是否真的慢” |
| **A1-frame-only** | 只发终态帧，无流式 token、无悬浮/动画 | 测 frame→store 地板；H1 |
| **A2-quiescent** | live 会话但停止流式/其他更新 | 测 D_DOM 慢簇是否 post-commit 竞争；H3/H9 |

### 阶段 2：旧核 vs 新核（主 A/B）

| 臂 | 内容 | 目的 |
|---|---|---|
| **B-old** | 旧核 live，N++ OFF | 基线 |
| **B-new** | F701 新核 live，N++ OFF | A_main 转移；H7/H8 |
| **B-new-nplus** | 新核 + N++ ON（仅当 B-new 的 A_main 先成立；否则跳过） | H5；N++ 是否真有副作用 |

### 阶段 3：feature-off / build 对照（解释 D_commit）

- 逐项关闭：labels、rails、动画/背景、usage/activity、actions/hover、camera fit；分别测 D_commit/D_DOM。
- dev profiling vs production build（至少静态 + 一个 live 子集）；H6。
- 每次关闭一项，记录 DOM/labels/rails/mutation/Profiler commit。

### 阶段 4：周期/顺序/配对审计

- 随机顺序；独立实例；frame/turn id；clock skew；observer 安装时间；A/B 切臂自检。
- 对 D_total/D_DOM/A_main/frame_to_store 做自相关/周期图；与核 poll、SSE flush、rAF、GC、observer 对齐。
- 任何慢样本必须有 trace/CPU profile 路径；不能只有 p50。

**样本**：每个 live 臂 n≥21；静态微基准 n≥100（便宜）；方差大时 3 repeats；每样本 fresh mount；串行；不并发。

---

## 6. 探针与指标（每样本必须落盘）

### 6.1 主链时间戳

```text
t_decide
t_kernel            (旧核/新核 stop 完成)
t_frame_emit        (主进程 frame 日志 + child/turn id)
t_frame_recv/stream
t_store_pre/post
t_render_start/end
t_commit            (首个 layout effect)
t_layout_end
t_dom_flip          (MutationObserver)
t_paint             (rAF 后)
```

### 6.2 核心侧（H8 必需）

- 核队列深度、poll 间隔、event loop lag、stop 等待、活跃 session 数、每 session 队列；
- frame 批量大小/间隔、SSE flush 间隔/批量、IPC 队列；
- `t_kernel` 与 `t_frame_emit` 的差、frame 是否晚于 decide、是否多帧/旧帧。

### 6.3 Renderer 侧

- stream→store、store→commit、commit→DOM 的逐段；
- React Profiler commit 次数/actualDuration/组件归属；
- DOM mutation 数、node/labels/rails/polygons 数；
- long task、主线程 busy、GC、layout/paint、observer 安装/回调延迟；
- feature flags 读回、N++ 开关读回。

### 6.4 测量边界

- frame/turn id 配对；`t_frame_emit ∈ [t_decide, t_ui]`；无旧帧/多帧；
- main vs renderer clock skew（每样本记录；超阈值 = `UNDECIDABLE`）；
- A/B 顺序、instance、arm、observer 安装时间；
- trace path（慢样本必须有）。

### 6.5 证据格式

`raw.jsonl` 每行至少：

```json
{
  "sample_id": "...", "arm": "...", "instance": "...", "order": 0,
  "t_decide": 0, "t_kernel": 0, "t_frame_emit": 0, "t_stream": 0,
  "t_store_pre": 0, "t_store_post": 0, "t_render_start": 0,
  "t_render_end": 0, "t_commit": 0, "t_layout_end": 0,
  "t_dom_flip": 0, "t_paint": 0,
  "frame_id": "...", "child_id": "...", "turn_id": "...",
  "core_queue_depth": 0, "core_poll_ms": 0, "core_loop_lag_ms": 0,
  "frame_burst": 0, "sse_flush_ms": 0,
  "dom_mutations": 0, "labels": 0, "rails": 0, "react_commits": 0,
  "long_tasks_ms": [], "observer_delay_ms": 0,
  "trace_path": "...", "clock_skew_ms": 0,
  "features": {"labels": true, "rails": true, "nplus": false},
  "notes": ""
}
```

**禁止只落 p50/汇总；禁止把缺失标成 0；禁止把 ESTIMATE 写成 MEASURED。**

---

## 7. 预注册与红先证

### 7.1 预注册（跑前写死）

- 慢模式定义：**不再用事后 200ms**。用 A0-static + A2-quiescent 的 p99/分布标定；或写明“D_DOM 超过 quiescent p99 + 30ms”才叫慢样本；阈值/依据写入 contract。
- 主判据：逐样本段分解 + p50/p95/分布；不是只用 D_total p50。
- 假设优先级：H4（测量）是前置门；H1/H8（frame→store/核）与 H2/H10（commit）与 H3/H9（post-commit）分开。
- 样本量/顺序/实例/环境预注册；不因结果改判据。

### 7.2 红先证（每假设）

| 假设 | 红侧（应先失败） | 绿侧（修复/对照后） |
|---|---|---|
| H1 | frame-only 对照仍有 170ms 缺口 | frame-only 缺口消失或大幅缩小 |
| H2 | feature-off 后 D_commit 不降 | 某项 feature-off 显著降 D_commit |
| H3 | quiescent 后 D_DOM 慢簇仍在 | quiescent 后慢簇消失 |
| H4 | frame id/clock/A-B 审计失败 | 审计通过且慢簇不随顺序/臂 |
| H5 | ON/OFF 同一样本无切臂，ON 仍有额外长任务 | ON/OFF 无差异 |
| H6 | production build 不明显低于 dev | production 明显低于 dev |
| H7 | 新核 A_main 不动 | 新核 A_main 明显下降 |
| H8 | 核队列/帧突发与 B_render 不相关；新核不改变 | 相关；新核改变 |
| H9 | 与 rAF/GC/paint 不相关 | 相关 |
| H10 | 关 labels/rails/camera 不降 D_commit | 显著下降 |

**红必须归因**：trace/Profiler/file:line/日志行；不能只写“感觉”。红无法归因 → 不得进绿；标 `UNDECIDABLE`。

---

## 8. R14 决策矩阵（R13.5 收口用）

| R13.5 结果 | R14 决策 |
|---|---|
| **H1 成立**（frame→store/SSE/IPC 占 170ms） | R14 修 frame/SSE/store 路径；不优化 renderer commit |
| **H2/H10 成立**（D_commit 由 React commit/DOM/layout 主导） | R14 做 commit/DOM/layout 或渲染底座；不是 memo 微优化 |
| **H3/H9 成立**（D_DOM 慢簇由 post-commit 流式/observer/paint 主导） | R14 做终态串行化/observer 隔离/渲染窗口 |
| **H8-indirect 成立**（核队列/帧突发/SSE 批量耦合 B_render frame→store） | R14 做核→renderer 调度/批量/帧优先级 |
| **H8-direct 成立**（核排队直接进 B_render） | 先修度量边界/帧配对；否则 R14 的 B_render 结论不可信 |
| **H4 成立**（帧配对/时钟/切臂） | 修器械，重跑 R13.5；R14 暂缓 |
| **H5 成立**（N++ 副作用） | 修/禁用 N++；R14 不基于 N++ |
| **H6 成立**（dev build/Profiler） | 用 production build 重测；不作产品结论 |
| **H7 成立**（新核未接线/A_main 不动） | R14 修 F701 接线/验收；不是 renderer |
| **新核 A_main 降、B_render 不变** | 核收益真实但 B_render 是独立层；R14 按 B_render 归属选路径 |
| **新核 A_main 降、B_render 的 frame→store 也降** | H8-indirect 被证实；R14 做核→renderer 流水线 |
| **仍有 >30ms 未归属** | R13.5 = `UNDECIDABLE`；R14 不得基于当前数据优化 |

**R14 不应在 R13.5 未完成因果账本前启动。**

---

## 9. 停止条件 / 不合格条件

R13.5 立即停止或标 `UNDECIDABLE`，如果：

- F701 接线未验证（A0-wiring 失败）；
- frame/turn id 无法配对，或 clock skew 超阈值；
- observer 未建立 / `waiting_flip STALL`；
- 同一实例切臂、顺序/arm 无法分离；
- 170ms 仍未分解 / >30ms 无归属；
- 只有 p50，没有逐样本段/原始 JSONL/trace；
- 没有红先证/红归因锚；
- 资源门失败、avc <6144MB、RSS >1GB、可见窗、未清理；
- 试图在 R13.5 内顺便做优化/改产品代码。

---

## 10. 禁止项（硬）

- 不要跑 7 tier；R13.5 是 single-tier 因果分解。
- 不要用同实例 OFF→ON 切臂（R13 已证明 `waiting_flip STALL`）；用独立实例/随机顺序。
- 不要用事后 200ms 快/慢阈值；先标定/预注册。
- 不要把 R13 OFF 263.8 当基线；它是旧路径 + 样本/慢模式漂移。
- 不要假设 R12 Cube memo 已继承；它默认 OFF，R13 不是 R12+N++。
- 不要把 N++ 默认 ON；N++ 是条件臂，不是主变量。
- 不要把 F701 与 N++ 混在一起；先接线/旧 vs 新核，再决定是否叠 N++。
- 不要把 ESTIMATE 写成 MEASURED；不要把 p50 相加当逐样本分解。
- 不要用“简单 SVG 很快”作为结论；用静态微基准/证据说话。
- 不要自批 N++/F701 结论；R13.5 报告交独立复核。

---

## 11. 交付物

`test_reports/f34/r13_5/`：

| 文件 | 内容 |
|---|---|
| `R13_5_GUIDE.md` | 本文件 |
| `contract.md` | 预注册：假设、阈值、样本量、臂、环境、停止条件 |
| `hypotheses.json` | H1–H10 与红/绿判据 |
| `arms.json` | 臂矩阵、顺序、实例、feature flags |
| `metrics_schema.json` | 每样本字段/单位/缺失语义 |
| `raw/<arm>/<sample>.jsonl` | 逐样本原始时间戳/分段/核队列/feature |
| `traces/**` | 慢样本 Chrome trace/CPU profile |
| `summary.json` | 每臂 p50/p95/分布/样本量 |
| `f40/**` | 唯一入口适配器证据（若适用） |
| `redfirst.json` | 红先证/器械自检 |
| `report.md` / `report.html` | 人类可读报告 |
| `decision.md` | 因果账本 + R14 决策 |
| `task_ledger.md` | task_id/负责人/状态 |

### 报告必须有的表

**因果账本**：

| 段 | 实测 p50/p95 | 归属假设 | 证据（trace/mark/log） | 置信 | R14 动作 |
|---|---:|---|---|---|---|
| frame→store |  | H1/H8/H4 |  |  |  |
| store→commit |  | H2/H6/H10 |  |  |  |
| commit→DOM |  | H3/H9/H4 |  |  |  |
| A_main |  | H7/H8 |  |  |  |

**假设判定表**：H1–H10 逐条 `PASS/FAIL/UNDECIDABLE` + 证据 + 红先证。

**R14 决策表**：按 §8 给出一条主决策 + 备选 + 不做什么。

---

## 12. 一句话

**R13.5 不是“再优化一次”，而是把 B_render 从“一个无法解释的 303.1ms”拆成“frame→store / store→commit / commit→DOM 的因果账本”，同时验证 F701 接线与 H8（核排队/帧突发）是否成立。** 只有这张账本足以决策 R14；否则 R13.5 必须标 `UNDECIDABLE`，不进入下一轮优化。
