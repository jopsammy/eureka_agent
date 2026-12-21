# F702-kernel-potential-release · 执行面（tasks.md）

> **锚位**：四锚点之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **定位**：波次 / [P] 组 / 逐点任务 / 三值状态 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批。读者 = 执行者、主线程。
> **生命周期**：滚动；新工作走追加批（append-only），不污染既有闭合。
> **执行门**：执行门 = R15 收口（+ F701-a program-level 形式校验，W1 写面冻结）。门未过，本文件只作规划，不 spawn 执行叶。
> **版本/日期/三值**：`v2.2` / 2026-11-24 / `未闭合`（草案；待人类终审 + Homura 重新固定）。

## 〇、状态标记约定

- **点级三值**（闭合态）：`已闭合` / `未闭合` / `当前不可判定`；**批次/动作态**（非闭合态）：`未开始` / `进行中` / `阻塞` / `已完成`。**两者不得混用**：点级统一记 `未闭合`，动作态另列 `未开始`；`未开始` 不等于 `未闭合` 的替代，也不得二值化。
- 机测四值：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（MDLT 另加 `STALL` / `TIMEOUT`）。
- **禁止**把「未开始」写成「已完成」，把 `BLOCKED/UNDECIDABLE` 写成 `PASS` 或 0。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **W1** 契约与零冲突准备 | **P-W1** | E1, C4a, F3 | contracts/public（s0601）；capacity 参数单点；S0 对照（DEV-SI） |
| **W2** 事件/终态链 | 无（单车道） | A1 → A2 → C4b → A3 → A5 → A6 | 隔离核+桥；**V1=A 已裁（A2 直接接 TX4）**；同文件串行；C4b 属 R15 E9；P0 A2/A3 前移 |
| **W3** 能力/读面/消费 | **P-W3-1** | B1, C3, D5 | T-exec / T-bridge / T-cherry-main 三车道；**P0 D5 首位** |
| | **P-W3-2** | B2, B3, D1 | T-builtin / T-exec / T-cherry-main（D1 在 D5 后） |
| | **P-W3-3** | B4, B9, D2 | T-builtin / T-exec / T-cherry-main（D2 在 D1 后） |
| | **P-W3-4** | B5, C2, D3, E2 | T-builtin / T-router / T-cherry-main / T-exec+modelrunner（D3 在 D2 后） |
| | **P-W3-5** | B6, A4, C1, D4, B8 | 5 车道；D4 在 D3 后；实际并发 ≤3，其余排队 |
| | **P-W3-6** | B7, D6, D8, C5 | T-builtin+synth / renderer×2 / bridge+EAS |
| **W4** 收尾与只读测量 | **P-W4** | D7, F5 | renderer subtree / RO-BR；s0601 |
| **W5** 人类轴心验收 | 无（DEV-SI 串行） | F1 → F2 → F4 | 单栈；单案 ≤120s；整轮 ≤5min |
| **W6** 全局 closeout | 无（主线程） | G2 | 主线程核实并保持 29 + 写 F702 状态；F702 只交输入 |

**分配核对**：W1=3 + W2=6 + W3=22 + W4=2 + W5=3 = **36 点**（与 `topology.md §一` 一致）。**核心 [P] 组 8 个**（P-W1、P-W3-1..6、P-W4）；**含预置组 `P-EF-1` = 9**（见 §十三-7 / topology §十六）。

**拓扑摘要**：结构 MIS=**12** / 门后首批=**3** / 实际宽度=**3**（见 `topology.md §五`）；写面令牌=**25**（见 `topology.md §六`）；G2 节点=W6（主线程，依赖 FC1–FC8（FC9 即 G2，不自含））。

## 二、工作包任务清单（逐点勾选）

### 波次 W1

- [ ] **E1**（G07）：契约解除「一条 part.text、无 delta」+ 契约测试同批；s0601 MINOR。依赖 **V2（已批 2026-11-24，待 s0601 执行）**；判据 FC5/E1；回退：契约版本回滚。点级三值=`未闭合`；动作态=`未开始`
- [ ] **C4a**（G05 参数）：`u0_capacity_params.py` 单点定义出站端口预算 / SSE 流数上限；**容量哲学（§spec 十三-10，V9 已裁）**：有效利用 / 不机械约束 LLM·人类 / 优雅回收 / 优雅墙。**门前提早跑（只改单文件，不碰 R15 写面）**。依赖无；判据 FC3/C4a；回退：放宽预算。点级三值=`未闭合`；动作态=`未开始`
- [ ] **F3**（S0）：Madoka OFF 同提示词集对照测量。依赖无；判据 FC6/F3；回退：不判缺陷，仅记录。点级三值=`未闭合`；动作态=`未开始`

### 波次 W2（单车道串行：A1 → A2 → C4b → A3 → A5 → A6）

- [ ] **A1**（G01）：SSE 连接复用 + 订阅唤醒；端口速率→0、21/21 投递。依赖门；判据 FC1/A1；回退：50ms 轮询开关；**G01 轮次不设硬上限、>5 轮强制汇报（V11）**。点级三值=`未闭合`；动作态=`未开始`
- [ ] **A2**（G03）：interrupt→TX4 14 字段事务终态；`/state` 200≤5ms；两条终态写路归一；s0601（若动 public）。依赖 A1；判据 FC1/A2；回退：事故临时保留旧读路并标 compat（需人类确认）。点级三值=`未闭合`；动作态=`未开始`
- [ ] **C4b**（G05 入口）：`http_api` SSE 入口护栏（503 + Retry-After），保留 A1 复用/游标。依赖 C4a、A1；判据 FC3/C4b；回退：移除护栏（记录）。点级三值=`未闭合`；动作态=`未开始`
- [ ] **A3**（G20 桥）：`part.text`/`message.assistant` → `session.next.text.*` 生命周期。依赖 A2；判据 FC1/A3；回退：旧 mapper。点级三值=`未闭合`；动作态=`未开始`
- [ ] **A5**（G04）：全局订阅去扇出。依赖 A1；判据 FC1/A5；回退：fan-out。点级三值=`未闭合`；动作态=`未开始`
- [ ] **A6**（G15）：错误码 + 流内 error 帧（s0601 MINOR）。依赖 A2、C4b；判据 FC1/A6；回退：旧错误码。点级三值=`未闭合`；动作态=`未开始`

### 波次 W3

- [ ] **P-W3-1**（P0 D5 首位）
  - [ ] **B1**（G02）：解除轮次硬上限 + 非计数安全阀。依赖 A2（T-exec）；判据 FC2/B1；回退：恢复上限。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **C3**（G12）：桥采信 `run_start_seq`；public additive。依赖 A2；判据 FC3/C3；回退：additive s0601。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **D5**（G20 主）：TYPE_MAPPERS + idle 后 GetHistory。依赖 A3；判据 FC1/FC4；回退：旧 mapper；**T-cherry-main 首位**。点级三值=`未闭合`；动作态=`未开始`
- [ ] **P-W3-2**
  - [ ] **B2**（G08）：**完整开放 shell**（任意命令、无审批门/沙箱）+ **public/ OS 级只读**（ACL/只读挂载/受限令牌）；V3 已裁。依赖 B1；判据 FC2/B2；回退：暂停 shell（事故回滚，需人类确认）。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **B3**（G09）：lease 终态释放。依赖 B1、R15 E12；判据 FC2/B3；回退：仅 E12。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **D1**（W4-07）：mirror 去 4096 暗路 + fail-closed。依赖 R15 冻结；判据 FC4/D1；回退：旧 resolve；**在 D5 后**。点级三值=`未闭合`；动作态=`未开始`
- [ ] **P-W3-3**
  - [ ] **B4**（G11）：`_safe_interrupt` 补异常分支。依赖 B2/B3；判据 FC2/B4；回退：移除 interrupt。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **B9**（G10）：`_sessions` 有界淘汰。依赖 B3；判据 FC2/B9；回退：不淘汰。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **D2**（W4-01）：热扫改订阅/增量。依赖 D1；判据 FC4/D2；回退：低频兜底。点级三值=`未闭合`；动作态=`未开始`
- [ ] **P-W3-4**
  - [ ] **B5**（G17）：嵌套深度/maxDepth 契约对齐；若改 public 走 s0601。依赖 B4；判据 FC2/B5；回退：默认值。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **C2**（G14）：catch_up 批事务 + readmodel 接入。依赖 A1；判据 FC3/C2；回退：账本读路径。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **D3**（W4-02）：看门狗证据源改 `/state`/canonical。依赖 D2；判据 FC4/D3；回退：失败关闭保留。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **E2**（G06）：delta_sink + 执行面 batching。依赖 E1、B9；判据 FC5/E2；回退：delta_sink=None。点级三值=`未闭合`；动作态=`未开始`
- [ ] **P-W3-5**（5 点，实际并发 ≤3）
  - [ ] **B6**（W4-10）：task **默认异步 + 同步兼容开关**；V4=B 已裁。依赖 B5；判据 FC2/B6；回退：默认臂异常时切同步开关。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **A4**（G16）：桥 delta 分类覆盖新核名。依赖 A3、E2；判据 FC1/A4；回退：旧分类。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **C1**（G13 核）：busy 定向读。依赖 C2；判据 FC3/C1；回退：全表。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **D4**（W4-04）：1200ms 语义澄清，不改值。依赖 D3；判据 FC4/D4；回退：无（仅文档）。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **B8**（G19）：tool_intent 策略落地；**V5 已裁=A（默认给工具，除非明显不需要）**。依赖 E2；判据 FC2/B8；回退：维持硬门（仅异常）。点级三值=`未闭合`；动作态=`未开始`
- [ ] **P-W3-6**
  - [ ] **B7**（W4-08）：parentID 结构化身份 + 四类入账。依赖 B6；判据 FC2/B7；回退：title 正则。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **D6**（W4-06）：canonical terminal 生产消费 + runId 门。依赖 A2/A3；判据 FC4/D6；回退：legacy 分支。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **D8**（G13 渲）：哨兵定向化。依赖 C1；判据 FC4/D8；回退：全表（记录成本）。点级三值=`未闭合`；动作态=`未开始`
  - [ ] **C5**（W4-05）：fresh 消费者显式。依赖 A4/D5；判据 FC3/C5；回退：保留 500ms。点级三值=`未闭合`；动作态=`未开始`

### 波次 W4

- [ ] **D7**（W4-11）：集群树 BFS 批量化 / 增量；子树契约 s0601。依赖无；判据 FC4/D7；回退：256 BFS。点级三值=`未闭合`；动作态=`未开始`
- [ ] **F5**（W4-12）：桥内排队测量设计 + 只读采样；四值判据。依赖 R15 冻结（若需埋点）；判据 FC6/F5；回退：标 `当前不可判定`。点级三值=`未闭合`；动作态=`未开始`

### 波次 W5（DEV-SI 串行）

- [ ] **F1**（S2 H1/H2）：21 样本发送→首字/完成可见。依赖 A3/D5；判据 FC6/F1；回退：BLOCKED 如实登记。点级三值=`未闭合`；动作态=`未开始`
- [ ] **F2**（H4 分解）：click→main→bridge→kernel→terminal→store→commit→DOM。依赖 A1/A2；判据 FC6/F2；回退：标 UNDECIDABLE。点级三值=`未闭合`；动作态=`未开始`
- [ ] **F4**（Baseline v1）：**n=31**、4 核心格 BC1–BC4 + BC5 长任务/BC6 嵌套；V6。依赖 P0+C4a+C4b+D5；判据 FC6/F4；回退：v0 方向性。点级三值=`未闭合`；动作态=`未开始`

### 波次 W6（主线程）

- [ ] **G2**：`current-note` 七字段 closeout（29 条、P0 状态、Baseline v1、未闭合项）。主线程执行；F702 提供差异清单。点级三值=`未闭合`；动作态=`未开始`

> 勾选至多表示**动作完成**；**闭合须证据**（见 `checklist.md`）。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| **P-W1** | E1 = `contracts/public-event`；C4a = `u0_capacity_params.py`；F3 = 无产品写面（DEV-SI）。三写面两两不相交；无内部严格依赖；F3 与代码点装置可共存（DEV-SI 仅 F3 占用） |
| **P-W3-1** | B1 = `config.py`+`execution.py`；C3 = `u0_http_bridge.py`+public additive；D5 = `EurekaAgentService.ts`。两两不相交；D5 为 P0 首位；依赖 A2/A3 已满足 |
| **P-W3-2** | B2 = `builtin_tools.py`+治理配置；B3 = `execution.py`+`aep/**`；D1 = `EurekaAgentService.ts`+`OpenCodeKernelManager.ts`。不相交；D1 在 D5 后取 T-cherry-main |
| **P-W3-3** | B4 = `builtin_tools.py`；B9 = `execution.py`；D2 = `EurekaAgentService.ts`。不相交；D2 只依赖 D1 |
| **P-W3-4** | B5 = `builtin_tools.py`+public limits；C2 = `router.py`；D3 = `EurekaAgentService.ts`；E2 = `model_runner.py`+`execution.py`。不相交（B9 已释放 T-exec）；D3 只依赖 D2 |
| **P-W3-5** | B6 = `builtin_tools.py`；A4 = `u0_http_bridge.py`；C1 = `u0_kernel_adapter.py`+`router.py`；D4 = `EurekaAgentService.ts`；B8 = `execution.py`+`tool_intent.py`。不相交（C2/E2/D3 已闭合）；5 点结构合法，实际并发按 3 收窄 |
| **P-W3-6** | B7 = `u0_task_subagent_synthesizer.py`+`u0_capability_ledger.py`+`builtin_tools.py`；D6 = `subagentState.ts`；D8 = `turnConvergenceSentinel.ts`；C5 = `u0_http_bridge.py`+`EurekaAgentService.ts`。不相交（D5/A4/C1 已闭合） |
| **P-W4** | D7 = renderer hooks + `api/agent.ts` + routes；F5 = 只读桥探针。不相交；F5 不写产品 |

**逐对复算记录**：每组的「写面两两不相交」按 `topology.md §三` 六列表逐对核对；串行边（同文件）已在 §一 波次内拆开，不放入同一 [P] 组。

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> `actual agent id` 未启动时保持「待回填（启动后填入真实拉起 ID）」；**禁止填状态描述**。主线程内联执行注明「主线程（非 subagent）」。**禁止编造 ID**。规划期已发生 1 次只读拓扑复算委派，其 `task_id` 见末行（由拉起方回填）。
>
> **状态列 = 批次动作态**（`未开始` / `进行中` / `阻塞` / `已完成`），**不是点闭合态**；点级闭合态见 `checklist.md §二`（统一 `未闭合`）。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| 规划期-拓扑复算 | — | general | 只读复算 36 点冲突图/MIS/令牌 | `topology.md §三–§六` | 复算报告（差异清单） | `note.md` 诊断草稿 | 以本文件为准 | `ses_e0dbfc462ffevpF0TLdfZN78O7` | `已完成（MIS 经 GN-004 重算为 12）` |
| E1 | P-W1 | general | G07 契约解钉 + s0601 | `topology §八 E1` | `test_reports/f702/e/e1/**` | `note.md` | 契约版本回滚 | `待回填` | `未开始` |
| C4a | P-W1 | general | G05 容量参数 | `topology §八 C4a` | `test_reports/f702/c/c4a/**` | `note.md` | 放宽预算 | `待回填` | `未开始` |
| F3 | P-W1 | general | S0 对照测量 | `topology §八 F3` | `test_reports/f702/f/f3/**` | `note.md` | 仅记录 | `待回填` | `未开始` |
| A1 | — | general | G01 投递 | `topology §八 A1` | `test_reports/f702/a/a1/**` | `note.md` | 50ms 轮询开关 | `待回填` | `未开始` |
| C4b | — | general | G05 入口护栏 | `topology §八 C4b` | `test_reports/f702/c/c4b/**` | `note.md` | 移除护栏 | `待回填` | `未开始` |
| A2 | — | general | G03 终态 | `topology §八 A2` | `test_reports/f702/a/a2/**` | `note.md` | 事故临时旧读路（需人类确认） | `待回填` | `未开始` |
| A3 | — | general | G20 桥映射 | `topology §八 A3` | `test_reports/f702/a/a3/**` | `note.md` | 旧 mapper | `待回填` | `未开始` |
| A5 | — | general | G04 去扇出 | `topology §八 A5` | `test_reports/f702/a/a5/**` | `note.md` | fan-out | `待回填` | `未开始` |
| A6 | — | general | G15 错误帧 | `topology §八 A6` | `test_reports/f702/a/a6/**` | `note.md` | 旧错误码 | `待回填` | `未开始` |
| B1 | P-W3-1 | general | G02 上限/安全阀 | `topology §八 B1` | `test_reports/f702/b/b1/**` | `note.md` | 恢复上限 | `待回填` | `未开始` |
| C3 | P-W3-1 | general | G12 run_start_seq | `topology §八 C3` | `test_reports/f702/c/c3/**` | `note.md` | additive s0601 | `待回填` | `未开始` |
| D1 | P-W3-2 | general | W4-07 去 4096 | `topology §八 D1` | `test_reports/f702/d/d1/**` | `note.md` | 旧 resolve | `待回填` | `未开始` |
| B2 | P-W3-2 | general | G08 shell | `topology §八 B2` | `test_reports/f702/b/b2/**` | `note.md` | 暂停 shell（事故，需人类确认） | `待回填` | `未开始` |
| B3 | P-W3-2 | general | G09 lease | `topology §八 B3` | `test_reports/f702/b/b3/**` | `note.md` | 仅 E12 | `待回填` | `未开始` |
| D2 | P-W3-3 | general | W4-01 热扫 | `topology §八 D2` | `test_reports/f702/d/d2/**` | `note.md` | 低频兜底 | `待回填` | `未开始` |
| B4 | P-W3-3 | general | G11 孤儿 | `topology §八 B4` | `test_reports/f702/b/b4/**` | `note.md` | 移除 interrupt | `待回填` | `未开始` |
| B9 | P-W3-3 | general | G10 淘汰 | `topology §八 B9` | `test_reports/f702/b/b9/**` | `note.md` | 不淘汰 | `待回填` | `未开始` |
| D3 | P-W3-4 | general | W4-02 看门狗 | `topology §八 D3` | `test_reports/f702/d/d3/**` | `note.md` | 失败关闭 | `待回填` | `未开始` |
| B5 | P-W3-4 | general | G17 深度 | `topology §八 B5` | `test_reports/f702/b/b5/**` | `note.md` | 默认值 | `待回填` | `未开始` |
| C2 | P-W3-4 | general | G14 readmodel | `topology §八 C2` | `test_reports/f702/c/c2/**` | `note.md` | 账本读路径 | `待回填` | `未开始` |
| D4 | P-W3-5 | general | W4-04 语义 | `topology §八 D4` | `test_reports/f702/d/d4/**` | `note.md` | 仅文档 | `待回填` | `未开始` |
| E2 | P-W3-4 | general | G06 增量投影 | `topology §八 E2` | `test_reports/f702/e/e2/**` | `note.md` | delta_sink=None | `待回填` | `未开始` |
| B6 | P-W3-5 | general | W4-10 异步 | `topology §八 B6` | `test_reports/f702/b/b6/**` | `note.md` | 切同步开关 | `待回填` | `未开始` |
| A4 | P-W3-5 | general | G16 delta 分类 | `topology §八 A4` | `test_reports/f702/a/a4/**` | `note.md` | 旧分类 | `待回填` | `未开始` |
| C1 | P-W3-5 | general | G13 核 busy | `topology §八 C1` | `test_reports/f702/c/c1/**` | `note.md` | 全表 | `待回填` | `未开始` |
| D5 | P-W3-1 | general | G20 主进程 | `topology §八 D5` | `test_reports/f702/d/d5/**` | `note.md` | 旧 mapper | `待回填` | `未开始` |
| B8 | P-W3-5 | general | G19 tool_intent | `topology §八 B8` | `test_reports/f702/b/b8/**` | `note.md` | 维持硬门 | `待回填` | `未开始` |
| B7 | P-W3-6 | general | W4-08 身份 | `topology §八 B7` | `test_reports/f702/b/b7/**` | `note.md` | title 正则 | `待回填` | `未开始` |
| D6 | P-W3-6 | general | W4-06 终态消费 | `topology §八 D6` | `test_reports/f702/d/d6/**` | `note.md` | legacy 分支 | `ses_de8cd8966ffe2bbMWEV0mDpcLh` | `已完成（通道A+B PASS，待终裁）` |
| D8 | P-W3-6 | general | G13 哨兵 | `topology §八 D8` | `test_reports/f702/d/d8/**` | `note.md` | 全表 | `ses_de8de836fffeeyWtxJJfy93v88` | `已完成（通道A+B PASS，待终裁）` |
| C5 | P-W3-6 | general | W4-05 fresh | `topology §八 C5` | `test_reports/f702/c/c5/**` | `note.md` | 保留 500ms | `待回填` | `未开始` |
| D7 | P-W4 | general | W4-11 BFS | `topology §八 D7` | `test_reports/f702/d/d7/**` | `note.md` | 256 BFS | `ses_de8dea94cffeeeUTZNJ97LQspX` | `已完成（通道A+B PASS，待终裁）` |
| F5 | P-W4 | general | W4-12 测量 | `topology §八 F5` | `test_reports/f702/f/f5/**` | `note.md` | 标 UNDECIDABLE | `待回填` | `未开始` |
| F1 | — | general | S2 H1/H2 | `topology §八 F1` | `test_reports/f702/f/f1/**` | `note.md` | BLOCKED 如实 | `待回填` | `未开始` |
| F2 | — | general | H4 分解 | `topology §八 F2` | `test_reports/f702/f/f2/**` | `note.md` | UNDECIDABLE | `待回填` | `未开始` |
| F4 | — | general | Baseline v1 | `topology §八 F4` | `test_reports/f702/f/f4/**` | `note.md` | v0 方向性 | `待回填` | `未开始` |
| G2 | — | 主线程（非 subagent） | current-note closeout | `spec §二 J12` | `current-note.md` | `note.md` | 不回退（必须同步） | — | `未开始` |

> 36 个工作点 + 1 个规划期叶 + 1 个 G2 行 = 38 行；实际执行时按 `task_id` 逐行回填。**规划期叶不产生闭合，只作拓扑复算。**

## 五、任务依赖

- **外部**：执行门 = R15 收口（+ F701-a program-level 形式校验）；`public/` s0601 流程；共享核/桥不重启窗口。
- **内部严格链**：
  - `E1 → E2`；`A1 → A2 → C4b → A3`（W2 调度序；T-http 仅 C4b<A6，T-event 仅 A1<A2<A6）；`A3 → D5`（D5 先于 D1–D4）；`A2/A3 → D6`；`E2/A3 → A4`；`C1 → D8`；
  - `B1 → B2`；`B3/B4 → B5`；`B5 → B6`；`B4 → B5`（G09/G11 先修）；
  - `A3+D5 → F1`；`A1+A2 → F2`；`A1+A2+A3+B1+C4a+C4b+D5 → F4`。
- **同文件顺序边**：见 `topology.md §四`（T-exec/T-builtin/T-router/T-event/T-bridge/T-adapter/T-cherry-main）。
- **[V] 状态**：**V1=A / V3=完整开放 shell+public OS 只读 / V4=B 已裁（2026-11-19）**；**V7/V8/V9/V10/V11 已裁、V12 取消（2026-11-24）**；**V2=批准（MINOR）/ V5=A（默认给工具）已于 v2.2 裁（2026-11-24）**；V6 为 Baseline 预注册项（F4，非闸门）。**无待裁项**（仅人类终审 [V] + Homura 重新固定）。
- **三段交接**：由 `spec.md §十` + `note.md` 承载。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| **A1** | 单测：SSE 循环连接复用；故障注入 10048；端口计数；红先证两跑 | 注入长工具任务提示词 → 断言 UI/账本 21/21 terminal 可见、无断流；环：prompt→agent→tool→terminal→delivery→store | `test_reports/f702/a/a1/**` |
| **A2** | 契约测试（**TX4 14 字段**）；`/state` 计时 4/4；红先证 | 终态会话查询 → 断言桥 **200+≤5ms+14 字段**；环：interrupt→TX4→bridge→state | `test_reports/f702/a/a2/**` |
| **A3/D5** | 帧级映射测试：`part.text`→`session.next.text.*`；幂等/不重复 | S2 发消息 → 断言 `.message-assistant>0`、store block≠unknown、H1/H2 可采 | `test_reports/f702/a/a3/**`、`d/d5/**` |
| **A4** | 分类单测（旧/新核 delta 名） | G06 开启后注入长回复 → 断言无文本丢弃 | `test_reports/f702/a/a4/**` |
| **A5** | 扇出单测：S=50 连接计数；1.49s 断连复现 | 50 会话并发提示词 → 断言上游 O(1) 且投递完整 | `test_reports/f702/a/a5/**` |
| **A6** | 错误注入：10048/10053/SHARD_DOWN；帧断言 | 断桥读路径 → 断言显式 error 帧与正确错误码 | `test_reports/f702/a/a6/**` |
| **B1** | config/执行面单测；轮次上限不存在；安全阀注入 | 5 步串行工具任务提示词 → 断言 5/5 完成、账本≈100% | `test_reports/f702/b/b1/**` |
| **B2** | 工具面单测；**无审批门**；OS ACL/只读挂载校验 | 任意命令（含 echo/文件类）提示词 → 断言可执行且无审批门；写 `public/` → 断言 **OS 层拒绝** | `test_reports/f702/b/b2/**` |
| **B3** | lease 单测/幂等；FENCING_STALE 注入 | 长任务后停止 → 断言 lease released、无 fencing | `test_reports/f702/b/b3/**` |
| **B4** | `_safe_interrupt` 单测；异常分支注入 | 委派 child 后异常/停止 → 断言 child interrupted、无孤儿 | `test_reports/f702/b/b4/**` |
| **B5** | 深度/契约测试；maxDepth 漂移断言 | 嵌套 task 提示词（3 层）→ 断言实际深度=契约 | `test_reports/f702/b/b5/**` |
| **B6** | 并发/阻塞单测；600s 墙；双路径单测 | **默认臂**：父并行 3 child → 父 worker 释放、fan-out>1、无同步阻塞；**同步开关臂**：行为与现状一致；附迁移/回滚证据 | `test_reports/f702/b/b6/**` |
| **B7** | 合成器单测；四类入账 | spawn/fork/branch/compact 提示词 → 断言 parentID 识别、账本覆盖 | `test_reports/f702/b/b7/**` |
| **B8** | tool_intent 策略测试；`tools=None` 计数 | 需工具但词表未命中的提示词 → 断言按 V5 策略执行 | `test_reports/f702/b/b8/**` |
| **B9** | 长跑/淘汰单测；读面回落 | 长跑多会话提示词 → 断言 `_sessions` 有界、读面正确 | `test_reports/f702/b/b9/**` |
| **C1/D8** | N=103 读写对比；请求/字节计数 | 活跃回合提示词 → 断言定向 busy、哨兵单会话/订阅 | `test_reports/f702/c/c1/**`、`d/d8/**` |
| **C2** | catch_up 计时；readmodel 契约测试 | 首次投影提示词 → 断言 catch_up≤350ms、热读≤1ms | `test_reports/f702/c/c2/**` |
| **C3** | bridge trace：`run_start_seq` 采信；12/12 非 null | 终态会话提示词 → 断言无预读 `/state`、白付≈610ms 消失 | `test_reports/f702/c/c3/**` |
| **C4a** | 饱和测试：端口/流数预算；503+Retry-After | 多会话并发提示词 → 断言有界拒绝而非 10048 | `test_reports/f702/c/c4a/**` |
| **C4b** | 入口护栏单测；A1 回归（复用/游标不受损） | 达预算时多会话并发提示词 → 断言 503+Retry-After 且投递不回归 | `test_reports/f702/c/c4b/**` |
| **C5** | 缓存/fresh 单测 | 停止链提示词 → 断言 fresh=1 被消费、500ms 缓存保留 | `test_reports/f702/c/c5/**` |
| **D1** | 静态：≥5 直连点解析；env 未设置断言 | 不设 env 启动 → 断言无 4096、fail-closed、桥计数器可见 | `test_reports/f702/d/d1/**` |
| **D2** | 请求计数：1 req/s 消失；200 行→增量 | 活跃回合提示词 → 断言订阅/since 生效 | `test_reports/f702/d/d2/**` |
| **D3** | 看门狗单测：证据源替换；失败关闭 | 90s 零事件场景 → 断言不重放 `/message` | `test_reports/f702/d/d3/**` |
| **D4** | 常量/注释 diff；最坏陈旧文档 | 不适用行为链（语义澄清）→ 静态核对 | `test_reports/f702/d/d4/**` |
| **D6** | renderer 单测：注入 canonical terminal；runId 门 | 注入 terminal + 新 run → 断言终态不被旧 run 封 | `test_reports/f702/d/d6/**` |
| **D7** | BFS 预算测试；subtree 契约 | 深树提示词/构造 → 断言批量/增量、无 256 截断 | `test_reports/f702/d/d7/**` |
| **E1/E2** | 契约测试；probe4 首可见；回归；红先证 | 长回复/工具轮提示词 → 断言首可见提前 p50≈424.5ms、短回复≈0 | `test_reports/f702/e/**` |
| **F1–F5** | 复算脚本/红先证（判据能红）；测量仪器自检 | 提示词注入 → 21/50 样本；逐环 DOM/store/DB 机判 | `test_reports/f702/f/**` |

**红线**：
- **器械自检**：报红/绿前提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）。
- **行为系统必须走提示词注入范式**；不得以 UI 点选代替。
- **唯一入口**：全部正式执行/复跑经 `test_reports/_harness/test_entry_adapter.py`；禁止直跑。
- **无法执行时**（无装置窗口/门未过）：如实登记 `当前不可判定` + 理由，禁止静态断言冒充 live。

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| **追加批 1** | G20 修复后补 S2 H1/H2 21 样本；若已有 F1 则合并证据 | A3+D5 闭合 | `test_reports/f702/f/f1_retest/**` |
| **追加批 2** | W4-12 受控埋点（若 R15 冻结允许） | F5 设计 + R15 窗口 | `test_reports/f702/f/f5_profile/**` |
| **追加批 3** | 新缺口（审计未列）或口径变化 | GN-004/人类裁决 | 新点 + 追打行 + 证据 |
| **追加批 4** | S0 对照扩展（Madoka OFF 全流程） | F3 结果 | `test_reports/f702/f/f3_ext/**` |
| **追加批 5** | G08 命令类型再拆（若 B2 叶出现 ≥2 独立闭包） | B2 实施 + V3 已裁 | `test_reports/f702/b/b2_*/**` |

## 八、交接（三段，强制）

- **(1) 工程过程**：四锚草案落盘 → 35 点 → 规划期只读拓扑复算（1 叶）→ 修正为 36 点（G05 拆 C4a/C4b）→ 8 个 [P] 组 → 双通道计划。
- **(2) 交接状态**：执行面 `未闭合`；执行门未过；36 点点级三值=`未闭合`（动作态 `未开始`）；规划期叶 `已返回（DIFFERENCES 已修）`。
- **(3) 最终结果**：36 点任务清单 + 8 组合法性依据 + 38 行台账 + 双通道计划 + 5 个追加批；未闭合项见 `note.md §二`；接续入口 = W1 的 E1/C4a/F3（门后）。

## 九、v2.0 增强执行批次（轴1 覆盖扩展 + 轴2 迭代阶段化 + 轴3 并行最大化）

> **定位**：v1.4 的 W1–W6 波次（§一）+ 36 点任务清单（§二）**原样保留**。§九 是 v2.0 的**外层批次**：把 0/1/3/4 层、[P] 组、Ledger、迭代阶段证据组织成可指挥批次。核心 36 点计数、[P] 核心 8 组、令牌 25 不变（§二 拓扑摘要仍有效）。三值：预置/门/发行层为规划（`推断`）；core 引用 v1.4（`已证实`）。

### 9.1 增强后批次总表（层号排序 = 推进顺序）

| 批次 | 层 | 成员 | [P] | 装置/约束 | 门关系 |
|---|---|---|---|---|---|
| **B0 门** | 0 | 0-01 R15（链头）；0-02 F701-a（program-level 已闭，仅形式校验） | 串行 | 人类写权 Q1–Q3 | **即门** |
| **B1 预置（不等门）** | 1 | 1-01 PKG×8 · 1-02 F-FIX · 1-03 F-RED · 1-04 F-PRE · 1-05 H-GATE | **P-EF-1** | STATIC/DEV-CLEAN（新）；不占证据通道 | 不等门 |
| **B2 核心 W1** | 2 | E1 · C4a · F3（v1.4 P-W1） | P-W1 | 见 §一 | 门后（**C4a 门前 = V9 已裁，门前提早跑**） |
| **B3 核心 W2** | 2 | A1→A2→C4b→A3→A5→A6 单车道 | 无 | ISO-KB | 门后 |
| **B4 核心 W3** | 2 | P-W3-1..6（22 点） | 6 组 | 实际并发 ≤3 | 门后 |
| **B5 核心 W4/W5/W6** | 2 | D7/F5 · F1→F2→F4 · G2 | P-W4 | DEV-SI 串行 | 门后 |
| **B6 后置（V1 残差）** | 3 | 3-01 F24(+β) · 3-03 F37 · 3-05 F3-A · 3-06 F31 · **3-08 F39** · **3-09 F29**（3-07 m13 已移除 V1；F35 = accepted residual 闭合；F38/Rb+ 非本包） | 见各支线 | 写面族各自；3-03 module12 避 D 组 | F702 后 |
| **B7 发行** | 4 | 4-01 INT → 4-02 SEAL → 4-03 座签(2天) | 串行 | DEV-CLEAN + 外部日历 | RC 就绪 |
| **B9 隔壁** | 9 | 9-01 F38 ·（9-02 F37 降级条件） | [P] | 禁占证据通道 | 不 gate V1 |

**分配核对**：核心 36 点（§二 不变，含 D7/D8）+ PKG 8 + 预置支撑 3 + V1 残差 **6**（3-01/03/05/06/08/09）+ 集成 1 = **54 工程点**（v2.0=52；+2=F39/F29；v2.1→v2.2 不变）；V1 活跃子支线 **23**（v2.0=21）= 0层2 + 1层5 + 2层7 + 3层6 + 4层3（以 spec §十三-2 三口径为准；**标注 ID 26**，v2.1 误记 28，M2 修正）。`推断`（计数待父层断言）。

### 9.2 新增 [P] 组合法性（可复算）

| 组 | 成员 | 写面枚举 | 两两不相交 | 装置 |
|---|---|---|---|---|
| **P-EF-1** | 1-01 / 1-02 / 1-03 / 1-04 / 1-05 | build config+launcher+docs / `test_reports/_harness/**`+fixtures / `test_reports/f702/red/**` / findings+queue / docs | 五者互不相同，且**门前均不触产品族**（**M4：1-01 门前仅 {1-01a/1-01c/1-01e + 骨架}；1-01b launcher / 1-01d renderer onboarding 门后**）→ 与核心 12 点亦不相交 | STATIC |

> 1-03 的 **authoring** 可即刻起；**run 腿**依赖 1-02 骨架（排装置窗）。

### 9.3 Ready-Frontier（门前后台可启动，宽度 ≤3）

```
RF-pre  = {1-01(骨架：1-01a/1-01c/1-01e), 1-02, 1-03(authoring), 1-04, 1-05} + C4a + F3
          （预置5 + F3 可门前后台；1-01b/1-01d 门后〔M4〕；C4a 门前 = V9 已裁，门前提早跑，只改单文件不碰 R15 写面）
RF-post = {E1, C4a, F3}   （v1.4 R-MIS；+D7 按优先级）
三流：A=0-01 R15 → 2-02 bridge 链；B=1-01/1-02/1-03 → 2-03/2-05；C=1-04/1-05/C4a/F3 → 2-07 F/4-01
铁律：3 槽永不空转；卡门/卡装置就换池子里的备用件
```

### 9.4 逐次委派台账（v2.0 新增行；字段同 §四，actual agent id 待回填）

> 核心 36 点台账沿用 §四（38 行）。下表为 v2.0 新增外层台账（未启动保持「待回填」，禁止填状态描述）。**v2.1 折裁决**：3-07 m13 已移除 V1（V7）；F38/Rb+ 移出（非本包）；新增 3-08 F39 / 3-09 F29（V8 纳入）。**v2.2**：F35 = accepted residual 闭合（不计行，M1）；F39 全量纳入（A）+ 执行期展开子点（M3，见 §9.4 3-08 行）；无待裁项。

| 阶段标签 | [P]组 | subagent_type | 任务包 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| 增强规划-轴1命题 | — | general | 覆盖扩展只读提案 | `f702_enhance_20261119/01_scope.md` | 以父层整合为准 | `ses_df3829016ffejxrC267eUYysq3` | `已完成（提案叶）` |
| 增强规划-轴2命题 | — | general | 迭代阶段化只读提案 | `f702_enhance_20261119/02_iteration.md` | 以父层整合为准 | `ses_df38266d1ffeMwJ93j4X3CIby0` | `已完成（提案叶）` |
| 增强规划-轴3命题 | — | general | 并行拓扑只读提案 | `f702_enhance_20261119/03_topology.md` | 以父层整合为准 | `ses_df3823524ffe0UZL7OcTTcopuo` | `已完成（提案叶）` |
| 0-01 | B0 | general | R15 收口 | `test_reports/r15/**` | 停在门 | `待回填` | `未开始` |
| 1-01a..h | B1/P-EF-1 | general | PKG 8 子点 | `test_reports/f702/pkg/**` | 门后发行 | `待回填` | `未开始` |
| 1-02 | B1/P-EF-1 | general | 夹具脚本预建 | `_harness/**`+fixtures | 阻塞所有 live | `待回填` | `未开始` |
| 1-03 | B1/P-EF-1 | general | 红队用例集 | `test_reports/f702/red/**` | 降级手测 | `待回填` | `未开始` |
| 1-04 | B1/P-EF-1 | general | 冒点清扫 | findings/queue | 仅队列 | `待回填` | `未开始` |
| 1-05 | B1/P-EF-1 | general | 人类门决策包 | `f702_enhance_20261119/05_hgate/**` | 裁决仍人类 | `待回填` | `未开始` |
| 3-01 | B6 | general | F24(+β) | `test_reports/f24/**` | 后置 | `待回填` | `未开始` |
| 3-03 | B6 | general | F37 残差 | `test_reports/f37/**` | 可降 9-02 | `待回填` | `未开始` |
| 3-05 | B6 | general | F3-A human UI live | `test_reports/f26/**` | 后置 | `待回填` | `未开始` |
| 3-06 | B6 | general | F31 live 门 | `test_reports/f31/**` | 后置 | `待回填` | `未开始` |
| 3-08 | B6 | general | F39 核侧统一终止（**全量纳入 A 已裁**；未实现；T1–T3+W1–W7；**M3：计 1 锚点，执行期展开子点 F39-a..d 并纳入 P0–P4 预注册，工作量按 F39 四锚 T1–T13，不塌为 1 工作点**） | `test_reports/f39/**` | 后置（非小残差） | `待回填` | `未开始` |
| 3-09 | B6 | general | F29 产品侧迁移/init | `test_reports/f29/**` | 后置 | `待回填` | `未开始` |
| 4-01 | B7 | general | 集成回归 | `test_reports/f702/release/**` | 回到未绿面 | `待回填` | `未开始` |
| 4-02 | B7 | 主线程（非 subagent） | 签名/干净机/发行 | 安装包 | 外部日历 | — | `未开始` |
| 4-03 | B7 | 人类（非 subagent） | 人类座签(2天) | 座签记录 | — | — | `未开始` |

### 9.5 迭代阶段化执行模板（轴2，10 点共用；FC14）

> 10 点：F1 / F2 / F4 / F5 / E2 / C1 / C2 / A5 / A1(G01) / A2(G03)。**阶段为点内子步，不新增点**（36 点不变）。

每点证据目录（run-scoped，禁固定文件名）：

```
test_reports/f702/<组>/<点>/
  prereg.json        # P0：15 字段（H0/H1, N/n 计划, unlock_gate, wall, metrics,
                     #     thresholds(或 UNMEASURED+threshold_source_plan), statistics,
                     #     contamination_policy, red_first, go_no_go, independence,
                     #     stop_conditions, fallback, evidence_root）
  p0/ … p4/          # P0 预注册 → P1 探索 → P2 分析定修 → P3 复跑 → P4 定论四值
  p4/verdict.json    # PASS/FAIL/BLOCKED/UNDECIDABLE 四值之一
  threshold_manifest.json  # 仅当 thresholds=UNMEASURED；P1.end < mtime < P3.start
```

- **两门分离（硬）**：`prereg.mtime < P1 首次采样 start`；阈值后派生，`P1.end < threshold_manifest.mtime < P3.start`；prereg 只写 procedure，禁 `derived_from` 进 prereg。
- **P2 fail → 回 P0 新轮**（`round+1`，旧轮结果保留为 FAIL/BLOCKED，不编辑）；**禁改判据凑绿**。
- **红先证**：每 metric 一条 RED（反事实断言期望 AssertionError）+ GREEN（正向断言通过），两跑落盘。
- **F4 专项（V10 已裁）**：4 格 `BC1..BC4` + `BC5 长任务`/`BC6 嵌套`（消歧同名异义）；**预注册必须先于基线采样**（防 F701 E1「预注册晚于采集=invalid」）；**n=31**；先做基线，再优化到**相对基线具统计学显著性（显著性达标）**作为 V1 发布标准（非 p95×1.10 硬门）。
- **执行纪律**：全部经唯一入口 `test_reports/_harness/test_entry_adapter.py`；单案 ≤120s、整轮 ≤300s、>5min 单轮须人类跑前授权；`avail≥6144MB`、RSS≤1GB（重载例外 2048MB）。

### 9.6 v2.0 追加批

| 批次 | 内容 | 前置门 | 产物 |
|---|---|---|---|
| 追加批 6 | 预置层（1-01..1-05）落地与证据 | 无（不等门） | `test_reports/f702/pkg/**`、`_harness/**` |
| 追加批 7 | V1 残差收口（3-01/03/05/06） | F702 CP2 | `test_reports/f702/residual/**` |
| 追加批 8 | 发行（4-01/02/03） | 全 V1 子支线闭合 + RC | `test_reports/f702/release/**` |
| 追加批 9 | m13/核独立性（**V7 已裁：移除 V1，不纳入；F36 守护进程单列**） | —（不纳入） | —（不纳入 F702） |

## 十、v2.0 交接追加

- **(v2.0 追加)**：在 v1.4 执行面（6 波次 / 8 [P] / 36 点 / 38 行台账）之上追加 §九：B0–B9 批次、P-EF-1、RF-pre 7、15 行外层台账、迭代 P0–P4 模板。未闭合项新增 V7–V12 待裁；核心 36/8/MIS12 不变。三层只读提案 `task_id` 已入 §9.4。详见 `note.md §二.5`。
- **(v2.1 折裁决追加)**：V7/V8/V9/V10/V11 已裁、V12 取消；C4a 门前跑 + 容量哲学；B6 后置增 3-08 F39 / 3-09 F29；三口径 54/23/28；仅 V2/V5 待裁；核心 36（含 D7/D8）/8 [P]/MIS12 不变。详见 `note.md §二.6`。
- **(v2.2 折裁决追加，2026-11-24)**：折入人类 4 项裁决（V2=批准 MINOR / V5=A 默认给工具 / F39=A 全量纳入+M3 子点展开 / F35 accepted residual）+ GN-004 M1–M4/m5。落点：执行门措辞（R15 收口 + F701-a 形式校验）；E1 依赖 V2 已批；B8 默认可见工具；F35 accepted residual；M4 1-01 门前子点限定；三口径 **54/23/26**（标注 ID 28→26 修正）；**无待裁项**。核心 36（含 D7/D8）/8 [P]/MIS12 不变。详见 `spec §十四 v2.2` / `note §二.7`。


## 十、（P7 回灌）批次 → 面 归属（append-only，2026-11-24，zhongda v2 = 5 面）

| 面 | 承载（上游层/点） |
|---|---|
| 面-A 门与预置 | 0 层(0-01/0-02) + 1 层(1-01..1-05) + C4a + F3 |
| 面-B 核心执行与事件链 | 2-01 E1 / 2-02 A-ch / 2-03 的 execution 段(B1/B3/B8/B9) / 2-04 C-ch / 2-05 D1–D5 / 2-06 E2 |
| 面-C 能力内建与子代理 | 2-03 的 builtin 段(B2/B4/B5/B6/B7) |
| 面-D 渲染消费与集群树 | 2-05 D6–D8（从原面-B 拆出） |
| 面-E 验收·残差·发行 | 2-07 F(F1–F5) + 3 层残差 + 4 层发行 |
| 主线程（非面） | FC9 / G2（current-note closeout，F702 只交差异输入） |

> zhongda 5 面产出见 `.eureka/specs/F702-kernel-potential-release/zhongda/`（INDEX.md + 5×5 面锚点包 + process/）。**面数=5、文件级写面两两不相交（V2 严格 PASS）**；execution.py 全段归面-B。本节为 append-only 回灌；如与 v2.2 正文 §十三-11（4 面旧表述）不一致，以本节 5 面为准（待人类终审 + Homura 重固时统一）。

## 十八、（P7 回灌·续）面-B 闭合登记（append-only，2026-11-26；人类签收）

- **事件**：人类 2026-11-26「签收。面B收口」→ **面-B = `已闭合`**；§二 W1–W6 中面-B 承载的 22 点全部 `已完成`（点级三值 `已闭合`）。
- **执行记录**：E1 模块同步 → A1/A2 → 三车道（T-exec / T-http+T-router / T-bridge+T-cherry-main）→ W5/W6 → live 回填 l1–l5 → 残差收尾 laneA–laneG → GN-004 三审。
- **台账**：`zhongda/02-core-delivery/face-tasks.md §四`（22 行 actual_agent_id 全回填）+ §八 v3–v25（逐点/逐残差证据）。
- **接口 5/5**：`event_envelope` 1.1.0、`sse_error_frame` 1.0.0、canonical terminal 14 字段、readmodel 0.1.1、安全阀基线 `sv-baseline-v1`。
- **随签残差**：R-9 纯长写放大（按工作负载判据）、R-4-c 冷首调 ≈602ms、R-14 移交面-E F1、资源门偏离、C1 drift 机制级注入、A6 断连帧时延属性。
- **G2**：`current-note` 七字段由主线程更新（本文件只登记差异输入）；**F702 整体不宣称闭合**。
