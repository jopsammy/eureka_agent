# F16 E1 craft 候选报告——渲染面活测手法（送显帧真值采集）

> **性质**：候选草案（rules-8 §5.6 六条纪律起草），**未写入手册**。手册注入由主线程收口时统一走 craft → GN-004 → H4 人类批准 → s0401 流程。
> **目标落点**：手册 `§B-增补5「渲染面活测手法」`（新）+ `§A 本实例事实` + `§二 已知陷阱`。
> **日期**：2026-10-05　**证据根**：`test_reports/f16_live/`（E1 批 A 全量产出）。

---

## 条目 1（§B-增补5 · E1 手法条目）

- **标题**：送显帧真值采集——CDP Tracing 主径 / startScreencast 备径 / 刷新率标定 / 感知窗聚合
- **作用域标签**：`[实现内通用]`（凡本工程 dev 实例的渲染面活测；CDP 9333 单点串行约束不变）
- **内容**：
  1. **主径**：渲染页 target 上 `Tracing.start`（categories=`devtools.timeline,cc,viz,gpu,disabled-by-default-cc.debug`，`transferMode=ReportEvents`），驱动渲染活动（页内 rAF 动画 + 滚动注入，探针 `e1_cdp_lib.ANIM_START_JS`），`Tracing.end` 后收 `Tracing.dataCollected` → 提取 **`Display::DrawAndSwap`**（ph=X，GPU 进程 VizCompositor 线程）为**送显帧序列**（时间戳有序）。**本实例 Chrome/146 下 `DrawFrame`/`CompositeLayers`/`SwapBuffers` 事件计数为 0**——取帧须按 `DrawFrame → Display::DrawAndSwap → SwapBuffers` 优先级回退，不得硬编码单一事件名。
  2. **备径**：`Page.enable` + `Page.startScreencast`（jpeg/q60/everyNthFrame=1），每帧 `Page.screencastFrame` 自带 `metadata.timestamp`（合成器产出时刻，秒）且**必须逐帧回 `Page.screencastFrameAck`** 否则停帧。时间戳有序性实测成立。
  3. **刷新率标定**：页内 rAF 间隔采样 ≥1s × 多轮；**判读取 p10+众数双证，禁取中位数**——rAF 间隔是 vsync 整数倍，主线程忙丢帧产生 2x 倍量把中位数拉离档位（本实例实测：中位数 12.3~12.7ms 落不进任何档，p10=众数=8.3ms ⇒ 120Hz）。jank 预算 = 1000/Hz（120Hz ⇒ 8.33ms）。
  4. **人类感知窗聚合**：送显帧序列按 W∈{100,200}ms 分桶，窗内 ≥1 新送显帧 = 该窗「可见进展」；汇总 coverage 与最长停滞窗（stall_max×W ms）。
  5. **I7 自检（本案化）**：presented>0 ∧ trace_events>0 ∧ 页内 rAF>0 三者交叉非空；备径加「frames>0 ∧ ack_errors==0」；主备径有效帧率比 <2（时间轴自洽粗查）。
  6. **I8 承重四步**：GREEN 正常抓取通过 → RED 反事实断言（frames==0 / ts 严格递减）如期 AssertionError → 消融（不开 Tracing、动画照跑）帧序列空、J1 回红（raf 计数>0 排除「页面静止」解释）→ 还原复绿。
- **证据**：`test_reports/f16_live/e1_tracing_frames.py`、`e1_frames_main.json`（320 帧/3.93s，`Display::DrawAndSwap`）、`e1_screencast_main.json`（293 帧/4s，ordered=true，ack_errors=0）、`e1_refreshrate.json`（120Hz rounds-agree）、`e1_perception_window.json`（100/200ms coverage=1.0）、`e1_i7_selfcheck.json`（6/6 pass）、`e1_i8_redgreen.md`（四步全成立）。
- **日期**：2026-10-05
- **失效条件**：Chromium 升级使 `Display::DrawAndSwap` 改名/移除或 `DrawFrame` 恢复可用（按优先级回退链重取）；CDP 9333 端口配置变更（手册 §一 硬编码单点条目同步失效）。

## 条目 2（§A 本实例事实追加）

- **标题**：Tracing / startScreencast 在本 dev 实例的可行性与开销（实测）
- **作用域标签**：`[本实例]`
- **内容**：
  - **可行性**：两者均可用（Chrome/146.0.7680.188，CherryStudio/1.9.13 dev）。
  - **Tracing 开销/时延形态**：~4s 抓取产出 **~160k 事件**（devtools.timeline 族占大头），**`Tracing.dataCollected` 全部在 `Tracing.end` 之后才到达**（采集期计数恒 0），`tracingComplete` 等待 **~10–14s**（须在探针里给 ≥30s deadline + 心跳）；`dataLossOccurred=false`。
  - **Tracing 对渲染节律的扰动（观测者效应，ABAB 对照）**：rAF 间隔 median 11.6→11.9ms、p90 15.5→15.5ms、有效 fps 85.3→85.0（**降 0.4%**）——对本驱动负载**可忽略**；开销主要体现在事件量与回传时延，不在页内节律。
  - **screencast 开销**：jpeg q60 下 **~128KB/帧、~9.4MB/s 带宽**（4s 共 37.5MB），帧率 73fps（同期 Tracing 主径 81fps，比值 1.11 同数量级）；适合短时抓帧，不适合长跑。
  - **显示器刷新率（本机实测）**：**120Hz**（rAF p10=众数=8.3ms，3 轮一致）；jank 预算 8.33ms。
- **证据**：`e1_frames_main.json`（meta.total_trace_events=158211）、`e1_observer_effect.json`、`e1_screencast_main.json`（payload_total_kb=37475.7）、`e1_refreshrate.json`。
- **日期**：2026-10-05
- **失效条件**：dev 实例 Chromium 版本变更 / 换显示设备（刷新率须重测）。

## 条目 3（§二 已知陷阱追加）

- **标题（陷阱索引用）**：⑦ 观测者效应须量化对照而非默认忽略（Tracing 扰动页内节律 ≈0.4%，但事件回传时延 ~10s+ 与 screencast 带宽 ~9.4MB/s 是真实成本）；⑧ presented-frame 与 rAF/LoAF 口径差异（送显帧 = 合成器 `Display::DrawAndSwap`，rAF = 主线程回调、paint 前；本实例 rAF≈presented≈1:1 仅在持续动画驱动下成立，静态页 rAF 停而合成器仍可因滚动/视频独立产帧）；⑨ 刷新率判读禁取中位数（丢帧倍量污染，取 p10+众数）；⑩ Tracing.dataCollected 在本实例为「结束后批量回传」——采集期按事件计数做心跳会误判停滞（判活须用 deadline+总计数，不用增量）。
- **作用域标签**：`[实现内通用]`（口径差异原理）/ `[本实例]`（具体数字）
- **证据**：`e1_observer_effect.json`、`e1_frames_main.json`、`e1_screencast_main.json`、`e1_refreshrate.json`；日志 `e1_i8_redgreen.md` 消融步。
- **日期**：2026-10-05
- **失效条件**：CDP Tracing 改为流式回传（`transferMode` 行为变更）；渲染栈事件模型变更。

## §C 晋升登记候选（供主线程评估，不在本批动作范围）

- 「呈现真值（送显帧）优先于负载代理（longtask/rAF）作渲染判据」——原理层疑似过 k3（脱本实现剖面仍成立），建议主线程在 E4/收口批评估是否走 `rules-8 §七` 晋升路径；**本报告不主张直接晋升**，仅登记候选。

---

> **起草人**：F16 批 A E1 执行 subagent　**下一步**：主线程收口时审查并走注入流程。
