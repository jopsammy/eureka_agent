# f24-golden-baseline · 意图与拓扑对齐台账（intent_alignment.md）

> **锚位**：v6 意图/拓扑修订的**跨文档对照台账**（2026-11-07 人类裁决回灌）。
> **性质**：**静态登记 / append-only**。不重写 f24 冻结表（153 / 136 / 28 = 15+13 / 21-61-71 保持原值），不改历史段落，不宣称基线闭合、不宣称任何产品 PASS、不启动 GB2。
> **写面**：本文件；四锚修订见 `spec.md §十一`、`topology.md §十三`、`tasks.md §八`、`checklist.md §十`、`note.md 2026-11-07 v6`。
> **依据**：`.trae/documents/20261107_模块0_f24A1残余与GB2闸门裁决.md` 追加段（人类裁决结果 + 修订后的全局拓扑）；`ledger/coverage_matrix.md`；`ledger/f40_inclusion.md`；`ledger/coverage_brief.md`；`s5-finalization/spec.md`。

---

## 一、人类裁决 → 锚点落点（逐条）

| # | 裁决 | 执行口径 | 落点 |
|---:|---|---|---|
| 1 | **A 类预授权** | R7/R8、L0-a/L2-c-1、L1-a-1、测试卫生、F40 纳入 → 跨支线就地修/纳入，无需额外请示；修完重跑留证据 | `spec.md §11.6`；`tasks.md §8.1`；`checklist.md §10.1` |
| 2 | **B 类 R9 逐条二分** | `intentional-red` 保留 known-red（owner + 失效条件，不计产品红）；`stale-red` 修测试/合同并重跑；不整组修绿 | `spec.md §11.6`；`tasks.md §8.1`；`checklist.md §10.1` |
| 3 | **C 类 L1-e-1 先 triage** | 查 fixture target 运行态 + 受理快照；target 空闲 ⇒ 修测试；target 运行 ⇒ 修产品；未决不得直接 known-red | `spec.md §11.6`；`tasks.md §8.1`；`checklist.md §10.1` |
| 4 | **D 类资源** | 先优化；物理硬阻断三次确认 + 文档证据 + **GN-004 同意**后才 2G；未获同意前 **1536 上限**；`BLOCKED(resource)` 不得改写 PASS | `spec.md §11.5`；`topology.md §13.4`；`tasks.md §8.1`；`checklist.md §10.2` |
| 5 | **覆盖范围：全部 S5 + F40** | 覆盖矩阵 22/22；F40 = 基线组件；f25/f26 疯狂/指挥模式在飞项每波回查；未纳入则补 | `spec.md §11.2`；`topology.md §13`；`tasks.md §8.1`；`checklist.md §10.3` |
| 6 | **cadence：否决保守节奏** | 连续基线滚动；改动即跑受影响 A/B/RT 子集；每波独立窗口跑完整分片；**V-GB-1 才冻结**；删除/降级「每批增量 / GB3 才完整 / 单窗口串行」 | `spec.md §11.3`；`topology.md §13.1/§13.3`；`tasks.md §8.1`；`checklist.md §10.3` |
| 7 | **拓扑：多窗口并行** | 多 offset（45/46/47…）多窗口；共享核/桥只读；同文件写面令牌；静态 4–6 叶并行；live 分片并行；资源动态宽度，不写死并行数 | `spec.md §11.4`；`topology.md §13.1/§13.2/§13.3`；`tasks.md §8.1`；`checklist.md §10.3` |
| 8 | **人类活测回灌** | 新问题 append 到 delta/residual，不重写冻结值；优先补 A/B/RT 用例 | `spec.md §11.7`；`tasks.md §8.1`；`checklist.md §10.4` |

---

## 二、定位与覆盖（v6 关键变更）

### 2.1 定位

- **f24-golden-baseline = 前 S5 基线的尾部重建**，不是「S5 启动时已存在」的基线，不是 f24 原地改写。
- **继承**：S1–S4.5 的 f24 主表（153 / 136 / 65 / 28=15+13 / A 66/66 / R-00/R-00b）作为只读原料；须区分「已验证 / 未验证」，**禁止把 28/136 写成 136/136**。
- **追加**：全部 S5 + F40 进入覆盖矩阵，缺口补 M1 条目；不改 f24 冻结值。

### 2.2 覆盖计数（静态引用，不重算）

| 项 | 值 | 来源 |
|---|---:|---|
| 覆盖矩阵行数 | **22** | `coverage_matrix.md §一` |
| 纳入基线范围 | **22 / 22** | 同上 |
| 未纳入支线 | **0** | `coverage_brief.md §2.1` |
| 部分纳入（本体纳入、证据不完整） | **13** | `coverage_brief.md §2.2` |
| F40 纳入条目 | **11** | `f40_inclusion.md §一` |

> F40 不计入 A/B/RT 产品 PASS；适配器不生产 oracle。

---

## 三、cadence 对照（旧 → 新）

| 项 | 旧（v5 及以前） | 新（v6，人类裁决） |
|---|---|---|
| 触发 | 批次边界 / GB3 | **每次改动**（受影响子集） |
| 每波 | 增量 | **完整 A/B/RT 分片**（独立窗口） |
| 冻结 | 批次收口 | **仅 V-GB-1**（完整 + 零劣化/归因 + GN-004 T3） |
| 软闸门 | 等全部完成 | **删除**；只留硬闸门（F40 / ≤120s / ≤5min / 资源 floor / GN-004 / `[V]`） |
| live | 单窗口串行 | **多 offset 多窗口并行** |

> 「每批增量、GB3 才完整、单窗口串行」旧文保留为历史，不再作为调度约束。

---

## 四、拓扑对照（旧 → 新）

| 项 | 旧 | 新 |
|---|---|---|
| live 窗口 | 单窗口（A2→B2→RT2 串行） | 多窗口（45/46/47…），每窗口自有分支/分片 |
| GB-LIVE lead | 一个全局组 lead | **每窗口一个子代理 lead**（组级语义层仍成立） |
| 静态宽度 | 4（MIS 结构上限） | 结构上限仍 4；实际 **4–6 叶并行**（动态） |
| live 宽度 | 1 | **动态**（按窗口数/资源，不写死） |
| 共享核/桥 | 只读 attach | 不变（只读；不重启、不替换） |
| 同文件写面 | 令牌/串行 | 不变（同文件写面仍令牌；不同写面/offset 可并行） |
| 探针 | 存在硬编码 offset/session | **参数化 offset**；禁止硬编码 9337/9338/45 固定 session id |

---

## 五、Wave 1 委派台账（actual id 回填）

| 叶 | actual task_id | 状态 / 结果简记 | 产物 / 证据 |
|---|---|---|---|
| A 类修复叶 | `ses_e4cb82411ffeUCgVQZOmGT39mv` | 已完成（R7/R8/L0-a/L2-c-1/L1-a-1 经 F40 PASS；f24 `L0-a/L0-b` 误覆盖按 D-T2/D-T3 登记；A1 未闭合） | `ledger/a_fix_brief.md`；`test_reports/f24gb/channelA/static/a_fix/**` |
| B 类分类叶 | `ses_e4cb818f4ffeMwpch0VZvKzu9Q` | 已完成（4 stale 修绿 / 2 intentional known-red 保留；R9 残余未闭合） | `ledger/r9_classification.md`；`.../static/r9/**` |
| C 类 triage 叶 | `ses_e4cb80c51ffezky365h7MB2NbJ` | 已完成（6 例 D-T5；0 产品缺陷；最小修测试；A1 未闭合） | `ledger/l1e1_triage.md`；`.../static/l1e1/**` |
| D 类资源优化叶 | `ses_e4cb7fdc7ffeLlAEDdGoU6tZ5L` | 已完成（L1-g R4/R5 经优化 PASS；typecheck web 冷构建 `BLOCKED`；未申请 2G） | `ledger/resource_opt_brief.md`；`.../static/resource_opt/**` |
| 覆盖/意图叶 | `ses_e4cb7f04effe0o2pBEBZv5hy3B` | 已完成（矩阵 22/22 纳入；F40 纳入；f25/f26 在飞项登记；不宣称闭合） | `ledger/coverage_matrix.md` / `f40_inclusion.md` / `coverage_brief.md` |
| 多窗口基建叶 | **缺失（原因：主线程未提供）** | 未回填 / 未核验 | 待产（offset 参数化模板） |

> id 均从 `task` 工具结果逐字抄录；状态简记不替代独立核验。

---

## 六、未闭合 / 残余（不宣称闭合）

| # | 项 | 状态 | 处置入口 |
|---:|---|---|---|
| 1 | A1 未闭合（L1-g 2 文件、typecheck web 冷构建、D-T5 残余） | 未闭合 | D 类优化结果 + V-GB-2 |
| 2 | B1 `mapping_verified=false`；108 点 / 58 路径未执行 | 未闭合 | GB-B2 + R-05/GN-004 |
| 3 | RT1 98 案 `NOT_RUN` | 未闭合 | GB-RT2 |
| 4 | f25/f26 疯狂/指挥模式在飞项 | 未闭合（每波回查） | `coverage_matrix §三` |
| 5 | 多窗口基建叶 id 缺失 | 当前不可判定（未回填） | 主线程补 id |
| 6 | 2G 特批 | 未申请 | 物理硬阻断 + 文档证据 + GN-004 |
| 7 | V-GB-1/2/3、G2、GB2 启动 | 未开始 | 后续波次；本批不启动 |
| 8 | `coverage_matrix.md` 尚未落「继承来源 + 已验证 / 未验证」两列 | 未闭合（本批写面不含该文件） | Coverage owner 追加（append-only，不改 22 行结论） |

---

## 七、复算 / 只读断言

```powershell
# f24 主表哈希（只读；变化即 BLOCKED）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 覆盖矩阵行数（静态）
(Select-String -LiteralPath ".trae/specs/f24-golden-baseline/ledger/coverage_matrix.md" -Pattern '^\| \d+ \|').Count

# 本台账裁决条数（静态）
(Select-String -LiteralPath ".trae/specs/f24-golden-baseline/ledger/intent_alignment.md" -Pattern '^\| \d+ \|').Count
```

> **不宣称**：本台账不构成闭合证据；所有「已完成」均为叶级状态简记，产品绿/红仍以六值证据与 V-GB-2 逐条裁决为准。
