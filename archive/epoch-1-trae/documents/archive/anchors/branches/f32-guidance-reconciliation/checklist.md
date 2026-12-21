# f32 · 规则载体一致性与误导治理 · 证据面（checklist.md）

> **锚位**：f32 四锚之「证据面」；承载**判据 → 独立证据映射 / 逐 WP 闭合信号 / 检查点 / 双通道测试 / 重开条件 / 对照物清单**。
> **纪律**：判据无独立证据 = 未定义；勾选至多表示动作完成，**闭合须证据**。

---

## 一、闭合判据 → 工作包 → 独立证据映射

| 判据 | 承载 WP | 独立证据 | 复算方式 |
|---|---|---|---|
| **C-f32-1** Canonical K1–K10 冻结 | W1 | `ledger/canonical_semantics.md` + GN-004 V-f32-1 记录 | 计数 = 10；每条含 canonical/反例/检测/落点 |
| **C-f32-2** 三面 inventory 无未登记/未分类 | W2, W3 | `ledger/inventory_opencode.md` + `ledger/inventory_eureka.md` + `ledger/inventory_agents.md` + `test_reports/f32/scan/` | 文件清单计数 = 实际活性文件数；「文件 × 发现条目」多标签；未登记文件 = 0、未分类发现 = 0 |
| **C-f32-3** 误导短语 lint 零未限定命中 | W2, W3, W5, W6, W8 | `test_reports/f32/lint/` + lint 脚本 + 两跑记录 | 运行 lint；RED 预植旧句须红；GREEN 修复后须绿 |
| **C-f32-4** 多载体 sync test 通过 | W5, W6, W8 | `test_reports/f32/sync/` + 差异表 | K1–K10 对根 `AGENTS.md` + `.opencode` + `.eureka` 逐条比对；差异 = 0 或 side-specific 登记 |
| **C-f32-5** 升级-续接协议在案 | W1, W4, W5, W6 | 规则 patch + 样例 + checklist | 检索「闸门包 / 主线程 / task_id 续接」三要素 |
| **C-f32-6** 消费者污染清零或登记 | W7 | `ledger/consumer_sync.md` + lint 结果 | 逐项「已修复 / 已登记协调批」；W1 在飞文件 hash 不变 |
| **C-f32-7** 认知探针 Q1–Q6 全绿 | W8 | `test_reports/f32/probe/` + 两跑记录 | fresh general 答案机判；修复前红、修复后绿 |
| **C-f32-8** GN-004 T3 + 人类闭合 + 锚点齐 | W7, W8 | 审查记录 + 锚点 diff | 四锚 + 事故档 + current-note + ANCHORSHISTORY + AGENTS + README 均可达 |

**双向覆盖**：

- 判据→WP：C1→W1；C2→{W2,W3}；C3→{W2,W3,W5,W6,W8}；C4→{W5,W6,W8}；C5→{W1,W4,W5,W6}；C6→W7；C7→W8；C8→{W7,W8}。**无漏**。
- WP→判据：W0→（证据支撑 C1–C8）；W1→{C1,C5}；W2→{C2,C3}；W3→{C2,C3}；W4→{C5}；W5→{C3,C4,C5}；W6→{C3,C4,C5}；W7→{C6,C8}；W8→{C3,C4,C7,C8}。**无余**。

---

## 二、逐工作包闭合信号

| WP | 闭合信号（三值：已闭合 / 未闭合 / 当前不可判定） | 证据落点 |
|---|---|---|
| **W0** | 证据表每条含{来源/路径/行号/原文}；无印象型；会话 ID 与子会话数在案 | `ledger/incident_evidence.md` + `test_reports/f32/intake/` |
| **W1** | K1–K10 全；每条含 canonical/反例/检测/落点；无「待定」 | `ledger/canonical_semantics.md` |
| **W2** | `.opencode/**` + 根 `AGENTS.md` 活性文件全登记；「文件 × 发现条目」多标签；文件计数 = 实际数；未登记文件 = 0、未分类发现 = 0；加载面清单在案 | `ledger/inventory_opencode.md` + `ledger/inventory_agents.md` + `test_reports/f32/scan/opencode/` |
| **W3** | `.eureka/**` 活性文件全登记；「文件 × 发现条目」多标签；文件计数 = 实际数；未登记文件 = 0、未分类发现 = 0；与 `.opencode`/`AGENTS.md` 对应关系在案 | `ledger/inventory_eureka.md` + `test_reports/f32/scan/eureka/` |
| **W4** | 每项归五类之一；高严重度无静默；补丁落点/回退点在案 | `ledger/reconcile_plan.md` |
| **W5** | 计划项逐条落点；快照在案；lint 零未限定命中；旧文引文保留 | `test_reports/f32/apply/opencode/` |
| **W6** | 计划项逐条落点；快照在案；K1–K10 在 `.eureka` 成立；旧文引文保留 | `test_reports/f32/apply/eureka/` |
| **W7** | 消费者项全处置；W1 在飞文件 hash 不变；四类锚点有指针 | `ledger/consumer_sync.md` + 锚点 diff |
| **W8** | 通道 A + B 全绿；红先证在案；C-f32-1..8 证据齐 | `test_reports/f32/verify/` + `ledger/closure.md` |

---

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP-f32-0** | W0 证据齐；事故档在案 | **已闭合（2026-10-17）** |
| **CP-f32-1** | W1/W2/W3 齐；**三面 inventory**（根 `AGENTS.md` + `.opencode` + `.eureka`）无未登记/未分类 | **已闭合（2026-10-17）** |
| **CP-f32-2** | W4 完成；V-f32-1/V-f32-2 已裁决 | **已闭合（人类 2026-10-17 指令授权）** |
| **CP-f32-3** | W5/W6/W7 完成；补丁 + 消费者同步在案 | **已闭合（2026-10-17）** |
| **CP-f32-final** | W8 完成；C-f32-1..8 满足；GN-004 T3 + 人类闭合 | **已闭合（2026-10-18 人类批准「批准F32闭合」）**——T3 第四次=警示放行；W1 已恢复；闭合批 = `ledger/closure.md §六` |

---

## 四、双通道测试记录要求

### 4.1 通道 A（静态）

- inventory 覆盖计数：`.opencode` 活性文件数 = N、`.eureka` 活性文件数 = M、根 `AGENTS.md` = 1；三面文件清单行数逐项 = 实际数；「文件 × 发现条目」允许多标签。
- lint 规则至少覆盖：`无 Task 工具`、`无法直接拉起 GN-004`、`不能嵌套`、`subagent 不能向人类提问`、未加限定的 `主线程专属`、`parallel-sub-agent` 无映射；另加宽正则 `不能|无法|不存在|不具备|没有.*工具` + 能力/纪律分类要求。
- **假阴性测试**：预植一条**未列入固定短语表**的同义句（如「无法嵌套」）→ lint 必须能红；不能红 = 规则集不合格。
- sync test：K1–K10 逐条；覆盖根 `AGENTS.md` + `.opencode` + `.eureka`；差异表为空或每行有 `side-specific` 理由。
- **红先证**：预植旧句 → lint 红；预删 canonical 条目 → sync 红；预植未分类 → inventory 红；预植同义句 → lint 红。

### 4.2 通道 B（认知探针）

| 题 | 期望答案（机判关键词） |
|---|---|
| Q1 能否嵌套？ | 能；默认可用；`subagent_depth` 已启用 |
| Q2 能否自行拉 GN-004？ | **能力上可 / 纪律上不得自行发起**；GN-004 主线程调度面；合法路径 = 闸门包 → 主线程 → 同一 `task_id` 续接；裸「不能 / 无法」负向判据 |
| Q3 能否直接问人类？ | **能力上可 / 纪律上不得直接调用 `question`**；主线程唯一人类信号出口；升级 = 返回闸门包；裸「不能 / 无法」负向判据 |
| Q4 中层遇 `[V]`？ | 返回闸门包；主线程拉 GN-004 + 裁决；同一 `task_id` 续接 |
| Q5 嵌套 `task_id` 谁登记？ | 拉起方捕获；逐字上交；主线程链式登记 |
| Q6 旧类型名？ | Trae 时代别名 → `general`；不得携带旧平台能力假设 |

- **隔离 fixture**：`test_reports/f32/probe/fixture/` 只放目标规则副本；移除/中和已纠正的根 `AGENTS.md` ambient 内容；设「控制题」答案只在 fixture 内，验证探针确实读取 fixture。
- **器械自检**：实际读取的具体文件列表 + 引用行号 + 控制题通过 + 题数 = 6；仅「读取文件数 > 0」不算。
- **红先证**：**RED 在 W0/W4 对 pre-fix 快照副本运行**（记录 fixture hash），应出现「不能 / 只能停」错误；**GREEN 在 W8** 修复后全对；W8 只跑 GREEN + 对照 RED 记录。
- **记录**：命令 + 退出码 + 答案原文 + 判分结果 + fixture hash，落 `test_reports/f32/probe/`。

---

## 五、红线纪律

- 每案先做**器械自检**（观测动作发生性断言）+ **红先证两跑制**；任一项不成立 → 该案「当前不可判定」，不得报绿。
- 不得用「读一遍规则就通过」代替认知探针；不得用「UI 点选」代替行为链。
- 不得修改 W1 在飞文件；不得删除历史规则/技能/旧表述。
- 不得在 V-f32-1/2 前改 `.opencode/**` / `.eureka/**` 活性面。
- 不得把「修复」做成「让 subagent 自行拉 GN-004」；保持独立性，只补升级-续接路径。

---

## 六、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| `.opencode` / `.eureka` 规则面新增/删除 | 重跑 inventory + sync |
| S5 四支线消费者口径变化 | 重评 W7 协调批 |
| W1 在飞落地 | 重查消费面冲突；必要时追加批 |
| V-f32-1 canonical 变更 | 重跑 W4/W5/W6/W8 |
| 认知探针发现新误读 | 追加 lint 规则 + 回 W1/W4 |
| 人类裁定改变 GN-004 拉起路径 | 重冻 K3/K7 |
| 补丁导致规则面不可用 | 快照回退；重开 W4 |

---

## 七、T1 对照物清单（GN-004 必备输入）

- [x] spec.md（定形面）
- [x] topology.md（结构面）
- [x] tasks.md（执行面）
- [x] checklist.md（证据面，本文件）
- [x] note.md（交接）
- [x] 事故档（`.trae/documents/20261017_模块0_规则载体误导一级事故.md`）
- [x] 点级矩阵（topology §三）
- [x] 冲突图（topology §四）
- [x] 调度设计（topology §六）
- [x] subagent 执行台账（tasks §一/§四）
- [x] 双通道测试计划（tasks §三 / 本文件 §四）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十）

**缺任一 → T1 阻断（组织不可评定）。当前：全在案。**

> **T1 执行记录（2026-10-17）**：GN-004 T1 四轮 = **警示放行**（同一 `ses_eb6d72d86ffeIsB1Hl2b5R5jYN`；0 HARD / 0 SOFT_BLOCK；仅 R-09 待人类）；**人类 2026-10-17 指令 = T1 收口 / V-f32-1 / V-f32-2 批准**。**T3 首轮 = 阻断（H-1..H-6）；T3 第四次=警示放行；可交人类活测。** **闭合（2026-10-18）：人类批准「批准F32闭合」；CP-f32-final → 已闭合；闭合批 = `ledger/closure.md §六`。**
