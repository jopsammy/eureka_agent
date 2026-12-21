# W4-P1 · f29 WP7/WP8/WP9 静态实现 + f25 C4 前置（brief）

> **性质**：**静态实现 + 静态证据**记录。**不跑 live、不起 dev、不碰共享核 4096 / 桥 8770 / Cherry 23333、不改 `public/`、不写 madoka（f29 不占 TK-2）、不写 `current-note.md`、不写用户 `DECISION_SHEET.md`。**
> **写面**：`.eureka/config/**`（§4.1.1 白名单，f29 写者）+ `test_reports/f29/w4p1_static/**`（证据域）+ `.trae/specs/f29-runtime-config/{ledger,tasks,note,checklist}`（append）+ `.trae/specs/f25-eureka-planning-system/ledger/**`。**未写** `public/**`、`.eureka/rules|skills|agents|specs|documents`、`modules/**`、cherry、核 `opencode/**`。
> **四锚已读**：`.trae/specs/f29-runtime-config/{spec,topology,tasks,checklist}.md` 四份原文 + 同目录 `note.md`；读取时间 2026-11-08（静态）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。另读 `s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md`、`s5-finalization/ledger/branch_gap_audit.md`、`f25-eureka-planning-system/ledger/w1a_semantic_freeze.md`、`f29/ledger/s_c4_package.md`、`test_reports/f25/v4_gap_list.md`、`f25/i1_i2_offline_plan.md`、`.eureka/config/**` 现状。
> **task_id**：本叶 = 主线程委派的执行叶；**本叶未从 task 工具结果看到自身 `task_id`，不编造**；由拉起方捕获回填。
> **wall**：纯静态文档 / 静态资产 / 单进程静态复算；无 live、无 dev、无无界循环。F40 适配器实测 `total_wall=1.128s`（green+red 两 case）；资源门开工 avail ≈ 13515MB（≥6144）。**本文件不把「可运行」写成闭合。**

---

## 〇、首屏结论

1. **V4 冻结对 f29 的可用性：语义面满足，行为面与两处命名/镜像 patch 未满足**。逐项见 §一。**未硬推**：WP8 因 V2 / TK-10 / TK-3 未满足 → **只做静态设计与只读测绘，不写命名链代码**。
2. **f29 本波静态落地 2 件真资产**：
   - WP7：`.eureka/config/load-list.json`（全局锚点热加载清单，conservative 默认，仅 `current-note.md` 启用）。
   - WP9：`.eureka/config/naming-prompt.md`（命名纪律提示词，限长 + 机判规则）。
3. **init / 迁移 / 热加载 / 命名 的静态面已只读核对**（骨架六目录、`settings.schema.json`、`migration.schema.json` 示例校验、`opencode.eureka.json` skills.paths、WP6 两档证据产物存在、`sessions.index.jsonl` 命名基线）——**仅存在性/结构断言，不宣称 FC1/FC2/FC6/FC8 新闭合**。
4. **通道 A 证据（经 F40 唯一入口）**：green **52/52**、red **7/7**（7 条反事实全部抛 `AssertionError`）。证据目录 `test_reports/f29/w4p1_static/`。
5. **f25 C4 live 前置已备**：`f25/ledger/w4p1_c4_live_prep.md`（入口/设计/R1–R8 机判/验收清单/时间墙/停手）。**本波不跑 live**。
6. **三值**：WP7 = `未闭合`（静态清单已落，FC7 需 live）；WP9 = `未闭合`（提示词 + 静态红先证已落，FC9 通道 B 未跑）；WP8 = `未开始`（阻塞于 V2/TK-10/TK-3）；CP2 / CP3 / CP6 / f29 / C11 = `未闭合`。**不宣称任何闭合。**

---

## 一、V4 冻结 → f29 前置核对（不硬推）

> 判据来源：`f25/ledger/w1a_semantic_freeze.md`（12 语义点冻结）+ `s5-finalization/ledger/branch_gap_audit.md`（V4 行 = 「未签（语义已冻）」）+ `checklist.md §四`（f25 未闭合 → 重评 WP1 骨架）+ `s_c4_package.md §五`（f25 V4 为第一波总前置）。

| f29 前置 | 状态 | 依据 | 本波处置 |
|---|---|---|---|
| f25 V4 语义冻结（12 点 V4-0~V4-11） | **已落（语义）** | `w1a_semantic_freeze.md §二`；`f25/spec.md §十六` | 消费；不重裁 |
| V4 整体（含行为面） | **`未闭合`** | `w1a §六`；`branch_gap_audit` V4 行 | **不宣称 V4 闭合**；只据「语义已冻」做静态落地 |
| `.eureka` 六对标物目录约定 | **物理满足 + 上游已冻（裁决⑩）**；**f25 ledger 未把它单列为 12 冻结条目** | `.eureka/{rules,skills,agents,specs,documents,config}` 均存在；`AGENTS §4.1.1`；`f29/spec.md §〇`（裁决⑩） | 登记为**口径备注**（见下）；本波不新增任何目录，只写 `config/` 文件 |
| `config/` 文件名级隔离（TK-9） | **满足** | `.eureka/config/` 现有 `migration.*` / `settings.*` / `mode_switch.jsonl` / `opencode.eureka.json`；`load-list.json` / `naming-prompt.md` 属 s_c4 §1.1/§1.3 预定文件名 | 只新建 `load-list.json` + `naming-prompt.md`；**不碰**他 WP 文件 |
| H2 i18n canonical patch（f26 token） | **未应用** | `w1a §八` 越界 patch #1 | **不触碰**；C4 R1/R3 命名断言相应仍不可判（记入 C4 prep） |
| `.opencode` G3 无描述 patch（f23） | **未应用** | `w1a §八` patch #2 | **不触碰**；双副本差异为显式残余 |
| WP0 / V2 按支线留痕（f29 触核前置） | **未完成** | `tasks.md §四` WP0 = 未开始 | WP8（触核 title）**阻塞**；WP7/WP9 不触核 → 不受阻 |
| WP6 两档 reload（WP7 前置） | **`已闭合`** | `tasks.md v7`；`checklist §十二` | 仅消费其产物存在性；不重跑 |

**口径备注（`.eureka` 六目录）**：六目录约定**不是本轮新增**——物理目录已存在（init 骨架，WP1 时代落盘），语义来源为上游裁决⑩ + `AGENTS §4.1.1` 白名单。f25 12 冻结条目未单列该约定，属**记录粒度**问题而非实质缺口；本波的规避方式是**零新增目录、只写 config 文件**，因此不依赖该约定的进一步冻结。**不据此宣称 V4 已覆盖该项。**

---

## 二、f29 WP7 / WP8 / WP9 静态交付

### 2.1 WP7 · 全局锚点自动热加载（FC7）— 静态面已落

**产物**：`.eureka/config/load-list.json`

| 设计点 | 内容 |
|---|---|
| 文件定位 | **清单（manifest）**，不是生效结果；生效开关 = `.eureka/config/settings.json#anchor_hotload`（`settings.schema.json` 已有该段，默认 `off`） |
| 默认模式 | `mode = conservative`；`activation.current_state = not_activated`（settings.json 尚不存在） |
| 保守不变式 | 只启用 `tier=core` 且 `risk != high` 的锚点 → 仅 `current-note.md` 启用 |
| 明确禁用 | `AGENTS.md`（已由核作为 project instruction 加载，重复注入 + 46k chars）；`README.md` / `.eureka/README.md` / `.eureka/HISTORY.md`（非 runtime 现状依据） |
| token 口径 | `estimate.method = ceil(utf8_chars/1.6)`（CJK 代理）；`enabled_tokens=13927`、`budget_tokens=16384`；**明写 live measurement pending** |
| 利弊评估（落本文件 §三） | token 成本 + 自认知漂移 + 只加载 current-note 的缓解策略 |

**未做**：不写 `settings.json`（会改变生效面）；不接线提示词段栈（落点依 f23，未定）；**不宣称 FC7**（需 live：改 current-note → 下一轮 → 核侧可检索）。

### 2.2 WP9 · 命名纪律提示词（FC9）— 静态面已落

**产物**：`.eureka/config/naming-prompt.md`（与 `settings.schema.json#naming.prompt_ref` 默认值 `config/naming-prompt.md` 对齐）

| 规则 | 机判口径 |
|---|---|
| 长度 | 4–40 可见字符（硬上限 48）；单行；无换行/制表/控制符 |
| 说清委派任务 | 动作 + 对象；禁止泛名黑名单（未命名 / untitled / new session / 新会话 / 任务 / 对话 / chat / session / subagent / todo） |
| 子会话 | `父任务（≤12 字）: 本任务` |
| 降级 | 命名失败/超时 → `父任务 + 序号`，**不得阻塞会话创建** |
| 输出 | 只输出会话名本身 |

**红先证（静态语料）**：检查器内置 `validate_name()`，正例 4 条接受、反例 8 条拒绝；F40 red 模式 7 条反事实全抛 `AssertionError`。

**未做**：不改命名链代码（WP8 阻塞）；**不宣称 FC9**（需通道 B：真实会话产出命名满足纪律）。

### 2.3 WP8 · 命名打通（FC8）— **仅静态设计，未写代码（阻塞）**

| 阻塞项 | 状态 |
|---|---|
| V2（按支线一次性触核授权）+ WP0 核查表 + 核现态指纹 | 未完成（`tasks §四` WP0 未开始） |
| TK-10 核令牌（title 区段） | 未取得 |
| TK-3 U0 `title` 区段（须在 WP6/WP4 之后、f36 之前） | 未接线 |
| cherry D 组写面（`hooks/useTopic.ts` + `services/sessionNaming.ts`） | 本波未写（不属 `.eureka` 白名单，且用户令限 `.eureka`） |
| `.eureka/sessions.index.jsonl` `name` 回填 | 需真实会话；本波只读基线（恒「未命名」） |

**结论**：WP8 = `未开始`；本波只把静态链路/判据/零写面边界登记在案，**不硬推触核**。

### 2.4 init / 迁移 / 热加载 — 静态只读核对（不新闭合）

| 面 | 只读核对 | 三值 |
|---|---|---|
| init 骨架 | 六对标物目录 + `config/` 存在；`settings.schema.json` / `migration.schema.json` / `opencode.eureka.json` 存在且可解析；`skills.paths=[".eureka/skills"]` | FC1 既有 `已闭合`（不因本波变化） |
| 迁移契约 | `migration.schema.json` 校验 `migration.example.json` 通过（jsonschema）；六对标物枚举齐 | FC2 既有 `已闭合`（不因本波变化） |
| 热加载 | WP6 `wp6_two_tier_{green,red}.json` 产物存在（仅存在性） | FC6a/FC6b 既有 `已闭合`（不因本波变化） |
| 命名基线 | `sessions.index.jsonl` 首行有 `name` 字段且为「未命名」 | FC8 `未开始`（基线记录，不是闭合证据） |

---

## 三、WP7 利弊评估（静态，随 load-list.json 引用）

1. **token 成本**：conservative 启用 `current-note.md` 约 **13927**（代理值，`ceil(chars/1.6)`）；占 16384 预算的 85%。若 live 实测偏高 → 应下调为 `off`，或后续引入「七字段首屏」摘要层（属 WP7 后续设计，不在本波）。
2. **自认知漂移**：锚点整体进入上下文后，模型可能把历史段当现状。缓解 = 只加载 `current-note.md`（其首屏为七字段现状），**不加载** `HISTORY.md` / `archive`。
3. **不破坏既有假设**：`AGENTS.md` 已由核加载，纳入清单会重复注入；故显式 disabled。核侧「项目 instruction 每轮重读」与 E8 锚点热加载是**两条通道**，本清单不替代核 instruction 通道。
4. **默认保守**：`mode=conservative`，`full` 须人类显式选择；settings 默认 `off`，本清单不会自行生效。

---

## 四、证据（F40 唯一入口）

**命令（实际执行）**：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f29/w4p1_static/check_w4p1_static.py `
    --script-arg --mode --script-arg green `
    --script-arg --json-out --script-arg test_reports/f29/w4p1_static/channelA_green.json `
  --script test_reports/f29/w4p1_static/check_w4p1_static.py `
    --script-arg --mode --script-arg red `
    --script-arg --json-out --script-arg test_reports/f29/w4p1_static/channelA_red.json `
  --case-id green --case-id red `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f29/w4p1_static/f40_run `
  --json-out test_reports/f29/w4p1_static/f40_summary.json
```

**结果**：

| case | status | 说明 |
|---|---|---|
| green | **PASS** | 52/52 断言（init/迁移/热加载/命名基线 + WP7 不变式 + WP9 语料） |
| red | **PASS** | 7/7 反事实全部抛 `AssertionError`（判据非恒真） |
| 整轮 | `exit_code=0`，`total_wall=1.128s` | 远低于 5min 硬上限；无 live / 无 dev |

**证据文件**：`channelA_green.json` / `channelA_red.json` / `f40_summary.json` + `f40_run/{green,red}/` 下 10 件（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）。

> **诚实边界**：`progress.txt` 为 0 字节，heartbeat 由 `stdout.log` 文件增长提供（适配器未判 STALL）。本证据只覆盖**静态结构与语料判据**，不覆盖任何运行时行为（FC7/FC8/FC9 通道 B 均未跑）。

---

## 五、改文件清单（逐项）

| # | 文件 | 类型 | 写面依据 |
|---|---|---|---|
| 1 | `.eureka/config/load-list.json` | 新建（WP7 静态资产） | `AGENTS §4.1.1` `.eureka/config/**`（f29）；s_c4 §1.1 明列 `load-list.json` |
| 2 | `.eureka/config/naming-prompt.md` | 新建（WP9 静态资产） | 同上，`settings.schema.json#naming.prompt_ref` 默认引用 |
| 3 | `test_reports/f29/w4p1_static/check_w4p1_static.py` | 新建（静态复算器） | 证据域（`test_reports/**`）；经 F40 入口运行 |
| 4 | `test_reports/f29/w4p1_static/{channelA_green,channelA_red,f40_summary}.json` + `f40_run/**` | 新建（证据） | 证据域 |
| 5 | `.trae/specs/f29-runtime-config/ledger/w4p1_static_brief.md` | 新建（本文件） | 本支线 ledger |
| 6 | `.trae/specs/f29-runtime-config/tasks.md` | append（v20 执行记录） | 四锚 |
| 7 | `.trae/specs/f29-runtime-config/note.md` | append（§二十五） | note |
| 8 | `.trae/specs/f29-runtime-config/checklist.md` | append（§二十六） | 四锚 |
| 9 | `.trae/specs/f25-eureka-planning-system/ledger/w4p1_c4_live_prep.md` | 新建（C4 live 前置） | f25 ledger |

**未改**：`public/**`、`.eureka/rules|skills|agents|specs|documents|.anchors`、`modules/**`、cherry、核 `opencode/**`、根 `AGENTS.md`、`current-note.md`、`DECISION_SHEET.md`、`settings.json`（保持不存在）、f29 `spec.md` / `topology.md`（无结构变更）。

---

## 六、复算命令（只读）

```powershell
Test-Path .eureka/config/load-list.json          # True
Test-Path .eureka/config/naming-prompt.md        # True
Test-Path .eureka/config/settings.json           # False（生效面仍 off）
python test_reports/f29/w4p1_static/check_w4p1_static.py --mode green
python test_reports/f29/w4p1_static/check_w4p1_static.py --mode red
```

> 正式复跑须经 F40 适配器（§四命令）；直接运行仅限只读排障，不得作为闭合证据。

---

## 七、未落 / 残余（显式）

| # | 项 | 三值 | 说明 |
|---|---|---|---|
| 1 | WP7 / FC7 | `未闭合` | 静态清单已落；live（改 current-note → 下一轮 → 核侧检索）未跑 |
| 2 | WP8 / FC8 | `未开始` | 阻塞于 V2 / WP0 / TK-10 / TK-3；红线不可硬推 |
| 3 | WP9 / FC9 | `未闭合` | 提示词 + 静态红先证已落；通道 B（真实命名产出）未跑 |
| 4 | `settings.json` | 未创建 | 生效面保持默认 `off`；写它需 f29 设置面判据（WP5 已闭，但本波不扩写） |
| 5 | H2 / `.opencode` patch | 未应用 | f26 / f23 域；C4 R1/R3 命名断言仍不可判 |
| 6 | CP2 / CP3 / CP4 / CP6 | `未闭合` | 本波不改变；CP4 唯一门仍是 B-2 人类收口 |
| 7 | f29 / C11 | `未闭合` | 不越级宣称 |
| 8 | 变更档（rules-6） | 未新建 | 本波为**新增静态资产 + append 锚点**，未修改既有实现代码；如需按 rules-6 追认，由主线程决定是否补 `.trae/documents/20261108_模块0_f29_W4P1静态.md` |

---

## 八、三段交接

### (1) 工程过程

读 f29 四锚 + note、S5 裁决对齐两卷、branch_gap_audit、f25 w1a 冻结记录、f29 s_c4 包、f25 v4 缺项清单、i1_i2 离线计划、`.eureka/config` 现状 → 逐项核对 V4 → f29 前置 → 落 WP7/WP9 静态资产 → 写静态复算器 → 经 F40 跑 green/red → 写 f25 C4 live 前置 → append tasks/note/checklist + 本 brief。

### (2) 交接状态

WP7 静态 `已落`（清单）但 FC7 `未闭合`；WP9 静态 `已落`（提示词 + 红先证）但 FC9 `未闭合`；WP8 `未开始`（触核阻塞）；f25 C4 live 前置 `已备`、**live 未跑**；CP2/CP3/CP6/f29 `未闭合`。

### (3) 最终结果

产物 = `.eureka/config/{load-list.json,naming-prompt.md}` + `test_reports/f29/w4p1_static/**`（F40 green 52/52、red 7/7）+ 本 brief + `tasks v20` / `note §二十五` / `checklist §二十六` + `f25/ledger/w4p1_c4_live_prep.md`。**不宣称任何闭合。**
