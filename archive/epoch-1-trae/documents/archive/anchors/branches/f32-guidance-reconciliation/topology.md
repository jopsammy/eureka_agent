# f32 · 规则载体一致性与误导治理 · 结构面（topology.md）

> **锚位**：f32 四锚之「结构面」；承载**工作图 / 工作包级点级矩阵 / 冲突图 / 最大独立集 / 委派树 / 调度 / 逐工作包 brief / 回退 / 证据落点**。
> **读者**：调度者（主线程/人类）与 GN-004。
> **层级纪律**：f32 = **中层语义级支线（一个整体方案）**；内部必须工作包化，且**自身按修正后的集群语义设计委派**（L1→L2→L3，闸门返回-续接）。
> **生命周期**：滚动；变更走 §十四 append 区。

---

## 〇、支线定位（一个「整体方案」）

f32 = **规则载体一致性与误导治理**：`.opencode`（工程过程）与 `.eureka`（产品侧）中一切会引起「能力 / 纪律 / 平台」误读的表述，必须被**同一 canonical 语义**约束、被**同一测试**检测、被**同一事故留痕**追踪。它不是「改几句 rules」的局部修补，而是**多载体语义治理**：

- 只改 `.opencode` → `.eureka` 继续漂移；
- 只改 `.eureka` → 开发 agent 实际加载面仍旧；
- 只加警告不做 lint/sync/认知探针 → 复发不可检测；
- 只修文本不修委派协议 → 中层仍然「遇闸门即断头」。

因此本支线是**一个整体方案**，不得拆成多条支线；内部按三条路线并行/串行收口。

---

## 一、工作图总览（含委派拓扑图）

- **根（L1）**：f32 支线（闭包单元）。
- **中层（L2，三路）**：
  - **Route S · Scan**（事故取证 + 多载体全谱扫描）
  - **Route R · Reconcile**（canonical 语义 + 差异裁定）
  - **Route V · Verify & Apply**（双侧补丁 + 消费者同步 + 双通道验证）
- **工作包（L3，9 个）**：W0–W8。
- **委派形态**：L1→L2→L3；L2 可再拉起 L3；每层过准入三问；嵌套 `task_id` 链式登记。

```mermaid
flowchart TD
  R["f32 root（规则载体一致性与误导治理）"]
  subgraph RS["Route S · Scan"]
    W0["W0 事故取证与证据冻结"]
    W2["W2 .opencode 全谱扫描"]
    W3["W3 .eureka 全谱扫描"]
  end
  subgraph RR["Route R · Reconcile"]
    W1["W1 Canonical 语义表"]
    W4["W4 差异裁定与补丁计划"]
  end
  subgraph RV["Route V · Verify & Apply"]
    W5["W5 .opencode 补丁"]
    W6["W6 .eureka 补丁"]
    W7["W7 消费者同步与锚点留痕"]
    W8["W8 双通道验证与收口"]
  end
  R --> W0
  R --> W1
  W0 --> W2
  W0 --> W3
  W1 --> W4
  W2 --> W4
  W3 --> W4
  W4 --> W5
  W4 --> W6
  W5 --> W7
  W6 --> W7
  W7 --> W8
```

> **图例**：实线 = 严格依赖（前置产出是后续逻辑输入）。V-f32-1/2/3 为闸门节点，不入图，见 §六。
> **拟委派树**：
> ```
> f32（L1，general 分支代理；S5 主线程在其上）
> ├─ Route S（L2）── W0 → {W2 ‖ W3}
> ├─ Route R（L2）── W1 → W4
> └─ Route V（L2）── {W5 ‖ W6} → W7 → W8
> ```

---

## 二、从交付物反推拆点（§4.6 四步）

**步 1 列交付物**（从 spec §五 产出反推）：

| 交付物 | 工作包候选 |
|---|---|
| 事故证据冻结 | W0 |
| Canonical 语义表 | W1 |
| `.opencode` 全谱 inventory | W2 |
| `.eureka` 全谱 inventory | W3 |
| 差异裁定 + 补丁计划 | W4 |
| `.opencode` 修复补丁 | W5 |
| `.eureka` 修复补丁 | W6 |
| 消费者同步 + 锚点留痕 | W7 |
| lint + sync + 认知探针 + 收口 | W8 |

**步 2 闭合检验**：每个 WP 均可写出独立闭合判据（见 §三）。
**步 3 粒度双界**：下界 = 单侧/单类别的完整清单 + 证据；上界 = 单上下文可稳定完成（一个侧面的全谱扫描 / 一份补丁计划 / 一个测试套件）。9 点全部落在 `[L_min, S]`。
**步 4 冲突面标注**：见 §四。

**良构点五标准**：① 独立闭合判据 ✅；② 可交付 ✅；③ 写面单一或明确声明 ✅；④ 上下文可隔离 ✅；⑤ 粒度在界内 ✅。

---

## 三、点级矩阵（工作包级 · 六列）

> 六列 = 写面 · 装置 · 依赖 · 验证批次 · 上下文 · 独立闭合判据。  
> `写面` 中标注「（只读）」者本支线不写；标注「（V-f32-2 后）」者必须先过补丁计划闸门。

### 3.1 Route S — Scan（3 工作包）

| WP | 写面 | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **W0** 事故取证与证据冻结 | `ledger/incident_evidence.md` + `test_reports/f32/intake/` | — | — | VB-S0 | 可隔离 | 当固定 W1 会话证据（主会话 ID、9 个子会话、关键时间点、文件/行号）与多类规则载体（AGENTS.md + .trae/.opencode/.eureka）证据，应形成可复算的证据表；每条证据含路径/行号/原文摘录；无「印象型」证据，以便按表逐条复核 |
| **W2** `.opencode` + 根 `AGENTS.md` 扫描 | `ledger/inventory_opencode.md` + `ledger/inventory_agents.md` + `test_reports/f32/scan/opencode/`（只读 `.opencode/**` + `AGENTS.md`） | 扫描脚本（单点） | W0 | VB-S | 可隔离 | 当扫描 `.opencode/**` 与根 `AGENTS.md`，每个活性文件应以**「文件 × 发现条目」**登记（路径/角色/是否加载面/多标签/命中句/严重度/建议动作）；另设**文件清单独立计数**（文件数 = 实际活性文件数）；未登记文件 = 0、未分类发现 = 0；加载面清单（`AGENTS.md` + `opencode.json` instructions）在案 |
| **W3** `.eureka` 全谱扫描 | `ledger/inventory_eureka.md` + `test_reports/f32/scan/eureka/`（只读 `.eureka/**`） | 扫描脚本（单点复用 W2） | W0 | VB-S | 可隔离 | 当扫描 `.eureka/**`，每个活性规则/技能/agent/spec 应以「文件 × 发现条目」登记（同 W2 多标签 + 与 `.opencode`/`AGENTS.md` 的对应关系）；文件清单独立计数；未登记文件 = 0、未分类发现 = 0；`.eureka` 的规则/技能/agents 落点在案 |

### 3.2 Route R — Reconcile（2 工作包）

| WP | 写面 | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **W1** Canonical 语义表（草案） | `ledger/canonical_semantics.md` | — | W0 | VB-R | 可隔离 | 当产出 K1–K10 **草案**（V-f32-1 前），每条应含 canonical 表述 / 反例 / 检测方式 / 落点；K1–K10 覆盖 spec §三 全部主题；无「待定」；以便按表逐条比对 |
| **W4** 差异裁定与补丁计划（draft pending V-f32-1） | `ledger/reconcile_plan.md` | — | W1, W2, W3 | VB-R | 可隔离 | 当汇总**三面 inventory**（W2 的 opencode+agents + W3 的 eureka），每项应归入「修复 / 别名 / 退役 / side-specific / 协调批」之一；每项含证据、影响面、补丁落点、回退点；高严重度项不得静默；**V-f32-1 冻结后若 canonical 变更，W4 必须重跑**；以便按 inventory 计数**三面**核对 |

### 3.3 Route V — Verify & Apply（4 工作包）

| WP | 写面 | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **W5** `.opencode` 补丁 | `.opencode/rules/**` + `.opencode/skills/**`（V-f32-2 后）+ `test_reports/f32/apply/opencode/` | s0401 写前闸门 | W4 | VB-V | 可隔离 | 当按 `reconcile_plan.md` 应用补丁，每个修复项应逐条落点；补丁前快照在案；lint 命中项清零或带 canonical 限定；旧表述保留引文与指针；以便按计划逐项复算 |
| **W6** `.eureka` 补丁 | `.eureka/rules/**` + `.eureka/skills/**` + `.eureka/agents/**`（V-f32-2 后）+ `test_reports/f32/apply/eureka/` | s0401 写前闸门 | W4 | VB-V | 可隔离 | 当按计划应用补丁，K1–K10 在 `.eureka` 活性面逐条成立；补丁前快照在案；旧表述保留引文与指针；以便按计划逐项复算 |
| **W7** 消费者同步与锚点留痕 | `ledger/consumer_sync.md` + `AGENTS.md` / `current-note.md` / `ANCHORSHISTORY.md` / `README.md` + S5 四支线协调记录（只读 W1 在产文件） | **s0401 + cross-branch-coordination** | W5, W6 | VB-V | 可隔离 | 当同步 S5 四支线消费者，旧类型名/无续接表述应全部修复或登记协调批；**逐支线确认「谁改 / 改什么 / 何时 / 闭合判据」并触发其 T1/T2 增量复审**；W1 在飞文件零修改；W1 未收口时只写 f32 ledger，不写共享锚点（本次事故留痕除外，记 hash）；事故档 + 四锚 + 四类锚点全部有指针 |
| **W8** 双通道验证与收口 | `test_reports/f32/{lint,sync,verify,probe}/` + `ledger/closure.md` | lint + sync + 认知探针（隔离 fixture） | W7 | VB-final | 可隔离 | 当运行通道 A（lint + sync + inventory 覆盖）与通道 B（fresh general + **隔离 fixture** + Q1–Q6），应全绿；**RED 探针已在 W0/W4 对 pre-fix 快照运行并记录 fixture hash**；C-f32-1..8 证据齐；W8 只跑 GREEN + 对照 RED；以便按测试记录复算 |

**逐点核对**：9 WP 六列填满，无「待定」；每 WP 有独立闭合判据；判据↔工作包双向覆盖见 checklist §一。

---

## 四、冲突图（工作包级 · 边型四分类）

| # | 边型 | 涉及 WP | 依据（可复算） |
|---|---|---|---|
| **E1** | 严格依赖 | W0 → W1, W2, W3 | 事故证据是 canonical 草案与多载体扫描的共同输入 |
| **E2** | 严格依赖 | W1, W2, W3 → W4 | 差异裁定必须同时消费 canonical 草案 + 三面 inventory |
| **E3** | 严格依赖 | W4 → W5, W6 | 补丁计划是两侧规则补丁的逻辑输入；未过 V-f32-2 不得开写 |
| **E4** | 严格依赖 | W5, W6 → W7 | 消费者同步必须基于多载体已修复语义 |
| **E5** | 严格依赖 | W7 → W8 | 验证对象 = 同步后的活性面 |
| **E6** | 调度边（共享写面） | W1 / W4 → `ledger/` 单点文档 | 单点 append/分时写，不并发重写 |
| **E7** | 调度边（共享装置） | W2 / W3 / W8 ↔ 扫描/lint 脚本 | 单点脚本资产，复用同一口径；不各写一套 |
| **E8** | 并行边 | W2 ↔ W3；W5 ↔ W6 | 写面不相交（`.opencode` vs `.eureka`），无严格依赖 |
| **E9** | 跨支线协调边 | W7 ↔ S5 W1 四支线在产文件 | 只读；修复走协调批；**W1 在飞期间零修改** |
| **E10** | 受保护/治理边 | W5/W6 ↔ `.opencode` / `.eureka` 活性规则面 | 补丁前快照 + s0401 + V-f32-2 + GN-004 |
| **E11** | 调度边（共享闸门） | W4/W5/W6/W8 ↔ V-f32-1/2/3 | 闸门是单点决策；L2 返回闸门包，主线程裁决后续接 |
| **E12** | 调度边（共享证据） | 全体 WP ↔ `test_reports/f32/` | 证据目录按 WP 子目录隔离；W8 汇总 |
| **E13** | **共享锚点协调边** | W7 ↔ W1 主线（`current-note.md` / `README.md` / `AGENTS.md` / `ANCHORSHISTORY.md`） | 这些锚点 W1 主线也会读写 → W7 必须走 `cross-branch-coordination` + 取得 W1 ack/避让窗口；W1 未收口时只写 f32 ledger（本次事故留痕由主线程一次性写入并记 hash） |

**冲突面核对**：唯一跨路共享写面是 `ledger/` 单点文档（E6），已分时；W2/W3、W5/W6 写面不相交（E8）；跨支线由 E9 归因；共享锚点由 E13 归因；无未归因冲突。

---

## 五、最大独立集（MIS）+ 宽度声明

> 顶点 = 9 WP；冲突边 = E1–E5 的传递闭包 + E8 的反面（写面相交）。E6/E7/E9/E10/E11/E12 为调度/协调/治理边，不计入独立集约束。

- B1 可并行：{W1, W2, W3}（W1 写 canonical；W2/W3 只读扫描；写面不相交、无严格依赖）→ 3。
- B3 可并行：{W5, W6}（`.opencode` vs `.eureka` 写面不相交）→ 2。
- 其余 W0/W4/W7/W8 为前置/收口点，串行。
- **最大独立集 |α| = 3**（B1）；B3 宽度 = 2。**实际执行宽度按资源余量（§4.16）**，不设固定上限。

---

## 六、调度设计

### 6.1 批次

| 批次 | 内容 | 依据 |
|---|---|---|
| **B0 取证** | W0 | E1 前置 |
| **B1 基线** | W1 / W2 / W3（[P]×3） | E1 后；canonical 草案 + 多载体扫描并行 |
| **B2 裁定** | W4 → **V-f32-1**（canonical 冻结）→ **V-f32-2**（补丁计划） | E2/E3 |
| **B3 补丁** | W5 / W6（[P]×2） | V-f32-2 后；E8 |
| **B4 同步** | W7 | E4；E9 协调 |
| **B5 收口** | W8 → **V-f32-3** | E5；C-f32-1..8 |

### 6.2 共享装置/写面调度

| 共享面 | 调度 |
|---|---|
| `ledger/` 单点文档 | 按 WP 分文件；同文件只由所属 WP 写；W4/W8 只读汇总 |
| 扫描/lint 脚本 | 单点资产落 `test_reports/f32/`；W2/W3/W8 复用；不各写一套 |
| `.opencode` / `.eureka` 补丁 | W5/W6 分侧并行；各自快照；不跨侧同一文件 |
| GN-004 | T1（规划）/T2（补丁前）/T3（交付前）；不与实现线程混 |
| S5 W1 消费面 | 只读；W7 出协调结论；W1 在飞期间不写 |

### 6.3 验证批次合并

VB-S0（W0）→ VB-S（W2/W3 共用扫描脚本，一次跑多载体）→ VB-R（W1/W4）→ VB-V（W5/W6 分侧）→ VB-final（W8 汇总）。**不逐点跑全量**。

---

> **认知探针 RED 时序（E3 修正）**：RED 在 **W0/W4** 对 **pre-fix 快照副本**运行（fixture hash 记录在案）；W8 只跑 GREEN 并对照 RED 记录。快照必须包含探针实际读取的文件集，且 fixture 须移除/中和已纠正的根 `AGENTS.md` ambient 内容。

## 七、委派结构与深度（准入三问 + 本支线示范）

> 本支线**自身必须示范修正后的委派语义**：L1→L2→L3；嵌套默认可用；闸门返回-续接；`task_id` 链式登记。
> **L1 定义（A2 修正）**：**S5 主线程 = 闸门主线程；f32 L1 = `general` 分支代理**（由 S5 主线程拉起）。L2/L3 的闸门包经 f32 L1 中继到 S5 主线程；续接用被续接节点自身的 `task_id`。

| 层 | 单元 | 闭包证据 | 接口证据 | 净收益 | 结论 |
|---|---|---|---|---|---|
| L1 | f32 | C-f32-1..8 | 对外接口窄（canonical + 补丁 + 证据） | 父层注意力省 | **建层（闭包单元）** |
| L2 | Route S / R / V | 各路有独立闭合判据（§三各列） | 三路间仅「inventory/canonical → reconcile → apply/verify」依赖带 | 三路并行/串行分层 | **建层（3 路）** |
| L3 | W0–W8（9） | 每 WP 有独立闭合判据 | 无对外接口 | 逐点并行/串行 | **建层（工作包）** |

**深度**：L1→L2→L3 三层；L2 可在本路内再拉起 L3；W2/W3 内部可按目录分批嵌套；**禁止自利并案**（不同侧/不同类别各有独立判据则各成 WP）。

**闸门协议（本支线强制）**：

1. L2/L3 遇 `[V]`（V-f32-1/2/3）→ 返回**闸门包**：证据 + 选项 + 待决问题 + 当前产物路径；
2. 不得自行拉 GN-004、不得自行拉 `question`、不得自行闭环审查；
3. **S5 主线程**拉 GN-004 + 人类裁决（f32 L1 只做中继，不自行拉）；
4. **S5 主线程**用**被续接节点自身的 `task_id`** 续接该 L2/L3，把裁决作为新输入；
5. L2 拉起 L3 时，L2 捕获每个 L3 的 `task_id` 并随回报逐字上交；主线程按「根 → 分支 → 叶」链式登记（`.eureka/rules-7.md` §五 范例）。

> **反模式规避**：无空壳层；无「返回-重调度」压平；无「遇闸门即断头」；无「嵌套 ID 不可登记」的错误假设。

---

## 八、逐工作包委派就绪 brief（+ 回退点 + 证据落点）

> 每 WP 交付 = 干净任务 + 隔离上下文 + 明确闭合判据 + 明确禁区。执行期按本表生成 brief。

**Brief 模板**：

```
[WP-ID] 边界：<只读什么、只写什么>
        接口：<输入 = 依赖 WP 的产物；输出 = 本 WP 交付物>
        判据：<§三 独立闭合判据原文>
        禁区：<不写 public/、不写 W1 在飞文件、不删除历史、补丁须过 V-f32-2>
        证据落点：<ledger / test_reports/f32/>
        闸门：<遇 [V] 返回闸门包，不自行拉 GN-004/question>
```

### Route S

- **W0**｜边界：只读会话/规则/规格；写 `ledger/incident_evidence.md` + `test_reports/f32/intake/`。**产出**=证据表（会话、文件、行号、原文）。**禁区**：不做裁定、不写规则面。
- **W2**｜边界：只读 `.opencode/**` + 根 `AGENTS.md`；写 `ledger/inventory_opencode.md` + `ledger/inventory_agents.md` + `test_reports/f32/scan/opencode/`。**接口**=W0 证据表。**判据**=§三 W2。**禁区**：不改 `.opencode` / `AGENTS.md`；不把「命中」直接当「修复」。
- **W3**｜边界：只读 `.eureka/**`；写 `ledger/inventory_eureka.md` + `test_reports/f32/scan/eureka/`。**接口**=W0 + W2 的「文件 × 发现条目」多标签口径（含独立文件计数）。**判据**=§三 W3。**禁区**：不改 `.eureka`；不静默合并 sides。

### Route R

- **W1**｜边界：写 `ledger/canonical_semantics.md`；消费 W0。**判据**=§三 W1。**禁区**：不把 side-specific 差异写成 canonical；不覆盖旧表述引文。
- **W4**｜边界：写 `ledger/reconcile_plan.md`；消费 W1/W2/W3。**判据**=§三 W4。**禁区**：不执行补丁；不对高严重度项静默；不跳过 V-f32-1/2。

### Route V

- **W5**｜边界：V-f32-2 后写 `.opencode/**` + `test_reports/f32/apply/opencode/`。**判据**=§三 W5。**禁区**：不写 `.eureka`；不改 W1 在飞文件；不删除旧文本。
- **W6**｜边界：V-f32-2 后写 `.eureka/**` + `test_reports/f32/apply/eureka/`。**判据**=§三 W6。**禁区**：不写 `.opencode`；不改 W1 在飞文件；不删除旧文本。
- **W7**｜边界：写 `ledger/consumer_sync.md` + 四类锚点；S5 四支线只读。**判据**=§三 W7。**禁区**：写前过 **s0401**；跨支线走 **`cross-branch-coordination`**；W1 在飞期间零修改其文件，共享锚点先取 ack/避让窗口；消费者修复走协调批；不改 AGENTS.md 以外的核心资产（AGENTS.md 已获人类指令授权）。
- **W8**｜边界：写 `test_reports/f32/verify/` + `ledger/closure.md`。**判据**=§三 W8。**禁区**：不对未闭合前置做收口；不只跑「读一遍规则」的假探针。

**逐 WP 回退点 + 证据落点**：

| WP 组 | 失败回退点 | 证据落点 |
|---|---|---|
| W0 | 无（首个）→ 回退「事故档初稿」 | `ledger/incident_evidence.md` + `test_reports/f32/intake/` |
| W1 | 回退 W0 证据表 | `ledger/canonical_semantics.md` |
| W2/W3 | 无（只读）→ 回退「扫描脚本 + 原始输出」 | `ledger/inventory_*.md` + `test_reports/f32/scan/` |
| W4 | 回退逐项 inventory 原文 | `ledger/reconcile_plan.md` |
| W5/W6 | 逐文件快照恢复（`test_reports/f32/snapshots/`） | `test_reports/f32/apply/` |
| W7 | 回退补丁前锚点快照 | `ledger/consumer_sync.md` + 锚点 diff |
| W8 | 回退逐 WP 证据原文 | `test_reports/f32/verify/` |
| **支线级** | **保留事故档 + canonical 草案；不强行改规则面** | 本目录 + 事故档 |

---

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| `.opencode`（工程过程） | 修正后的开发侧规则/技能 | 现行 `.opencode/**` | `.opencode/rules/**`、`.opencode/skills/**`、加载配置（只读） |
| `.eureka`（产品侧） | 修正后的产品侧规则/技能/agents | 现行 `.eureka/**` | `.eureka/rules/**`、`.eureka/skills/**`、`.eureka/agents/**` |
| S5 W1 四支线 | 消费者同步结论 + 协调批 | 四支线 spec/tasks | 只读；修复走协调批 |
| S5 总规划 | 一级事故整改状态 | s5-finalization 四锚 | `current-note` / `README` 状态行 |
| AGENTS.md / current-note / ANCHORSHISTORY / README | 事故留痕指针 | 人类授权 | 锚点写面 |
| GN-004 | T1/T2/T3 审查 | 四锚 + 事故档 + 证据 | 审查记录 |

---

## 十、失败回退锚点

| 层级 | 回退锚点 |
|---|---|
| 支线级 | 保留事故档 + canonical 草案；`.opencode`/`.eureka` 恢复补丁前快照 |
| Route S | 只读，无源文件改动；回退扫描脚本与原始输出 |
| Route R | 回退逐项 inventory 原文；不覆盖旧结论 |
| Route V | 逐文件快照恢复；不删除历史副本 |
| 单 WP | 该 WP 证据原文 |
| 补丁执行 | `test_reports/f32/snapshots/` 逐文件恢复 |

---

## 十一、树级自检 A–F

- **A 结构完整**：A1 判据↔WP 双向覆盖（C-f32-1..8 ↔ 9 WP，见 checklist §一）✅；A2 六列填满无「待定」✅；A3 边标型+依据 ✅。
- **B 并行合理性**：B1 W2↔W3、W5↔W6 逐对复算无冲突（写面不相交 + 无严格依赖）✅；B2 串行边归因（W0 前置、W4 裁定、W7 同步、W8 收口）✅；B3 逐点扫无「未归因串行」✅；B4 独立集取最大（3）✅。
- **C 调度**：C1 单点文档/脚本/GN-004/闸门均有调度 ✅；C2 验证批次合并（扫描一次跑多载体）✅。
- **D 可复算**：D1 矩阵→冲突图→独立集重算一致（α=3）✅；D2 假设清单（§十二）✅。
- **E 风险**：E1 逐 WP 回退 + 补丁前快照 ✅；E2 重开条件（§十三）✅。
- **F 树级**：F1 每层准入证据在案 ✅；F2 接口表完整（含 E9/E10）✅；F3 工作包=单点 ✅；F4 无空壳层、无「返回-重调度」压平 ✅；F5 每层净收益说明 ✅；F6 跨支线共享面有协调 ✅。
- **通过标准**：A–F 全过 + 无「未归因」→ 可提交 T1。

---

## 十二、假设清单（推断项不得用于合并/拆分）

**已验证**（2026-10-17）：

- `.opencode/opencode.json` 只加载 `.opencode/rules/*.md`。
- `.opencode/rules/rules-7.md` 全文 0 次「嵌套」；`.eureka/rules/rules-7.md` 含集群/嵌套/task_id 链式登记。
- `~/.config/opencode/opencode.json`：`subagent_depth=1000000`；`agent.general.permission.task={"*":"allow"}`。
- `.trae` 压测指南仍有「`parallel-sub-agent` 无 `Task` 工具，无法直接拉起 GN-004」；`.opencode` 副本已软化。
- S5 四支线仍使用 `parallel-sub-agent` / `general_purpose_task`；f24/f30 分层、f27/f31 扁平 = 各自声明，**不强制统一**（避免把扁平“修”成三层）。
- W1 主会话 `ses_eb6f69addffegHDHyetrd7teGW` 16:45–16:52 发出 9 个叶委派；**9 个 direct child sessions 均已返回**（task_id 见 W0 证据表）；W1 主线状态另行取证（2026-10-17 17:xx）。

**推断**（待 W2/W3 取证）：

- `.opencode`/`.eureka` 中还有多少同类未限定能力断言——须全谱扫描。
- `.eureka/skills` 是否仍有「主线程专属」无续接说明——须逐 skill 取证。
- S5 四支线消费者修复是否影响在飞 W1——须 W7 协调结论。
- 认知探针的具体问答与判分口径——须 W8 设计并红先证。

---

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| `.opencode` / `.eureka` 规则面新增/删除 | 重跑 W2/W3 inventory + sync test |
| S5 四支线消费者口径变化 | 重评 W7 协调批 |
| W1 在飞 agent 落地 | 重新检查消费面冲突；必要时追加批 |
| V-f32-1 canonical 语义变更 | 重跑 W4/W5/W6/W8 |
| 认知探针发现新误读 | 追加 lint 规则 + 回 W1/W4 |
| 人类裁定「GN-004 可由中层拉起」 | 改变 K3/K7；必须走 V-f32-1 重新冻结 |
| 补丁导致规则面不可用 | 按快照回退；重开 W4 |

---

## 十四、变更区（append-only）

- v1（2026-10-17）：初版——9 WP（W0–W8）；三路（S/R/V）；冲突图 E1–E12；MIS |α|=3；L1→L2→L3 + 闸门返回-续接；自身作为修正后范式的参考实现。
- v2（2026-10-17 T1 两轮复审修正）：A1/A2、A3/A4/A5、B1/B2/B3、C1–C3、E1–E4、F1–F3、G1/G2 已按两轮复审修正；**C4/D1/D2 残留见第三次复审**（I1/C-f32-5/W4/事故档 §2.1 item 3/W0 parent/状态行/v2 声明）；**H1 登记已加，总门关系待人类**；**未宣告 T1 PASS；待完整复审。**（**历史条目；T1 已由人类 2026-10-17 收口；当前状态见 T3 记录/closure**）
