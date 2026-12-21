# GN-004 独立审查 · WP-09（Δ100 优化，Pack 默认 on）

> 审查角色：GN-004 独立审查叶（无知之幕）；只读产品/只写本目录。
> 日期：2026-11-15。
> 审查对象：WP-09 交付与证据全集（非 eureka spec 规划产物本身；tasks.md 仅作基线读）。
> 结论等级：**警示放行（CAUTION-PASS）**；无 HARD 阻断、无 SOFT_BLOCK；3 项观察需人类 [V] 裁决、1 项台账缺口需修正。
> **不宣称 WP-09 已闭合**；闭合仍归人类。

---

## 1. 审查对象

- 阶段：f37-anchor-discovery · W3 · WP-09（L1/W3，GL-A 主持），Δ100 端到端 tree/checkpoint 优化，字面目标 1e4 Δ100 ≤50ms。
- 交付：
  - 结果/收口：`landing/GL_A/WP09/{RESULTS_FINAL_20261115.md, CLOSEOUT_FINAL_20261115.md, ledger.json}`
  - 独立核验：`verify/VERIFY_REPORT_FINAL_PACK.md` + `verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/**`
  - 变更档：`.trae/documents/20261113_模块14_WP09_Delta100优化.md`
  - 产品（只读）：`cui/root/tree.py`、`cui/root/nodes.py`、`cui/cbor.py`、`cui/core/checkpoint.py`、`cui/core/runtime.py`

## 2. 读取实体（独立读取，非执行者摘要）

**文档（全文读）**
- `landing/GL_A/WP09/RESULTS_FINAL_20261115.md`（44 行）
- `landing/GL_A/WP09/CLOSEOUT_FINAL_20261115.md`（54 行）
- `landing/GL_A/WP09/ledger.json`（77 行）
- `.trae/documents/20261113_模块14_WP09_Delta100优化.md`（204 行）
- `verify/VERIFY_REPORT_FINAL_PACK.md`（201 行）
- `.trae/specs/f37-anchor-discovery/tasks.md` WP-09 段（§2 表、§2.5、§3.2 台账）
- `public/schema/anchor/shard_manifest.schema.json`（校验 root_hash 契约语义）

**运行信号（逐条读原文 JSON/log）**
- `A_pack_delta_v2/{delta_f_pack_default, delta_f_v3_retraction, delta_f_legacy_ablation}/stdout.log`
- `E_pack_repeat/{delta_f_pack_default_r2, _r3}/stdout.log`
- `D_regression/{delta_p, baseline_1e4, f38_regression, crash_green, redteam_aoss05}/stdout.log`
- `C_contracts/{l1_tree_contract, l1_vector_contract, l1_canonical_parity, l1_pack_rollback}/stdout.log`
- `B_n1e5/n1e5_light/stdout.log`；各 case `result.json`（status/exit/wall/orphans=[]）
- `evidence/runs/20261115_wp09_pack_default/delta_f_pack_default/stdout.log`（GL-A 单跑 36.87）
- `evidence/followup_20261115/{ab_summary.json, component_ab.json, n1e5_pack.json, pack_rollback_before_RED.txt, pack_rollback_after_GREEN.txt, adapter/summary.json}`

**代码/取证（只读）**
- `tree.py` L51–140（4 个默认 flag）、L401–455（`_write_pack`/`_materialize_packed_nodes`/`_load_pack` 头）
- `nodes.py` `RootNode` v4 字段（`node_pack_oids`/`shard_vector_oid`/format 1–4 校验）
- `evidence/followup_20261115/{before,after}` 的 tree/nodes/cbor 差异（git diff --no-index）
- mtime 核对（tree 22:30:31 / nodes 22:11:50 / cbor 11-14 05:17 / runtime 22:08:21 / checkpoint 18:09 / storage；tests 2026-11-04）
- `git status`（`cui/` 全树 `??`）；`public/**` mtime（无 11-15 写入）

## 3. 核心证据（每项标注条件编号）

### 3.1 目标数值复核（逐样本原文，非摘要）

| 运行 | 6/3 轮样本(ms) | 中位 | 判据 | 条件 |
|---|---|---|---|---|
| L4 A（pack 默认） | 59.91, 52.81, 39.18, 40.07, 39.75, 50.37 | **45.2163** | ≤50 临界 PASS | HC-1 |
| L4 r2（pack 默认） | 34.80, 34.02, 34.10, 31.87, 35.55, 36.41 | **34.4528** | ≤50 PASS | HC-1 |
| L4 r3（pack 默认） | 37.51, 39.92, 41.05, 34.04, 55.57, 39.62 | **39.7699** | ≤50 PASS | HC-1 |
| GL-A 单跑（pack 默认） | 38.28, 33.74, 37.16, 34.00, 36.57, 57.44 | **36.8678** | ≤50 PASS（实现侧，非 L4） | HC-1 |
| `NODE_PACK=0`（v3） | 60.52, 42.46, 42.37, 48.06, 45.12, 50.77 | **46.5932** | 功能 PASS（fmt3/packs0/entries 10000） | EC-1 |
| `COMPACT=0`（legacy 消融） | 171.85, 112.40, 112.06 | **112.4036** | >50 RED 成立 | EC-3 |
| Δ100 P | 15.22, 22.38, 21.50, 15.09, 18.33 | **18.3252** | ≤50 PASS | HC-1 |
| 1e4 baseline | — | **3.0106s** | ≤30s PASS | HC-1 |
| 读回 | journal/tree/reverse 10000×3 | — | PASS | HC-2 |
| crash（真 kill） | pid 12244 alive_after=false rc=1 | 1000/1000 seq=1 | integrity=ok PASS | EC-1 |
| f38 | `103 passed, 37 subtests` | — | PASS（tests mtime 2026-11-04 未改） | EC-3 |
| redteam | `14 passed, 45 subtests` | — | A-OSS-05 无红 | EC-3 |
| tree/vector/canonical/pack-rollback | 全 PASS；canonical 2025/0 | — | PASS | HC-1 |
| 1e5 轻量 | 88.77, 55.42, 61.28 | **61.2802** | 非 1e4 目标（记录） | SC-3 |

> 数值与 `RESULTS_FINAL`/`ledger.json` 声明**逐项吻合**（无篡改迹象）。

### 3.2 临界性与判据口径（关键观察）

- **合并全部独立运行，存在多个 >50ms 样本**：A 轮 59.91/52.81、r3 轮 55.57、GL-A 轮 57.44。四个「头部中位」（45.22/34.45/39.77/36.87）中，只有 r2 全样本 <50。**中位口径 PASS，但 max/p90 口径会红**。
- 「6 轮中位 ≤50ms」的**测量统计口径未在 checklist 预定义为硬闭合信号**（tasks.md 仅写「1e4 Δ100 字面 ≤50ms」，spec/checklist 未钉 median vs max/p95）。→ **条件 HC-1 / P4（闭合信号预定义）** ：数量门槛已定义，统计形态未预定义。
- 探针原文确认 `THRESHOLD_MS=50.0`、`ROUNDS=6`、`median<=50.0`、**未放宽/未硬编码跳过**（probe L75/76/608）。→ 判据非恒真、有区分力（legacy 112.4 可红）。
- **结论**：此为**真实但临界、负载敏感**的通过；是否接受「中位口径」属**契约口径/人类裁决**，报告已显式交人（`VERIFY_REPORT_FINAL_PACK §7`）——**未自行放宽、未假闭合**。

### 3.3 红先证 / 回退 / 隔离（EC-1 / EC-2 / EC-3）

- **RED 先证成立**：`COMPACT=0` 消融 112.4ms >50（同判据可红）；pack rollback **先 FAIL `CUI-E-202 cas miss` → 修复后 PASS**（`pack_rollback_before_RED.txt`/`after_GREEN.txt`）；篡改前控制臂 verify ok（`control_verify_ok_before_tamper=true`）后注入判红（tamper/missing pack/missing node 全红）。→ 判据有区分力，非恒绿。
- **回退自包含**：v4→v3 `_materialize_packed_nodes` 将 packed 节点物化回 CAS（tree.py L437–452）；独立 fresh-view restart 后 v3 root entries 10000 / verify ok / fmt3 / packs0。→ EC-1 通过。
- **隔离**：`CUI_TREE_COMPACT`/`SHARD_VECTOR`/`NODE_PACK`/`SHALLOW_BUCKET` 四 flag 默认值经代码核对（`_node_pack_enabled` 缺省 `return True`，tree.py L104–122）；`SHALLOW_BUCKET` 缺省 False；未改 `public/**`（mtime 无 11-15 写入，最近一次为 11-14 00:12 = WP-01 契约落位，另案）。→ EC-2 通过。

### 3.4 代码事实与变更面（独立 diff）

- `before→after` 快照 diff：`tree.py` +85/−17、`nodes.py` +284/−35、`cbor.py` **0 变更**。**未发现阈值/测试探测/pytest 特判注入**（仅模块文档字符串与 `WP-09 §3.x` 注释命中）。
- `after/tree.py` → **当前 tree.py 唯一差异 = `_node_pack_enabled` 默认 Flip**（docstring + `return True`）——与声明「默认 on」一致，变更面干净、隔离。
- `nodes.py` 新增 `_int_bytes/_bytes_value/_canonical_map/_leaf_canonical_bytes/_internal_canonical_bytes/_shard_vector_canonical` 等单遍直构；`component_ab.json` 组件构造 13.58→7.76ms（−42.87%），与文档一致。→ 工程合理（P3）。

## 4. 结论等级

**警示放行（CAUTION-PASS）** — 硬性红线通过、证据链真实且自洽；存在**观察项**，需人类 [V]。三值状态：

| 检查点 | 三值 | 依据 |
|---|---|---|
| 1e4 Δ100 字面 ≤50ms | **未闭合（临界达标，待人类口径裁决）** | 中位 45.22/34.45/39.77 ≤50；但多运行有 >50 样本 |
| v3 回退 / COMPACT=0 RED / pack rollback | **已闭合** | 运行信号 + 先红后绿 |
| crash / baseline / 读回 / f38 / redteam / tree · vector · canonical 契约 | **已闭合** | 独立复跑原文 |
| pack GC 端到端（真实 sqlite） | **当前不可判定（残差）** | GC 在 sweep 前因 pre-existing blob hash `CUI-E-226` abort，破坏性 sweep 未执行 |
| 结构新增（pack prev 链无界增长） | **未闭合（后续承接）** | 无 retention/compaction，默认 on 放大该面 |

**SOFT_BLOCK 判定**：SB-A 方向漂移=否（格式/几何优化经 2026-11-15 人类授权）；SB-B 假闭合=否（证据与声明吻合，且明确「不是已闭合」）；SB-C 批量模板化=否。→ **无 SOFT_BLOCK**。

### 观察项（须人类知悉/裁定；非阻断）

1. **[OB-1 · 判据口径 / HC-1+P4]** 1e4 Δ100「6 轮中位 ≤50」仅压线（A 轮 2/6 样本 >50；合并多运行有 4 个 >50 样本）；「median vs max/p95」未在 checklist 预定义。→ **是否接受临界 PASS 属人类 [V]**（报告已交人，未代裁）。
2. **[OB-2 · 架构负债 / SC-1+EC-1]** `NODE_PACK` 由「flag 实验」升为**默认 on**：每 checkpoint 追加一个 pack，root 仅携单 head + 链内 `prev`，**冷启需加载整链 O(checkpoints)**，当前无 retention/compaction。属 §4.11「局部闭合 vs 架构正确」类型，建议人类在 [V] 时明确「接受并排期 retention」或「要求先落 retention 再默认 on」。已验证 prev 链 5 个旧 root 全可读，但**历史规模上限未测**。
3. **[OB-3 · GC 无损未端到端 / EC-3]** 真实 sqlite 下 GC 因 pre-existing `object_oid=sha256(stored)` vs `get` raw 的 blob hash 缺陷恒 `CUI-E-226` 在 sweep 前 abort（v3/v4 均现，非 pack 引入，WP-08）。故 pack 的「不误删/不泄漏」只验证了 **marking**（packs/root/packed 全 marked），**破坏性 sweep 未实际执行**；「GC 无损」在 sqlite 后端不成立（已登记残差，但影响默认 on 的运维面）。

### 台账/一致性缺口（需修正，非阻断）

4. **[OB-4 · 台账回填 / HC-3+EC-3]** `tasks.md §3.2 子代理台账` 的 WP-09 行仍为 `未开始 / 待回填（启动后） / actual_agent_id=主线程`，与 `§2 表`（已写「1e4 目标达成」）和 `ledger.json`/`CLOSEOUT_FINAL §5`（8 个 leaf task_id）**不一致**。task_id 已在第二落点留存，但**未按 rules-7-a §四 回填 tasks.md**。→ 交付前须补齐（否则违反「任务四锚活跃须同步 tasks.md」）。
5. **[OB-5 · 表述 / EC-6]** 头部把 `36.87/45.22/34.45/39.77` 并列，其中 **36.87 是 GL-A 实现侧单跑**，其余为 L4 独立；混列可能高估独立性。文档已分行标注（RESULTS_FINAL「GL-A 单跑」），建议头部口径统一为「L4 独立：45.22/34.45/39.77（临界）；GL-A：36.87」。
6. **[OB-6 · 独立核验结构缺口 / EC-3]** `cui/` 全树 git `??`，`runtime.py`/`storage.py`/`checkpoint.py` 无 before/after 快照 → 其 ingest/fsync/dedup 优化**无法独立 diff**，只能靠行为回归佐证。tree/nodes/cbor 有快照可复核。**属全仓基线缺失（非本 WP 特有），已由 L4 报告如实披露**，不构成本 WP 的假证，但降低独立评测强度。

## 5. 未独立验证项（不得伪装已证伪）

- 未逐行审计 `verify/probe_*` 探针源码（仅核关键 oracle 段：THRESHOLD/ROUNDS/median/checks 与红先证钩子）；探针自身的深度正确性依据其输出的条目/verify/restart 交叉验证，而非逐行 review。
- `runtime.py`/`storage.py`/`checkpoint.py` 的**本次与前序具体改动内容**未经 diff 复核（git untracked、无快照）；仅验证其**行为**（ingest 15–25ms、checkpoint 18–37ms、f38/crash 全绿）。
- 未复跑 1e6 / dev / live；未核 `heavy_case_lock.py` 锁释放的现场（仅采信 `heavy_case_last_run.json`/summary 声明）。
- 1e5 Δ 61.28 的「非目标」定性采信文档口径；未在相同安静窗口重测 1e5 以判断是否受负载。
- 「GL-A 36.87 为独立测量」，其独立性弱于 L4（属实现侧 lead 自行探针），已降级处理（不作独立证据计入判据）。

## 6. 后续动作

1. **契约口径（人类 [V]）**：裁定「6 轮中位 ≤50ms」是否为可接受的验收口径（OB-1）；若要求稳健余量，需进一步减节点构造/移出临界路径（非本审查写面）。
2. **默认 on 的架构负债（人类 [V]）**：确认 `NODE_PACK` 默认 on 是否接受，及 retention/compaction 的承接 WP（OB-2）。
3. **GC 真值（WP-08）**：修复 sqlite blob hash 后补跑 GC 真实 sweep，使「GC 无损」成立（OB-3）。
4. **台账修正（执行侧）**：补 `tasks.md §3.2` WP-09 行 actual_agent_id/状态，消除与 §2 表/ledger 的不一致（OB-4）。
5. **口径统一（执行侧）**：头部数值区分 L4 独立 vs GL-A（OB-5）。
6. 以上不阻断 WP-09 进入人类裁决，但**在 OB-4 修正、且 OB-1/OB-2 人类裁决前不得宣称闭合/G2**。

---

### 证据一跳
- L4 独立：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/**`
- 变更档：`.trae/documents/20261113_模块14_WP09_Delta100优化.md`
- 红/绿对照：`landing/GL_A/WP09/evidence/followup_20261115/pack_rollback_{before_RED,after_GREEN}.txt`
- 代码事实：`modules/模块14_崔判官系统/cui/root/{tree.py:104-122,401-455}`、`nodes.py` RootNode v4
