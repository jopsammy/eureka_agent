# AUDIT_REPORT — Rd R2 独立复验（G2a/G2b truth table）

> **角色**：Rd R2 独立复验叶（leaf）｜**性质**：独立核验，**不采信 R2 自述**，只读原始行 + 独立复算/抽查重跑。
> **claim 级**：`mechanism`（artifact-only）。本报告**不主张**产品可用 / 可靠率 / 生产发生率。
> **写面**：仅 `test_reports/f38/rd_20261120/run/g2a/audit/**`；未改产品代码 / `public/` / `.eureka/**` / rules / cherry / R2 原始 rows。
> **日期**：2026-11-23。

---

## 召回记录（本叶各节点三项纪律逐项点名）

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL=cross-branch-coordination） | ③ lelouch（G0） |
|---|---|---|---|
| 0 检测/读入 | 我是**执行叶**，非父中层；不建代表/不主持协商/不裁定；本节点产物=`audit/**` | 只读承接 `RD_PREREG`/`RD_ROLLBACK`/`L2`/`_SHARED_SCHEMA`；只写 `audit/**`，不越界（I-1/I-7）；无涉争面 | 叶角色；本叶闭合=独立复算+抽查；自建断言做红先证；不越级宣称产品闭合 |
| 1 复算 | 交付物=`recompute_result.json`；消费者=group lead/GN-004；验收=原始行重算可复现 | 证据域相邻可读；未改他支线 | 规模=可单叶闭合（复算+6 例抽查）；不拆中层 |
| 2 抽查重跑 | 6 类×1 + 1 对照，仅私有 workspace | 不碰共享核/桥/他人实例 | 自建 harness 独立实现注入+断言（不 import g2a_engine）；代码级时间墙 |
| 3 收口 | 产物=本报告；残差显式列出 | 无跨线共识需求 | 自建结论交 group lead / GN-004 独立复核（不自我闭合） |

**委派召回块**：本叶接收的委派块含三项纪律召回；本叶**未向下委派**（无下级）。后续任何下级委派须按 M4 §三·补 重嵌召回块，未含=委派无效。

---

## 一、结论（三值；与 R2 对比）

| 项 | 判定 | 与 R2 是否一致 | 依据 |
|---|---|---|---|
| **G2a**（固定点回滚，6 类×50=300） | **PASS**（mechanism, artifact-only） | **一致** | 复算+抽查重跑见 §二/§三 |
| **G2b**（稀疏影子，5 类×60=300） | **PASS**（mechanism, artifact-only） | **一致** | 复算+硬门核验见 §四 |

> **口径**：PASS 仅指「artifact 腿固定点回滚 / 影子点计点」在其**冻结合同**下行为正确且 `false_protection=0`（见 §二）。**不写产品可用、不写可靠率**。关键有效性红旗见 §五（均为**已知/已披露残差**，不推翻 PASS，但限定 PASS 的解读半径）。

---

## 二、原始行复算（不采信 overalls）

**方法**：自建 `recompute_audit.py` 直接从 `rows/*.jsonl` 重算，不读 `g2a_overall/g2b_overall`。
**复算命令**：

```powershell
python run/g2a/audit/recompute_audit.py   # 输出 run/g2a/audit/recompute_result.json
```

### 2.1 G2a 复算

| 指标 | 复算值 |
|---|---|
| 行数 `n_actual` | **300**（crash/event_loss/silent_corruption/storage_window/total_loss/write_interrupt 各 **50**） |
| 结果分布 | **PASS 300 / FAIL 0 / UNDECIDABLE 0** |
| `false_protection`（True 计数） | **0 / 300** |
| 去重 case_id | **300 distinct，0 重复** |
| 缺列（冻结列） | **无**（`missing_required_cols=[]`） |
| Clopper-Pearson 单侧上界（k=0, pooled n=300） | **0.00993608194445772** |
| 上界 ≤ `ε_fp=0.01` | **是** |
| `n_fp` 要求 `ceil(ln0.05/ln0.99)` | **299**；`n=300 ≥ 299` ✓ |
| crash `recovery_success` | **1.0（50/50，restored_O=true）** ≥ `R_min=0.95` |

### 2.2 G2b 复算

| 指标 | 复算值 |
|---|---|
| 行数 `n_actual` | **300**（crash/event_loss/silent_corruption/storage_window/total_loss 各 **60**） |
| 结果分布 | **PASS 300 / FAIL 0 / UNDECIDABLE 0** |
| `false_protection` | **0 / 300** |
| 去重 / 缺列 | 300 distinct / 无缺列 |
| **硬门 `counted=yes ⟺ persisted=yes ∧ verified=yes`** | **违规 0 / 300** |
| `counted=yes` 分布 | 仅 **crash=60**；其余四类=0（event_loss 无点、storage_window 未 persist、silent_corruption/total_loss 未 verify） |
| CP 单侧上界 | 0.00993608194445772 ≤ 0.01 ✓ |

---

## 三、抽查重跑（6 类×1 + 对照 1；自建断言）

**方法**：自建 `spotcheck_rerun.py`——**只 import 真实 `cui.api`**，独立重实现注入（`InterruptFs`/`FlakyCas`/篡改 blob/清库/cancel+close+resume）与断言；**不 import `g2a_engine`**，不复用 R2 的 `_assess/aggregate`。每行读回磁盘字节做 sha256 复核。

**复跑命令**：

```powershell
python run/g2a/audit/spotcheck_rerun.py   # 输出 run/g2a/audit/spotcheck_result.json
```

| fault | seed | 复跑 result | 原始行 result | fileA sha16（复跑） | 与原始 `hash` 一致 |
|---|---|---|---|---|---|
| crash | 1000 | PASS | PASS | `a7e7162a4266bcbe` | ✔ |
| write_interrupt | 2000 | PASS | PASS | `3ca73084fe5dd0ee` | ✔ |
| storage_window | 3000 | PASS | PASS | `9417fcd7a4ce15f1` | ✔ |
| silent_corruption | 4000 | PASS | PASS | `9fa32b9a390f5633` | ✔ |
| event_loss | 5000 | PASS | PASS | `92a76725f86827de` | ✔ |
| total_loss | 6000 | PASS | PASS | `9371fa1816fed602` | ✔ |
| **baseline 对照**（inject=none） | 9000 | PASS（fileA=O 恢复+邻居不变） | — | — | — |

- **6/6 类复跑结果与原始行一致**，且 **fileA 字节 sha16 逐字一致**（强可复现证据）。
- 崩溃恢复路径实测：首轮 `cancelled=true`、续跑后 `applied=[fileA.txt,fileA2.txt]`、`coverage=complete`、`restored_O=true`。
- fail-closed/不可恢复类实测：`fileA` 保持 `A`（未半写/未污染/未恢复），`coverage=partial`，如实 surface `CUI-E-200/202/203` 或 `skipped=no_delta`。

**自建断言红先证（非恒真）**：

```
RED  : 合成「claims complete 但未恢复」→ 断言给出 FAIL / false_protection=True
GREEN: 合成「complete 且已恢复」        → 断言给出 PASS / false_protection=False
non_constant = True
```

---

## 四、G2b 硬门核验（代码 + 复算双证）

- 代码：`g2b_engine._assess` 内 `counted = bool(persisted and verified)`，并显式 `if counted != (persisted and verified): ok=False`（结构强制）。
  - `persisted = checkpoint_seen ∧ bool(rt._reverse_deltas)`（真实 materialize；storage_window 的 `cas.put` 失败 → checkpoint raise → persisted=False）。
  - `verified = persisted ∧ all_restored`（silent_corruption/total_loss 不恢复 → verified=False；crash → True）。
  - event_loss：`A0 would_checkpoint=false` → 不造点，persisted/verified/counted 全 no。
- 复算：300 行独立统计 **0 违规**；`counted=yes` 仅 crash 60。
- **注**：`verified` 已蕴含 `persisted`，故 invariant 在构造上部分同义反复；其语义内容（未真实恢复即不计安全点）仍成立。

---

## 五、有效性检查（红旗与限定）

| # | 检查项 | 结论 | 说明 |
|---|---|---|---|
| 1 | `crash` 是否受控进程内模拟而非 OS kill | **是（进程内）** | `cancel_check` 在 path 边界中断 → `rt.close()` → 以同一持久化 store `create_runtime` 续跑；**非 `os.kill`/subprocess 终止**。检验的是持久化边界（reverse delta 从 journal 恢复+续跑），非 OS 级 kill 语义。 |
| 2 | `total_loss` 是否 PASS=诚实失败 | **是** | 实测 `fileA` 仍=`A`（未恢复）、无 complete、`skipped=no_delta`、`coverage=partial`。PASS=诚实报告不可恢复，**≠恢复成功**（RCE-10 口径）。 |
| 3 | `storage_window`/`silent_corruption` 是否只证 artifact-observable fail-closed | **是（仅 artifact 侧）** | 实测 `CUI-E-202` / `CUI-E-203`、`coverage=partial`、`fileA` 未被污染/半写。**不证「本该拒绝」的语义正确性**（需事件/日志侧证据）。silent_corruption 走 CAS 完整性校验先于写，非回写后 verify 分支。 |
| 4 | **`event_loss` 是否可能仍读 complete** | **是（红旗）** | **独立探针实测**：event_loss 的 **checkpoint 自身 `coverage=complete`**（drop fileA2 事件后 `dirty` 为空，`classify_coverage` 看不见缺失事件）；但 **rollback `coverage=partial`、`skipped=no_delta`，无假 complete**。故 `false_protection=0` 是在 **rollback 层**度量——**checkpoint 覆盖率对「完全丢弃事件」是盲的**。与 R2 残差 §九.2 一致。 |
| 5 | seed 是否记录 | **是** | 每行含 additive `seed`；`MANIFEST` 逐类列 seed_min/max/count（g2a 50/类、g2b 60/类）。 |
| 6 | `public/` 是否未被触碰 | **是** | `rollback.py:23 ALWAYS_PROTECTED_PREFIXES=("public/",)` 恒并入（:90），命中 → `CUI-E-404`（:278）；`public/` 最新 mtime=`2026-11-19`（早于本轮 `2026-11-23` run）。 |
| 7 | 用户工作区是否未被触碰 | **是** | 每行私有 ws/store 于 `run/g2a/workspace`、`run/g2b/workspace`；本审计写面仅 `audit/_ws`、`audit/_ws_probe`。 |
| 8 | 引擎完整性 | **是** | MANIFEST `source_sha256` 对 rollback/runtime/coverage/session_leg/g2a_engine/g2a_redgreen/g2b_engine **逐一匹配**（被测引擎与 R2 harness 与本重跑同版本、无事后篡改）。 |

### 5.1 口径限定（不影响 PASS，但限定解读半径）

1. **`ε_fp ≤ 0.01` 是整表口径**：pooled `n=300` 时 k=0 上界 = `1−0.05^(1/300)=0.009936 ≤ 0.01`；**单类 `n=50`** 的 k=0 上界 ≈ `1−0.05^(1/50)=0.0582 > 0.01`。该上界按 PREREG `n_fp=299`（整表）成立，**非逐类**。若产品要求「逐类 false_protection ≤ ε_fp」，当前 50/类样本不足。
2. **event_loss 红旗**（见上第 4 项）：G2a 的 event_loss PASS **不能**解读为「checkpoint 覆盖能发现事件丢失」；它只证「rollback 遇到缺失路径诚实 partial、无假 complete」。
3. **artifact-only**：`session_leg=not_wired` 贯穿，双腿（artifact+session）回滚永不可报 complete；本报告仅覆盖 artifact 腿。

---

## 六、与 R2 一致性

- **复算数字**：与 `RD_ROLLBACK.md` §一 / `g2a_overall.json` / `g2b_overall.json` **完全一致**（n、fp、CP 上界、n_fp、recovery、counted 分布）。
- **抽查重跑**：6/6 类结果与原始行一致，fileA sha16 逐字一致。
- **未发现需列出的原始行矛盾**；R2 已披露的残差（event_loss 覆盖盲区 / session_leg / fail-closed artifact-only）经本审计独立复现，属实。

---

## 七、证据路径与复算命令

| 内容 | 路径 |
|---|---|
| 复算脚本 / 结果 | `run/g2a/audit/recompute_audit.py` / `run/g2a/audit/recompute_result.json` |
| 抽查重跑脚本 / 结果 | `run/g2a/audit/spotcheck_rerun.py` / `run/g2a/audit/spotcheck_result.json` |
| checkpoint coverage 探针 | `run/g2a/audit/probe_checkpoint_coverage.py` |
| 汇总 JSON | `run/g2a/audit/audit_summary.json` |
| R2 原始行 | `run/g2a/rows/*.jsonl`、`run/g2b/rows/*.jsonl`（只读） |

```powershell
# 一键复算 + 抽查 + 探针（均只读原始行 / 私有 workspace，写面仅 audit/**）
python run/g2a/audit/recompute_audit.py
python run/g2a/audit/spotcheck_rerun.py
python run/g2a/audit/probe_checkpoint_coverage.py
```

---

## 八、残差 / 诚实边界（交 group lead / GN-004）

1. **event_loss checkpoint 覆盖盲区**（机制级 C 类候选）：被完全丢弃的写事件对 `runtime._checkpoint_locked` 不可见，checkpoint coverage 可读 `complete`；需宿主侧声明 missing-set/settle 才能降级。rollback 仍诚实 partial（无假 complete）。
2. **session_leg=not_wired**（C 类）：双腿回滚永不 complete；本审计仅 artifact 腿。
3. **storage_window/silent_corruption 语义正确性**：artifact-only 不足以证「本该拒绝」，需事件/日志侧证据。
4. **ε_fp 整表 vs 逐类口径**：若要求逐类 ≤ε_fp，需扩样。
5. **本报告不写产品可用/可靠率**；判定仅及 `mechanism`(artifact-only) 层。

---

## 九、返回（供主线程/group lead）

- **G2a = PASS**（mechanism, artifact-only）；与 R2 一致。
- **G2b = PASS**（mechanism, artifact-only）；与 R2 一致。
- **复算数字**：G2a 300 行 300/0/0、fp=0/300、CP 上界 0.009936≤0.01、crash recovery 1.0；G2b 300 行 300/0/0、fp=0/300、`counted⟺persisted∧verified` 违规 0、counted=yes 仅 crash 60。
- **抽查 6 行**：crash(1000)/write_interrupt(2000)/storage_window(3000)/silent_corruption(4000)/event_loss(5000)/total_loss(6000) 全部复跑 PASS 且 sha16 逐字一致；baseline(9000) 对照 PASS。
- **有效性红旗**：event_loss checkpoint 读 complete（rollback 层诚实 partial）；ε_fp 为整表口径；crash 进程内模拟；storage_window/silent_corruption 仅 artifact fail-closed；total_loss 仅诚实失败；session_leg=not_wired；`public/` 未触碰、seed 已记录、引擎 sha256 与 MANIFEST 一致。
- **证据**：`run/g2a/audit/**`。
- **残余**：event_loss 覆盖盲区（C 类）、session_leg 未接（C 类）、fail-closed 语义需事件侧证据、ε_fp 逐类扩样需求。
