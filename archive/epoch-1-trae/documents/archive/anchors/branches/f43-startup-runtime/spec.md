# `f43-startup-runtime` · 定形面（spec.md）— program-level closed (B scope)

> **状态**：`program-level closed (B scope)`（2026-12-03）。B scope = **治理/证据完全闭合，不碰打包构建**（人类指示）。本文件为定形面；闭合证据见 §十四，数字以 `test_reports/f43/closure/n100/N100_REPORT.md` 与 `GREEN_stats.json`/`CLICK_stats.json` 为准。**不宣称「产品全绿」或「打包完成」**，显式残差见 §十四.3。
> **锚位**：四锚之「定形面」（定形 = 本文件 / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`）；另配 `note.md`（三段交接）。
> **读者**：验证者、人类、独立审查方。
> **生命周期**：基线（少变）；后续追加批 append-only，不覆写已闭合结论。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `f43-startup-runtime` |
| 支线类型 | **开发侧工程支线**（改 `start_dev.py` / 根级启动 bat / 未来打包启动屏） |
| 分级 | **L2**（Q2 跨分支共享面明确为「是」；Q3 触碰共享核/桥与人类双击入口，明确为「是」；跨会话） |
| 版本 | `v2-program-level-closed-B` |
| 建立日期 | `2026-12-02`；闭合日期 `2026-12-03` |
| 三值状态 | **已闭合（program-level, B scope）**；J7/packaged = `blocked/deferred`，GN-004 = `已发起`（见 §十四） |
| 规划执行者 | f43 规划锻造叶（subagent）；收口 = f43 四锚闭合 scribe（证据对账） |
| 独立审查 | **已发起（task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`；无 HARD / 警示放行）**——本 B scope 闭合为执行者+证据侧 program-level；GN-004 反馈仅作输入、不发放「通过」 |
| 人类 [V] | 已选定 **B 治理/证据完全闭合（不碰打包）**；V1 演出载体=A（P4/P5b 已落）、V2 性能目标（B scope 只报测量值，不重立阈值）、V3 端口策略=既有自然方案、V4 事件帧保持 dev 草案（未入 public） |

### 〇.1 本支线四锚落点偏差与理由（强制登记）

- **偏差**：本支线四锚落 `.trae/specs/f43-startup-runtime/`，**不落** X4 skill 默认的 `.eureka/specs/`，也**不走** Homura 固定到 `.eureka/.anchors/specs/`。
- **理由**：f43 是**开发侧工程支线**（改 `start_dev.py`、根级 `启动Eureka座签活测.bat`、dev 启动链路与 dev bat 演出），不是 eureka 产品侧规划链任务。按 `AGENTS.md §4.3` 任务级锚点唯一落点 = `.trae/specs/<task-slug>/`；`.eureka/specs/` 属产品侧规划（f25/f29）写面。故本支线四锚（含 `topology.md`）= 开发侧四锚，审查/固定沿用开发侧规矩，不套用 `.eureka/.anchors` 固定。
- **不豁免**：四锚齐备（本文件 + topology + tasks + checklist + note）、三值逐点、判据↔证据映射、假设/重开条件、`topology.md` 结构面，均照常强制。

## 一、Why（目的与价值）

- **目的**：把「人类双击 `启动Eureka座签活测.bat` 就能稳定、快速、有演出地拉起整套 Eureka Agent」变成可复现、可诊断、可验收的启动运行时——在同一改动里同时解决**鲁棒性**（任意起始状态可启动/可诊断，绝不误杀外部 Cherry/共享核/共享桥）、**极速启动**（统计基线 + 消除阻塞点）与**启动实时演出**（真实阶段驱动的动画 + 播报，无假进度）。
- **价值判据**（可验收，非形容词）：
  1. 给定任意枚举起始状态（见 §三 FC2 矩阵），启动要么在**任何 spawn 之前**失败且给出**可行动**理由，要么成功；全程**不杀**外部 Cherry、共享核、共享桥。以 MDLT 注入用例逐条机判。
  2. 建立冷/热分阶段统计基线（n≥21，p50/p95），并给出「阻塞点消除前后」的可比测量；性能目标值由人类 `[V]` 裁决。
  3. 启动演出显示的每个阶段都在 bringup 事件流中有对应真实事件（seq 可对账），端到端验证器证明「显示序列 == 事件序列」，dev bat 路径机判通过。

## 二、不变量（基线，少变）

| # | 不变量 | 理由（为什么不能被便利性侵蚀） |
|---|---|---|
| J1 | **绝不杀外部 Cherry / 共享核 / 共享桥**：清场只按本实例 PID 树 / 本实例端口 owner 精确定位；禁按名、禁按端口模糊杀。 | 误杀外部 Cherry（如 `D:\Cherry测试房\Cherry Studio\Cherry Studio.exe` pid 22768）或共享核（该核承载 agent 宿主 + 全部支线会话）会造成不可逆的全局中断；AGENTS §4.15 N-A 明令禁止。 |
| J2 | **fail-fast 前置化**：端口/状态/provider/占用判定必须在**任何 kernel/bridge/dev spawn 之前**完成；不得先拉核+桥再失败。 | 事故实证：+48s 才在 `start_dev.py:4521-4534` 失败，且此时核(23336)+桥(8770) 已在跑，留下脏现场。失败半径必须在 spawn 前收敛为零。 |
| J3 | **启动演出单一真相源**：一切演出内容必须由真实 bringup 事件流驱动（`seq` 可对账）；**禁止假进度**、禁止预先编造的阶段动画。 | 演出若无真相源即退化为欺骗性 UI；端到端可验证（真实阶段 == UI 显示）是本支线成立底线。 |
| J4 | **超时/等待必须有界且可观测**：任何同步阻塞步骤有代码级时限与阶段事件；不得有静默 30s 级阻塞。 | `baselines` 自清理实测同步阻塞 30.1s（`start_dev.py:884,913-923`），是当前最大可消除阻塞点之一；无界/不可观测等待是长程启动呆滞根源。 |
| J5 | **交付前双通道全绿**：通道 A（单测/契约/红先证）+ 通道 B（MDLT 真机提示词注入）；缺通道 B = 计划不完整。 | AGENTS §4.10/§4.13；「代码在受控条件下对」不替代「真实运行路径上发生什么」。 |
| J6 | **契约落位不越权**：bringup 事件帧若跨入产品侧（打包 exe / 渲染层），其权威 schema 落 `public/schema/` 须走 s0601 + Geass，本规划态**只给草案形状、不写 public/**。 | AGENTS §4.12 + §4.5 + public/ 保护；DRAFT 不得越界写。 |
| J7 | **日志有界**：`start_dev_latest.log` 必须按 run 轮转 + 上限 + 保留策略；不得单文件无界增长。 | 实测 168MB（`test_reports/start_dev_latest.log`），诊断与 I/O 成本高，且掩盖本次失败定位。 |

### 2.1 [V] 价值判断节点（双重闸门：独立审查（作输入）+ 人类裁决）

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| **V1** | **演出载体三选一**：A 独立轻量启动窗口（Python/Tk 或等效，推荐候选）/ B bat 控制台 ANSI / C 集成 Cherry-Electron 启动屏。 | 进入 U 分支实现前 | 涉及不可逆的 UI 形态与资产归属（C 会牵动 cherry 写面）；须人类裁决。**本 DRAFT 不裁定。** |
| **V2** | **启动性能目标口径**：目标「到 ports_ready」还是「到 interactive」？冷/热分别目标 p50/p95 取多少？ | 基线跑完、进入 S 收口前 | 基线未出前目标值不可定；须人类裁决。**本 DRAFT 只立测量口径，不立目标数值。** |
| **V3** | **Robustness 端口占用策略**：外部占用 `api` 期望口时，采取 (a) 安全自动顺延（对齐 Cherry 原生 +1 顺延）还是 (b) fail-fast 提示换 offset/释放。 | 进入 R1 实现前 | 倾向 (a) 为主、(b) 为兜底（因需求要求「可启动」），但策略影响人类操作面 → 呈裁决/确认。**本 DRAFT 标为待测证 + 待确认，不擅自锁定。** |
| **V4** | **bringup 事件帧是否入 `public/schema/`**：仅 dev 侧（暂不冻结成产品契约）vs 即走 s0601 冻结。 | BES1 收口前 | 关系到是否触发契约冻结与下游适配；须人类裁决 + 走 s0601/Geass。 |

## 三、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| **FC1** | **鲁棒性/fail-fast/不误杀**：对起始状态矩阵每一项，启动要么在任意 spawn 前失败且给出可行动理由（含占用方身份 + 建议动作），要么成功；**全流程零误杀**（外部 Cherry/共享核/共享桥存活性前后不变）。 | R1, R2, R3 | 状态矩阵表 + MDLT 注入逐条记录 + 进程存活前后对照 |
| **FC2** | **任意起始状态矩阵覆盖**：外部占 23333 / 陈旧 state / 孤儿进程 / 核已跑或未跑 / 桥已跑或未跑 / provider 缺失 —— 每项有定义行为（成功/降级/失败）与通过案例。 | R2, R3 | 矩阵定义 + 逐项注入结果（PASS/FAIL/BLOCKED/UNDECIDABLE） |
| **FC3** | **统计基线建立**：冷/热 × 分阶段 × n≥21，记录 p50/p95，含到 `ports_ready` 与到 `interactive` 两口径；测量点来自 BES 事件流（或临时等价时间戳，标注来源）。 | S1（+ BES1/BES2 提供阶段边界） | `test_reports/f43/speed/baseline_*.json` + 复算脚本 |
| **FC4** | **阻塞点消除**：`baselines` 30s 同步阻塞移出关键路径；核/桥/dev 串行关键路径与重复构建/生成被识别并优化；日志有界。每项阻塞点附「改前/改后」可比测量；目标是否达标按 V2 裁决值判。 | S2, S3, S4, S5, S6 | 改前/改后分阶段表 + 差值 |
| **FC5** | **bringup 事件流（SSOT）成立**：真实阶段上发出结构化事件（含 `seq/phase/status/since_start_ms/detail/artifact`），有界、可读、被多消费者共用；无事件不成交付。 | BES1, BES2, BES3 | 事件 schema 草案 + 事件 JSONL 样例 + 消费方读取测试 |
| **FC6** | **演出真实性（无假进度）**：演出显示序列 == 事件流序列（`seq` 对账）；端到端验证器两跑（RED 反事实 / GREEN 正向）；dev bat 路径机判通过；打包 exe 路径登记为后续（若未落地须显式 `未闭合/当前不可判定`）。 | U1, U2, U3, U4 | 验证器两跑记录 + 显示↔事件对账表 |
| **FC7** | **双通道 + 对抗用例全绿**：通道 A + 通道 B + popper-sword 对抗（假就绪 / 静默失败 / 端口抢占 / 双写）逐条判据满足；正式执行经 `test_entry_adapter.py`（§4.13 唯一入口）。 | 全部（横切） | 适配器 run-scoped 证据目录 + 逐条四值判 |
| **FC8** | **G2 全局锚点同步**：任务 closeout 时由**主线程**更新 `current-note.md` 七字段（本叶/子代理只读）。 | 主线程（N-G2） | `current-note.md` 更新记录 + tasks.md closeout 行 |

> **判据粒度要求**：每条 FC 至少映射一个工作包；每个工作包至少承载一条 FC；FC7（双通道/对抗）、FC8（G2）为横切判据，横切全部工作包与主线程。

### 3.1 已核实输入事实（不得改写为已验证结论之外的东西）

> 以下为规划输入的事实基线（来自现场取证）；本 DRAFT 不新增「已验证」结论，未复核项一律标注为推断/待补。

| # | 事实 | 证据 |
|---|---|---|
| F-1 | 双击 bat 失败：`端口 [23333] 已被占用且无本实例健康状态——显式失败并保留现场`。 | `test_reports/start_dev_latest.log` 2026-12-02 13:23:35；`start_dev.py:4521-4534` |
| F-2 | 23333 被**外部独立安装 Cherry Studio**占用（`D:\Cherry测试房\Cherry Studio\Cherry Studio.exe`，pid 22768），非本工程进程。 | 现场取证（用户提供） |
| F-3 | 失败发生在核(23336)+桥(8770)已拉起后约 +48s（非 fail-fast）。 | 日志 13:23:20 核就绪 / 13:23:33 桥就绪 / 13:23:35 失败 |
| F-4 | `baselines` 自清理同步阻塞 30s，超时失败。 | 日志 13:23:17 `timed out after 30 seconds`；`start_dev.py:884,913-923` |
| F-5 | 端口预检在拉起核+桥之后（非 fail-fast），失败会留下核/桥在跑。 | 同 F-3；`start_dev.py:4506-4534` |
| F-6 | `start_dev_latest.log` 已 168MB，无按 run 轮转/上限。 | `test_reports/start_dev_latest.log` 大小 168,876,379 bytes |
| F-7 | 启动无实时演出/进度播报；人类只见静止窗口。 | 现场体感（用户） |
| F-8 | blackbox `BringupRecorder`（500ms bringup 帧、64 帧环）被用户点名为「启动语义不错」的**参照**，**非复刻目标**。 | `cherry-studio-v1.9/src/main/services/blackbox/export.ts:56-132,454-474` |
| F-9 | `start_dev.py:2548` 注入 `EUREKA_API_PORT`；端口谱 base 见 `port_spectrum.json`（api base 23333、offset/回退 20）。 | `start_dev.py:2548`；`cherry-studio-v1.9/src/main/apiServer/port_spectrum.json` |
| F-10 | STARTUP.md 记载当前交互可用基线 ~+32-36s；**尚无统计化基线**。 | `STARTUP.md:233-235` |
| F-11 | 真实阶段缝合点已存在（可挂事件）：`phase=preflight`(`:4156`) / kernel / bridge / `phase=dev`(`:4632`) / `phase=hsg`(`:4668`) / `端口全链路就绪`(`:4743`) / `ports_ready`(`:4762`) / `渲染层可交互`(`:4770`)。 | `start_dev.py` grep 结果 |

### 3.2 待补输入（recon 叶只读产出，**本 DRAFT 不等它们、不替它们写结论**）

- `test_reports/f43/recon/R1_port_robustness.md`（端口鲁棒性 recon，待补）
- `test_reports/f43/recon/R2_bringup_ui.md`（bringup 演出 recon，待补）
- 入案方式：两文件到位后由 BES1/S1/R2 在其产物中引用；若与本文 F-1..F-11 冲突，以现场复算为准并在 note 记差异。

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 端口谱（base/offset/回退） | `cherry-studio-v1.9/src/main/apiServer/port_spectrum.json` | 稳定（契约真相源） | 缺失 → fail-loud（阻断，不猜口） |
| 2 | 实例状态 `start_dev_state.json` / `runtime_ports*.json` | `test_reports/instances/<tag>/`、`test_reports/` | 波动（可能陈旧） | 陈旧 → 按 J1 只读判定、不复活；无法判定 → `当前不可判定` |
| 3 | provider 配置存在性 / key 存在性 | `~/.config/opencode/opencode.json`（或 `EUREKA_PROVIDER_CONFIG_PATH`） | 波动 | 缺失 → 默认 fail-closed（`FAILED(provider_absent)`），不打印/不落盘 key |
| 4 | 端口实际 owner | `netstat`/`psutil`/`Get-NetTCPConnection` | 波动 | psutil 不可用 → `owner_check=unavailable` → `degraded`，禁伪造 ready |
| 5 | recon 输入 R1/R2 | `test_reports/f43/recon/` | 待补 | 缺失 → 相应点标 `当前不可判定`，不阻塞其余规划 |
| 6 | 既有 bringup 参照语义 | `blackbox/export.ts` BringupRecorder | 参考 | 不可用 → 按本支线 BES1 自建，不依赖它 |

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 启动鲁棒性策略 + 起始状态矩阵 | 人类、执行者、审查 | FC1/FC2 | R 分支产物 + 本文矩阵 |
| 2 | 统计基线报告 + 阻塞点消除前后表 | 人类 [V]、S6 回归守卫 | FC3/FC4 | `test_reports/f43/speed/` |
| 3 | bringup 事件流 schema 草案 + emitter + 读取契约 | S1 测量、U 演出、R3 诊断 | FC5 | 草案（最终落位按 V4） |
| 4 | 启动演出（载体按 V1）+ 端到端真实一致性验证器 | 人类双击体验、后续打包 | FC6 | U 分支产物 + 验证器两跑 |
| 5 | 双通道 + 对抗用例证据包 | 人类活测、GN-004 输入 | FC7 | `test_reports/f43/`（run-scoped） |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| `start_dev.py`（模块0 启动器） | 现有阶段缝合点、detached 父子模型、端口谱消费 | bringup 事件 emitter、fail-fast 前置、perf 改造 | **同文件写面（最高冲突）** | 串行（单写者令牌） |
| 根级 `启动Eureka座签活测.bat` | 现有薄封装与退出码面板 | 演出消费/ANSI（若 V1=B）或触发载体（若 A/C） | 同文件写面 | 串行 |
| `cherry-studio-v1.9` 渲染/主进程 | 现有 API server 顺延、启动屏挂点（若 V1=C） | 启动屏（若 C）；bringup 读取 | 写面（视 V1） | 接口边（受 §4.2.1 cherry 写面约束） |
| 共享核（23336 prokaryon / 4096 段） / 共享桥（8770） | 只读 lease/sidecar/healthz | 复用/attach；**永不杀** | 共享装置 | 只读接口边 |
| `public/schema/` | 契约落位规矩 | bringup 事件帧草案（若 V4=冻结则走 s0601） | 契约写面（本 DRAFT 不写） | 弱接口（经 Geass） |
| `test_reports/_harness/test_entry_adapter.py` | 单一测试入口 | 通道 A/B 正式 run | 装置 | 调度（唯一入口） |
| `blackbox` BringupRecorder | 参照语义（非复刻） | 无 | — | 参考 |

## 七、红线（写边界与禁止操作）

- **本 DRAFT 写面白名单**：仅 `D:\eureka_agent\.trae\specs\f43-startup-runtime\**` 与 `D:\eureka_agent\test_reports\f43\spec\**`。**已遵守**（本叶只产出规划与索引）。
- **本 DRAFT 禁止写**：任何代码（`start_dev.py` / bat / cherry / modules / 脚本）、`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.opencode/**`。
- **禁止动作**：
  - 禁按名/按端口模糊杀外部 Cherry、共享核、共享桥（J1）。
  - 禁在 DRAFT 阶段修改任何运行时代码或配置。
  - 禁把「演出」实现为预设脚本动画（假进度，J3）。
  - 禁绕过 §4.13 唯一测试入口跑正式通道 A/B。
  - 禁未经 `[V]` 裁定即落地 V1/V2/V3/V4。
- **未来执行写面（非本 DRAFT）**：`start_dev.py`（模块0）、根级 bat、`test_reports/f43/**`、BES 草案；若 V1=C 则按 `.trae/specs/s5-finalization/cherry-write-surface.md` 逐文件列名；若 V4=冻结则经 s0601 写 `public/schema/`。

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| `start_dev.py` 单文件多分支写冲突（R/S/BES 全碰同一文件） | 单写者令牌 + 有序实现（见 topology §四/§六）；设计/脚本/验证器走独立新文件并行 |
| 外部 Cherry 长期占 23333 → 每次启动都必须回退 | 自动顺延（V3-a）为主、fail-fast 兜底；矩阵覆盖；不碰外部进程 |
| 演出引入 UI 资产，触发 cherry 写面/打包复杂度 | V1 裁决前置；A（独立窗口，独立新文件）优先候选，避免碰 cherry |
| 性能优化改动控制流 → 引入新失败类别 | 每项优化带红先证 + 通道 B 注入；S6 回归守卫防回退 |
| 事件流跨入产品（打包 exe）触发契约冻结 | V4 裁决；未冻结前 dev 侧草案不落 public/ |
| provider 缺失/陈旧状态干扰基线 | 基线固定 provider 状态（present 或 absent_by_opt_in 二选一并标注）；状态矩阵固定 |
| 真实 provider 基线不可比（模型/网络抖动） | 基线测量点限定在「启动阶段」而非模型推理；真实 provider 仅用于 interactive 后链路 |

## 九、独立审查记录

- **GN-004 独立观察：已发起（已收反馈：无 HARD / 警示放行；反馈仅输入、不发放「通过」）**。本 B scope 闭合为执行者+证据侧 program-level；详见 §十四.3-2。

## 十、交接状态（三段，强制）

- **(1) 工程过程**：D1/D2 四锚模板 → 现状取证 F-1..F-11 → 拆 16 点/冲突图/MIS → P0–P5b 实现与测量 → n≥100（GREEN/CLICK）+ E2E adapter + HMR live → 逐条判据↔证据对账（各波证据见 `tasks.md §九–§二十`、`note.md §十八`）。
- **(2) 交接状态**：四锚 **`已闭合（program-level, B scope）`**；FC1–FC7 有证据，**FC8 = 已闭合（主线程 G2，2026-12-03；`current-note.md` f43 段 + 七字段已写）**；J7/packaged=`blocked/deferred`，GN-004=已发起（反馈仅输入）。
- **(3) 最终结果**：四意图 + J1–J8 ↔ 证据路径/数字（§十四）；显式残差（§十四.3）；**不宣称产品全绿/打包完成**。接续入口 = 主线程 GN-004 + G2（写 `current-note.md`）；packaged 走 F44；`#/agents` 冷缺陷/boot-landing auto-engage 另案。

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| 某起始状态用例暴露新失败类别 | 回 R 分支状态矩阵（重评该状态 + 新增注入用例） |
| 性能优化引入功能回归 | 回 S 分支上一个「改前基线」点（每项优化前留快照） |
| 演出验证器发现显示↔事件不一致 | 回 BES 事件定义（补事件或修正演出，禁改验证器口径掩盖） |
| V1/V2/V3/V4 裁决推翻当前规划 | 回本 spec 对应章节重写 + topology 重排（留痕） |
| 本 DRAFT 被 GN-004 判 HARD | 修正后**完整重审**（非只审修正点） |

## 十二、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC1/FC2（R） | `test_reports/f43/robustness/` | `note.md` 诊断草稿 |
| FC3/FC4（S） | `test_reports/f43/speed/` | `note.md` |
| FC5（BES） | `test_reports/f43/bringup/` | `note.md` |
| FC6（U） | `test_reports/f43/show/` | `note.md` |
| FC7（横切） | `test_reports/f43/_runs/`（run-scoped，经适配器） | `note.md` |
| FC8（G2） | `current-note.md`（主线程写） | `tasks.md` closeout 行 |
| 规划索引 | `test_reports/f43/spec/README.md` | 本目录五锚 |

## 十四、闭合证据（program-level, B scope；2026-12-03）

> B scope = 治理/证据完全闭合，**不含打包构建**（人类指示）。数字以 `test_reports/f43/closure/n100/N100_REPORT.md` + `GREEN_stats.json`/`CLICK_stats.json` 为准；本段**不复算、不改数**。
> **J1–J8 取 `EXECUTION_GUIDE.md §1`（执行期不变量轴）**，与 §二 设计期不变量（J1–J7，语义不同）分列，**不混用编号**。

### 14.1 人类四意图（EXECUTION_GUIDE §0）

| # | 意图 | 三值 | 证据路径 / 数字 |
|---|---|---|---|
| 1 | 分裂两步测量 + 极速 | 已闭合（B scope；冷目标单列） | GREEN n=100 chatbox_ready(event) **p50 2345.5 / p95 2636.1ms**；CLICK n=100 **Step2 p50 220 / p95 519.8ms**、**E2E p50 7712 / p95 8909.8ms**；`closure/n100/{GREEN_stats.json,CLICK_stats.json,N100_REPORT.md}`；P5b n=21 Step2 248/369、E2E 9744/10783（`p5b/STEP2_STATS.json`）。**V2 cold 目标 ≤24/≤31s 未达（已单列，见 §14.3-3）；人类 prebuilt 路径 Step1/Step2/E2E 达 ≤20s/≤3s 档；最终「极速」口径由人类按 §14.1 裁定。** |
| 2 | 启动后自动预热 | 已闭合（B scope） | bat 默认 `EUREKA_LAZY_RUNTIME=1`+`EUREKA_PREWARM=1`（`closure/BAT_DEFAULT_PROOF.txt`）；GREEN n=100 每次 `prewarm_started`→5×step→`prewarm_done` 恰一次（14 DEGRADED 单列：7 `resource_gate` + 7 `bridge_pid_mismatch`，非产品失败）；`closure/N100_REPORT.md §二`。P5 21/21 prewarm_done（`p5/P5_REPORT.md §三`）。 |
| 3 | 左上角按钮完整语义（含核桥唤起） | 已闭合（B scope） | CLICK n=100 **eureka_ready 89/89 PASS**（11 `sample_deadline_70s` 环境超时单列）；ready 仅由 coordinator 在 governance handshake + first prompt accepted 后发出；`closure/ADAPTER_E2E/` 14/14；P5b 21/21（`p5b/P5B_REPORT.md §四`）。 |
| 4 | 启动演出适配 | 已闭合（B scope） | startup_ui 只读真实 runtime 事件、seq 对账；`closure/seed_ui_replay.txt`/`green_ui_replay.txt`（READY last_seq=14 / PREWARMED ready=false）；P5b UI 双截图（`p5b/runs/p5b-ui6/*.png`）；P4/P5 107/107。 |

### 14.2 执行期不变量 J1–J8（EXECUTION_GUIDE §1）

| # | 不变量 | 三值 | 证据 |
|---|---|---|---|
| J1 | chatbox 不依赖核/桥 | 已闭合 | chatbox Step1 GREEN 时 kernel/bridge 未起（P0 §三；P3 §三；N100 GREEN n=100 chatbox_ready 成立） |
| J2 | eureka_ready 只由协调器 + handshake + first prompt | 已闭合 | P1 governance 硬化红先证；P5b 首 prompt 契约修复 + live 200；CLICK ready 89/89 handshake+firstPrompt |
| J3 | 单一 owner / 单飞（预热+点击同 operation） | 已闭合 | P5b 键对齐红先证 15/15；live 每 run 5×prewarm_step+1×prewarm_done+1×engage，无二次预热（`p5b/P5B_REPORT.md §二`） |
| J4 | 物理进程 owner 唯一 | 已闭合（dev/prebuilt） | P2a/P2b provider owned/attach 红先证；E2E 外部 pid 存活；**packaged 未验证 → §14.3** |
| J5 | 不杀他人资源 | 已闭合 | `closure/ADAPTER_E2E/.../case_result.json` E8/E11 外部 pid 前后存活一致（14/14）；W2 E2E 22768/25248/26840/4224 存活 |
| J6 | 不假绿 | 已闭合 | CLOSURE_REPORT §二 红先证（真实 4000ms longtask 注入 → ready=false）；P4 startup_ui 红先证 3 failed；P1 governance 硬化红先证 |
| J7 | dev/packaged 同一套代码路径 | **blocked/deferred** | RuntimeManager/IPC/provider 同一套；packaged 运行时（Python/modules/sidecar/f44 runtime）未随包 → packaged prewarm/click `blocked`；人类 2026-12-03 指示暂不做打包构建（`p0/F7_AUDIT.md`；`FINAL_CLOSURE_MATRIX.md §三-1`） |
| J8 | 回滚开关一步到位 | 已闭合 | `EUREKA_LAZY_RUNTIME=0`/`EUREKA_PREWARM=0`/`EUREKA_BRIDGE_ON_DEMAND=0`/`EUREKA_KERNEL_ON_DEMAND=0`/`EUREKA_TARGET`；P1/P5 默认回滚单测绿（`p1/P1_REPORT.md §五`、`p5/P5_REPORT.md §六`） |

### 14.3 显式未闭合 / 延后（不并入 B 闭合结论）

1. **packaged（J7）**：`blocked/deferred`。F44 运行时未进包（`test_reports/f44/f43_packaging/P0_AUDIT.md`）；人类指示不碰打包。**不宣称打包完成**。
2. **GN-004 独立观察**：**已发起（task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`；已收反馈：无 HARD / 警示放行）**。本闭合为执行者+证据侧 program-level；GN-004 反馈仅作输入、不发放「通过」。
3. **性能目标（V2）**：dev/prebuilt Step1 已达标（P3 n=25 p50 5517/p95 6628；P5 n=21 6747/9053）。**V2 cold 目标未达（已单列）**：cold ≤24/≤31s 未达（S4 cold p50 49073/p95 62500）——瓶颈 = 自有核/桥/api 冷启（基建面）；warm 目标曾因主进程阻塞判 UNDECIDABLE，后续 P5/P5b/N100 在干净窗口测得 Step1/E2E 稳定值。**人类路径 prebuilt Step1/Step2/E2E 达到 ≤20s/≤3s 档；最终「极速」口径由人类按 §14.1 裁定，不得用 Step1 数字覆盖 cold 目标。** 本 spec 不改 V2 口径。
4. **n≥100 已补**：GREEN 100 样本（86 PASS/14 DEGRADED）、CLICK 100 样本（89 PASS/11 环境 TIMEOUT）；DEGRADED 分项 = **7 `resource_gate`（并行支线内存争用）+ 7 `bridge_pid_mismatch`（共享桥 pid 契约/并行支线桥重载，待复核）**，TIMEOUT 根因为并行支线内存争用（`closure/N100_REPORT.md §六`），均单列不作产品红/绿。**n=100 为 benchmark harness，不是 adapter 单案证据**；正式 E2E = `closure/ADAPTER_E2E/` PASS 1/1、14/14。
5. **`#/agents` 原始冷缺陷表征**：CLOSURE_REPORT §二-2 诚实登记「暖缓存下未稳定复现原始 cold longtask-blocking」，红先证改用确定性 4000ms 长任务注入证明探针不假绿；产品修复由绿态 `hasHomeShell=true` + `/agents` 后移证明。**原始冷缺陷表征 = `当前不可判定`（另案）**。
6. **boot-landing 自动 engage（持久 Madoka ON）**：保持既有 `enter()` 提前返回（不自动 engage），**另案**。
7. **`blackbox:panelVisibility` 无 handler**：既有问题，未修（P5b §九-2）。

### 14.4 结论（三值）

- **B scope（治理/证据完全闭合）= `已闭合（program-level, B scope）`**：四意图 + J1/J2/J3/J5/J6/J8 已闭合，J4 已闭合（dev/prebuilt）；每项有可复算证据路径。
- **人类 [V] 2026-12-03 签收 B scope（A）**：「极速」口径 = prebuilt 人类路径（Step1 n=100 p50 2.35s / Step2 220ms / E2E 7.71s）；V2 cold≤24/≤31s 与 packaged/J7 作为显式残差/后续。
- **J7 / packaged = `blocked/deferred`**；GN-004 = `已发起（无 HARD / 警示放行；task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`；反馈仅输入）`；原始 `/agents` 冷缺陷表征 = `当前不可判定`（另案）。
- **不宣称**「产品全绿」或「打包完成」；仅宣称 B scope program-level 闭合 + 显式残差。

## 十三、变更区（append-only）

> v1-draft（`2026-12-02`）：初版 DRAFT——基于 F-1..F-11 事实基线建立鲁棒性/极速/演出三支柱 + BES 单一真相源底座；登记 V1–V4 开放分叉；四锚落 `.trae/specs/`（见 §〇.1 偏差）。后续一律追加，不覆写。
> v2-program-level-closed-B（`2026-12-03`）：状态 DRAFT→`program-level closed (B scope)`；新增 §十四 闭合证据（四意图 + J1–J8 ↔ 证据路径/数字）；n≥100 已补；J7/packaged=blocked/deferred、GN-004=待发起、原始 `/agents` 冷缺陷=当前不可判定（另案）显式登记。§十四 置于 §十三 之上为阅读便利，语义为追加，未覆写既有结论。
> v3-gn004（`2026-12-03`）：GN-004 独立观察已发起（task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`），首轮无 HARD/警示放行；SOFT（GREEN DEGRADED 分项 10+4→7+7）与 CAUTION（FC8 四锚、矩阵陈旧、n=100≠adapter、V2 cold 口径）已修正并经 GN-004 轻量复核消除（无 HARD）；§14.4 GN-004 状态由「待发起」对齐为「已发起」。GN-004 反馈仅输入，不发放「通过」。

## 十五、启动面收口（2026-12-04，人类指令；append-only）

> 人类 2026-12-04 指令：「启动的问题收口。杀干净，对齐现状，更新锚点。」进程清场已完成（无 Eureka 进程 / 全端口 free）。本段只对齐「启动面」最终形态与证据，不改代码/配置/current-note/证据 JSON；三值 = **`已闭合（program-level, human instruction 2026-12-04）`**，**不宣称产品全绿/打包完成**。
> 本段为签收 B scope（2026-12-03）之后的启动面收口追加，不覆写 §十四 与 §十三 既有结论。

### 15.1 最终启动面（行为 ↔ 可复算证据）

| # | 启动面事实 | 三值 | 可复算证据 |
|---|---|---|---|
| 1 | **prebuilt 自动构建/降级**：out 陈旧（stale）→ 自动 electron-vite build（deadline 180s）→ fresh；构建失败/timeout → 降级并继续（`prebuilt_build` fail/degraded）。 | 已闭合（program-level） | `test_reports/f43/robustness2/evidence.json`（R_red/G_build/F_fail/F2_timeout/P_wiring/S_soft，`ALL_PASS=true`）；`red_evidence.json`；`live_evidence.json`（真实自动构建 13.5s）；`prebuilt_build_*.log` |
| 2 | **冷机 kernel/bridge 冷启**：显式 base 不健康 + `allowColdStart` → 定向冷启 `--backend prokaryon --port 23336` / bridge 8770；成功证据 `kernel:cold-start:23336`、`bridge:spawn:8770`。 | 已闭合（program-level） | `test_reports/f43/robustness3/EVIDENCE.md`（通道 A 63 passed/1 skipped；红先证 3 案；冷机真实 E2E PASS，fetch failed=0，eureka_ready=true） |
| 3 | **陈旧 bridge sidecar 修复**：死 pid sidecar 判 stale（允许 spawn）；spawn 后不再误报 `bridge_pid_mismatch` 误杀新桥；`waitReady(expectedPid)` 只接受 owned pid；`disposeOwned` 后失效 sidecar。 | 已闭合（program-level） | `test_reports/f43/robustness4/EVIDENCE.md`（通道 A 20 passed/0 failed；红先证 3 案；冷机 E2E `bridge_pid_mismatch_events=0`、`fetch_failed_events=0`） |
| 4 | **splash 320×52 居中 / 真实读秒 / 320–400ms crossfade / `window_visible` 防空档**：逻辑 320×52（DPI 1.5 → 480×78 @ 720,561）；读秒随真实 elapsed 增长（0.1s→2.2s）；crossfade 370.4ms（落 320–400 窗）；主路径有 `window_visible`，fallback 无 `window_visible` 仍 exit=0 自动关闭。 | 已闭合（program-level） | `test_reports/f43/ui5/RESULTS.md`（320×52、centered、enter/fade 中间帧、7 帧截图）；`test_reports/f43/ui6/{report.json,RESULTS.md}`（timer_grows_real、fade_is_360_crossfade、primary/fallback auto_closed、× 颜色 #586e75/#dc322f） |
| 5 | **chatbox 预热呼吸灯**：8px 视觉点，黄（`rgb(232,176,75)`，2.4s 呼吸）→ 绿（`rgb(48,164,108)`）→ 淡出（≈420ms）→ DOM 卸载；实测热区 bbox `{x:896,y:456,w:24,h:24}` 与 inputbar 相交面积 0。 | 已闭合（program-level；灯体单次 live） | `test_reports/f43/ui4/lamp_live/README.md`（probe1/2 时序、`dom_probe2.json`、`overlap_check.json`、`verification_summary.json`、`screenshots/01..06`）；组件单测见 `test_reports/f43/ui4/VERIFICATION.md` |
| 6 | **7/8 真实阶段自动关闭**：真实 runtime 事件驱动展示序 `[prebuilt_build]→chatbox→kernel→bridge→api→models→agent→prewarm_done`（默认 7 行，含 prebuilt_build 时 8 行）；`chatbox_ready` 后自动收束关闭；`_is_terminal` 只认 `ready\|chatbox_ready\|fatal\|cancelled`；错误态不自动关。 | 已闭合（program-level） | `test_reports/f43/ui2/RESULTS.md`（真实 `main@` 7/7、chatbox-only 1/1、真实 bat auto_closed=True、截图 2..8）；`test_reports/f43/ui4/VERIFICATION.md`（真实事件 run→chatbox_ready elapsed 2088ms；close_permitted=true；真实 Tk auto_closed=true） |

### 15.2 残差（显式；不并入 program-level 闭合结论）

| # | 残差 | 三值 | 说明 / 证据 |
|---|---|---|---|
| R-1 | **packaged / J7** | `blocked/deferred` | F44 运行时未进包；人类 2026-12-03 指示不碰打包（`spec §14.3-1`；`FINAL_CLOSURE_MATRIX.md §三-1`） |
| R-2 | **V2 cold 目标未达** | `未闭合（测量口径单列）` | cold ≤24/≤31s 未达（S4 cold p50 49073/p95 62500）；瓶颈=自有核/桥/api 冷启（`spec §14.3-3`；`speed/FINAL.md`） |
| R-3 | **灯真实 bbox / 动画帧未独立复跑** | `未独立复跑（单次 live）` | bbox/帧来自单次 offset 231 live（`ui4/lamp_live/`）；未做独立第二复跑 |
| R-4 | **reduced-motion 截图** | `当前不可判定（未取证）` | live 脚本 `reduced_motion=False`（`ui5/live_splash_check.py:172,251`、`ui6/live_splash_handoff.py:54`）；无 reduced-motion 截图 |
| R-5 | **强制终止真实点击** | `未闭合（真实 GUI 点击未独立复现；单测/实测清理有证据）` | `test_force_stop_targets_instance` 锁 cmd=--stop/tag/offset + 本实例实测清场（`ui2/RESULTS.md §4`）；真实 GUI 点击未独立机跑 |
| R-6 | **`SetForegroundWindow` best-effort** | `best-effort（try/except 吞异常）` | `modules/模块0_核适配层/startup_ui/app.py:670-690`（`SetForegroundWindow` 处 `except: pass`），Windows 前台聚焦非保证 |
| R-7 | **R1 full-isolation userData 冲突** | `未修（受控绕过）` | prebuilt + `EUREKA_ISOLATION=full` 与在跑 dev-default 争 `requestSingleInstanceLock` → exit 0；live 用 `EUREKA_SELF_ITERATION=1` 绕过（`ui4/lamp_live/README.md §2/§7 R1`） |

### 15.3 结论

- **启动面（prebuilt/冷启/sidecar/splash/呼吸灯/自动关闭）= `已闭合（program-level, human instruction 2026-12-04）`**；每项挂可复算证据路径。
- **残差 R-1..R-7 显式保留**；**不宣称产品全绿、不宣称打包完成**；R-3/R-4/R-5 相关证据缺失处不补绿。
- 注：splash 的「状态暂时无法确认」为 MD §5.1 既有 undecidable hold 文案（人类 5.1 微调未涉及该态），**不属新增状态**；仅作为无法确认时的安全停留。
