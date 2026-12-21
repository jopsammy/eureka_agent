# f24-golden-baseline · 黄金基线套装 · 结构面（topology.md）

> **状态**：**规划中（T1-R2 阻断 → v3 修正 → T1-R3/T1-R4 阻断 → v5 修正 → T1-R5 = 警示放行）**｜2026-11-07｜**不宣称闭合**；进入 GB1 待人类裁决；actual id 除 T1-R5 外待回填/缺失。
> **锚位**：任务四锚之「结构面」（定形=spec.md / 结构=本文件 / 执行=tasks.md / 证据=checklist.md / 交接=note.md）。
> **定位**：承载工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 组级语义层 / 委派树 / 装置窗口调度 / 回退点。读者 = 调度者（主线程）与 GN-004。
> **上级契约**：`s5-finalization` f24 行 / W1 / 测试装置；f24 主支线四锚只读。

> **修订记录 v1（2026-11-06）**：初版——五路（GB-M/A/B/RT/F）、三通道、五批次、GB-LIVE 单窗口、MIS=5。
> **修订记录 v2（2026-11-06，GN-004 T1 阻断修正）**：**P0-5**——明确独立集按**依赖 DAG**计算（非冲突图）；重算 **|α|=4**（唯一最大反链 = `{GB-M1, GB-A1, GB-B1, GB-RT1}`），修正 v1「5」把 GB-F 误计入宽度；GB-LIVE 拆「窗口准备（可与静态并行）/ 注入（待静态产物）」两相；M2 依赖三处统一为 `{GB-M1, GB-RT1}`（**删除 F1 依赖**，避免与既有 M2→F1 形成环）；新增 **GB-RUN / GB-WALL**；CP 命名统一为 `CP-GB-0/1/2/3/final + CP-GB-WALL`；P2 项（chunk 粒度/复核脚本归属/known_diffs schema/负载敏感例外）补齐。**（v2 的「唯一最大反链」与「prep 依赖 A1/B1/RT1」表述已被 v3 作废。）**
> **修订记录 v3（2026-11-06，GN-004 T1-R2 阻断修正）**：**HARD-2**——GB-LIVE 的 prep/inject **改为调度门（不进入 MIS 顶点集）**：prep = 窗口领用/前置门准备（**不依赖静态产物**）；inject = 调度门（prep + A1/B1/RT1 完成后放行）；**删除**「prep 依赖 A1/B1/RT1」与「唯一最大反链」（v2 该表述作废）；MIS 仍 = 4（`{M1,A1,B1,RT1}` 或 `{M2,A2,B2,RT2}` 等值）。**HARD-3**——GB-B1 输入补 136 id 表 + `selfcheck_audit.md §4.2/§4.5` 映射规则；产出 `mapping_source`/`mapping_verified`；假设清单增「136↔65 映射为审计侧构造」。**SOFT/N-12**——点级矩阵标题改「七列（六列必填 + 上下文）」；CP 统一为 `CP-GB-0 / CP-GB-A / CP-GB-B / CP-GB-RT / CP-GB-WALL / CP-GB-F / CP-GB-3 / CP-GB-final`（v2 的 `CP-GB-1/2` 表述作废）。
> **修订记录 v4（2026-11-07，GN-004 T1-R3 阻断修正）**：**HARD-4**——登记 **F40 唯一测试入口适配器**：GB-RUN 产出适配器调用入口；GB-WALL 升级为适配器 10 件证据 + 六值；GB-LIVE 的每个 chunk 必须经适配器；§九接口表增适配器共享面；§十一假设增 14 条孤立路径处置。P1-g 在 GB-B1 输入/判据中显式要求 `isolated_paths.json` 或扩展映射。

> **修订记录 v5（2026-11-07，GN-004 T1-R4 阻断修正 HARD-5）**：统一闸门最小证据集 = run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`，删除 GE17 等「四件套」弱口径；`time_wall.json` 改适配器实际 schema；GB-RUN 删 `--offset` 改 `--script-arg --offset --script-arg <N>`；§6.2 纳入 1536 重载例外；台账校正（T1-R3/T1-R4=阻断）；孤立路径 14→18（审计侧构造、待复核）；P1-i GB-F1 依赖补 GB-M2。
> **修订记录 v6（2026-11-07，人类裁决回灌 · 意图/拓扑修订）**：§十三追加——**多 offset 多窗口并行**（45/46/47…）取代单窗口串行；共享核/桥只读；同文件写面令牌；静态 4–6 叶并行、live 分片并行、资源动态宽度；**连续基线 cadence**；D 类先优化 / 2G 须物理硬阻断 + GN-004；A/B/C 执行口径。**仅追加，旧 §五/§6.2/§七 中「单窗口串行」降级为历史/默认态；不宣称闭合；不启动 GB2。**

---

## 〇、支线定位（一个整体方案）

黄金基线 = **映射表增量的规格来源** ↔ **A/B/RT 三通道的可执行投影** ↔ **R-GB 冻结快照**。三者互相咬合：映射表定义「覆盖什么」，三通道证明「确实覆盖」，冻结证明「数字可复算」。拆成多支线会使「表 ↔ 三通道」双向覆盖割裂，故**不拆支线**；内部拆五路 + 共享 live 窗口。

---

## 一、工作图总览

**根**：f24-golden-baseline（闭包单元）。**五路**：GB-M（映射增量）/ GB-A（机械过饱和）/ GB-B（MDLT）/ GB-RT（红队）/ GB-F（冻结收口）。**共享 live 窗口**：`GB-LIVE` 组级语义层（由组 lead 持有，跨 GB-A2/B2/RT2 串行分配）。

```mermaid
flowchart TD
  ROOT["f24-golden-baseline root（后继支线 · 闭包单元）"]

  subgraph GM["GB-M · 映射增量（append-only）"]
    M1["GB-M1 增量口径 + S5 新语义条目"]
    M2["GB-M2 增量对账 + 定稿"]
  end
  subgraph GA["GB-A · 通道 A 全局过饱和"]
    A1["GB-A1 L0–L2 静态全量"]
    A2["GB-A2 L3–L5 live/SI"]
  end
  subgraph GB["GB-B · 通道 B 全局 MDLT"]
    B1["GB-B1 65 路径脚本注册表 + 136 覆盖点"]
    B2["GB-B2 全量执行（含 108 缺口）"]
  end
  subgraph GR["GB-RT · 红队"]
    RT1["GB-RT1 三源剧本合并（静态）"]
    RT2["GB-RT2 全案 live/受控执行"]
  end
  subgraph GF["GB-F · 冻结收口"]
    F1["GB-F1 R-GB 数字链 / 环境指纹 / 零劣化"]
    F2["GB-F2 冻结快照 + 残余表"]
  end
  subgraph GH["跨路"]
    RUN["GB-RUN 三通道 runbook"]
    WALL["GB-WALL 时间墙/缺陷闸门"]
  end
  subgraph GL["GB-LIVE · 组级语义层（共享 dev 窗口）"]
    L0["prep 调度门：窗口/前置门（无静态依赖；不计 MIS）"]
    L1["inject 调度门：prep + A1/B1/RT1 放行（不计 MIS）"]
  end

  M1 --> M2
  RT1 --> M2
  A1 --> A2
  B1 --> B2
  RT1 --> RT2
  A1 --> L1
  B1 --> L1
  RT1 --> L1
  L0 --> L1
  L1 --> A2
  L1 --> B2
  L1 --> RT2
  M1 --> F1
  A2 --> F1
  B2 --> F1
  RT2 --> F1
  M2 --> F1
  F1 --> F2
  F2 --> GB4["GB4 GN-004 T3 + 人类 [V] + G2"]
  M2 --> GB4

  A1 --> RUN
  B1 --> RUN
  RT1 --> RUN
  A2 --> RUN
  B2 --> RUN
  RT2 --> RUN
  A1 --> WALL
  A2 --> WALL
  B1 --> WALL
  B2 --> WALL
  RT1 --> WALL
  RT2 --> WALL

  F39["f39 W7 live / f28 C8 live（输入，FAIL/UNDECIDABLE 入残余）"] -.-> B2
  F24["f24 条件闭合基线（只读；主表哈希断言）"] -.-> A1
  F24 -.-> B1
  F24 -.-> RT1
```

**图例**：实线 = 严格依赖；虚线 = 输入/接口（只读复用）。**GB-WALL 是判据闸门（不改调度宽度）**；`GB-RUN` 是入口聚合（依赖静态产物、随 live 刷新）。

---

## 二、从交付物反推拆点

| 交付物 | 拆点 |
|---|---|
| A 全量套装 | 静态 L0–L2（GB-A1）+ live L3–L5（GB-A2） |
| B 全量剧本 | 注册表（GB-B1）+ 全量执行（GB-B2） |
| RT 剧本 | 三源合并（GB-RT1）+ 全案执行（GB-RT2） |
| 映射增量 | 口径/新语义（GB-M1）+ 对账定稿（GB-M2） |
| 冻结 | 数字链/环境/零劣化（GB-F1）+ 快照/残余（GB-F2） |
| 三通道入口 | GB-RUN（runbook；依赖静态产物、随 live 刷新） |
| 时间墙/缺陷闸门 | GB-WALL（每案 run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`；判据闸门，不改调度宽度） |
| 三通道闸门 | 共享 live 窗口调度（GB-LIVE lead：窗口准备 / 注入调度两相） |

**粒度双界**：下界 = 单点可独立机判 + 复算命令；上界 = 单上下文可稳定完成（一层 / 一组 / 一源）。全部落在区间内。

---

## 三、点级矩阵（七列：六列必填 + 上下文）

| WP | 写面 | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据（EARS） |
|---|---|---|---|---|---|---|
| **GB-M1** | `ledger/semantic_map.delta.md` | — | f24 映射表（只读） | VB-M | 可隔离 | 当给定 f24 表与 S5 新证据，增量应 append-only 定义口径并登记 f39/URSL/f28/f34/f37/f38 新语义条目，以便对账 |
| **GB-M2** | 同上（对账段） | — | **GB-M1, GB-RT1**（删除 F1 依赖，避免与 M2→F1 成环） | VB-M | 可隔离 | 当增量与 RT 结果齐备，应完成计数对账、f24 主表哈希断言且无未标注开放项，以便 C-GB-5 |
| **GB-A1** | `test_reports/f24gb/channelA/static/**` | 无 dev | f24 L0–L2 资产 | VB-A1 | 可隔离 | 当运行 L0–L2 全量，应逐片有 rc/计数/墙钟且数字链落盘；typecheck 基线红逐条登记 owner，以便 C-GB-1 |
| **GB-A2** | `channelA/live/**` | **本实例 dev（offset 独占）** | GB-A1, **LIVE-inject（调度门）** | VB-A2 | 可隔离 | 当持有本实例窗口，应跑 L3–L5（共享面用 SI）并逐片六值，以便 C-GB-1 |
| **GB-B1** | `channelB/registry/**` | 无 dev | f24 B-00 runbook + 探针索引 + **f24 `semantic_map.md` 136 id 表（只读）** + **`selfcheck_audit.md §4.2/§4.5` 映射规则** + **18 孤立路径清单（审计侧构造、待复核）** | VB-B1 | 可隔离 | 当给定 136 id 表、65 路径与映射规则，应产出可复跑脚本注册表 + `mapping_source`/`mapping_verified` + `isolated_paths.json`（或扩展映射）；136 点全部有归属，以便 C-GB-2 |
| **GB-B2** | `channelB/live/**` | **本实例 dev（offset 独占）** | GB-B1, **LIVE-inject（调度门）**, f39 W7/f28 C8 结果（只读，FAIL/UNDECIDABLE 入残余） | VB-B2 | 可隔离 | 当持有窗口，应对 136 点建立**五段链**并六值；按 **15 execution_covered + 13 partial** 登记；7 条有证据路径复核、58 条重跑；6 点**补跑子路径或标 partial**（剔除仅经 V-GB-2/人类）；**禁止 28 简写/1+15+13**；复用过 env+契约前置门，以便 C-GB-2 |
| **GB-RT1** | `redteam/registry/**` | 无 dev | f38 04/20、f13 B6/B7、S5 支线 | VB-RT1 | 可隔离 | 当合并三源，应产出逐案剧本（攻击 / 预期拒绝或收敛 / 机判 / 证据 / owner）且覆盖声明无空格，以便 C-GB-3 |
| **GB-RT2** | `redteam/live/**` | **本实例 dev + 受控注入** | GB-RT1, **LIVE-inject（调度门）** | VB-RT2 | 可隔离 | 当持有窗口，应逐案执行并产出拒绝/收敛证据；无法执行者六值登记，以便 C-GB-3 |
| **GB-F1** | `freeze/R-GB.json`、`freeze/environment.txt`、`freeze/degradation.md` | 只读 | GB-A2/B2/RT2 + GB-M1 + **GB-M2** | VB-F | 可隔离 | 当三通道结果齐备，应刷新数字链/环境指纹并对照 f24 R-00/R-00b 输出零劣化或逐项归因，以便 C-GB-4 |
| **GB-F2** | `freeze/R-GB-snapshot/**`、`freeze/residual.md` | — | GB-F1, GB-M2 | VB-F | 可隔离 | 当 R-GB 与增量定稿，应产出冻结快照 + 残余六值表，以便 C-GB-4/C-GB-5 |
| **GB-RUN** | `test_reports/f24gb/runbook.md` | — | GB-A1/B1/RT1（静态）；GB-A2/B2/RT2（刷新） | VB-RUN | 可隔离 | 当静态产物齐备，应产出 **F40 适配器调用入口**（`test_entry_adapter.py` + `--script/--script-arg/--case-id` + `--script-arg --offset --script-arg <N>` + 审批门）+ A/B/RT 三通道入口 + 护栏 + 分片 ≤5min；live 后刷新，以便全体复跑 |
| **GB-WALL** | `wall/**` | 只读（每案产物） | 随 A/B/RT 每案 | VB-WALL | 可隔离 | 当每案执行，应经适配器并落 **run 级 `summary.json` + case 级 9 件**（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）= 10 件 + `selfcheck/red_first/defects`；`time_wall.json` 按适配器实际 schema（`approval.approved_overrun`/`approval.human_approved`；`overrun`/`approved_exception` 为 GB-WALL 派生），`resource`/`cleanup` 分别在 `resources.json`/`orphans.json`；缺一不得 PASS；只校 4 件即 PASS = 绕过 F40；委派缺 `time_wall` 即无效，以便 C-GB-7 |
| **GB-LIVE** | `test_reports/f24gb/live_window/**` | dev/CDP + **适配器** | **prep**：无静态依赖（窗口/前置门）；**inject 调度门**：prep + GB-A1/B1/RT1；**不作为独立 WP/MIS 顶点** | VB-LIVE | 组级 | 当窗口领用后，应按 chunk（单案/单片，含 time_wall）**经适配器**串行执行并记录前置门/owner/释放；共享面用 SI，以便三通道不互扰 |
| **GB-0（G2）** | 主线程 closeout 记录 | — | GB3 收口 | — | 主线程 | 当 GB3 收口，主线程应同步 `current-note.md` 七字段；未过 G2 不得全局闭合（子代理只读） |
| **GB0** | 本目录四锚 + note + `ledger/{gn004_t1_fix.md,gn004_t1_r2.md,gn004_t1_r2_fix.md,gn004_t1_r3.md,gn004_t1_r3_fix.md,gn004_t1_r4.md,gn004_t1_r4_fix.md,gn004_t1_r5.md}` | — | — | — | 主线程/规划 | 当四锚齐备且 T1-R5 = 警示放行落盘，应获人类进入执行，以便后续批次 |

---

## 四、冲突图（边型）

| # | 边型 | 涉及 | 依据 |
|---|---|---|---|
| **GE1** | 严格依赖 | GB-M1 → GB-M2 | 增量口径是定稿输入 |
| **GE2** | 严格依赖 | GB-RT1 → GB-M2 | 红队新语义需入映射增量 |
| **GE3** | 严格依赖 | GB-A1 → GB-A2 | 静态层齐才跑 live |
| **GE4** | 严格依赖 | GB-B1 → GB-B2 | 注册表是执行输入 |
| **GE5** | 严格依赖 | GB-RT1 → GB-RT2 | 剧本是执行输入 |
| **GE6** | 严格依赖 | {GB-A2, GB-B2, GB-RT2} → GB-F1 | 冻结需三通道结果 |
| **GE7** | 严格依赖 | GB-M1 → GB-F1 | 映射增量为数字链/diff 输入 |
| **GE8** | 严格依赖 | GB-F1 → GB-F2 | 快照需数字链 |
| **GE9** | 严格依赖 | {GB-F2, GB-M2} → GB4 | T3/[V] 需冻结与增量定稿 |
| **GE10** | **共享写面（串行）** | GB-M1 → GB-M2 | 同写 `semantic_map.delta.md`，分时串行 |
| **GE11** | **共享装置（调度）** | GB-A2 / GB-B2 / GB-RT2 ↔ GB-LIVE | 同一 dev 窗口，组 lead 串行分片 |
| **GE12** | 共享装置（调度） | 全体 ↔ 共享核/桥 | 只读 attach；不得单方重启 |
| **GE13** | 共享写面（append-only） | 全体 → `test_reports/f24gb/` | 分目录、分时追加 |
| **GE14** | 输入只读 | f39/f28/f24/f13 证据 → GB-A/B/RT | 复用前须过 env fingerprint + 契约版本/哈希前置门 |
| **GE15** | 调度边 | 全体 ↔ GN-004 | 分批审查 |
| **GE16** | **严格依赖** | **GB-M2 → GB-F1** | 冻结需增量定稿（与 §三 F1 依赖一致；M2 不再依赖 F1，无环） |
| **GE17** | **判据闸门（调度）** | {A1,A2,B1,B2,RT1,RT2} → **GB-WALL** | 每案 = **run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`**；缺一不得 PASS；**只校 4 件即 PASS = 绕过 F40**；**不改调度宽度** |
| **GE18** | **入口聚合（调度）** | {A1,B1,RT1} → **GB-RUN**；{A2,B2,RT2} → GB-RUN（刷新） | 入口依赖静态产物、随 live 刷新 |

> **无未归因冲突**：静态面（M1/A1/B1/RT1）写面两两不相交；live 面由单窗口 + 组 lead 串行；证据域分目录（`channelA/`、`channelB/`、`redteam/`、`freeze/`、`wall/`）。
> **MIS 口径声明（P0-5）**：§五按**严格依赖 DAG**（GE1–GE9 + GE16）计算，**不把冲突图的共享面/调度边计入独立集约束**；GB-WALL/GB-RUN 为闸门/聚合，不计宽度。

---

## 五、最大独立集（MIS，按依赖 DAG 重算）

> **P0-5 / HARD-2 更正**：v1「MIS=5」把 GB-F 误计为第五个并行宽度；v2 的「LIVE-prep 依赖 A1/B1/RT1」与「prep 可与静态并行」互相矛盾。v3 固定语义：**GB-LIVE 的 prep/inject 是调度门，不是 DAG 顶点**；prep 无静态依赖；inject 调度门 = prep + A1/B1/RT1 完成后放行。MIS 只在**严格依赖 DAG（GE1–GE9 + GE16，不含调度门）**上计算。

**DAG 分层（自依赖列独立复算；不含 prep/inject 调度门）**：

| 层 | 节点 | 入边 |
|---|---|---|
| L0 | **M1, A1, B1, RT1** | 无（静态起点） |
| L1 | **M2, A2, B2, RT2** | M2←{M1,RT1}；A2←A1；B2←B1；RT2←RT1 |
| L2 | F1 | ←{A2,B2,RT2,M1,M2}（GE6/GE16） |
| L3 | F2 | ←F1 |
| L4 | GB4 | ←{F2,M2} |

**最大反链**：L0 = 4（`{M1,A1,B1,RT1}`）；L1 = 4（`{M2,A2,B2,RT2}`）；跨层集合无 >4。**|α| = 4**（两个等值最大反链，**非唯一**；v2「唯一」表述作废）。

- **静态宽度 = 4**（M1/A1/B1/RT1 并行）。
- **live 宽度 = 1**（GB-LIVE 单窗口；A2/B2/RT2 串行 chunk，GE11；调度门不计入 MIS）。
- **收口宽度 = 1**（F1→F2 串行）。

> **宽度声明**：4 为结构上限；**实际宽度 = 资源参数**（`§4.16` 并行不设限）。live 面**强制 1 窗口**，不因独立集宽度放宽；GB-WALL 不改宽度（判据闸门）。

---

## 六、调度设计

### 6.1 批次（依依赖）

| 批次 | 内容 | [P] | 依据 |
|---|---|---|---|
| **GB0 规划闸门** | 四锚 + note + `ledger/gn004_t1_fix.md` + GN-004 T1 复审 + 人类进入执行 | — | GE 前 |
| **GB1 静态** | GB-M1、GB-A1、GB-B1、GB-RT1（并行）；GB-RUN（初版）；GB-WALL 模板；GB-LIVE 窗口准备 | [P]×4 | 写面不相交 |
| **GB2 live** | GB-LIVE lead 串行：GB-A2 → GB-B2 → GB-RT2（或按窗口预算重排，但同窗口不并行）；GB-WALL 逐案 10 件 + `selfcheck/red_first/defects` | 串行 chunk | GE11/GE17 |
| **GB3 冻结** | GB-M2（待 RT1/RT2）/ GB-F1 / GB-F2（F 路串行）；GB-RUN 刷新；主线程 G2 | 部分 | GE1/GE2/GE6/GE7/GE8/GE16 |
| **GB4 闸门** | GN-004 T3 + **V-GB-1（冻结）+ V-GB-2（逐条残余）+ V-GB-3（活测入口）** | — | GE9 |

### 6.2 共享 dev 窗口调度（组级语义层）

- **GB-LIVE lead 必须是子代理**（主线程不兼任）；持有窗口期间负责：前置门、chunk 顺序、证据落点、失败回退、窗口释放。
- **两相调度门（HARD-2）**：**prep** = 窗口领用/前置门准备，**不依赖静态产物**，可与静态面同时进行；**inject** = 调度门，必须待 prep + A1/B1/RT1 静态产物齐备才放行。A2/B2/RT2 依赖 inject。**prep/inject 均不作为独立 WP、不计入 MIS 顶点**；live 串行只由单窗口约束。
- **前置门（不过门不注入）**：实例归属（offset + `runtime_ports` + 实际 owner 一致）、端口三源对账、agent API 200、eureka 状态（真实 UI 开 `madokaEnabled=true`）、路由 `#/agents`、provider/model/apiKey、输入口（textarea>0 / send enabled）、资源（avail ≥6144MB、本实例 RSS <1GB）。
- **offset 独占**：按 `OFFSET_REGISTRY.md` 领用/释放；CDP 只连本实例口；**不连 baseline 9333**。
- **共享核/桥只读**：不重启、不 kill；需要变更走 `cross-branch-coordination`。
- **SI 私面替代（纳入调度）**：共享面不可单方杀时，L5/杀核杀桥用 `--self-iteration` 私面（自管核 **24096** / 桥 **28770**），按 SI 语义杀自有核/桥→恢复→对账；**绝不触碰共享 4096/8770**；SI 绿须注明「替代覆盖，非共享面执行」。
- **chunk 粒度（P2 统一）**：chunk = **单案或单片**，每 chunk 必须带 `time_wall`；不得把多个案拼成无墙长跑；chunk 顺序 A2（L3/L4/L5）→ B2（按组）→ RT2（按源）。
- **动作-读回闭环**：每动作后读回 DOM/网络/DB；10s 无预期变化 = `step_timeout` 早停（禁止固定等待）。
- **代码级墙**：通用整轮 ≤5min；MDLT 单案 ≤120s；stall 30s；资源阈值；`finally` 清理；外部 shell timeout 只作第二层。**重载运行器例外**：仅 cherry renderer-browser / web typecheck 因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经人类审批以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑（avail≥6144MB、记录实际 RSS 与引用、不得再高、不得把 `BLOCKED` 改写为 PASS）。

### 6.3 装置与证据

| 面 | 调度 |
|---|---|
| `test_reports/f24gb/` 证据 | 分目录 append-only；不并发重写 |
| `semantic_map.delta.md` | M1 → M2 串行 |
| GN-004 | GB0 T1 / GB4 T3 分批；不与执行线程混 |
| **F40 适配器** | **所有 A/B/RT 正式执行/复跑/取证的共享入口**；每 case 独立墙/证据目录；GB-LIVE 串行调度其调用 |
| 静态 vitest | 逐文件/分组，≤300s/片；不用一次全量；只可作适配器 `--script` 或非测试静态证据 |

---

## 七、委派结构与组级语义层（准入三问）

| 层 | 单元 | 闭包 | 接口 | 净收益 | 结论 |
|---|---|---|---|---|---|
| 根 | 黄金基线支线 | C-GB-1..7 + G2 | 表增量 + 三通道 + 冻结 | 全局基线 | 建层 |
| 中层 | GB-M / A / B / RT / F | 各路独立判据 | 跨路依赖 GE1–GE9 + GE16 | 并行 | 建层 |
| 跨路 | GB-RUN / GB-WALL | 入口聚合 / 判据闸门 | 无独立宽度 | 统一入口 / 防 P0 | 建层（非并行宽度） |
| **组级** | **GB-LIVE** | 单窗口调度 | 与 A2/B2/RT2 共享装置 | **避免装置互扰** | **必须建层（子代理 lead）** |
| 叶 | 逐 WP / 逐层片 / 逐案件 | 独立机判 | 无 | 逐点 | 直接派叶 |

**深度**：自定、不设上限；当前观察 = 根 → 五路 → WP → 层片/案（现状描述，非规范上限）。

**组级语义层正类判定**：GB-LIVE 满足「≥2 个叶共享同一装置窗口」⇒ **必须**由子代理 group lead 持有；不得由主线程兼任、不得把 A2/B2/RT2 直派叶后自行争窗口。

**拟委派树（ASCII）**：

```
f24-golden-baseline root（闭包单元）
├─ GB-M 映射增量（lead）
│   ├─ GB-M1 增量口径 + S5 新语义
│   └─ GB-M2 对账 + 定稿            （串行；同写 delta 文件）
├─ GB-A 机械过饱和（lead）
│   ├─ GB-A1 L0–L2 静态
│   └─ GB-A2 L3–L5 live/SI          （待 GB-LIVE 窗口）
├─ GB-B 全局 MDLT（lead）
│   ├─ GB-B1 65 路径注册表 + 136 点
│   └─ GB-B2 136 点全量执行          （待 GB-LIVE 窗口）
├─ GB-RT 红队（lead）
│   ├─ GB-RT1 三源剧本合并
│   └─ GB-RT2 全案执行               （待 GB-LIVE 窗口）
├─ GB-F 冻结收口（lead）
│   ├─ GB-F1 R-GB 数字链/环境/零劣化
│   └─ GB-F2 快照 + 残余六值
└─ GB-LIVE 共享 dev 窗口（独立组 lead；跨 A2/B2/RT2 串行）
```

---

## 八、逐 WP brief + 回退点

**Brief 模板**：边界 / 接口 / 判据 / 禁区 / 证据落点。

| WP | 边界（只写） | 接口（入→出） | 判据 | 回退点 |
|---|---|---|---|---|
| GB-M1 | `semantic_map.delta.md`（口径+新条目+**f24 主表 SHA-256**） | f24 表 + S5 证据 → 增量条目 | append-only + 哈希断言 + 无漏 | f24 表 |
| GB-M2 | 同上（对账段） | **M1 + RT1** → 定稿 | 计数对账 + 无开放项 | M1 |
| GB-A1 | `channelA/static/**` | f24 L0–L2 → 静态结果 | 逐片 rc/计数 + 数字链 + typecheck 复现/失效条件 | f24 L0–L2 |
| GB-A2 | `channelA/live/**` | A1 + LIVE-inject → L3–L5 | 六值 + 共享面 SI + time_wall | A1 |
| GB-B1 | `channelB/registry/**` | f24 B-00/索引 + **136 id 表 + 映射规则** → 注册表 | 65 路径 + 136 点归属 + `mapping_source/verified` + time_wall | f24 B-00 |
| GB-B2 | `channelB/live/**` | B1 + LIVE-inject + f39/f28 结果 → 五段链 | 136 点五段链 + 六值（15+13）+ 13 案/轮 + 6 点补跑/标 partial | B1 |
| GB-RT1 | `redteam/registry/**` | f38/f13/S5 → 剧本 | 三源无空格 + 双真值 + oracle 来源 + 预期判据 | f38/f13 案卷 |
| GB-RT2 | `redteam/live/**` | RT1 + LIVE-inject → 拒绝/收敛证据 | 逐案三段 + 可机判 + 不可机判收敛登记 | RT1 |
| GB-F1 | `freeze/R-GB.json` 等 | A2/B2/RT2/M1/**M2** → 数字链 | 零劣化或归因 + 环境指纹 | f24 R-00 |
| GB-F2 | `freeze/snapshot/**` + `residual.md` | F1/M2 → 快照 | 字段齐 + 残余六值（18 项） | F1 |
| GB-RUN | `test_reports/f24gb/runbook.md` | A1/B1/RT1 → **F40 适配器入口** + 三通道（live 后刷新） | 适配器调用 + 审批门 + 护栏 + ≤5min 分片 | 静态面 |
| GB-WALL | `wall/**` | 逐案 → **run 级 `summary.json` + case 级 9 件 = 10 件** + selfcheck/red_first/defects | 缺一不得 PASS；只校 4 件即 PASS = 绕过 F40；无 wall 委派无效；六值 | 该案 |
| GB-LIVE | `live_window/**` | prep（无静态依赖） + A1/B1/RT1 → inject 放行；**每 chunk 经适配器** | 前置门 + chunk 串行 + SI + 释放；**不计 MIS** | 静态面 |
| GB-0（G2） | 主线程 closeout | GB3 收口 → current-note 七字段 | 未过 G2 不得全局闭合 | — |

> **禁全局常量**：不触碰 `public/**`、`.trae/rules/**`、`.opencode/**`、`AGENTS.md`、`current-note.md`、f24 两目录、产品码；复用不重写；单次 ≤5min；装置无可见窗；**每案 `time_wall.json` 必填**。

---

## 九、接口表

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| f24 → GB | 条件闭合基线 / 映射表（SHA-256）/ 探针索引 / R-00 | — | `test_reports/f24/**`（只读；主表哈希断言） |
| f39 → GB-B2 | W7 live：PASS 项可复用；**T10/T11 FAIL、T9 frame、S3/S5 record、S4 未执行逐条入残余** / 契约 2.0.0 | — | `test_reports/f39/**`（只读；不重跑 PASS 项） |
| f28 → GB-B2 | C8 live：i18n 数据面 PASS；**menubar UI 未执行** | — | `test_reports/f28/**`（只读；UI 级 UNDECIDABLE） |
| f38 → GB-RT | 红队 45 + 8 回审 / RT-U 1–20 | — | `.trae/specs/f38.../04,20`（只读） |
| f13 → GB-A/B/RT | B6/B7 案卷 + 台账 | — | `test_reports/f13_*`（只读） |
| f34/f37/URSL → GB-RT | 红队/HSG/撤销语义 | — | 各支线（只读） |
| **F40 适配器 → GB-A/B/RT/WALL** | **唯一测试入口 / 代码级墙 / 六值 / run 级 summary + case 级 9 件 = 10 件** | `test_reports/_harness/test_entry_adapter.py` + `README.md` | 适配器为**共享测试入口**（GB-LIVE 每 chunk 经它；GB-WALL 校验其证据） |
| GB → 人类活测 | 黄金基线 + 三通道闸门 | — | `test_reports/f24gb/**` |
| GB → 各支线 | 可复跑基线（不替局部验证） | — | 只读引用 |

---

## 十、失败回退锚点

| 层级 | 回退点 |
|---|---|
| 支线级 | 回退 f24 条件闭合基线（映射表 + R-00/R-00b + 探针索引） |
| GB-M | 回退 f24 冻结映射表 |
| GB-A | 回退 f24 A-08 数字链 |
| GB-B | 回退 f24 B-07a 证据 + B-00 注册表 |
| GB-RT | 回退 f38/f13 原案卷 |
| GB-F | 回退 f24 R-00/R-00b |
| GB-RUN | 回退 f24 runbook 命令级入口 |
| GB-WALL | 该案判 `BLOCKED`（缺 run 级 summary + case 级 9 件/证据），不得 PASS |
| GB-LIVE | 释放窗口 → 回退静态面 |
| G2 | 主线程不同步 current-note 即全局未闭合 |

---

## 十一、假设清单

**已验证**：f24 条件闭合基线在案；f39/f28/f34/f37/f38/URSL 证据在案；双通道/资源/多开护栏现行有效；offset 登记机制可用。

**推断（执行期验证；不得作为已成立事实）**：
- f24 的 **15 execution_covered + 13 execution_covered_partial** 证据**只有通过 env fingerprint + 契约版本/哈希前置门后才可复用**；未过门即重跑；
- f39 W7 / f28 C8 的 **PASS 项**可作 GB-B2 输入而不重跑；FAIL/UNDECIDABLE 项只作残余输入；
- 136 覆盖点中的 108 缺口可在单窗口内分片完成（否则按 BLOCKED 分轮）；
- **136↔65 映射为审计侧构造**（B-00 无 id 级映射；源文 `selfcheck_audit.md §4.2/§4.5`），须 GB-B1 以 136 id 表 + 映射规则产出并复核（`mapping_source`/`mapping_verified`）；未复核不得称 136/136；
- **18 条孤立路径**（`B01-G09`、`B02-V10..V14`、`B03-D08/D09/D11`、`B04-F01`、`B04-F03`、`B04-F12`、`B04-F13`、`B04-F15`、`B04-F16`、`B05-E08`、`B05-E10`、`B05-E14`；**审计侧构造、待 R-05/GN-004 复核**）在源 §4.5 无覆盖点；GB-B1 必须「扩展映射」或登记 `isolated_paths.json` 豁免（经 R-05/GN-004），**不得留未映射**；
- RT f38 45 案可作**历史基线**，GB live 未重跑前不计 PASS；8 UNDECIDABLE 可在 GB 装置下回审。

---

## 十二、重开条件

| 触发 | 动作 |
|---|---|
| f24 冻结值 / 映射表变更 | 重评 GB-M 与 GB-F |
| f39/f28/f34/f37/f38/URSL 证据变化 | 重评 GB-B/GB-RT 输入 |
| 共享核/桥/端口谱变化 | 重评 GB-LIVE 调度 |
| `AGENTS §4.10/§4.13/§4.15/§4.16` 修订 | 重评三通道判据 |
| 人类活测反馈 / 新功能追加 | append 新 WP，不覆写冻结 |
| 单案 >5min 不可分片 | 重评分片或申请授权 |

---

## 十三、意图与拓扑修订（v6，2026-11-07 人类裁决回灌）

> **效力**：本节为**追加**，不删除历史。**与 §五「live 宽度 = 1」、§6.2「共享 dev 窗口 / 单窗口串行」、§七「GB-LIVE 单组 lead」冲突处以本节为准**；旧文保留为历史/默认态。冻结值（静态 MIS = 4、GB-WALL 闸门、证据 10+3 件、残余 18 项）不变。**不宣称闭合；不启动 GB2。**

### 13.1 拓扑变更点

| 项 | 旧（v5 及以前） | 新（v6） |
|---|---|---|
| live 窗口 | 单窗口串行（A2 → B2 → RT2） | **多 offset 多窗口并行**（45/46/47…），每窗口只跑自己的分支/分片 |
| GB-LIVE | 一个全局组 lead 持单窗口 | **每窗口一个子代理 lead**（组级语义层仍成立），窗口间并行 |
| 静态宽度 | 结构上限 4（MIS） | 结构上限仍 4；**实际 4–6 叶并行**，动态按资源调整（不写死并行数） |
| live 宽度 | 1 | **动态**（按窗口数 / 资源；不写死） |
| 共享核/桥 | 只读 attach | 不变（只读；不重启、不替换） |
| 同文件写面 | 令牌 / 串行 | 不变（同文件写面仍令牌；不同写面 / 不同 offset 可并行） |
| cadence | 批次边界触发 | **连续滚动**：改动即跑受影响子集；每波完整分片；V-GB-1 才冻结 |
| 软闸门 | 「等全部完成才允许下一步」 | **删除**；只保留硬闸门（F40 / 单案 ≤120s / 整轮 ≤5min / 资源 floor / GN-004 / 人类 `[V]`） |

### 13.2 多窗口调度

- 每窗口独立 offset（45/46/47…），CDP 只连本窗口；探针参数化 offset，**禁止固定 session id / 9337/9338/45 硬编码**。
- 每窗口独立跑 `preflight`（实例归属 / 端口三源 / agent API / eureka 状态 / 路由 / provider / 输入口 / 资源），不过门不注入；窗口内动作-读回 10s 无变化 = `step_timeout` 早停。
- **共享核 4096 / 桥 8770 只读 attach**；容量饱和时先降并发（减窗口 / 缩分片），**不删语义层、不重启共享面**。
- **同文件 / 同锚点写面必须令牌或串行**；不同文件 / 不同 offset 可并行。

### 13.3 车道（并行，不是阶段）

- **车道 A（基线连续滚动）**：窗口 45+46 分片；全 A 静态/live + B/RT 分片；每波刷新 R-GB；失败标记，不阻塞其他车道。
- **车道 B（A/B/C/D 修复）**：静态 4–6 叶并行（R7/R8、R9 分类、L1-e-1 triage、资源优化、F40/S5 覆盖、多窗口基建）。
- **车道 C（S5 支线缺口）**：静态 + 各支线自有 live 窗口（47/48…）；不抢 45。
- **收口**：V-GB-1 冻结 + GN-004 T3 + V-GB-2/3 + G2；**不是每批都收口**。

### 13.4 D 类资源

- 先委派资源优化；2G 永久特批须**物理硬阻断三次确认 + 文档证据 + GN-004 同意**；**未获同意前 1536 上限**，不得自行升高；`BLOCKED(resource)` 不得改写成 PASS。

### 13.5 与既有 WP 的关系

- GB-M1 / GB-A1 / GB-B1 / GB-RT1 不因本节改变写面与判据；GB-A2 / GB-B2 / GB-RT2 由「单窗口串行」改为「**多窗口分片并行**」；GB-WALL 仍逐案 run 级 `summary.json` + case 级 9 件 + `selfcheck/red_first/defects`；GB-RUN 增补多窗口调用模板。
- **不宣称闭合；不启动 GB2。**
