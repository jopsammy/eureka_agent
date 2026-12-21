# PRE-VERIFY 独立核验报告（CUI 鲁棒性前置批）

> **第二轮复审（G-2/G-3/M-1..M-5）追加见 §11**；**第三轮 G-6 复审见 §12**；§0–§10 为第一轮结论，原样保留，不抹历史。
>
> **行号基准（F-10 更正）**：§0–§11 的 `cui/api.py` 行号基于 **G-6 补修前（13:07 版）**；G-6 补修（`api.py` mtime **13:18:56**）后行号已位移，旧→新映射见 **§13.1**。`cui/core/runtime.py`（mtime 13:07:04）另因 G-2/G-3 有 +1~+21 漂移，亦见 §13.1。§12 / §13 按最终版对齐。**历史结论未改。**

- 日期：2026-11-13
- 角色：PRE-VERIFY（独立核验叶，general；叶角色，不宣称整体闭合）
- 方法：`popper-sword-coding` 六步（观测面 / 参照通道 / 结构性触发 / 先红 / 红归因 / 收口）
  + **手法 7 变因对照 / 消融**（把每项修复打桩回「修复前行为」看坏态是否重现）
- 立场：**不采信 FIX 自述**；PASS 均附独立复跑输出 + 代码事实（file:line）+ 复算
- 只读：产品代码 / 四锚 / `prebatch/evidence/**`；只写：`prebatch/verify/**`
- 未跑 dev/live；未重启核/桥；无窗；代码级时间墙（单案 ≤120s / 整轮 ≤120s / stall 30–90s / RSS<1GB / avail≥6144MB / finally 清理）

---

## 0. 结论速览

| 项 | 判定 | 说明 |
|---|---|---|
| PRE-F1 ROOT 1B 篡改 | **PASS（合同注入）+ GAP + MISMATCH** | 1B 翻转独立复现 `CUI-E-213`；但 **ROOT 旧代回退仍 ready/verify ok**（GAP）；两处代码注释称「not ready」与行为不符（MISMATCH） |
| PRE-F2 CAS blob 删除 | **PASS + MISMATCH + GAP** | 删 blob 独立复现 `ok=False + missing_content`；**`FsCas.stat` 实为整对象读取+解压+哈希**（成本声明不符，MISMATCH）；非 typed 端口异常被当可达（GAP，低） |
| PRE-F3 ghost / registry 丢失 | **PASS + GAP** | ghost→`CUI-E-304`；registry 删除→journal head 复原且 seq 不回退；**registry+journal 双丢时 ready + seq=0**（GAP） |
| PRE-F4 partial 读侧 | **PASS（元数据级）+ GAP** | partial→`not_ready=True`/`CUI-E-900`，complete→False；**`tree.entries` 仍返回全量**（显式 guard 为 opt-in，GAP）；无 per-shard manifest（元数据级） |
| f38 定向回归 | **PASS** | 独立复跑 `103 passed, 37 subtests passed`（与 FIX 一致）；测试文件自 2026-11-04 未改动 |
| 四锚齐备 / 吸收 | **PASS（可作执行前锚点）+ 1 处编号 MISMATCH** | 五件齐备；8 态/40/16/10 场景/D1–D8/16 裁决/验收回退均在；未把 BLOCKED/UNDECIDABLE 写成 PASS |
| FIX 的 RED/GREEN 方法学 | **GAP（RED 侧同 build 恒真补集）** | RED=GREEN 的逻辑补集；补以「修复前 lifecycle 证据 + 本叶消融」后红绿对比成立 |
| 能否进入 GN-004 | **是（附条件）** | 合同注入全 PASS 且残余风险已登记；GAP 应交 GN-004/人类裁决是否阻断 PRE 门 |

> **整体未闭合**：本报告只是核验输入；最终归 GL-PRE / GN-004 / 人类。

---

## 1. 独立复跑（4 案，F40 唯一入口）

**命令**（经 `test_reports/_harness/test_entry_adapter.py`，`--parallel 2`，无窗）：

```text
python test_reports/_harness/test_entry_adapter.py \
  --evidence-dir .../prebatch/verify/runs/verify_independent \
  --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --parallel 2 \
  --case-id root_mismatch --script .../evidence/probe_root_mismatch_v2.py --script-arg --results-dir --script-arg .../probe_results/root_mismatch \
  --case-id cas_missing --script .../evidence/probe_cas_missing_v2.py ... \
  --case-id checkpoint_bad --script .../evidence/probe_checkpoint_bad_v2.py ... \
  --case-id reader_not_ready --script .../evidence/probe_reader_not_ready_v2.py ...
```

- `run_id=20261113T045651Z_11660`，`counts={PASS:4}`，`wall_actual_total=6.962s`，`exit 0`
- 每案九件套齐全（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`），`orphans=[]`，`creationflags=134217728 (0x08000000)`
- 证据：`prebatch/verify/runs/verify_independent/{root_mismatch,cas_missing,checkpoint_bad,reader_not_ready}/`
  + `prebatch/verify/runs/verify_independent/probe_results/<case>/<case>.json`

| 案 | 独立观测（我的复跑） | 器械自检 | RED/GREEN |
|---|---|---|---|
| root_mismatch | `attach_error=CuiError`, `code=CUI-E-213`, `state=null`；写回后 `state=ready, tree.verify.ok=true, runtime.verify.ok=true` | `len=32`、sha 前后变化（`199a254d…`→`a3845c16…`）、恢复 sha 复原 | red_ok=true / green_ok=true |
| cas_missing | `verify={ok:false, missing_content:["a0.md"], checked:3}`；`cas.get→CUI-E-202`；写回后 `ok=true` | baseline entries=3、blob 删除前 8B、删除后文件不存在 | red_ok=true / green_ok=true |
| checkpoint_bad | ghost→`CUI-E-304`；registry 删除→`state=ready, seq=2, root=14e7158a…`（与丢失前一致）；新 checkpoint `seq=3` | registry 行确改写、registry 文件确删除、journal identity 帧 2（seq 1,2，manifest 齐备） | 3 组均 red_ok/green_ok=true |
| reader_not_ready | partial→`not_ready=true, manifest_status=partial, guard=CUI-E-900`；complete→`false`；reopen 仍 partial | partial 已发布且持久、entries 命中 5 | red_ok=true / green_ok=true |

> 结论：4 案观测与 FIX `RESULTS.md` 一致，但**此结果仅证明「当前 build 行为符合合同」**；不单独证明修复承重（见 §2）。

---

## 2. 消融（手法 7）：修复是否真的承重

**脚本**：`prebatch/verify/ablation_probe.py`（本叶自写，只读产品代码，临时打桩，`finally` 还原）
**执行**：F40 `--case-id verify_ablation`，`run_id=20261113T045815Z_24832`，14.292s，exit 0
**证据**：`prebatch/verify/runs/verify_ablation/ablation_results/ablation.json`

| # | 消融（打桩回修复前） | 修复后观测 | 消融后观测 | 判定 |
|---|---|---|---|---|
| F1 | `CuiRuntime._check_root_pointer = no-op` | `CUI-E-213` / not ready | **`state=ready`, 无错误** | 修复承重 ✅ |
| F2 | `WorkspaceRuntime._content_reachable = True` | `verify.ok=false + missing_content` | **`verify.ok=true`** | 修复承重 ✅ |
| F3 | `CuiRuntime._require_root_resolvable = no-op` | ghost→`CUI-E-304` | **`state=ready`** | 修复承重 ✅ |
| F4 | `WorkspaceRuntime.readiness = 恒 not_ready=False` | partial→`not_ready=true`/`CUI-E-900` | **`not_ready=false, manifest_status=complete`** | 修复承重 ✅ |

> 这补上了 FIX 方法学的缺口：FIX 的 `redgreen` 在**同一个修复后 build** 上跑 RED 与 GREEN，RED 失败 ⇔ GREEN 成立（逻辑补集），单独不足以证明「判据能红」。修复前的 lifecycle 证据（2026-11-13 10:56/11:00，见 §5）+ 本消融共同构成真正的红→绿对比。

---

## 3. 代码事实核对（file:line）

### PRE-F1（`cui/api.py` / `cui/adapters/fs/storage.py` / `cui/core/runtime.py`）

- 恢复时读 32B `ROOT`，与 registry 各记录 `digest` 比对；不在集合 → `CUI-E-213`：`api.py:487-511` ✅
- 测试注入（32B 首字节 `^=0xFF`）独立复现拦截（§1）✅
- **GAP — ROOT 旧代回退仍 ready**：`raw_root` 命中「旧代 digest」时只置 `_root_pointer_rollback="older_checkpoint"` 并继续：`api.py:512-518`；`_health_gates_ok` **只检查 `_root_pointer_stale`，不检查 rollback**：`runtime.py:690`。
  - 我的独立观测：把 `ROOT.prev`（上一代 digest，合法 32B）写回 `ROOT` → `state=ready, reasons=[], verify_ok=true`，`diagnostic_attr=older_checkpoint`，**`status()` 无该诊断字段**（`diagnostic_exposed_in_status=false`）。
  - 另测：`ROOT` 截断为 31B 且 `.prev` 合法 → 同样 `ready` + rollback 诊断（`read_root` 只校验长度并回退 `.prev`：`storage.py:276-291`）。
  - 该行为被变更档 §5.4-1 诚实登记为「保留既有 ready」；但 **`api.py:449-451` 与 `runtime.py:687-689` 的注释都写「not ready / never silently ready」——与行为不符（MISMATCH）**。
  - 该路径受 f38 `FC27-E` 五时点测试约束（`tests/test_cui_anti_disaster.py:1186-1237` 注入 `ROOT` 短写并要求 `.prev` 回退有效），故「直接改 not-ready」需先评估该测试；登记 GAP，不判产品红。
- `_check_root_pointer` 对 `len(raw_root) != 32` 直接 `return`（`api.py:493-494`）：单看此处是 fail-open，但 `_health_gates_ok` 会对 `len != 32` 返回 False（`runtime.py:699-700`），组合后为 degraded（fail-closed）。✅

### PRE-F2（`cui/core/runtime.py` / `cui/adapters/fs/cas.py`）

- `verify` 在文件 hash 之后逐目标做 CAS 可达性：`runtime.py:1339-1344`；缺失 → `missing_content` + `ok=False`：`runtime.py:1345-1354` ✅
- 跳过条件是「无真实 `object_oid`」：`runtime.py:1361-1368`；真实 `RootTree` 条目均带 `object_oid`（`tree.py:819`）；我独立抽查 100 文件树：**100/100 有 `object_oid`，无假绿跳过**。`_FakeTree` 仅 `content_oid`（`tests/test_cui_core.py:243-247`），按设计跳过。
- **MISMATCH — 成本声明不符**：变更档 §5.1 称「只做对象可达性（stat）…不读全量字节」。实际 `FsCas.stat` = `_read_immutable`（整文件读）+ `decompress`（整对象解压）+ `content_oid`（对原始字节哈希）：`cas.py:291-302`。我的复算：含 1 MiB blob 的 verify 期间 CAS 读取 **1,272,480 B**（`reads_full_blob=true`），耗时 0.78s。结论：语义正确，但成本描述应改为 O(对象字节)（verify 非热路径，风险可接受）。
- **GAP（低）— 非 typed 端口异常 fail-open**：`_content_reachable` 对非 `CuiError` 异常返回 True：`runtime.py:1382-1383, 1391-1392`；`_require_root_resolvable` 对未知异常 `return`：`api.py:544-546`。`FsCas` 自身把 `OSError→CUI-E-200`、缺文件→`CUI-E-202`（`cas.py:275-290`），故生产路径不触发；但自定义/替身端口可能静默当可达。

### PRE-F3（`cui/api.py` / `cui/core/runtime.py`）

- ghost root：`_require_root_resolvable` 逐个候选 `cas.stat`，`CUI-E-202` 累积后抛 `CUI-E-304`：`api.py:520-553` ✅（独立复现）
- registry 缺失 → `_restore_publisher_from_journal` 从 `reverse_delta` 的 `checkpoint_root/checkpoint_seq` 取 head：`api.py:555-617`；journal 帧新增 `checkpoint_manifest_oid/checkpoint_coverage`：`runtime.py:1094-1098` ✅（独立复现 seq=2→新 seq=3）
- 失败路径：
  - `replay_journal` 抛异常 → `_root_pointer_stale` → `_health_gates_ok` False → degraded：`api.py:567-571` + `runtime.py:690` ✅ fail-closed
  - `_require_root_resolvable` 抛 `CUI-E-304` → 传播 → `create_runtime` 失败 ✅ fail-closed
  - **GAP — head 为 None 时静默返回**：`api.py:584-585`。我的独立观测（registry + journal 双丢、`ROOT` 仍为合法 32B）：`state=ready, seq=0, root=null, reasons=[]`（`not_ready=true` 仅因 `root_ref` 为空）。即「身份全丢」时 runtime 仍 ready 且 seq 归零，未按合同「显式 UNKNOWN」处理（合同原文：registry 删除 → journal head **或显式 UNKNOWN**；禁止 seq=0）。属双故障 GAP，非本批单注入合同 FAIL。
  - 附注：带 marker（`publish_checkpoint_marker`）的 checkpoint 不写 `reverse_delta` 身份；若 registry 丢失且最新仅为 marker，只能回退到上一个 reverse_delta 检查点（未在本批注入范围内，登记为潜在边界）。

### PRE-F4（`cui/core/runtime.py`）

- `_manifest_status`：无 root→`undecidable`，否则 coverage ∈ {complete,partial,undecidable}：`runtime.py:1469-1479` ✅
- `readiness`：`state != ready` ∨ 无 root ∨ manifest≠complete ⇒ `not_ready=True`：`runtime.py:1481-1502` ✅
- `read_guard`：partial→`CUI-E-900`；undecidable/no_checkpoint→`CUI-E-901`：`runtime.py:1504-1515` ✅（我另测无 checkpoint：`CUI-E-901`）
- `status()` 透出 `not_ready/manifest_status/ready_for_readers`：`runtime.py:1517-1529` ✅
- **GAP — 读路径 opt-in**：partial 下 `tree.entries` 仍返回 5 条（我的观测），强制 guard 未落；合同只要求「读侧可区分」，故判 PASS，但「未就绪不得等价完整」仅对显式调用者成立（变更档 §5.4-4 / 四锚 R-10 已登记）。
- **GAP — `complete` 由调用方声明**：`coverage` 是 checkpoint 参数；无 `ShardManifest`/分片校验（spec §13.2.5、WP-06 为后续）。`readiness` 信任该元数据。

---

## 4. f38 独立回归

- 命令（经 F40，`--cwd modules/模块14_崔判官系统`，`run_id=20261113T045853Z_8400`）：
  `python -m pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider`
- 结果：**`103 passed, 37 subtests passed in 32.56s`**，F40 `PASS`、exit 0、`wall_actual=34.378s`、`wall_violation=false`、`orphans=[]`
- 与 FIX 声称的 `103 passed, 37 subtests passed in 30.29s` **一致**（仅耗时差异）
- 断言是否放宽：四个测试文件 `LastWriteTime` 均为 **2026-11-04**（早于本批），全文无新增 `skip`/`xfail`；`_FakeTree` 仍只带 `content_oid`（`test_cui_core.py:243-247`），PRE-F2 按「仅真实 `object_oid`」跳过——**实现适配测试替身，不是放宽断言**。

---

## 5. 方法学评估（D-T1 / D-T2 / D-T5）

1. **RED 侧非独立**（GAP，D-T1 邻域）：4 个 v2 探针的 `redgreen` 都在修复后 build 上执行；`red_ok` ⇔ `GREEN` 的否定，属逻辑补集，不能单独证明「判据有区分力」。**补救**：修复前 lifecycle 证据（`lifecycle/evidence/results/*.json`，2026-11-13 10:56/11:00）确证坏态：root_mismatch `state=ready`、cas_missing `verify.ok=True`、checkpoint_bad `seq=0`、reader_not_ready `UNDECIDABLE`；本报告 §2 消融再次独立复现坏态。⇒ **红→绿对比成立**，但 FIX 自述的 `redfirst_all_non_tautological=true` 口径应降级为「counterfactual self-check」。
2. **器械自检**：4 案自检均证明观测动作发生（sha 变化、blob 消失、registry 改写、partial 已持久），非恒真；`machinery_all_passed=true` 可采。
3. **D-T5 契约漂移（已实测确认）**：原 `lifecycle/evidence/probe_reader_not_ready.py` A 段 `product_has_no_reader_not_ready_gate`（断言「产品无 not_ready」）在 PRE-F4 后失效。
   - 我经 F40 独立复跑旧探针（`run_id=20261113T050418Z_5144`，证据 `runs/verify_dt5/**`）：该子检查 **`passed=False`**，探针自身 verdict = `UNDECIDABLE(product_has_no_reader_not_ready_surface)`，**不是产品红**。
   - 已显式登记 **superseded**（`RESULTS.md §1.5`、`spec.md §13.6`、`note.md R-10`）；本批绿证只认 v2 探针。✔ 未把旧探针当绿证。
   - 卫生建议（非阻断）：旧探针文件仍可执行，建议 owner 下次触及时在文件头加 `SUPERSEDED` 横幅，防止未来误跑把 stale 断言读成产品红。
4. **超时/空语义**：探针用显式 `assert`，无「超时当空」；F40 六值未出现 TIMEOUT/STALL。

---

## 6. 四锚核验（`.trae/specs/f37-anchor-discovery/`）

| 检查 | 结果 |
|---|---|
| 五件齐备（spec/topology/tasks/checklist/note） | ✅ 均存在，日期 2026-11-13 |
| 吸收 3 FAIL + `reader_not_ready` | ✅ spec §13.4 D1–D4 + §13.6；checklist §1；tasks PRE-T1；note §5 |
| 吸收 gap-plan WP-01..08 | ✅ spec §13.1/13.2/13.5；topology §1.1；tasks §2；checklist C-AD |
| 吸收 lifecycle 8 态 / 40 合法 / 16 非法 / 10 场景 / D1–D8 | ✅ §13.3.1/13.3.2/13.3.3/13.0.1/13.4（复算 6+6+4+6+5+6+3+4=40；16 非法逐条；56 有序对） |
| 吸收 16 项裁决 Q1–Q16 + OQ-J..R | ✅ spec §13.7（推荐+影响+映射），未代裁 |
| 验收 / 回退 | ✅ spec §13.5/13.9；topology §7；tasks 回退列；checklist §4/§6 |
| 三值状态、无 BLOCKED/UNDECIDABLE→PASS | ✅ PRE 行写「修复已落 + F40 PASS，待独立核验/GN-004」；G-PRE 明示「门未盖章」；通道 B=`BLOCKED(no_dev_live_boundary)`；checklist 明示「本文件不产生 PASS」 |
| G2=N/A 理由 | ✅ 成立（本叶禁写 `current-note.md`，rules-5 §1.4 G2 归主线程），并在 tasks §1.1 / note §2.1 留「主线程在人类 [V] 后执行」；**不得**据此认为全局已同步 |
| 过时 / 冲突点 | ⚠ 1 处编号不一致：`note.md §5` 映射写「tasks §5 R-1/R-10」，但 `tasks.md §5` 只有 R-1..R-9（PRE 残差为 R-9）。**MISMATCH（文档级，低）** |
| 可作执行前锚点 | ✅ 是（附本报告 GAP；落地门仍由 GN-004/人类裁定） |

---

## 7. 残留风险 / GAP / MISMATCH（逐条）

| # | 类别 | 项 | 证据 | 影响 / 建议 |
|---|---|---|---|---|
| G-1 | GAP | ROOT 旧代回退（合法旧 digest / 截断+`.prev`）→ `ready` + `verify ok`，诊断不可见 | `api.py:512-518`；`runtime.py:690`；ablation `F1_rollback` | 回滚类指针攻击不被拦截；两处注释与行为矛盾。建议后续契约批决定「显式 degraded」并评估 `FC27-E`（`test_cui_anti_disaster.py:1186-1237`） |
| G-2 | GAP | registry+journal 双丢（ROOT 仍 32B）→ `state=ready, seq=0, root=null` | `api.py:584-585`；ablation `F3_identity_total_loss` | 违反「禁止 seq=0」的 fail-closed 意图；`not_ready=true` 仅部分兜底。建议 head=None 且 ROOT 存在时标 UNKNOWN |
| G-3 | GAP | 读侧 guard 为 opt-in，`tree.entries` 在 partial 下仍返回全量 | `runtime.py:1504-1515`；ablation `F4_readiness.partial.tree_entries_count=5` | 合同「可区分」成立；「未就绪不得等价完整」仅对显式调用者成立（已登记 R-10-4） |
| G-4 | GAP | `complete` 由调用方声明，无 ShardManifest/分片校验 | `runtime.py:1469-1479`；spec §13.2.5（WP-06 未开始） | PRE-F4 为元数据级；半片语义待 WP-06 |
| G-5 | GAP（低） | 非 typed 端口异常被当 CAS 可达 / root 可解析 | `runtime.py:1382-1383,1391-1392`；`api.py:544-546` | 生产 `FsCas` 全是 typed error，不触发；自定义端口有静默风险 |
| M-1 | MISMATCH | 变更档称 `stat` 可达性「不读全量字节」，实际整对象读+解压+哈希 | `cas.py:291-302`；ablation `F2_cost`（1,272,480 B / 1 MiB blob） | 文档/成本口径修正；verify 非热路径，低风险 |
| M-2 | MISMATCH | `api.py:449-451` / `runtime.py:687-689` 注释称旧代回退「not ready / never silently ready」，行为为 ready | 同 G-1 | 注释与行为不一致，应修正注释或实现 |
| M-3 | MISMATCH（文档） | `note.md §5` 引「tasks §5 R-1/R-10」，tasks 只有 R-1..R-9 | `tasks.md:127-139`；`note.md:123` | 编号对齐即可 |
| M-4 | MISMATCH（描述） | 组契约 PRE-F4 注入写「partial checkpoint + 半片 manifest」，实现只有 `coverage` 字符串 | 组契约 §1.1；`runtime.py:1469-1479` | 判据本身满足；「半片 manifest」措辞超前于实现 |
| M-5 | MISMATCH（方法学） | FIX `redfirst_all_non_tautological=true` 的 RED 为同 build 补集 | §2、§5 | 口径降级为 counterfactual；红绿对比以 lifecycle 证据 + 本消融为准 |
| U-1 | UNDECIDABLE | marker-only checkpoint 在 registry 丢失后的 head 精度 | 代码事实（`_persist_reverse_delta` 仅普通 checkpoint 调用，`runtime.py:1077-1107`） | 未注入验证，不报红/绿；登记为后续边界 |

> 未发现：产品 FAIL（冻结合同四项注入全部独立通过）、器械假绿、BLOCKED/UNDECIDABLE 被写成 PASS、测试断言放宽。

---

## 8. 是否可进入 GN-004

**是（附条件）**：

1. 四项冻结注入均被独立复现为 fail-closed（§1），修复承重经消融证实（§2），f38 回归无损（§4），四锚齐备且未虚报 PASS（§6）。
2. 条件：G-1（ROOT 旧代回退 ready）、G-2（身份双丢 ready+seq=0）虽超出本批冻结注入，但属 PRE-F1/PRE-F3 的同语义边界；请 GN-004 / 人类裁决其是否阻断 PRE 门。若要求「ROOT 指针任何非最新代即非 ready」，需另立契约批并同步 f38 `FC27-E` 测试。
3. 本核验不宣称整体闭合；最终验收归 GN-004 / 人类。

---

## 9. 写面自证

**已写（仅本目录）**：

- `test_reports/f37/drift/anchor-discovery/prebatch/verify/VERIFY_REPORT.md`
- `test_reports/f37/drift/anchor-discovery/prebatch/verify/ablation_probe.py`
- `test_reports/f37/drift/anchor-discovery/prebatch/verify/runs/verify_independent/**`（F40 九件套 + probe_results）
- `test_reports/f37/drift/anchor-discovery/prebatch/verify/runs/verify_ablation/**`
- `test_reports/f37/drift/anchor-discovery/prebatch/verify/runs/verify_f38/**`
- `test_reports/f37/drift/anchor-discovery/prebatch/verify/runs/verify_dt5/**`（旧探针 D-T5 复跑，只读脚本 + 本目录证据）

**未写**：产品代码、四锚、`prebatch/evidence/**`、`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、其它 spec。
**未执行**：dev/live、核/桥重启、pip 安装、弹窗。
临时目录：`tempfile.mkdtemp` 由探针 `finally` 清理。

---

## 10. task_id 台账（本叶）

- 本叶**无嵌套委派**（未拉起任何子代理）。
- 本叶 `task_id` 由**拉起方 GL-PRE** 从 `task` 工具返回结果逐字捕获；按 `rules-7-a`，本叶**不自述、不自填**。GL-PRE 需在 `GL_PRE_GROUP_CONTRACT.md §6` 与 `tasks.md §3.1` 回填。
- 消融脚本自报：`ablation_probe.py` 经 F40 独立子进程运行，**不是** subagent，无 `task_id`。

---

## 11. G-2 复审（第二复验轮，2026-11-13 13:13–13:15）

> 触发：FIX 按第一轮 G-2/G-3/M-1/M-2/M-5 反馈补修。本节为**独立复验**，不采信 FIX 自述；
> §0–§10 保留第一轮历史结论，本节给出**当前有效**status。

### 11.1 独立复跑（5 案，F40）

- `run_id=20261113T051311Z_19560`，`counts={PASS:5}`，`wall_actual_total=8.069s`，exit 0，`orphans=[]`，无窗
- 证据：`prebatch/verify/runs/verify_independent_g2/**`（九件套 + `probe_results/<case>/*.json`）
- 五案（原 4 + G-2）均 `machinery_all_passed=true`、`green_all_passed=true`、RED 反事实自检成立：

| 案 | 我的独立观测 |
|---|---|
| root_mismatch | `CUI-E-213` / state null；写回后 ready + verify ok |
| cas_missing | `ok=false, missing_content=["a0.md"]`；写回后 ok |
| checkpoint_bad | ghost→`CUI-E-304`；registry 删除→seq=2/root 一致；新 ckpt seq=3 |
| reader_not_ready | partial→`not_ready=true` + `CUI-E-900`；**`read_entries()`→CUI-E-900**；`tree.entries` 仍 5 条；complete→`read_entries()` 放行 |
| checkpoint_double_loss | 双删+ROOT 保留→`state=degraded, seq=0, root=null, reasons=["checkpoint_registry_unresolved"], root_pointer.stale=checkpoint_registry_unresolved`；写回 registry→ready seq=2/root 复原 |

### 11.2 G-2 专项（本叶自写探针，不只看 FIX JSON）

**探针**：`prebatch/verify/verify_g2_probe.py`；**执行**：F40 `run_id=20261113T051420Z_28660`（8.437s，exit 0）
**证据**：`prebatch/verify/runs/verify_g2_special/g2_results/verify_g2.json`

| 子项 | 观测 | 判定 |
|---|---|---|
| 注入自检 | registry/journal 确删除，ROOT 仍 32B，丢失前 seq=2/root=`14e7158a…` | 器械成立 |
| **G-2 修复后** | `state=degraded, seq=0, root=null, reasons=["checkpoint_registry_unresolved"], not_ready=true, root_pointer.stale="checkpoint_registry_unresolved"` | **PASS（fail-closed）** |
| **G-2 消融（修复前）** | 打桩 `_restore_publisher_from_journal=no-op` → `state=ready, seq=0, reasons=[], stale=null` | **坏态重现 → 修复承重** |
| 恢复 | 写回 registry → `state=ready, seq=2, root=14e7158a…, stale=null` | PASS |
| 全新边界（registry+journal+ROOT+ROOT.prev 全删） | `state=ready, seq=0, not_ready=true, reasons=[]` | 合同明示的「全新工作区才静默」边界，接受 |
| 代码 | `cui/api.py:586-599`（head None 且 ROOT 存在 → stale） | 与行为一致 |

**结论：G-2 已闭合**（修复 + 独立复现 + 消融证明承重 + 恢复证据齐备）。唯一保留：ROOT 也缺失时仍静默 ready+seq=0 —— 属合同声明的 fresh 边界，且此时 `not_ready=true` 对读者告警。

> **新发现 G-6（同族窄口，GAP）**：registry 文件仍存在、但最新记录的 `root`/`manifest_oid` 字段被删（记录级损坏）时，`_restore_publisher` 在 `api.py:445-447` 提前 `return`，**不进入** `_restore_publisher_from_journal` 的新守卫。我的独立注入：`before={ready, seq=1}` → `after={state=ready, seq=0, root=null, reasons=[], root_pointer.stale=null, not_ready=true}`。即**记录级 root 缺失**仍可静默 ready+seq=0（与 G-2 同语义、不同分支）。未在冻结合同注入内，故不推翻 G-2 闭合；登记为 G-6，建议后续把「records 存在但 latest.root 缺失」也置 `_root_pointer_stale`。

### 11.3 G-3 专项

同 §11.2 探针：

| 场景 | `read_entries()` | `tree.entries` | 判定 |
|---|---|---|---|
| 无 checkpoint | `CUI-E-901`（reason=no_checkpoint） | — | PASS |
| partial | `CUI-E-900`（field=read, reason=partial） | 仍返回 5 条 | PASS（guard 生效 + f38 兼容） |
| partial（重开） | `CUI-E-900` | 仍返回 5 条 | PASS |
| complete | 放行（4 条） | — | PASS |
| complete（再发布） | 放行（6 条） | — | PASS |

**结论：G-3 已闭合（受 guard 的读入口层面）**。残留（可接受）：`tree.entries` 仍为无 guard 的 opt-out 路径（为 f38 保持），「未就绪不得等价完整」仅对调用 `read_entries()` 的读者成立；代码 `cui/core/runtime.py:1518-1536`。

### 11.4 M-1..M-5 复核

| ID | 复核结果 | 依据 |
|---|---|---|
| **M-1** | **PASS（文档已对齐）** | 变更档 §5.1 改为「成本 O(对象字节)（读+解压+哈希）」、RESULTS §3.1 同；我复测 verify 读 **1,275,538 B**（1 MiB blob），`reads_full_blob=true` —— 文档与实现一致 |
| **M-2** | **PASS** | `api.py:449-453` / `runtime.py:687-690` 注释已改为「旧代回退=保持 ready + `_root_pointer_rollback` 诊断」；`status()` additive 增 `root_pointer:{rollback,stale}`（`runtime.py:1550-1553`）；我实测 rollback=`older_checkpoint` 可观测 |
| **M-3** | **MISMATCH（未修，待 SPEC）** | `note.md §5` 仍引「tasks §5 R-1/R-10」，`tasks.md §5` 只有 R-1..R-9（残差=R-9）；四锚 mtime 12:48–12:51 未动 |
| **M-4** | **MISMATCH（延后，WP-06）** | 组契约仍写「半片 manifest」，实现为 coverage 元数据；spec §13.2.5 的 ShardManifest 仍属后续 |
| **M-5** | **PASS（口径已更正）** | RESULTS §3.2 / 变更档 §5.4 已把 RED 定义为「修复后同 build 反事实自检」，红→绿由修复前 lifecycle 证据 + 本叶消融共同支撑；不再把 `redfirst_all_non_tautological=true` 单独当红绿对比 |

### 11.5 f38 独立回归（第二轮）

- `run_id=20261113T051442Z_35848`，F40 `--cwd modules/模块14_崔判官系统`，同一 pytest 子集
- **`103 passed, 37 subtests passed in 28.77s`**，`status=PASS`、exit 0、`wall_actual=30.443s`、`orphans=[]`
- 与 FIX 声称一致（其 32.53s）；测试文件 mtime 仍 **2026-11-04**，无断言放宽

### 11.6 四锚同步状态（待同步，非本叶可改）

四锚 `spec.md/tasks.md/checklist.md/note.md` **mtime 12:48–12:51**（早于 FIX G-2 轮 13:08），经检索：

- spec/tasks/checklist/note **均无** `double_loss` / `G-2` / `read_entries` / `5 案` / `root_pointer`；
- `spec.md §13.6` 仍写 4 案、`run_id=044425`（历史轮），PRE 门仍为「PRE-F1..F4」；
- `tasks.md` PRE-T1 仍「4 案 F40 PASS」；`checklist.md §1` 仍只有 PRE-F1..F5。

⇒ **四锚与当前实现漂移（5 案 + G-2/G-3）**。本叶按写边界不修改，标记 **「待 SPEC 同步」**；建议同步项：
① 新增 PRE-F6 = G-2 双丢（证据 `verify/runs/verify_independent_g2/checkpoint_double_loss/**`）；
② PRE-F4 行补 `read_entries()` 证据；
③ 引用本轮 5 案 run（FIX `20261113T050825Z_21216` / VERIFY `20261113T051311Z_19560`）；
④ 修正 M-3 的 R-9/R-10 编号；⑤ 更新 G-1/G-5 残余与 status().root_pointer 可观测性。

### 11.7 第二轮结论（当前有效）

| 项 | 第一轮 | 当前 |
|---|---|---|
| PRE-F1 1B 篡改 | PASS+GAP+MISMATCH | **PASS（GAP 保留）**；MISMATCH 已修 |
| PRE-F2 CAS | PASS+MISMATCH+GAP | **PASS**；M-1 已对齐；G-5 保留 |
| PRE-F3 ghost/registry | PASS+GAP | **PASS**；G-2 已闭合 |
| PRE-F4 / G-3 | PASS+GAP | **PASS**；guard 入口已补，legacy 路径保留 |
| G-1 | GAP | **GAP（残留，可观测，可接受/后续契约批）**：旧代 ROOT 回退仍 ready，但 `status().root_pointer.rollback` 可见 |
| G-4 | GAP | **GAP（延后 WP-06）**：`complete` 仍为调用方声明，无 ShardManifest |
| **G-6（新）** | — | **GAP（同族窄口）**：registry 记录级 `root` 缺失 → `ready+seq=0`、无 stale（`api.py:445-447`）；建议并入 G-2 守卫 |
| G-5 | GAP(低) | **GAP(低，未变)**：非 typed 端口异常 fail-open（生产 FsCas 全 typed） |
| 方法学 M-5 | GAP | **PASS（口径更正）**；RED 仍是反事实自检，红绿对比由修复前证据+消融支撑 |
| 四锚 | 可作执行前锚点 | **待同步**（M-3 + G-2/G-3/5 案均未落锚） |
| f38 | PASS 103/37 | **PASS 103/37（28.77s，独立复现）** |

**G-2：已闭合。G-3：已闭合（guarded 入口）。G-1：残留 GAP（显式可观测，建议后续契约批）。G-4：延后 GAP（WP-06）。G-5：低风险 GAP（可接受）。G-6：新发现同族窄口 GAP（记录级 root 缺失）。**

### 11.8 是否可进入 GN-004

**是（附条件）**：G-2/G-3 已独立验证闭合，f38 无损，M-1/M-2/M-5 已对齐。
**条件**：建议**先由 SPEC 同步四锚**（§11.6）再交 GN-004；否则 GN-004 将按「4 案、无 G-2/G-3」审，形成锚点-实现漂移（M-3/待同步）。若人类接受漂移并先行审查，应在 GN-004 结论中显式引用本节 §11 作为实现侧证据。

### 11.9 第二轮写面自证

**已写（仅 `prebatch/verify/**`）**：
- `prebatch/verify/VERIFY_REPORT.md`（本 §11 追加；§0–§10 保留）
- `prebatch/verify/result_g2.json`
- `prebatch/verify/verify_g2_probe.py`
- `prebatch/verify/runs/verify_independent_g2/**`
- `prebatch/verify/runs/verify_g2_special/**`
- `prebatch/verify/runs/verify_f38_g2/**`

**未写**：产品代码、四锚、`prebatch/evidence/**`、`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、其它 spec。
**未执行**：dev/live、核/桥重启、pip、弹窗。

### 11.10 task_id 台账（第二轮）

- 本叶**无嵌套**；`task_id` 由 GL-PRE 从 `task` 工具返回结果逐字捕获回填；本叶不自述、不自填。

---

## 12. G-6 复审（第三复验轮，2026-11-13 13:23–13:25）

> 触发：FIX 补修 G-6（rootless latest 不再早退）。§0–§11 原样保留；本节为当前有效结论。

### 12.1 独立复跑（6 案，F40）

- `run_id=20261113T052327Z_1496`，`counts={PASS:6}`，`wall_actual_total=10.654s`，exit 0，`orphans=[]`，无窗
- 证据：`prebatch/verify/runs/verify_independent_g6/**`（六案九件套 + `probe_results/*`）
- 六案均 `machinery_all_passed=true` / `green_all_passed=true`；含 G-6 案两组 `redgreen` 均成立。
- G-6 案观测（FIX 探针，我的复跑）：
  - A（registry rootless + journal 完好）→ `ready, seq=2, root=14e7158a…, stale=null`
  - B（再删 journal，ROOT 保留）→ `degraded, seq=0, reasons=["checkpoint_registry_unresolved"], root_pointer.stale=...`
  - 恢复 → `ready, seq=2, root 一致`

### 12.2 G-6 专项（本叶自写探针 + 修复前消融）

**探针**：`prebatch/verify/verify_g6_probe.py`；**执行**：F40 `run_id=20261113T052426Z_28640`（5.287s，exit 0）
**证据**：`prebatch/verify/runs/verify_g6_special/g6_results/verify_g6.json`

| 子项 | 修复后 | 消融（修复前 `_restore_publisher`：rootless 早退） | 判定 |
|---|---|---|---|
| **A** registry 最新行删 `root`/`manifest_oid`，journal 完好 | `ready, seq=2, root 一致, stale=null`（journal 重建，不 seed 不完整记录） | `ready, seq=0, root=null, stale=null`（坏态重现） | **PASS（承重）** |
| **B** A + 删除 `journal.log`，ROOT 保留 32B | `degraded, seq=0, reasons=["checkpoint_registry_unresolved"], root_pointer.stale=...` | `ready, seq=0, reasons=[], stale=null`（坏态重现） | **PASS（承重）** |
| 恢复（写回 root/manifest） | A/B 均 `ready, seq=2, root 一致` | — | **PASS** |
| 正常路径 | `ready, seq=1, verify.ok=true`；重开 seq/root 不变 | — | **PASS（无回归）** |
| 代码 | `cui/api.py:428-449`（rootless 分支先 `_check_root_pointer` → `_restore_publisher_from_journal` → ROOT 存在则 stale） | — | 与行为一致 |

**结论：G-6 已闭合**（A 重建 + B fail-closed + 恢复 + 消融证明承重）。附带验证：rootless 分支不再把不完整记录 seed 进 publisher；正常路径无回归。

### 12.3 新回归 / 残留（当前定性）

| 项 | 定性 | 证据 |
|---|---|---|
| G-2 双丢 | **CLOSED（保持）** | 6 案中 `checkpoint_double_loss` PASS |
| registry 删除 + journal 回退 | **PASS（保持）** | 6 案中 `checkpoint_bad` seq=2/新 seq=3 |
| 正常路径（build/checkpoint/verify/reopen） | **PASS** | §12.2 子项 C：seq=1、verify ok、重开一致 |
| **G-1** 旧代 ROOT 回退 | **GAP（残留，可观测，可接受/后续契约批）** | `status().root_pointer.rollback="older_checkpoint"`；仍 ready |
| **G-3 余量** | **可接受（设计边界）** | guarded `read_entries()` 已闭合；legacy `tree.entries` 仍无 guard（f38） |
| **G-4** `complete` 调用方声明 | **GAP（延后 WP-06）** | 无 ShardManifest |
| **G-5** 非 typed 端口异常 | **GAP（低）** | `runtime.py:1382-1393` / `api.py:544-547` 未变 |
| **U-1** marker-only 身份精度 | **UNDECIDABLE（保持）** | 未注入；且 G-6-A 若「registry seq > journal reverse_delta head」（marker 最新）也可能回退到较低 seq，属同一未测量边界 |

**未发现新引入的产品回归**；六案 + 正常路径 + f38 均无损。

### 12.4 M-3 / M-4 状态（只报告，不改）

- **M-3：编号已对齐**——`tasks.md` 已新增 R-10（残余边界），`note.md §5` 的「tasks §5 R-1/R-10」引用现指向真实行。**残留**：`note.md §6` 的 R-10 内容仍是旧「4 条」，与 tasks R-10（G-1/G-4/G-5/U-1/G-3）不完全一致 → 轻微内容漂移（非阻断）。
- **M-4：仍存在**——`GL_PRE_GROUP_CONTRACT.md:41` 仍写「partial checkpoint + 半片 manifest」，实现为 coverage 元数据（`ShardManifest` 属 WP-06）；措辞超前于实现。

### 12.5 四锚 / 组契约同步状态（部分同步）

| 文件 | 状态 |
|---|---|
| `spec.md` | **部分**：第 236 行已写「6 案…G-6 待复验」；§13.6 表仍 4 案 + `run_id=044425`，无 G-2/G-6 行 |
| `tasks.md` | **已同步**：G-2/G-6/`read_entries`/R-10/6 案；PRE-T4 仍写「G-6 待复验」（本轮已复验，状态可更新） |
| `checklist.md` | **未同步**：无 G-2/G-6/`read_entries`/6 案 |
| `note.md` | **未同步**：无 G-2/G-6/`read_entries`；R-10 内容仍旧 |
| `GL_PRE_GROUP_CONTRACT.md` | **部分**：已加 G-2/`read_entries`；无 G-6/6 案；PRE-F4 仍写「半片 manifest」 |

⇒ 四锚**未全部同步**；请 SPEC/GL-PRE 在收口时补齐（本叶不代写）。建议：spec §13.6 增 G-2/G-6 行并改 6 案/新 run；checklist §1 增 PRE-F6；note R-10 与 tasks R-10 对齐；GL 契约补 G-6 并修正「半片 manifest」措辞。

### 12.6 f38 独立回归（第三轮）

- `run_id=20261113T052443Z_29396`，同一 pytest 子集 → **`103 passed, 37 subtests passed in 27.73s`**，exit 0，`wall_actual=29.431s`，`orphans=[]`
- 与 FIX 声称（25.54s）一致；测试文件 mtime 仍 **2026-11-04**，无断言放宽。

### 12.7 第三轮结论 / 是否可进 GN-004

- **G-6：已闭合**（独立复现 + 消融 + 恢复 + 正常路径）。
- **G-2：保持闭合。G-3：保持闭合（guarded 入口）。G-1/G-4/G-5：GAP（残留/延后/低风险，均可接受或后续批）。U-1：UNDECIDABLE（未测量）。**
- **是否可进 GN-004：是（附条件）**。条件：建议先同步 `checklist.md` + `note.md` + `spec.md §13.6` + GL 契约的 G-6/6 案；否则 GN-004 的证据面/交接面仍按 4 案、无 G-2/G-6 审，形成锚点-实现漂移。若人类接受先行审查，GN-004 应显式引用本节 §12。

### 12.8 第三轮写面自证 / task_id

**已写（仅 `prebatch/verify/**`）**：`VERIFY_REPORT.md`（本节追加）、`result_g6.json`、`verify_g6_probe.py`、`runs/verify_independent_g6/**`、`runs/verify_g6_special/**`、`runs/verify_f38_g6/**`。
**未写**：产品代码、四锚、`prebatch/evidence/**`、`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、其它 spec。
**未执行**：dev/live、核/桥重启、pip、弹窗。临时目录由探针 `finally` 清理。

**task_id**：本叶无嵌套；`task_id` 由 GL-PRE 从 `task` 工具返回结果逐字捕获回填；本叶不自述、不自填。

---

## 13. GN-004 观察项处置（报告更正，2026-11-13）

> 性质：**只更正报告文本**。不改任何产品代码 / 四锚 / evidence / 结论；§0–§12 原文保留。

### 13.1 F-10：行号基准与旧→新映射

GN-004 指出 §3 的 `file:line` 因 G-6 补修发生位移。经核对当前工作区：

- `cui/api.py` mtime **13:18:56**（G-6 补修）；`cui/core/runtime.py` mtime **13:07:04**（G-2/G-3）。
- **§0–§11 的 `api.py` 行号并非以 13:18:56 版为准**，而是以**该次补修之前**的版本为准；故本节给旧→新映射，历史原文不重写（避免抹掉当时证据）。
- §12 / §13 已按最终版对齐。

| 符号 / 行为 | §3 旧引用 | 当前（最终版） |
|---|---|---|
| `_restore_publisher` | 419 | **419** |
| rootless 分支（G-6 新增） | — | **433-449** |
| `_checkpoint_digest` | 463 | **483** |
| `_check_root_pointer` | 483 | **503** |
| `len(raw_root) != 32` 早退 | 493-494 | **513-514** |
| `CUI-E-213` raise | 502-511 | **522-531** |
| rollback 诊断（`older_checkpoint`） | 512-518 | **532-538** |
| `_require_root_resolvable` | 520-553 | **540-573** |
| 未知端口异常 `return`（fail-open 低风险） | 544-546 | **564-566** |
| `_restore_publisher_from_journal` | 555-617 | **575-649** |
| head-None + ROOT 存在 → stale | 584-585 | **604-617** |
| `_persist_reverse_delta`（runtime） | 1074 | **1075** |
| `verify`（runtime） | 1307 | **1308** |
| `_content_reachable`（runtime） | 1356 | **1357** |
| `_manifest_status`（runtime） | 1469 | **1470** |
| `readiness`（runtime） | 1481 | **1482** |
| `read_guard`（runtime） | 1504 | **1505** |
| `read_entries`（runtime，G-3 新增） | — | **1518-1536** |
| `status` / `root_pointer`（runtime） | 1517-1529 | **1538-1572** / **1550-1553** |

> 复算方式：对当前文件逐行检索上述符号（`api.py` / `runtime.py`），并对照 `mtime`；无代码改动。
> **F-14 已更正（GN-004 第二轮）**：`_restore_publisher_from_journal` 实际止于 **L649**（L638–649 为 record 构造 + `publisher.load_records`），原记 575–637 为笔误；其余区间经复核无偏移。

### 13.2 F-11：M-4 已解（旧述作废）

- 当前 `test_reports/f37/drift/anchor-discovery/prebatch/GL_PRE_GROUP_CONTRACT.md:41` 已为：
  「partial checkpoint + **半片 fixture（本批以 `coverage=partial` 表达；per-shard manifest 归 WP-06）**」。
- 即 GL-PRE 已把原「半片 manifest」措辞更正为「半片 fixture + coverage 元数据」，并显式声明 per-shard manifest 属 WP-06。
- **据此：§12.4 的「M-4 仍存在」与 §12.5 的「GL 契约…PRE-F4 仍写半片 manifest」两句作废**，由本节取代；**结论不变**（PRE-F4 仍为元数据级、ShardManifest 延后 WP-06）。
- 同次核对：GL 契约已同步 `G-2` / `G-6` / `read_entries` / `6 案`（当前 mtime 13:45:05），§12.5 的「GL 契约部分同步」表述亦随之作废。

### 13.3 未变更项声明

- 本更正**不改**任何判定：G-6=CLOSED、G-2=CLOSED、G-3=CLOSED（guarded）、G-1=GAP（残留）、G-4=GAP（延后 WP-06）、G-5=GAP（低）、U-1=UNDECIDABLE。
- 本更正**不改** `checklist.md` / `note.md` / `spec.md §13.6` 的同步状态判断（§12.5 其余行仍有效）；四锚同步仍归 SPEC/GL-PRE。
- 本更正**未写**产品代码、四锚、`prebatch/evidence/**`、`public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、其它 spec。

### 13.4 写面 / task_id（本轮）

- 已写：`prebatch/verify/VERIFY_REPORT.md`（顶部行号基准 + 本节 §13）。
- 本叶**无嵌套**；`task_id` 由 GL-PRE 捕获回填，本叶不自述、不自填。
