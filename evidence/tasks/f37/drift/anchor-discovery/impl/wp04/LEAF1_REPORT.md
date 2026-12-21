# WP-04 · D2 边界 · Leaf-1 报告（实现 + 通道 A 探针）

- 角色：Leaf-1（叶，general）；上游 = GL-B（`landing/GL_B/WP04/GL_B_WP04_GROUP_CONTRACT.md`，唯一设计依据）
- 日期：2026-11-14；任务：`f37-anchor-discovery` 落地段 WP-04（D2 边界）
- 结论：**本叶闭合范围 PASS**（3 案经 F40 唯一入口全绿）；**不宣称 WP-04 / 整体闭合**（不越级）；通道 B 无 dev/live 边界 ⇒ 不在本叶范围（见 §6）
- **补强后（GL-B 续接，2026-11-14）**：Leaf-2 登记的两处动态证据缺口已由**仅改探针**补强 —— V1 `D2-E-ANCHOR-MISMATCH` 动态反例（contracts 案）、V2 `modified_recall` 区分力增强（recall 案，body_hash 必变 + generation==2）。产品模块 `u0_anchor_d2.py` **零改动**；既有 8 条判定断言**未改动**（只新增，见 §4/§5）。
- 纪律：`public/**` / `.anchors/**` / `.eureka/**` / CUI / 桥 / cherry / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md` / `.trae/specs/**` / `.trae/documents/**` **零写**（§7 自证）

---

## 1. 新建/修改文件清单（绝对路径）

| # | 路径 | 动作 |
|---|---|---|
| 1 | `D:\eureka_agent\modules\模块0_核适配层\u0_anchor_d2.py` | **新建**（D2 后继模块；`u0_hsg_signal.py` 零改动） |
| 2 | `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp04\build_wp04_fixtures.py` | **新建**（确定性 fixture 生成 + 真实 schema 校验） |
| 3 | `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp04\probe_wp04_d2.py` | **新建**（通道 A 3 案 + 代码级墙 + 红先证 + 器械自检）；**补强修改**：`case_recall` 增 V2、`case_contracts` 增 V1（仅探针） |
| 4 | `...\impl\wp04\artifacts\{recall,oversize,contracts}\result.json` + `f701_recall.json` / `oversize_cases.json` / `contract_cases.json` / `anchors_write_scan.txt` / `summary.json` | **新建**（制品） |
| 5 | `...\impl\wp04\artifacts\fixtures\{fixtures_manifest.json, recall_corpus\**, oversize_corpus\**}` | **新建**（`build_wp04_fixtures.py` 独立复算产物） |
| 6 | `...\impl\wp04\evidence\20261113T163740Z\**` | **新建**（F40 九件套） |
| 7 | `...\impl\wp04\LEAF1_REPORT.md` | **新建**（本报告） |

**未修改**：`modules/模块0_核适配层/u0_hsg_signal.py`（mtime 仍 2026-11-11 21:01:53）；其余禁写面见 §7。

---

## 2. 机制摘要

### 2.1 事件 → claim（`apply_change`，`u0_anchor_d2.py:718`）

- 严格词表 `add|modify|delete|rename`；非法 → `D2-E-OP`；`rename` 缺 `from` / 非 rename 带 `from` → `D2-E-RENAME`；缺 `path` → `D2-E-PATH`。**无 else upsert 分支**（对照原型 `exp3/adapters/htm1.py:301-322`）。
- `add/modify`：先取 `event_bytes` / `change["_bytes"]` → `extract_from_bytes`（**`disk_reads` 不增**，`source_state=FRESH`）；无 bytes → `extract_from_path` fallback（`reread=True` + `source_state=DEGRADED`，`u0_anchor_d2.py:788-806`）。
- `provided_anchor_id`（事件 `anchor_id`）与抽取结果不一致 → `D2-E-ANCHOR-MISMATCH`（`u0_anchor_d2.py:315-320`）。
- 抽取层**单一真相源** = 模块13 `extractors.header_declared.parse_declared_text`（`load_capture`，`u0_anchor_d2.py:159`）；不可导入 → `D2-E-CAPTURE` fail-closed，**不自造第二套解析器**。

### 2.2 delete before-image（`u0_anchor_d2.py:745-770`）

- `before_hash` 取事件值，否则 `before_hash_resolver(path)`；两者皆无 → `D2-E-BEFORE`。
- 命中即写 tombstone（`{op,path,before_hash,anchor_id,seq}`）+ 索引移除；**不读盘**（`disk_read=False`）。

### 2.3 >4KB 显式策略（`probe_bytes` `:179` / `_extract` `:213`）

| 情形 | status | source_state | 载体 |
|---|---|---|---|
| 前 4KB 命中，块在探针内 | `claimed` | FRESH | 候选行 |
| 命中但块跨 4KB | `claimed`（`policy="probe+full"`，同一份 bytes 全量解析） | FRESH | 候选行 |
| `size<=4096` 未命中 | `no_header`（**确认空**，探针覆盖全文） | FRESH | 索引行移除 |
| `size>4096` 未命中 | `oversize_blind` | **DEGRADED** | `blind_spots()`（`reason=oversize_header_beyond_probe` / `policy=visible_degraded`） |
| 读取/解析失败 | `unreadable` | DEGRADED | 显式错误证据；保留旧行（不静默当"无锚点"） |

- `is_confirmed_empty(view)`（`:875`）：`rows==0 ∧ blind_count==0 ∧ not_ready==0 ∧ timeout==0` → True；**盲区>0 必 False**（I-7 类比）。
- `blind_spots()` 只计数、不进候选行（不逐条注入、不污染候选行）。

### 2.4 候选行 / Pending（`candidate_rows` `:839`、`PendingStore` `:583`）

- `candidate_rows()` 返回 **AnchorRecord 语义**（10 字段，无 `InjectionSegment` 信封），逐条用**真实** `public/schema/anchor/anchor_record.schema.json` 校验；排序按 `(path, anchor_id)`（排序/去重/截断仍归 WP-03）。
- `PendingStore` append-only JSONL；每条过 `pending_candidate.schema.json`；`closure_relevant` **只能 None**；`pending_reason=homura_unavailable` / `state=pending` / `age_s=0.0` / `retry_count=0` / `next_retry_at=null` / `hard_ttl_at=now+24h`。
- `idempotency_key = "sha256:"+sha256(anchor_id|body_hash|extractor_version|claim_type|generation|scope_id)`（无 anchor_id 退化 content_oid 公式）；**不含 path** ⇒ rename 复用同键（实测 §3.3）。
- **不写 `.anchors`**：模块只落 pending；静态扫描 + 运行时目录断言双证（§3.4）。

### 2.5 rename / 索引（`AnchorIndex` `:457`、rename 分支 `:772-800`）

- 只迁 `path`；`anchor_id/generation/body_hash` 不变；有 bytes 则重抽并断言 id 不变（变更 → `D2-E-ANCHOR-MISMATCH`）。
- `AnchorIndex` 只提供 `upsert/delete/by_path/anchor_map/rows/rename`，**不提供全表扫描 API**（GAP-A2 边界）。

### 2.6 counters

`disk_reads / bytes_read / probe_hits / full_parses / extracted / rejected`（模块级 dict，`reset_counters()` 显式清零）。

---

## 3. 实测数据（F40 案内实测，非外推）

### 3.1 recall 案（`artifacts/recall/result.json`）

| 指标 | 实测 | 独立期望 |
|---|---|---|
| 语料文件 | 60 | 60 |
| anchor 文档 / plain | 42 / 18 | manifest 42 / 18 |
| `processed` / Δ | **12 / 12** | K=12 |
| `recall`（全期望集） | **1.0** | 1.0 |
| modified recall / added recall | **1.0 / 1.0** | 1.0 |
| `anchor_map` 规模 | 42 | 42（42−2 deleted+2 added） |
| `candidate_rows` | 42 | 42 |
| deleted 消失 | `anchor_map` 与 `candidate_rows` 均无残留 | 必须无 |
| `disk_reads` | **0** | 0（热路径零重读） |
| `bytes_read` | 0 | 0（无磁盘读） |
| `probe_hits` / `full_parses` / `extracted` | 52 / 52 / 52 | 42+8 modify+2 add |
| 无盘 case | `misc/added_00.md`、`scopes/b/added_01.txt` 磁盘不存在、仅凭 bytes 抽取成功 | 必须成功 |
| 5 份 F701（`misc/` 非注册前缀） | 5/5 可见 | C-AD-1 最小反例集 |
| 特殊路径可见 | 非 `.md`（`.txt`）、`.eureka/specs/x_00.md`、7 层深路径 全部可见 | C-AD-1 |
| **V2 modify 区分力（补强）** | 8/8 modify 锚点 `body_hash` **前后均改变** ∧ `generation==2` | 补 Leaf-2「modified_recall 不具区分力」度量局限；**不改变 recall 主判据** |

### 3.2 oversize 案（`artifacts/oversize/oversize_cases.json`）

| 文档 | size | status | source_state | bytes_read | policy | 结果 |
|---|---|---|---|---|---|---|
| `early_8kb.md`（header@0 + 8KB 正文） | 11115 | `claimed` | FRESH | 11115 | `probe+full` | 可见（候选行） |
| `late_5kb.md`（前置 5000B prose） | 5365 | **`oversize_blind`** | **DEGRADED** | **4096**（有界） | `probe_miss` | 入 `blind_spots()`、不进候选行 |
| `small_no_header.md` | 43 | `no_header` | FRESH | 43 | `probe_miss` | 确认空、非盲区 |
| `large_no_header.md` | 10815 | **`oversize_blind`** | **DEGRADED** | 4096 | `probe_miss` | 入 `blind_spots()` |

- `blind_count=2`；`is_confirmed_empty({"rows":[],"blind_count":1})` = **False**（阻止"盲区当无锚点"）。
- `disk_reads=4`（每文档一次同句柄读）；大文档未命中仅读 4096B（有界 I/O 实测）。

### 3.3 contracts 案（`artifacts/contracts/contract_cases.json`）

| 项 | 结果 |
|---|---|
| ChangeRecord 双喂 | 4 合法 **被真实 schema 接受**；4 非法 **被真实 schema 拒绝** |
| 非法 op `update` | schema 拒 + D2 `D2-E-OP` |
| `rename` 缺 `from` | schema 拒 + `D2-E-RENAME` |
| 非 rename 带 `from` | schema 拒 + `D2-E-RENAME` |
| `delete` 缺 before 且无 resolver | schema 拒 + `D2-E-BEFORE` |
| rename 语义 | `migrated=True`；`anchor_id=AD-REN` / `generation=3` / `body_hash` **均不变**；old path 消失 |
| Pending | 1 条；schema 通过；`closure_relevant is None`；`state=pending`；`pending_reason=homura_unavailable`；rename 未产生第二条（同锚点记录数=1） |
| 幂等键 | rename 前后 **同键**；键中不含 `misc/old.md` / `misc/new_name.md` |
| 候选行 | schema 通过；`origin=declared`；无 `version/generated_at/watermark/coverage` 信封 |
| 篡改行 | `source_state="FRESHISH"` → schema **必失败**（`'FRESHISH' is not one of [...]`，证明校验非恒真） |
| 磁盘 fallback | 无 bytes → `reread=True`、`source_state=DEGRADED`、`disk_reads=1` |
| `.anchors` 写扫描 | 静态 944 行 0 命中；运行时 temp 下 `.anchors` 目录 0 个（`anchors_write_scan.txt`） |
| **V1 anchor_id 不一致（补强）** | `modify` 事件 `anchor_id="AD-WRONG"` 而 event bytes 抽出的 claim id=`AD-RIGHT` → `D2-E-ANCHOR-MISMATCH`（`"event anchor_id='AD-WRONG' != extracted anchor_id='AD-RIGHT'"`）；该 fixture 本身过真实 `change_record.schema.json`（`schema_errors=[]`），证明拒绝来自 D2 语义而非 schema |

### 3.4 时间墙 / 资源（探针内建代码级墙）

| 案 | elapsed | max RSS | min avail | 墙 |
|---|---|---|---|---|
| recall | 0.258s | 37.3MB | 8476MB | 110s / step30 / stall30 |
| oversize | 0.172s | 36.9MB | 8477MB | 同上 |
| contracts | 0.151s | 37.2MB | 8483MB | 同上 |

（watchdog 线程 1s 采样；breach 即落 `result.json` 并以 2/3 退出；临时语料 `finally` 精确 `rmtree`，实测无 `wp04_*` 残留。）

---

## 4. 红先证逐条（RED 反事实必 `AssertionError` + GREEN）

| # | 判据 | RED（反事实，实际输出） | GREEN | non_tautological |
|---|---|---|---|---|
| R1 | recall 判据有区分力 | `recall == 1.0` 但**故意丢掉 1 个 add Δ** → `AssertionError: recall=0.976` | `recall<1.0 ∧ missing>0` 成立 | ✅ |
| R2 | deleted 必消失 | `assert deleted_aid in anchor_map` → `AssertionError: deleted anchor still present` | `not in anchor_map` 通过 | ✅ |
| R3 | 热路径零重读 | `assert disk_reads > 0` → `AssertionError: disk_reads must be >0` | `disk_reads == 0` 通过 | ✅ |
| O1 | >4KB 不得当 `no_header` | `assert late.status == "no_header"` → `AssertionError: must be no_header` | `== "oversize_blind"` 通过 | ✅ |
| O2 | 盲区不得当确认空 | `assert is_confirmed_empty({"rows":[],"blind_count":1}) is True` → `AssertionError: blind window treated as empty` | `is False` 通过 | ✅ |
| C1 | schema 校验非恒真 | `assert not tampered_errors`（篡改行）→ `AssertionError: tampered row accepted` | `bool(tampered_errors)` 通过 | ✅ |
| C2 | 发现器只能写 null | `assert closure_relevant is not None` → `AssertionError: closure_relevant must be set` | `all(v is None)` 通过 | ✅ |
| C3 | 幂等键不含 path | `assert "misc/old.md" in key` → `AssertionError: path found in key` | 键不含 path ∧ rename 前后同键 | ✅ |
| **V2-R** | modify 必须真的改内容（补强） | `assert not modify_body_changed`（即「modify 未改 body_hash」）→ `AssertionError: modify anchors kept their body_hash` | 8/8 `body_hash` 改变 ∧ `generation==2` 通过 | ✅ |
| **V1-R** | 事件/抽取 anchor_id 不一致必拒（补强） | 再执行一次 `apply_change`，`assert code is None`（即「不抛错」）→ `AssertionError: mismatched anchor_id accepted without error` | `code == "D2-E-ANCHOR-MISMATCH"` 逐字匹配 | ✅ |

**器械自检（观测动作确实发生，任一不成立即 UNDECIDABLE）**

| 案 | 自检项 | 实测 |
|---|---|---|
| recall | 语料文件数 = 60 = manifest.total | 60 ✅ |
| recall | anchor/plain > 0 且等于 manifest | 42 / 18 ✅ |
| recall | `processed == Δ == 12` | 12 ✅ |
| recall | `anchor_map` 规模 = 独立期望 42 | 42 ✅ |
| recall | 事件 bytes 长度 > 0 | min 353 B ✅ |
| recall | `probe_hits > 0` 且 = 42+8+2 = 52 | 52 ✅ |
| recall | `extracted` = 52、F701 文档数 = 5、注入锚点可见 | ✅ |
| recall（补强） | modify 锚点 8、before/after body_hash 均非空 | ✅ |
| oversize | 文档 4 / 抽出 4 / status 表与期望逐项一致 | ✅ |
| oversize | `probe_hits ≥ 1`、盲区 = 2、候选行 = 1 | ✅ |
| contracts | 合法 4 / 非法 4 / D2 错误码 4 / pending 1 / 候选行 1 / 扫描 944 行 | ✅ |
| contracts（补强） | anchor-mismatch 反例 1 条被 `D2-E-ANCHOR-MISMATCH` 拒绝（`anchor_mismatch_ok=true`） | ✅ |

---

## 5. F40 唯一入口证据

### 5.1 补强后最终证据（V1/V2，以本轮为准）

**run_id = `20261113T165426Z_33856`**（`exit_code=0`，`wall_actual_total=2.32s`）

| 案 | case id | status | wall_actual | exit |
|---|---|---|---|---|
| recall（含 V2） | `01_probe_wp04_d2.py` | **PASS** | 1.066s | 0 |
| oversize | `02_probe_wp04_d2.py` | **PASS** | 0.534s | 0 |
| contracts（含 V1） | `03_probe_wp04_d2.py` | **PASS** | 0.544s | 0 |

证据根：`test_reports/f37/drift/anchor-discovery/impl/wp04/evidence/20261113T165426Z/`（**新目录，未覆盖旧证据**）；三案九件套齐全；`orphans=[]`（`ignored_os_helpers=[]`）。
既有目录保留：`20261113T163731Z/`（首次审批前置拒绝，诚实留痕）、`20261113T163740Z/`（补强前绿证）。

### 5.2 补强前绿证（保留，供对照）

**run_id = `20261113T163740Z_32456`**（`exit_code=0`，`wall_actual_total=1.67s`）

| 案 | case id | status | wall_actual | exit |
|---|---|---|---|---|
| recall | `01_probe_wp04_d2.py` | **PASS** | 0.55s | 0 |
| oversize | `02_probe_wp04_d2.py` | **PASS** | 0.542s | 0 |
| contracts | `03_probe_wp04_d2.py` | **PASS** | 0.543s | 0 |

证据根：`test_reports/f37/drift/anchor-discovery/impl/wp04/evidence/20261113T163740Z/`
九件套（每案齐全）：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；聚合 `summary.json` + `adapter.log`。
`orphans`: **`[]`**（`ignored_os_helpers=[]`，`kill_method=null`）。

命令（实际执行；PowerShell 单行）：

```
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f37/drift/anchor-discovery/impl/wp04/probe_wp04_d2.py --script-arg recall ^
  --script test_reports/f37/drift/anchor-discovery/impl/wp04/probe_wp04_d2.py --script-arg oversize ^
  --script test_reports/f37/drift/anchor-discovery/impl/wp04/probe_wp04_d2.py --script-arg contracts ^
  --evidence-dir test_reports/f37/drift/anchor-discovery/impl/wp04/evidence/<UTC> ^
  --case-timeout-s 120 --whole-timeout-s 300 ^
  --approved-overrun --approval-ref "GL_B_WP04_GROUP_CONTRACT_s5_whole300"
```

**诚实登记（一次前置拒绝）**：按任务给定命令（`--whole-timeout-s 300`、无审批旗标）首次运行被适配器**前置拒绝**——`approval_ok=False reason=whole_timeout_s=300.0s>120s requires --approved-overrun (approval_required)`，`counts={BLOCKED:3}`、`total_wall=0.041s`、未 spawn。依据组契约 §5「whole ≤300s」补 `--approved-overrun --approval-ref` 后复跑 PASS。**该拒绝不构成产品红/绿**，两次命令与结果均可在 `evidence/` 与 `adapter.log` 复核。

---

## 6. 残差（本波次不闭合；不得写成已闭合）

| ID | 缺口 | 本叶处置边界 | 去向 |
|---|---|---|---|
| **GAP-D1** | CUI `change/add/unlink` vs HTM1 `modify/add/delete` 词表 | 只证明**消费端不猜**：非法 op 显式 `D2-E-OP`、schema 也拒；CUI 侧映射**未改** | WP-02 / 桥 |
| **GAP-D2** | 事件无 anchor_id/scope；>4KB 静默丢；delete 无 before image | 事件 bytes 热路径（`disk_reads==0`）已证；>4KB 显式盲区已证；delete before（事件/resolver）已证且不读盘；`anchor_id` 可选、不一致即拒 | 内容层 reverse 真值归 WP-02；`(path,content_oid)` 连接键归 WP-08 |
| **GAP-A2** | 注入段全扫 O(N) | 本模块**不提供全表扫描 API**（仅 `by_path/anchor_map/rows`）；`rows()` 是索引内容非磁盘枚举；O(k) 注入段归 WP-03 | WP-03 |
| **GAP-S1** | RDCW 溢出静默丢事件 | 未触碰变更源；D2 侧无静默丢：无事件即无 Δ | WP-05 |
| F8-G1 | >4KB 无逐条 visibility 字段 | 按片级 `source_state=DEGRADED` + 盲区清单降级，**未加契约字段** | 回 WP-01 s0601 |
| 通道 B | MDLT 无 dev live boundary | 本叶未做（不跑 dev/live）⇒ `BLOCKED(no_dev_live_boundary)`，**不得写 PASS** | 落地后按 checklist §3 |
| C-AD-5 preflight 拒绝 | pending→闭合 preflight 拒绝 | 本叶只证 `closure_relevant=None` + 只产候选；preflight 拒绝实现归 WP-08 | WP-08 |
| rename 源缺失 | `from` 无对应索引行 | 显式 `migrated=False`（不静默新增行）；该语义归 WP-08 对账 | WP-08 |
| 事件 bytes 截断 | 若上游给的部分 bytes 命中 header 但 JSON 不完整 | 显式 `unreadable`（`D2-E-CAPTURE` 证据），不猜；上游截断归 WP-02/05 | WP-02/05 |

**Leaf-2 动态证据缺口（本轮补强，已闭合于探针层）**：

| ID | 缺口 | 处置 |
|---|---|---|
| V1 | `D2-E-ANCHOR-MISMATCH` 只有静态代码，无动态反例 | contracts 案新增 `anchor-mismatch` 子例 + 动态 RED/GREEN（§3.3/§4），**产品模块零改动** |
| V2 | `modified_recall` 对「modify 未真正生效」无区分力 | recall 案新增 8/8 `body_hash` 改变 ∧ `generation==2` 断言 + RED/GREEN（§3.1/§4），**不改变 recall 主判据** |
| nit | 探针内保留未引用死常量（`_assert_recall` 之外的历史残留） | **按 GL-B 指示保留**为已登记 nit，避免无谓产品/探针改动 |

---

## 7. 写面自证

**实际写过的全部路径**（`D:\eureka_agent\` 前缀）：

1. `modules\模块0_核适配层\u0_anchor_d2.py`（新建；**补强轮零改动**）
2. `test_reports\f37\drift\anchor-discovery\impl\wp04\build_wp04_fixtures.py`（新建；**补强轮零改动**）
3. `test_reports\f37\drift\anchor-discovery\impl\wp04\probe_wp04_d2.py`（新建；**补强轮修改**：`case_recall` V2、`case_contracts` V1）
4. `test_reports\f37\drift\anchor-discovery\impl\wp04\artifacts\**`（新建；含 `fixtures/**` 确定性语料与 manifest；补强轮更新 `recall/`、`contracts/`、`summary.json`）
5. `test_reports\f37\drift\anchor-discovery\impl\wp04\evidence\20261113T163740Z\**`（补强前绿证）
6. `test_reports\f37\drift\anchor-discovery\impl\wp04\evidence\20261113T165426Z\**`（**补强后** F40 九件套）
7. `test_reports\f37\drift\anchor-discovery\impl\wp04\LEAF1_REPORT.md`（新建 + 补强更新）
8. 系统临时目录 `%TEMP%\wp04_{recall,oversize,contracts}_*`（**finally 已删除**，复核 0 残留）

**确认未写（mtime / 扫描双证）**：

| 禁写面 | 证据 |
|---|---|
| `modules/模块0_核适配层/u0_hsg_signal.py` | mtime 仍 `2026-11-11 21:01:53` |
| `.anchors/` | mtime 仍 `2026-11-08 09:44:51`；运行时 temp 下 `.anchors` 目录 0 个 |
| `.eureka/` | mtime 仍 `2026-11-01 21:21:08` |
| `public/**` | 仅只读（`load_schema` 读 3 份 schema、`build_wp04_fixtures` 读 3 份 schema；无写 API） |
| CUI / `u0_http_bridge.py` / cherry / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md` / `.trae/specs/**` / `.trae/documents/**` | 未触碰 |

---

## 8. 判定

- 本叶交付（D2 模块 §2/§3/§4 口径 + 3 案探针 + 制品 + F40 九件套 + 本报告）：**PASS（叶级闭合候选）**；**补强后结论不变**（V1/V2 仅加探针判据，既有 8 条判定断言未改动、未放宽）。
- **不宣称** WP-04 闭合、不宣称 C-AD-1/5/13 整体 PASS（需 Leaf-2 独立核验 + GL-B 收口 + GN-004/人类）。
- 无 `BLOCKED` / `UNDECIDABLE` 项落在本叶交付范围内；通道 B 按契约登记 `BLOCKED(no_dev_live_boundary)`（非本叶范围）。
- 产品模块 `u0_anchor_d2.py` 在补强轮**零改动**（mtime 未变），已验证行为保持不变。
