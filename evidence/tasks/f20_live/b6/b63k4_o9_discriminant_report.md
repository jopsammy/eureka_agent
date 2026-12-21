# F20 O9 判别实验报告：confirm 段二分（核结算 vs 检测）——供人类决策

> **任务**：把 ④ confirm（核 cancel→C2 终态帧，≈1.2s / 占 t_conv 44.8%）拆成 (a) 核 abort→idle 结算延迟（cherry 侧不可压）与 (b) 轮询 RTT/陈旧检测延迟（可压），判定主导方。
> **纪律**：只读驱动 + 插桩观测；不改产品语义 / 不改桥 / 不重启栈。显式调用 `popper-sword-coding`（观测层先于判定层 / 红先证 / 器械自检 / 对端对抗）。
> **结论（n=6 干净轮）**：**(a) 核结算 ≈ 0.001s（≈0%）**、**(b) 检测 ≈ 1.634s（≈99.96%）** ⇒ **④ 由检测侧（cherry 可压）主导，非核结算锁定**；保守路径（核结算不可压）**被证伪**。

---

## 1. 结论摘要

| 量 | 定义 | 均值 | 范围 | 占比 |
|---|---|---|---|---|
| ④ total | 核首受 abort → C2 帧 | 1.635s | 1.295–1.951 | 100% |
| **(a) 核结算** | 核首受 abort → 会话在核 `/session/status` 真正退出 busy | **0.001s** | −0.006 ~ +0.005 | **≈0.04%** |
| **(b) 检测** | 核 idle → C2 帧 | **1.634s** | 1.289–1.951 | **≈99.96%** |
| ④b-1 编排 | 核首 cancel → coordinator 自身 abort 达核（桥出站） | 0.904s | 0.402–1.482 | 55% |
| ④b-2 confirm 环 | coordinator abort 达核 → 帧（interrupt 应答 + 轮询 + 发帧） | 0.731s | 0.270–1.158 | 45% |

- **主导方 = (b) 检测侧**：(a) 在采样分辨率（中位 ~12–19ms）内即 0——核收到 abort 与会话退出 busy 几乎同时发生（会话条目 busy→**absent** 原子跃迁，无中间 idle 态）。
- **④ 全部为 cherry 侧时延**（可压），但**并非**由 ④b-2 轮询机制主导（confirm 环仅 1~2 拍）；**过半（≈0.90s，④b-1）是编排**：核原生级联先掐断子会话后，coordinator 对该子的 preflight 尾 + 渲染层逐块停链 + 中断请求，才进入 confirm 环。

## 2. 观测层设计（两端均变为可观测）

| 端 | 观测面 | 取法（只读） |
|---|---|---|
| **t_kernel_idle**（a 的终点 / b 的起点） | 直连核 `GET 127.0.0.1:4096/session/status` 高频采样 | 独立线程 + `http.client` 持久连接，~12–19ms 分辨率；记录每拍 `{sid: type}`；**不经桥**，故不受 coordinator 的 120ms coalesce 快照遮蔽 |
| **t_cancel**（④ 起点） | 核 `opencode.log` `message=cancel`（ISO UTC）| 按 `run=5d67fb05`（dev 核）+ `session.id` 过滤；UTC→epoch |
| **t_frame**（④ 终点） | dev stdout `F20 terminal frame emitted`（含 `childKernelSessionId` + `atMs=Date.now()`）| 多行 JSON 块解析；`atMs/1000` = epoch，与 click/核日志同机墙钟对齐 |
| **coordinator 自身 abort 达核** | 桥 bridge.log httpx 出站 `POST :4096/session/<sid>/abort` | 定位 coordinator 会话流中断到达核的时刻（④b-1/④b-2 分界）|
| **桥饱和证据（O4 前提）** | 桥 `/healthz` `bridgeCounters` + bridge.log | 轮前/轮后 `accepted/rejected/queueDepth(±Max)/workerBusy/workerCapacity/listenBacklog` |

**三钟对齐**：核日志（UTC ISO）+ dev stdout（本地 HH:MM:SS.mmm）+ 探针（epoch）同机墙钟，逐点可换；click 墙钟为公共锚。
**观测动作发生性（自检）**：每轮临界子均被直连采样**观测到 busy→非busy 跃迁**（K3）；采样 `n_ok>0` 且中位分辨率 ≤50ms（K4）；每轮 C2 帧锚在窗内（K5）。

## 3. 判别机制（为何 (a)≈0）

- 点击「终止」→ 渲染层 abort 主会话（**桥外直连**）→ 核原生级联在同一批 `message=cancel`（15ms 内 ×4：主 + 3 子）→ 目标子会话在 `/session/status` 中 **busy→absent 原子消失**（t_idle ≈ t_cancel，±采样分辨率）。
- coordinator 的逐子停链在其后到达（preflight → 会话流 `POST /api/session/<sid>/interrupt` → 桥 `_handle_interrupt_session`（`u0_http_bridge.py:1373`，仅 `await interrupt_session` 后即返回，**无 busy 轮询**）→ 核）。此时核侧早已 idle ⇒ 该 abort 为**幂等 no-op**（不产生新的 `message=cancel`），confirm 环首拍即见 idle。
- ⇒ 会话「核结算」几乎瞬时；④ 的时延全部来自 cherry 侧（编排 + 中断往返 + 确认轮询/发帧）。

## 4. 对端对抗 / 反例排除

1. **「表观 RTT 实为核结算」**：排除——直连核采样（绕过桥）显示 t_idle≈t_cancel；若为核结算，应在 cancel 后出现 busy 持续段，实测无。
2. **「absence≠idle 陷阱」**：排除——跃迁为 busy→非busy 且此后持续非busy（K3）；且要求「click 后先观测到 busy 再非busy」，absence-before-busy 不计入。
3. **「轮询 RTT 主导」**：部分成立但**非主导**——confirm 环（④b-2）占 45%，其中含 interrupt 应答 + 桥往返 + 1~2 拍轮询；桥 `rejected=0 / queueDepthMax=1 / workerBusy≤3/24`（6/6 窗）⇒ **无拒连、无队列堆积**（W10-5 已把 worker=24/backlog=128 硬化）。
4. **④ 样本集差异**：本实验 n=6 的 ④ 均值（1.635s）高于既有 n=10 表 A（1.200s）——非口径错误：本场景含主会话一并 abort + 原生级联常早于短路落盘（既有表中 2/10 轮同类负段），逐轮 ④ 绝对值随场景波动；**(a)/(b) 占比结论与绝对值无关**。

## 5. 红先证（两跑制）+ 器械自检：6/6 有效

`f20_o9_redfirst.py`（RED=反事实期望 AssertionError；GREEN=正向断言）：

| 判据 | RED（有效=反事实报错） | GREEN | 有效 |
|---|---|---|---|
| K1 kernel-settle-near-zero | 断言 (a)≥0.5s → 失败（实测 a_mean=0.001） | max\|a\|≤0.05 且 n≥3 | ✅ |
| K2 detection-dominant | 断言 b 占比≤0.5 → 失败（实测 0.9996） | b 占比≥0.9 | ✅ |
| K3 idle-transition-observed | 断言全部未观测跃迁 → 失败 | 全部 was_busy=True | ✅ |
| K4 poller-resolution | 断言分辨率=0 → 失败 | n_ok>0 且 dt_med≤50ms | ✅ |
| K5 frame-anchor-in-window | 断言帧越窗 → 失败 | 帧 ∈[0.4,5.0]s | ✅ |
| K6 bridge-no-saturation | 断言窗内出现 reject → 失败 | rejected 增量=0 且 qDepthMax≤2 | ✅ |

**器械自检（观测动作发生性）**：直连核采样活跃（n_ok>0、中位 dt 12–19ms）；每轮见 busy→非busy 跃迁；每轮 ≥1 C2 帧锚；核日志 cancel 命中；桥 counters 前后取样。**未发生动作**：零产品写、零桥写、零栈重启、零 subagent 会话（本探针纯本地线程）。

## 6. O4 / O5 可行性更新

- **O4（桥 accept 容量硬化 F2）前提未成立**：6/6 停止窗 `rejected` 增量=0、`queueDepthMax`=1、`workerBusy`≤3/24、`listenBacklog`=128 ⇒ 无「满队列即拒」、无队列堆积（W10-5 已硬化）。**预期收益由 −0.3~−0.8s downgrade 至 ~0~低**；O4 应计为「已落地/无增量收益」，不再作为 ④ 压缩杠杆。
- **O5（coalesce TTL 调参）低收益**：confirm 环仅 1~2 拍（核侧早 idle），TTL 收紧/放宽上限 ~0.1~0.2s。
- **真正的 ④ 杠杆**：④b-1 编排（≈0.90s，与 ② preflight / 渲染层逐块停链重叠）→ **O1/O2/O3（预检去重/合并/腿③ coalesce）** 与「减少逐子停链串行 + 中断往返（④b-2≈0.73s）」才是 ④ 压缩主战场。

## 7. ≤2s 可达性更新判定

- **乐观路径成立、保守路径证伪**：④ 非核结算锁定（≈0），全部为 cherry 侧 ⇒ **原理上可压**。
- 但 ④ 压缩**不能靠 O4/O5**（无前提/低收益）；需 O1+O2+O3（② preflight，与 ④b-1 重叠）+ 压中断往返/停链串行（④b-2）。若 confirm 检测可近实时化（④b-2→~0）+ 预检去重满效，④ 有望从 ~1.6s 降至 ~0.9s 级（即有上限约 ④b-1 编排残余），叠加 ② 压缩后可逼近 ≤2s；**仍属多杠杆组合，无单点银弹**（与 b6_3c §B.4 一致）。

## 8. 异常 / 不可判定登记

1. 核 `/session/status` abort 后为 **absent 消失**（非 `idle` 态）——coordinator 证据模型将「不在 busy 集」判为确证 idle，故 t_idle 有效；登记为口径。
2. ④b-2（confirm 环 ≈0.73s）内含桥往返份额未逐项分离（interrupt 应答 vs 轮询 GET）——登记；桥 counters 排除队列堆积，但单项 RTT 未钉。
3. 本实验 n=6（两批各 3 轮），④ 绝对值高于 n=10 表 A（样本集差异，见 §4-4）。
4. 本批未跑 live 之外的操作；`cdp_run.lock` 正常释放。

## 9. 产物清单

| 产物 | 路径 |
|---|---|
| 本报告 | `test_reports/f20_live/b6/b63k4_o9_discriminant_report.md` |
| 驱动（含核 poller + 场景 + 点击） | `test_reports/f20_live/wave/f20_o9_discriminate.py` |
| 分析器 / 输出 | `test_reports/f20_live/wave/f20_o9_analyze.py` / `f20_o9_analysis_out.json` |
| 红先证 / 输出 | `test_reports/f20_live/wave/f20_o9_redfirst.py` / `f20_o9_redfirst_out.json` |
| 逐轮原始样本（n=6） | `test_reports/f20_live/wave/f20_o9_r{1,2,3}_20261009_200330.json` + `_201153.json` |
| 汇总（机器可读） | `test_reports/f20_live/wave/f20_o9_summary.json` |

## 三段交接

1. **工程过程**：加载 popper-sword-coding → 定标尺（④=(a)+(b)）→ 证据勘察（`ChildSessionCoordinator.ts:166-223` / `EurekaAgentService.ts:3126-3173, 3878-3972` / 桥 `_handle_interrupt_session:1373`、`_handle_child_interrupt:1566`）→ 布探针（直连核高频采样 + 复用 b63k2 场景/点击）→ 6 轮 live → 双时间轴对齐 → 红先证 6/6 → 报告。
2. **交接状态**：**已完成**（O9 定因交付）。不可判定 = §8 两条（confirm 环 RTT 单项分离 / 样本量）。
3. **最终结果**：④ 主导 = **(b) 检测侧（≈99.96%，cherry 可压）**；(a) 核结算 ≈ 0.001s（≈0%）；O4 前提证伪、O5 低收益；乐观路径成立，杠杆转 O1/O2/O3 + 编排/中断往返。
