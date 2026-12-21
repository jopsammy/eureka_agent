# GN-004 独立审查 · WP-07 C-AD-19 R4（窄复审：文本 / 注册）

- 日期：2026-11-16
- 审查角色：GN-004 独立审查（无知之幕；非实现者、非探针作者、非组 lead）
- 触发类型：窄复审（仅审 **C-AD-19 文本 / 注册 / 四锚传播**；不出产品 PASS/FAIL、不宣称闭合）
- 仪器判定（O1）：审查对象 = **C-AD-19 的注册文本 + 四锚传播 + 组包状态一致性**（landing/GL_C/WP07 组包 + `.trae/documents` 变更档 + 四锚 C-AD-19 段）；证据文件（results/verify/evidence_f40）与产品源码作为**基线/取证**读取，非审查对象本体 → **不加载** `G3-gn004-eurekaspec-review`（与 R3 同口径）。
- 写面：仅 `test_reports/f37/drift/anchor-discovery/gn004/WP07_R4/**`；**未修改产品、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`**。
- 价值方向（P0/SC-1）：人类裁决 = 「C-AD-19 = **顺序两实例 + 锁关闭反事实**；空库 40 / seed 41；关锁旧覆盖 21 RED；开锁 reload 40/41；第二写者 busy；**不承诺真实并发多写者**」。全程以此作方向罗盘——**未见方向漂移**，未见以低成本最低合规替代真实变化。

---

## 0. 结论（先行）

**警示放行（CAUTION-PASS）／HARD = 0／SOFT_BLOCK = 0。**（附 3 项观察，见 §3）

- **O-R3-1..6 实质闭合（以注册文本 + spec §13.5 为准）**：悬空证据名已删、注册 §0 证据指针**真实存在**；RED 前置「A/B 均先 open 后写」、GREEN 承重「RED↔CONTROL（仅 reload 开关）」、读侧/顺序前提「A close 后 B open；构造即取写锁、第二实例含读者也 busy」均已写入注册正文与 spec §13.5；组包 ledger/RESULTS/CLOSEOUT 的 O-R3-5 矛盾已加限定。
- **数值/证据链可采信（限 C-AD-19 定义范围）**：GREEN 40/41、RED 21（rows 41）、CONTROL 41、BUSY `IDX-E-BUSY`/`CUI-E-206`、1e4 10000/10001、F40 6/6、独立核验逐一一致、产品哈希+mtime 未变——均有实体证据，我方逐文件核对无矛盾。
- **未发现假闭合**：checklist C-AD-19 状态为「**PASS（判据；GN-004 R3 CAUTION-PASS；待四锚/人类 [V]）**」——带 GN-004/人类限定，非整体闭合；spec §13.5 明写「本四锚本身不产生任何 PASS」；独立核验 `product_pass_fail=NOT_JUDGED_BY_LEAF_V`。
- **残留为 traceability / 状态同步级观察，非阻断**：checklist 行是**缩写版**合入（未携带 A/B-both-open / GREEN 承重 / 读侧前提，证据列非可解析路径）；tasks L62 状态「四锚待修」滞后于实际已补。

> 一句话可复述：**C-AD-19 的数值、root、busy、F40、独立一致、产品未改都可采信；O-R3 文本/注册问题在注册正文与 spec §13.5 已实质修好、组包矛盾已消；遗留的是 checklist 行合入偏简与 tasks 状态滞后两项一致性观察，故只能警示放行、不得写 C-AD-19 已闭合（仍待人类 [V]）。**

---

## 1. 审查对象与读取实体（原文，非摘要）

### 1.1 审查对象
- 注册/结果：`landing/GL_C/WP07/{C_AD_19_REGISTRATION.md, C_AD_19_RESULT.md, RESULTS.md, GL_C_WP07_CLOSEOUT.md, ledger.json}` 全量
- 组包基线：`WP07_OBSERVATIONS_DISPOSITION.md`、`GL_C_WP07_LOCK_ADDENDUM.md`、`GL_C_WP07_GROUP_CONTRACT.md`、`LOCK_ROUND.md` 全量
- 变更档：`.trae/documents/20261115_模块14_CAD19_验证与注册.md` 全量
- 四锚 C-AD-19 段：`.trae/specs/f37-anchor-discovery/{checklist.md L21-50; spec.md §13.5 L476-491; topology.md §10.5/§10.6 L478-509; tasks.md L55-69/L158-198}`
- 前轮基线：`gn004/WP07_R3/GN004_WP07_R3_REVIEW.md` 全量（承其 O-R3-1..6）

### 1.2 取证读取（实体证据，非采信自述）
| 文件 | 读取内容 | 关键核对 |
|---|---|---|
| `impl/wp07/cad19/results_{GREEN_EMPTY,GREEN_SEED,RED_OLD,CONTROL_RELOAD,BUSY,SCALE_1E4}.json` | 全量 | leaf/rows/api/root/red_first/selfcheck |
| `impl/wp07/cad19/verify/independent_result.json` | 全量 | 六案独立数字 vs Leaf-T；codefacts；dt3；product_unchanged |
| `impl/wp07/cad19/verify/VERIFY_CAD19.md` | 全量 | 独立方法 / RED 非恒真 / 反 D-T / 器械假红保留 |
| `impl/wp07/cad19/evidence_f40/run_all_final/{summary.json,adapter.log}` + 抽样 `orphans.json` | 全量/抽样 | counts PASS 6、exit 0、orphans=[] |
| `impl/wp07/cad19/verify/evidence/{matrix,meta,meta2}/summary.json` | counts | matrix PASS6；meta PASS1/FAIL1（首败保留）；meta2 PASS2 |
| `impl/wp07/cad19/probe_cad19.py` | L294-363 / L472-631 / 结构 grep | GREEN 顺序 A→close→B；RED/CONTROL 共用 helper 仅 reload 开关 |
| 产品（只读）`u0_anchor_index.py` L90-169/L919-995/L1270-1620；`storage.py` L143-198/L290-479 | 区段 | 锁/事务/_reload_mmr 调用位置 |

> 说明：本 R4 为**文本/注册窄复审**，未重跑测试（R3 已复跑 GREEN_EMPTY/RED_OLD 复现 40/21）。证据数字以实体 JSON 逐文件核对；产品行为以源码 file:line 独立定位。

---

## 2. 核心证据（逐项对 13 条件 / 逐条对 O-R3）

### 2.1 O-R3-1 证据指针实际存在（EC-3 / SC-3）— 实质闭合（注册层）
- `C_AD_19_REGISTRATION.md §0`：明写「旧文本 `two_instance_40_41.json` 为**悬空指针，已删除**」，改指实际路径。
- 独立 glob 验证：`test_reports/f37/drift/anchor-discovery` 下 `two_instance_40_41*` = **0 命中（确已删除）**。
- 实际证据指针**逐一存在**：`results_*.json`（6 个，均存在非空）、`evidence_f40/run_all_final/**`（存在，summary+adapter.log+六案九件套）、`verify/{VERIFY_CAD19.md, independent_result.json, out/*.json}`（out 下 11 个 JSON 均在）。
- **残留（见 O-R4-1）**：checklist 行「独立证据」列仍写「WP-07/08 两实例+锁关闭」，非 table header 要求的「真实路径」。R3 要求「checklist 证据列补路径」**未在 checklist 字面落实**（但注册正文路径真实存在）。

### 2.2 O-R3-2 RED 前置「A/B 均先 open 后写」（HC-2 / SC-2）— 实质闭合
- 注册 `§1`/`§4`：明写 RED_OLD = 「lock off + reload off；seed 1；**A、B 均先 `open()`（同一 base）后写**」。
- spec §13.5（L487）：「lock off+reload off（**A/B 均先 open**）seed=21（RED）」。
- 代码事实：`probe_cad19.py:511-512` 先 `a=open; b=open`，`:516/:518` 才 `a.apply_changes`/`b.apply_changes`；结果 `results_RED_OLD.json.selfcheck.both_open_before_write=true`；独立 `independent_result.json.cases.RED_OLD.selfcheck.both_open_before_write=true`。
- **残留（见 O-R4-1）**：checklist 行断言缩写为「关锁旧覆盖 21 红」，未写 both-open 前置。

### 2.3 O-R3-4 GREEN 承重 = RED↔CONTROL（HC-1 / P4）— 实质闭合
- 注册 `§1`：「**GREEN 单独不证明 reload**……reload 的承重证据是 **RED↔CONTROL（仅 reload 开关）21 vs 41**」；spec §13.5「CONTROL，GREEN 承重」；topology §10.6（L503）「GREEN 承重 = RED↔CONTROL（仅 reload 开关）」。
- 代码事实：RED_OLD（`reload_off=True`）与 CONTROL_RELOAD（`reload_off=False`）**共用同一 helper** `_seeded_then_two_open(d,seed,A,B,reload_off=…)`（`probe_cad19.py:472-547`），同 seed、同 A20/B20、同「A/B 先 open 后写」、同 lock-off，**唯一差异 = reload 开关** → `results_RED_OLD.leaf=21` vs `results_CONTROL_RELOAD.leaf=41`。独立 `red_non_tautology.confirmed=true`。

### 2.4 O-R3-5 组包矛盾修正（HC-3 / SC-3 / EC-6）— 已闭合
- `RESULTS.md`（L3-6）、`GL_C_WP07_CLOSEOUT.md`（L3-6）、`GL_C_WP07_LOCK_ADDENDUM`/`GROUP_CONTRACT §8` 均加 **O-R3-5 后加修正注**：W-VERIFY-1 已由 WP-08 `_reload_mmr` 修复（验收=C-AD-19）；C-AD-15「无静默丢写」作用域=**CAS 调用方 + 单写者（开锁）**，非无条件、不承诺多写者；原文保留不改（可回溯）。
- `ledger.json`：`residuals[W-VERIFY-1].severity="fixed"`、`cad19_round.o_r3_correction` 逐项登记；`latest_round` 亦带 scope。
- 结论：旧「W-VERIFY-1 open / 无条件无静默丢写」与新增 `cad19_round` 并存的矛盾**已消**（均加限定）。

### 2.5 O-R3-6 读侧/顺序前提（EC-2 / HC-3）— 实质闭合
- 注册 `§1`：「`ShardedIndex` 构造即取写锁，因此首写者存活期间**第二实例（含被当作'读者'的实例）也会 `IDX-E-BUSY`**——本判据不提供'只读并发实例'」；「GREEN 的『顺序』= **A 写完并 `close()` 后 B 才 `open()`**」。
- spec §13.5「开锁+reload（**A close 后 B open**）」；topology §10.5「顺序两实例（**A close 后 B open**）」。
- 产品事实（独立定位）：`u0_anchor_index.py:940` `self._writer_lock = self._acquire_writer_lock()` 在 `__init__` 内（:922 起），⇒ 任何第二 `ShardedIndex`（含只读用途）构造即 busy。与 `results_BUSY.index_busy_code=IDX-E-BUSY` 一致。

### 2.6 数值 / root / busy / F40 / 独立一致（HC-1 / EC-3）— 可采信
| case | results_*.json（实读） | independent_result.json | 一致 |
|---|---|---|---|
| GREEN_EMPTY | leaf 40 / rows 40 / api 40 / root `…f02900`=replay | 40/40/40 同 root | ✅ |
| GREEN_SEED | 41/41/41 / root `…b9253c`=replay | 41/41/41 同 root | ✅ |
| RED_OLD | leaf 21 / rows 41 / delta 20 | 21/41/41/delta20 | ✅ |
| CONTROL_RELOAD | 41/41 / delta 40 | 41/41/41/delta40 | ✅ |
| BUSY | `IDX-E-BUSY`/`CUI-E-206`+reopen ok | 同 | ✅ |
| SCALE_1E4 | 空 10000 / seed 10001（8 片逐片叶=行） | 同 | ✅ |

- F40（测试叶）：`run_id=20261116T035833Z_13116`，`PASS=6/FAIL=0/BLOCKED=0/UNDECIDABLE=0/STALL=0/TIMEOUT=0`，`exit=0`，`wall_actual_total=4.232s`，抽样 `orphans=[]`，`no_window=true`。
- 独立核验 F40：matrix `PASS=6`；首次 meta `PASS1/FAIL1`（CODEFACTS 器械假红**保留未覆盖**）、修正 meta2 `PASS=2`——**诚实自报**。
- 产品未改：`independent_result.product_unchanged`（两文件 sha256+mtime_ns+size before==now）；我方读源码 file:line 与 codefacts 全同（`_WriterFileLock` index:125/storage:143；`_acquire_writer_lock` index:975/storage:296；`IDX_E_BUSY` :96；`CUI-E-206` :297/:304/:330/:449/:472；`_reload_mmr` :1275；`_flush_shard` 内调用 :1544；`delete` 内调用 :1606；`BEGIN IMMEDIATE` storage:445）。
- W-VERIFY-1 修复真实：`_reload_mmr` 在 `_write_txn` 内、append 前调用（index L1544 in `_flush_shard` / L1606 in `delete`）——与「WP-08 单片修复」声明一致。

### 2.7 四锚 C-AD-19 已注册 + 状态限定（HC-3 / SC-3）— 已注册、带限定（附清单缩写观察）
- checklist L49：**有 C-AD-19 行**；状态=「**PASS（判据；GN-004 R3 CAUTION-PASS；待四锚/人类 [V]）**」——带 GN-004/人类限定 ✅。
- spec §13.5 L487：**有 C-AD-19 行**，含 A close 后 B open / A/B 均先 open / GREEN 承重 / 不承诺多写者 / R4 残差 ✅。
- topology §10.5 L487 + §10.6 L503：**均有 C-AD-19**，含顺序前提 / GREEN 承重 / R4 / 证据落点 `impl/wp07/cad19/**` ✅。
- tasks L62：**判据列表含 C-AD-19** ✅；但状态列（见 O-R4-2）滞后。
- 四锚 mtime：checklist 12:43:48 / spec 13:09:45 / topology 13:10:17 / tasks 13:09:27——**均晚于 R3（12:38 本地）**，确为 R3 后补行。

### 2.8 是否假闭合 / 自审替代（SC-3 / EC-3 / EC-5）— 未发现假闭合
- checklist L5「本文件不产生任何 PASS」与 L49「PASS（判据；…待四锚/人类 [V]）」并存：L49 已限定为「判据级、待人类 [V]」，非文件级闭合声明（口径可读，附观察）。
- spec §13.5 L489「本四锚本身不产生任何 PASS」；独立 `NOT_JUDGED_BY_LEAF_V`；GL-C `C_AD_19_RESULT` 性质=测试/证据；均未自扮 GN-004。
- 承重证据文件均存在且非空、测试输出与声明一致 ⇒ 不支持 SB-B（假闭合证据）。

---

## 3. 观察项（须修正/建议，不打断；附条件映射）

| ID | 观察项 | 条件 | 实体证据 | 建议 |
|---|---|---|---|---|
| **O-R4-1** | **checklist C-AD-19 行为缩写合入**：断言列未带「A close 后 B open」「A/B 均先 open 后写」「GREEN 承重=RED↔CONTROL」「构造即取写锁/无只读并发实例」「R4 残差」，且「独立证据」列（header 要求「真实路径」）写「WP-07/08 两实例+锁关闭」——**非可解析路径**。注册 §2.1 提供的「最终可复制合入文本」含上述全部，但 checklist 实际行未逐字合入（spec §13.5 已含全量）。 | HC-3, EC-3, SC-3 | `checklist.md:49`（对比 `C_AD_19_REGISTRATION.md §2.1`）；`checklist.md:23` header；`spec.md:487` | 主线程按注册 §2.1 将 checklist 行对齐（补 both-open / GREEN 承重 / 读侧 / R4 + 可解析证据路径），或在断言列注明「详见 spec §13.5 + `impl/wp07/cad19/**`」 |
| **O-R4-2** | **tasks L62 状态滞后**：状态列仍「…O-R3 文本/四锚待修；待 R4」，但四锚（spec/topology/checklist）C-AD-19 已补（mtime 12:43–13:10）。「四锚待修」已不确切。 | HC-3, EC-3 | `tasks.md:62`；四锚 mtime | R4 结论落定后，主线程把 L62 更新为「C-AD-19 四锚已补；R4 CAUTION-PASS；待人类 [V]」，去除「四锚待修」 |
| **O-R4-3** | **C-AD-15 断言标题仍「多写者零静默丢写」未内联 scope**：checklist L46 / spec L483 标题为「多写者零静默丢写：accepted==applied+explicitly_rejected」；scope（CAS 调用方 + 单写者，不承诺多写者）载于 C-AD-19 行 / 注册 §3 / 组包 O-R3-5 注，但 C-AD-15 标题本身未内联限定。（承 R3 §137 的 R2 遗留） | SC-3, EC-6 | `checklist.md:46`；`spec.md:483`；`C_AD_19_REGISTRATION.md §3` | 建议在 C-AD-15 标题补「（单写者 + CAS 作用域；不承诺多写者）」，避免被读成无条件多写者承诺 |

> 三项均为**文本一致性/可追溯性**级观察，不改变 C-AD-19 数值结论、不构成假闭合、不涉及方向漂移。

---

## 4. 结论等级

**警示放行（CAUTION-PASS）。**
- **HARD 阻断 = 0**：强制结构齐全（注册/结果/台账/证据/独立核验/四锚行均存在且实体可读）；无确认假闭合；未绕过预定义闭合信号（raw sqlite 真值 + F40 + 独立 harness）。
- **SOFT_BLOCK = 0**：
  - SB-A 方向偏离：未触发——始终在「顺序两实例 + 锁关闭反事实 + 不承诺多写者」轨道；
  - SB-B 假闭合证据：未触发——承重实体文件存在且非空，输出与声明一致；O-R4-1 是 checklist 合入偏简，承重证据（results/verify/evidence_f40）本身完整存在；
  - SB-C 批量模板化：未触发——无 `[V]` 模板化确认记录。
- 三值：**证据层 = 已闭合（限 C-AD-19 定义范围）；注册正文/spec §13.5 = 已补；checklist 行合入 / tasks 状态 = 未完全收口（观察项）；真实并发多写者 / 1e6 / delete 路径 = 未覆盖且已明示不承诺（不可判定，非绿）**。

---

## 5. 未独立验证项（不得伪装为已证伪）

1. **未重跑测试**：本 R4 为文本/注册窄复审，未复跑六案（R3 已复跑 GREEN_EMPTY/RED_OLD 复现 40/21）。数字以实体 `results_*.json` + `independent_result.json` + F40 summary 逐文件核对为准。
2. **产品两文件未逐行通读**：仅读锁/事务/`_reload_mmr`/open-close/`_flush_shard`/`delete` 区段（`u0_anchor_index.py` 其余大段与 `storage.py` 其余区段未逐行）；结论覆盖这些区段。
3. **root 等价仅对 GREEN 两案**：RED/CONTROL 记录 leaf/rows 不断言 root；未用外部 RFC6962 参考实现对拍 `_fold_peaks`/`_global_root`。
4. **delete / 软删 / 多片 root 两实例路径未覆盖**：C-AD-19 为 insert-only；`delete` 内 `_reload_mmr`(:1606) 未被两实例 case 覆盖。
5. **真实并发多写者 / 跨进程 / 跨库 2PC（R4）/ 1e5+ / SMB-NFS 锁语义**：未测，且判据明确不承诺（不可判定，非绿）。
6. **checklist 证据列是否属「按本表惯例的缩写」**：C-AD-15 等行亦用描述式来源；O-R4-1 以此为观察（非硬阻断）。
7. **本审查自身 task_id**：由拉起方从 `task` 工具结果逐字捕获（GN-004 会话内不自报、不伪造）。

---

## 6. 后续动作

**对主线程（文本/状态，不改产品）**
1. **O-R4-1**：将 checklist C-AD-19 行对齐注册 §2.1「最终合入文本」（补 A close 后 B open / A/B 均先 open / GREEN 承重 / 构造即取写锁 / R4 + 可解析证据路径），或断言列注明「详见 spec §13.5 + `impl/wp07/cad19/**`」。
2. **O-R4-2**：R4 落定后更新 tasks L62 状态，去除「四锚待修」。
3. **O-R4-3**（建议）：C-AD-15 标题补内联 scope（单写者 + CAS；不承诺多写者）。

**对人类（价值判断 / 验收）**
4. 可采信：C-AD-19 数值矩阵（空库 40 / seed 41 / RED 21 / CONTROL 41 / busy / 1e4 10000-10001）、root 等价、行真值、F40 6/6、独立一致、产品未改、W-VERIFY-1 修复真实。
5. 不可据此宣称：真实并发多写者下 root/MMR 安全、跨片 2PC（R4）、**C-AD-19 已闭合**（四锚 checklist 行/tasks 状态未完全收口，且仍待人类 [V]）。
6. 需裁决：C-AD-19 注册口径（顺序两实例 + 锁关闭反事实）是否接受为验收范围；接受后仍需人类 [V]。

**复审**：完成 O-R4-1/2 的文本/状态同步后，仅需一次更窄文字复审（无需重跑）；若产品任何改动，须按 R3 §1.3 重新取证。

---

## 7. 条件映射汇总

| 条件 | 本次对应 |
|---|---|
| HC-1 目的闭合 | 40/41/21/10000/10001+busy 与判据对上；GREEN 承重已在注册/spec/topology 澄清 |
| HC-2 检查点分解 | 六 case 分解正确；RED both-open 前置在注册/spec/代码属实（checklist 缩写见 O-R4-1） |
| HC-3 状态传递 | 四锚已补 C-AD-19；checklist 行偏简（O-R4-1）、tasks 状态滞后（O-R4-2） |
| SC-1 价值闭合 | 方向未漂移；与人类裁决一致 |
| SC-2 顺序约束 | A close 后 B open（GREEN）/ A/B 先 open（RED）代码属实 |
| SC-3 未闭合标记 | 多写者/R4/1e6 显式不承诺；checklist PASS 带 GN-004/人类限定 |
| EC-1 恢复回滚 | 纯测试/证据，删除探针即回滚；无产品回退 |
| EC-2 隔离边界 | 锁只约束协作写者；ShardedIndex 读者亦被 busy（O-R3-6 已入注册/spec） |
| EC-3 独立评测 | 独立叶另写 harness+raw sqlite 真值；checklist 证据列非路径（O-R4-1） |
| EC-4 指令遵循补偿 | 未改 WAL/NORMAL/public schema；monkeypatch finally 恢复（自检 restored） |
| EC-5 能力缺失升级 | 未跑项均明示；R4 未写成已解 |
| EC-6 机向人解释 | 注册/结果可读；组包矛盾已消；C-AD-15 标题 scope 未内联（O-R4-3） |
| EC-7 机向人请示 | GL-C 不写 `.trae/specs`，交主线程；未自裁范围，正确 |

---

## 8. task_id（不伪造）

- 本审查会话自身 `task_id`：**由拉起方从 `task` 工具返回结果逐字捕获**（GN-004 会话内不可自报；不伪造；按 `rules-7-a` §二/§三处理）。
- 被审查叶（原文核对一致，未改）：
  - 测试叶 Leaf-T：`ses_e1d824984ffefLzAYhh6wK6cgI`
  - 独立核验 Leaf-V：`ses_e1d7ce633ffeLEaLJmVz2fBqCC`
- 取证运行：测试叶 F40 `run_id=20261116T035833Z_13116`；独立 matrix `20261116T040737Z_25188`（见 verify/evidence）。
