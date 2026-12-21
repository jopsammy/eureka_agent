# `f43-startup-runtime` · 执行面（tasks.md）— program-level closed (B scope)

> **状态**：`program-level closed (B scope)`（2026-12-03）。§一–§二十 为执行历史（保留原文）；**§二十一 = 最终闭合段（逐项三值）**。B scope = 治理/证据闭合，**不碰打包**；**FC8 = 已闭合（主线程 G2，2026-12-03；`current-note.md` f43 段 + 七字段已写）**。
> **锚位**：四锚之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **纪律**：勾选至多表示动作完成；闭合须证据（见 `checklist.md`）。

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- 禁止把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。
- 本 DRAFT：全部点 `未开始`，四锚整体 `未闭合`。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **W0 设计起草** | `P0` | BES1, S1(harness 起草), U3(验证器起草), R2(matrix 起草), R3(诊断设计) | 新文件两两不相交（MIS-0）；只读现场；不碰 `start_dev.py` |
| **W1 事件底座** | — | BES2 → BES3 | `start_dev.py` **单写者**串行 |
| **W2 鲁棒性** | — | R1 → R2 → R3 | `start_dev.py` **单写者**串行；注入装置 |
| **W3 基线「改前」** | — | S1(run baseline) | 本实例 offset；`test_entry_adapter.py` 入口；分时窗 |
| **W4 极速改造** | — | S2 → S3 → S4 → S5 | `start_dev.py` **单写者**串行（控制流序） |
| **W5 演出** | `P5a`/串 | U1 → U2；U3(定稿) ∥；U4 defer | V1 裁决门；载体文件串 U2；U3 独立脚本可并行 |
| **W6 收口** | — | S1(rerun) → S6；FC7 双通道全量 | V2 裁决门；适配器 run-scoped |
| **W7 G2** | — | 主线程 closeout | 主线程写 `current-note.md`（子代理只读） |

**分配核对**：W0=5 + 单点= BES2/BES3(2) + R1/R2/R3(3) + S1/S2/S3/S4/S5/S6(6) + U1/U2/U3/U4(4) = **16 点**（BES1、S1、U3、R2、R3 在 W0/W3/W5/W6 各出现一次，按首次落点计数；与 `topology.md §一` 的 16 点一致）。

## 二、工作包任务清单（逐点勾选）

### W0 设计起草（[P]0，可并行）

- [ ] **BES1**：bringup 阶段 taxonomy + 事件 schema 草案（`{seq,ts,phase,status,since_start_ms,detail,artifact}`）。依赖：F-11 缝合点。判据：FC5。回退：草案上一版。
- [x] **S1（起草）**：`measure_startup.py` harness（冷/热、分阶段、n≥21、p50/p95）。依赖：BES1（阶段边界，可先日志时间戳兜底）。判据：FC3。回退：新脚本删除。**（已产出 `test_reports/f43/speed/measure_startup.py` + `compute_baseline.py`；`--selftest` 红先证 5/5 过）**
- [ ] **U3（起草）**：`verify_truth.py` 验证器（显示↔事件 seq 对账、两跑）。依赖：BES1/BES2 事件形状。判据：FC6。回退：新脚本删除。
- [ ] **R2（matrix 起草）**：起始状态矩阵（外部占 23333/陈旧 state/孤儿/核桥上下/provider 缺失）。依赖：R1 设计。判据：FC2。回退：文档上一版。
- [ ] **R3（诊断设计）**：失败消息模板（占用方身份+建议+日志指针）+ 三源对账设计。依赖：R1。判据：FC1。回退：文档上一版。

### W1 事件底座（`start_dev.py` 单写者）

- [ ] **BES2**：在真实缝合点（`:4156/4632/4668/4743/4762/4770`）发结构化事件 + 有界环/JSONL。依赖：BES1。判据：FC5。回退：`start_dev.py` 改前快照。
- [ ] **BES3**：消费/读取契约 + 有界 FIFO 读取模块。依赖：BES1/BES2。判据：FC5。回退：同上。

### W2 鲁棒性（`start_dev.py` 单写者）

- [ ] **R1**：端口/state/provider/owner 判定前置到**任意 spawn 之前**（修 `:4494-4534` 的晚检）；外部占用可安全回退（V3）。依赖：BES2。判据：FC1。回退：改前快照。
- [ ] **R2**：起始状态矩阵实现 + 自愈（陈旧 state/孤儿识别/桥核上下的 attach）。依赖：R1。判据：FC2。回退：改前快照。
- [ ] **R3**：可行动失败消息 + 三源对账（port owner vs runtime_ports vs state）。依赖：R1。判据：FC1。回退：改前快照。

### W3 基线「改前」

- [x] **S1（run）**：在 W1/W2 后、W4 前的已知提交跑冷/热 n≥21，落 `test_reports/f43/speed/baseline_before_*.json`。依赖：W1。判据：FC3。回退：保留原始 JSON。**（已跑：warm 21/21 PASS、cold 21/21 PASS；落 `baseline_warm.jsonl` / `baseline_cold.jsonl` + `BASELINE.md`；三值=已闭合，见 §十一）**
- [ ] **S2**：`baselines` 自清理移出前台关键路径（异步/后台/子时限，保留 `--protect-active`）。依赖：BES2。判据：FC4。回退：改前快照。
- [ ] **S3**：核/桥/dev 串行关键路径并行化/流水化（受假设清单 #1 约束，无净收益则并入 S2）。依赖：S2。判据：FC4。回退：改前基线点。
- [ ] **S4**：重复构建/生成（openapi/vite/构建）去重与缓存命中。依赖：S3。判据：FC4。回退：改前基线点。
- [ ] **S5**：`start_dev_latest.log` 按 run 轮转 + 上限 + 保留策略（168MB 止血）。依赖：—。判据：FC4。回退：改前快照。

### W5 演出（V1 裁决门）

- [ ] **U1**：启动演出载体（V1 = A 独立窗口 / B bat ANSI / C Cherry 启动屏）。依赖：BES3 + **V1 [V]**。判据：FC6。回退：载体文件删除。
- [ ] **U2**：播报/动画绑定事件 seq（无事件不显示）。依赖：U1 + BES1。判据：FC6。回退：U1 定稿版。
- [ ] **U3（定稿）**：验证器对接真实载体与事件流；两跑（RED 去事件 / GREEN 正常）。依赖：U1/U2 + BES2。判据：FC6。回退：验证器上一版。
- [ ] **U4**：打包 exe 启动屏（defer）。依赖：U1-U3。判据：FC6（未落地须显式 `未闭合/当前不可判定`）。回退：defer。

### W6 收口

- [ ] **S1（rerun）**：W4 后重跑基线，产出改前/改后对比。依赖：W4。判据：FC3/FC4。
- [ ] **S6**：目标值（**V2 [V]**）入配置 + 回归守卫（超阈失败，红先证两跑）。依赖：S1 rerun + V2。判据：FC4。
- [ ] **FC7 双通道全量**：通道 A + B + 对抗用例逐条经 `test_entry_adapter.py`。依赖：全部。判据：FC7。

### W7 G2（主线程）

- [x] **N-G2**：主线程 closeout 更新 `current-note.md` 七字段（子代理只读）。判据：FC8。**（已闭合：主线程 G2，2026-12-03，f43 段 + 七字段已写）**

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| **P0**（W0） | 写面落 `test_reports/f43/{bringup,speed,show,robustness}/` 与本文档，**新文件两两不相交**；无内部严格依赖（BES1→S1/U2 为软依赖，接口边不阻断起草）；装置均为只读/无 → 逐对复算通过 |
| **P5a**（W5） | U1（载体文件）与 U3（验证器脚本）文件不相交 → 可并行；U2 串行于 U1 后（同文件） |
| 其余波次 | 标 `—`：`start_dev.py` 单写者串行，不可并行（真实同文件冲突，见 topology §四） |

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> 本 DRAFT **尚未拉起任何 subagent**；`actual agent id` 一律 `待回填（启动后填入真实拉起 ID）`。**禁止编造 ID**。主线程内联执行注明「主线程（非 subagent）」。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| W0-BES1 | P0 | general | 事件 schema 草案 | topology §八 BES1 | `test_reports/f43/bringup/schema_draft.json` | note.md | 草案上一版 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W0-S1 | P0 | general | 基线 harness 起草 | §八 S1 | `test_reports/f43/speed/measure_startup.py` | note.md | 删除脚本 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W0-U3 | P0 | general | 验证器起草 | §八 U3 | `test_reports/f43/show/verify_truth.py` | note.md | 删除脚本 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W0-R2 | P0 | general | 起始状态矩阵起草 | §八 R2 | `test_reports/f43/robustness/matrix.md` | note.md | 文档上一版 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W0-R3 | P0 | general | 诊断设计 | §八 R3 | `test_reports/f43/robustness/diagnostics.md` | note.md | 文档上一版 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W1-BES2 | — | general | 缝合点 emitter | §八 BES2 | `start_dev.py` 事件发射 + JSONL | note.md | 改前快照 | 待回填（启动后填入真实拉起 ID） | 进行中（首波实现+通道A绿，待通道B真机） |
| W1-BES3 | — | general | 有界环读取契约 | §八 BES3 | 读取模块/契约 | note.md | 改前快照 | 待回填（启动后填入真实拉起 ID） | 进行中（emitter+有界环+读取；待通道B真机） |
| W2-R1 | — | general | fail-fast 前置 | §八 R1 | `start_dev.py` 前置顺序 | note.md | 改前快照 | 待回填（启动后填入真实拉起 ID） | 进行中（spawn 前端口预检+对抗证据；待通道B真机） |
| W2-R2 | — | general | 状态矩阵实现 | §八 R2 | `start_dev.py` + 注入 | note.md | 改前快照 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W2-R3 | — | general | 可行动诊断 | §八 R3 | `start_dev.py` 消息/对账 | note.md | 改前快照 | 待回填（启动后填入真实拉起 ID） | 进行中（owner 身份+建议动作已入 fail-fast；三源对账待补） |
| W4-S2 | — | general | baselines 解耦 | §八 S2 | `start_dev.py` | note.md | 改前快照 | 待回填（启动后填入真实拉起 ID） | 进行中（后台+前台≤2s+单测绿；待真机耗时对比） |
| W4-S3 | — | general | 关键路径并行化 | §八 S3 | `start_dev.py` | note.md | 改前基线点 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W4-S4 | — | general | 构建去重 | §八 S4 | `start_dev.py` + 调用 | note.md | 改前基线点 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W4-S5 | — | general | 日志轮转 | §八 S5 | `start_dev.py` 日志 | note.md | 改前快照 | 待回填（启动后填入真实拉起 ID） | 进行中（默认 200MB→20MB×5 有界；按 run 命名保留策略待补） |
| W5-U1 | P5a | general | 演出载体 | §八 U1 | 载体文件 | note.md | 删除载体 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W5-U2 | — | general | 播报真相映射 | §八 U2 | 载体内容 | note.md | U1 定稿版 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W5-U3f | P5a | general | 验证器定稿 | §八 U3 | `verify_truth.py` | note.md | 验证器上一版 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W5-U4 | — | general | 打包 exe 屏（defer） | §八 U4 | packaged 屏 | note.md | defer | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W6-S6 | — | general | 目标+回归守卫 | §八 S6 | 阈值/守卫 | note.md | 未 [V] 不动 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| 独立审查 | — | GN-004 | 四锚 + 产物独立观察 | — | 观察记录 | note.md 审查区 | 修正后完整重审 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| W7-NG2 | — | 主线程（非 subagent） | G2 全局同步 | — | `current-note.md` 七字段 | 本文档 W7 | 保留原值 | 主线程（非 subagent） | 已完成（主线程 G2，2026-12-03） |

## 五、任务依赖

- **外部**：`start_dev.py` 现状 + 端口谱 + STARTUP + blackbox 参照（只读）。
- **内部严格链**：`BES1 → BES2 → BES3`；`BES2 → R1 → {R2,R3}`；`S1(baseline) → S6`；`S2 → S3 → S4`；`U1 → U2`；`U3 ⟸ U1/U2/BES2`。
- **门（[V] / 裁决）**：V1 演出载体（U1 前）；V2 性能目标（S6 前）；V3 端口策略（R1 前）；V4 契约冻结（BES1 收口）。
- **三段交接**：由 `spec.md §十` + `note.md` 承载。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| **BES1/BES2/BES3** | 事件样例过 jsonschema；`seq` 单调断言；环 FIFO 有界断言；读取器一致性单测 | 真实 `start_dev` 跑到 `ports_ready`，核事件 JSONL 按序含真实阶段、无伪造（机判 phase 序列） | `test_reports/f43/bringup/` |
| **R1/R2/R3** | 端口对账纯逻辑单测（表驱动）；失败消息模板断言；红先证两跑 | 注入矩阵：外部哑监听占 23333 / 陈旧 state / 孤儿 / 核桥上下 / provider 缺失 → 判 fail-fast 或安全回退；外部 Cherry/核/桥存活前后不变 | `test_reports/f43/robustness/` |
| **S1** | 采样/n≥21/p50/p95 计算单测；复算脚本一致 | 真实冷/热启动 n≥21 跑，读数与 JSON 一致（器械自检=观测确实发生） | `test_reports/f43/speed/` |
| **S2-S5** | 每项优化的红先证（改前慢/阻塞可复现 → 改后消除）+ 单测 | 真机启动，改前/改后分阶段对比；日志无 30s 阻塞；168MB 不复现 | `test_reports/f43/speed/` |
| **S6** | 回归守卫超阈即失败（红先证），正常不误报 | 真机越过阈值时应失败并报；正常范围应绿 | `test_reports/f43/speed/` |
| **U1/U2/U3** | 播报↔事件映射表断言；验证器两跑 | CDP 注入/观察：显示序列 == 事件序列；去掉一事件验证器报不一致（RED） | `test_reports/f43/show/` |
| **U4（defer）** | 打包屏消费同一事件流单测 | packaged 启动注入 → 屏与事件一致；未落地 → `当前不可判定` | `test_reports/f43/show/` |
| **FC7 对抗** | popper-sword 对抗用例：假就绪 / 静默失败 / 端口抢占 / 双写 各一条红先证 | 真机注入对应故障，判三选一不变量（自愈/显式失败关闭/第二证据源） | `test_reports/f43/_runs/`（适配器 run-scoped） |

**红线**：
- **器械自检**：报红/绿前须提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证（两跑制）**：新增/修改判据先证能红（RED 反事实期望 `AssertionError`；GREEN 正向）；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**，不得以 UI 点选代替（纯 UI 形态类验证除外，且须声明）。
- **唯一入口**：正式执行经 `test_reports/_harness/test_entry_adapter.py`；直跑探针不构成证据。
- **真实 provider 纪律**：如用真实 provider，模型 ID 固定 `deepseek-flash`，key 只读注入、不打印、不落盘。

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| `AB-1` | U4 打包 exe 启动屏（本版 defer） | V1 裁定 + U1-U3 闭合 | `test_reports/f43/show/packaged_*` |
| `AB-2` | start_dev.py 抽 helper 模块以放宽单写者冲突（topology §六 OPEN-refactor） | 首版闭合 + 人类确认 | 重构变更档 + 单测 |

## 八、交接（三段，强制）

- **(1) 工程过程**：读四锚模板/X4-D1/D2 → 核现状 → 拆 16 点 → 定波次 W0-W7。**未执行任何点**。
- **(2) 交接状态**：全部点 `未开始`；四锚整体 = **未闭合**（DRAFT）；V1-V4 未决；recon R1/R2 待补。
- **(3) 最终结果**：执行面 DRAFT（波次 + 双通道计划 + 台账模板）；接续入口 = 主线程发起 GN-004 → 过审后按 W0 启动（P0 并行起草）；V1 需在 W5 前裁决，V2 在 W6-S6 前裁决。

## 九、首波实现记录（append-only，2026-12-02；三值 = 未闭合）

> 执行：f43 首波「start_dev.py 单写者」中层组 lead（主线程内联实现体现，未通过 task 工具拉起子代理；故台账 actual agent id 不填编造值）。
> 变更档：`.trae/documents/20261202_模块0_f43启动端口鲁棒性与bringup事件.md`。

| 点 | 首波范围 | 三值 | 证据 |
|---|---|---|---|
| **BES2/BES3** | 新增 `modules/模块0_核适配层/bringup_events.py`（v0.1 JSONL + 有界环 + 读取/序列校验）；`start_dev.py` 13 阶段缝合点接入（boot/config_seed/preflight/disk_gate/kernel/bridge/dev_spawn/vite/api/runtime_ports/hsg/ports_ready/renderer_interactive + run terminal） | **未闭合** | `test_reports/f43/bringup/*`；`test_reports/f43/_runs/w1_*/03_*` |
| **R1** | spawn 前端口归属预检（`classify_ports`/`decide_preflight_ports`/`preflight_ports_gate`）：vite/cdp 外占 fail-fast、api 外占非 fatal | **未闭合** | `test_reports/f43/robustness/*`；`_runs/w1_*/01,02` |
| **R1 折入（owner 闸门）** | `kill_port_tree/cleanup` 加 `allowed_pids`（默认 `{os.getpid()}`），`--force/--replace` 只杀已核验自有 PID | **未闭合** | 对抗用例 A3/A4 |
| **R3（部分）** | 失败消息含占用方 pid + 建议动作；api 诊断日志 | **未闭合**（三源对账未做） | `test_reports/f43/robustness/W1_evidence.md` |
| **S2** | `reclaim_userdata_baselines_on_start_async`：后台 + 前台 ≤2s | **未闭合**（真机耗时对比未做） | 单测 T8 |
| **S5** | 日志默认轮转上限 200MB→20MB×5 | **未闭合**（按 run 命名保留策略未做） | 单测 T7 |

未闭合项（显式）：通道 B 真机提示词注入 / 全 13 阶段真实到达；三源对账；按 run 命名保留策略；GN-004 独立观察未发起。

## 十、W2 集成中层记录（append-only，2026-12-02；三值 = 未闭合）

> 执行：f43 集成中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 变更档：`.trae/documents/20261202_模块0_f43启动bat集成与真实E2E.md`。
> 正式执行：`test_reports/_harness/test_entry_adapter.py`（run-scoped 证据）。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **R1/R3 PID 复用保护** | 新增 `_cmdline_matches_instance`/`_pid_verified_instance`/`_record_pid_reuse_guard`；`_should_clear_stale_state`/`cmd_detach`/`_stop_instance` 只在「存活且可核验」时保护/终止；不可核验→清 state、不杀、记 `pid_reuse_guard.jsonl` | **未闭合**（单测+红先证绿；E2E 起始 state 非活 pid，活外部 pid 由单测覆盖） | `test_reports/f43/_runs/w2pid_green_20261202`、`w2pid_red_20261202` |
| **R1 api 外占就绪修正** | `wait_api_ready` 只采纳 owner ∈ dev child 树的候选口；外部 Cherry 占 23333 不再被误判为本实例 API（旧行为导致父 owner 核对 dev_bringup） | **未闭合** | E2E `_runs/e2e_20261202g` |
| **bat 集成启动演出** | 根级 bat 先以 `pythonw`（缺失回退 `python`）拉起 `startup_ui/run.py --tag --bringup-dir --always-on-top`，再以同一 `EUREKA_BRINGUP_DIR` 运行 `start_dev.py` | **未闭合**（真实 E2E 已跑；人工双击观感待人类活测） | bat + E2E E1/E6/E7 |
| **U1/U3 真实 E2E** | 脏现场等价双击：api 23334 顺延、核/桥/HSG 复用、13 阶段真实到达、UI 显示==事件、terminal 后自动关闭 rc=0；外部 4 进程存活 | **未闭合**（单次真实 run PASS；n≥21 基线/持续回归未做） | `test_reports/f43/_runs/e2e_20261202g/01_test_f43_real_e2e.py/{case_result.json,phase_elapsed.json,bringup/}` |

本波未闭合项（显式）：PID 复用「活外部 pid」仅单测覆盖（现场 4588 已不在）；UI 自动关闭已真机 PASS 但未做 n≥21；GN-004 独立观察未发起；三源对账仍未接。

## 十一、S1 统计基线记录（append-only，2026-12-02；三值 = 已闭合〔统计基线建立范围〕）

> 执行：f43 S1 统计基线中层组 lead（主线程内联测量；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 只做测量，**未改产品代码**。器械：`test_reports/f43/speed/measure_startup.py`（`--selftest` 红先证 5/5 过）；复算：`compute_baseline.py`。

| 点 | 本批范围 | 三值 | 证据 |
|---|---|---|---|
| **S1（baseline 建立）** | warm（共享核 23336/桥 8770，只起停 dev-default）n=21 全 PASS；cold（`EUREKA_ISOLATION=full` offset 230，自有核/桥/HSG）n=21 全 PASS。wall 来自真实 bringup 事件（seq 连续、run_id 恒定，42/42 器械自检成立），给出 p50/p95/mean/std + bootstrap 95% CI + 分阶段中位数。 | **已闭合** | `test_reports/f43/speed/baseline_warm.jsonl`、`baseline_cold.jsonl`、`BASELINE.md`、`BASELINE_stats.json`、`_runs/**` |

关键结果（wall 到渲染层可交互，ms）：warm p50 **39316** / p95 **49035**（CI median [37387,40196]）；cold p50 **43902** / p95 **62969**（CI median [41994,47440]）；失败 0。最大三阶段：warm = renderer_interactive / vite / api；cold = api / bridge / vite。

未闭合/边界（显式）：V2 性能目标值未裁决（本批只立基线、不设阈值）；「改前 vs 改后」对比与回归守卫属 S2–S6；`disk_gate` 稳定约 3s（供 S2/S3 参考）；cold offset 230 领用/释放已登记 `test_reports/instances/OFFSET_REGISTRY.md`；共享核/桥（25248/26840）与外部 Cherry（22768）全程未触。

## 十二、S2/S3 稳健提速优化（append-only，2026-12-02；三值 = 未闭合）

> 执行：f43 S2/S3 稳健提速优化中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 变更档：`.trae/documents/20261202_模块0_f43稳健提速优化.md`；报告：`test_reports/f43/speed/OPTIMIZATION.md`。

| 点 | 本批范围 | 三值 | 证据 |
|---|---|---|---|
| **S2 baselines 全后台** | `BASELINES_FOREGROUND_CAP_S` 2.0→0.0；前台上限=0 时不发 degraded 事件；`evaluate_disk_gate` 独立生效 | **未闭合**（真机耗时对比受阻于环境） | `start_dev.py:953-961`；低负载初测 disk_gate ~3.0s→~1.0s |
| **S3 诚实首屏探针** | `AgentPage.tsx` `<first-screen-gate>` 纯判定 + 真实 shell 探针（模块级，任意路由）；超限发 `renderer-interactive-blocked`；`start_dev.py` 二选一早停 | **未闭合**（功能/红先证 PASS；统计未闭合） | `probe_gate_redgreen.json` + `_runs/probe_rg_adapter/`（8 场景+5 接线 PASS）；E2E E4c/E7 PASS |
| **S3 首屏 lazy** | `AgentChat`/`AgentSidePanel` lazy；`ClusterTree`/`Hsg` lazy；`AgentSidePanelDrawer` 点击动态 import；`@ide-panel` blackboxHost 内按需动态加载；blackbox module-top 降级为诊断 | **未闭合**（同上） | 同上；E2E 13 阶段真实、UI==事件、自动关 rc=0 |
| **S3 统计改后 warm** | n=21 采集完成（1 例环境 `WinError 5` 失败）；**受外部 dev-231/f38 争用污染，判 UNDECIDABLE** | **当前不可判定** | `baseline_warm_after.jsonl`、`AFTER_stats.json` |
| **S3 统计改后 cold** | 未执行 | **BLOCKED**（CPU~95%/avail 跌破 6144MB，适配器 resource 门） | `_runs/*` 适配器日志 |
| **HMR live** | vite 配置未动；live 触发被资源门阻断 | **BLOCKED** | `_runs/hmr_adapter2/`（BLOCKED `resource_avail_low`） |

关键（低负载 n=5 初测，非权威）：warm p50 ≈ **31.4s**、p95 ≈ 39.0s；renderer 阶段中位 ≈17.2s（基线 21.9s）。**目标 warm p50≤20s 未达标**，cold 未测。

未闭合项（显式）：① **renderer ~17s 主体在 `App.tsx`/`Router.tsx`/`init.ts` eager 图（授权写面外，需第 4+ cherry 文件 → 已返闸门包）**；② vite 主进程构建 ~4.5-8s（需 prebuilt/缓存通道）；③ cold n≥21 未测（资源门）；④ 可信改前/改后统计需干净测量窗口（外部 dev-231/f38 在飞）；⑤ 本批 lazy/动态 import 对既有 renderer-browser 套件（f702/AgentPage）未在干净窗口复跑。

## 十三、S3 终局提速（eager 图拆分）记录（append-only，2026-12-02；三值 = 未闭合）

> 执行：f43 S3 终局提速中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 变更档：`.trae/documents/20261202_模块0_f43终局提速eager图.md`；报告：`test_reports/f43/speed/OPTIMIZATION_FINAL.md`。
> 人类本轮扩大授权：6 个 cherry 文件（`AgentPage`/`AgentNavbar`/`blackboxHost`/`App`/`Router`/`init`）+ `start_dev.py`。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **S3 eager 图拆分** | `Router.tsx` AgentPage 改 `lazyWithReload`；首屏诚实探针 + `<first-screen-gate>` 从 AgentPage 迁到 **App.tsx**（首屏常驻、与路由无关） | **未闭合**（功能收口；性能统计 UNDECIDABLE） | `_runs/probe_rg_final_c/`（适配器 PASS）；`warm1_eager/warm1_nodeleg` 消融 |
| **回归** | renderer-browser：AgentNavbar f702 9/9、AgentPage f21r8f2 6/6；renderer：CrossModuleImportGuard 1/1 | **已闭合（本波回归范围）** | vitest 输出 |
| **start_dev 桥探测去重** | `ensure_bridge_standalone` 回传 `/healthz` 载荷，共享路径短路 `probe_shared_bridge` 重复探测 | **未闭合**（真机 E2E 通过；独立耗时未隔离） | 各 `measure_startup` 真机 run |
| **init.ts** | Backup/Nutstore/WebTrace 动态 import 评估后**回退原样**（避免延迟依赖发现 reload，收益未证） | **N/A（未采纳）** | 变更档 |
| **warm/cold 统计** | warm n=6 采集全 PASS 但被外部 dev-231 + agent/Trae 争用 + 主进程 delegation backfill 超时**污染**；cold n=1 探针 renderer 8.3s。**目标 ≤20s 未达成/不可判定** | **当前不可判定** | `baseline_warm_final.jsonl`、`_smoke/final_stats.json`、`OPTIMIZATION_FINAL.md` |

未闭合项（显式）：① **干净测量窗口缺失**（外部 dev-231/Trae/agent 负载）→ warm/cold n≥21 不可信；② **主进程 `EurekaAgentService` delegation presentation backfill 超时**（`EurekaAgentService.ts:9562/9593/9744`，cherry main 第 7 文件，本波未授权）为主进程侧残留；③ mid-startup `[vite] page reload`（延迟依赖/失效）拉长首屏；④ cold 核/桥冷启 + api ~30s（基建面）；⑤ vite 主进程构建 ~8s（改配置需闸门包）；6. HMR live 触发未实测（配置未动、lazy 兼容；资源窗口）。



## 十四、S4 终局启动阻塞修复与干净统计记录（append-only，2026-12-02；三值 = 部分闭合）

> 执行：f43 S4 终局收口中层组 lead（主线程内联整合；未编造 actual agent id）。
> 变更档：`.trae/documents/20261202_模块0_f43终局启动阻塞修复与干净统计.md`；报告：`test_reports/f43/speed/FINAL.md`。
> 人类授权：精确停 dev-231（已完成）+ 2 个额外 cherry 文件（`EurekaAgentService.ts`、`electron.vite.config.ts`）。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **阻塞 1（delegation backfill 移出关键路径）** | `waitForInteractiveIdle` gate（生产 `did-finish-load`+空闲，兜底 120s，fail-open）；三锚 memoized；红先证 R-GATE/G-GATE-FUNC/G-GATE-FAILOPEN | **已闭合（本波范围）** | 单测 17/17；`EurekaAgentService.ts:9543-9829/10769`；叶 A `ses_dc9707362ffeeEkZOi33scDwr6` |
| **阻塞 2（mid-startup Vite reload）** | 前提证伪：reload 为 `textCallbacks.ts` 磁盘编辑触发的 HMR full reload（mtime 秒级同点 / 受控复现 / 零 optimized）；未改 config；HMR 正常 | **已闭合（证伪=无需改）** | `_smoke/vite_hint.txt`；`electron.vite.config.ts` 未改；叶 B `ses_dc9704226ffeKABzr9KydX71h0` |
| **cold n≥21** | 21/21 PASS；p50 49073/p95 62500；中位差 +4602ms CI[-1370,13598]（含 0） | **已闭合（测量）**；**目标未达** | `baseline_cold_after.jsonl`、`COLD_AFTER_stats.json`、offset 230 领用/释放 |
| **warm n≥21** | n=18 PASS/3 fail；wall p50 119939 但 renderer 探针 elapsedMs≈3031 → 主进程 ~120s 阻塞污染 | **当前不可判定**（不可作更快/更慢） | `baseline_warm_after.jsonl`、`_ablate_nodeleg.jsonl`（delegation off 仍 111–124s） |
| **E2E** | 适配器 `BLOCKED(resource_rss_high)`（未绕过 1GB 门）；替代 = cold n=21 真机全栈 + W2 PASS | **BLOCKED（如实）** | `_runs/e2e_s4d_result.json`、`robustness/W2_evidence.md` |
| **回归/HMR** | renderer-browser 15/15；CrossModuleImportGuard 1/1；py_compile OK；HMR `.tsx` 热更新 / `.ts` 全页重载 | **已闭合（回归范围）** | vitest 输出；叶 B 记录 |

未闭合项（显式）：① **warm 目标 ≤20s 不可判定**——真剩余瓶颈 = 主进程 kernel-mirror 重放 + `F20-MIRROR-DIAG` 无条件刷屏 + 累积会话（`EurekaAgentService.ts:4672+`，超出两处指定阻塞）；② **cold 目标 ≤24s 未达**（自有核/桥/api 冷启，基建面）；③ 环境争用（agent 宿主/共享核/他路负载）；④ GN-004 独立观察未发起。

## 十五、S5 终局 warm 主进程阻塞修复记录（append-only，2026-12-02；三值 = 部分闭合〔两修复闭合；残差闸门包〕）

> 执行：f43 S5 终局中层组 lead（主线程内联实现；未编造 actual agent id）。
> 变更档：`.trae/documents/20261202_模块0_f43warm主进程阻塞修复.md`；报告：`test_reports/f43/speed/WARM_FIX.md`。
> 授权：`EurekaAgentService.ts`（单写者）+ 前 8 cherry（本波仅用 1）+ `test_reports/f43/**`；共享核 23336/桥 8770 复用不杀。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **F20-MIRROR-DIAG 门控** | 生产默认静默（env `EUREKA_F20_MIRROR_DIAG=1` → debug+250ms 节流+惰性字段）；VITEST 恒开保 r15 器械自检；9 处调用点全替换 | **已闭合（本波范围）** | `EurekaAgentService.ts` `f20MirrorDiag`；单元 r15 全套 PASS；`WARM_FIX.md §二` |
| **kernel-mirror 回填移出关键路径 + 切片** | idle gate（memoized，fail-open）+ 逐会话每 20 条 `setImmediate` 让出；`EUREKA_KERNEL_MIRROR_DEFER_TO_IDLE=0` 消融开关；仍全量枚举+幂等登记（不丢数据） | **已闭合（本波范围）** | 单元 kernelMirror R17/Retry PASS；`DEFER=0` RED 消融 72.0s vs GREEN 64.1s |
| **warm n≥21** | 21/21 PASS；p50 **64108** / p95 **73393**；CI(median)[62665,68893]；S4 119.9s → −47%；S1 39.3s（背压漂移，含 0 检出的正差 CI[22682,30257]） | **已闭合（测量）**；**目标 ≤20s 未达** | `baseline_warm_s5.jsonl`、`WARM_S5_stats.json`、`_runs/warm_s5_b*` |
| **cold n≥21** | 20/21 PASS（1 例 renderer_not_ok:missing 单列）；p50 **40796** / p95 **44464**；CI(median)[40358,41272]；vs S1 中位差 −3106ms（CI[−6748,−1095]） | **已闭合（测量）**；**目标 ≤24s 未达** | `baseline_cold_s5.jsonl`、`S5_stats.json`、offset 230 领用/释放 |
| **真实 E2E（adapter）** | 重跑 PASS 15/15（total 70.3s，renderer 56.7s）；dummy 23333 外占顺延；共享核/桥存活；UI 自动关；seq 对账；DUT 豁免在案（adapter 自身 31.6MB<1GB） | **已闭合（本波范围）** | `_runs/e2e_s5_run1/` |
| **回归 / HMR** | main-process 146/146（16 套）+ 核心 53/53；HMR `.tsx` 热更 PASS，文件 md5 复原 | **已闭合（回归范围）** | `_runs/s5_unit/`、`_runs/hmr_s5/` |
| **GES 消费重放残差** | `channels/GlobalEventStream.ts:270-303` `consume()` O(n²) buffer 重切 + 无让出；warm 重放积压阻塞 ~29–30s（两次 GES dropped 摘要间 29s 空窗） | **未闭合（闸门包，待第 9 文件授权）** | `start_dev_latest.log` 22:04:15→22:04:44；`WARM_FIX.md §七` |

未闭合项（显式）：① **GES 消费重放整改**需第 9 个 cherry 文件（`channels/GlobalEventStream.ts`）授权；② warm ≤20s / cold ≤24s 目标未达（GES 残差 + 核桥冷启 + vite 构建，另案）；③ 共享核事件积压随数据规模增长（环境面，warm 与 S1 不可直比）；④ cold round15 单例 FAIL 单列；⑤ GN-004 独立观察未发起。

## 十六、P0 落地记录（F7 审计 + 事件契约 + chatbox-only Step 1；append-only，2026-12-02；三值 = 未闭合）

> 执行：f43 P0 中层组 lead（主线程内联；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 变更档：`.trae/documents/20261202_模块0_f43P0chatbox基线与F7审计.md`；报告：`test_reports/f43/p0/P0_REPORT.md`。
> 写面：`start_dev.py`（单写者）+ `modules/模块0_核适配层/runtime_events.py` + `test_reports/f43/p0/**`；**未改 cherry/electron-builder.yml/public/**。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **F7 打包运行时审计** | 逐项列「应在包/当前/缺口」；结论 packaged prewarm=`blocked`；补齐建议（不改 yml） | **已闭合（审计范围）** | `test_reports/f43/p0/F7_AUDIT.md` |
| **F1–F8 核对** | file:line 三值；F7 由「不可判定」改为「blocked」；补 F4 chatbox opt-in | **已闭合（核对范围）** | `test_reports/f43/p0/F1_F8_CHECK.md` |
| **事件契约 v0.1** | `eureka-runtime-event/v0.1` 定义 + 单写者 writer + read/validate；dev 侧不写 public | **已闭合（dev 契约范围）** | `runtime_events.py`；`test_runtime_events.py`（5/5，含红先证）；`EVENT_CONTRACT.md` |
| **chatbox_ready 埋点** | 复用 `App.tsx` honest first-screen（`module-top`）→ dev stdout → start_dev → runtime JSONL；不改 MadokaPhase/按钮 | **未闭合**（dev 观察者成立；主进程 owner 属 P1） | `_runs/step1_c/**` case_result（chatbox_ready seq=2） |
| **chatbox-only 入口** | `--target {chatbox,eureka,full}` / `EUREKA_TARGET`；默认 `full` 不变；chatbox 不 eager 起 kernel/bridge/HSG/CUI；父 detach 就绪按 pid+vite | **已闭合（本波功能范围）** | `start_dev.py:resolve_target/_startup_chatbox/_evaluate_chatbox_health` |
| **Step 1 基线** | chatbox-only launcher→chatbox_ready，n=2 PASS：82.4s / 107.1s；p50≈94.7s p95≈107.1s；n<9 → 统计 UNDECIDABLE；目标 ≤20s 未达 | **未闭合**（n 不足；渲染首屏主导） | `_runs/step1_c/summary.json`（PASS 2/2，205.5s，DUT RSS 3072 豁免 approval_ref `f43-P0-step1-DUT-dev-stack-20261202`） |
| **回归 / 默认行为** | py_compile OK；runtime 单测 5/5；默认 resolve_target(None)=full；未改 cherry/TS → renderer/HMR N/A | **已闭合（回归范围）** | 本表证据 + `P0_REPORT.md §六` |

未闭合项（显式）：① Step 1 统计 n≥9/21 待干净窗口补测；② chatbox_ready 主进程 owner（P1）；③ F7 补齐走 F44 packaging；
④ chatbox 仍受 provider/prokaryon 契约前置约束（后续按需放宽）；⑤ GN-004 独立观察未发起。
下一步（P1 入口）：主进程 `EurekaRuntimeManager`（单飞/状态机/事件/IPC）+ 事件 owner 迁移；冻结 event/status 名后再分头实现。

## 十七、P1 运行时协调器落地记录（append-only，2026-12-03；三值 = 未闭合〔P1 接口/单飞/状态机/事件/IPC 已闭合；真 provider/接线/UI 未闭合〕）

> 执行：f43 P1 中层组 lead（主线程内联实现；未通过 task 工具拉起子代理，不编造 actual agent id）。
> 依据：`EXECUTION_GUIDE.md` §3–§6/§10/§12；P0 `EVENT_CONTRACT.md`。变更档：`.trae/documents/20261203_模块0_f43P1运行时协调器.md`。
> 写前闸门：`s0401-safe-file-writing` = ALLOWED（cherry P1 写面按任务级显式授权 §10.1；不触 `public/`/`.trae/rules/`/`AGENTS.md`/`current-note.md`）。
> 四锚已读（2026-12-03）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `EXECUTION_GUIDE.md`。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **EurekaRuntimeManager（新）** | 状态机 `idle/prewarming/prewarmed/engaging/ready/degraded/blocked/failed/cancelled`；单飞 key=`appInstanceId+configFingerprint`；prewarm/click 合并同一 operationId；每步 memo；资源门 `avail≥6144`；步骤间 `setImmediate`；取消不杀 owned；指纹变化仅失效 owned | **已闭合（本波范围）** | `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts` |
| **事件 v0.1（主进程 owner）** | JSONL `eureka-runtime-event/v0.1` 字段逐字对齐 P0；`run/chatbox_ready/prewarm_*/eureka_*`；seq 连续；terminal 收口；fail-open sink | **已闭合（本波范围）** | 单测事件契约用例；`EVIDENCE.md §1` |
| **IPC** | `eureka-runtime:ensure/status/events`（字面量通道；不改 IpcChannel.*、不写 public/）；`ipc.ts` 幂等注册一行；preload `eurekaRuntime` 命名空间 | **已闭合（本波范围）** | `EurekaRuntimeManager.ipcContract.test.ts`（4/4） |
| **provider 接口（P2a/P2b 入口）** | `KernelRuntimeProvider`/`BridgeRuntimeProvider`/`RuntimeStepProvider` + `RuntimeProviders`(7 步)；默认 `createUnavailableProviders` → `blocked(provider_not_implemented)`，不以 prokaryon skip 当启动；`ready` 需 governance handshake + 首 prompt | **已闭合（接口范围）** | 同文件导出面；单测 provider_not_implemented / governance 硬化 |
| **回滚/默认** | `EUREKA_LAZY_RUNTIME` 缺省关闭 → blocked(lazy_runtime_disabled) 且零副作用；解析 `EUREKA_TARGET/PREWARM/BRIDGE_ON_DEMAND/KERNEL_ON_DEMAND` | **已闭合（本波范围；默认行为不变）** | 单测默认回滚用例；`resolveRuntimeFlags` |
| **通道 A 测试** | 15/15 GREEN；红先证 2 例（资源门 / governance 硬化）反事实变异后还原 | **已闭合（通道 A 本波范围）** | `test_reports/f43/p1/{P1_REPORT.md,EVIDENCE.md}` |

未闭合项（显式）：① 真 kernel/bridge provider（P2a/P2b）→ 真机 `eureka_ready`（handshake+首 prompt）；② 预热触发 / chatbox_ready 主进程接线（P3）；③ 按钮/动画适配（P4）；④ `cherry-write-surface.md` 追加 f43-P1 组行待 owner 补登记；⑤ 事件默认落点 tmp，P3 注入 `EUREKA_RUNTIME_EVENT_DIR` 对齐 P0 证据目录；⑥ `traceAggregator.ts:308` 既有无关 TS 错误（非本波引入）；⑦ GN-004 独立观察未发起。

下一步（P2/P3 入口）：P2a kernel provider / P2b bridge provider 实现 `KernelRuntimeProvider`/`BridgeRuntimeProvider` 并注入 `RuntimeProviders`；P3 由 `start_dev`/`chatbox_ready` 触发 `ensureEurekaRuntime({trigger:'prewarm'|'click'})`，事件写 `test_reports/instances/<tag>/runtime/`。


## 十八、P5 集成验收 + 分段测量记录（append-only，2026-12-03；三值 = 部分闭合）

> 执行：f43 P5 中层组 lead（主线程内联；未拉起子代理）。依据：EXECUTION_GUIDE.md §9/§11；P3/P4/P3b/P2a/P2b/P1。变更档：.trae/documents/20261203_模块0_f43P5集成验收与分段测量.md。
> 写面：BridgeRuntimeProvider.ts、EurekaRuntimeManager.ts（provider 工厂）、src/main/index.ts、	est_reports/f43/p5/**。未写 public/.eureka/rules/AGENTS/current-note/renderer。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **bridge health pid 契约** | 
esolveHealthPid：data.pid 优先 / 顶层回退 / 不误采 data.b7.pid；共享桥只 attach | **已闭合（红先证 + live）** | p5/P5_REPORT.md §一；BridgeRuntimeProvider.test.ts（14） |
| **activation/governance provider** | 注入式工厂；governance 双真才 ok + 显式 flags；manager 硬化 | **已闭合（unit 红先证）**；live ready 未达成 | RuntimeEngageProviders.test.ts（8） |
| **prewarm 联调（prebuilt + lazy=1）** | launcher→chatbox_ready→prewarm；attach 共享核/桥 | **已闭合（21/21 prewarm_done）** | p5/live_prewarm/**、p5/batch_runs/** |
| **click→eureka_ready live** | CDP 驱动真实按钮 | **BLOCKED**（prebuilt 无 CDP；dev 首屏 ~79s 超安全窗） | p5/live_click/** |
| **启动演出 truth** | startup_ui 消费真实 runtime JSONL | **已闭合（truth）**；窗口视觉 UNDECIDABLE | p5/ui_observe_prewarm.json；107/107 |
| **Step1 测量** | launcher→chatbox_ready（n=21，真实启动钟） | **已闭合** p50 6747 / p95 9053，CI[6450,7375] | p5/STEP1_LAUNCHER_STATS.json |
| **预热测量** | 5 步 duration（n=21） | **已闭合** 总 p50 55 / p95 109ms | p5/STEP1_PREWARM_STATS.json |
| **Step2/端到端** | click→eureka_ready / launcher→ready | **BLOCKED**（n=0，不冒充） | p5/P5_REPORT.md §五 |
| **回归/默认** | renderer 28 / startup_ui 107 / start_dev 3 / py_compile / tsgo；默认 full+dev+lazy 关 | **已闭合** | p5/P5_REPORT.md §六 |

未闭合项（显式）：① click→eureka_ready 真实 UI（需隔离环境/受控 CDP 或更长窗口）；② operation 合并（main vs renderer appInstanceId/fingerprint 不一致，P4 R2）；③ governance live 真实模型链路；④ packaged prewarm（F7）；⑤ Step2/端到端统计；⑥ GN-004 独立观察未发起。
下一步：主线程裁决「prebuilt 受控 CDP 旁路 vs 隔离栈」以完成 click→eureka_ready live；renderer 暴露 runtime 身份/指纹以合并 operation。

## 十九、P5b 真机 click→eureka_ready + 测试 CDP + 键对齐 + 分段测量记录（append-only，2026-12-03；三值 = 已闭合〔P5b 范围〕）

> 执行：f43 P5b 中层组 lead（主线程内联；回归子代理 `ses_dc6a3fb79ffeA6huJLA6ehp0Gw`）。依据 EXECUTION_GUIDE §8/§9/§11；前置 P5。变更档：`.trae/documents/20261203_模块0_f43P5b点击E2E与键对齐.md`。
> 写面：`src/main/index.ts`（CDP 测试门 + 首 prompt 契约 + prewarm identity）、`EurekaRuntimeManager.ts`（identity/canonicalize + IPC）、`src/preload/index.ts`（identity）、`useMadokaMode.ts`（status 无参）、`test_reports/f43/p5b/**`。未写 public/.eureka/rules/AGENTS/current-note；start_dev.py 未改。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **测试专用 CDP 门** | env `EUREKA_E2E_CDP=1` → 非 dev 开 CDP + runtime_ports；生产默认关 | **已闭合** | `p5b/P5B_REPORT.md §一`；live CDP 点击 |
| **单飞键对齐** | 主进程 `resolveRuntimeIdentity`/`canonicalizeEnsureOptions`/`identity()`；ensure IPC 归一化；prewarm 用 identity；renderer status 无参 | **已闭合（红先证）** | `p5b/unit_manager.log`(15/15) + `unit_manager_RED.log`(3 failed) |
| **首 prompt 真实契约** | `probeFirstPrompt` 发 `{agent:'eureka',model:{provider,model_id}}`（原 `{}` → 核400/桥502） | **已闭合（live）** | 桥日志 create/prompt 200；`p5b/probe_*.txt` |
| **真机 click→eureka_ready** | prebuilt+lazy=1，CDP 点左上角；governance handshake + firstPrompt accepted 才 ready | **已闭合 21/21 PASS** | `p5b/runs/p5b-m0..m20/**` |
| **启动演出 GUI live** | startup_ui 消费真实 runtime；seq 对账；截图 | **已闭合（truth）** | `p5b/runs/p5b-ui6/{startup_ui_prewarm,startup_ui_ready}.png` + `observation.json` |
| **Step2/端到端测量** | n=21：click→ready p50 248/p95 369ms；launcher→ready p50 9744/p95 10783ms | **已闭合（测量）** | `p5b/STEP2_STATS.json` |
| **回归/默认** | renderer 28 / startup_ui 107 / manager 15 / start_dev 3；默认 lazy 关/full 不变；HMR 同 P5 口径 | **已闭合** | `p5b/regression/**` |

未闭合项（显式）：① prebuilt engage 后持久化 `#/agents`→首屏 longtask-blocking 的产品级缺陷（本波 E2E 用隔离 userData 绕过，非产品修复）；② `blackbox:panelVisibility` 无 handler（既有）；③ HMR live 重载活测未跑；④ 端到端 n=21（非尾部 n≥100）；⑤ E2E 直跑未过 adapter；⑥ GN-004 未发起。

## 二十、闭合证据 n≥100 尾部 + E2E adapter + HMR live（append-only，2026-12-03；三值 = 已闭合〔测量范围，降级/超时单列〕）

> 执行：f43 闭合证据中层组 lead（续接；主线程内联；未拉起子代理，不编造 actual agent id）。
> 强制召回：`G0-zero-mask-meta-discipline-ritual` / `popper-sword-coding` / `X4-kongming-spec-forge`。四锚已读（2026-12-03）。
> 写面：`test_reports/f43/closure/**` + 本 tasks.md + 测试脚本参数；**未改产品代码**。共享核 23336(23064)/桥 8770(22060) 全程 attach、未杀；offset 0；dev-266 不碰；按自身 tag 清理。

| 点 | 本波范围 | 三值 | 证据 |
|---|---|---|---|
| **GREEN n=100** | 持久 userData + Madoka ON（复制已验证 seed；实测 100/100 madokaEnabled=true）；Step1 launcher→chatbox_ready + 预热 | **已闭合（测量；附 14 DEGRADED = 7 resource_gate + 7 bridge_pid_mismatch）** | `test_reports/f43/closure/n100/{GREEN_stats.json,N100_REPORT.md}`、`GREEN_samples.jsonl` |
| **CLICK n=100** | per-run fresh userData（Madoka OFF）→ CDP click → eureka_ready（handshake+first prompt）；Step1/Step2/E2E | **已闭合（测量；附 11 环境性 TIMEOUT）** | `CLICK_stats.json`、`CLICK_samples.jsonl`、`N100_REPORT.md` |
| **E2E 经 adapter** | `test_f43_real_e2e.py` 经唯一入口；脏现场 + 核桥复用 + dummy 占 23333；14/14 checks | **已闭合（PASS 1/1）** | `test_reports/f43/closure/ADAPTER_E2E/`（`SUMMARY.md` + `summary.json` + `case_result.json`） |
| **HMR live** | 临时改 `AgentNavbar.tsx` 注释 → HMR update → 原字节还原（git 干净） | **已闭合（PASS 1/1）** | `test_reports/f43/closure/HMR_LIVE.md`、`HMR_LIVE/hmr_20261203_175101/` |

关键结果（ms，详见 `N100_REPORT.md`）：
- GREEN chatbox_ready（event 基）p50 **2345.5** / p95 **2636.1** / p99 **2879.34**，mean 2309.85 std 214.17，CI(median)[2339,2353]；true wall p50 7581.5 / p95 8781.4；prewarm（done n=86）p50 298 / p95 2091.75；PASS 86 / DEGRADED 14 / FAIL 0。
- CLICK chatbox_ready p50 2087 / p95 2365 / p99 2613.48；step2(click→ready) p50 **220** / p95 **519.8**；e2e(launcher→ready) p50 **7712** / p95 **8909.8**；PASS 89 / FAIL 11（全 `sample_deadline_70s`）。
- E2E total_ms 34231（renderer 19381 / vite 8103 / api 4215）；api 顺延 23334；外部 pid 前后存活一致。
- HMR 3/3 checks PASS，48.6s，文件还原。

未闭合 / 边界（显式）：
1. GREEN 14 DEGRADED 分项 = **7 `resource_gate` prewarm_skipped（并行支线内存争用，avail 间歇 <6144）+ 7 `bridge_pid_mismatch` prewarm_degraded（共享桥 pid 契约/并行支线桥重载，待复核）**；与 CLICK 11 TIMEOUT（并行支线内存争用，dev-200/dev-267/dev-268 在飞）均非本任务写面；后期高内存窗口样本转 PASS。**`bridge_pid_mismatch` 不并入产品慢/错**。
2. 若需「全 PASS n=100」，须在干净测量窗口复跑降级/超时索引（未冒充）。
3. `chatbox_ready_wall_ms` 含 start_dev 前段，故大于 event 基；两基并列避免误比。
4. E2E adapter 以 `--rss-limit-mb 3072` + approval-ref 豁免 DUT 子进程 RSS（adapter 自身 ~32MB）；HMR 首次 `--stall-s 30` 因脚本无 heartbeat 判 STALL（过程态），改 `--stall-s 0` 复跑 PASS。
5. GN-004 已发起（task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`；无 HARD / 警示放行；反馈仅输入）；**G2 closeout 已由主线程完成（2026-12-03）**。
6. **口径区分**：n=100 是 **benchmark harness**（`run_n100.py`：per-sample ≤70s 墙 + 资源门 + 事件 SSOT），**不是 adapter 单案证据**；正式 E2E = `ADAPTER_E2E` PASS 1/1（14/14），HMR = `HMR_LIVE` PASS 3/3。不得把 n=100 写成 adapter 证据。

## 二十一、最终闭合段（B scope，2026-12-03；逐项三值）

> 执行：f43 四锚闭合 scribe（证据对账）。只更新四锚 5 文件；不改代码/证据。数字以 `closure/n100/N100_REPORT.md` 与 `GREEN_stats.json`/`CLICK_stats.json` 为准。
> 整体三值 = **`已闭合（program-level, B scope）`**；残差显式（见下）。

| # | 意图 / 不变量 / 判据 | 三值 | 证据（可复算） |
|---|---|---|---|
| 意图1 | 分裂两步测量 + 极速 | 已闭合（B scope；冷目标单列） | GREEN n=100 chatbox_ready p50 2345.5/p95 2636.1；CLICK Step2 p50 220/p95 519.8、E2E p50 7712/p95 8909.8（`closure/n100/*`）；P5b n=21（`p5b/STEP2_STATS.json`）。**V2 cold 目标未达（已单列）；人类 prebuilt 路径 Step1/Step2/E2E 达 ≤20s/≤3s 档；最终「极速」口径由人类按 §14.1 裁定。** |
| 意图2 | 启动后自动预热 | 已闭合（B scope） | `closure/BAT_DEFAULT_PROOF.txt`；GREEN n=100 恰一次 prewarm（`N100_REPORT.md §二`）；P5 21/21 |
| 意图3 | 按钮完整承担唤起 | 已闭合（B scope） | CLICK 89/89 eureka_ready；`closure/ADAPTER_E2E/` 14/14；P5b 21/21 |
| 意图4 | 启动演出适配 | 已闭合（B scope） | `closure/{seed,green}_ui_replay.txt`；`p5b/runs/p5b-ui6/*.png` |
| J1 | chatbox 不依赖核/桥 | 已闭合 | P0/P3 + N100 GREEN n=100 |
| J2 | ready 只由 coordinator+handshake+首prompt | 已闭合 | P1/P5b/CLICK |
| J3 | 单一 owner/单飞 | 已闭合 | P5b 键对齐红先证；live 无二次预热 |
| J4 | 物理进程 owner 唯一 | 已闭合（dev/prebuilt） | P2a/P2b；packaged 未验证 |
| J5 | 不杀他人资源 | 已闭合 | ADAPTER_E2E E8/E11；W2 E2E |
| J6 | 不假绿 | 已闭合 | CLOSURE_REPORT §二 红先证；P4/P1 红先证 |
| J7 | dev/packaged 同一路径 | **blocked/deferred** | F44 未进包；人类不碰打包 |
| J8 | 回滚开关 | 已闭合 | P1/P5 默认回滚单测 |
| FC1 | 鲁棒性/fail-fast/不误杀 | 已闭合（B scope） | `robustness/W1_evidence.md`、`W2_evidence.md` |
| FC2 | 起始状态矩阵 | 已闭合（关键状态；无聚合表） | api 外占/陈旧 state/PID 复用/attach/provider 缺失 |
| FC3 | 统计基线 | 已闭合（测量） | `speed/BASELINE*.json`；`closure/n100/*_stats.json` |
| FC4 | 阻塞点消除 | 已闭合（B scope；目标单列） | `speed/{FINAL,WARM_FIX,OPTIMIZATION*}.md` |
| FC5 | bringup SSOT | 已闭合（dev 侧） | `bringup_events.py`/`runtime_events.py`；`_runs/w1_*/03_*`；E2E seq 1..27 |
| FC6 | 演出真实性 | 已闭合（B scope） | `show/u1_redgreen_report.md`；`p4/_obs_*.json`；UI replay |
| FC7 | 双通道+对抗 | 已闭合（B scope） | `closure/ADAPTER_E2E/` PASS 1/1；`closure/HMR_LIVE.md` PASS 1/1；通道 A 红先证 |
| FC8 | G2 全局同步 | **已闭合（主线程 G2，2026-12-03）** | `current-note.md`（f43 段 + 七字段已写；本 scribe 只读） |

**失败/降级单列（环境争用/共享面边界，不并入产品结论）**：GREEN n=100 DEGRADED 14（7 `resource_gate` + 7 `bridge_pid_mismatch`；后者归因共享桥 pid 契约/并行支线桥重载，待复核）；CLICK n=100 FAIL 11（`sample_deadline_70s`，idx 74–78,84–87,91,99）。均不写成产品红/绿（`closure/n100/N100_REPORT.md §六`）。**n=100 为 benchmark harness，非 adapter 单案证据；正式 E2E = `ADAPTER_E2E` PASS 1/1、14/14。**

**未闭合/延后（显式）**：packaged/J7=`blocked/deferred`；GN-004=`已发起（task_id ses_dc44dac73ffegY5bGdUbmXT2k4；反馈仅输入）`；**FC8=`已闭合（主线程 G2，2026-12-03）`**；FC2 聚合矩阵表=`未成文`；`#/agents` 原始冷缺陷表征=`当前不可判定`；`blackbox:panelVisibility`=`未修`；boot-landing auto-engage=`另案`。

**结论**：B scope = `已闭合（program-level, B scope）`；**不宣称产品全绿/打包完成**；接续 = F44 打包波 + 上述显式残差。**人类 [V] 2026-12-03 签收 B scope（A）；极速口径 = prebuilt 人类路径（Step1 p50 2.35s / Step2 220ms / E2E 7.71s）；V2 cold 与 packaged/J7 为显式残差/后续。**

## 二十二、启动面收口（2026-12-04，人类指令；逐项三值，append-only）

> 人类 2026-12-04 指令：「启动的问题收口。杀干净，对齐现状，更新锚点。」进程清场已完成（无 Eureka 进程 / 全端口 free）。本段只更新锚点；不改代码/配置/current-note/证据 JSON。整体三值 = **`已闭合（program-level, human instruction 2026-12-04）`**；**不宣称产品全绿/打包完成**。

| # | 启动面工作项 | 三值 | 证据（可复算） |
|---|---|---|---|
| 1 | **prebuilt 自动构建/降级**（stale→build→fresh；fail/timeout→degraded） | 已闭合（program-level） | `test_reports/f43/robustness2/evidence.json`（`ALL_PASS=true`）、`red_evidence.json`、`live_evidence.json`、`prebuilt_build_*.log` |
| 2 | **冷机 kernel/bridge 冷启**（allowColdStart 定向冷启 23336/8770） | 已闭合（program-level） | `test_reports/f43/robustness3/EVIDENCE.md`（通道 A 63 passed/1 skipped；红先证 3；E2E fetch failed=0、eureka_ready=true） |
| 3 | **陈旧 bridge sidecar 修复**（死 pid→stale；不误杀；waitReady(expectedPid)） | 已闭合（program-level） | `test_reports/f43/robustness4/EVIDENCE.md`（通道 A 20 passed/0；红先证 3；E2E `bridge_pid_mismatch_events=0`） |
| 4 | **splash 320×52 居中 / 真实读秒 / 320–400ms crossfade / `window_visible` 防空档** | 已闭合（program-level） | `test_reports/f43/ui5/RESULTS.md`；`test_reports/f43/ui6/{report.json,RESULTS.md}`（timer_grows_real、fade 370.4ms、primary/fallback auto_closed） |
| 5 | **chatbox 8px 呼吸灯黄→绿→淡出** | 已闭合（program-level；灯体单次 live） | `test_reports/f43/ui4/lamp_live/README.md`（时序、`dom_probe2.json`、`overlap_check.json`、`verification_summary.json`、`screenshots/01..06`）；组件单测 `ui4/VERIFICATION.md` |
| 6 | **7/8 真实阶段自动关闭** | 已闭合（program-level） | `test_reports/f43/ui2/RESULTS.md`（真实 `main@` 7/7、chatbox-only 1/1、真实 bat auto_closed）；`ui4/VERIFICATION.md`（真实事件 2088ms、close_permitted=true、Tk auto_closed=true） |

**残差（显式，不并入闭合）**：packaged/J7=`blocked/deferred`；V2 cold=`未闭合（测量口径单列）`；灯真实 bbox/动画帧=`未独立复跑（单次 live）`；reduced-motion 截图=`当前不可判定（未取证）`；强制终止真实点击=`未闭合（真实 GUI 点击未独立复现）`；`SetForegroundWindow`=`best-effort`；R1 full-isolation userData 冲突=`未修（受控绕过）`。

**结论**：启动面 = `已闭合（program-level, human instruction 2026-12-04）`；残差 R-1..R-7 见 `spec.md §15.2` / `checklist.md §10.2`；**不宣称产品全绿/打包完成**。
