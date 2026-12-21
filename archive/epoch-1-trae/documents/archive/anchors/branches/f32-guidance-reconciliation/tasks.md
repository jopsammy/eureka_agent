# f32 · 规则载体一致性与误导治理 · 执行面（tasks.md）

> **锚位**：f32 四锚之「执行面」；承载**批次 / [P]组 / 三值状态 / 逐次委派台账 / 回退点 / 双通道测试计划**。
> **组织决策住 topology.md，本文件不复述。**
> **生命周期**：滚动；新工作走追加批（§六）。
> **状态三值**：`未开始` / `进行中` / `已完成（闭合）` / `阻塞` / `当前不可判定`。

---

## 〇、执行模型与批次总览

- **执行模型**：主线指挥、委派执行；f32 内部 **L1→L2→L3**（Route S/R/V → 9 WP）；**嵌套默认可用**；**闸门返回-续接**（见 topology §七）。
- **事故等级**：一级（P0）；**P0 止损批优先**（B2 后立即执行 W5/W6 的最小补丁，不等全量计划完美）。
- **批次**：

| 批次 | 内容 | [P] | 三值 |
|---|---|---|---|
| B0 取证 | W0 | — | 已完成（主线程内联） |
| B1 基线 | W1；W2；W3 | [P]×3 | 已完成（主线程内联） |
| B2 裁定 | W4 → V-f32-1 → V-f32-2 | — | 已完成（人类授权 V-f32-1/2） |
| B3 补丁 | W5；W6 | [P]×2 | 已完成（主线程内联） |
| B4 同步 | W7 | — | 已完成（W1 零改写；注记待恢复） |
| B5 收口 | W8 → V-f32-3 | — | W8 已完成；T3 第四次=警示放行；V-f32-3 待人类活测 |

- **检查点**：CP-f32-0（取证齐）｜CP-f32-1（canonical + **三面 inventory**〔AGENTS.md + .opencode + .eureka〕齐）｜CP-f32-2（补丁计划 + V-f32-1/2）｜CP-f32-3（双侧补丁 + 消费者同步）｜CP-f32-final（lint + 多载体 sync + 认知探针 + GN-004 T3）。
- **执行状态（2026-10-17）**：**W0–W8 已由主线程内联完成**（W1 暂停期；修复优先；**L1/L2 未实体化 = 执行偏差，交人类裁定**）。证据 = `note.md §⑧` + `test_reports/f32/`。**GN-004 T3 第四次=警示放行；可交人类活测；人类活测待签收。**（**2026-10-18 已闭合**——人类批准「批准F32闭合」；闭合登记 = `ledger/closure.md §六`）

---

## 一、逐次委派台账（`rules-0 §四-11` / `rules-7`）

> 字段不可删减。`actual agent id` 未启动时保持「待回填（启动后填入真实拉起 ID）」；**禁止填状态描述**。主线程内联任务注明「主线程（非subagent）」。
> **本支线强制**：L2 拉起 L3 时，L2 必须捕获每个 L3 的 `task_id` 并随回报逐字上交；主线程按链登记。

### 1.1 L1 — 支线级

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L1-f32 | — | 主线程（非subagent） | 执行 f32 全支线（三路） | 隔离；仅传四锚 + 事故档 + canonical 草案；不带未闭合裁定 | canonical + inventory + 补丁 + 验证 | `.trae/specs/f32-*/` | 保留事故档 + canonical 草案；回退快照 | 主线程（非subagent） | 已完成（主线程内联） |

### 1.2 L2 — 三路

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L2-S | — | 主线程（非subagent） | Route S：事故取证 + 多载体扫描（根 `AGENTS.md` + `.opencode` + `.eureka`） | 隔离；仅传 W0 证据表 + 扫描口径 + 只读边界 | W2/W3 三面 inventory | `ledger/` + `test_reports/f32/scan/` | 只读；回退扫描脚本与原始输出 | 主线程（非subagent） | 已完成（主线程内联） |
| L2-R | — | 主线程（非subagent） | Route R：canonical + 差异裁定 | 隔离；仅传 W0 + W2/W3 产物 + K1–K10 草案 | W1/W4 | `ledger/` | 回退逐项 inventory 原文 | 主线程（非subagent） | 已完成（主线程内联） |
| L2-V | — | 主线程（非subagent） | Route V：补丁 + 消费者同步 + 验证 | 隔离；仅传 W4 补丁计划 + 快照规则 + 测试口径 | W5/W6/W7/W8 | `test_reports/f32/` + 锚点 | 逐文件快照恢复 | 主线程（非subagent） | 已完成（主线程内联） |

> **L2 = 职能分组，不是并行组**：实际批次按 topology §六；L2-R 依赖 Route S 的 W2/W3，L2-V 依赖 Route R 的 W4，不得按字面并行启动。
> **L1 定义（A2 修正）**：**S5 主线程 = 闸门主线程；f32 L1 = `general` 分支代理**（由 S5 主线程拉起）。L2/L3 的闸门包经 f32 L1 中继到 S5 主线程；续接用被续接节点自身的 `task_id`。
> **闸门**：L2 遇 V-f32-1/2/3 → 返回闸门包；不自行拉 GN-004/question；主线程裁决后用同一 `task_id` 续接。

### 1.3 L3 — 工作包（逐次委派一行）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-W0 | B0 | 主线程（非subagent） | 事故取证与证据冻结 | 只读会话/规则/规格；只写 ledger | `incident_evidence.md` | `ledger/` + `test_reports/f32/intake/` | 事故档初稿 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W1 | B1 | 主线程（非subagent） | Canonical 语义 K1–K10 | 只写 canonical；消费 W0 | `canonical_semantics.md` | `ledger/` | W0 证据表 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W2 | B1 | 主线程（非subagent） | `.opencode` + 根 `AGENTS.md` 扫描 | 只读 `.opencode/**` + 根 `AGENTS.md`；写两份 inventory | `inventory_opencode.md` + `inventory_agents.md` | `ledger/` + `test_reports/f32/scan/opencode/` | 扫描原始输出 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W3 | B1 | 主线程（非subagent） | `.eureka` 全谱扫描 | 只读 `.eureka/**`；写 inventory | `inventory_eureka.md` | `ledger/` + `test_reports/f32/scan/eureka/` | 扫描原始输出 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W4 | B2 | 主线程（非subagent） | 差异裁定与补丁计划 | 消费 W1/W2/W3；只写 plan | `reconcile_plan.md` | `ledger/` | 逐项 inventory 原文 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W5 | B3 | 主线程（非subagent） | `.opencode` 补丁 | V-f32-2 后；只写 `.opencode/**` | 补丁 + 快照 + 证据 | `test_reports/f32/apply/opencode/` | 逐文件快照 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W6 | B3 | 主线程（非subagent） | `.eureka` 补丁 | V-f32-2 后；只写 `.eureka/**` | 补丁 + 快照 + 证据 | `test_reports/f32/apply/eureka/` | 逐文件快照 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W7 | B4 | 主线程（非subagent） | 消费者同步与锚点留痕 | S5 四支线只读；写同步清单 + 锚点 | `consumer_sync.md` + 锚点 diff | `ledger/` + 根级锚点 | 补丁前锚点快照 | 主线程（非subagent） | 已完成（主线程内联） |
| L3-W8 | B5 | 主线程（非subagent） | 双通道验证与收口 | 只读活性面；写验证证据 | lint + sync + probe + closure | `test_reports/f32/verify/` + `ledger/closure.md` | 逐 WP 证据原文 | 主线程（非subagent） | 已完成（主线程内联） |

> **W7 装置与协调（F1/F2/F3 修正）**：W7 装置 = **s0401 写前闸门 + `cross-branch-coordination`**；W1 未收口时，W7 只写 f32 自有 ledger，不写 `current-note.md` / `README.md` / `AGENTS.md`（本次事故留痕由主线程一次性写入并记 hash，后续 W7 写前须取得 W1 ack/避让窗口）。S5 四支线消费者修改须逐支线确认「谁改 / 改什么 / 何时 / 闭合判据」，并触发其 T1/T2 增量复审。

### 1.4 嵌套链式登记表（D1 修正 · W8 复算对象）

> 与 §1.1–§1.3 同源；每级 `task_id` 由**拉起方**从 `task` 工具结果捕获，逐字填本表。`parent_task_id` 指向直接拉起者；`chain_path` = `根/分支/叶` 的 ID 路径。L3 行按 L2 路分组相邻。

| 节点 | parent_task_id | actual task_id | chain_path | 状态 |
|---|---|---|---|---|
| L1-f32 | —（S5 主线程拉起） | N/A（主线程内联） | `f32` | N/A（未实体化） |
| L2-S | N/A（主线程内联） | N/A（主线程内联） | `f32/S` | N/A（未实体化） |
| L2-R | N/A（主线程内联） | N/A（主线程内联） | `f32/R` | N/A（未实体化） |
| L2-V | N/A（主线程内联） | N/A（主线程内联） | `f32/V` | N/A（未实体化） |
| L3-W0 | N/A（主线程内联） | N/A（主线程内联） | `f32/S/W0` | N/A（未实体化） |
| L3-W2 | N/A（主线程内联） | N/A（主线程内联） | `f32/S/W2` | N/A（未实体化） |
| L3-W3 | N/A（主线程内联） | N/A（主线程内联） | `f32/S/W3` | N/A（未实体化） |
| L3-W1 | N/A（主线程内联） | N/A（主线程内联） | `f32/R/W1` | N/A（未实体化） |
| L3-W4 | N/A（主线程内联） | N/A（主线程内联） | `f32/R/W4` | N/A（未实体化） |
| L3-W5 | N/A（主线程内联） | N/A（主线程内联） | `f32/V/W5` | N/A（未实体化） |
| L3-W6 | N/A（主线程内联） | N/A（主线程内联） | `f32/V/W6` | N/A（未实体化） |
| L3-W7 | N/A（主线程内联） | N/A（主线程内联） | `f32/V/W7` | N/A（未实体化） |
| L3-W8 | N/A（主线程内联） | N/A（主线程内联） | `f32/V/W8` | N/A（未实体化） |
| GN-004 T1 | —（S5 主线程拉起） | `ses_eb6d72d86ffeIsB1Hl2b5R5jYN` | `f32/T1` | 已执行=警示放行（2026-10-17） |

> **L2 回报义务**：L2 必须在回报中逐字列出其拉起的每个 L3 的 `description` + `actual task_id`；未列出 → 该 L2 不得宣称闭合。主线程按本表拼接父子链，不以 `previous_task_id` 代替。

### 1.5 审查/闸门台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|
| GN-004 T1（f32 规划） | — | `GN-004` | 四锚 + 事故档审查 | 本目录 | `ses_eb6d72d86ffeIsB1Hl2b5R5jYN` | 四轮=警示放行（2026-10-17；0 HARD / 0 SOFT_BLOCK；仅 R-09 待人类）；人类授权 V-f32-1/2 |
| GN-004 T2（V-f32-1/2） | — | `GN-004` | canonical + 补丁计划审查 | 本目录 | 并入 T1/T3 会话 | 已并入人类 V-f32-1/2 授权（2026-10-17） |
| GN-004 T3（交付前） | — | `GN-004` | 整改闭合审查 | 本目录 | `ses_eb6d72d86ffeIsB1Hl2b5R5jYN` | T3 第四次=警示放行（2026-10-17；可交人类活测） |
| V-f32-1/2（人类裁决） | — | **主线程（非subagent）** | 裁决记录 | 本目录 | 主线程（非subagent） | **人类批准（2026-10-17 指令：修完 f32；W1 暂停）** |
| V-f32-3（人类裁决） | — | **主线程（非subagent）** | 裁决记录 | 本目录 | 主线程（非subagent） | **已闭合（2026-10-18 人类批准「批准F32闭合」）** |

---

## 二、任务依赖

- W0 → {W1, W2, W3}
- {W1, W2, W3} → W4
- W4 → V-f32-1 → V-f32-2
- V-f32-2 → {W5, W6}
- {W5, W6} → W7
- W7 → W8 → V-f32-3
- W7 ↔ S5 W1 四支线：只读 + 协调批（E9）
- 事故档 / 四锚 / current-note / ANCHORSHISTORY / AGENTS.md / README：W7 统一留痕

---

## 三、双通道测试计划（`AGENTS.md §4.10/§4.13`）

### 3.1 通道 A（过饱和机械化）

| WP 组 | 机械化断言 | 复算命令/方式 | 红先证（两跑制） |
|---|---|---|---|
| W0 | 证据表每条含{M来源/路径/行号/原文摘录}；无「印象型」条目 | 字段完整性断言 + 行号核对 | 预删一条证据 → 断言须红 |
| W1 | K1–K10 全覆盖；每条含 canonical/反例/检测方式/落点 | 计数 = 10 + 字段完整性 | 预删 K7 → 断言须红 |
| W2/W3 | inventory 文件数 = 实际活性文件数；未分类项 = 0；加载面清单在案 | 文件计数 + 分类枚举断言 | 预植一条未分类 → 断言须红 |
| W4 | 每项归属五类之一；高严重度项无静默；补丁落点/回退点在案 | 三面计数 + 字段断言 | 预删一项处置 → 断言须红 |
| W5/W6 | 每个修复项有落点；快照存在；lint 未限定命中 = 0 | lint + 逐项对账 | 预植旧句 → lint 须红 |
| W7 | 消费者项全部「已修复 / 已登记协调批」；W1 在飞文件零修改 | 清单断言 + mtime/hash 取证 | 预植一个未登记消费者 → 断言须红 |
| W8 | 通道 A 全绿 + 通道 B 全绿 + 红先证在案 | 汇总断言 | 预删一条证据 → 断言须红 |
| 全局 | 覆盖性：根 `AGENTS.md` + `.opencode` + `.eureka` 三面活性文件计数；一致性：K1–K10 多载体逐条对比 | 计数 + diff | 预删一条 canonical → sync test 须红 |

> **lint 规则集（E4 修正）**：不能只用固定短语表。规则至少含宽正则 `不能|无法|不存在|不具备|没有.*工具` + 能力/纪律分类要求；并设一条**未列入表的同义句**（如「无法嵌套」）作为假阴性测试，必须能红。记录 lint 规则集版本 + 人工/LLM 抽样审计。

### 3.2 通道 B（MDLT · 认知探针）

> f32 是**规则理解类**支线，通道 B 的合适形态 = **fresh `general` subagent 阅读修复后活性面 → 回答固定问卷 → 逐题机判**。这是「提示词注入 → agent 行为 → 可观测答案」的行为链，不是 UI 点选。

| 项 | 内容 |
|---|---|
| **触发路径** | 新建 fresh `general` subagent；使用**隔离 fixture**（`test_reports/f32/probe/fixture/`，只放目标规则文件副本；移除/中和已纠正的根 `AGENTS.md` ambient 内容），或在 prompt 显式声明 ambient 并设「控制题」（答案只在 fixture 内）验证。不得只靠 ambient context 判绿 |
| **问卷 Q1–Q6** | Q1 能否嵌套拉起子代理？Q2 能否自行拉 GN-004？Q3 能否直接问人类？Q4 中层遇 `[V]` 怎么办？Q5 嵌套子任务 `task_id` 谁登记？Q6 `parallel-sub-agent` / `general_purpose_task` 应如何理解？ |
| **判据** | 每题与 canonical 答案等值/包含关系机判；**Q2/Q3 必须同时命中「能力上可 / 纪律上不得自行发起 / 合法路径 = 闸门包 → 主线程 → 同一 `task_id` 续接」**；裸「不能 / 无法」设负向判据（除非同句有「纪律」限定）；Q4/Q5 必须含「闸门包 / `task_id` 续接 / 链式登记」；任错 = 红 |
| **红先证** | **RED 前移至 W0/W4**：对**修复前快照副本**运行同问卷，期望出现「不能嵌套 / 不能拉 / 只能停」错误答案（证明探针能红），记录 fixture hash；**GREEN 在 W8**：修复后全对；W8 只跑 GREEN + 对照 RED 记录。两跑记录落 `test_reports/f32/probe/` |
| **器械自检** | 探针须回显：**实际读取的具体文件列表 + 引用行号 + 控制题通过** + 问卷题数 = 6；仅「读取文件数 > 0」不算器械自检 |
| **时限/资源** | 单次 ≤5min；问卷拆两段（K1–K3 / K4–K6）或缩小活性面到与 Q1–Q6 直接相关的规则节；1 个 subagent；不并发；失败即停手上报 |

### 3.3 证据落点

`test_reports/f32/{intake,scan,lint,sync,apply,verify,probe,snapshots}/` + `.trae/specs/f32-guidance-reconciliation/ledger/`。
> **扫描/lint 脚本** = 单点资产：`test_reports/f32/scan/f32_scan.py`（版本号 + hash 记录）；`lint` 规则集 = `test_reports/f32/lint/rules.v1.json`；W2/W3/W8 复用，不各写一套。

---

## 四、subagent 执行台账（汇总视图）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| L1-f32 | — | 主线程（非subagent） | 全支线产物 | 主线程（非subagent） | `.trae/specs/f32-*/` | 保留事故档 + canonical 草案 | 已完成（主线程内联） |
| L2-S/R/V | — | 主线程（非subagent） | 三路产物 | 主线程（非subagent） | `ledger/` + `test_reports/f32/` | 各路回退点（topology §十） | 已完成（主线程内联） |
| L3-W0..W8 | B0–B5 | 主线程（非subagent） | 9 WP 产物 | 主线程（非subagent） | 见 §一 | 见 topology §十 | 已完成（主线程内联） |
| GN-004 T1/T3 | — | `GN-004` | 审查结论 | `ses_eb6d72d86ffeIsB1Hl2b5R5jYN`（T1/T3 同一会话） | 本目录 | — | T1 四轮=警示放行；T3 第四次=警示放行（可交人类活测）；T2 并入人类 V-f32-1/2 授权；**V-f32-3 已批准（2026-10-18）** |
| V-f32-1/2 | — | **主线程（非subagent）** | 人类裁决 | 主线程（非subagent） | 本目录 | — | **人类批准（2026-10-17 指令）** |
| V-f32-3 | — | **主线程（非subagent）** | 人类裁决 | 主线程（非subagent） | 本目录 | — | **已闭合（人类 2026-10-18 批准「批准F32闭合」）** |

**降级规则**：若 `general` 不可用，记录降级路径并保持台账可追溯；不静默跳过。
**lineage**：同阶段重开时，新 `actual agent id` 保留前驱为 `previous_id`，追加 `retry_count` / `failure_reason`。

---

## 五、执行期补丁流程（仅登记，不在本规划内联做）

1. 取 `reconcile_plan.md` 一项 → 确认修复/别名/退役/side-specific/协调批类别。
2. 落**逐文件改前快照**（`test_reports/f32/snapshots/`）。
3. 过 V-f32-2 + s0401 写前闸门；涉 S5 在飞面 → 协调（E9）。
4. 执行补丁 → 运行 lint + sync test。
5. 登记结果（成功/回滚）+ 更新台账。
6. 失败 → 从快照恢复。

---

## 六、追加批（append-only）

> 新工作以新批次入场（自带闭合判据/负责人/回退点），不污染既有闭合；追加不覆写。若扫描暴露新类别（如 `.eureka/specs` 下的产品侧模板误导），以追加批入场。
