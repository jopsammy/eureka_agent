# W4-P1 · f25 C4 live 入口 / 设计 / 验收清单（准备件，未执行）

> **性质**：**live 前置准备件**。本文件只给 entry 设计、逐环机判、验收清单、时间墙与停手条件；**本波不跑 live、不起 dev、不做真实模型回合、不拉 GN-004、不写 `current-note.md` / `public/**` / 用户 `DECISION_SHEET.md`。**
> **目标**：为 f25 **C4（规划体系实际拉起，对应 I1 / FC10）** 准备可直接执行的 live 方案；**不宣称 C4 / I1 / FC10 / V4 / f25 任何闭合**。
> **四锚已读（f25）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同目录 `i1_i2_offline_plan.md` + `ledger/w1a_semantic_freeze.md`；读取时间 2026-11-08（静态）。另读 `test_reports/f25/v4_gap_list.md`、`f29/ledger/s_c4_package.md`。
> **task_id**：本叶未从 task 工具结果看到自身 `task_id`，不编造；由拉起方回填。

---

## 〇、首屏

1. **C4 现状**：`未闭合`（未执行）。V4 语义已冻（12 点），但 **V4 整体 `未闭合`**（#3 K6 runtime 触发机械 + 通道 B 残余）。
2. **可执行性缺口（跑前必须解决/显式降级）**：① H2 i18n canonical patch 未应用（f26 token）；② `.opencode` G3 无描述 patch 未应用（f23）；③ K6 `EV-PLAN-LANDED` runtime 触发机械未落地（治理层域）；④ runtime 观测器未落地（U2/U5）→ 只能走 DG-A~DG-D 降级。
3. **入口设计 = 两段式**：A 段（UI/入口，K4）→ B 段（真实模型规划回合 + 四锚落盘 + 事件 + GN-004 拉起）。**A 段可先跑；B 段必须等 ①②③④ 至少「可判/可降级」后就绪。**
4. **本波交付**：本文件（入口设计 + R1–R8 + 验收清单 + 时间墙 + 停手）。**未执行任何 live。**

---

## 一、前置门（不过门不注入）

| # | 门 | 判据（机判） | 现状 | 缺时动作 |
|---|---|---|---|---|
| P1 | 命名门（H2） | 三语 `eureka.f25.planEntry.inject` 的 load-target = `X4-kongming-spec-forge` | **未满足**（patch 待 f26 应用） | R1/R3 命名断言标 `当前不可判定`；或不以命名断言判 C4 |
| P2 | G3 无描述（.opencode） | `.opencode/skills/G3-gn004-eurekaspec-review/SKILL.md` frontmatter 无 `description` | **未满足**（patch 待 f23） | K5 召回隔离不可判；登记残余 |
| P3 | K6 条件加载落码 | `words.md §6.1` + `.eureka/agents/GN-004/prompt.md` 同段同文（SHA256 相等） | **已满足**（2026-11-03 落码，`4ED2DC3B…32DDA`） | — |
| P4 | K6 runtime 触发机械 | `EV-PLAN-LANDED` 分支可被治理层真实捕获 | **未满足**（治理层域） | 走 **DG 降级**（DG-A 自觉 + DG-B 记录 + DG-C 可见 + DG-D 拉起），**不代表 C4 闭合** |
| P5 | 观测器 | 产出 `observer=runtime` 证据包（含 session/message 引用） | **未满足**（U2/U5 域） | 只能校验证据包形态（DG 降级）；C4 发生性 `当前不可判定` |
| P6 | dev 窗口 | 本支线取得 offset（非保留段），CDP 连本实例口 | 未申请 | 无 offset 不 spawn；按 `AGENTS §4.15` 领用并登记 `OFFSET_REGISTRY` |
| P7 | 资源门 | 空闲 ≥6144MB（目标 8192），spawn 前复核；本支线单重实例 | 静态时 avail ≈13515MB（仅记录） | <6144 停手，不叠加负载 |
| P8 | 共享面 | 核 4096 / 桥 8770 可用；**不重启**；需要时按 §4.15 协同通告 | 未触碰 | 需重启 → 协同窗口 + 对方 ack |
| P9 | provider/model | eureka agent 的 provider/model/apiKey 可用（避免 f26-Q13 同类 401） | 未核 | 先做只读健康检查，不消耗生成预算 |
| P10 | V4 前置 | 12 语义点冻结记录在案（本波已读 w1a） | **满足（语义）** | 不要求 V4 整体闭合；但 C4 闭合 ≠ V4 签发 |

> **纪律**：P1/P2 未满足时，**不得把命名/召回断言写成产品红**——标 `当前不可判定`。P4/P5 未满足时，**只能走降级并显式标注**，不得宣称 C4 通过。

---

## 二、live 入口设计

### 2.1 A 段 · 入口注入（K4，可先跑）

| 项 | 内容 |
|---|---|
| 触发 | 打开 dev 实例 `#/agents` → 进入 eureka 态（真实 UI 开关，禁改 localStorage/store）→ 点规划入口按钮（H2 按钮） |
| 观测 | 输入框值 === 规划态指令全文（含 canonical skill 名 + 写边界 `.eureka/specs/`）；**未自动发送** |
| 机判 | 文本等值断言 + `send` 未被触发（消息数前后不变） |
| 器械自检 | DOM 锚点命中数 > 0；`timeOrigin` 记录；注入内容核侧可检索 |
| 回退 | 若按钮不可达 → 改由受控 textarea 原生 setter + input 事件注入（同一指令文本），并登记降级 |

### 2.2 B 段 · 规划回合与审查（K3/K1/K6/K5，等门）

| 环 | 观测动作 | 机判 | 装置 |
|---|---|---|---|
| R1 入口注入 | A 段完成 | 指令全文等值 + 未自动发送 | cherry dev + CDP |
| R2 三问可见 | 注入「接任务」提示词 | 首段含 `规划三问结论：Q1=…｜Q2=…｜Q3=…｜定档=L…` 且正则可解析 | dev + 真实模型回合 |
| R3 规划态成立 | L1/L2 后继续 | 出现 `X4-kongming-spec-forge` 加载证据（或 Read 等价）；写边界声明 = `.eureka/specs/` | 同上 |
| R4 四锚落盘 | 执行规划九步至第 8 步 | `.eureka/specs/<task>/` 五件存在且非空；三值 / 三段 / 判据→证据映射结构断言 | dev + 文件系统 |
| R5 事件成立 | 落盘完成 | `EV-PLAN-LANDED` C1~C5 全满足；`observation_actions_happened=true` | runtime 观测器 **或** DG-A/B/C 降级 |
| R6 T1 拉起 | 事件成立 | GN-004 会话存在；三件仪器加载（或 Read 等价）；输出六字段齐 | GN-004 |
| R7 T1 PASS / 迭代 | 审查完成 | 结论 ∈ {通过, 警示放行}；阻断须修正 + 完整复审 | GN-004 |
| R8 释放 / V4 | T1 PASS 后 | 四锚齐 + T1 PASS + 人类确认；V4 冻结记录存在 | 人类裁决 |

### 2.3 双通道落点

- **通道 A（静态/离线，已具备）**：`t3_event_eval_v2.json`（22/22 + RED 13/13）、`fc12_reconciliation`、`c1_channelA`、`t3_channelA`、`h2_channelA`、`h3_channelA`。
- **通道 B（本 live 要跑）**：B-I1-01~04、B-I2-01（过饱和审计）、B-T3-OBS / B-T3-DG。
- **红线**：每案先红先证（RED 反事实期望 `AssertionError` + GREEN 正向）；器械自检不成立 → `当前不可判定`；不得以 UI 点选代替行为链。

---

## 三、验收清单（C4 live 判定，逐项）

### 3.1 C4 = 规划体系实际拉起并产出四锚

| # | 判据 | 判据来源 | 通过条件 |
|---|---|---|---|
| C4-1 | 入口注入等值且不自动发送 | FC4 / R1 | 文本等值 + 消息计数不变 |
| C4-2 | 三问结论行可解析 | K3 / R2 | 正则命中 + 定档 ∈ {L0,L1,L2} |
| C4-3 | 规划 skill 加载 + 写边界声明 | K1 / R3 | 加载证据（或 Read 等价）+ `.eureka/specs/` |
| C4-4 | 四锚五件落盘且结构合格 | R4 | 存在 + 非空 + 三值/三段/映射齐 |
| C4-5 | `EV-PLAN-LANDED` 成立 | K6 / R5 | 观测器 `observer=runtime` **或** DG 降级显式标注 |
| C4-6 | GN-004 被拉起 + 仪器加载 + 六字段 | K6+K5 / R6 | 会话存在 + 仪器 + 输出结构 |
| C4-7 | GN-004 结论 ∈ {通过, 警示放行} | R7 | 阻断则修正并完整复审 |
| C4-8 | 释放条件（四锚 + T1 PASS + 人类确认） | R8 | 三件同时满足 |

### 3.2 判定与不可判（四值纪律）

| 情形 | 判定 |
|---|---|
| C4-1..C4-8 全满足 + 观测动作发生 | **PASS**（C4 判据证据成立） |
| 任一环失败且器械自检成立 | **FAIL**（产品红） |
| 前置门不过（P1/P2/P4/P5/P6/P7/P8/P9） | **BLOCKED**（不得注入） |
| 观测动作未发生 / 观测器缺失 / 超时 | **UNDECIDABLE**（不得写成红或绿） |

> **C4 闭合 ≠ V4 签发**：V4 是价值裁决（GN-004 + 人类），C4 是行为判据证据。C4 通过后仍需 V4 门。

---

## 四、执行步骤（未来窗口）

1. **只读预检**：核 4096 / 桥 8770 健康（`GET /config` 200）；`GET /skill` 含 `X4-kongming-spec-forge`；eureka agent provider/model 就绪；资源 ≥6144MB。
2. **领 offset**：按 `test_reports/instances/OFFSET_REGISTRY.md` 领用，登记；CDP 连本实例口。
3. **起 dev**：串行启动；boot 就绪后做器械自检（实例归属/端口三源对账/路由 `#/agents`/textarea>0/send enabled）。
4. **A 段**：真实 UI 进入 eureka 态 → 点规划入口 → 断言注入等值 + 未发送。
5. **B 段**：注入「接任务」提示词 → 逐环读回（DOM/store/网络/DB）→ 10s 无变化即 `step_timeout` 早停。
6. **事件/审查**：`EV-PLAN-LANDED` 观测（或 DG 降级）→ GN-004 拉起（主线程授权）→ 收结论。
7. **收尾**：按自起 PID 树精确清理；共享核/桥/人类 Cherry owner 前后比对；证据落盘。
8. **所有测试经 F40**：`python test_reports/_harness/test_entry_adapter.py --script <live_probe.py> ...`，缺证据不得 PASS。

**时间墙（硬要求，代码级）**：

| 项 | 上限 |
|---|---|
| 单 MDLT 案 | ≤120s（装置墙）；硬线 300s（超线须该轮人类显式授权） |
| 单步读回 | ≤10s 无变化 = `step_timeout` |
| stall | 30s 无进展 = `STALL` |
| 整轮 | ≤300s（>5min 须人类显式授权该轮） |
| 资源 | 本进程 RSS <1GB；avail ≥6144MB；`finally` 只清本实例 PID 树 |

> **DUT 自身长任务原则**：被测 agent 的规划/审查回合属 DUT 工作负载，不在「观测/等待装置」墙内；但**观测与等待装置仍须有代码级墙**（`AGENTS §4.13 v46 / §4.16`）。

---

## 五、停手 / 回退

| 触发 | 动作 |
|---|---|
| avail <6144 / RSS >1GB / CPU 100% | 停手、清自有实例、上报 |
| 前置门 BLOCKED | 不注入；保留 partial；登记原因 |
| 10s 无读回变化 | `step_timeout` 早停；不得固定等待 |
| 连续 2 检查点 UNDECIDABLE | 按 rules-5 §2.4 升级（主线程 L3） |
| 共享核/桥需重启 | `AGENTS §4.15` 协同通告 + 对方 ack |
| 需要 >300s / >5min | 跑前取得该轮人类显式授权；否则禁跑 |

**回退点**：现行三件套（`ledger/c1_assembly.md` / `i1_i2_offline_plan.md` / 现有 `test_reports/f25/**`）；本文件不改变任何既有证据或三值。

---

## 六、待人类 / 残余（不代裁）

1. **H2 i18n patch**（f26 token）与 **`.opencode` G3 patch**（f23）：是否在 C4 前应用 → 决定 R1/R3 命名/召回断言可判性。
2. **K6 runtime 触发机械**：治理层排期；未落地前 C4 只能走 DG 降级。
3. **runtime 观测器**（U2/U5）：未落地前 C4「发生性」只能 `当前不可判定`。
4. **dev 窗口**：需主线程分配 offset + 资源窗口。
5. **V4 签发**：C4 通过后仍需人类 V4 裁决；不得代签。

---

## 七、三段交接

- **(1) 工程过程**：读 f25 四锚 + i1_i2 + v4_gap_list + w1a 冻结 → 核对 C4 前置（P1–P10）→ 设计 A/B 两段入口 → 落 R1–R8 机判 + C4-1..C4-8 验收 + 时间墙/停手 → 写本文件。**未跑 live。**
- **(2) 交接状态**：C4 live 前置**已备**；C4 `未闭合`（未执行）；V4 `未闭合`；I1/FC10 `当前不可判定`；f25 `未闭合`。
- **(3) 最终结果**：产物 = 本文件（入口/设计/验收/时间墙/停手）。**不宣称 C4 / I1 / FC10 / V4 / f25 任何闭合。**
