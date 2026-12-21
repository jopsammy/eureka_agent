# VERIFY_WM — Leaf-4 独立核验（WP-08 WM 双投影对账 + C-AD-14 四指标）

> 角色：GL-C / WP-07+WP-08 的独立核验叶（Leaf-4）。**不采信实现叶/探针叶自述**；本报告判定来自本叶自写的独立 harness（`../WP07/impl/lock/verify/independent_lock_wm.py`，case=`wm`/`cad14`，未复用 `probe_wm_cad14.py` 的断言）与产品源码 file:line 核对。
> 本报告**只建议、不收口**。日期：2026-11-15（本机 2026-11-16 00:2x）。

---

## 0. 上游必读输入的可得性（独立核实）

| 必读 | 任务给定路径 | 实际 |
|---|---|---|
| WP-08 addendum | `landing/GL_C/WP08/GL_C_WP08_INTEGRATION_ADDENDUM.md` | **给定路径不存在**；仅存在于 `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/GL_C_WP08_INTEGRATION_ADDENDUM.md`（已读副本） |
| 变更档 | `.trae/documents/20261115_模块14_WP08_CAD14_WM.md` | 存在（3794B，`status: 修复中`），已读 |
| checklist C-AD-14/16/18 | `.trae/specs/f37-anchor-discovery/checklist.md` | 存在；C-AD-14=L45、C-AD-15=L46、C-AD-16=L47、C-AD-18=L49，已读 |
| WP-06 状态/契约 | `landing/GL_A/WP06/{GL_A_WP06_STATUS.md,GL_A_WP06_GROUP_CONTRACT.md}` | 给定 live 路径缺失；drift 副本存在（已读契约口径：`ShardedBaseline.manifest()` per-shard `generation/rows/status/root_hash/input_watermark`） |
| 被核验 | `LEAF3_REPORT.md` / `probe_wm_cad14.py` / `evidence/**` | 存在，已读（不采信其结论） |
| 产品 | `cui/core/sharding.py`、`cui/compat.py` | 存在，已核对 |

---

## 1. 方法

- 唯一入口 F40 适配器；代码级时间墙（case 120s / 等待 30s / finally 清理）；子进程 `CREATE_NO_WINDOW`。
- WM：用 **真实 WP-06** `cui.core.sharding.ShardedBaseline(tmp, shards=10, batch=2000).build(1e4 rows, input_watermark={q_event:40,q_write:30})` → `manifest()`（10 片）；对账走 **真实** `TrackARuntime.reconcile_manifests`（方法体原样执行，只以 `status()` 视图注入 CUI 水位；见 §5 D-T3）。
- 红先证：每类红例断言 `consistent=False` + 命中 reason，并用本叶自写的**弱旧逻辑**（仅查 6 键存在）作对照，要求其**误判 True**（证明判据有区分力、非恒真）。
- C-AD-14：同一 1e4 基线上，用**显式标注的代理**并发查询；reconcile 工作线程 tight-loop（worst case：整个争用窗都在对账）。

---

## 2. 代码事实（file:line）

| 事实 | 行 | 结论 |
|---|---|---|
| `reconcile_manifests` 存在 | `cui/compat.py:306` | ✅ |
| 纯函数、无盘写 | 306–485 | ✅ |
| 不 import `cui.core.sharding` | imports 12–21 | ✅ |
| `projection_note` 声明“CUI root ≠ index root” | 326–329 / 484 | ✅ |
| 不判等 CUI root 与 index `root_hash` | body 无此类比较 | ✅（§3 边界行为证实） |
| 关键规则：水位非负且 ≤ CUI；generation 单调；complete 需非空 root_hash；failed 需 error_code | 415–453 | ✅ |
| `ShardedBaseline.manifest()` per-shard 字段 | `cui/core/sharding.py:486`（entries 由 build 填充） | ✅ |

---

## 3. WM 独立复跑（F40：PASS）

证据：`landing/GL_C/WP08/impl/wm/verify/evidence_f40/wm/`（`run_id=20261115T163144Z_2056`，PASS 1，exit 0）。完整数值另存 `verify/independent_result.json`。

### 3.1 GREEN（真实 WP-06 baseline）
- build：`status=complete, rows=10000, generation=1`；`len(manifest)=10`，全部 `status=complete` 且 `root_hash` 非空、`input_watermark` 存在（器械自检）。
- `reconcile_manifests`：`consistent=True`、`reasons=[]`；
  `aggregates={rows:10000, q_event_max:40, q_write_max:30, generation_max:1}`；
  `projection_note` 命中“CUI root ≠ index root …”。→ **PASS**。

### 3.2 边界：CUI root 与 index root 不判等
- 仅把 CUI `last_root` 改成另一值 → 仍 `consistent=True`（root 不参与水位/完整性判定）。
- 把某 complete 片的 `root_hash` 改成另一非空 sha256 → 仍 `consistent=True`（实现只校验“非空”，不把 CUI root 与之判等、也不复算片根）。
- `projection_note` 显式声明该边界。→ **边界确证：实现不把 CUI root 与 index root 判等**。

### 3.3 四类红先证 + 弱旧逻辑对照（4/4）
| 红例 | 变异 | `consistent` | 命中 reason（实测） | 弱旧逻辑（必须误判 True） |
|---|---|---|---|---|
| watermark_overrun | `hs:03.q_event=45 (>40)` | **False** | `hs:03: input_watermark.q_event=45 exceeds CUI q_event=40` | True ✅ |
| generation_regression | `hs:00.generation=2`（其余=1） | **False** | `hs:01..hs:09: generation regression (1 < 2)` | True ✅ |
| complete_no_root_hash | `hs:07.root_hash=""`（complete） | **False** | `hs:07: complete shard requires non-empty root_hash` | True ✅ |
| failed_no_error_code | `hs:02.status="failed"` 删 `error_code` | **False** | `hs:02: failed shard requires error_code` | True ✅ |

> 四例均 `consistent=False` + reason 命中，且弱旧逻辑同输入**全部误判 True** ⇒ 判据既非恒真也非恒假。**PASS**。

---

## 4. C-AD-14 四指标独立复跑（1e4；显式代理）

证据：`landing/GL_C/WP08/impl/wm/verify/evidence_f40/cad14_v3/`（`run_id=20261115T163353Z_5148`，PASS 1，exit 0，`case wall=9.445s` <30s，故未领用 `heavy_case_lock`）。

**注入代理标注（必须）**：未接生产注入器；并发查询用代理 `u0_anchor_index.MemoryIndex.range_query(...)`（`injection_proxy_label="PROXY"`，**不是**真实 `InjectionSegment` 构造器）。reconcile 为 tight-loop（worst case）。

依据“注入段有界”（WP-01 `injection_segment` 以 501 项为有界/截断口径），本叶测**三档代理**，如实展示**指标对代理粒度的敏感性**：

| 场景（显式标注） | preempt p95 | idle p95 | 注入 ratio | slice（中位） | RSS | 四门 | 判定 |
|---|---:|---:|---:|---:|---:|---|---|
| **GATE** bounded_segment（~100 行/段，faithful） | **0.0791 ms** | 0.126 ms | **0.628** | **44.3 µs** | **56.3 MB** | 四项全过 | **PASS** |
| **CROSSCHECK** segment_1000（~1000 行/段） | 1.9016 ms | 1.5168 ms | 1.254 | 28.9 µs | 56.4 MB | 四项全过 | **PASS** |
| **STRESS** full_scan_1e4（10000 行，非保真上界） | 24.69 ms | 8.79 ms | **2.811** | 29.5 µs | 60.2 MB | ratio 超门 | **FAIL(ratio)** |

- 采样：GATE idle/contended 各 400、对账轮 12370（重叠 11212）；CROSSCHECK 各 300（重叠 7441）；STRESS 各 120（重叠 23252）。
- 器械自检：代理返回行数（100 / 1000 / 10000）、样本数、重叠轮次、RSS 有限，均成立 → 非 `UNDECIDABLE`。
- **slice 与 RSS 稳健 PASS**（reconcile 单轮 ~30–44µs，RSS ~56–60MB，距门极远）。
- **preempt/ratio 对代理粒度敏感**：小段代理远低门；满扫代理 ratio 稳定 >2（preempt 在多次运行间还出现 24.7 / 54.4 / 96.5 ms 的大幅抖动）。

**C-AD-14 判定（诚实口径）**：
- 在**保真代理（有界注入段）**下：**四项同时成立 → PASS**（0.0791ms / 0.628 / 44.3µs / 56.3MB）。
- 但若以**满扫 1e4**为注入代理：**ratio 门 FAIL**（2.811），且 preempt 抖动大。
- 故本叶判定为 **proxy-sensitive / conditional PASS**：`unconditional=false`。**不得**在未声明代理粒度的情况下把 C-AD-14 写成无条件绿灯。若项目意图以满扫代理为门，则 C-AD-14 应判 **FAIL**。

---

## 5. 反 D-T 审计（WP-08 侧重）

- **D-T1（恒真/恒假）**：四红例均“实际 False + 弱旧逻辑误判 True”，非恒真；本叶 `wm` 红先证独立于 Leaf-3（未复用其 `naive_old_logic` 实现，自行重写同义弱逻辑）。**本叶自身**曾有一处 D-T1 器械缺陷（case `verdict=FAIL` 却 `exit 0`），已修复并重跑（详见 `VERIFY_LOCK.md §6`）。
- **D-T3（fixture）**：Leaf-3 用 `_CuiStatus` 测试替身、本叶用 `status()`-only 视图注入 `TrackARuntime`；两者都只喂 `status()`（`reconcile_manifests` 仅读 `self.status()`）。**未做真实 `create_runtime` 交叉 GREEN** → 属残留（双方一致），不影响函数体逻辑判定；建议后续用真实 runtime 补一次交叉。
- **D-T4（flake/负载）**：`inject_ratio` 在 0.63 / 1.25 / 2.81 间随代理与负载变化；Leaf-3 报 0.88、本叶 CROSSCHECK 报 1.25（同一 ~1000 行粒度）、GATE 0.63——**比值在亚毫秒/毫秒基线附近不稳定**，是 C-AD-14 判定的真实脆弱点。slice/RSS 不受影响。
- **Leaf-3 代理标注**：其证据 `evidence/probe_result.json` 明确 `injection_proxy_label="PROXY"`、`reconcile_mode="continuous (tight loop)"`，标注**诚实**；但其代理为 10 scope（~1000 行/查，`idle_p95≈2.06ms`），**不是满扫**；本叶复算其量级（~1.9ms）可复现，但 ratio 不同（0.88 vs 1.25）→ 属采样方差，非造假。
- **D-T5（stale/契约漂移）**：addendum / WP-06 landing 文件 /（WP-07 的）GN-004 原文在 live 树缺失，仅存 drift 副本 → 上游锚点路径漂移（与 WP-07 同源问题）。

---

## 6. 回归（共享，经 F40）

| 测试 | 结果 | 证据 |
|---|---|---|
| `tests/test_cui_storage_native.py` | **32 tests OK** | `verify/evidence_f40/reg_storage/` |
| `test_wp2_journal_cas.py` | **9 tests OK** | `verify/evidence_f40/reg_wp23/` |
| `test_wp3_oid_cas.py` | **10 tests OK** | 同上 |

---

## 7. WP-08 独立判定

| 项 | 判定 | 关键 |
|---|---|---|
| WM GREEN | **PASS** | 真实 1e4/10 片；rows=10000、qe=40、qw=30、gen_max=1；note 声明 root≠root |
| WM 四类红先证 | **PASS** | 4/4 `consistent=False`+reason；弱旧逻辑 4/4 误判 True |
| 边界（CUI root 不判等） | **PASS** | 改 CUI root / 改片 root_hash 均不影响一致判定 |
| C-AD-14 | **conditional PASS（proxy-sensitive，unconditional=false）** | 保真段代理四项 PASS（0.079ms/0.628/44µs/56MB）；满扫代理 ratio FAIL（2.81）且 preempt 抖动大 |
| 代码事实 vs 自述 | **一致** | 无矛盾 |

---

## 8. F40 六值与证据路径

| 运行 | run_id | 六值 | exit | 证据 |
|---|---|---|---|---|
| wm | `20261115T163144Z_2056` | PASS 1 / 余 0 | 0 | `verify/evidence_f40/wm/summary.json` |
| cad14（三代理） | `20261115T163353Z_5148` | PASS 1 / 余 0 | 0 | `verify/evidence_f40/cad14_v3/summary.json` |
| cad14 早期（已废，保留追溯） | `20261115T163114Z_22220` | 因 harness D-T1 假绿被作废 | 0 | `verify/evidence_f40/cad14/` |
| 回归 storage | `20261115T163316Z_25432` | PASS 1 | 0 | `verify/evidence_f40/reg_storage/summary.json` |
| 回归 wp2/wp3 | `20261115T163331Z_29504` | PASS 2 | 0 | `verify/evidence_f40/reg_wp23/summary.json` |

> `cad14`（v1）证据保留但**不采信**：当时 harness 在 `verdict=FAIL` 时仍 `exit 0`，造成 F40 误报 PASS（preempt 54.4ms / ratio 2.37）。修复后 v3 为准。保留以示红先证链条完整。

---

## 9. 实际写过的路径（写面自证）

- `landing/GL_C/WP08/impl/wm/verify/independent_result.json`
- `landing/GL_C/WP08/impl/wm/verify/VERIFY_WM.md`（本文件）
- `landing/GL_C/WP08/impl/wm/verify/evidence_f40/{cad14,cad14_v2,cad14_v3,wm,reg_storage,reg_wp23}/**`
- 共享 harness / holder / WP-07 报告：`landing/GL_C/WP07/impl/lock/verify/{independent_lock_wm.py,verify_lock_holder.py,independent_result.json,VERIFY_LOCK.md,evidence_f40/**}`
- 非本叶手写、由既有测试自身写出：`modules/模块14_崔判官系统/evidence/wp2_journal_cas.json`、`wp3_oid_cas.json`；`__pycache__/*.pyc`。
- 未写：产品 / `tests/**` / `public/**` / `.trae/**` / `.anchors/**` / `.eureka/**` / cherry / 根 `AGENTS.md` / `current-note.md` / 其它 impl 子目录。

---

## 10. 残留

- R-1：WP-08 addendum / WP-06 landing 文件 live 缺失（仅 drift 副本）；影响“逐条对账 addendum”的完备性，不影响本叶基于产品代码与 checklist 的判定。
- R-2：C-AD-14 的 ratio/preempt 对代理粒度与负载敏感；本叶以“保真有界段”为 GATE、并三档并列披露，标 `unconditional=false`。
- R-3：未做真实 `create_runtime` 交叉 GREEN（承接 Leaf-3 R-2）；建议后续补一次。
- R-4：未跑 1e6/1e7、未跑 dev/live、未重启核/桥、未 pip、未弹窗。
- R-5：本报告为独立核验叶结论，**只建议、不收口**；未更新 `current-note.md`（叶角色只读/非写面）。
