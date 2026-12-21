# `f43-startup-runtime` · note（三段交接）— program-level closed (B scope)

> **状态**：`program-level closed (B scope)`（2026-12-03）。跨断面状态接力锚点；**不作规范性判据**（判据见 `spec.md §三`）。三值见 §十八。
> **纪律**：外置不占常驻；审查记录只追加不修改。
> **本叶**：f43 规划锻造叶（subagent）；写面仅四锚 + `test_reports/f43/spec/`；未触碰代码/配置/public//.eureka//current-note。

## 〇、强制召回与四锚读取记录

- **强制召回块已执行**（开工前显式 `skill` 工具调用）：`G0-zero-mask-meta-discipline-ritual`（lelouch/Zero）+ `X4-kongming-spec-forge`（kongming）+ `popper-sword`。
- **四锚来源**：按 X4-D1（拆点与拓扑）+ D2（四锚规范）+ `.eureka/specs/_template/` 五件模板派生；因本支线为**开发侧**，落 `.trae/specs/f43-startup-runtime/`（偏差与理由见 `spec.md §〇.1`）。
- **现状取证**（只读）：`start_dev.py`（`:884,913-923,2548,4156,4494-4534,4632,4668,4743,4762,4770`）、`test_reports/start_dev_latest.log` 尾、`STARTUP.md`、`port_spectrum.json`、`blackbox/export.ts` BringupRecorder、根级 `启动Eureka座签活测.bat`、`.trae/documents/20261202_模块0_人类座签一键启动bat.md`。
- **四锚已读（本 DRAFT 产出后自读核对）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（路径 `D:\eureka_agent\.trae\specs\f43-startup-runtime\`，时间 2026-12-02）。本叶产出即创建，非跨断面重入。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. 显式召回三 skill（G0 / X4 / popper-sword）。
2. 读 X4-D1/D2 + 五件模板（理解四锚字段规范）。
3. 取证：`start_dev.py` 关键行、日志尾（确认 F-1..F-11）、STARTUP、port_spectrum、blackbox、bat、bat 变更档。
4. 定档 **L2**（跨分支共享面 + 触碰共享核/桥 + 人类入口 + 跨会话）。
5. 拆点：交付物反推 → 16 点（BES1-3 / R1-3 / S1-6 / U1-4）。
6. 冲突图：识别 `start_dev.py` 单文件 9 点强冲突 → 单写者串行；MIS/调度。
7. 落盘四锚 DRAFT + `test_reports/f43/spec/README.md` 索引。

**过程纪律**：先取证再判（F-1..F-11 全部挂证据）；先结构后策略；未 spawn 任何实现 subagent。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：四锚 DRAFT 落盘完成，待主线程确认 + 是否发起 GN-004。
- **三值状态**：
  - **四锚整体** = **未闭合**（DRAFT）。
  - **全部 16 工作包** = `未开始`（无证据）。
  - **检查点** CP0-α..CP7 = 全 `未闭合`。
  - **[V] 节点**：V1 演出载体 / V2 性能目标 / V3 端口策略 / V4 契约冻结 = 全 `未开始`（未裁决）。
- **未闭合项（显式列举，不得沉默）**：
  1. **V1 演出载体三选一未决**（A 独立窗口推荐 / B bat ANSI / C Cherry 启动屏）——阻断 U1。
  2. **V2 性能目标口径未决**（到 ports_ready vs interactive；冷/热 p50/p95 目标值）——阻断 S6。
  3. **V3 端口占用策略未决**（安全自动顺延 vs fail-fast）——影响 R1/R2 判据。
  4. **V4 事件帧是否入 public/schema 未决**——影响 BES1 落位（dev 草案 vs s0601 冻结）。
  5. **recon R1/R2 待补**（`test_reports/f43/recon/R1_port_robustness.md` / `R2_bringup_ui.md`）——缺则相关点 `当前不可判定`。
  6. **全部实现/验证未执行**（无任何证据）。
- **未决风险**：`start_dev.py` 单写者串行是本支线最大结构约束（关键路径宽度 1）；S3 并行化收益为推断（假设清单 #1），可能无净收益。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**：
  - `spec.md`（定形：Why/不变量 J1-J7/FC1-FC8/事实基线 F-1..F-11/红线/风险/落点偏差）
  - `topology.md`（结构：16 点矩阵/冲突图/MIS/调度/委派/假设/重开）
  - `tasks.md`（执行：W0-W7 波次/双通道计划/台账模板）
  - `checklist.md`（证据：FC↔证据映射/检查点 CP0-α..CP7/对抗 A1-A5）
  - `note.md`（本文件）
  - `test_reports/f43/spec/README.md`（规划索引 + 证据布局）
- **验证结论**：**验证 0 项**（本叶只做规划，不宣称任何 FC 满足）。
- **接续入口**：
  1. 主线程确认四锚 DRAFT 齐 → 决定是否发起 GN-004 独立观察（CP0-γ）。
  2. 人类裁决 V1-V4（CP0-δ；V1 须在 W5 前、V2 在 W6-S6 前、V3 在 W2-R1 前、V4 在 BES1 收口）。
  3. 过 CP0-δ 后按 `tasks.md` W0（P0 并行起草）启动。
  4. recon 两文件到位后回填 `spec.md §3.2` 与相关点判据。

## 四、认知分区

- **阅读记录**（事实摘录，不做判断）：
  - `start_dev.py:4521-4534`：`occupied=...` → 默认 fail 保留现场，`--force/--replace` 才精确清场。
  - `start_dev.py:884` `RECLAIM_SUBPROCESS_TIMEOUT_S=30`；`:913-923` `subprocess.run(..., timeout=30)`；`:927` 失败仅 WARN 不阻断。
  - `start_dev.py:4156 phase=preflight`；`:4632 phase=dev`；`:4668 phase=hsg`；`:4743 端口全链路就绪`；`:4762 status/ports_ready`；`:4770 渲染层可交互`。
  - 日志尾：13:22:47 起；13:23:17 baselines +30.1s 超时；13:23:20 核就绪；13:23:33 桥就绪；13:23:35 端口 23333 失败（+48.3s）。
  - `port_spectrum.json`：api base 23333 / fallback_limit 20；kernel canonical 4096（prokaryon 默认 23336）。
  - `export.ts:80` BringupRecorder，DIGEST_CAPACITY=64（64 = 32s @500ms，`:77` 注释）。
- **诊断草稿**（允许修改；静默记录层）：
  - 事故本质不是「端口被占」，而是「**判定时机错**」：占用判定在核+桥拉起之后（+48s），失败半径已外溢（留脏核/桥）。修法是**前置 + fail-fast**，不是加更多清理。
  - 外部 Cherry 占 23333 是**常态环境事实**（不是异常）；把「外部占用」当「本实例冲突」是语义错误——须区分占用方身份。
  - 演出与测速必须共用一个 bringup 事件流，否则会出现「测速一套阶段、演出一套阶段」的漂移；BES 因此是组级底座而非某分支私有。
  - `start_dev.py` 是单文件巨石 → 三支柱实现无法真并行；诚实拓扑应承认宽度 1 关键路径，用令牌排程而非假装并行。
- **审查记录**（只追加不修改）：未拉起 GN-004。
- **终态处理**：未到终态（DRAFT）。

## 五、开放设计分叉（OPEN，不得擅自裁定）

| 编号 | 分叉 | 选项 | 状态 |
|---|---|---|---|
| **OPEN-1** | 演出载体 | A 独立轻量启动窗口（Python/Tk 或等效，**推荐候选**）/ B bat 控制台 ANSI / C 集成 Cherry-Electron 启动屏 | 待人类 [V]（V1） |
| **OPEN-2** | 性能目标口径 | 到 `ports_ready` vs 到 `interactive`；冷/热 p50/p95 目标值 | 待人类 [V]（V2，基线后） |
| **OPEN-3** | 端口占用策略 | (a) 安全自动顺延（对齐 Cherry +1）/ (b) fail-fast 提示换 offset/释放 | 待确认/待测证（V3） |
| **OPEN-4** | 事件帧契约冻结 | dev 草案暂不冻结 vs 即走 s0601 入 `public/schema/` | 待人类 [V]（V4） |
| **OPEN-5** | start_dev.py 抽模块放宽写冲突 | 首版是否顺带抽 helper 模块 | 登记为追加批 AB-2，非首版 |

## 六、降级声明（如有）

- GN-004 未拉起：本叶为规划叶，审查由主线程/审查叶按流程发起；本 DRAFT 明确「未审查」。
- recon R1/R2 未就位：相关点标 `当前不可判定`，不阻塞其余规划；不替 recon 写结论。
- 无 skill 工具位缺失；popper-sword 以对抗用例（checklist §6.1）形式落规划，未执行注入。

## 七、失败回退点

| 触发 | 回退到 |
|---|---|
| 四锚被 GN-004 判 HARD | 修正后完整重审；不进入执行 |
| V1-V4 推翻规划 | 回 `spec.md` 对应章节 + `topology.md` 重排（留痕） |
| recon 与事实基线冲突 | 回 F-1..F-11 重审，修正相关点 |
| 本叶越界写（不应发生） | 停止，回退越界改动，上报主线程 |

## 八、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 四锚 DRAFT | `.trae/specs/f43-startup-runtime/` | 本 note |
| 规划索引 | `test_reports/f43/spec/README.md` | 本 note |
| 未来执行证据 | `test_reports/f43/{robustness,speed,bringup,show,_runs}/` | 本 note 各分支段 |

## 九、G2 说明

- 本叶为**子代理**，`current-note.md` **只读不写**。G2 全局同步（七字段）由**主线程**在任务 closeout 执行（`tasks.md` W7 / `checklist.md` FC8 / CP7）。本 DRAFT 期 `G2 = 待主线程 closeout`（非 N/A：启动链路改动影响全局现状，必须在合流时同步）；**已于 2026-12-03 由主线程完成（FC8 已闭合）**。

## 十、主线程接管登记（2026-12-02）

- 主线程（Lelouch/Zero；G0 已显式加载并按主线程角色执行）确认四锚 DRAFT 齐备；§3.2 两份 recon 已到位：
  - **R1** = `test_reports/f43/recon/R1_port_robustness.md`：根因 = `start_dev.py:4521-4534` 用无 owner 归属的 LISTENING 探测，把外部 Cherry（pid 22768）占的 API 口 23333 当本实例冲突直接 fail；且该检查晚于核/桥启动（~48s，含 30s baselines 超时）。建议 = 在 spawn 前做 owner 分类预检；api 外占不 fatal（交 Cherry +N 顺延 + runtime_ports 实口）；`--force/--replace` 必须加 owner 归属闸门。风险 = 现清场按端口 owner 直接 taskkill，可能误杀外部 Cherry。
  - **R2** = `test_reports/f43/recon/R2_bringup_ui.md`：13 个真实阶段；`start_dev_state.json` 仅整份快照、缺 bridge/disk/provider/renderer 独立 phase、且 ready 早于可交互；bringup 事件契约草案 = `phase_id/ts/status(started|ok|fail|skip)/detail/evidence_ref` + `seq/run_id/elapsed_ms/error_code/degraded/terminal`；载体 A（独立窗口）是唯一覆盖核/桥启动前早期阶段的候选。
- **委派台账（task_id 逐字）**：
  - spec forge：`ses_dcab42a36ffeItDWij2gQVukqj`（general）
  - R1 recon：`ses_dcab40d5affer27jzOK2FConcB`（general）
  - R2 recon：`ses_dcab3f175ffeBcay6jmXM1HBvo`（general）
- **主线程下一步**：人类裁决 V1（演出载体）/ V3（端口占用策略）；V2 待基线统计后裁决、V4 待 BES1 收口裁决；随后按 `topology.md` W0 派发首个实现波。

## 十一、主线程裁决与 R3 考古结论（2026-12-02）

- **人类裁决 V1 = A**：独立轻量启动窗口（Tkinter + Canvas 为候选），覆盖核/桥启动前早期阶段，就绪后自动关闭露出 Cherry；dev bat 与未来 exe 共用 bringup 事件流。
- **V3 人类指令**：先搜本仓早期端口占用鲁棒性知识，已有自然方案则直接推进、不再呈裁。
- **R3 考古结论（`test_reports/f43/recon/R3_port_knowledge.md`）**：本仓早已有自然方案，**不是缺设计**：
  - `api` 外占不 fatal：Cherry `server.ts:42-60` +1..+20 顺延，实口写 `runtime_ports`；
  - `kernel` 有 owner 分类 + 4096..4115 回退（`kernel_guardian.py`）；
  - `bridge` 健康 attach / 非健康 fail-loud 不杀（`port_spectrum.json`）。
  - 本次失败 = **实现没接上既有设计**：`start_dev.py:4521-4534` 用无 owner 的 LISTENING 把外部 Cherry 的 23333 当本实例冲突；`--force` 还可能按端口 owner 误杀外部（`:985-990`）。
  - **无新设计分叉**；最小改动 = ① 移除 api/api+1 的 fatal（仅保留诊断/自有陈旧清场）；② `cleanup` 加「owner ∈ 本实例已核验 PID 集」闸门；③ vite/cdp 预检前移 fail-fast。**按人类指令直接推进，不再呈裁。**
- **U0 设计结论（`test_reports/f43/design/U0_bringup_ui_design.md`）**：Tkinter+Canvas、`modules/模块0_核适配层/{bringup_events.py,startup_ui/}`、事件契约 `eureka-bringup-event/v0.1`（run_id+seq+elapsed_ms+phase_id+四值 status+detail+evidence_ref+fatal/degraded/terminal）、就绪关闭必须晚于 `renderer_interactive ok`（`ports_ready` 不是关闭信号）。
- **R3/U0 task_id**：R3 = `ses_dcaa35371ffeCDW4EUHBmYAAXv`；U0 = `ses_dcaa32d38ffeFldCVZ972i6GzF`（general）。
- **首个实现波**：`start_dev.py` 单写者组（R1 修复 + BES 发射器）与启动窗口叶（新文件）并行；基线统计待修复落地后执行。

## 十二、实现波落地登记（2026-12-02）

- **W1（start_dev 单写者组）task_id = `ses_dca9815c4ffeixpWS5KR4Rnntg`**：端口 FREE/SELF/EXTERNAL/UNVERIFIED 分类 + spawn 前 fail-fast、api 外占非 fatal、cleanup owner 闸门、baselines 异步、日志 20MB×5、bringup 发射器。证据 `test_reports/f43/robustness/W1_evidence.md`；通道 A green + red 反事实均经适配器。
- **U1（启动窗口）task_id = `ses_dca97efbcffe0oeGN6OMVJmBa6`**：`modules/模块0_核适配层/startup_ui/**`，57 passed + 红先证 J1–J7；截图 `test_reports/f43/show/u1_screens/`。
- **W2（集成+真实 E2E）task_id = `ses_dca819e0affe4cBKZtvNUq24A2`**：PID 复用保护（`_cmdline_matches_instance`/`_pid_verified_instance`/`_record_pid_reuse_guard`）+ `wait_api_ready` owner∈dev child 树；bat 已集成 pythonw 启动窗口 + 同 `EUREKA_BRINGUP_DIR`。真实脏现场等价双击 **E2E PASS 17/17 / 38.6s**：api 外占 23333 → 实落 23334；13 阶段真实、seq 1..27 连续；UI 自动关 rc=0；外部 22768/25248/26840/4224 全程存活。证据 `test_reports/f43/robustness/W2_evidence.md`、`_runs/e2e_20261202g/`。
- **首批阶段耗时（W2 单次，累计 ms）**：boot6 / preflight26 / config_seed31 / disk_gate3020 / kernel3423 / bridge4441 / dev_spawn4507 / vite10980 / api15138 / runtime_ports15197 / hsg15227 / ports_ready15232 / renderer_interactive31285 / terminal31286。**最大头 = renderer_interactive（ports_ready→interactive ≈16.0s）**；其次 vite≈6.5s、api≈4.2s、bridge≈4.4s、kernel≈3.4s、disk_gate≈3.0s。
- **下一步**：S1 统计基线（warm 共享核桥 / cold full-isolation，n≥21，p50/p95+CI）+ S0 瓶颈分析并行；基线出数后向人类呈 V2 目标口径。

## 十三、统计基线与瓶颈（2026-12-02）

- **S1 基线 task_id = `ses_dca660757ffe7HuFfJIZARIITw`**（n=21 每口径，0 失败，42/42 器械自检）：
  - warm（共享核/桥，起停 dev-default）：wall **p50 39316ms / p95 49035ms**，bootstrap 95% CI(median) `[37387, 40196]`；到 ports_ready p50 16820ms。
  - cold（full 隔离 offset 230，自有核/桥/HSG）：wall **p50 43902ms / p95 62969ms**，CI `[41994, 47440]`；到 ports_ready p50 40013ms。
  - 最大阶段：warm = `renderer_interactive 21939ms` / `vite 8100ms` / `api 4183ms`；cold = `api 13285ms` / `bridge 13271ms` / `vite 6486ms`。
  - 证据：`test_reports/f43/speed/{baseline_warm.jsonl,baseline_cold.jsonl,BASELINE.md,BASELINE_stats.json,_runs/**}`；器械 `measure_startup.py`（`--selftest` 5/5）+ `compute_baseline.py`。
  - 安全：共享核 23336/桥 8770/外部 Cherry 23333 全程未触；offset 230 已领用/释放登记。
- **S0 瓶颈 task_id = `ses_dca65e794ffeTXuOkz5MLA3vo7`**（`test_reports/f43/speed/BOTTLENECK.md`）：
  1. `renderer_interactive` 21.9s 是**真实 dev 渲染层模块求值/转译**，非轮询；探针埋在 Agents 页（`blackboxHost.ts:76`←`AgentNavbar.tsx:17`←`AgentPage.tsx:19`），首屏被迫加载非首屏重链。
  2. `vite` 8.1s = 主进程全量构建 ~4.5s（26MB/5600+ 模块）+ renderer server ~2s；已绕开 generate:openapi。
  3. `disk` 实为 baselines 自清理前台 join（≤2s）+ 端口预检；disk_gate 自身 1ms。
  4. `api` 4.2s = DB init/迁移 + registerIpc + API 启动；当前不在关键路径，主要 CPU 争用。
  5. 低风险：reclaim 全后台 + bridge/kernel 探测去重 → 保守省 ~2.5s。
  - 建议：渲染层「AgentPage lazy + 诚实首屏可交互信号 + eager defer」保守省 ~7.5s（约 24s），乐观 ~12–17s（约 14–19s）；fast-dev/preview 通道可到 ~12–16s（无 HMR）。
  - 最大风险：把就绪判据改为「更早出现」会制造假绿；必须真实首屏可交互信号 + 红先证。
  - V2 建议（待人类）：warm p50 ≤20s/p95 ≤25s、cold p50 ≤24s/p95 ≤31s；或更激进 ≤15s（接受 fast/preview 通道）。
- **待人类裁决**：V2 目标口径 + 是否授权 f43 修改 cherry 渲染层文件（`AgentPage.tsx` / `blackboxHost.ts` / `AgentNavbar.tsx` 启动相关最小片段）以实现诚实首屏探针与 Agents 页 lazy。

## 十四、V2 人类裁决（2026-12-02）

- **人类裁决 = A 稳健提速 + 最大压榨**：保留 HMR；目标 warm p50 ≤20s / p95 ≤25s、cold p50 ≤24s / p95 ≤31s 为**下限**；在稳健（无假绿、无功能回归、不误杀）前提下尽最大努力压榨启动性能。
- **授权写面**：`cherry-studio-v1.9/src/renderer/src/pages/agents/AgentPage.tsx`、`.../blackboxHost.ts`、`.../AgentNavbar.tsx` 的**启动相关最小片段**（诚实首屏可交互探针 + Agents 页 lazy/eager defer）。若确需第 4 个 cherry 文件，必须返回闸门包再呈裁，不得自行扩写面。
- **不变**：HMR 保留；就绪必须真实首屏可交互（禁止把探针改早制造假绿）；红先证；外部 Cherry/共享核/桥不误杀。
- **下一步**：S2/S3 优化波（低风险 reclaim/探测去重 → 首屏诚实探针 + lazy → vite/main 构建优化），改后用 S1 同口径 harness 复测并做统计对比。

## 十五、优化波结果与闸门（2026-12-02）

- **S2/S3 task_id = `ses_dca294008ffeiltCmiLdc4l4GT`**（`test_reports/f43/speed/OPTIMIZATION.md`）。
- **已落地（授权写面内）**：`start_dev.py` baselines 前台 2s→0；`AgentPage.tsx` chat/sidepanel lazy + 真实 shell 探针；`AgentNavbar.tsx` ClusterTree/Hsg lazy；`blackboxHost.ts` module-top 降级为诊断 + `@ide-panel` 动态加载。**HMR 未改配置**（live 触发被资源门 BLOCKED，未实测）。
- **低负载 n=5 初测（非权威）**：p50 ~39s→~31.4s；renderer 21.9→17.2s；disk −2s。
- **统计未成立（如实）**：改后 warm n=21 p50 48555/p95 62885，但全程 dev-231(+dev-250)+f38 CPU~95%、1 例 WinError 5 → **UNDECIDABLE**；cold **BLOCKED**（avail<6144）。**不宣称提速或变慢。**
- **红先证**：真实代码探针 8 场景 + 5 接线 PASS（`_runs/probe_rg_adapter/`）。**真实 E2E 功能 PASS**（13 阶段真实、UI==事件、自动关、`--stop` 精确；E0/E8/E11 因外部 pid 22768 动作前已退出，非误杀）。renderer-browser 回归套件未跑（资源）。
- **剩余主瓶颈（授权写面外）**：`App.tsx`/`Router.tsx`/`init.ts` eager 图 ~17s；vite 主进程构建 ~8s。
- **闸门包（未自行扩写写面）**：
  ① 是否扩大授权 `Router.tsx`/`App.tsx`/`init.ts`（达成 ≤20s 的真实杠杆）；
  ② 是否授权人类 bat 走 fast/prebuilt-main 通道（~12–16s，无 HMR；dev/agent 保留 HMR）；
  ③ 需协调干净测量窗口（dev-231/dev-250/f38 在跑）以产出可信 warm/cold 统计与 renderer 回归。

## 十六、S3 终局提速（eager 图）落地与测量诚实边界（append-only，2026-12-02）

- **人类本轮扩大授权**：6 个 cherry 文件（`App/Router/init/AgentPage/AgentNavbar/blackboxHost`）+ `start_dev.py`；保留 HMR；稳健最大压榨；目标 warm p50 ≤20s。
- **已落地（授权写面内）**：`Router.tsx` AgentPage 改 `lazyWithReload`；首屏诚实探针 + `<first-screen-gate>` 从 AgentPage **迁至 App.tsx**（首屏常驻、与路由无关，改懒后探针不随页消失）；`start_dev.py` 共享桥探测去重。`init.ts` 动态 import 评估后**回退原样**（避免 Vite 延迟依赖发现→mid-startup reload，收益未证）。
- **功能收口**：首屏探针红先证经适配器 **PASS**（8 场景+4 接线，`_runs/probe_rg_final_c/`）；renderer-browser 回归 AgentNavbar f702 9/9、AgentPage f21r8f2 6/6、CrossModuleImportGuard 1/1；真机 13 阶段 + 自动停 + 共享核/桥存活。
- **性能测量（如实）**：窗口**不干净**——外部 `dev-231` 全栈（vite 25240/electron 4900，>3.8h）+ `Trae CN` + agent 宿主 + 共享核；CPU 28~68%、avail ~10-11GB（16 核，非内存/核饥饿）。warm n=6 全 PASS 但 wall p50 **97.4s**/p95 **126.5s**（renderer 84~130s），较 S1 基线（39.3s）被放大 4~6 倍；**判 UNDECIDABLE，不宣称更快/更慢**。
- **归因（非本波代码）**：同窗口消融——AgentPage 改回 eager=105s、`EUREKA_SUBAGENT_DELEGATION=off`=116s、cold(fresh) renderer=8.3s；日志见 `EurekaAgentService delegation backfill: list source unreachable (aborted due to timeout)` +86.7s 与 `[vite] page reload ...textCallbacks.ts` +75.6s。⇒ 慢源 = 环境争用 + 主进程 delegation backfill 超时（cherry main，本波未授权），非渲染 eager 图。
- **剩余瓶颈（授权外）**：① 环境争用/干净窗口；② 主进程 delegation backfill 冷启动解耦（`EurekaAgentService.ts:9562/9593/9744`）；③ mid-startup vite full reload；④ cold 核/桥冷启+api ~30s；⑤ vite 主进程构建 ~8s（改配置需闸门包）。
- **证据**：`test_reports/f43/speed/OPTIMIZATION_FINAL.md`、`baseline_warm_final.jsonl`、`_smoke/final_stats.json`、`_smoke/cold1_probe.jsonl`、`_smoke/warm1_eager|nodeleg|dummy.jsonl`；变更档 `.trae/documents/20261202_模块0_f43终局提速eager图.md`。
- **三值**：代码功能/回归 = 已闭合（本波范围）；**性能目标 = 未闭合/当前不可判定（环境）**；GN-004 独立观察待发起。

## 十七、P0 执行记录（append-only，2026-12-02）

- **四锚已读（本波开工前，逐份原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md` + `test_reports/f43/spec/GUIDE_ADOPTION.md`（路径 `D:\eureka_agent\.trae\specs\f43-startup-runtime\` 与 `test_reports/f43/spec/`，时间 2026-12-02）。
- **强制召回**：`G0-zero-mask-meta-discipline-ritual` + `popper-sword-coding` + `X4-kongming-spec-forge` 已 skill 工具显式调用。
- **执行**：P0 中层组 lead 主线程内联（未拉起子代理，不编造 actual agent id）。
- **产物**：`test_reports/f43/p0/{F7_AUDIT.md,F1_F8_CHECK.md,EVENT_CONTRACT.md,P0_REPORT.md,test_runtime_events.py,test_f43_chatbox_step1.py,_runs/step1_c/**}`；`modules/模块0_核适配层/runtime_events.py`；`start_dev.py`（`--target chatbox` + runtime writer + chatbox health）。
- **结果**：F7=`blocked`；事件契约 dev 侧成立（5/5）；chatbox-only Step 1 n=2 PASS = 82.4s/107.1s（p50≈94.7s p95≈107.1s；n<9 统计 `UNDECIDABLE`，目标未达，渲染首屏主导）；默认 `full` 不变；py_compile OK；未改 cherry。
- **未闭合**：Step1 n≥9/21 补测；chatbox_ready 主进程 owner（P1）；F7 F44 packaging；chatbox provider/prokaryon 契约前置；GN-004 未发起。
- **接续入口（P1）**：主进程 `EurekaRuntimeManager`（单飞/状态机/事件/IPC）+ 事件 owner 迁移；冻结 event/status 名后再分头实现。

## 十八、最终收口交接（2026-12-03；f43 四锚闭合 scribe，B scope）

> 收口范围 = **B 治理/证据完全闭合（不碰打包）**，人类选定。写面：仅本四锚 5 文件；不改代码/证据/public/.eureka/.trae/rules/AGENTS.md/current-note.md。

### 18.1 工程过程（三段之一）

1. 读 `FINAL_CLOSURE_MATRIX.md` / `CLOSURE_REPORT.md` / `n100/N100_REPORT.md`+`GREEN_stats.json`+`CLICK_stats.json` / `ADAPTER_E2E/SUMMARY.md` / `HMR_LIVE.md` / `p0`–`p5b` 报告 / `speed/{FINAL,WARM_FIX,OPTIMIZATION}*` / `robustness/{W1,W2}_evidence.md`。
2. 逐条对账 FC1–FC8 ↔ 实际证据路径（不补绿、不改数）；失败/降级单列（GREEN 14 DEGRADED = 7 `resource_gate` + 7 `bridge_pid_mismatch`、CLICK 11 `sample_deadline_70s`）。
3. 更新四锚：`spec.md`（状态+§十四 闭合证据）、`checklist.md`（FC↔证据↔三值 + 残差）、`tasks.md`（§二十一 最终闭合段）、`topology.md`（§十六 as-run）、本 `note.md`（本段）。

### 18.2 交接状态（三段之二，三值）

- **四锚整体** = **`已闭合（program-level, B scope）`**（显式残差见 `spec.md §14.3` / `checklist.md §一.2`）。
- **FC1–FC7** = 有证据（B scope）；**FC8 = `已闭合（主线程 G2，2026-12-03；current-note.md f43 段 + 七字段已写）`**。
- **[V]**：V1=A、V2 目标口径、V3 既有自然方案、V4 保持 dev 草案（未入 public）。
- **未闭合/延后（显式）**：packaged/J7=`blocked/deferred`；GN-004=`已发起（task_id ses_dc44dac73ffegY5bGdUbmXT2k4；反馈仅输入）`；FC2 单一聚合矩阵表=`未成文`；`#/agents` 原始冷缺陷表征=`当前不可判定`；`blackbox:panelVisibility`=`未修（既有）`；boot-landing auto-engage=`另案`。

### 18.3 最终结果（三段之三）

- **可复算证据索引**（数字见 `closure/n100/N100_REPORT.md`，本段不改数）：
  - GREEN n=100：`closure/n100/{GREEN_stats.json,GREEN_samples.jsonl}` — chatbox_ready p50 2345.5 / p95 2636.1ms；PASS 86 / DEGRADED 14 / FAIL 0（14 = 7 `resource_gate` + 7 `bridge_pid_mismatch`）。**n=100 为 benchmark harness，非 adapter 单案证据**。
  - CLICK n=100：`closure/n100/{CLICK_stats.json,CLICK_samples.jsonl}` — Step2 p50 220 / p95 519.8ms；E2E p50 7712 / p95 8909.8ms；PASS 89 / FAIL 11（环境）。
  - E2E adapter：`closure/ADAPTER_E2E/e2e_20261203_174909/` — PASS 1/1，14/14，41.9s，total_ms 34231。
  - HMR live：`closure/HMR_LIVE/hmr_20261203_175101/` — PASS 1/1，3/3，48.6s，文件已还原。
  - 预热点火/演出：`closure/{BAT_DEFAULT_PROOF.txt,seed_ui_replay.txt,green_ui_replay.txt}`；`p5b/runs/p5b-ui6/*.png`。
  - 鲁棒性：`robustness/{W1_evidence.md,W2_evidence.md}`；`p2a/P2A_REPORT.md`、`p2b/P2B_REPORT.md`。
  - 基线/极速：`speed/{BASELINE.md,BASELINE_stats.json,FINAL.md,WARM_FIX.md,OPTIMIZATION_FINAL.md}`。
  - 事件/演出/点击：`p1/P1_REPORT.md`、`p3/P3_REPORT.md`、`p4/P4_REPORT.md`、`p5/P5_REPORT.md`、`p5b/P5B_REPORT.md`。
- **不宣称**「产品全绿」或「打包完成」；仅宣称 B scope program-level 闭合 + 显式残差。

### 18.4 task_id 台账（本支线全量；自述不采信，逐字记录）

| 阶段 / 任务 | subagent_type | actual_agent_id（task_id，逐字） | 来源 | 状态 |
|---|---|---|---|---|
| spec forge | general | `ses_dcab42a36ffeItDWij2gQVukqj` | note §十 | 仅记录不续接 |
| R1 recon | general | `ses_dcab40d5affer27jzOK2FConcB` | note §十 | 仅记录不续接 |
| R2 recon | general | `ses_dcab3f175ffeBcay6jmXM1HBvo` | note §十 | 仅记录不续接 |
| R3 recon | general | `ses_dcaa35371ffeCDW4EUHBmYAAXv` | note §十一 | 仅记录不续接 |
| U0 设计 | general | `ses_dcaa32d38ffeFldCVZ972i6GzF` | note §十一 | 仅记录不续接 |
| W1（start_dev 单写者组） | general | `ses_dca9815c4ffeixpWS5KR4Rnntg` | note §十二 | 仅记录不续接 |
| U1（启动窗口） | general | `ses_dca97efbcffe0oeGN6OMVJmBa6` | note §十二 | 仅记录不续接 |
| W2（集成+真实 E2E） | general | `ses_dca819e0affe4cBKZtvNUq24A2` | note §十二 | 仅记录不续接 |
| S1 统计基线 | general | `ses_dca660757ffe7HuFfJIZARIITw` | note §十三 / GUIDE §15 | 仅记录不续接 |
| S0 瓶颈分析 | general | `ses_dca65e794ffeTXuOkz5MLA3vo7` | note §十三 / GUIDE §15 | 仅记录不续接 |
| S2/S3 优化波 | general | `ses_dca294008ffeiltCmiLdc4l4GT` | note §十五 | 仅记录不续接 |
| S4 叶 A（delegation gate） | general | `ses_dc9707362ffeeEkZOi33scDwr6` | tasks §十四 | 仅记录不续接 |
| S4 叶 B（Vite reload 取证） | general | `ses_dc9704226ffeKABzr9KydX71h0` | tasks §十四 | 仅记录不续接 |
| S5 warm 主进程阻塞 | general | `ses_dc8fe69a3ffel7BVM2L2jkyCvL` | GUIDE §15 | 仅记录不续接 |
| P4 叶（startup_ui 演出） | general | `ses_dc7937ed7fferexvKmD9xBjv1B` | p4/P4_REPORT 头部 | 仅记录不续接 |
| P5b 回归子代理 | general | `ses_dc6a3fb79ffeA6huJLA6ehp0Gw` | p5b/P5B_REPORT 头部 | 仅记录不续接 |
| 讨论代表 lelouch-a | — | `ses_dc8504783ffeVQmHaPdOrXM2ac` | GUIDE §15 | 仅记录不续接 |
| 讨论代表 schneizel-b | — | `ses_dc85032c1ffefKjWoIS2POyTwV` | GUIDE §15 | 仅记录不续接 |
| 收口（FINAL_CLOSURE_MATRIX） | general | `ses_dc51a9518ffedqGabAbYtDYmha` | FINAL_CLOSURE_MATRIX 头部 | 仅记录不续接 |
| P0/P1/P2/P3/P4/P5/P5b 实现主体 / N100 闭合 | 主线程内联（非 subagent） | —（不编造） | 各报告「主线程内联」声明 | 非 subagent |
| 本收口 scribe（四锚更新） | 主线程/叶（本会话） | —（不编造） | 本文件 | 进行中→完成 |

> 纪律：未看到 `task` 工具结果中的 `task_id` 者一律不填编造值；「主线程内联」如实登记。续接任一节点用其自身 `task_id`。

### 18.5 接续入口

1. **主线程 G2 closeout**：更新 `current-note.md` 七字段（本 scribe 只读）——**已闭合（主线程 G2，2026-12-03）**。
2. **GN-004 独立观察**：**已发起（task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`；无 HARD / 警示放行；反馈仅输入，不发放通过）**。
3. **打包波（F44）**：packaged prewarm/click + J7，人类另立/授权后执行。
4. **另案**：`#/agents` 持久首屏冷缺陷表征、boot-landing auto-engage、S6 回归守卫、R3 三源对账。
5. **人类 [V] 2026-12-03 签收 B scope（A）**：「极速」口径 = prebuilt 人类路径（Step1 p50 2.35s / Step2 220ms / E2E 7.71s）；V2 cold 与 packaged/J7 保留为显式残差/后续。

## 十九、启动面收口（2026-12-04，人类指令；append-only）

> 人类 2026-12-04 指令：「启动的问题收口。杀干净，对齐现状，更新锚点。」进程清场已完成（无 Eureka 进程 / 全端口 free）。本节只更新锚点，不改代码/配置/current-note/证据 JSON；三值 = **`已闭合（program-level, human instruction 2026-12-04）`**，**不宣称产品全绿/打包完成**。

### 19.1 工程过程（三段之一）

1. 读启动面证据：`ui2/RESULTS.md`、`ui3/CONCEPT.md`、`ui4/VERIFICATION.md` + `ui4/lamp_live/README.md`、`ui5/RESULTS.md`、`ui6/{report.json,RESULTS.md}`、`robustness2/{evidence.json,red_evidence.json,live_evidence.json}`、`robustness3/EVIDENCE.md`、`robustness4/EVIDENCE.md`。
2. 逐条对账「启动面事实 ↔ 证据路径」（不补绿、不改数）；把缺失/推断显式标 `当前不可判定`/`未闭合`。
3. 追加四锚：`spec.md §十五`（最终启动面 + 残差）、`checklist.md §十`（判据↔证据↔三值 + CP7/§九 追加口径）、`tasks.md §二十二`（逐项三值）、`topology.md §十七`（as-run UI/鲁棒性波次）、本 note §十九；另更新 `FINAL_CLOSURE_MATRIX.md`（启动 UI 收口 + 最终行为）与 `UI_REDESIGN_CONCEPT.md` 顶部状态（转历史构思）。

### 19.2 交接状态（三段之二，三值）

- **启动面整体** = **`已闭合（program-level, human instruction 2026-12-04）`**：prebuilt 自动构建/降级、冷机 kernel/bridge 冷启、陈旧 bridge sidecar、splash（320×52/读秒/crossfade/`window_visible`）、chatbox 8px 呼吸灯、7/8 真实阶段自动关闭。
- **残差（显式，不并入闭合）**：packaged/J7=`blocked/deferred`；V2 cold 未达=`未闭合（测量口径单列）`；灯真实 bbox/动画帧=`未独立复跑（单次 live）`；reduced-motion 截图=`当前不可判定（未取证）`；强制终止真实点击=`未闭合（真实 GUI 点击未独立复现）`；`SetForegroundWindow`=`best-effort`；R1 full-isolation userData 冲突=`未修（受控绕过）`。
- **不变**：B scope `已闭合（program-level, B scope）`（2026-12-03 签收）与既有残差保留。

### 19.3 最终结果（三段之三）：证据索引（可复算）

- prebuilt 自动构建/降级：`test_reports/f43/robustness2/{evidence.json,red_evidence.json,live_evidence.json}`（`ALL_PASS=true`；真实自动构建 13.5s）。
- 冷机 kernel/bridge 冷启：`test_reports/f43/robustness3/EVIDENCE.md`（通道 A 63 passed/1 skipped；红先证 3；E2E fetch failed=0）。
- 陈旧 bridge sidecar：`test_reports/f43/robustness4/EVIDENCE.md`（通道 A 20 passed/0；红先证 3；E2E `bridge_pid_mismatch_events=0`）。
- splash：`test_reports/f43/ui5/RESULTS.md` + `test_reports/f43/ui6/{report.json,RESULTS.md}`（320×52 centered；读秒 0.1s→2.2s；crossfade 370.4ms；primary/fallback auto_closed）。
- 呼吸灯：`test_reports/f43/ui4/lamp_live/README.md`（黄 `rgb(232,176,75)` 2.4s → 绿 `rgb(48,164,108)` → 淡出≈420ms → 卸载；bbox 与 inputbar 相交 0）；组件单测 `ui4/VERIFICATION.md`。
- 7/8 阶段自动关闭：`test_reports/f43/ui2/RESULTS.md`（真实 `main@` 7/7、chatbox-only 1/1、真实 bat auto_closed）+ `ui4/VERIFICATION.md`（真实事件 2088ms、close_permitted=true、Tk auto_closed=true）。

### 19.4 task_id 台账（本收口批次；逐字记录，不采信自述）

| 阶段 / 任务 | subagent_type | actual_agent_id（task_id，逐字） | 来源 | 状态 |
|---|---|---|---|---|
| ui4（splash/关闭点/呼吸灯组件） | general | `ses_dc0dcf924ffeFmhN5ohi6hYJ9d` | 人类指令 §任务清单 | 仅记录不续接 |
| ui5（splash 单行/居中/柔和） | general | `ses_dc05ad492ffeId0tqSfgWTuR6S` | 人类指令 §任务清单 | 仅记录不续接 |
| ui6（读秒/×/无缝交接） | general | `ses_dc045a5ceffeyrGR3qKVn5XSna` | 人类指令 §任务清单 | 仅记录不续接 |
| lamp live（呼吸灯真机 live） | general | `ses_dc0732f1bffe8F0SWvSc8bEP0Y` | 人类指令 §任务清单 | 仅记录不续接 |
| splash 实装 | general | `ses_dc08c195cffeV2XX0i7dYzL3as` | 人类指令 §任务清单 | 仅记录不续接 |
| robustness2（prebuilt 自动构建/降级） | general | `ses_dc32916b0ffeUlZTq7KYfTfAmB` | 人类指令 §任务清单 | 仅记录不续接 |
| robustness3（冷机 kernel/bridge 冷启） | general | `ses_dc3111ce7ffesIHEMadmFmQzSB` | 人类指令 §任务清单 | 仅记录不续接 |
| robustness4（陈旧 bridge sidecar） | general | `ses_dc2f793aaffe0K7A1VZvYfsvNn` | 人类指令 §任务清单 | 仅记录不续接 |
| 本收口 scribe（锚点更新） | 主线程/叶（本会话） | —（不编造） | 本文件 | 进行中→完成 |

> 纪律：未看到 `task` 工具结果中的 `task_id` 者一律不填编造值；上表 ID 以人类指令给定为准，逐字登记。续接任一节点用其自身 `task_id`。

### 19.5 接续入口

1. **残差**：packaged/J7 走 F44；V2 cold 口径单列；灯 bbox/动画帧独立复跑、reduced-motion 截图、真实 GUI 强制终止点击、R1 userData 隔离修复各为后续独立举证项。
2. **人类签收**：启动面 program-level 收口由人类 2026-12-04 指令授权记录；不宣称产品全绿/打包完成。
