# GN-004 独立审查 · WP-06（冷启动分片）

> **强制召回块 · 逐字保留并向下传递**
> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

- 日期：2026-11-15（本地 UTC+8；运行信号 UTC）
- 审查角色：GN-004 独立审查叶（无知之幕；非实现者、非探针作者、非组 lead）
- 审查对象：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP06/**` 组契约/STATUS + `impl/wp06/**`（产品报告、探针、证据、Leaf-3 独立核验）+ 变更档 + 四锚 WP-06/C-AD-7/10/17 + 产品代码事实
- 仪器判定（O1）：审查对象 = WP-06 执行产物与证据链；四锚仅作**基线**读取，非「审查 eureka spec 规划本身」→ **不加载** `G3-gn004-eurekaspec-review`
- **结论等级：警示放行（CAUTION-PASS）**；无 HARD 阻断、无 SOFT_BLOCK；**0 项产品阻断**、**9 项观察（其中 2 项建议 `[V]` 前修正）**、**1 项人类知悉**
- **不宣称 WP-06 已闭合**；闭合归 LAND-VERIFY / GN-004 汇总 / 人类 `[V]`。组包自身亦明确「未闭合」。

---

## 0. 结论先行

- **审查点全部命中（在其证据支持的作用域内）**：per-shard manifest、后台构建、跨进程断点续跑、reader 五值、1e5 baseline ≤5s、resume 3/3 与 9/9、final/unique=10000、构建期注入 <5×、f38 103/37、Leaf-3 59/59 —— 均有实体证据；本次 GN-004 自建第三证据源（F40）**16/16 checks PASS**，独立复现了关键判据。
- **三条 P1 均已真实修复**（不是改测试/放宽判据）：发布竞态 `WinError 5`、跨进程 resume 未复用 complete 片、`read_shard(ok)` 携带 `items` 违反冻结 `Readiness` schema。修复前红证完整保留，修复后独立复验通过。
- **未发现假闭合、未发现自审替代**：Leaf-3 独立探针/verifier 不复用 Leaf-2 断言；本次 GN-004 审计也不复用两者；组包与变更档均明确「未做 GN-004/人类验收」。GL-A 内部三叶分离成立；最终闭合仍须外部 GN-004 汇总与人类 `[V]`。
- **仍有 9 项观察**（见 §4）：锚点状态未传播（checklist C-AD-7/10/17 仍「未测」）、冻结 API 与实际 `with_items` 签名未登记、探针 aggregate 汇总字段/ findings 与 Leaf-3 两条 P1 未合流、1e5 本次独立值 1.78s 超出记录区间但远低于 5s、零片 manifest 边界、half-shard 为术后构造状态、一次历史未加锁 37.5s 运行、无生产接线/无 git 机械 diff。**均不构成产品阻断；前 2 项建议 `[V]` 前修正。**

---

## 1. 审查对象

- 阶段：f37-anchor-discovery · W5 · WP-06（L2/`[P3]`，GL-A 主持）「冷启动分片」：
  per-shard `ShardManifest`、后台构建、断点续跑、reader `not_ready` 五值、I-7 联合判定、1e5 baseline。
- 组包：`landing/GL_A/WP06/{GL_A_WP06_GROUP_CONTRACT.md, GL_A_WP06_STATUS.md}`；
  `impl/wp06/{LEAF1_REPORT.md, LEAF2_REPORT.md, probe_wp06.py, artifacts/**, runs/**, verify/**}`。
- 变更档：`.trae/documents/20261115_模块14_WP06_冷启动分片.md`（frontmatter `status: 已完成`）。
- 计划基线：`.trae/specs/f37-anchor-discovery/{spec.md §13.2.5/§13.3.7 D6, topology.md §10.4, tasks.md §2 WP-06, checklist.md C-AD-7/10/17}`。
- 产品（只读）：`modules/模块14_崔判官系统/cui/core/sharding.py`（1296 行，新建）、
  `cui/core/runtime.py`、`cui/adapters/sqlite/storage.py`（后两者只读核对，见 §2.4）。
- 冻结契约（只读）：`public/schema/anchor/shard_manifest.schema.json`（v1.0.0，`definitions.readiness` 五值）、`injection_segment.schema.json`（v1.0.0，I-7 结构约束）。

---

## 2. 读取实体（独立读取，不采信摘要）

### 2.1 组包与变更档（全文）

- `GL_A_WP06_GROUP_CONTRACT.md`（99 行）、`GL_A_WP06_STATUS.md`（37 行）；
- `impl/wp06/LEAF1_REPORT.md`（128 行）、`impl/wp06/LEAF2_REPORT.md`（126 行）；
- `impl/wp06/verify/VERIFY_WP06.md`（177 行）、`VERIFY_WP06.pre_fix.md`（中文片段）；
- 变更档（50 行）。

### 2.2 证据原文（逐文件）

- `impl/wp06/artifacts/`：`baseline_1e4.json`、`baseline_1e5.json`、`build_injection.json`、`resume_final_unique.json`、`not_ready_three_way.json`、`publish_faults.json`、`contracts.json`、`manifest_set.json`、`f38.json`、`summary.json`、`pre_fix/summary.json`、`pre_reverify2/summary.json`、`f38_pytest.log`、`tmp_resume_child_{a,b}.log`。
- `impl/wp06/verify/`：`independent.json`（59 criteria）、`independent.pre_fix.json`（54 PASS / 3 FAIL）、`schema.json`、`schema.pre_fix.json`、`race.json`、`race.pre_fix.json`、`repro_resume.py` + `.log`、`pytest_sharding.log`、`verify_stdout.log`、`rerun/artifacts/summary.json`、`runs/verify_core_refix/**`、`runs/probe_all_refix/**`、`runs/probe_f38_refix/**`。
- F40 九件套：`impl/wp06/runs/all_reverify2_locked/**`、`runs/f38/**`；`verify/runs/*_refix/**`。
- 只读产品：`sharding.py` 全 1296 行逐段读（常量/`shard_id_for`/原子写/`_load_manifest*`/`ShardedBaseline`/`_plan`/`_shard_matches`/`_build_shard_db`/`_publish_global`/`ShardReader.read_shard/read_all/coverage/is_confirmed_empty/_read_entry/_resolve_db`）。
- 只读 schema：`shard_manifest.schema.json`（240 行）与 `injection_segment.schema.json`（329 行）全文。
- 只读周边：`runtime.py` grep `shard|ShardedBaseline|ShardReader` → **0 命中**；`cui/adapters/sqlite/**` grep `shard|ShardReader|manifest.json|not_ready` → **0 命中**；`cui/core/sharding.py` mtime `2026-11-15 23:31:58`，`runtime.py` `22:08:21`、`sqlite/storage.py` `23:03:43`（均早于 WP-06 产品/证据生成），schema mtime `2026-11-14 00:07`（早于 WP-06）。

### 2.3 本审查自建第三证据源（新增，非采信执行者）

- 探针：`gn004/WP06/probe_gn004_wp06_audit.py`（只 import 产品 `cui.core.sharding` + stdlib + `jsonschema`；**未 import** Leaf-2 探针 / Leaf-3 verifier）。
- 执行：F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`，`run_id=20261115T161257Z_24408`，`counts={PASS:1}`，exit 0，`wall_actual=34.304s/120s`，`child_rss_max=149.02MB <1GB`，`avail_min=8579.7MB ≥6144MB`，`orphans=[]`，九件套齐全。
- 结果：`gn004/WP06/evidence_f40/gn004_wp06/01_probe_gn004_wp06_audit.py/stdout.log` → `AUDIT_RESULT status=PASS`，**16/16 checks PASS**，含 8 项 RED 反事实（全部捕获 `AssertionError`，判据非恒真）。

### 2.4 任务台账 / task_id 口径

- 被审查叶 `task_id`（引自组契约 §5.1，逐字）：
  - Leaf-1 产品实现：`ses_e20472d44ffevubTTr25w98VZ3`
  - Leaf-2 探针/证据：`ses_e203fe846ffexKbGk0oCqgStLC`
  - Leaf-3 独立核验：`ses_e203155e3ffeknl9ASr50HejrC`
- **本次 GN-004 审查节点 task_id**：本节点无 `task` 工具返回结果，按 `rules-7-a` 不自报/不猜测；由拉起方从 `task` 工具结果捕获并回填。当前标注 **`task_id=当前不可判定（未由本节点捕获）`**；可复核的运行标识是 F40 `run_id=20261115T161257Z_24408`。
- 本次审查未向下委派（单节点只读审查），故无下游召回块传递对象。

---

## 3. 核心证据（逐项标注条件编号）

### 3.1 审查点逐项判定

| # | 审查点 | 独立证据（实体） | 判定 | 条件 |
|---|---|---|---|---|
| 1 | **per-shard manifest** | 产品 `_write_shard_manifest`（`sharding.py:878-884`）+ 每片 `manifest_<NN>.json` 原子写；单测 `test_cui_sharding.py:128-145` 逐片真 schema 校验且等于全局 entry；GN-004 audit 对 10 片逐片 `manifest_00..09.json` 存在 + schema valid + 等于全局 entry | **成立** | HC-1 / HC-2 / EC-3 |
| 2 | **后台构建** | `start()` 启 daemon thread（`:426-445`），`wait(timeout)` 返回 `status=timeout` 且不写成完成（`:447-457`），`cancel()` 置停止标志（`:459-462`）；单测 `:469-520`；Leaf-2 `build_injection` 构建期 reader 查询 396 次、`not_ready_seen=true`、race 0/4 | **成立** | HC-2 / SC-2 / EC-2 |
| 3 | **断点续跑 3/3、9/9** | `resume_final_unique.json`：child A `os._exit(7)` 后 3 个 complete、复用 3/3（mtime/size/sha256/root_hash 全不变）；child B 完整构建后拆半片、复用 9/9、只重建 hs:05；`final=unique=10000, dup=0`；Leaf-3 `independent.json.closures` 两条 `closed`；GN-004 audit fresh object 10/10 复用、`mtime_changed_shards=[]` | **成立** | HC-1 / HC-3 / SC-3 / EC-3 |
| 4 | **reader 五值** | `read_shard`（`:922-952`）返回 `ok/not_ready/timeout/failed/corrupt`；五分支 key-set 两两不同（`{state,rows}` / `{state,reason,shard_id}` / `{state}` / `{state,error_code}` / `{state,evidence}`）；GN-004 audit 五值全部过 `definitions.readiness`，旧 `ok+items` 形状独立判 invalid | **成立** | HC-1 / C-AD-10 / EC-3 |
| 5 | **1e5 baseline 1.53–1.65s** | Leaf-2 `baseline_1e5.json` = **1.529614s**；Leaf-3 `independent.json` = **1.651203s**；GN-004 audit = **1.780632s**（≤5s；记录区间外，见 O-4）；三者 rows/items/unique=100000、dup=0、10 片 complete | **≤5s 判据成立**；精确区间 1.53–1.65 未被本次第三跑复现 | HC-1 / C-AD-17 / EC-3 |
| 6 | **resume final/unique=10000** | `resume_final_unique.json` A/B 均 `final_rows=10000, unique=10000, duplicates=0`；`resume_started_from=3`，B `=9`；GN-004 audit 3000/3000/0（1e4 级） | **成立** | C-AD-7 |
| 7 | **构建期注入 1.086–2.612（<5）** | `pre_reverify2/summary.json` ratio=**1.0858**；`build_injection.json` ratio=**1.5853**；Leaf-3 `race.json` ratio=**2.6117**；isolated rerun `rerun/artifacts/summary.json` ratio=**1.4285**；全部 <5；Leaf-2 race 0/4（紧读 98,018 / 121,422 + reader 397）；GN-004 audit race 2 reader threads、build complete、0 errors（未复测 p95 比值） | **<5 判据成立** | HC-2 / EC-3 |
| 8 | **f38 103/37** | `f38.json`：exit 0、103 passed + 37 subtests；Leaf-3 `probe_f38_refix` PASS；GN-004 audit 独立跑四套件 = 103 + 37 | **成立** | EC-3 |
| 9 | **Leaf-3 59/59 独立** | `independent.json.summary={criteria_pass:59, criteria_fail:0, redfirst_all_non_tautological:true, selfcheck_all_passed:true}`；pre-fix `independent.pre_fix.json={criteria_pass:54, criteria_fail:3}`，3 FAIL 对应 3 条 P1；GN-004 audit 独立 16/16（不重复其 59 条全部判据） | **成立（在其判据域内）** | EC-3 / EC-5 |
| 10 | **半片 ≠ 完整；timeout ≠ 空；I-7** | `publish_faults.json` / `not_ready_three_way.json`：half `not_ready(partial)`、timeout `{state:timeout}`、complete `ok`；`schema.json`：`items=0+pending` → `is_confirmed_empty=false`，`complete+items=0` → `true`，`timeout` → `false`；GN-004 audit 复现同方向 | **成立** | C-AD-10 / I-7 |
| 11 | **旧代回退 / 双坏不返回空** | `publish_faults.json`：gen1(1000)→gen2(1500)，坏当前 manifest → `fallback_used=true`、旧代 1000 行逐 id 一致；双坏 → `corrupt`、`is_confirmed_empty=false`；Leaf-3 `independent.json` 同步 PASS | **成立** | HC-1 / EC-1 / EC-3 |
| 12 | **写面 / 契约未越界** | `public/schema/anchor/*` mtime 11-14 早于 WP-06；`sharding.py` stdlib-only（GN-004 audit AST：`__future__, errno, hashlib, json, os, pathlib, re, sqlite3, threading, time, typing`）；`runtime.py`/`sqlite/storage.py` 无 sharding 引用且 mtime 早于 WP-06；无 protected 写证据 | **成立（非机械 diff，见 O-8）** | EC-2 / SC-2 |

### 3.2 三条 P1：修复真实性（不是改判据/改测试）

| P1 | pre-fix 红证 | 修复（产品事实） | post-fix 独立证据 | 判定 |
|---|---|---|---|---|
| **WP06-PUBLISH-RACE** | `pre_fix/summary.json` `overall=FAIL`，race 2/4，`CUI-E-920`；`pre_fix/publish_race.json` | `_sharing_violation` + `_replace_with_retry`（`sharding.py:114-135`），`_atomic_write_bytes`（`:138-144`）与 shard DB 替换（`:846-851`）均走 retry；`os.replace` 唯一出现在 retry 内 | `build_injection.json` race 0/4；Leaf-3 `race.json` 0/4；GN-004 audit race 0 errors、build complete | **closed** |
| **WP06-RESUME-NO-REUSE** | `independent.pre_fix.json` `resume_a_complete_not_rebuilt` / `resume_b_complete_not_rebuilt` = FAIL（3/3、9/9 重建） | `_plan` 把 `candidate_gen/candidate_watermark` 传入 `_shard_matches(entry,generation,watermark)`（`:749` / `:787-803`），不再读尚未赋值的 `self._generation/self._watermark` | `independent.json` 0/0 rebuilt；`repro_resume.log` fresh 0/10；GN-004 audit 10/10 mtime unchanged | **closed** |
| **WP06-READ_SHARD-OK-ITEMS** | `schema.pre_fix.json` `readiness.ok.valid=false`（`ok+items` 触发 `additionalProperties:false`） | `read_shard(..., with_items: bool=False)`（`:922-928`），默认 `{state,rows}`；`read_all` 仍 `with_items=True`（`:1008`） | `schema.json` `ok_default_valid=true`、`ok_with_items_invalid=true`；GN-004 audit 默认 ok 过 schema、旧形状独立判 invalid | **closed** |

### 3.3 假闭合 / 自审替代检查

- **未发现假闭合**：pre-fix 红证（`independent.pre_fix.json`、`schema.pre_fix.json`、`race.pre_fix.json`、`pre_fix/summary.json`）完整保留；post-fix 报告与组包均写「未闭合」；变更档写「未做 GN-004 / 人类验收」。
- **未发现自审替代**：Leaf-3 verifier 文件头声明只 import 产品 + stdlib + jsonschema（我 grep 确认无 `probe_wp06` import）；Leaf-2 与 Leaf-3 的 run 目录/证据分离；本次 GN-004 audit 又是第三套独立探针（不复用两者断言）。
- **边界（诚实披露）**：GL-A 三叶同组，组内「独立」不等于组织级独立；因此本审查不把「59/59」当作最终闭合，只作为 Leaf-3 判据域内的独立证据。最终闭合仍须 GN-004 汇总 + 人类 `[V]`。
- **无 SOFT_BLOCK**：SB-A 方向漂移=否（仍沿 per-shard manifest/后台/resume/五值方向）；SB-B 假闭合=否（实体文件齐全、pre-fix 红证保留、报告不宣称闭合）；SB-C 批量模板化=否（无 `[V]` 模板化确认记录）。

### 3.4 三值状态

| 检查点 | 三值 | 依据 |
|---|---|---|
| C-AD-7 索引可删重建 / O(N) / 断点续跑 / final=unique=N / dup=0 | **已闭合（本 WP 证据域）** | Leaf-2 跨进程 3/3、9/9 + Leaf-3 0 rebuilt + GN-004 audit fresh 10/10；pre-fix 红证保留 |
| C-AD-10 五值 / 半片≠完整 / timeout≠空 / I-7 | **已闭合（本 WP 证据域）** | 五值 schema 全 valid、key-set 两两不同；half/timeout/complete 三路；I-7 双向 |
| 1e5 baseline ≤5s | **已闭合** | 1.5296 / 1.6512 / 1.7806 三跑均 ≤5s |
| 构建期注入 <5× | **已闭合** | 1.0858 / 1.4285 / 1.5853 / 2.6117 四跑均 <5；GN-004 未复测 p95 |
| f38 103/37 | **已闭合** | Leaf-2/Leaf-3 + GN-004 audit 三源一致 |
| 1e6 / 1e7 / 1e8（C-AD-17 外层） | **未闭合（按计划不跑）** | 组契约明确 1e6 仅分层标注；残差已披露；不得写成已测 |
| LAND-VERIFY / LAND-GN004 / 人类 `[V]` | **未开始** | 组包与 STATUS 明确「未闭合」 |
| 通道 B（dev/live） | **BLOCKED(no_dev_live_boundary)** | 组契约声明本 WP 不使用 dev/live；见 O-9 |

---

## 4. 观察项（阻断点：无；以下均非产品阻断）

| ID | 观察项 | 条件 | 证据 | 处置建议 |
|---|---|---|---|---|
| **O-1** | **锚点状态未传播**：`checklist.md` C-AD-7/C-AD-10/C-AD-17 仍「未测」，而 `tasks.md` WP-06 行已写「实现/独立核验完成（1e5 1.53–1.65s；resume 3/3,9/9；f38 103/37；59/59）；待 GN-004/人类」 | SC-3 / HC-3 / EC-6 | `.trae/specs/f37-anchor-discovery/checklist.md:38,41,48`；`tasks.md:61,142` | `[V]` 前把 C-AD-7/10 更新为「WP-06 PASS（Leaf-2 + Leaf-3 + GN-004 audit run `20261115T161257Z_24408`）」；C-AD-17 写「1e5 PASS；1e6 未跑/分层标注」。不得把 checklist 留在「未测」而让 LAND-VERIFY 读成未验 |
| **O-2** | **冻结 API 签名与实际不一致**：组契约 §2 写 `read_shard(shard_id, *, timeout_s=None)`；产品新增 keyword-only `with_items: bool=False`（`:922-928`），默认严格五值，`with_items=True` 返回 `{state,rows,items}`（非 `Readiness` schema 形状） | HC-3 / SC-2 / EC-3 | `GL_A_WP06_GROUP_CONTRACT.md §2`；`sharding.py:922-928,1243-1260`；`GL_A_WP06_STATUS.md` 残差已提「需显式 with_items=True」 | 在组契约 §2/变更档登记该 additive 参数与「默认严格五值、items 仅通过 `read_all`/显式 opt-in」的口径；避免下游把 `with_items=True` 当冻结五值消费 |
| **O-3** | **探针 aggregate 汇总与 Leaf-3 P1 未合流**：`artifacts/summary.json` 的 `findings` 仅列 `WP06-PUBLISH-RACE`（Leaf-2 生成时点早于 Leaf-3），且 aggregate 级 `redfirst_all_non_tautological=false`（aggregate 自身 `red_first` 为空；per-phase 均为 true，`red_first_aggregate` 17 条） | HC-3 / EC-3 | `artifacts/summary.json:835-855, 898-900`；`verify/independent.json.closures` 两条；`GL_A_WP06_STATUS.md` 残差 | 在 group status/change doc 已列三 P1 的基础上，给 `artifacts/summary.json` 加注「aggregate 只覆盖 Leaf-2 phases；两条后续 P1 见 Leaf-3」；修正或忽略 aggregate 级 `redfirst` 字段，避免自动门误读 |
| **O-4** | **1e5 记录区间未被本次第三跑复现**：Leaf-2 1.529614s、Leaf-3 1.651203s、GN-004 audit **1.780632s**（均 ≤5s）；记录区间 1.53–1.65 是两次跑，第三跑高约 7.8% | HC-1 / D-T4 | `baseline_1e5.json`；`independent.json.numbers`；`gn004/WP06/evidence_f40/.../stdout.log` | 把口径写成「1.53–1.78s（三跑，均 ≤5s）」或标注 GN-004 值；性能波动归 D-T4，不转写产品红 |
| **O-5** | **零片 manifest 边界（代码审读，未实测）**：`_manifest_problems` 不要求 `shards` 非空；`read_all` 对 `total=0` 会得 `complete_count==total==0`、`coverage_state=complete`、`status=ok`、`items=[]`，`is_confirmed_empty=True`。正常 builder 不会产出零片，但被篡改成 schema-valid 空片 manifest 时，reader 可能把「无片」当「确认空」 | HC-1 / EC-3 / SC-3 | `sharding.py:240-268, 1023-1053, 1142-1157`；`shard_manifest.schema.json` 无 `minItems` | 低优先：加「期望片数/`shards` 非空」守卫，或登记为对抗边界残差；不影响当前 WP-06 正常路径 |
| **O-6** | **half-shard 是术后构造状态，不是真实写到一半的崩溃**：`child_half` 先完整 build，再删 final DB、写 `b"half-written-shard"` 的 `.tmp`、改 manifest partial，再 `os._exit(7)`；`child_partial` 才是真实在 shard 边界 abrupt exit。语义等价（reader 只看文件态），但不是 C-AD-7「断电」的最强形态 | D-T3 / EC-3 | `probe_wp06.py:1513-1539`（child_half）、`:1492-1510`（child_partial）；`resume_final_unique.json` child B `complete_before=9` | 若 C-AD-7 的「可断电续跑」按字面要求，补一次真实 mid-write kill（fsync/replace 窗口）；否则在残差标注「状态级 half-shard，非真实掉电」 |
| **O-7** | **一次历史未加锁 >30s 运行（已披露）**：Leaf-2 §7.7 自述一轮复验曾未加 `heavy_case_lock` 跑 37.5s；之后全部改用 F40 + 全局重活锁。最终证据均在 F40 + lock 下 | §4.13 / v46 流程纪律 | `LEAF2_REPORT.md §7.7`；`runs/all_reverify2_locked/time_wall.json`；`runs/all_reverify_locked` | 保留披露；最终证据不受影响。后续同类重跑必须走 F40 + `heavy_case_lock`；不需要为此重开产品结论 |
| **O-8** | **无 git 机械 diff**：仓库 `main` 无提交，`modules/模块14_崔判官系统/**` 与 `public/schema/anchor/**` 均 untracked；「未改 protected / runtime / sqlite」只能以 mtime + 符号 grep + AST 静态核对取证，不能做行级 diff | HC-3 / EC-3 | `git status`（全部 `??`）；`runtime.py`/`sqlite/storage.py` mtime 早于 WP-06；`sharding.py` stdlib-only | 与 WP-05 同口径登记为取证边界；若需机械证明，后续建立 baseline commit/snapshot |
| **O-9** | **无生产接线 / 无 dev-live 通道 B**：`runtime.py`/`sqlite` 无 sharding 引用；`sharding.py` 当前是独立模块，HTM1 reader 消费仍属「后续注入接入」；组契约显式 `BLOCKED(no_dev_live_boundary)` | HC-1 / EC-2 / EC-6 | `runtime.py` grep 0；`GROUP_CONTRACT.md §1` 通道 B；`STATUS.md` 残差 | 不是 WP-06 产品缺陷；但不得把「模块级证据」读成「HTM1 端到端/真实运行期已接入」。留待 HTM1 接入后补通道 B 与生产调用方 |

---

## 5. 未独立验证项（不得伪装已证伪）

1. **未复跑 Leaf-3 的 59 条全部 criteria**。本次 GN-004 audit 只独立复现 16 项关键判据（1e5、五值、I-7、fresh resume、race、f38、unit、static）；其余 static/detail 判据（如 `_resolve_db` 全分支、`manifest.prev` 逐 id 精确性、`read_all` coverage 计数细节）采信 Leaf-3 实体证据，未逐条重跑。
2. **未复测构建期 p95 ratio**。GN-004 audit 只做并发 reader + build complete/0 errors；1.086 / 1.4285 / 1.5853 / 2.6117 的 p95 数值为采信 Leaf-2/Leaf-3 原文，非本次复算。GPU/CPU 负载变化可能改变比值（D-T4）。
3. **未做真实 mid-write / 掉电 kill**。half-shard 为术后构造状态（O-6）；child_partial 为 shard 边界 abrupt exit。未覆盖 fsync/os.replace 窗口的真实掉电。
4. **未做行级 git diff**。模块与 schema untracked（O-8）；「未改 protected/runtime/sqlite」为 mtime + grep + AST 静态证据，非机械 diff。
5. **未做 1e6/1e7/1e8**。按组契约与任务要求只跑 1e4/1e5；C-AD-17 外层为「未跑/分层标注」，不得写成已测。
6. **未验证生产调用方**。`sharding.py` 无 runtime/sqlite/HTM1 调用；本审查只验模块级契约，不验端到端注入。
7. **未复核 Leaf-3 的 `rerun_probe_isolated.py` 内部逐行逻辑**。我读了其入口与产物，但未逐行审计其「重定向 ARTIFACTS/RUNS/TMPBASE」的全部副作用；其隔离 rerun 产物与原始探针产物分开，未见写兄弟证据。
8. **我的 audit 自身器械自检缺口（如实披露）**：未内置 RSS 断言（由 F40 `resources.json` 执行：child_rss_max=149.02MB <1GB、avail_min=8579.7MB ≥6144MB）；未做 `jsonschema` 版本锁定（本机 4.25.1）；未做真实掉电。上述缺口不影响本次 16/16 的行为结论。
9. **task_id**：本审查节点未捕获自身 `task_id`（无 task 工具返回），按规则不自报；被审叶 task_id 引自组契约，未由我独立回填核对（属拉起方义务）。

---

## 6. 后续动作

1. **可继续**：WP-06 实现与证据链足以提交 LAND-VERIFY / 人类 `[V]`；**但不得写「已闭合」**，且 `[V]` 时人类须同时看到 §4 的 O-1/O-2 与 O-5/O-6 边界。
2. **建议 `[V]` 前修正（锚点/契约一致性，非产品阻断）**：
   - O-1：更新 `checklist.md` C-AD-7/10/17 的状态与证据指针（C-AD-17 明确 1e5 PASS、1e6 未跑）。
   - O-2：在组契约 §2 与变更档登记 `with_items` additive 参数及「默认严格五值、items 仅 `read_all`/显式 opt-in」。
3. **建议 LAND-VERIFY 或组包补注**：
   - O-3：在 `artifacts/summary.json` 或 group status 加注「aggregate 仅 Leaf-2 phases；两条后续 P1 见 Leaf-3」；修正 aggregate `redfirst` 字段。
   - O-4：把 1e5 口径写成「1.53–1.78s（三跑，均 ≤5s）」或附 GN-004 audit 值。
4. **残差登记（不阻断）**：O-5 零片 manifest 守卫、O-6 真实 mid-write kill、O-7 历史未加锁运行、O-8 无 git diff、O-9 无生产接线/通道 B。
5. **人类知悉（1 项）**：WP-06 的「59/59」是 Leaf-3 判据域内的独立证据，不是组织级闭合；本次 GN-004 audit 只独立复现 16 项关键判据。最终闭合仍须 LAND-VERIFY + GN-004 汇总 + 人类 `[V]` + G2 closeout。

---

## 附录 A · GN-004 独立 audit 结果原文摘要

`gn004/WP06/evidence_f40/gn004_wp06/01_probe_gn004_wp06_audit.py/stdout.log`（`run_id=20261115T161257Z_24408`，PASS，34.304s/120s，child_rss_max=149.02MB，avail_min=8579.7MB，orphans=[]）：

- `baseline_1e5`：elapsed **1.780632s**（≤5s）；rows=100000；unique=100000；duplicates=0；10 片 per-shard manifest 存在且 schema valid；`read_shard(ok)` 默认 `{state,rows}` 过 schema，旧 `ok+items` 判 invalid（RED 成立）。
- `five_values`：states=`not_ready,ok,timeout,failed,corrupt`；五 key-set 两两不同；全部过 `definitions.readiness`；RED `five_values_distinct` 成立。
- `i7`：empty items=0 / coverage complete / confirmed empty=true；partial items=0 / coverage partial / confirmed empty=false；timeout confirmed empty=false。
- `resume_fresh_object`：reused=**10/10**，`mtime_changed_shards=[]`，final=3000/unique=3000/dup=0；RED `resume_rebuilt_complete` 成立。
- `race`：reader_queries=53，status=complete，rows=5000，errors=[]；RED `race_build_complete` 成立。
- `f38`：103 passed + 37 subtests；`product_unit`：16 passed；RED counts 判据均成立。
- `static`：import roots = `__future__, errno, hashlib, json, os, pathlib, re, sqlite3, threading, time, typing`；`read_shard.with_items` 默认 False。

## 附录 B · 证据一跳

- 组包：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP06/{GL_A_WP06_GROUP_CONTRACT.md,GL_A_WP06_STATUS.md}`
- 产品：`modules/模块14_崔判官系统/cui/core/sharding.py`（`:79,120-144,390-457,580-708,711-803,805-908,922-1260`）
- 冻结 schema：`public/schema/anchor/shard_manifest.schema.json`（`:133-237` `definitions.readiness`）、`injection_segment.schema.json`（`:164-305` I-7 `allOf`）
- Leaf-2 探针：`impl/wp06/probe_wp06.py`、`artifacts/**`、`runs/all_reverify2_locked/**`
- Leaf-3 独立：`impl/wp06/verify/verify_wp06.py`、`independent.json`、`VERIFY_WP06.md`、`runs/*_refix/**`
- GN-004 audit：`gn004/WP06/probe_gn004_wp06_audit.py`、`gn004/WP06/evidence_f40/gn004_wp06/**`
- 基线：`.trae/specs/f37-anchor-discovery/{spec.md §13.2.5/§13.3.7, topology.md §10.4, tasks.md §2 WP-06, checklist.md C-AD-7/10/17}`
- 变更档：`.trae/documents/20261115_模块14_WP06_冷启动分片.md`
