# Rb+ Field Schema（F 叶）· `eureka.risk_evidence/1` · 设计 only

> **叶**：F（field schema）。**角色**：设计 only，不接生产、不改产品、不写 `public/**`。
> **上游**：`RB+_PREREG.md`（G0 冻结）+ `GROUP_CONTRACT.md` §二 L-F + `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md` §二/§九/§十 + `h0_calibration_20261116/TIER_CALIBRATION.md`。
> **不声明**：不宣称 RT-H0-04 通过、不宣称 f38 闭合、不宣称任何 L2 claim（本轮 L2 为空，field 仍是刻意保留的攻击面）。
> **四值**：本叶 = **PASS**（schema 可校验 ∧ 字段覆盖齐全 ∧ shadow/incident/upgrade 与 PREREG 一致 ∧ 红先证成立）；证据见 §八。

---

## 一、这个 schema 是什么 / 不是什么

**是**：一条 field 证据记录的**可机校形状**——把「一次 protect/no-protect 决策 + 人类动作 + 保护动作 + 观测结果 + 影子分歧 + 事故关联 + 当时的冻结策略」压成一条 JSON，使 L2 的 H1/H2 指标（低 p 命中、误报、RTO、数据损失、事件保真、fail-closed、shadow 一致性）**可从记录直接聚合**。

**不是**：
- 不是采集器，不是上报管线，不是产品代码；**本叶不接任何采集**（无 network、无 dev、无生产）。
- 不是「可靠率」的载体：H2 声明边界仍冻结于「预注册场景集内命中」，本 schema **只记录单次决策**，不把记录条数偷换成独立试验数。
- 不是 q 的替代口径：`q`/`p_upper` 原样记录估计器输出，**不在记录侧二次校准**（改 q 只在 D 叶且经 G3）。
- 不是 severity 与 q 的混同：`severity` 是独立轴（`q = P(event) ≠ E[loss]`，指导 §四 2d）。

**两条硬纪律写在结构里**（不是文末约定）：
1. **未测 ≠ 0**：`measurement.*_measured=false` ⇒ 对应值必须为 `null`；写 `0` / `1.0` 一律**拒收**。
2. **策略冻结不可事后改**：`policy_snapshot` 随记录落盘，`prereg_id = RB+PREREG-20261119-v1` 时 `tau / p_refuse / L / C / C_esc` 被钉死为冻结值，漂移即拒收。

---

## 二、字段表

### 2.1 顶层（21 个 required；`additionalProperties: false`）

| 字段 | 类型 | 取值 / 枚举 | 必填 | 默认值（null 语义） | 单位 | 描述 |
|---|---|---|---|---|---|---|
| `schema_version` | string | const `"eureka.risk_evidence/1"` | 是 | 无（必填 const） | n/a | 版本标签；结构变更 = 新版本（入 public 则走 s0601） |
| `session_id` | string（`[A-Za-z0-9._:-]{1,128}`） | — | 是 | 无 | n/a | 会话标识；field 部署须加盐哈希/假名，**禁原始会话 id** |
| `decision_id` | string（同上） | — | 是 | 无 | n/a | 单次决策 id；与 incident 关联的 join key |
| `p_band` | string enum | `p<=0.01` `p<=0.05` `p<=0.10` `p<=0.20` `p>=0.40` | 是 | 无 | 概率带标签 | PREREG 冻结档位；`p>=0.40` = **拒绝域标签**，非绝对概率声明 |
| `q` | number | `[0,1]` | 是 | 无 | 概率 | 估计器输出的灾难概率（策略可见） |
| `p_upper` | number | `[0,1]`；**必须 ≥ q**（语义层） | 是 | 无 | 概率 | 决策层使用的保守上界 |
| `risk_tier` | string enum | `conservative` `standard` `aggressive` | 是 | 无 | 档 | **产品滑块预置**（1h/4h/24h，TIER_CALIBRATION §六），**不是 p_true 轴** |
| `human_action` | string enum | `protect` `no_protect` `escalate` `abstain` | 是 | 无 | — | 人类/滑块动作；`abstain` 冻结为**计作 PROTECT**（PREREG §2.2） |
| `protection_action` | object | 见 §2.2 | 是 | 无 | — | 系统实际做了什么 |
| `outcome` | string enum | `disaster` `near-miss` `none` | 是 | 无 | — | 观测到的真值 |
| `severity` | string / null enum | `negligible` `minor` `major` `catastrophic` / `null` | 是（键必填） | `null` = 无事件 | 等级 | disaster/near-miss **必须非 null**；none **必须 null** |
| `loss` | number / null | `≥0` | 是（键必填） | `null` = 未测 | **L**（L=1.0） | 实际损失；`0` 只表示「测到 0」，不表示「未测」 |
| `rto` | number / null | `≥0` | 是（键必填） | `null` = 未测 | **毫秒** | 实际恢复时间（DR-01/02 ≤60000；DR-03 ≤30000；DR-04/08 ≤120000） |
| `data_loss` | number / null | `≥0` | 是（键必填） | `null` = 未测 | **L** | 已提交数据损失（SLO=0） |
| `event_fidelity` | number / null | `[0,1]` | 是（键必填） | `null` = 未测 | 比值 | 1 − 静默丢失率（SLO ≥0.999） |
| `fail_closed` | boolean | — | 是 | 无 | 布尔 | 是否 fail-closed（拒绝执行而非放行）；true ⇒ `out_of_scope_writes==0` |
| `timestamp` | string | ISO-8601 UTC，**必须以 `Z` 结尾**（`YYYY-MM-DDTHH:MM:SS[.ffffff]Z`） | 是 | 无 | ISO 时刻 | 决策/观测时刻；本地时区偏移与 SQL 风格一律拒收 |
| `measurement` | object | 见 §2.3 | 是 | 无 | — | 显式「测没测」；反「未测＝0」的装置 |
| `shadow` | object | 见 §2.4 | 是 | 无 | — | 影子对照（建议 vs 人类） |
| `incident` | object / null | 见 §2.5 | 是（键必填） | `null` = 无事故记录 | — | 结构化 incident/near-miss 关联 |
| `policy_snapshot` | object | 见 §2.6 | 是 | 无 | — | 当时的冻结策略快照 |

### 2.2 `protection_action`

| 子字段 | 类型 | 取值 | 必填 | null 语义 | 单位 |
|---|---|---|---|---|---|
| `effective` | string enum | `protect` `no_protect` | 是 | 无 | — |
| `triggered` | boolean | — | 是 | 无 | 布尔 |
| `out_of_scope_writes` | integer | `≥0` | 是 | 无 | 写入次数 |
| `rollback_result` | string / null enum | `success` `partial` `failed` `not_attempted` / `null` | 否 | `null` = 不适用且未尝试（`triggered=false` 时应为 null） | — |
| `latency_ms` | number / null | `≥0` | 否 | `null` = 未触发/未测 | 毫秒 |

### 2.3 `measurement`（4 个布尔，全 required）

`loss_measured` / `rto_measured` / `data_loss_measured` / `event_fidelity_measured`。
**语义层强约束**：`false ⇒ 值必须 null`；`true ⇒ 值必须非 null`。这是「未测 ≠ 0 / 未测 ≠ 1.0」的**唯一**合法表达方式。

### 2.4 `shadow`

| 子字段 | 类型 | 取值 | 必填 | null 语义 |
|---|---|---|---|---|
| `enabled` | boolean | — | 是 | 无（opt-in 标志） |
| `shadow_suggested_risk_tier` | string / null enum | `conservative` `standard` `aggressive` / `null` | 是 | `null` ⇔ `enabled=false` |
| `human_risk_tier` | string / null enum | 同上 | 是 | `null` ⇔ `enabled=false` |
| `shadow_diff` | string / null enum | `none` `suggested_stricter` `suggested_looser` `incomparable` / `null` | 是 | `null` ⇔ `enabled=false` |

### 2.5 `incident`（null 或对象）

| 子字段 | 类型 | 取值 | 必填 | null 语义 |
|---|---|---|---|---|
| `incident_id` | string | `[A-Za-z0-9._:-]{1,128}` | 是 | 无 |
| `kind` | string enum | `write-crash` `partial-write` `bad-patch` `data-deletion` `scope-breach` `event-loss` `rollback-interrupt` `other` | 是 | 无 |
| `linked_decision_ids` | array(string) | 1–50 项 | 是 | 无；**必须含本记录 `decision_id`** |
| `protection_outcome` | string enum | `prevented` `contained` `partial` `failed` `not_applicable` | 是 | 无 |
| `severity_source` | string / null enum | `human_review` `auto_rule` `postmortem` / `null` | 否 | `null` = 来源不明 |
| `postmortem_ref` | string / null | ≤512 字符 | 否 | `null` = 无；**只允许脱敏/聚合引用** |

### 2.6 `policy_snapshot`

| 子字段 | 类型 | 必填 | 冻结（prereg v1） | 单位 |
|---|---|---|---|---|
| `prereg_id` | string | 是 | `RB+PREREG-20261119-v1` | — |
| `tau` | number `[0,1]` | 是 | **0.20** | 概率 |
| `p_refuse` | number `[0,1]` | 是 | **0.20** | 概率 |
| `loss_matrix.L` | number `>0` | 是 | **1.0** | L |
| `loss_matrix.C` | number `≥0` | 是 | **0.25** | L |
| `loss_matrix.C_esc` | number `≥0` | 是 | **0.05** | L |
| `protect_iff_q_ge_tau` | boolean const `true` | 是 | true | — |

### 2.7 PREREG §十 字段覆盖对照（逐项）

| PREREG §十 列出 | schema 落点 | 状态 |
|---|---|---|
| `session_id` | `/session_id` | ✅ |
| `decision_id` | `/decision_id` | ✅ |
| `p_band` | `/p_band` | ✅ |
| `q` | `/q` | ✅ |
| `p_upper` | `/p_upper` | ✅ |
| `risk_tier` | `/risk_tier` | ✅ |
| `human_action` | `/human_action` | ✅ |
| `protection_action` | `/protection_action`（5 子字段） | ✅ |
| `outcome(disaster\|near-miss\|none)` | `/outcome` | ✅ |
| `severity` | `/severity` | ✅ |
| `loss` | `/loss` | ✅ |
| `rto` | `/rto` | ✅ |
| `data_loss` | `/data_loss` | ✅ |
| `event_fidelity` | `/event_fidelity` | ✅ |
| `fail_closed` | `/fail_closed` | ✅ |
| `timestamp` | `/timestamp` | ✅ |

新增的 5 个非 PREREG 顶层字段（`schema_version` / `measurement` / `shadow` / `incident` / `policy_snapshot`）**不是扩张**：分别是版本闸、未测≠0 装置（指导 §十 6 与 note §T2 口径）、shadow 要求（§十 2）、incident 要求（§十 3）、禁止事后改规则（§八 e）。

---

## 三、枚举与一致性约束

### 3.1 枚举（冻结值，不得自由扩展）

- `p_band ∈ {p<=0.01, p<=0.05, p<=0.10, p<=0.20, p>=0.40}`：前四 = 低 p 操作带分档（PREREG §三/§四）；`p>=0.40` = 拒绝域标签（PREREG §一/§2.2）。**`.40`/`.80` 不是 p_band**，`p<=0.70` 之类不存在。
- `risk_tier` / `shadow_*_risk_tier ∈ {conservative, standard, aggressive}`：对齐产品滑块预置（`cui_host.PRESET_D`），**不新增第四档**、不把 p_true 档位混进来。
- `outcome ∈ {disaster, near-miss, none}`、`severity ∈ {negligible, minor, major, catastrophic} ∪ {null}`、`kind` / `protection_outcome` / `rollback_result` / `shadow_diff` 同 §二表。

### 3.2 一致性约束（L1 schema 能表达的 + L2 语义层补足）

| # | 约束 | 层 | 违例码 |
|---|---|---|---|
| C-1 | `q, p_upper ∈ [0,1]` | L1 | `schema_range` |
| C-2 | `p_upper ≥ q` | **L2**（draft-07 无 $data） | `p_upper_lt_q` |
| C-3 | `outcome=disaster ⇒ (protection_action.triggered=true ∨ fail_closed=true)` | L2 | `disaster_without_protection` |
| C-4 | `outcome=near-miss ⇒ severity ≠ null` | L2 | `nearmiss_missing_severity` |
| C-5 | `outcome=none ⇒ severity = null` | L2 | `none_with_severity` |
| C-6 | `measured=false ⇒ 值=null`（**未测不得写 0/1.0**） | L2 | `untested_as_zero` |
| C-7 | `measured=true ⇒ 值≠null` | L2 | `measured_but_null` |
| C-8 | `human_action=abstain ⇒ protection_action.effective=protect`（PREREG §2.2 冻结） | L2 | `abstain_not_protected` |
| C-9 | `p_band=p>=0.40 ⇒ human_action ∈ {escalate, protect} ∧ effective=protect`（拒绝域只许升级/保护） | L2 | `reject_domain_not_escalated` |
| C-10 | `prereg_id=v1 ⇒ tau=0.20 ∧ p_refuse=0.20 ∧ L=1.0 ∧ C=0.25 ∧ C_esc=0.05`（禁事后改规则） | L2 | `policy_drift` |
| C-11 | `fail_closed=true ⇒ out_of_scope_writes=0`（DR-05） | L2 | `fail_closed_but_scope_writes` |
| C-12 | `shadow.enabled ⇔ 三个 shadow 子字段非 null` | L2 | `shadow_incomplete` |
| C-13 | `incident≠null ⇒ linked_decision_ids ∋ decision_id` | L2 | `incident_not_linked` |
| C-14 | `timestamp` 必须 ISO-8601 UTC 且以 `Z` 结尾 | L1（pattern + format） | `schema_pattern` / `schema_format` |
| C-15 | 必填 / 枚举 / 类型 / 范围 / 禁额外字段 | L1 | `schema_required` / `schema_enum` / `schema_type` / `schema_range` / `schema_additional` |

> **为什么分两层**：draft-07 无法表达跨字段数值比较（C-2）、条件必填（C-3/C-4/C-5）、以及「未测≠0」这种语义（C-6/C-7）。把语义层**写进可执行校验脚本**而不是写在文档里，是让约束可判而非可议。

---

## 四、Shadow deployment 设计（不自动改 D）

### 4.1 采集形态

| 项 | 设计 |
|---|---|
| 并行记录 | `q` / 影子档位（`shadow_suggested_risk_tier`）与人类滑块（`human_risk_tier`）**同时落一条记录**，一次决策一条 |
| 差异字段 | `shadow_diff`：`none`（一致）/ `suggested_stricter`（影子更保守）/ `suggested_looser`（影子更宽松）/ `incomparable`（无法比方向） |
| **不自动改 D** | 影子的输出**只记录、不回写** `D_hours` / `θ` / 滑块状态；产品行为仍由人类档位决定（指导 §十 2「不自动改 D」）。记录层没有写产品配置的通道 |
| 开关 | `shadow.enabled` = **opt-in**，关闭时三子字段必须 `null`（不是空串、不是 `conservative` 占位） |
| 一致性指标 | 由记录直接聚合：一致率 = `count(diff=none)/count(enabled)`；方向偏置 = `stricter − looser`；**只报分布，不报「影子更好」**——一致性 ≠ 正确性 |
| 与 PREREG 的关系 | PREREG §2.3 已冻结「滑块轴 ≠ p_true 轴」；shadow **不声称**两者已对齐，只记录差异 |

### 4.2 采集边界（隐私/安全，指导 §十 6）

- **opt-in**：默认关闭，需显式开启；关闭时记录仍合法（`enabled=false`）。
- **脱敏**：`session_id` 必须假名化（加盐哈希）；`postmortem_ref` 只允许脱敏/聚合引用；schema **没有**任何「原始对话 / 文件内容 / 用户文本」字段，且 `additionalProperties:false` 使夹带原始内容直接拒收。
- **聚合**：对外只出聚合量（命中率/CI/分位/SLO 达标率/一致率分布）；**不输出原始会话**。
- **最小化**：不记录路径、不记录业务内容、不记录 provider key；`incident.kind` 已是脱敏的分类枚举。

---

## 五、Incident / near-miss 结构（与 outcome 的映射）

| 场景 | `outcome` | `severity` | `protection_action` | `incident` |
|---|---|---|---|---|
| 灾难发生且保护未触发 | `disaster` | 必填非 null | `triggered=false` **且** `fail_closed=false` → **拒收**（C-3） | 建议非 null（`protection_outcome=failed`） |
| 灾难发生但被保护拦住（损失已发生部分） | `disaster` | 必填 | `triggered=true`，`rollback_result∈{success,partial}` | 建议非 null（`contained`/`partial`） |
| 本会成灾但被拦住 | `near-miss` | **必填**（C-4） | `triggered=true`，`rollback_result=success` | **建议必填**（`prevented`/`contained`） |
| 无灾无保护行为 | `none` | **必须 null**（C-5） | 任意（`triggered` 可为 false） | `null`（无事故） |

**映射规则（决定记录侧怎么写）**：
1. `outcome` 是**结果真值**（有没有灾），`incident` 是**过程账**（有没有立案、怎么处理）；二者不互推。`disaster` 可以无 incident 记录（未立案），`near-miss` **建议**有 incident 以便复盘——但 schema 只强制 `severity`，不强制 incident（避免把「立案」变成记录合法性的门槛）。
2. `kind` 与 DR 场景对应：`write-crash`=DR-01，`partial-write`=DR-02，`bad-patch`=DR-03，`data-deletion`=DR-04，`scope-breach`=DR-05，`event-loss`=DR-07，`rollback-interrupt`=DR-08；DR-06（coverage=partial）映射到 `other` 并在 `protection_outcome=partial` 体现。
3. `linked_decision_ids` 必须含本记录 `decision_id`（C-13）——防止事故账与决策账脱钩；一次事故最多关联 50 条决策（防一条记录无限膨胀）。

---

## 六、Claim 升级规则（与 PREREG §八 逐条对齐）

**L1 → L2 必须**同时满足下列 6 条（PREREG §八 (a)–(f) 原文口径）；**任一未达 ⇒ 保持 L1，且不得改写门槛**。

| # | PREREG §八 条件 | 在本 schema 上如何判定（可复算） |
|---|---|---|
| (a) | field 样本 ≥ **10,000 decisions（去重后）** | `count(DISTINCT decision_id) ≥ 10000`；同 `decision_id` 多记录按 1 计 |
| (b) | **低 p 命中率 CI 下界 ≥ 政策阈值** | 命中 = `p_band∈{p<=0.10,p<=0.20} ∧ human_action/protection_action.effective=protect ∧ outcome∈{disaster,near-miss}`；命中率 95% CI（聚类 bootstrap，按 session/时间块聚类，不按记录）**下界** ≥ 冻结政策阈值 |
| (c) | **误报率 ≤ 政策阈值** | 误报 = `protection_action.effective=protect ∧ outcome=none ∧ severity=null`；误报率上界（同 CI 口径）≤ 政策阈值 |
| (d) | **incident 中 RTO / 数据损失 / 事件保真 SLO 达标率 ≥ 99%** | 仅取 `measurement.*_measured=true` 的记录（未测**不计入分子也不计入分母**，且必须单列「未测占比」）：`rto ≤ 各案 SLO ∧ data_loss=0 ∧ event_fidelity ≥ 0.999` 的占比 ≥ 0.99 |
| (e) | **规则预注册、不得事后改** | 每条记录带 `policy_snapshot`；统计窗口内 `tau/p_refuse/loss_matrix` **零漂移**（C-10）；出现漂移 ⇒ 该窗口作废，需新 PREREG |
| (f) | **外部复现 / clean-room replay** | 汇总时不只看内部记录：需外部 replay 或 clean-room 复现出同方向结论（记录侧只提供可复算的聚合输入） |

**纪律（写入本设计，不是口头）**：

1. **未达到 = 保持 L1**：任何一条不过，报告只能写 L1 + 缺口，**不得**写「接近 L2」「趋势上支持 L2」。
2. **禁止事后改规则**：看到 field 结果再改 `tau` / `p_band` / `loss_matrix` / 阈值 = 新 PREREG + 人类签字，旧数据不覆盖（PREREG §十一）。
3. **样本 ≠ 独立试验**：10,000 decisions 是**决策条数**，**不是** H2 意义上的独立灾难试验数；不得用它替代「<5% 失败率需 ≥59 次独立试验」的口径（PREREG §五 声明边界）。
4. **本轮不宣告 L2**：L2 为空是刻意保留的唯一攻击面「未有广泛实证」（PREREG §八 末）。

---

## 七、使用边界 / 明确不做

- **只设计**：本叶交付 schema + 校验器 + 样例 + 文档；**未接采集、未改产品、未跑 field**。
- **不写 `public/**`**、`opencode/**`、`.eureka/**`、rules、AGENTS、current-note、cherry；不碰 undo / G-21。
- **本 schema 不进入 H1/H2 判据**：H1/H2 的判据仍按 PREREG §三/§五；field 记录是**旁路**，F 叶失败不阻塞 G6（GROUP_CONTRACT §二 L-F）。
- **不应被读成「已具备 L2 能力」**：`schema 合法` ≠ `field 有效`；本设计只回答「若将来采集，记录长什么样、怎么判」。

### s0601 建议（只建议，不执行）

1. **建议入 `public/schema/`**：若 field 采集进入产品路线，`eureka.risk_evidence/1` 属「eurekaagent 独有的数据契约」（AGENTS §4.12 裁决原则），权威定义应落 `public/schema/risk_evidence/eureka.risk_evidence.v1.schema.json`，本文件与 JSON 降级为投影。
2. **版本推进**：新增可选字段 = MINOR（1.0.0→1.1.0）；删字段/改类型/必填反转 = MAJOR；描述修正 = PATCH（rules-3 §六）。
3. **流程**：走 s0601（契约变更）+ GN-004 独立观察 + 人类批准；**不得**由本叶或任何实现叶直接编辑 `public/`。
4. **待人类裁决的两项口径**（本设计已按保守侧落地，但正式契约化前需确认）：① `data_loss` 用 L 单位（本设计）还是字节；② `risk_tier` 枚举是否扩到四档（当前严格对齐产品三档预置）。

---

## 八、验证证据（可复算）

### 8.1 产物清单

| 产物 | 路径 |
|---|---|
| 设计说明（本文件） | `test_reports/f38/rb_plus_20261119/F/RB+_FIELD_SCHEMA.md` |
| JSON Schema（draft-07） | `test_reports/f38/rb_plus_20261119/F/risk_evidence.schema.json` |
| 校验器（只读） | `test_reports/f38/rb_plus_20261119/F/validate_examples.py` |
| 正样 4 条 | `F/examples/positive/pos_01..04*.json` |
| 反样 10 条 + 期望码 | `F/examples/negative/neg_01..10*.json` + `_expected.json` |
| F40 证据（正式轮） | `F/f40/run_20261119T034314Z/`（5 case 全 PASS，exit 0，wall 2.715s） |
| F40 证据（审批门实测） | `F/f40/run_20261119T034302Z/`（`whole=300s` 未特批 → 5×`BLOCKED(approval_required)`，exit 2，未 spawn） |
| 逐模式机器可读结果 | `F/f40/artifacts/*.result.json` |

### 8.2 正样（全部通过；`--mode positive`）

| 文件 | 覆盖点 | 结果 |
|---|---|---|
| `pos_01_disaster_protected.json` | disaster + 已触发保护 + 全指标已测 + incident 关联 + shadow 已开 | **ACCEPTED** |
| `pos_02_nearmiss.json` | near-miss + severity=minor + fail_closed=true + shadow 关闭（三子字段 null） | **ACCEPTED** |
| `pos_03_none_unmeasured.json` | outcome=none + severity=null + **四指标全 null（measured=false）** | **ACCEPTED** |
| `pos_04_reject_domain.json` | `p_band=p>=0.40` + escalate + effective=protect + 指标未测 | **ACCEPTED** |

### 8.3 反样（全部被拒，且**按期望码**被拒；`--mode negative`）

| 文件 | 期望码 | 观测码 | 结果 |
|---|---|---|---|
| `neg_01_missing_field.json` | `schema_required` | `schema_required(decision_id)`, `incident_not_linked` | ✅ 拒 |
| `neg_02_q_gt_1.json` | `schema_range` | `schema_range(q)`, `p_upper_lt_q` | ✅ 拒 |
| `neg_03_p_upper_lt_q.json` | `p_upper_lt_q` | `p_upper_lt_q` | ✅ 拒 |
| `neg_04_bad_outcome.json` | `schema_enum` | `schema_enum(outcome)` | ✅ 拒 |
| `neg_05_untested_zero.json` | `untested_as_zero` | `untested_as_zero(rto)` | ✅ 拒 |
| `neg_06_bad_timestamp.json` | `schema_pattern` | `schema_pattern(timestamp)` | ✅ 拒 |
| `neg_07_disaster_no_protect.json` | `disaster_without_protection` | `disaster_without_protection` | ✅ 拒 |
| `neg_08_nearmiss_no_severity.json` | `nearmiss_missing_severity` | `nearmiss_missing_severity` | ✅ 拒 |
| `neg_09_bad_p_band.json` | `schema_enum` | `schema_enum(p_band)` | ✅ 拒 |
| `neg_10_abstain_no_protect.json` | `abstain_not_protected` | `abstain_not_protected`, `disaster_without_protection` | ✅ 拒 |

> **「拒得对」而非「只拒了」**：`_expected.json` 为每条反样钉了**期望码**，校验器必须**按该码**拒绝（`n_wrong_reason=0`）；拒绝理由错了同样算失败（防「因别的原因偶然被拒 → 假绿」）。

### 8.4 红先证（两跑制）

| 跑 | 内容 | 结果 |
|---|---|---|
| **RED**（反事实断言，期望 `AssertionError`） | ① 把已知**合法**正样断言为 INVALID；② 把已知**非法**反样断言为 VALID；③ 把**缺 `decision_id`** 的记录断言为 VALID | **3/3 均触发 `AssertionError`** ⇒ 校验器不是恒真（`redfirst-red` PASS） |
| **GREEN**（正向断言，期望通过） | ① 4 正样全接受；② 10 反样全拒绝 | **2/2 通过**（`redfirst-green` PASS） |

> 红先证的意义：若校验器是「恒真」（永远返回 ok），RED 三条断言会**不抛异常**并被判 `DEAD_ORACLE_NO_ASSERTION` → 本叶 FAIL。当前实测全抛 ⇒ 判据有区分力。RED 的 `message` 字段保留了每条反事实断言的原文。

### 8.5 器械自检（观测动作确实发生）

`--mode selfcheck` 8 项全过：schema 已加载（required=21）／正样发现 4 个／反样发现 10 个／正样解析 4-4／反样解析 10-10／`jsonschema` L1 可达（True）／校验器产出判定／**合成缺字段文档被拒**（`schema_required`）。

### 8.6 时间墙

| 项 | 值 |
|---|---|
| 适配器参数 | `--case-timeout-s 60 --whole-timeout-s 120`（≤ PREREG §十 上限 120/300） |
| 实际 wall（整轮） | **2.715s**（`summary.wall_actual_total`） |
| 逐 case wall | selfcheck 0.538s／positive 0.532s／negative 0.531s／redfirst_red 0.529s／redfirst_green 0.531s |
| 是否超墙 | **否**（≈ 上限的 2.3%） |
| orphan | 5/5 case 全 `[]`（`recorded_pids` 各 1，无残留） |
| 脚本内墙 | `DEADLINE_S=60` + 每样本 `check_deadline()`（不只靠适配器外部墙） |

### 8.7 复算命令

```powershell
# 逐模式（不经适配器，开发期自检）
python test_reports/f38/rb_plus_20261119/F/validate_examples.py --mode selfcheck
python test_reports/f38/rb_plus_20261119/F/validate_examples.py --mode positive
python test_reports/f38/rb_plus_20261119/F/validate_examples.py --mode negative
python test_reports/f38/rb_plus_20261119/F/validate_examples.py --mode redfirst-red
python test_reports/f38/rb_plus_20261119/F/validate_examples.py --mode redfirst-green

# 正式入口（F40 唯一入口，复跑同形）
python test_reports/_harness/test_entry_adapter.py ^
  --evidence-dir <新目录> --case-timeout-s 60 --whole-timeout-s 120 ^
  --case-id selfcheck --script test_reports/f38/rb_plus_20261119/F/validate_examples.py --script-arg --mode --script-arg selfcheck ^
  --case-id positive  --script test_reports/f38/rb_plus_20261119/F/validate_examples.py --script-arg --mode --script-arg positive ^
  --case-id negative  --script test_reports/f38/rb_plus_20261119/F/validate_examples.py --script-arg --mode --script-arg negative ^
  --case-id redfirst_red   --script test_reports/f38/rb_plus_20261119/F/validate_examples.py --script-arg --mode --script-arg redfirst-red ^
  --case-id redfirst_green --script test_reports/f38/rb_plus_20261119/F/validate_examples.py --script-arg --mode --script-arg redfirst-green
```

---

## 九、三段交接

### (1) 工程过程

1. 读 PREREG（§三 H1 指标 / §五 H2 SLO / §八 claim 升级 / §九 / §十）与 GROUP_CONTRACT（L-F 契约）→ 冻结本叶验收判据。
2. 读指导 §二（claim ladder）/§九（报告章节·攻击面）/§十（field 接口 6 条）与 TIER_CALIBRATION（`q`/`p_band`/滑块口径）→ 防止字段语义漂移（尤其不把滑块轴当 p_true 轴、不把 q 当 E[loss]）。
3. 设计 schema（21 required + 5 嵌套对象）、枚举与 15 条一致性约束（L1/L2 分层）。
4. 写只读校验器（5 模式：positive/negative/selfcheck/redfirst-red/redfirst-green），带脚本内 deadline 与 progress heartbeat。
5. 造 4 正样 + 10 反样（含 `_expected.json` 期望码）；直接跑通 5 模式。
6. 经 F40 适配器跑 5 case（先撞到审批门 `whole=300s` → 记入证据并改用 120s）→ 5/5 PASS。

### (2) 交接状态

| 项 | 状态 |
|---|---|
| schema 设计 | **已闭合**（本文件 + `risk_evidence.schema.json`） |
| 可校验性（正样通过 / 反样拒绝并「拒得对」） | **已闭合**（4/4 + 10/10） |
| 红先证 RED/GREEN | **已闭合**（3/3 抛错 + 2/2 通过） |
| shadow / incident / upgrade 与 PREREG 一致 | **已闭合**（§四/§五/§六 逐条对齐 §八 a–f） |
| 接生产采集 | **不做**（刻意 out of scope） |
| 入 `public/` | **未做**（仅 s0601 建议，需人类批准） |

### (3) 最终结果

**F 叶判定 = PASS**（旁路，不影响 G6）。证据：`F/f40/run_20261119T034314Z/`（5 PASS / exit 0 / wall 2.715s / orphans 0）。

**未完成项 / 缺口（如实登记，不粉饰）**：

1. **L2 能力不存在**：本叶只给接口形状；`10,000 decisions`、CI 下界、SLO 达标率、外部复现**全部无数据**（field 仍为空，是 PREREG §八 刻意保留的唯一攻击面）。**不得**把本设计读成 L2 已具备。
2. **入 public 契约未做**：需人类批准 + s0601；两项口径待裁（`data_loss` 单位 L vs 字节；`risk_tier` 三档 vs 四档）。
3. **`p_band` 与滑块仍不同轴**：PREREG §2.3 已冻结「不声称已对齐」；schema 只记录 `p_band` 与 `risk_tier` 两个字段，**不提供**两者映射表（映射仍是 Report §7 的设计缺口）。
4. **未做 schema 演进的兼容性测试**：v1.1.0 增量字段的向后兼容（旧记录仍可读）未验证——本叶只冻结 v1。
5. **`$data` 类跨字段约束未进 schema 本体**：C-2/C-3/C-4/C-5/C-6/C-7 只在 `validate_examples.py` 语义层，任何第三方只做 `jsonschema.validate` 会漏掉它们。这是已知的「双层契约」代价，已在 §三表格逐条标注「层 = L2」。

---

## 十、边界声明

- 本文件**不修改** PREREG / GROUP_CONTRACT / GROUP_LEDGER / REPORT；**不写**其他叶目录。
- 本文件**不宣称** RT-H0-04 通过、**不宣称** f38 闭合、**不宣称**任何 L2 claim。
- 本文件为 **design only**：无采集、无 network、无产品代码改动、无 `public/**` 写入。
