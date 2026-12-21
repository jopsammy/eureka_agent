# f37-anchor-discovery · Note（交接锚点：三段交接 / 七字段 / 四锚读取 / 关键决策 / 残差）

- 日期：2026-11-13
- 作者：PRE 批四锚叶 SPEC（general，叶角色；不宣称整体闭合）
- 性质：**任务交接 + 设计定形记录**。本批不启动 Homura's Gun 落地；不写产品代码；不跑 dev/live。
- 同族目录：`.trae/specs/f37-anchor-discovery/`（spec / topology / tasks / checklist + 本 note）
- 上游基线：现有 `spec.md` / `decision.md` / `gap-plan.md` / `lifecycle-plan.md` / `experiments.md` / `exp3-plan.md` / `exp3-results.md`

---

## 1. 三段交接

### 1.1 工程过程（已完成，按顺序）

1. 加载 G0 元纪律并读 `references/leaf.md`（叶角色：完成最小可验收单元，不越级宣称闭合）。
2. 逐份读基线原文（时间见 §3）：`spec.md`、`decision.md`、`gap-plan.md`、`lifecycle-plan.md`（全文 818 行）、`experiments.md`、`exp3-plan.md`、`exp3-results.md`。
3. 读证据与核验：`gap/GAP_REPORT.md`、`lifecycle/GL_LIFE_GROUP_CONTRACT.md`、`lifecycle/verify/VERIFY_LIFE.md`、`lifecycle/drafts/L5_evidence-summary.md`。
4. 读本批契约与变更档：`prebatch/GL_PRE_GROUP_CONTRACT.md`、`.trae/documents/20261113_模块14_CUI鲁棒性前置批.md`。
5. 抽查现状事实：`u0_hsg_signal.py:276-287,395-432,808-821`（cap/深度/只收 `.md`；注入异常吞错返回空段）；其余 `file:line` 沿用 `VERIFY_LIFE.md` B2 已独立核对的 6/6 断言。
6. 读相邻接口（只读）：`f38-cui-panguan-system/spec.md:183-195`（f37 接口边：锚点本体/证据协议/水位/healthz）；`f37-homura-s-gun/spec.md:123-152,240-259`（Anchor 领域模型、真相层级、哈希语义、提取层级）。
7. 写四锚 + 本 note（写面自证见 §8）。
8. （2026-11-13 12:45–12:52）接收 GL-PRE 捕获的 FIX 事实并**独立核对证据**：读 `prebatch/evidence/RESULTS.md`、当时最终轮 `summary.json`（`counts={PASS:4}`、`exit_code=0`、`wall_actual_total=12.308`）、四案 `probe_results/*.json`（`redfirst_all_non_tautological=true` / `machinery_all_passed=true` / `all_subchecks_passed=true`）、f38 `result.json`（`PASS` / `exit 0` / `orphans=[]`）；据此同步四锚状态与证据索引，**未改动设计判据**。
9. （2026-11-13 13:20–13:40）核对**最终 6 案轮**：`summary.json` `{PASS:6}` / `exit 0` / `16.988s`；新增 `checkpoint_double_loss`（G-2）与 `checkpoint_registry_rootless`（G-6）`probe_results`；`reader_not_ready` 含 `read_entries()` guard；最终 f38 `PASS` / `103 passed, 37 subtests passed in 25.54s`；读 `VERIFY_REPORT.md` §11（G-2/G-3 独立闭合、G-6 新发现、M-1/M-2/M-5 对齐、M-3 待修）。同步四锚并**修 M-3**：`tasks.md §5` 增 R-10（PRE 残余边界）、R-9 改为「四锚未过 GN-004」，使 note §5 的 R-1/R-10 引用成立。
10. （2026-11-13 13:23–13:30）核对 VERIFY 第三轮：6 案 `run_id=20261113T052327Z_1496`（`{PASS:6}`，10.654s，`orphans=[]`）；G-6 专项 `run_id=20261113T052426Z_28640`（A/B + 消融，坏态重现证明承重）；f38 独立 `run_id=20261113T052443Z_29396`（`103 passed, 37 subtests passed in 27.73s`）。读 `VERIFY_REPORT.md §12`：**G-6 已闭合（含消融）**；G-2/G-3 保持闭合；残留仅 G-1/G-4/G-5/U-1/G-3 余量。据此做最后状态同步（不宣称整体闭合）。
11. （2026-11-13 13:40–13:50）接收 GN-004 结论（`task_id=ses_e2c9a4449ffegg1YHmr1rftYJ8`，**CAUTION-PASS；HARD=0 / SOFT_BLOCK=0；观察项 11**），逐项处置：F-3（PRE-T3→已闭合）、F-4（closeout 改名 `PRE-G2-CLOSEOUT`）、F-5（§8.2 文案统一）、F-9（PRE-F5 补入 spec/tasks）、F-6（§13.8.1 假设清单）、F-1/G-7（三处登记）、F-7/F-8（标 WP-01 前补齐）。**仍不宣称整体闭合**；人类 [V] 与 WP-01 未开。
12. （2026-11-13 13:55–14:05）GN-004 第二轮复核仍 CAUTION-PASS，新增 F-12..F-15：同步 8 处旧文字（F-12）、自洽 PRE-T2/3/5（F-13）、核对不复制错误区间 575–649（F-14）、归口 C-AD-18/WP-08/WP-01/F-2（F-15）。**仍不宣称整体闭合**；待 GN-004 最终复核。
13. （2026-11-13 14:10–14:20 结项）GN-004 **第三轮最终通过（PASS；HARD=0 / SOFT_BLOCK=0）**；PRE-T5 已闭合、PRE-T6 已闭合（已返回人类，待 [V]）；收口 3 处编辑性不一致（tasks/note/topology 的 PRE-SPEC「交付中/待校对」→「已交付」）。**本批不启动落地、不宣称整体闭合**；人类 [V]/WP-01 仍未开。

### 1.2 交接状态（三值）

| 项 | 状态 | 说明 |
|---|---|---|
| spec/topology/tasks/checklist/note 五件 | **未闭合** | 本轮结项收口已交付；GN-004 第三轮 PASS；**待人类 [V]** |
| PRE-F1..F4 修复 | **已闭合（实现侧 + 独立核验）** | 6 案 F40 `PASS` + f38 `PASS`；独立核验 PASS；G-1/G-5/G-4/G-3 余量为已登记残留 |
| G-2 / G-3 / G-6 | **均已独立核验闭合** | G-2 双丢（含消融）；G-3 受 guard 入口；**G-6 rootless（含消融，第三轮）**；G-3 余量（`tree.entries`）保留 |
| 四锚文本同步（本轮） | **已闭合（文本）** | F-12..F-15 已同步；M-3 保持对齐；设计判据未改 |
| PRE-VERIFY | **已闭合** | `VERIFY_REPORT.md §0–§12`；6 案 + G-6 专项 + f38 第三轮 |
| GN-004 | **通过（第三轮 PASS；HARD=0 / SOFT_BLOCK=0）** | `task_id=ses_e2c9a4449ffegg1YHmr1rftYJ8`；观察项处置见 §6.2 |
| PRE-T5 / PRE-T6 | **均已闭合** | GN-004 通过；GL-PRE 已返回人类，**待人类 [V]** |
| 落地 WP-01..08 | **未开始** | 四道门未开；本批不启动 |
| G2 全局同步 | **N/A（本批）** | 主线程在允许断面执行；本批禁写 `current-note.md` |

### 1.3 最终结果（本叶交付）

- 交付物：`spec.md`（原设计保留 + §13 实现定形 + §13.6 最终证据同步 + §13.8.1 假设清单）、`topology.md`、`tasks.md`、`checklist.md`、`note.md`。
- 吸收情况：**5 类要素逐项落位**（见 §5 映射）；本轮完成 **GN-004 第三轮通过后的结项收口**（PRE-T5/T6 闭合、3 处编辑性不一致修正、C-AD-18/WP-08/WP-01/F-2 归口保持不变）。
- **不宣称闭合**：GN-004 通过仅治理门；整体仍待 **人类 [V] + WP-01 契约门**；四锚自身未宣称整体闭合。

---

## 2. 七字段

> 最新状态见 §14（2026-11-16 LAND）；下表为 14:20 结项快照。

| 字段 | 内容 |
|---|---|
| **做到哪了** | 四锚结项收口完成；PRE-T2/T3/T4/T5/T6 已闭合（T6 已返回人类）；**GN-004 第三轮通过（PASS；HARD=0 / SOFT_BLOCK=0）**；**待人类 [V]**；落地 WP-01..08 未开始。 |
| **为什么** | 技术面 6 案 + 独立核验 + f38 四轮可复现，GN-004 第三轮最终通过；本轮只做结项文本收口与 3 处编辑性不一致修正，使锚点与最终结论一致；**治理通过 ≠ 人类 [V] ≠ 落地启动**。 |
| **未闭合项** | ① **人类 [V] 未给**（16 项裁决 + OQ-J..R + 启动判定）；② **WP-01 契约门未开**（s0601 MINOR + Geass + 人类）；③ **F-7/F-8 待 WP-01 前补齐**；④ 通道 B `BLOCKED(no_dev_live_boundary)`；⑤ 1e8 不可达；⑥ rename 无 `tree.apply` 支持；⑦ PRE-G2-CLOSEOUT=N/A（主线程）；⑧ G-1/G-4/G-5/**G-7**/U-1/G-3 余量 + F-2 归口待 WP-08（§6.1/§6.2）。 |
| **接续入口** | 下一步 = 人类 [V]（是否启动落地）→ WP-01（先补 F-7/F-8 + s0601 MINOR）→ WP-02+。重入必读：本目录 `spec.md §13`、`topology.md §8/§9`、`tasks.md §2`、`checklist.md §4`。 |
| **四锚读取** | 见 §3（创建前四锚不存在；已读基线原文逐份登记；创建后四锚为本目录五件；本轮 14:10 起结项收口）。 |
| **关键决策** | 见 §4 ADR-1..ADR-8。 |
| **证据索引** | 见 §7。 |

### 2.1 G2 全局锚点同步

- 本批硬边界禁写 `current-note.md`；本叶无写权。
- **G2 = N/A（本批；任务 ID = `PRE-G2-CLOSEOUT`）**；由主线程在人类 `[V]` / 交付后执行七字段同步。
- **未过 G2 不得宣称全局闭合**（`rules-5 §1.4`）。

---

## 3. 四锚已读记录

### 3.1 基线原文（逐份读，2026-11-13 12:20–12:32 +08:00）

| 文件 | 路径 | 读法 |
|---|---|---|
| 设计定形基线 | `.trae/specs/f37-anchor-discovery/spec.md`（原 220 行） | 全文 |
| 决策表 | `.trae/specs/f37-anchor-discovery/decision.md` | 全文 |
| 缺口方案 | `.trae/specs/f37-anchor-discovery/gap-plan.md` | 全文 |
| 生命周期方案 | `.trae/specs/f37-anchor-discovery/lifecycle-plan.md`（818 行） | 全文（分两段） |
| 实验登记 | `.trae/specs/f37-anchor-discovery/{experiments.md,exp3-plan.md,exp3-results.md}` | 全文 |
| 缺口报告 | `test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md` | 全文 |
| 生命周期组契约 | `test_reports/f37/drift/anchor-discovery/lifecycle/GL_LIFE_GROUP_CONTRACT.md` | 全文 |
| 独立核验 | `test_reports/f37/drift/anchor-discovery/lifecycle/verify/VERIFY_LIFE.md` | 全文 |
| L5 证据摘要 | `test_reports/f37/drift/anchor-discovery/lifecycle/drafts/L5_evidence-summary.md` | 全文 |
| 前置批组契约 | `test_reports/f37/drift/anchor-discovery/prebatch/GL_PRE_GROUP_CONTRACT.md` | 全文 |
| 变更档 | `.trae/documents/20261113_模块14_CUI鲁棒性前置批.md` | 全文 |
| 相邻接口（只读） | `.trae/specs/f38-cui-panguan-system/spec.md:183-195`；`.trae/specs/f37-homura-s-gun/spec.md:123-152,240-259` | 切片 |

### 3.2 四锚状态

- **创建前**：`.trae/specs/f37-anchor-discovery/` 无 `topology.md` / `tasks.md` / `checklist.md` / `note.md`（`VERIFY_LIFE.md` F#12 亦登记「缺三锚」）。
- **创建后**：本目录五件齐备；后续任何重入（压缩/批准后/阶段切换）必须逐份读原文（`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 note），不得以摘要替代。
- **本次记录**：`四锚已读: spec.md（原设计 + §13）/ topology.md / tasks.md / checklist.md / note.md`——创建于 2026-11-13 12:35 +08:00；12:45–12:52 首轮证据同步；13:20–13:40 6 案 + G-2/G-6/G-3 复核并修 M-3；13:23–13:30 第三轮核验（G-6 闭合）同步；13:40–13:50 GN-004 第一轮观察项收口；13:55–14:05 第二轮 F-12..F-15 同步；**14:10–14:20 GN-004 第三轮 PASS 结项收口**。

### 3.3 首轮证据核对记录（4 案，2026-11-13 12:45–12:52；历史轮）

| 对象 | 读取/核对 | 结果 |
|---|---|---|
| `prebatch/evidence/RESULTS.md` | 全文 | 当时四案 + f38 + 探针/前轮/审批门说明齐备 |
| `runs/20261113_prebatchFIX_final_124425/summary.json` | JSON 解析 | `run_id=20261113T044425Z_41076`，`counts={PASS:4,其余0}`，`exit_code=0`，`wall_actual_total=12.308` |
| 四案 `probe_results/*.json` | JSON 解析 | `redfirst_all_non_tautological=true`、`machinery_all_passed=true`、`all_subchecks_passed=true`（4/4） |
| `runs/20261113_f38regression_final_124443/f38_regression/result.json` | JSON 解析 | `status=PASS`、`exit 0`、`wall_violation=false`、`orphans=[]`；pytest `103 passed, 37 subtests passed in 30.29s` |
| 等价前轮 `runs/20261113_prebatchFIX_124116/summary.json` | 目录存在性 + 对照 | 前轮 `run_id=20261113T044116Z_43408` 存在，作等价证据 |

### 3.4 最终轮证据核对记录（6 案 + G-2/G-6/G-3，2026-11-13 13:20–13:40）

| 对象 | 读取/核对 | 结果 |
|---|---|---|
| `runs/20261113_prebatchFIX_g6_131948/summary.json` | JSON 解析 | `run_id=20261113T051949Z_28508`，`counts={PASS:6,其余0}`，`exit_code=0`，`wall_actual_total=16.988` |
| 六案 `probe_results/*.json` | JSON 解析 | 6/6 `verdict=PASS`、`machinery_all_passed=true`、`green_all_passed=true`、`redfirst_all_non_tautological=true` |
| G-2 `checkpoint_double_loss` | 子检查核对 | 双丢 → `degraded, seq=0, reasons=["checkpoint_registry_unresolved"]`，`root_pointer.stale` 同值；写回 registry → ready seq=2/root 复原 |
| G-6 `checkpoint_registry_rootless` | 子检查核对 | A（journal 完好）→ ready seq=2/root 一致；B（journal 也删）→ degraded + 同 reason；写回复原 |
| PRE-F4 `reader_not_ready` | 子检查核对 | `read_entries()` partial → `CUI-E-900`；complete 放行；`tree.entries` 仍 5 条（f38 兼容） |
| `runs/20261113_f38regression_g6_132012/summary.json` + `stdout.log` | JSON + 文本 | `run_id=20261113T052012Z_34552`，`PASS`，exit 0，`wall_actual=27.313`；`103 passed, 37 subtests passed in 25.54s`；`orphans=[]` |
| `prebatch/verify/VERIFY_REPORT.md` §11 | 全文 | G-2/G-3 独立闭合；G-6 为当时新发现（第三轮已复验闭合）；M-1/M-2/M-5 对齐；**M-3 已于次轮修复** |
| 历史轮 `20261113T050825Z_21216` / `20261113T044425Z_41076` | 目录存在性 | 5 案 / 4 案前序证据保留，最终以 6 案轮为准 |

> 核对边界：本叶只做**只读核验**（文件存在 + JSON 关键字段 + 报告结论比对），不替代 PRE-VERIFY 的独立复跑与代码事实核对。

### 3.5 第三轮核验（G-6 闭合，2026-11-13 13:23–13:30）

| 对象 | 读取/核对 | 结果 |
|---|---|---|
| `verify/runs/verify_independent_g6/summary.json` | JSON 解析 | `run_id=20261113T052327Z_1496`，`{PASS:6}`，exit 0，`wall_actual_total=10.654`，`orphans=[]` |
| 6 案 `probe_results/*` | 报告 §12.1 | 6/6 `machinery_all_passed=true`、`green_all_passed=true`；G-6 两组 redgreen 成立 |
| `verify/runs/verify_g6_special/**` | 报告 §12.2 + 证据目录 | G-6 专项 `run_id=20261113T052426Z_28640`：A（journal 完好）→ ready seq=2/root 一致；B（journal 也删）→ degraded + reason；消融重现坏态（承重） |
| `verify/runs/verify_f38_g6/**` | 报告 §12.6 | f38 独立 `run_id=20261113T052443Z_29396`，`103 passed, 37 subtests passed in 27.73s`，exit 0，`orphans=[]` |
| `prebatch/verify/VERIFY_REPORT.md` §12 | 全文 | **G-6 已闭合（含消融）**；G-2/G-3 保持闭合；残留仅 G-1/G-4/G-5/U-1/G-3 余量 |

> 结论：本轮只做**状态同步**；G-6 的「已闭合」依据为 VERIFY 独立复跑 + 消融 + 恢复 + 正常路径无回归，**不是**采信 FIX 自述；整体仍不宣称闭合。

---

## 4. ADR 式关键决策

> 均为「设计定形」决策，非产品实现；标 `[设计建议]`。

| ID | 决策 | 理由 | 被否方案 | 影响 |
|---|---|---|---|---|
| **ADR-1** | 生命周期 = 四值 + 四执行态（8 态），固定 40 合法 / 16 非法迁移 | 四值只描述「已有索引的新鲜度」，无法表达「不存在/重建中/隔离/关闭」；不引入 `SERVING_PARTIAL` 防状态爆炸 | 仅四值；引入 SERVING_PARTIAL | 状态机、注入行为、可观测表全部按 8 态 |
| **ADR-2** | `classify()` 只算候选；写入必须经 `transition()` 白名单；表外 → 保持 current + `transition_blocked` 或强制 REBUILDING | `classify` 无状态会算出 `STALE→FRESH` 等表外迁移（VERIFY A3/A5）；守卫必须可执行 | 直接采用 `classify` 返回值 | WP-05 实现迁移执行器；I-9 可机判 |
| **ADR-3** | I-4 统一为「只有 FRESH 可影响闭合」；`REBUILDING` complete 片仅展示/检索 | 原方案 §2.1「部分」与 I-4/§3.3 冲突（VERIFY A6）；闭合安全优先 | 放宽 I-4 允许 complete 片 | 闭合 preflight 一律拒绝 REBUILDING；注入面标「不参与本次判断」 |
| **ADR-4** | `torn_tail` 与 `corrupt` 冻结区分：尾部 → 截断后 DEGRADED；中段/哈希不符 → QUARANTINED | 原 §2.2 与 §5.1 相反（VERIFY D2）；混用会把崩溃尾部误判整代隔离 | 统一按 corrupt 处理；统一按 torn 处理 | D2/机判顺序/WP-05 验收 |
| **ADR-5** | `not_ready` 五值读侧契约 + manifest 5 值；`claims==0` 时联合 `not_ready/timeout` 判定 | 产品无读侧契约（GAP-C4/PRE-F4/F-L5-08）；「坏了」与「确认没有」同形（`u0_hsg_signal.py:813-821`） | 只加 `coverage` 元数据；全局加读闸（影响 f38） | WP-06 先落契约，读者显式调用；I-7 可机判 |
| **ADR-6** | 发现层只产 pending；Homura 只正式化；三条直写路径退役 | 状态-权力二分；现状直写违反（`u0_governance_consumer.py:651-719,1020,3416-3417`，VERIFY B5） | 保留直写 + 审计；`homura_mode=direct` | WP-04/08 必须使非 Homura `.anchors` 写 = 0（C-AD-13） |
| **ADR-7** | pending 幂等键**不含 path**；`closure_relevant` 由 preflight 写；队列满落溢出区 | rename 会破坏含 path 的幂等键（VERIFY B6-1）；发现器自设 `closure_relevant` 会假绿（B6-2）；HD-2 与队列满张力（B6-3） | 含 path；发现器写 closure_relevant；队列满静默丢 | WP-05/08 + 闭合 preflight |
| **ADR-8** | `origin` 独立字段，不扩 `provenance` 枚举 | 扩枚举触发 validator L-01 + s0601 连锁（Q6） | 扩 `provenance`；不区分来源 | WP-01 契约 + WP-04 提案分级 |

---

## 5. 四锚如何逐项吸收 5 类要素（定位）

| 要素 | spec.md | topology.md | tasks.md | checklist.md |
|---|---|---|---|---|
| **1. 3 FAIL + reader_not_ready 前置（+G-2/G-6/G-3）** | §13.4 D1–D8 + §13.6（6 案 + G-2/G-6 两行 + 残留表） | §1 点级矩阵（PRE-FIX 证据落点）+ §8 状态 | PRE-T1/T1a（实现侧已闭合）+ 最终 run 路径 + §5 R-1/R-10 | §1 PRE-F1..F5 + G-2/G-6 行（真实证据）+ §4 G-PRE（门未盖章）+ §7 |
| **2. gap-plan WP-01..08** | §13.1/13.2/13.5（角色/契约/验收） | §0/§1.1/§2–§7（含 GL-A/B/C 组级层） | §2 WP 表 + §2.1 DAG | §1 C-AD 映射 + §2 通道 A 分层 |
| **3. lifecycle 8 态/40/16/10 场景/D1–D8/来源/降级/not_ready** | §13.0.1（10 类清单）+ §13.3（状态机/迁移/执行器/不变量/冷启动）+ §13.4（灾难） | §0/§3/§6（结构/冲突/窗口） | §2 WP-05/06 + §5 R | §1 C-AD-9..12/16 + §4 G-STATE |
| **4. 16 项裁决（Q1–Q16）+ OQ-J..R** | §13.7（推荐 + 采纳结论 + 影响 + 映射） | §8.1 第 3 条（裁决变化驱动锚点调优） | §5 R-3（未获批准） | §4 G-HUMAN |
| **5. 验收/回退 + 不预填 PASS** | §13.5 C-AD-1..17 + §13.9 | §7 回退点 | §0 图例 + §2/§5 | 全文（§0/§1/§7/§8） |

---

## 6. 残差与风险

| # | 残差/风险 | 性质 | 处置 |
|---|---|---|---|
| R-1 | 人类 [V] 未完成 | 进行中 | **GN-004 第三轮 PASS（HARD=0 / SOFT_BLOCK=0）**；人类 [V] 未给；不得写「整体闭合 / 已启动落地」 |
| R-2 | 3 个前置 MISMATCH 在本四锚已定形，但**代码未落** | 设计已定/产品未实现 | WP-01 后按 §13.3 实现；不得读作已修 |
| R-3 | 16 项裁决未获批准 | 价值判断 | 人类 `[V]`；否决则按 §13.7「影响」列调整 |
| R-4 | 1e8 不可达、1e7 best-effort | 物理/资源边界 | 诚实标注；禁止宣称实测 |
| R-5 | USN 非提权不可用 | 环境门控 | RDCW 主源；USN 可选 |
| R-6 | rename 无 `tree.apply` 支持 | 现状事实 | WP-08 新增 delta kind 或桥两阶段 |
| R-7 | 通道 B 本批 `BLOCKED` | 边界 | 落地后按 `checklist.md §3` 触发 |
| R-8 | 组级语义层为「设计结构」，未实际建组 | 结构待落地 | 落地启动时由组 lead 承载；不得平铺成叶 |
| R-9 | 四锚 GN-004 | **已闭合** | 第三轮 PASS（HARD=0 / SOFT_BLOCK=0）；不代表整体闭合、不代表人类 [V] |
| R-10 | PRE 修复残余边界（G-1/**G-7**/G-4/G-5/U-1/G-3 余量） | 已登记 / 后续批次 | 明细见 §6.1；**均不得写成已闭合**（G-2/G-3 受 guard 入口/G-6 已闭合，不属残留） |
| R-11 | 锚点结构补齐（GN-004 F-7/F-8） | **已补齐（2026-11-13）** | F-7 `topology.md §4`（6 波/宽度 2/反例）；F-8 `topology.md §10.1–§10.6`；GL-L0 交付；GN-004 CAUTION-PASS |

### 6.1 已登记残留 / 后续批次（不得写成已闭合）

| ID | 残留 | 影响 | 去向 |
|---|---|---|---|
| G-1 | ROOT 旧代回退（合法旧 digest / 截断+`.prev`）仍 `ready`，仅 `status().root_pointer.rollback` 可观测 | 回滚类指针攻击不被拦截；注释已与行为一致（M-2 已修） | 后续契约批（需评估 f38 `FC27-E`） |
| **G-7** | **registry 缺失 + ROOT 被篡改（32B）时，journal 重建 head 仍 `ready`**；journal 帧尚无 `checkpoint_digest`，ROOT↔journal 交叉校验未实现 | 双故障组合未 fail-closed；**未注入验证** | **WP-08**（ROOT↔journal 交叉校验）；WP-08 前不得宣称该组合 fail-closed |
| G-4 | `complete` 由调用方声明，无 `ShardManifest`/分片校验 | PRE-F4 为元数据级；半片语义待分片落地 | WP-06 |
| G-5 | 非 typed 端口异常被当 CAS 可达 / root 可解析 | 生产 `FsCas` 全 typed，不触发；自定义端口有静默风险 | 低风险，后续端口硬化批 |
| U-1 | marker-only checkpoint 在 registry 丢失后的 head 精度 | 未注入验证 → `UNDECIDABLE` | 后续边界批 |
| G-3 余量 | `tree.entries` 仍可绕过 guard（f38 兼容） | 「未就绪不得等价完整」仅对 `read_entries()` 调用者成立 | 后续落地批（强制所有读路径接入 guard） |

> 已闭合（非残留）：**G-2**（双丢 fail-closed）、**G-3 受 guard 入口**、**G-6**（rootless，第三轮含消融）。三者仍不等于整体闭合。

### 6.2 GN-004 观察项处置台账（第三轮 PASS；含第一轮 11 项 + 第二轮 F-12..F-15）

| 观察项 | 处置 | 落点 | 状态 |
|---|---|---|---|
| F-1 / G-7 | 登记「registry 缺失 + ROOT 篡改时 journal 重建 head 仍 ready；journal 帧无 `checkpoint_digest`；ROOT↔journal 交叉校验归 WP-08；未注入验证，WP-08 前不得宣称 fail-closed」 | 本文 §6.1、`spec.md §13.6` 残留表、`tasks.md §5 R-10` | **已登记**（非闭合、非产品红） |
| F-3 | PRE-T3 改为「已闭合（收口）」 | `tasks.md §1` | 已处置 |
| F-4 | 主线程 closeout 改名 `PRE-G2-CLOSEOUT`；双丢案保留 `PRE-G2` | `tasks.md §1/§1.1/§4`、本文 §1.2 | 已处置 |
| F-5 | §8.2 文案统一为「独立核验已闭合；待 GN-004 盖章」（第一轮要求；**第三轮已 PASS**） | `checklist.md §8.2` | 已处置 |
| F-9 | PRE-F5 补入 spec/tasks | `spec.md §13.6`、`tasks.md PRE-T1b` | 已处置 |
| F-6 | 假设清单单表化 | `spec.md §13.8.1` | 已补（推断/未验证不冒充已验证） |
| F-7 | 独立集按冲突图形式化 | `topology.md §4/§9` | **已补齐**（6 波/宽度 2/反例；`wp01/f7/wave_derive.py`） |
| F-8 | WP-03..08 点级 brief | `topology.md §10.1–§10.6` | **已补齐**（六卡全覆盖；GN-004 CAUTION-PASS） |
| **F-12** | 8 处旧文字「GN-004 未跑 / ID 待回填」与 CAUTION-PASS 矛盾 | `spec.md §13.0/§13.6`、`checklist.md §1/§4/§7`、`tasks.md §3`、本文 §10 | **已处置**（当时改为 CAUTION-PASS 待复核；第三轮已 PASS，ID 均回填） |
| **F-13** | PRE-T2 未闭合 vs PRE-T3 已闭合依赖矛盾 | `tasks.md §1` | **已处置**：PRE-T2=已闭合（复核归 T5）；PRE-T5=未闭合（待复核） |
| **F-14** | `_restore_publisher_from_journal` 区间应为 575–649（verify/** 不在本叶写面） | 四锚**未复制**该区间；若引用一律用 **575–649** | 已核对（四锚无 575/637 引用） |
| **F-15** | G-7/F-2 无任务去向；F-7/F-8 未入 WP-01 准入 | `spec.md §13.5 C-AD-18`、`tasks.md §2 WP-01/WP-08`、`checklist.md §1/§4`、本文 §6.2 | **已归口** |
| F-2 | `compat.verify` 不消费 `missing_content` | **归 WP-08**（消费）或显式接受「仓内无生产消费者」；不得写已闭合 | `tasks.md §2 WP-08` + §5 R-10 |
| F-10 / F-11 | 随 GN-004 原文与收口包处理 | 组契约/收口包 | 待复核 |

---

## 7. 证据索引

| 对象 | 路径 |
|---|---|
| 缺口报告 | `test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md` |
| 缺口独立核验 | `test_reports/f37/drift/anchor-discovery/gap/verify/VERIFY_GAP.md`（PASS 24 / MISMATCH 4 / GAP 3 / UNDECIDABLE 0） |
| 生命周期方案 | `.trae/specs/f37-anchor-discovery/lifecycle-plan.md` |
| 生命周期组契约 | `test_reports/f37/drift/anchor-discovery/lifecycle/GL_LIFE_GROUP_CONTRACT.md` |
| L5 故障注入 | `test_reports/f37/drift/anchor-discovery/lifecycle/evidence/L5_EVIDENCE.md` + `result_matrix.json` |
| 生命周期独立核验 | `test_reports/f37/drift/anchor-discovery/lifecycle/verify/VERIFY_LIFE.md`（13 PASS / 4 MISMATCH / 6 GAP / 1 UNDECIDABLE） |
| 前置批组契约 | `test_reports/f37/drift/anchor-discovery/prebatch/GL_PRE_GROUP_CONTRACT.md` |
| 前置批最终轮证据（6 案） | `test_reports/f37/drift/anchor-discovery/prebatch/evidence/runs/20261113_prebatchFIX_g6_131948/**`（`run_id=20261113T051949Z_28508`，6 PASS，`wall_actual_total=16.988s`） |
| G-2 / G-6 专项证据 | `..._g6_131948/checkpoint_double_loss/**`、`.../checkpoint_registry_rootless/**` + `probe_results/**` |
| f38 回归证据（最终） | `.../runs/20261113_f38regression_g6_132012/**`（`run_id=20261113T052012Z_34552`，PASS，`103 passed, 37 subtests passed in 25.54s`） |
| 前置批汇总 / 探针 | `.../prebatch/evidence/RESULTS.md`；`probe_{root_mismatch,cas_missing,checkpoint_bad,reader_not_ready,checkpoint_double_loss,checkpoint_g6}_v2.py` |
| 前置批独立核验 | `.../prebatch/verify/VERIFY_REPORT.md`（§0–§12）+ `runs/verify_independent/**`、`runs/verify_independent_g2/**`、`runs/verify_independent_g6/**`、`runs/verify_g2_special/**`、`runs/verify_g6_special/**`、`runs/verify_ablation/**`、`runs/verify_dt5/**`、`runs/verify_f38_g6/**` |
| 最终独立 6 案 | `run_id=20261113T052327Z_1496`，`{PASS:6}`，10.654s，`orphans=[]`（`runs/verify_independent_g6/**`） |
| G-6 专项（含消融） | `run_id=20261113T052426Z_28640`（`runs/verify_g6_special/g6_results/verify_g6.json`） |
| f38 独立回归（最终） | `run_id=20261113T052443Z_29396`，`103 passed, 37 subtests passed in 27.73s`（`runs/verify_f38_g6/**`） |
| GN-004 结论 | `task_id=ses_e2c9a4449ffegg1YHmr1rftYJ8`；**第三轮通过（PASS；HARD=0 / SOFT_BLOCK=0）**；第一/二轮观察项（11 + F-12..F-15）处置见 §6.2 / `topology.md §9` |
| 历史轮（前序） | 5 案 `run_id=20261113T050825Z_21216`（`runs/20261113_prebatchFIX_g2_130825/**`）；4 案 `run_id=20261113T044425Z_41076`（`runs/20261113_prebatchFIX_final_124425/**`）；4 案等价 `20261113T044116Z_43408`（`runs/20261113_prebatchFIX_124116/**`） |
| 前置批变更档 | `.trae/documents/20261113_模块14_CUI鲁棒性前置批.md` |
| 现有实验 | `test_reports/f37/drift/anchor-discovery/{gap/wp1..wp7,exp,exp3}/**` |
| 人类报告 | `test_reports/f37/drift/anchor-discovery/report_lifecycle/index.html`、`report_gap/index.html`、`report_cui/index.html` |

> 〔旧态引文 ①〕2026-11-13 12:35 本表记录为「前置批证据（期望落点）：`prebatch/evidence/**`（**当前不存在**）」。
> 〔旧态引文 ②〕2026-11-13 12:49 本表记录为 4 案最终轮（`20261113T044425Z_41076`）。两处均已由最终 6 案轮更新，保留引文以回溯。

---

## 8. 写面自证（本叶）

**已写（唯一写面）**：

- `.trae/specs/f37-anchor-discovery/spec.md`（状态行修订 + 追加 §13；原 §1–§12 保留）
- `.trae/specs/f37-anchor-discovery/topology.md`（新建）
- `.trae/specs/f37-anchor-discovery/tasks.md`（新建）
- `.trae/specs/f37-anchor-discovery/checklist.md`（新建）
- `.trae/specs/f37-anchor-discovery/note.md`（新建）

**未写**：产品代码、`prebatch/**`、`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/f37-homura-s-gun/**`、`.trae/specs/f37-drift-repair/**`、`.trae/specs/f38-cui-panguan-system/**`。

**本轮（2026-11-13 14:10–14:20）更新区段**：`spec.md §13.0/§13.6`、`topology.md §8/§9`、`tasks.md §1/§3/§5`、`checklist.md §1/§4/§7/§8`、`note.md §1–§8/§10`；GN-004 第三轮 PASS 结项收口（PRE-T5/T6 闭合、3 处编辑性不一致修正、§8 按实勾选但人类 [V] 不勾）。未新增工作区文件，未写 `prebatch/**`。
**前几轮（12:45–14:05）更新区段**：同五件；首轮 PRE 证据、6 案 + G-2/G-6/G-3、G-6 闭合、GN-004 第一/二轮观察项收口与 F-12..F-15 同步。

**未执行**：未跑 dev/live；未重启共享核/桥；未 pip 安装；未弹窗；未启动 Homura's Gun 落地；未新建 subagent。

---

## 9. 需人类裁决点（汇总）

1. **16 项裁决（Q1–Q16）**：`spec.md §13.7` 推荐选项；需逐项批准/否决。
2. **OQ-J..R（9 项）**：`decision.md §E`；与 Q 映射见 `spec.md §13.7`。
3. **启动判定**：PRE 门 + 契约门 + 治理门 + 人类门全开后，是否启动 WP-01。
4. **命名修正**：`X1-anchor-purification` → `anchor-purification`（Q15）。
5. **三条 `.anchors` 直写路径退役**（Q5）：是否立即迁移为 pending。

---

## 10. task_id 台账（逐字纪律）

| 节点 | subagent_type | actual_agent_id（逐字） | source | 状态 |
|---|---|---|---|---|
| PRE-FIX | general | `ses_e2cd68008ffe3Bx7BfYmfwpiaV` | GL-PRE 从 `task` 工具返回结果捕获 | 已闭合（实现侧）；G-2/G-3/G-6 独立闭合；GN-004 第三轮 PASS |
| PRE-SPEC（本叶） | general | `ses_e2cd63ef0ffe0o7cgrbLf44t1Y` | GL-PRE 从 `task` 工具返回结果捕获 | 已交付（本轮收口；复核归 PRE-T5） |
| PRE-VERIFY | general | `ses_e2cbff84fffeMT7azAUURv3vlM` | GL-PRE 从 `task` 工具返回结果捕获 | 已闭合（6 案 + G-6 含消融；§0–§12） |
| PRE-GN004 | GN-004 | `ses_e2c9a4449ffegg1YHmr1rftYJ8` | GL-PRE 从 `task` 工具返回结果捕获 | **通过（第三轮 PASS）** |

- 第二落点：本文件 + `prebatch/GL_PRE_GROUP_CONTRACT.md §6`。
- 嵌套：**无**（本叶未拉起任何子代理）。
- 纪律：`actual_agent_id` 不采信自述；回填前任何「续接同一子代理」的结论均标 `当前不可判定`。

---

## 13. 2026-11-13 L0 与裁决状态（最新）

- **人类 [V]**：正式启动 Homura's Gun 落地；四决策 = **1B / 2A / 3A / 4A**（1B 挂 `public/schema/anchor/`；枚举按草案冻结；`content_oid` 保留可空；O-7 四项全纳入）。
- **F-7/F-8**：已补齐。F-7 = **6 波**（W1 WP-01 → W2 {WP-02,WP-04} → W3 WP-03 → W4 {WP-05,WP-07} → W5 WP-06 → W6 WP-08），宽度 2，含反例；F-8 = `topology.md §10.1–§10.6`。
- **WP-01**：五类 schema 草案 + 44 案（20 合法 / 24 非法）+ 双喂 3 对差异 0 + GN-004 CAUTION-PASS（`ses_e2af571b0ffer0fRD3gNNpYUt6`）；**落位裁决 1B = `public/schema/anchor/`**；`$id` 对齐族内 `urn:eureka:anchor-<kebab>:v1`；**未写 public**。
- **已完成（2026-11-13）**：L0-B2/L0-B3 按 1B/2A/3A/4A + `shard_id` 可选改版；**52 案（23 合法 / 29 非法）** + 双喂 0 + 红先证 52/52；直拉 Geass 落位 `public/schema/anchor/` 五类 + 族/全局 CHANGELOG；F40 `run_id=20261113T161303Z_7436` PASS；GN-004 因通道不可达未执行（已留痕；不置 `已关闭`）。
- **下一步**：L1 W2 = WP-02 ∥ WP-04（GL-A / GL-B），按 F-7 6 波。
- **W2 结果 + 裁决（2026-11-13）**：WP-04 通道 A PASS（recall 1.0 / delete / >4KB；通道 B `BLOCKED`）；WP-02 按**持久化口径已闭合**（1e4 13.15s / 读回 N/N / 崩溃 PASS；Δ100 storage 30–38ms ≤50ms）；端到端 **Δ100 322–532ms 红转 WP-09**（tree/checkpoint 优化）。
- **W3（2026-11-13 起）**：**WP-03（GL-B，分片索引+注入）∥ WP-09（GL-A，Δ100 tree/checkpoint）**；写面不相交（HTM1 vs CUI tree/checkpoint），宽度 2，不延长 6 波。
- **W3 结果（2026-11-15）**：WP-03 **未闭合**（query/segment PASS；Δ100 mixed 6/8 >5ms；RSS 203–215MB >200MB）；WP-09 **未闭合**（Δ100 字面 55.4–57.9ms >50ms，较 WP-02 改善 6–9×；f38/crash/tree PASS）。两项均给闸门包，待人类裁（WP-03 D1–D4/R1–R4；WP-09 接受/格式优化/维持红）。
- **裁决（2026-11-15）**：WP-03 = **D3+R1（peaks-only，保持 5ms/200MB）**；WP-09 = **格式/几何优化（保持 50ms）**；若涉 public 契约，回闸门包，不自行写。
- **事故（2026-11-15）**：12:52 异常关机；最后活动 = WP-09 `microbench` STALL（`STALL_LIMIT_S=90s`）+ WP-03 1e6 重 I/O；五类 schema 哈希完好；根因边界见 `.trae/documents/20261115_模块13_W3资源事故检讨.md`。
- **修复**：`test_reports/_harness/heavy_case_lock.py` 全局重活锁 + preflight（self-test **PASS**）；W3 重活改为**串行**，先 GL-B WP-03 后 GL-A WP-09；`microbench STALL_LIMIT_S=30`；1e6 单跑持锁。
- **GL-B O1+O2（2026-11-15）**：配置矩阵**无交集**——S8/16MB **RSS 227–229 / mixed 5.72–6.96**；S8/8MB **RSS 139 / mixed 7.70**；S4/16MB **RSS 138–140 / mixed 8.15–10.0**；`shrink_memory` 后 **56MB**（page cache 可回收）；**5ms + raw 200MB 不可同时成立**。
- **锁修复**：`run` self-lock 误判已修（`preflight(allow_own_lock=True)`）；self-test **8/8 PASS**（含 `run_smoke`）。
- **裁决（2026-11-15，最终）**：独立 Gate 任务理解 200MB 原意并分离 **storage / per-shard / raw hot / cold working set**；**先升级 Stage 1**（storage≤210MB、per-shard≤26MB、raw hot≤230MB、cold≤200MB、Δ5ms），再技术降 Δ（**soft delete/tombstone + 全局 delete 预排序**）；技术不行→**Stage 2 Δ7ms**；都不行→**二次呈裁**。**8 保持 8**（1e7 才 80）；WP-09 同时启动（1e4，不跑 1e6，重活持锁）。
- **Gate R2（2026-11-15）**：OPEN-1 取 **D1=206.85**（D2=292.92 另报）；OPEN-7 钉 **`delta`**（一次 TRUNCATE + ≥5 median；`delta_steady` 仅诊断）；Stage 1 **D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 / Δ5**；Stage 2 **Δ7.5**（3 跑 max 余量）；GL-B 1e5 soft mixed **7.964**；1e6 待门；GL-A depth0 **FAIL** 待续。
- **Gate R3.1（2026-11-15）**：OPEN-1/7 关闭；Stage 1 **215/300/27/235/200/Δ5**；**G-9 router 直测**；soft 1e5 mixed **6.77–7.96**、delete **−59%**；Stage 2 预注册 **Δ8.0**（O-9a）；1e6 待测。
- **WP-09 V3（2026-11-15）**：depth0 **阈值红**（69.06ms）非崩溃；V3 304 写，Δ **68.60/73.59**、P 32.03、f38/tree/crash PASS；仍红；batch pack 待试。
- **1e6 Gate（2026-11-15）**：G-1 **207.2/208.0**、D2 **290/294**、per-shard **26.0**、raw **207–214**、cold **49–56**、G-9 **0%** PASS；Δ soft **8.300/7.334/8.864**、independent **6.580**；Stage 1 Δ5 FAIL；Stage 2 8.0 **borderline**（main 8.300 vs combined 7.817）；**quiet re-run pending**。
- **WP-09 Pack（2026-11-15）**：304→2 CAS 写；best Δ **56.12**、P **25.04**；仍红；pack 回退/GC 红线；选项 accept P/重基线/继续/维持红。
- **安静窗 BLOCKED（2026-11-15）**：6 尝试，3 spawn build **55.6/77.8/76.6s** >35s；3 跑 load-invalid Δ **6.228/6.903/6.721** 不判门；Stage 2 **未判**；需释放主机或 delta-only 预建索引协议。
- **裁决（2026-11-15）**：资源已释放；**跑 3 quiet 1e6，按 Stage 2 8.0 判**；≤8.0 闭合，>8.0 二次呈裁。
- **quiet2（2026-11-15）**：CPU quiet **12.5–19%**，build **52.7–68.7s**；8 跑 mixed **median 5.832**（min 4.10/max 8.33）；D1/D2/G-9 PASS；**BLOCKED(load_window)**；35s 门贴底噪（process CPU 33.9s；历史 25.5–34.75s）；磁盘非瓶颈；待 gate 校准/裁决。
- **裁决（2026-11-15）**：**修订 quiet 门**（CPU pre/post <20% + build ≤70s + disk 非瓶颈；**产品门 Stage 2 8.0 不变**）；接受 8 跑 median **5.832**；**Stage 2 8.0 PASS**；Stage 1 5ms 历史 fail；WP-03 待 Gate 形式化/GL-B 收口。
- **Gate R4.2（2026-11-15）**：quiet 门修订（CPU<20% + build≤70s + disk≥500MB/s；产品门 8.0 不变）；8 跑 median **5.831**、run-max **7.312** → **Stage 2 PASS**；Stage 1 5ms 历史 fail；残差 **COMPACT/LOAD/OPEN-13/15/16**；通道 B **BLOCKED**；GL-B 收口/ledger 更新中。
- **WP-03 已闭合（Stage 2）**：`ledger=closed_stage2`；median 5.831/run-max 7.312；D1 207.211/D2 289.98/per-shard 25.992/raw 207.54/cold 49.72/G-9 PASS；残差 COMPACT/LOAD/OPEN-13/15/16；通道 B BLOCKED；Stage 1 5ms 历史 fail；**WP-07 gate allowed**。
- **W4 + WP-09 继续（2026-11-15）**：GL-A **WP-05（freshness）+ WP-09 续优化（cbor/nodes/tree；不碰 runtime/storage）**；GL-C **WP-07（storage 事务 + HTM1 版本列）**；文件级令牌隔离，重活持锁；1e4/1e5，不跑 1e6。
- **W4 + WP-09 结果（2026-11-15）**：WP-05 1e4/1e5 **100%**（f38 103/37、redteam 14+45）；WP-07 **C-AD-15 PASS**，但 **W-VERIFY-1**（并发持久 MMR 覆盖）入 WP-08；WP-09 **1e4 临界 PASS**（36.87/45.22/34.45/39.77；1e5 61.28）。
- **W5/W6 + GN-004（2026-11-15）**：WP-05/WP-07/WP-09 均 **CAUTION-PASS**；WP-06 实现/独立核验完成（1e5 1.53–1.65s、resume 3/3·9/9、f38 103/37、59/59）；WP-08 **W-VERIFY-1 修复**、G-7/F-2/rename/>4KB/crc32c，C-AD-14 待 WP-06（已返回）。
- **待人类裁**：WP-05 C-AD-8/9/12 归属；WP-07 单写者强制 vs 多写承诺；WP-09 1e4 median vs max/p95。
- **C-AD-14 口径对齐（2026-11-15）**：四锚阈值 = **≤**；现有证据 preempt/slice 标签错位、注入为 `range_query` 代理；C-AD-14 = **`UNDECIDABLE(proxy_scope)`**；GL-C 补测 `preempt_latency` + `slice_wall/files/bytes`，再裁代理。
- **C-AD-14 补测（2026-11-15）**：ref loop preempt p95 **1.28–1.50ms**、slice **0.17–0.21s**、RSS **47–48MB**；real bounded ratio **0.93–0.98**；real full **2.13–2.24 >2.0**；产品无 reconcile/preempt 接线 ⇒ **`UNDECIDABLE(product_wiring)`**。
- **WP-09 pack**：on 36–45ms / off 46.59；retention/GC 债；待裁。
- **追加裁决（2026-11-15）**：**C-AD-14 做产品接线再测**；**WP-09 pack on + WP-08 retention**。
- **追加裁决（2026-11-15）**：**WP-05 严格全修**（authorized_by / DEGRADED→FRESH 五项证据 / drain 精确）；**WP-07 C-AD-19 顺序两实例+锁关闭**（空库 40 / seed 41；关锁 21 red）。
- **WP-05 strict（2026-11-15）**：authorized_by / DEGRADED→FRESH 五项证据 / drain 精确；29 tests；1e4 100%；f38 103/37；独立 40/40；P2 0；待 GN-004 R3/人类。
- **WP-07 C-AD-19（2026-11-15）**：RED **21** / GREEN **40/41** / busy；1e4 10000/10001；F40 6 PASS；不承诺真实多写者；R4 残差；待 GN-004 R3/人类。
- **WP-05/WP-07 R3（2026-11-15）**：WP-05 CAUTION-PASS（B-1 隔离出口授权/flag）；WP-07 CAUTION-PASS（C-AD-19 测试 PASS；O-R3 文本/四锚待修）。
- **R4（2026-11-15）**：WP-05 CAUTION-PASS；B-1 18/18；O-1 armed=false/on_repair clear order；WP-07 CAUTION-PASS；C-AD-19 文本/四锚已修；O-R4-1/2 文本待。
- **WP-05 O-1（2026-11-15）**：on_repair transition-first；armed=false 测试；46 tests；f38 103/37；独立 67；契约前提；R5 待审。
- **WP-05 R5（2026-11-15）**：O-1 **PASS**；clear-order/armed=false；46 tests；1e4/f38/独立 67；待 LAND-VERIFY/LAND-GN004/人类 [V]。
- **LAND-VERIFY（2026-11-15）**：可交 LAND-GN004/人类 [V] 作落地包审查；**不可宣称全包闭合**；BLK-1..7；C-AD-14 provisional；无 HARD 假闭合。
- **用户裁决（2026-11-15）**：**C-AD-14 during = 产品 I/O**；**WP-04 桥接线 / WP-06 生产接线 / WP-08 场景压测（两 subagent 发散 + 脚本）/ MDLT 必补**；**端到端才闭合**；最终 = 文档同步 + LAND-GN004 + [V]。
- **端到端接线（2026-11-16）**：WP-04 桥接线（消费函数体级）、WP-06 生产接线完成；场景 A 52/B 40；**MDLT `BLOCKED(no_dev_instance)`**；需 offset 58 + R1 模型 ID。
- **场景 P0（2026-11-16）**：**18 PASS / 2 FAIL / 2 UNDECIDABLE**；A-C02 `lock_status.result` 空；B-REC-01 缺预算回退字段；A-B07 断连/replay；B-HOM-01 closure preflight；MDLT 授权 offset 58；R1 **`deepseek-flash`**。
- **P0 修复/MDLT（2026-11-16）**：A-C02/B-REC-01/B-HOM-01 产品修复；B-HOM-01 runtime 接线待；P0 重跑待；**MDLT `BLOCKED(model_unavailable)`**（UI 仅 v4-flash/v4-pro；deepseek-flash 在内核 builtin 未启用）。
- **P0 复跑/MDLT waiver（2026-11-16）**：P0 **20 PASS/0 FAIL/1 UNDECIDABLE（A-B07）**；B-REC-01/B-HOM-01 PASS；`closure_preflight` runtime 已接；**MDLT 本轮 `deepseek-v4-flash`（人类豁免，仅本轮；v47 `deepseek-flash` 仍标准）**。
- **MDLT PASS（2026-11-16）**：dev-58 co-tenant；session `ses_e1c4c84a7ffeqpslt3t3LpdYFO`；`deepseek-v4-flash`（本轮豁免）；user/assistant/事件/UI/独立 PASS；attempt1 UNDECIDABLE（co-tenant 重启）。
- **LAND-VERIFY 更新（2026-11-16）**：WP-04/06 PASS；WP-08 20/0/1；MDLT PASS；BLK-8 bridge hash mismatch；BLK-9 B-HOM 9/1 D-T4；BLK-6 doc drift；可交 LAND-GN004/[V] 但不可全包闭合。
- **BLK-8/9（2026-11-16）**：**BLK-8 PASS**（当前 bridge `15C12BD5`）；**BLK-9 PASS**（当前码 f38 103/37 全绿；`test_a_rto` 薄余量 D-T4）。
- **C-AD-14 产品接线（2026-11-15）**：preempt **0.62–0.69ms**、slice **24–27ms**、RSS **82–102MB**；ratio **I/O 0.93–1.07**、**CPU-spin 2.06–2.64**；**during 待裁**。
- **WP-08 GC/pack/fs**：`CUI-E-226` fixed；pack chain **max3**；fs retired；f38 103/37；F40 13/13。
- **GN-004 R2（2026-11-15）**：WP-05/07/08 CAUTION-PASS；WP-09 CAUTION-PASS + **SB-B**（当前 pack 73.94/76.19 >50，retention `_pack_chain_depth` O(chain)）。
- **WP-09 O(1)（2026-11-15）**：pack **5/5 ≤50**（38.95–49.60）；V3 **>50**；cache off **>50**；root 不变；f38 103/37；**GN-004 R3 待审**。
- **GN-004 R3（2026-11-15）**：WP-09 **CAUTION-PASS**；SB-B 消；5/5 ≤50；V3/cache-off 红；`can_close=false`（台账/checklist/补偿/f38/human）。
- **WP-09 机械收口（2026-11-15）**：ledger 3/6、provenance O(1)、旧变更档 `已完成`；f38 103/37；crash 1000/1000；1e4 pack median **47.55**（1/6>50）；R3 5/5；`can_close=false`（GN-004 汇总/人类 [V]）。
- **下一步**：WP-05 P2 / WP-07 C-AD-19 待裁；C-AD-14 产品 I/O 暂记 provisional。
- **O-1/O-2**（tasks/note 落后于 F-7）已由主线程修正：`tasks.md §2.1/§4` 改为 6 波；R-1/R-2/R-3/R-11 已更新；§6.2 F-7/F-8 已改为已补齐。
- **旧态保留**：§2 表为 14:20 结项快照，最新状态以本节为准；不把「草案 + GN-004 CAUTION-PASS」写成「契约已冻结」。

---

## 14. LAND 状态（2026-11-16）

- 全包可交 LAND-GN004/[V] 作落地包审查；**不可宣称全包闭合**。
- 已收口：BLK-9（f38 103/37 全绿；D-T4）；MDLT PASS（v4-flash waiver 仅本轮）；P0 **20/0/1**；WP-01..09 已执行（LAND 审查完成（[V] 已接受））。
- **C-AD-14 裁决**：`during = 产品 I/O`（人类 **2026-11-16** 确认；SOFT_BLOCK 以本裁决关闭）；preempt p95 0.62–0.69ms / slice 24–27ms / RSS 82–102MB / ratio I/O 0.93–1.07；**CPU-spin 2.06–2.64 为接受残差**（[V] 显式接受）。
- **BLK-8 当前 PASS**：`15EA17B3` 4/4 + HSG 12；F40 4/4；独立 4/4；WP-04 区 hash 不变（上轮 `15C12BD5`；原始 `C056AE61`）。
- **P0 当前码 20/0/1**：`all_current=true`；generated_at 11:29:43；A-B07 仍 UNDECIDABLE。
- 残余：A-B07；WP-08 8态/G-7/GC/R4；WP-09 0.40/1e5；通道 B 全 UI 后置；1e6/1e8。
- `.trae/specs` 现行状态见 `checklist.md §11` / `tasks.md §7`；BLK-6 group package 已同步。
- **LAND-GN004 R2（2026-11-16）**：**CAUTION-PASS**；C-AD-14 人类 2026-11-16 确认；BLK-8 当前 `15EA17B3` PASS；P0 当前码 20/0/1；BLK-6 已清；可 [V] 但不可全包闭合。
- **最终收口（2026-11-16）**：BLK-8 当前 `15EA17B3` **PASS**；P0 当前码 **20/0/1**；**C-AD-14 人类 2026-11-16 确认 product I/O**；LAND-GN004 R2 **CAUTION-PASS**；**人类 [V] 已接受（带残差）；LAND-G2 = done；current-note 已同步**；不宣称全包闭合。
