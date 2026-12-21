# `f43-startup-runtime` · 证据面（checklist.md）— program-level closed (B scope)

> **状态**：`program-level closed (B scope)`（2026-12-03）。判据↔证据↔三值见 §一；失败/降级单列见 §一.1；未闭合/延后显式列见 §一.2。B scope = 治理/证据闭合，**不碰打包**。
> **锚位**：四锚之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **纪律**：**判据无独立证据 = 未定义**；缺失/推断一律 `当前不可判定`/`未闭合`，不得写成已闭合。数字以 `closure/n100/N100_REPORT.md` 为准，本文件不改数。

## 一、闭合判据 → 独立证据 → 三值（B scope, 2026-12-03）

| 判据 | 三值 | 独立证据（可复算路径） | 复算方式 |
|---|---|---|---|
| **FC1** 鲁棒性/fail-fast/不误杀 | **已闭合（B scope）** | `robustness/W1_evidence.md`（ports unit/adversarial 红先证）；`robustness/W2_evidence.md`（PID 复用 green/red；E2E 17/17；外部 22768/25248/26840/4224 存活）；`closure/ADAPTER_E2E/e2e_20261203_174909/.../case_result.json`（E8/E11 前后存活一致） | 适配器重跑 `test_f43_ports_unit.py`/`test_f43_adversarial_ports.py`/`test_f43_real_e2e.py`；注入前后 PID 快照 diff 为空 |
| **FC2** 起始状态矩阵覆盖 | **已闭合（B scope 关键状态）** | api 外占→实落 23334（`p3/P3_REPORT.md §三`、`p5b/P5B_REPORT.md §四`、E2E）；陈旧 state（`W2_evidence.md §四-1`）；PID 复用（unit G1/G4/G7）；核/桥 attach（P2a/P2b）；provider 缺失→blocked（P1/P2） | 逐状态重放；矩阵无单一聚合表（见 §一.2 残差） |
| **FC3** 统计基线 | **已闭合（测量）** | `speed/BASELINE.md`+`BASELINE_stats.json`（S1 warm n=21 p50 39316/p95 49035；cold p50 43902/p95 62969）；`closure/n100/{GREEN,CLICK}_stats.json`（n=100） | `compute_baseline.py` / `closure/n100/compute_stats.py` 复算 p50/p95 + bootstrap CI |
| **FC4** 阻塞点消除 | **已闭合（B scope；目标单列）** | `speed/FINAL.md`（cold n=21 干净；warm UNDECIDABLE 因主进程阻塞）；`speed/WARM_FIX.md`（warm n=21 p50 64108/p95 73393，S4→S5 −47%）；`speed/OPTIMIZATION*.md`；日志 20MB×5（W1） | 对比改前/改后 JSON；日志单文件 ≤20MB；目标 ≤20s/≤24s 见 `spec §14.3`（未达单列） |
| **FC5** bringup 事件流 SSOT | **已闭合（dev 侧）** | `modules/模块0_核适配层/{bringup_events.py,runtime_events.py}`；`_runs/w1_20261202_144057/03_*`（emitter+接线 PASS）；`_runs/e2e_20261202g/.../bringup/<run>.jsonl`（seq 1..27 连续）；`p4/_runtime_ok.jsonl` | jsonschema 校验样例；JSONL 尾部复现 phase 序列；seq 单调/单 run_id |
| **FC6** 演出真实性 | **已闭合（B scope）** | `show/u1_redgreen_report.md`；`p4/_obs_ok.json`（READY last_seq=14）/`_obs_prewarm.json`（PREWARMED ready=false）；`closure/seed_ui_replay.txt`/`green_ui_replay.txt`；`p5b/runs/p5b-ui6/*.png`+`observation.json` | `startup_ui` replay 两跑：去事件→不一致、正常→一致；显示 seq == runtime seq |
| **FC7** 双通道 + 对抗 | **已闭合（B scope）** | `closure/ADAPTER_E2E/`（PASS 1/1, 14/14, 41.9s）；`closure/HMR_LIVE.md`（PASS 1/1）；通道 A：`_runs/w1/w2/p2/p5b` 适配器 run；E2E 真实启动+CDP 点击+首 prompt accepted（非纯 UI 点选） | 适配器 summary counts + case_result 逐项；HMR 3/3 checks；通道 A 红先证两跑 |
| **FC8** G2 全局锚点同步 | **已闭合（主线程 G2，2026-12-03）** | `current-note.md`（f43 段 + 七字段更新） | 主线程 closeout 后读七字段；本文件不写 current-note |

### 一.1 失败/降级单列（环境争用，不并入产品结论）

| 项 | 数量 | 状态 | 根因 | 证据 |
|---|---|---|---|---|
| GREEN n=100 DEGRADED | 14 | DEGRADED（chatbox_ready 仍成立） | 7 `resource_gate` prewarm_skipped（并行支线内存争用，avail 间歇 <6144）+ 7 `bridge_pid_mismatch` prewarm_degraded（共享桥 pid 契约/并行支线桥重载，待复核；**不并入产品慢/错**） | `closure/n100/GREEN_stats.json` `degraded[]`（脚本复算 7+7=14） |
| CLICK n=100 FAIL | 11 | FAIL=`sample_deadline_70s`（非产品慢/错） | 低内存窗口 dev 首屏/eureka 启动超 70s 单样本墙（idx 74–78,84–87,91,99） | `closure/n100/CLICK_stats.json` `failures[]` |

> 两类均为**环境争用/共享面边界**，后期高内存窗口样本转 PASS；p50/p95 稳定。**不写成产品红/绿**（`closure/N100_REPORT.md §六`）。
>
> **口径区分（n=100 ≠ adapter 单案证据）**：GREEN/CLICK n=100 是 **benchmark harness**（`run_n100.py`：per-sample ≤70s 墙 + 资源门 + 事件 SSOT），**不是 `test_entry_adapter.py` 单案证据**；正式 E2E 证据是 `closure/ADAPTER_E2E/`（**PASS 1/1，14/14 checks**），HMR live 为 `closure/HMR_LIVE.md`（**PASS 3/3**）。不得把 n=100 写成 adapter 证据。

### 一.2 未闭合 / 延后（显式）

| 项 | 三值 | 说明 |
|---|---|---|
| packaged（J7） | `blocked/deferred` | F44 运行时未进包（`test_reports/f44/f43_packaging/P0_AUDIT.md`）；人类指示不碰打包 |
| GN-004 独立观察 | `已发起（task_id ses_dc44dac73ffegY5bGdUbmXT2k4；无 HARD / 警示放行）` | 反馈仅输入，不发放「通过」 |
| FC8 G2 | `已闭合（主线程 G2，2026-12-03）` | `current-note.md` f43 段 + 七字段更新；本 scribe 只读 |
| FC2 单一聚合矩阵表 | `未成文（分散用例覆盖）` | 关键状态逐项覆盖，无 `matrix_results.*` 聚合表 |
| `#/agents` 原始冷缺陷表征 | `当前不可判定` | 暖缓存未稳定复现；红先证用确定性 4000ms 长任务注入（`closure/CLOSURE_REPORT.md §二-2`） |
| `blackbox:panelVisibility` 无 handler | `未修（既有）` | `p5b/P5B_REPORT.md §九-2` |
| boot-landing auto-engage（持久 Madoka ON） | `另案` | 保持既有 `enter()` 提前返回（不自动 engage） |

## 二、逐工作包闭合信号（三值，证据见 §一）

| 工作包 | 闭合信号（可机判/可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **BES1** | 事件契约/字段集 + 样例校验 | 已闭合（dev 侧） | `p0/EVENT_CONTRACT.md`；`modules/模块0_核适配层/bringup_events.py` |
| **BES2** | 真实启动产 JSONL，phase 匹配、`seq` 单调 | 已闭合（dev 侧） | `_runs/e2e_20261202g/.../bringup/<run>.jsonl`；P3/P5 runtime |
| **BES3** | 有界 FIFO + 读取器一致性 | 已闭合（dev 侧） | `_runs/w1_20261202_144057/03_*` PASS |
| **R1** | spawn 前失败或安全回退 + 不误杀 | 已闭合（B scope） | `robustness/W1_evidence.md`、`W2_evidence.md` |
| **R2** | 关键状态逐项有定义行为 | 已闭合（关键状态；无聚合表） | 同 §一 FC2；§一.2 残差 |
| **R3** | 失败消息含身份+建议；三源对账 | 未闭合（三源对账未接） | `W1_evidence.md §未闭合` |
| **S1** | 冷/热 n≥21 分阶段 p50/p95 | 已闭合（测量） | `speed/BASELINE.md`、`BASELINE_stats.json` |
| **S2** | baselines 移出前台关键路径 | 已闭合（B scope） | `W1_evidence.md`（后台+前台≤2s）；独立耗时隔离为残差 |
| **S3** | 首屏诚实探针 + lazy；红先证 | 已闭合（功能/红先证） | `speed/OPTIMIZATION_FINAL.md`；`_runs/probe_rg_final_c/` |
| **S4** | 共享桥探测去重/构建复用 | 已闭合（B scope） | `speed/FINAL.md`；各 `measure_startup` 真机 run |
| **S5** | 日志 20MB×5 有界；168MB 不复现 | 已闭合（B scope；按 run 命名保留为残差） | `W1_evidence.md`（20MB×5） |
| **S6** | V2 目标 + 回归守卫超阈失败 | 未闭合（阈值门/守卫未成；cold 未达） | `speed/FINAL.md §七` |
| **U1** | 载体实时消费事件、无预设动画 | 已闭合（B scope） | `show/u1_redgreen_report.md`；`p4/STARTUP_UI_REPORT.md` |
| **U2** | 每条播报绑 seq，无事件不显示 | 已闭合（B scope） | `p4/_obs_ok.json`/`_obs_prewarm.json` |
| **U3** | 验证器两跑；显示序列==事件序列 | 已闭合（B scope） | `show/u1_verify_runs.txt`；`closure/*_ui_replay.txt` |
| **U4** | 打包屏同源且验证器过；否则显式 | `blocked/deferred` | `p0/F7_AUDIT.md` |
| **N-G2** | `current-note.md` 七字段（主线程） | 已闭合（主线程 G2，2026-12-03） | `current-note.md` |

> 任一点证据缺失或器械自检不成立 → `当前不可判定`（不得降级为「默认完成」）。同一检查点连续 2 次仍不可判定 → 升级请示（`spec.md §2.1` / 人类）。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0-α** 四锚齐 | spec/topology/tasks/checklist/note 五件 + 三值 + 判据↔证据映射 | 已闭合 |
| **CP0-β** 自检视图逐条过 | X4 SP-01..SP-09 规划期自查 | 已闭合（规划期自检；非独立审查） |
| **CP0-γ** GN-004 独立观察无 HARD | GN-004 反馈（输入、非「通过」） | **已发起（无 HARD / 警示放行；task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`）** |
| **CP0-δ** 人类裁决 V1–V4 + 主线程接受四锚（dev 侧，无 `.eureka/.anchors` 固定） | 裁决记录 + 主线程接受记录 | 已闭合（V1=A、V2 目标、V3 既有自然方案、V4 保持 dev 草案未入 public） |
| **CP1** W0 起草收口 | BES1/S1/U3 草案 + R2/R3 文档 | 已闭合 |
| **CP2** W1 BES 底座收口 | FC5 证据齐 | 已闭合（dev 侧） |
| **CP3** W2 鲁棒性收口 | FC1/FC2 证据齐（含不误杀前后对照） | 已闭合（B scope；R3 三源对账残差） |
| **CP4** W4 极速收口 | FC3 改前基线 + FC4 改前/改后 | 已闭合（B scope；目标单列） |
| **CP5** W5 演出收口 | FC6 证据齐（dev bat 路径机判） | 已闭合 |
| **CP6** W6 双通道全量 + 目标 | FC7 全绿 + S6 目标（V2） | FC7 已闭合；S6 未闭合（目标/守卫） |
| **CP7** W7 G2 + 人类活测签收 | FC8 + 人类终验 | **已闭合（G2 2026-12-03 + 人类签收 2026-12-03；极速口径 = prebuilt 人类路径）** |

## 四、重开条件

| 触发 | 动作 |
|---|---|
| V1/V2/V3/V4 裁决推翻当前规划 | 重评 U/S/R/BES 对应对 + 重排拓扑 |
| S3 测证无净收益 | 合并 S3 入 S2，缩减点数 |
| recon R1/R2 与 F-1..F-11 冲突 | 重审事实基线与相关点判据 |
| 外部环境变化（外部 Cherry 卸载/端口释放） | 重评起始状态矩阵高频路径 |
| GN-004 判 HARD | 修正后**完整重审**（非只审修正点） |
| 演出验证器出现「口径掩盖」诱惑 | 禁改验证器口径；回 BES 事件定义补事件 |

## 五、对照物清单（独立审查必备输入）

- [ ] `spec.md`（定形面）
- [ ] `topology.md`（结构面）
- [ ] `tasks.md`（执行面）
- [ ] `checklist.md`（证据面，本文件）
- [ ] 点级矩阵（topology §三）
- [ ] 冲突图 + 最大独立集（topology §四/§五）
- [ ] 调度设计（topology §六）
- [ ] 逐次委派台账（tasks §四）
- [ ] 双通道测试计划（tasks §六）
- [ ] 假设清单（已验证 vs 推断，topology §十二）
- [ ] 回退点清单（topology §十 / spec §十一）
- [ ] 逐点委派就绪 brief（topology §八）
- [ ] `note.md`（三段交接）
- [ ] recon 输入 `test_reports/f43/recon/R1_port_robustness.md` / `R2_bringup_ui.md`（**待补，缺则相关点 `当前不可判定`**）

> 缺任一（recon 待补除外）→ 审查不可进行，判 `当前不可判定（组织不可评定）`。

## 六、双通道测试要点

- 通道 A（过饱和机械化）+ 通道 B（提示词注入 → 端到端逐环机判），**两通道全绿才进人类活测**。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**，不得以 UI 点选代替（纯 UI 形态类验证须声明例外）。
- **唯一入口**：正式执行经 `test_reports/_harness/test_entry_adapter.py`；直跑 `vitest`/`playwright`/`python probe.py` 不构成证据。
- **判定值冻结**：`PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE`；`BLOCKED`/`UNDECIDABLE` 不得写成产品红/绿；超时不得写空值/`False`/`PASS`。

### 6.1 popper-sword 对抗用例（必列，先红后绿）

| # | 对抗缺陷假设 | 结构性触发（注入） | 合格判据（三选一不变量） | 观测面 / 第二证据源 |
|---|---|---|---|---|
| **A1 假就绪** | state 声称 `ready/degraded` 但核不健康 | 起 dev 后停/挂核，观察就绪判定 | 显式失败关闭（非伪造 ready）或降级 WARN | state 文件 vs `GET /healthz` vs 端口 owner |
| **A2 静默失败** | child 退出但 exit=0/无健康 | 让 dev child 早退（注入坏配置） | 显式 `FAILED(dev_bringup)` 且非零返回 | 父结果 child_exit_code + 日志尾 + 端口监听 |
| **A3 端口抢占** | 外部在 api 期望口抢占（哑监听） | 在 23333 起哑监听再启动 | 安全回退或 spawn 前 fail-fast；外部进程存活 | 端口 owner 前后 + 外部哑监听存活 |
| **A4 双写** | 两实例/两 emitter 写同一事件文件或 runtime_ports | 并发两实例同 tag / 同事件文件 | 单写者互斥或显式拒绝（不静默互覆） | 文件行数/seq 唯一性 + instanceTag 归属 |
| **A5 无假进度（演出）** | 演出显示无事件的阶段 | 只给预设动画不给事件 | 验证器判不一致（显示必须由事件驱动） | 显示序列 vs 事件 JSONL seq |

> 每条须先红（当前实现下能复现缺陷或能证明「缺该防护」）→ 修复 → 绿 → 回归无损；红归因锚三件套（缺陷证据 file:line / 红证据 / 修复后绿）齐。

## 七、交付前校验清单

- [ ] 全部闭合判据的闭合信号已满足
- [ ] 判据镜像 / 跨点判据（FC7 横切）对账差异清单为空
- [ ] `note.md` 终态处理已标注
- [ ] 变更档已填最终结果（每个代码改动对应 `.trae/documents/` 变更档）
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`
- [ ] `[V]` 节点记录在案（V1-V4 独立审查输入 + 人类裁决）
- [x] **G2**：`current-note.md` 七字段由主线程更新（2026-12-03 已写 f43 段 + 七字段）
- [ ] 不误杀红线复核：任一注入用例后外部 Cherry / 共享核 / 共享桥存活

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC1/FC2（R1-R3） | `test_reports/f43/robustness/` | `note.md` 诊断草稿 |
| FC3/FC4（S1-S6） | `test_reports/f43/speed/` | `note.md` |
| FC5（BES1-3） | `test_reports/f43/bringup/` | `note.md` |
| FC6（U1-U4） | `test_reports/f43/show/` | `note.md` |
| FC7（横切） | `test_reports/f43/_runs/`（run-scoped，适配器） | `note.md` |
| FC8（G2） | `current-note.md`（主线程） | `tasks.md` W7 |
| 规划索引 | `test_reports/f43/spec/README.md` | 本目录五锚 |

## 九、交接（三段，强制）

- **(1) 工程过程**：核现状 F-1..F-11 → 定 FC1–FC8 → 映射 16 点 → P0–P5b 实现/测量 → n≥100 尾部（GREEN/CLICK）+ E2E adapter + HMR live → 逐条判据↔证据对账（本文件）。
- **(2) 交接状态**：证据面 = **`已闭合（program-level, B scope）`**；FC1–FC8 有证据（FC8 主线程 G2 2026-12-03 已写）；CP0-α/β/δ、CP1–CP5 已闭合；CP0-γ（GN-004）= 已发起（无 HARD）；CP6-S6 未闭合（目标/守卫残差）；CP7 已闭合（G2 + 人类签收 2026-12-03）。
- **(3) 最终结果**：判据↔证据↔三值表（§一）；失败/降级单列（§一.1）；未闭合/延后显式（§一.2）；**不宣称产品全绿/打包完成**。接续入口 = packaged 走 F44（人类重启打包波）；GN-004/G2 已完成；`#/agents` 冷缺陷/boot-landing auto-engage 另案。

## 十、启动面收口（2026-12-04，人类指令；append-only）

> 人类 2026-12-04 指令：「启动的问题收口。杀干净，对齐现状，更新锚点。」进程清场已完成（无 Eureka 进程 / 全端口 free）。本段只追加「启动面」判据↔证据↔三值，不改代码/配置/current-note/证据 JSON；**不宣称产品全绿/打包完成**。
> 本段为签收 B scope（2026-12-03）后的追加；不改写 §一–§九 既有结论。

### 10.1 启动面判据 → 独立证据 → 三值

| 判据（启动面） | 三值 | 独立证据（可复算路径） | 复算方式 |
|---|---|---|---|
| **UI-R1** prebuilt 自动构建/降级 | **已闭合（program-level）** | `test_reports/f43/robustness2/evidence.json`（R_red/G_build/F_fail/F2_timeout/P_wiring/S_soft，`ALL_PASS=true`）；`red_evidence.json`；`live_evidence.json`；`prebuilt_build_*.log` | 复跑 `verify_prebuilt_robustness.py` / `live_reverify.py`；stale→build→fresh，fail/timeout→degraded |
| **UI-R2** 冷机 kernel/bridge 冷启 | **已闭合（program-level）** | `test_reports/f43/robustness3/EVIDENCE.md`（通道 A 63 passed/1 skipped；红先证 3 案；冷机 E2E PASS，fetch failed=0） | `_runs/channel_a_*` / `_runs/red_first_*` / `_runs/e2e_cold_*`（经 adapter）；`e2e_cold/result.json` |
| **UI-R3** 陈旧 bridge sidecar 修复 | **已闭合（program-level）** | `test_reports/f43/robustness4/EVIDENCE.md`（通道 A 20 passed/0 failed；红先证 3 案；E2E `bridge_pid_mismatch_events=0`、`fetch_failed_events=0`） | `_runs/channel_a_*` / `_runs/red_first_*` / `_runs/e2e_cold_*`；`e2e_cold/result.json` |
| **UI-R4** splash 320×52 居中/读秒/crossfade/`window_visible` | **已闭合（program-level）** | `test_reports/f43/ui5/RESULTS.md`（320×52、centered、enter/fade 中间帧、7 帧）；`test_reports/f43/ui6/{report.json,RESULTS.md}`（timer_grows_real、fade_is_360_crossfade=370.4ms、primary/fallback auto_closed） | 复跑 `ui5/report.json` checks + `ui6/report.json` checks（9/9 true） |
| **UI-R5** chatbox 8px 呼吸灯黄→绿→淡出 | **已闭合（program-level；灯体单次 live）** | `test_reports/f43/ui4/lamp_live/README.md`（时序、`dom_probe2.json`、`overlap_check.json`、`verification_summary.json`、`screenshots/01..06`）；组件单测 `ui4/VERIFICATION.md` | `dom_probe2.json` 时序；`overlap_check.json` lamp_vs_inputbar=0 |
| **UI-R6** 7/8 真实阶段自动关闭 | **已闭合（program-level）** | `test_reports/f43/ui2/RESULTS.md`（真实 `main@` 7/7、chatbox-only 1/1、真实 bat auto_closed=True）；`ui4/VERIFICATION.md`（真实事件 2088ms、close_permitted=true、Tk auto_closed=true） | replay 真实 runtime JSONL；真实 Tk 启动观察 auto_closed/exit_code |

### 10.2 残差（显式；不并入 program-level 闭合结论）

| 残差 | 三值 | 证据 / 说明 |
|---|---|---|
| packaged / J7 | `blocked/deferred` | F44 未进包（`spec §14.3-1`；`FINAL_CLOSURE_MATRIX.md §三-1`） |
| V2 cold 目标 | `未闭合（测量口径单列）` | cold ≤24/≤31s 未达（`spec §14.3-3`；`speed/FINAL.md`） |
| 灯真实 bbox/动画帧独立复跑 | `未独立复跑（单次 live）` | `ui4/lamp_live/` 单次 offset 231 live |
| reduced-motion 截图 | `当前不可判定（未取证）` | live 脚本 `reduced_motion=False`（`ui5/live_splash_check.py:172,251`、`ui6/live_splash_handoff.py:54`）；无截图 |
| 强制终止真实点击 | `未闭合（真实 GUI 点击未独立复现；单测/实测清理有证据）` | `test_force_stop_targets_instance` + 本实例实测清场（`ui2/RESULTS.md §4`） |
| `SetForegroundWindow` best-effort | `best-effort` | `startup_ui/app.py:670-690`（`except: pass`） |
| R1 full-isolation userData 冲突 | `未修（受控绕过）` | `ui4/lamp_live/README.md §2/§7 R1`；live 用 `EUREKA_SELF_ITERATION=1` 绕过 |

### 10.3 CP7 / §九 三值追加口径（append-only）

- **CP7**：仍为 **`已闭合`**（G2 2026-12-03 + 人类签收 2026-12-03）；**追加**：启动面收口（§10.1 UI-R1..R6）= `已闭合（program-level, human instruction 2026-12-04）`，不改变 CP7 签收口径；残差 §10.2 显式保留。
- **§九 交接**：证据面维持 `已闭合（program-level, B scope）`；**追加**启动面收口段；残差见 §10.2；**不宣称产品全绿/打包完成**。
