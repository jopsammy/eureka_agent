# f32 · 规则载体一致性与误导治理（一级事故整改）· 定形面（spec.md）

> **锚位**：f32 支线**四锚点之「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md / 交接=note.md）。
> **定位**：承载 f32 的**目的 / 不变量 / 唯一 canonical 语义 / 闭合判据 / 接口 / 红线**。读者 = 验证者、人类、GN-004、后续 agent。
> **事故等级**：**一级（P0）**——人类 2026-10-17 指令「这是一级事故」。
> **事故档**：[20261017_模块0_规则载体误导一级事故.md](file:///d:/eureka_agent/.trae/documents/20261017_模块0_规则载体误导一级事故.md)。
> **生命周期**：基线（少变）；变更走 append 区，不覆写已闭合结论。
> **依据**：W1 主会话 `ses_eb6f69addffegHDHyetrd7teGW`（16:45–16:52）；`.opencode/opencode.json`；`.opencode/rules/rules-0.md`；`.opencode/rules/rules-7.md`；`.eureka/rules/rules-7.md`；`.trae/skills/acp-skill-creator-6-1/references/stress-test-environment-guide.md`；`.trae/specs/{f24,f27,f30,f31}/`；`~/.config/opencode/opencode.json`（只读证据）。
> **上游一致性**：本支线不是 S5 波次内的功能支线，而是 **S5 W1 事故触发的横向整改支线**；与 S5 四锚的「锚点更新含 topology」纪律一致，不改变 S5 波次依赖。

---

## 〇、Why（为什么必须单独立支线）

2026-10-17，W1 主会话在启动时把「subagent 不得自行拉取 GN-004 / 不得自行向人类提问」读成了「subagent 不能拉」；在**未核对 `task` 权限 / `subagent_depth`** 的情况下，把嵌套的**不确定性（原文 "Unclear"）**当作「不能嵌套」；再叠加「1 subagent ≈0.9GB / 50+ 叶」的资源顾虑，进而认为「中层 subagent 无价值」，由主线程直接并行发出 9 个叶工作包，**越过了 S5「主线 → 支线（闭包单元）」的支线层**；其中 **f24/f30 的内部分层被压平**，而 **f27/f31 内部本就是扁平设计（不是缺陷）**，但同样被 S5 主线程越级直发叶。

这不是一次孤立的模型幻觉，而是**规则载体系统性误导**：

1. `.opencode/rules/rules-7.md`（开发侧实际加载面）是旧 v6，全文没有「嵌套」；`.eureka/rules/rules-7.md`（f23 迁移版）已明确「嵌套默认可用」「嵌套优先于返回-重调度」「治理族可被任意执行者拉起」，但**未进入开发 agent 的加载面**。
2. `.trae` 的压测指南仍保留 Trae 时代硬结论「`parallel-sub-agent` 无 `Task` 工具，无法直接拉起 GN-004」；S5 spec 仍以 `parallel-sub-agent` / `general_purpose_task` 命名，把旧平台能力假设一起带进 opencode。
3. `.opencode/rules-0` 的「主线程专属 / 不得自行拉取」是**独立性纪律**，但措辞容易被读成**能力缺失**；且没有定义「闸门包 → 主线程裁决 → `task_id` 续接」的合法回路。
4. 根 `AGENTS.md`、`.opencode` 与 `.eureka` 没有单一 canonical 语义源、没有同步测试、没有误导短语 lint；同一「AC 范式」存在多类漂移载体。

**结论**：只修一处措辞不够；必须建立一条独立支线，对根 `AGENTS.md`、`.opencode`（工程过程）与 `.eureka`（产品侧）做**全谱扫描、语义对齐、防复发测试、锚点留痕**。本支线自身也必须按修正后的集群语义设计委派（见 topology §七），作为「修复后范式」的参考实现。

---

## 一、目的与价值

- **总目的**：消除根 `AGENTS.md`、`.opencode` 与 `.eureka` 中会引起「能力 / 纪律 / 平台」三类误读的一切表述，建立唯一 canonical 语义与同步测试，确保**工程过程不再犯**、**产品侧不再犯**。
- **价值判据**：一个 fresh `general` subagent 只读修复后的根 `AGENTS.md` / `.opencode` / `.eureka` 活性面，即可正确回答：
  1. 子代理能否嵌套拉起子代理？——能，默认可用。
  2. 子代理能否自行拉 GN-004？——不应自行拉；GN-004 是主线程调度面；合法路径是闸门包 + 主线程拉起 + `task_id` 续接。
  3. 子代理能否直接问人类？——不应直接问；人类信号归主线程，子代理返回闸门包。
  4. 中层遇到 `[V]` 怎么办？——返回闸门包，不自行闭环；主线程裁决后按同一 `task_id` 续接。
  5. 嵌套子任务的 `task_id` 谁登记？——拉起方捕获、逐字上交，主线程按链登记。
  6. `parallel-sub-agent` / `general_purpose_task` 是什么？——Trae 时代别名，映射到 `general`，不得携带旧平台能力假设。
- **不可接受状态**：任何活性规则/技能仍出现「无 Task 工具」「无法直接拉起 GN-004」「不能嵌套」「subagent 不能向人类提问」等未加限定的能力断言；或根 `AGENTS.md`、`.opencode` 与 `.eureka` 对同一问题给出不同答案。

---

## 二、不变量（基线，少变）

| # | 不变量 |
|---|---|
| I1 | **单一 canonical 语义**：§三 表是根 `AGENTS.md`、`.opencode`、`.eureka` 的共同真相源；各活性载体是 canonical 的投影；任何差异必须显式登记为 `side-specific` 并附理由与同步测试。 |
| I2 | **能力 ≠ 纪律**：任何禁止性表述必须同时说明「这是纪律约束，不是能力缺失」以及「合法路径是什么」；禁止用「不能 / 无法 / 不存在」描述纪律禁止。 |
| I3 | **嵌套是常规形态**：`general` 子代理可再拉起子代理；`subagent_depth` 已启用；嵌套 `task_id` 必须链式登记。 |
| I4 | **GN-004 独立性**：GN-004 由主线程（或其显式提醒链）拉起；子代理不得自行闭环审查〔**2026-10-17 二次更正取代**：可在自身委派范围内自行发起并闭环，不得越级自行宣称闭合；见 §三 注 / §十 v3〕；但「不得自行拉取」≠「不能拉起」，合法路径 = 闸门包 → 主线程 → `task_id` 续接。 |
| I5 | **人类信号单一出口**：`question` / 人类裁决由主线程承载；子代理返回闸门包；禁止把「子代理不直接提问」写成「无法升级请示」。 |
| I6 | **平台别名不得携带能力假设**：`parallel-sub-agent` / `general_purpose_task` 只能作为 Trae 时代别名出现，且必须附 `→ general` 映射；不得在其上继续声明「无 Task 工具」等旧平台事实。 |
| I7 | **多载体同步**：`.opencode`（工程过程）与 `.eureka`（产品侧）必须通过 sync test；根 `AGENTS.md`（最高优先级载体）必须纳入 inventory 与 sync/lint，不得只做两侧而漏根载体；差异 = 0 或已登记 `side-specific`。 |
| I8 | **不触碰在飞 W1**：f32 不修改 W1 四支线在产文件；消费者同步走协调批。 |
| I9 | **锚点留痕**：事故档 + f32 四锚 + current-note + ANCHORSHISTORY + AGENTS.md 指针 + README 状态行，全部一跳可达。 |
| I10 | **双通道验证**：通道 A（静态 inventory/lint/sync）+ 通道 B（认知探针）全绿才闭合；红先证两跑制。 |
| I11 | **不删除历史**：旧表述以「已退役 / 见 canonical」指针保留；保留原文引文，不静默删除。 |

---

## 三、Canonical 语义表（已冻结 · V-f32-1 2026-10-17）

| # | 主题 | Canonical 表述 | 反例（禁止） | 检测方式 |
|---|---|---|---|---|
| K1 | 委派形态 | 嵌套与横向并行是常规形态；凡构成独立闭包单元的局部攻坚默认下沉；每层过「闭包 / 接口 / 净收益」三问。 | 「嵌套是例外 / 不确定 / 平台不支持」 | lint 关键词 + 认知探针 Q1 |
| K2 | `general` 能力 | `general` 可并行、可嵌套；可写**非保护路径**（`public/**`、`.anchors/**` 仍 deny，以运行期配置为准）；`subagent_depth` 已启用；`task` 权限为 allow。 | 「subagent 无 Task 工具 / 不能嵌套」；「可写任意文件」 | lint + 运行期配置取证 |
| K3 | GN-004 拉起 | 子代理**不得自行发起** GN-004 审查；GN-004 拉起路径 = 主线程（或其显式提醒链）`task`；`Geass`/`Homura` 拉起路径 = `governance_submit`，不得 `task` 直拉；遇 `[V]` 返回闸门包，主线程拉 GN-004 + 人类裁决后按同一 `task_id` 续接。 | 「subagent 不能拉 GN-004」；「主线程专属」无续接说明；「可拉 GN-004 做非闭环咨询」 | lint + 认知探针 Q2/Q4 |
| K4 | 人类信号 | 主线程是 `question` / 人类裁决的唯一出口；子代理**不得直接调用 `question`**；升级请示 = 返回闸门包；主线程调用 `question` 后按同一 `task_id` 续接。 | 「subagent 不能向人类提问」；「子代理可直接问，只要叫升级」；「只能回报，不能继续」 | lint + 认知探针 Q3 |
| K5 | 嵌套台账 | 每级 `task_id` 由拉起方从 `task` 工具结果捕获并逐字上交；主线程按「根 → 分支 → 叶」链式登记；续接任一节点用该节点 `task_id`。 | 「嵌套子任务 ID 主线程看不到，所以不能嵌套」 | lint + 链式登记样例 |
| K6 | 平台别名 | `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；只用于历史映射，不得携带旧平台能力结论。 | 「`parallel-sub-agent` 无 Task 工具，所以 general 也不能」 | lint + 类型映射表 |
| K7 | 闸门协议 | `[V]` / GN-004 / question 的合法回路 = 执行者返回闸门包（证据 + 选项 + 待决问题）→ 主线程拉 GN-004 + 裁决 → 同一 `task_id` 续接；批次边界闸门优先在委派前解决。 | 「中层遇闸门只能停，所以中层无用」 | lint + 认知探针 Q4 |
| K8 | 三面职责 | 根 `AGENTS.md` = 最高优先级载体；`.opencode` = 工程过程规则面；`.eureka` = 产品侧规则面；**三者共享 K1–K7**，side-specific 差异必须登记并测试。 | 「.eureka 有嵌套语义，.opencode 没有也行」；「AGENTS.md 不用管」 | sync test |
| K9 | 规则加载面 | 活性面至少 = 根 `AGENTS.md` + `.opencode/rules/*.md` + `.opencode/opencode.json` + `.opencode/skills/**`（按需）+ `.eureka/rules/**` + `.eureka/skills/**` + `.eureka/agents/**`；修正语义若只在 `.eureka`，必须同步到 `.opencode` 或显式声明加载路径。 | 「修正版在 .eureka 就够了」；「加载面只有 .opencode/rules」 | 加载面清单 + sync/lint 覆盖 |
| K10 | 误读判定 | 任何「不能 / 无法 / 不存在」句，必须区分：引擎能力 / 纪律禁止 / 平台别名 / 历史版本；至少写明一项。 | 未加限定的能力断言 | lint 规则 `capability-claim` |

> **冻结纪律**：K1–K10 经 V-f32-1（GN-004 + 人类）冻结后，任何修改走 append 变更区 + 新版本号；不得静默改写。
>
> **部分取代（2026-10-17 二次更正）**：K3「子代理不得自行发起」、K5「根 → 分支 → 叶」链式登记、§四 I4、§七 协议句中 GN-004 部分，已被更正取代——**子代理可在自身委派范围内自行发起并闭环 GN-004 审查（不得越级自行宣称闭合）；委派深度自定、不设上限**；现行正本 = `.opencode`/`.eureka` rules-7 §八/§十 + rules-0 §8.1（详情见 §十 v3）。`Geass`/`Homura` 拉起工艺归各自提示词。

---

## 四、闭合判据（C-f32-1..8）

| # | 判据 | 独立证据 |
|---|---|---|
| C-f32-1 | Canonical 语义表 K1–K10 冻结，且每条有正例/反例/检测方式/**落点**。 | spec §三 + GN-004 V-f32-1 记录 |
| C-f32-2 | `.opencode/**`、`.eureka/**`、根 `AGENTS.md` 全谱 inventory 完成；以**「文件 × 发现条目」**为行、允许多标签（能力声明/纪律约束/平台别名/闸门路径/台账归属/副本漂移）；另设**文件清单独立计数**（文件数 = 实际活性文件数）；无未登记文件、无未分类发现。 | `ledger/inventory_opencode.md` + `ledger/inventory_eureka.md` + `ledger/inventory_agents.md` + 文件计数 + 条目计数 |
| C-f32-3 | 误导短语 lint 脚本存在；活性面零未限定命中；红先证两跑（RED 预植旧句 → 断言红；GREEN 修复后 → 绿）。 | `test_reports/f32/lint/` + 两跑记录 |
| C-f32-4 | **多载体 sync test**（根 `AGENTS.md` + `.opencode` + `.eureka`，含 skills/agents 按需）通过：K1–K10 逐条一致；side-specific 差异 = 0 或已登记并附理由。 | `test_reports/f32/sync/` + 差异表 |
| C-f32-5 | 升级-续接协议（K3/K4/K7）在根 `AGENTS.md`、`.opencode`、`.eureka` 各活性载体中有可执行描述与至少一个样例；不得只写「提醒主线程」。 | 规则 patch + 样例 + checklist |
| C-f32-6 | 消费者污染清零或登记：S5 四支线旧类型名 / 无续接表述 / 压测指南旧结论，全部修复或进入协调批；活性面不再出现未限定旧结论。 | `ledger/consumer_sync.md` + lint 结果 |
| C-f32-7 | 通道 B 认知探针通过：fresh `general` 阅读修复后活性面，Q1–Q6 全部答对；修复前同问卷应红（红先证）。 | `test_reports/f32/probe/` + 两跑记录 |
| C-f32-8 | GN-004 T3 + 人类闭合；事故档 / current-note / ANCHORSHISTORY / AGENTS.md / README 全部留痕。 | 审查记录 + 锚点 diff |

---

## 五、产出与接口

### 5.1 产出

1. `ledger/canonical_semantics.md`（K1–K10 冻结稿 + 正例/反例/检测方式）
2. `ledger/inventory_opencode.md`（`.opencode/**` 全谱 inventory）
3. `ledger/inventory_eureka.md`（`.eureka/**` 全谱 inventory）
3b. `ledger/inventory_agents.md`（根 `AGENTS.md` 最高优先级载体 inventory + 指针条款）
4. `ledger/reconcile_plan.md`（逐项修复/别名/退役/协调 + 影响面 + 回退点）
5. `ledger/consumer_sync.md`（S5 specs / AGENTS / 压测指南 / README 消费面同步）
6. `test_reports/f32/lint/`（误导短语 lint 脚本 + 两跑记录）
7. `test_reports/f32/sync/`（多载体同步测试 + 差异表）
8. `test_reports/f32/probe/`（认知探针问卷 + 两跑记录）
9. `test_reports/f32/snapshots/`（P0/全量补丁前快照）
10. 事故档 + f32 四锚 + 锚点更新

### 5.2 接口

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| `.opencode` 规则/技能 | 修正后的工程过程语义 | 现行 `.opencode/**` | `.opencode/rules/**`、`.opencode/skills/**` |
| `.eureka` 规则/技能/agents | 修正后的产品侧语义 | 现行 `.eureka/**` | `.eureka/rules/**`、`.eureka/skills/**`、`.eureka/agents/**` |
| S5 W1 四支线 | 消费者同步结论 | 四支线 spec/tasks | 只读；修复走协调批 |
| `AGENTS.md` / current-note / ANCHORSHISTORY / README | 一级事故留痕指针 | 人类授权 | 锚点写面 |
| GN-004 | T1/T2/T3 审查 | 四锚 + 事故档 | 审查记录 |

---

## 六、红线

| # | 红线 |
|---|---|
| R1 | 不修改 `public/**`；本支线无契约变更。 |
| R2 | 不修改 W1 在飞四支线文件；消费者同步必须等协调结论。 |
| R3 | 不删除任何历史规则/技能/旧表述；只做「退役 + 指针 + 原文引文」。 |
| R4 | 不把「修复」做成「让 subagent 自行拉 GN-004」；保持 GN-004 独立性，只补合法升级-续接路径。 |
| R5 | 不以「`.eureka` 有就够了」为由跳过 `.opencode`；根 `AGENTS.md` 与两侧必须同步测试。 |
| R6 | 不在未过 V-f32-1/2 前改 `.opencode/**` / `.eureka/**` 活性面；先快照后补丁。 |
| R7 | 不把认知探针做成「读一遍规则就通过」；必须用 fresh `general` + 固定问卷 + 红先证。 |
| R8 | 不静默改写旧结论；必须保留旧表述引文与「已退役 / 见 canonical」指针。 |

---

## 七、[V] 价值判断节点

| # | 节点 | 触发时机 | 闸门 |
|---|---|---|---|
| **V-f32-1** | Canonical 语义 K1–K10 冻结 | W1/W4 完成后、补丁前 | GN-004 独立审查 + 人类裁决（双重闸门） |
| **V-f32-2** | 补丁计划与多载体差异处置 | W4 完成后、W5/W6 前 | GN-004 + 人类裁决 |
| **V-f32-3** | 整改闭合 | W8 完成后、事故档关闭前 | GN-004 T3 + 人类裁决 **（已裁决：2026-10-18 人类批准「批准F32闭合」）** |

> **人类授权（2026-10-17）**：人类指令「修，让 F32 修完……直至你认为可以交给我活测、继续 W1 为止（注意，为了修 F32，现在 W1 已经暂停）」= **V-f32-1 / V-f32-2 批准**；W1 暂停，f32 进入执行期；V-f32-3 仍待整改完成后人类裁决。

> **本支线自身的闸门协议**：**S5 主线程 = 闸门主线程；f32 L1 = `general` 分支代理**（由 S5 主线程拉起）。L2 中层在 V 节点返回闸门包（证据 + 选项 + 待决问题），不自行拉 GN-004 / question；L2 经 f32 L1 中继到 S5 主线程；S5 主线程拉起 GN-004 + 人类裁决后，用**被续接节点自身的 `task_id`** 续接 L2/L3。该协议同时作为 K3/K4/K7 的参考实现。**〔2026-10-17 二次更正取代 GN-004 部分**：子代理可在自身委派范围内自行发起并闭环审查；`question` 归主线程不变**〕**

**闸门包样例（D2 修正 · 最小字段）**：

```yaml
gate_id: V-f32-1
node: f32/L2-R
parent_task_id: <L1-f32 的 task_id>
chain_path: f32/R
resume_target_task_id: <L2-R 的 task_id>
current_artifacts:
  - .trae/specs/f32-guidance-reconciliation/ledger/canonical_semantics.md
  - .trae/specs/f32-guidance-reconciliation/ledger/inventory_opencode.md
  - .trae/specs/f32-guidance-reconciliation/ledger/inventory_eureka.md
evidence:
  - <文件 + 行号 + 原文摘录>
options:
  - A. 按草案冻结 K1–K10
  - B. 修正指定条目后冻结（附修正点）
  - C. 暂缓冻结，退回 W1/W4
pending_question: "K3 是否同意『子代理不得自行发起 GN-004，合法路径 = 主线程拉起 + task_id 续接』？"
```

---

## 八、证据与回退

- **证据落点**：`.trae/specs/f32-guidance-reconciliation/ledger/` + `test_reports/f32/`。
- **改前快照**：`test_reports/f32/snapshots/`（P0 补丁前 + 全量补丁前，逐文件）。
- **回退**：按快照逐文件恢复；不删除历史副本；若 f32 失败，保留事故档 + canonical 草案，current-note 登记「整改未闭合」。
- **事故档**：`.trae/documents/20261017_模块0_规则载体误导一级事故.md`（本支线唯一事故入口）。

---

## 九、三段交接

- **(1) 工程过程**：2026-10-17 事故取证（W1 会话 16:45–16:52 + 多类规则载体〔AGENTS.md + .trae/.opencode/.eureka〕+ Trae 压测指南 + S5 四支线）→ 一级事故定级 → 事故档落盘 → f32 四锚 + note 建立 → GN-004 T1 四轮=警示放行 → 人类 2026-10-17 授权 V-f32-1/2、W1 暂停 → W0–W8 主线程内联执行（W1 零改写）→ 补丁 + lint/sync/probe 落盘 → **T3 第四次=警示放行** → P0 传染源清除批 → 二次更正批（GN-004 方向 / 深度语义）→ 元污染清污批 → **人类 2026-10-18 批准「批准F32闭合」**。
- **(2) 交接状态**：**已闭合（2026-10-18 人类批准「批准F32闭合」）**。
- **(3) 最终结果**：补丁 + 证据落盘（`ledger/closure.md §一/§二`）；H-1~H-6 全修复；T1 四轮 + T3 第四次 = 警示放行；闭合登记 = `ledger/closure.md §六`。

---

## 十、修订记录（append-only）

- v1（2026-10-17）：初版。一级事故整改支线；K1–K10 canonical 语义；9 WP；C-f32-1..8；V-f32-1..3；自身采用 L1→L2→L3 + 闸门返回-续接协议。
- v2（2026-10-17 T1 两轮复审修正）：A1/A2（L1 定义 / L2 非并行）、A3/A4/A5（inventory 粒度 / 证据落点 / 草案时序）、B1/B2/B3（事故表述 / Unclear+未取证+资源顾虑 / AGENTS.md 第四载体）、C1–C4（K3 不得自行发起 / K4 不得直接 question / K2 非保护路径 / K9 多载体加载面）、D1/D2（链式登记 / 闸门包样例）、E1–E4（隔离 fixture / 能力≠纪律 / RED 前移 / lint 宽正则）、F1–F3（E13 / s0401 / 四支线复审触发）、G1/G2（旧口径 / 运行态）、H1（S5 横向整改登记）已加，总门关系待人类。R-01–R-08 已按两轮复审修正；**残留见第三次复审（I1/C-f32-5/W4/事故档 §2.1 item 3/W0 parent/两处旧状态/v2 过度声明）**。**未宣告 T1 PASS；待完整复审。**（**历史条目；T1 已由人类 2026-10-17 收口；当前状态见 §九**）
- v3（2026-10-18 闭合批）：① **部分取代登记**（2026-10-17 二次更正）：K3 / K5 / §四 I4 / §七 协议句（GN-004 部分）→ **子代理可在自身委派范围内自行发起并闭环；深度自定、不设上限**（现行正本 = `.opencode`/`.eureka` rules-7 §八/§十 + rules-0 §8.1）；② 追加批登记：P0 传染源清除批 / 二次更正批 / 元污染清污批（见 `ledger/closure.md §六`）；③ 终态化：§九 → 已闭合、V-f32-3 已裁决；闭合登记 = `ledger/closure.md §六`。（**append 变更，不改写 v1/v2 原文**）
