# S-A4 · GB-M2 delta 对账叶 · brief（s_a4_brief.md）

> **角色**：S-A4（GB-M2 delta 对账叶）。**只做静态对账**：不跑 live、不起 dev、不注入、不改产品码。
> **日期**：2026-11-07（+08:00）｜**状态**：**M2 定稿草稿完成、未闭合**；**不宣称 M2 / GB1 / 黄金基线 / 任何支线 / 任何产品 PASS 闭合**；**不启动 GB2/GB3**。
> **写面（已守）**：`test_reports/f24gb/m2/**` + 本文件 + `ledger/semantic_map.delta.md`（仅 append §十三）。**未写** `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md` / 四锚 / f24 旧目录。
> **唯一入口**：静态复算经 `test_reports/_harness/test_entry_adapter.py`（F40）；未直跑测试作闭合证据。
> **规划三问**：Q1=否｜Q2=否｜Q3=否｜定档=L0（单闭合静态对账 + 只追加证据；不改不可逆面）。

---

## 〇、四锚已读 + 输入

- **四锚已读（原文，2026-11-07）**：`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist}.md`。
- **同读**：`ledger/{m1_brief,m1_supplement_brief,coverage_matrix,coverage_brief,a1_final_brief,b2_brief,rt2_brief,s_a2_brief,s_a3_brief,f40_inclusion}.md`；`test_reports/f24gb/channelB/live/ledger/l1_b2_triage_brief.md`；`m1/{counts.json,supplement/counts.json}`；`channelB/registry/mapping_recheck_20261107.json`；`ledger/semantic_map.delta.md`；`s5-finalization/ledger/branch_gap_audit.md`；`AGENTS §4.13 v46 + F40`。

---

## 一、交付物

| # | 产物 | 路径 |
|---|---|---|
| 1 | M2 delta 定稿草稿 | `test_reports/f24gb/m2/s_a4_m2_delta.md` |
| 2 | 静态对账器 | `test_reports/f24gb/m2/audit_m2_delta.py` |
| 3 | 计数/哈希断言 | `test_reports/f24gb/m2/counts_m2.json` |
| 4 | F40 适配器证据 | `test_reports/f24gb/m2/evidence/s_a4_m2_static/**`（run 级 `summary.json` + case 级 9 件） |
| 5 | 本 brief | `.trae/specs/f24-golden-baseline/ledger/s_a4_brief.md` |
| 6 | 增量账本追加 | `ledger/semantic_map.delta.md §十三`（append-only，不覆写 §一~§十二） |

---

## 二、核心结论

| 项 | 值 |
|---|---|
| M1 基线 / 补充 / 在飞 / 合计 | 37 / 43 / 7 / **87** |
| 「M1 50 条」= 补充 43 + 在飞 7 | **50** |
| 新增候选映射 | **18**（15 映射漏 + 3 真实孤立；pending R-05/GN-004） |
| 新增对账记录 | **1**（`M2-RECON-01`） |
| 删除 | **0**（append-only） |
| 变更（证据面） | **8 域 / 25 条**；状态值翻转 **0**；提议翻转 **1**（`S5-F38-03`，待裁） |
| 未覆盖 | **7 域 / 28 条**（未启动/本轮无 fresh evidence） |
| 无新增（引用既有闭合） | **5 域 / 11 条** |
| 22/22 矩阵 | 纳入 22 / 未纳入 0；部分纳入 **13**；F40 独立 **8** |
| f24 主表 SHA-256 | `5D26E63D…C4B0A`（匹配；变化即 BLOCKED） |

### 2.1 最新六值（引用，不合并口径）

- **A1 final**：34 片/腿 = **32 PASS / 2 FAIL（intentional）/ 0 BLOCKED / 0 UNDECIDABLE / 0 STALL / 0 TIMEOUT**；typecheck web 冷构建 `BLOCKED`（附加残余）、暖 `PASS`。
- **B2 最新（L-1b）**：path 65 = **9P / 2F / 5U / 15T / 23B / 11—**；point 136 = **26P / 5F / 16U / 78B / 11—**。
- **RT2 最新（第三窗口）**：98/98 有记录 = **47 PASS / 0 FAIL / 0 BLOCKED / 51 UNDECIDABLE / 0 STALL / 0 TIMEOUT**。
- **B1 recheck**：136↔65 diff 全 0；65 = 47 引用 + 18 孤立；`mapping_verified=false`；18 分类 15 映射漏 / 3 真实孤立。
- **F40**：8 条均 `已实现`；全通道经适配器；**全局闭合待人类签收**。

### 2.2 13「部分纳入」最新状态（摘要）

执行面未满 10：f24-dual-channel、f24-golden-baseline、f28、f29、f34、f36、f37、f38、f39、URSL；
行为级 live 未闭 3：f25、f26、f27。
详见 `test_reports/f24gb/m2/s_a4_m2_delta.md §三`。

---

## 三、待 V-GB-2（18 组，逐条；不得整组打包）

| 组 | 六值 | owner |
|---|---|---|
| VGB2-A1-01..06（intentional-red 2 / typecheck web 冷 BLOCKED / L1-g 口径 / 复用门时效 / D-T2 / D-T3-D-T4） | FAIL(known) / BLOCKED(冷) / 残余 | 模块4/模块0、module12/f27、GB-A lead |
| VGB2-B2-01..07（2 FAIL 非产品 / 15 TIMEOUT / 5 UNDECIDABLE / 23 BLOCKED / B01-G02+G08 / A2 未执行） | FAIL / TIMEOUT / UNDECIDABLE / BLOCKED / — | GB-B lead、GB-A lead |
| VGB2-RT-01（51 UNDECIDABLE = RT-S5 14 + RT-F13 29 + RT-F38 8） | UNDECIDABLE | GB-RT lead + 各 owner |
| VGB2-B1-01..02（`mapping_verified=false` + 18 孤立裁决） | 未验证 / pending | GB-B + R-05/GN-004 |
| VGB2-F40-01（全局闭合/脚本迁移/wall 汇总） | 未闭合 | f40 / 主线程 |
| VGB2-GLOBAL-01（A1/A2/B2/RT2 + M2/F1/F2/V-GB-1/2/3/G2） | 未闭合 | GB leads / 主线程 |

> 阻塞口径：均不阻塞本叶（M2 静态对账）；**VGB2-B2-07（A2 live）** 与 **VGB2-GLOBAL-01** 阻塞 GB3 收口；`FAIL/BLOCKED/UNDECIDABLE` 不得写成 PASS。

---

## 四、时间墙 / 资源 / 证据（F40）

- 适配器 run：`run_id=20261107T025759Z_34988`，`PASS=1`，`exit_code=0`，**wall_actual=0.552s**（case/whole 120s，未超墙）。
- 计数断言 `counts_m2.json`：11/11 checks true，`issues=[]`；f24 哈希匹配；M1 = 37+43+7 = 87；`M1 50` = 43+7；无重复 id；§十三 存在。
- 证据 10 件：run 级 `summary.json` + case 级 9 件（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）；`orphans=[]`。
- 资源：起跑 avail ≈ 11.7GB（≥6144）；静态脚本，无 dev / 无浏览器 / 无注入；未跑 >5min 操作。
- 纪律：单步 30s / case 120s / whole 120s / stall 30s；`finally` 按适配器记录 PID 树清理；未触碰共享核/桥/他路实例。

---

## 五、三段交接

- **(1) 工程过程**：读四锚原文 + M1 双层（37/43/7）+ B1 recheck + A1 final + B2 L-1b + RT2 第三窗口 + F40 纳入 + coverage/branch gap → 逐域对账（基 6 + 补 14）→ 22/22 与 13 部分纳入最新状态 → F40 8 条 → M2 差异表/owner/证据/V-GB-2 → 写 `audit_m2_delta.py` → 经 F40 适配器执行 PASS → 写 M2 草稿 + 本 brief + append `semantic_map.delta.md §十三`。
- **(2) 交接状态**：**M2 定稿草稿完成、未闭合**。新增 19 / 删除 0 / 变更 8 域 25 条 / 提议翻转 1 / 未覆盖 7 域 28 条；**不宣称 M2 / GB1 / 基线 / 任何支线 / 产品 PASS 闭合**；**不启动 GB2/GB3**。
- **(3) 最终结果**：`test_reports/f24gb/m2/{s_a4_m2_delta.md, audit_m2_delta.py, counts_m2.json, evidence/s_a4_m2_static/**}`；`ledger/semantic_map.delta.md §十三`；本 brief。待 GB-M lead / GN-004 复核后决定 M2 定稿，并交人类 V-GB-2 **逐条**裁决。

---

## 六、声明（不宣称）

- **不宣称**：M2 闭合、GB1 闭合、C-GB-5 支线级闭合、黄金基线闭合、任何支线闭合、任何产品 PASS、A1/A2/B2/RT2 任一通道闭合、F40 全局闭合。
- **不替人类裁决**：V-GB-1 / V-GB-2（逐条）/ V-GB-3 / GN-004 T3。
- **不越权**：未改 current-note / public / 产品码 / rules / 根 AGENTS；f24 冻结值与 M1 既有条目未覆写。
- **测试缺陷不转写**：D-T1~D-T5 按原归因保留，不写成产品红/绿。
