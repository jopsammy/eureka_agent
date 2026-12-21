# URSL U2–U12 静态/live 分拆报告（2026-11-10）

> **本叶定位**：S5 残余机器面 lane 的静态证据与脚本清点叶。**只做静态核对，不跑 live**；不写四锚/ledger/current-note/public/.anchors/rules/产品码；不启 dev、不连 CDP、不碰共享核 4096 / 桥 8770 / 23333、不杀进程。
> **四锚已读**: `spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\ursl-undo-semantics\`，2026-11-10）+ `note.md`（同目录，2026-11-10）。原文行数 987 / 738 / 574 / 697 / 907。
> **口径**：未执行写 `—`；不写 PASS 代替闭合；不把静态/单测写成 live；不宣称 URSL 整体闭合。闭合判定一律引用 `checklist.md`，本叶不自行升级。
> **全局三值**：**未闭合**。

---

## 一、U1–U12 状态矩阵（摘要）

完整字段见 `u1_u12_matrix.json`。

| U | 判据（短） | 承载 WP | 静态实现状态 | 证据 | 闭合（引用 checklist） | Live | 人类 |
|---|---|---|---|---|---|---|---|
| U1 | 四锚/术语单点/F1–F9 | P0.1–P0.6 | 五档在盘；GN-004 T1 R17 警示放行；note S-D2b/W4 记 V-URSL-1 已批准 | 本目录五档；note §5.1/§5.2/S-D2b/W4 | **当前不可判定**（checklist §6.1 仍待呈递 vs note append 已批准） | 否 | 是 |
| U2 | 契约冻结/DTO/版本/双列 | P0.1, P1b-1, P4.1, P4.3 | 10 schema + public 10 schema + validator 25/45 + contract_roundtrip | contract/、public/schema/undo/、p4_1、f38 p1 | **未闭合**（checklist §11.3/§14.3；F38 `_contract` 缺 1.1.0） | 否 | 是 |
| U3 | 意图分类/τ/tie-break | P0.1, P2a-1, P2c-1 | compiler τ/W/R/D(R)；12 能力映射；UI 四 scope | p2a_compiler、p2c_ui、f38 p1 | **未闭合**（§12.3；真实 DAG 未独立取证） | 是 | 否 |
| U4 | 覆盖承诺分层 | P0.1, P1a-4, P2a-1, P2c-1 | OOS 不降级红先证；residue ledger；UI OOS 区块 | p2a、f38 p1、p2c | **未闭合**（H-1 口径冲突） | 是 | 是 |
| U5 | 双腿/单收据 | P2b-1 | 双腿 DTO/receipt；session_leg 未接真实 F28 → 诚实 partial | p2b SUMMARY/tests | **未闭合**（§十九） | 是 | 否 |
| U6 | 补偿/守卫/verify/幂等/capability | P1a-1, P1a-2, P1b-1, P1b-2, P2c-2 | F38 P1；W4 state.py ReceiptIndex；bridge 失败隔离；P2c-2 未开工 | f38 p1、w4 | **未闭合**（§13.3；P2c-2 未开工） | 是 | 否 |
| U7 | 残留/OOS 单列 | P1a-4, P2a-2, P2c-1, P5.1 | residue 双列；P2a-2/P5.1 未开工 | p2a、f38 p1、p2c | **未闭合** | 是 | 是 |
| U8 | 认知投影/supersede | P2b-3, P2b-4, P2c-1, P4.2, P5.1 | compact superseded；fork abandoned；P4.2 实际落位但与锚点冲突；P5.1 未开工 | p2b、p2c、public CHANGELOG | **未闭合** | 是 | 是 |
| U9 | append-only/DAG/分支 | P1a-3, P1b-2 | F38 DAG parents/supersedes/branch_id；fc30 覆盖 | f38 p1 | **未闭合**（§十一） | 是 | 否 |
| U10 | 事务式完成语义 | P1a-2, P1a-3, P1b-2, P2b-1 | receipt verdict 单点；T2-R3/R5 假 complete 修复；G4 skipped 降级 | t2r4/t2r5、f38 p1、p2b | **未闭合**（§十六/§十七/§十八） | 是 | 否 |
| U11 | 保留/GC/redo/compact/fork/terminal | P1a-5, P1b-2, P2a-1, P2b-2/3/4, P2c-2, P5.1 | P2b 语义全实现；retention 只分级不删除；P2c-2/P5.1 未开工 | p2b、f38 p1、p2a | **未闭合**（G-U-04） | 是 | 是 |
| U12 | 边界不混同/DR 分列/public | P3.2, P4.1, P4.2, P4.3 | DR 4 场景 53 检查；schema 拒 mode=restore/kind=disaster；public 已落位；transport 在 P2b | p3_2、p4_1、public、p2b | **未闭合**（P4.2/P4.3 台账冲突） | 是 | 是 |

**分布**：已闭合 **0**；未闭合 **11（U2–U12）**；当前不可判定 **1（U1）**。
> 依据：`checklist.md` 未把任何 U 标为已闭合；U1 的 V-URSL-1 仅在 note append 记已批准，checklist §6.1 与四锚标题仍待呈递/待裁，故按「当前不可判定」处理，不升级。

---

## 二、P1–P5 / P2a / P2b / P2c / P3.2 / P4 静态完成面与缺口

完整字段见 `wp_gap.json`。

### 2.1 P1（F38 底座加固，P1a-1..5 + P1b-1/2）

- **静态完成面**：G1 持久化、G2 protected 注入、G4 skipped 降级、G5 OID 归一、G7 DAG、G8 residue、G9 control、G10 keep-set、URSL-FC30（P1 范围）均实现执行态。`test_reports/f38/ursl_p1_20261104/SUMMARY.md`：F38 `231 passed / 113 subtests`（57.86s）；`red_first.json` 六案 RED=AssertionError + GREEN；`fresh_process.json` / `contract_roundtrip.json` / `ursl_fc30.json` / `selfcheck.json` 在盘。
- **缺口**：① 全部 G1–G10 未过 GN-004 T2；② F38 `_contract.md` 实测 `cui.control/1.1.0` 0 命中、`cui.undo/1.0.0` 0 命中（`cui/constants.py` 已有常量）→ G-U-01/W4-O1；③ `p1a-*/p1b-*` 独立证据目录不存在，证据集中于 `f38/ursl_p1_20261104`；④ retention 只分级不删除（G-U-04）。

### 2.2 P2a

- **静态完成面**：P2a-1 编译器内核 + 12 能力映射执行态完成。**GREEN 98 passed / 12 skipped；收集 110；RED 12 failed（按设计）**；模块3 回归 477 passed / 16 skipped；6 个测试文件；`contract_compat.json` 6 类 DTO 对 P4.1 schema 全通过。
- **缺口**：P2a-2 收据信息设计**未开工**（`test_reports/ursl/p2a-2/` 不存在）；真实 F38 DAG 集成、F38 capability_id、执行期 verify/守卫、cognitive refs 自动推导均未完成；transport 实际落在 P2b，P4.3 无独立证据包。

### 2.3 P2b

- **静态完成面**：redo/compact/fork/terminal/revert 双腿 + 混合传输执行态完成。**定向 52 passed；模块3 561/16；F38 URSL 78；F38 全量 286/113；RED 9/9 + GREEN 9/9；自检 PASS；validator 25/45；import boundary 0/0/0/0**。3 个独立复核叶：V1 5 轮、V2 2 轮、V3 2 轮（attack 41/41、49/49、20/20）。
- **缺口**：session 腿默认未接真实 F28（`session_leg_unwired` → 诚实 partial）；传输未接 UI/真实宿主；统一 receipt store 未做；F5/F8 ACCEPT-RISK；Recovery session_ops 空集。

### 2.4 P2c

- **静态完成面**：P2c-1 UI 入口 + 收据面板执行态完成。**browser 12 passed；RED 6 failed / GREEN 12 passed；自检 PASS**；菜单 action/turn/checkpoint/selection（默认 turn）+ preempt、redo、recovery；OUT_OF_SCOPE 独立区块；`toUrslReceiptView` 只投影。
- **缺口**：桥缺 `POST /api/session/:sid/undo|recovery`（G-P2C-1 / W4-O3；静态实测 module0 bridge 的 `/undo`、`/recovery` 命中均为 **0**）；live `BLOCKED(no_bridge_route)`；receipt_id 不跨实例/reload（P2C-O4）；**P2c-2 跨层幂等未开工**（无目录）。

### 2.5 P3.2（DR 面，不计 U1–U12）

- **静态完成面**：4 场景（坏模型/崩溃掉电/torn tail 非 head/分支分叉+quarantine）**4/4 PASS、53/53 checks**；总墙钟 ~5.4s；**RED 10/10 + GREEN 10/10**；器械自检 **16/16 OBSERVED**；DR-F1/F2 最小修复 + pre-fix RED；人类 2026-11-05 A 追认写权。
- **缺口**：FC27 RTO/SA 仍 `[未实测]`（`rto_ms=null` / `sa=null`，cold RTO/550k 未测）；restore 不 publish 恢复 marker（P32-O4 待裁）；DR 只到库层，未接产品 UI/桥；多写者/跨实例未测；**DR 不得写成 undo 验收**。

### 2.6 P4（含契约模板与 public 交叉核对）

- **P4.1 静态完成面**：**10 schema 模板**在 `contract/`；fixtures **实测 70（valid 25 / invalid 45）**；validator **meta 0 errors / positive 25/25 / negative 45/45 / red harness counterfactual 45 + harness self-check PASS / overall PASS**；DTO↔schema 对齐 PASS。注意：SUMMARY 中 36/65/66 为历史快照，当前基线以 `p2b_20261105/validate_result.json` 的 25/45 为准。
- **P4.2 只读交叉核对（重点）**：`public/schema/undo/` **存在，11 文件 = 10 schema + CHANGELOG**。CHANGELOG 自述「2026-11-05 URSL 撤销语义契约族首发（MINOR，经 s0601，人类 2026-11-05 显式批准全部 10 个落位；执行=Geass）」；`.trae/documents/20261105_模块0_S5收尾待裁事项.md` 亦记 V-URSL-2/V-URSL-3 已裁 A/C。
  - **但四锚台账仍写 P4.2=未开始、public 暴露=未触发、V-URSL-2 未批准**；且无 `test_reports/ursl/p4.2/` 独立证据包。→ 本叶只登记「存在性与 CHANGELOG 自述」，**不宣称 P4.2 完成**，状态=当前不可判定。
  - 已知漂移：`public/schema/undo/recovery_receipt.schema.json` 的 `sa` description 仍写「当前执行器取 0.0/1.0」，与 null/未实测行为不一致，需 s0601 PATCH（W4-O2）。
- **P4.3**：`transport.py` 已在 P2b 实现（V-URSL-3 = C 混合），但 `tasks.md` 记 P4.3=未开始、无 `test_reports/ursl/p4.3/` 证据目录 → 定案与证据包未归一。

### 2.7 P5

- **P5.1 / P5.2 / P5.3 全部未开工**（`test_reports/ursl/` 下均无对应目录）。P5.1 全局历史/收据/重做/OOS 披露、P5.2 六场景人类活测、P5.3 终验 + V-URSL-4 均未开始。

---

## 三、三清单

完整结构化版本见 `wp_gap.json` 的 `static_doable` / `needs_live` / `needs_human`。

### 3.1 static-doable（静态可复算，已登记路径）

| 脚本 | 路径 | 说明 | 执行口径 |
|---|---|---|---|
| 契约校验器 | `.trae/specs/ursl-undo-semantics/contract/validate_contracts.py` | 10 schema meta + 25 正/45 负 + 红先证 harness | 经 F40 adapter；case/whole ≤120s |
| W4 静态检查 | `test_reports/ursl/w4_20261108/w4_static_checks.py` | 状态机/append-only 幂等/桥路由/失败隔离 | 经 F40 adapter；已有 GREEN 8/8、RED 6/6、回归 141/8 |
| GN-004 台账校验 | `test_reports/ursl/gn004_fix_20261105/verify_edits.py` | 29 项锚点/证据台账静态校验 | 经 F40 adapter |
| P4.1 DTO 对齐 | `test_reports/ursl/p4_1_contracts_20261104/alignment_check.py` | 4 DTO + 3 retention tier + 顶层 priority 拒绝 | 经 F40 adapter |
| P3.2 证据自检 | `test_reports/ursl/p3_2_dr_20261105/self_check.py` | 读 drill 产物的 16 项观测发生性 | 经 F40 adapter；不重跑场景 |
| **本叶静态清点** | `test_reports/ursl/static_split_20261110/static_inventory.py` | 四锚/契约/public/证据目录/F38 登记/桥路由静态清点（只读，不含产品/测试执行） | 已跑：adapter PASS，wall **0.544s**；内层 0.017s |

> 说明：本叶未直接运行 `validate_contracts.py` 等测试代码（除自研只读清点脚本外）；全部正式执行必须经 `test_reports/_harness/test_entry_adapter.py`。

### 3.2 needs-live（资源窗 + 窗口类型 + 前置）

通用资源窗：单 offset 实例；free ≥6144MB（目标 8192MB）；本实例 RSS <1GB；不重启共享核/桥；MDLT 前置门（实例归属 / 端口三源 / agent API 200 / madokaEnabled=true / `#/agents` / provider-model-key / textarea / 资源）；case ≤120s、whole ≤300s、stall 30s、10s 动作读回早停。

| # | Live 项 | 窗口类型 | 前置 | 当前 |
|---|---|---|---|---|
| L1 | 真机 undo 行为链 | 真机 undo（action/turn/checkpoint/selection）+ preempt | W4-O3 桥端点 + W4-O4 session 执行器 + P2c-2 | `BLOCKED(no_bridge_route)` |
| L2 | 真机双腿 revert | 会话腿 + artifact 腿单 receipt | W4-O4 + 桥 + 真实会话消息 | 无 live |
| L3 | 外部副作用 OUT_OF_SCOPE | B-6 外部发送 + UI OOS 项数 | 桥 + 可模拟外部发送动作 | 无 live |
| L4 | 认知 supersede / 锚点确认 | B-2 + pending→confirmed | 真实 decision/anchor refs + 人类确认 | 无 live |
| L5 | redo/compact/fork/terminal | B-4/B-5 + 边界 | 桥 + 旧分支/原文/tombstone 样本 | 无 live |
| L6 | GC 后 redo | 真实 retention 删除 | retention 真实删除行为（当前只分级） | G-U-04 缺样本 |
| L7 | 跨会话/共享面 capability | capability + 审批 | H-5 细则 + capability 签发/消耗 | 未取证 |
| L8 | B-7 产品 UI 崩溃恢复 | 受控杀实例 + 产品 UI | P3.2 库层已 PASS；产品 UI/桥未接 | 库层 PASS，UI 未接 |

### 3.3 needs-human

| # | 项 | 内容 | owner |
|---|---|---|---|
| 1 | V-URSL-1 | note 已批准 vs checklist 待呈递，状态归一 | 人类 + 主线程 |
| 2 | V-URSL-2 / P4.2 | public 落位口径归一 + `sa` description s0601 PATCH | 人类 + Geass |
| 3 | H-1 | OUT_OF_SCOPE 首版边界归一 | 人类 |
| 4 | H-3 | UI 延迟目标（动作<1s / 检查点<5s）未实测 | 人类 |
| 5 | H-4 | 压缩后上下文丢失归类（OBS/COST） | 人类 |
| 6 | H-5 | 跨会话/共享面审批细则 | 人类 |
| 7 | H-6 | 撤销是否自动写锚点（默认不自动） | 人类 |
| 8 | V-URSL-4 | 一等撤销体验终验（P5.3） | 人类 |
| 9 | G2 closeout | current-note 七字段 + 闭合登记 | 主线程 |
| 10 | GN-004 终审 | 不得由本叶代审 | GN-004 + 主线程 |

---

## 四、只读交叉核对：public/schema/undo

- **存在**：`D:\eureka_agent\public\schema\undo\`，11 文件（10 schema + `CHANGELOG.md`）。
- **CHANGELOG**：记 2026-11-05 首发（MINOR，s0601，人类批准全部 10 落位，Geass 执行）；含 10 文件 SHA256 与「既有 public 31 文件未变」声明。
- **锚点矛盾**：四锚仍写 P4.2 未开始 / public 未触发 / V-URSL-2 未批准。
- **结论**：**已登记存在与自述，不宣称 P4.2 完成**；需主线程/GN-004 归一治理证据链与四锚。P4.2 未触发口径**不成立**（实际已落位），但也不等于闭合。

---

## 五、状态冲突（需归一，不在本叶裁决）

| # | 冲突 | 锚点说法 | 磁盘/证据 | 处置 |
|---|---|---|---|---|
| C-V1 | V-URSL-1 | checklist §6.1 待呈递；H-1~H-6 待裁 | note S-D2b/W4：已批准(2026-11-04)、H 采用 | 主线程/G2 归一 |
| C-PUBLIC | P4.2 | tasks=未开始；public=未触发 | public/schema/undo 11 文件 + CHANGELOG 自述 s0601/Geass | 不宣称闭合；补证据包 + 锚点同步 |
| C-V3 | P4.3 | tasks=未开始 | transport.py 已实现（C 混合）；无 p4.3 证据目录 | 定案与证据包归一 |
| C-F38-1.1.0 | F38 契约 | spec 要求 cui.control/1.1.0 | `_contract.md` 0 命中；constants.py 已有常量 | F38 owner append |
| C-P4.1-COUNT | P4.1 计数 | 历史 36/65/66 | 实测 70（25/45） | 以实测/当前基线为准 |

---

## 六、脚本执行与 wall

- **正式入口**：`test_reports/_harness/test_entry_adapter.py`。
- **本叶实际执行**（只读清点脚本，不含产品/测试代码）：
  - 命令：`python test_reports/_harness/test_entry_adapter.py --script test_reports/ursl/static_split_20261110/static_inventory.py --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports/ursl/static_split_20261110/f40_static_inventory_120 --json-out .../summary.json`
  - 结果：`PASS 1/1`；adapter wall **0.544s**；内层脚本自报 0.017s；avail_min 16841.6MB；RSS max 27.2MB。
  - **注意**：首次以 `--whole-timeout-s 300` 运行被 adapter 审批门拒绝（`whole_timeout_s=300.0s>120s requires --approved-overrun`，`BLOCKED`，未 spawn）；改为 120/120 后 PASS。该 BLOCKED 运行证据保留在 `f40_static_inventory/`，不当作产品红/绿。
- **建议但未执行的复算**（须经 adapter）：
  - `contract/validate_contracts.py`
  - `w4_20261108/w4_static_checks.py`
  - `gn004_fix_20261105/verify_edits.py`
  - `p4_1_contracts_20261104/alignment_check.py`
  - `p3_2_dr_20261105/self_check.py`
- **未覆盖的静态脚本规格（建议）**：① `public ↔ contract` 逐节点结构 diff + `$id/$ref` 归一；② 四锚 U↔WP 双向 + 证据路径存在性自动对账；③ V/H 状态冲突扫描（note append vs checklist §6）；④ P4.2 s0601 治理回执查询（只读）。均须代码级 wall ≤120s、整轮 ≤300s、禁无界循环。

---

## 七、证据路径

- 本目录：`test_reports/ursl/static_split_20261110/`
  - `REPORT.md`
  - `u1_u12_matrix.json`
  - `wp_gap.json`
  - `static_inventory.py`
  - `f40_static_inventory_120/`（PASS 证据：summary.json / 01_static_inventory.py/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log）
  - `f40_static_inventory/`（300s 审批门 BLOCKED 证据，保留）
- 外部只读引用：`test_reports/ursl/{p0_repair,p2a_compiler,p2b,p2c_ui,p3_2_dr,p4_1_contracts,w4,gn004_fix,gn004_fix2}_2026*`；`test_reports/f38/ursl_p1_20261104/`；`public/schema/undo/`；`.trae/specs/ursl-undo-semantics/contract/`。

---

## 八、边界与未宣称

- 只写 `test_reports/ursl/static_split_20261110/**`；未写 `.trae/specs/ursl` 四锚/ledger、`current-note.md`、`public/`、`.anchors/`、`rules`、产品码、F701 任何路径、F34 面。
- 未启 dev、未连 CDP、未连/重启共享核 4096 / 桥 8770 / 23333、未杀进程。
- **未宣称**：URSL 整体闭合；U2–U12 闭合；任何 live PASS；P4.2/P4.3 闭合；GN-004/人类签收。
