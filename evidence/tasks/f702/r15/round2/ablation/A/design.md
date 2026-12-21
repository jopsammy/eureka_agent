# R15 round2 · 四臂消融设计（prereg · T3 尾定位）

> 角色：F702 面-A · 0-01 执行中层。**本文件 = 预注册（P0）**，必须**先于任何臂的首次采样**落盘（G1 门）。
> 本 round 未采样（见 `results.json`=BLOCKED / `verdict.md`）；本 prereg 为**待执行**设计，采样若发生须另记 `first_sample_at` 且晚于本文件 mtime。
> 依据：`test_reports/r15_5/probe_design.md §1`（既有设计）+ `note.md §2.5(3) T3` + 代码 `EurekaAgentService.ts:4431-4453`（`recordKernelBusyMirrorDelta` 每事件两条同步日志）。

## 0. 待消融的唯一问题（T3）

`waitNextConfirmationTick` 的 50ms 等待拍在 c16/c18 被拉长到 **189/204ms**；同一等待窗内有 **24/27** 条镜像状态事件日志（其余 19 案窗内 0）。需判定主因属：
- **(a)** `recordKernelBusyMirrorDelta` 每事件两条**同步日志写盘阻塞**（产品 `F20-MIRROR-DIAG evt` + 仪器 `F02R9B mirror_event`）；
- **(b)** **OS 调度剥夺**（进程让出 CPU）；
- **(c)** **SSE 分块交付**导致事件批到达 + 定时器顺延。

## 1. 观测面（先定后打；env-gated、默认 OFF、不进判据、不改业务分支）

| 观测面 | 采什么 | 分辨力 |
|---|---|---|
| 主进程事件环滞后探针（10ms interval） | max/p95 lag，逐窗 | (a)/(c) 使 lag 峰与事件批对齐；(b) 也会但 CPU 差可分辨 |
| `process.cpuUsage()` 跨窗差分 | wall Δ vs cpu Δ | **cpuΔ≈0 ∧ wallΔ≈190ms ⇒ (b)**；cpuΔ≈wallΔ ⇒ (a)/(c) 自身占用 |
| `F02R9B wake_start/wake_end`（现有） | wake_d | 复现判据（wake_d>150） |
| 每次 `logger.info` 前后 `hrtime` | 单次写耗时 | 直接量化 (a) |
| SSE 交付间隔直方图 | 事件到达间隔 | (c) 呈 50ms 量化 |

## 2. 四臂（含 1 对照；同实例内 A/B 逐样本；A0/A1 因 env 需重启故为两次实例）

| 臂 | 操纵变量 | 样本 | 判据 / 目的 |
|---|---|---|---|
| **A0** baseline | `EUREKA_F02R9B_INSTRUMENT=1`；**结构性**预建 ~20 idle 会话造风暴 | n≥6 valid 停止案 | 复现 c16/c18（期望 `wake_d>150`）；**红先证**：A0 须先断言 `wake_d>150`，不复现 ⇒ 该案 `UNDECIDABLE`（非产品绿） |
| **A1** 去仪器日志 | 同 A0 但 `EUREKA_F02R9B_INSTRUMENT=0`（重启实例） | n≥6 | 若 lag/wake_d 腰斩 ⇒ (a) 半量（F02R9B 那条） |
| **A2** 去产品诊断日志 | 同 A0 但 `F20-MIRROR-DIAG evt` 降为 1/64 抽样（需可回退补丁；**补丁落点在授权写面 4419-4453 邻域**） | n≥6 | 若峰消失 ⇒ (a) 成立（产品日志那条） |
| **A3** 无风暴对照 | 干净 userData、单会话 | n≥6 | 若峰消失且 wake_d 回 51–66 ⇒ 风暴是必要条件 |

**判定规则（冻结，先于采样）**：
- **(a) 成立** ⇔ `A2` 的 `wake_d p95 ≤ 100ms` ∧ `A3` 同样 ≤100 ∧ `A0` 复现 >150；
- **(b) 成立** ⇔ `A1/A2` 仍 >150 ∧ `cpuΔ/wallΔ < 0.1`；
- **(c) 成立** ⇔ `A0–A2` 同形态 ∧ SSE 交付间隔直方图呈 50ms 量化；
- 无一单独满足 ⇒ **`UNDECIDABLE`**（不得改判据凑绿；写缺什么）。

## 3. 栈与纪律（复用 E14 已验证口径；**isolated stack，不碰共享面**）

| 项 | 值 |
|---|---|
| offset | 领用新槽（避 f17 保留段 1–10 与近期已用 64/67/76）；登记 `test_reports/instances/OFFSET_REGISTRY.md` |
| 实例 | `launch_dev64_e14.py` 同型（独立 userData）逐台**串行**起；每台 boot ~80s |
| 专用桥 / 测试核 | 桥 877x / 核 2333x（隔离 data/DB/log） |
| 共享面 | 8770 / 23336 / 23333 / 4096 **只读 attach，不重启** |
| 模型 | `deepseek:deepseek-flash` + `EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash`（E14 I-1） |
| 启动 | `python -m 模块0_核适配层.u0_bridge_standalone`（cwd=`modules`）+ `kernel_launcher_e14.py` |
| 清理 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；`--stop`；finally 必清 |
| 时间墙 | **逐臂 ≤300s 单轮**（报实际时长）；>300s 须人类该轮授权（本轮零容忍） |
| 资源门 | 起实例前 `avail ≥ 8192MB`，逐台串行；本进程 RSS ≤1GB |
| 入口 | 一切执行经 F40 `test_entry_adapter.py`；证据九件 |
| 证据 | `test_reports/f702/r15/round2/ablation/A/{arm}/<case>/` |

## 4. 红先证

- 先跑 A0 断言 `wake_d > 150`（复现）；A0 不复现则该臂 `UNDECIDABLE`（不得视为绿）。
- 判据本身两跑：喂 A3 干净样本应≤100（GREEN）；喂 A0 风暴样本应>150（RED 对照）。

## 5. 成本/停手

- **复现成本**：风暴需实例内 ~20 会话 + 停止点击落在事件批内（结构性触发 + 多样本）；A0/A1 各一次实例起停 ⇒ **2 次 boot + 4 组采样**，属**多窗 live campaign**。
- **停手**：`avail<8192` 等待；单轮>300s 未授权即停；出现 orphan/半栈即停清；`A0` 两轮不复现 ⇒ UNDECIDABLE 停手（不烧第 3 轮）。

## 6. 本 round 执行状态

- **未采样**（`results.json.status=BLOCKED`）：原因见 `verdict.md §缺什么`——4 臂需 2 台实例串行 boot + ~20 会话风暴结构性构造 + 4 组 paired 采样，超出单回合可安全完成+可复核的窗口；且 4 臂 harness 需从 `run_e14.py`（n=21 单工况）适配为「多臂 env 操纵」的新 harness（该适配代码须落本支线写面），本回合未完成适配即起实例将留下半栈/无效数据。
