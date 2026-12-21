# PREBATCH EVIDENCE · CUI 鲁棒性前置批（4 项修复 + G-2 / G-6 补修）

- 日期：2026-11-13
- 角色：FIX 叶（general，叶；不宣称整体闭合）
- 变更档：`.trae/documents/20261113_模块14_CUI鲁棒性前置批.md`
- 执行入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口，无窗）
- 约束：单案 ≤120s / 整轮 ≤120s（未触发 300s 审批门）/ stall 30s / step 30s / RSS<1GB / avail≥6144MB / finally 清理

---

## 1. 六案 F40 正式执行（4 项原修 + G-2 双丢 + G-6 rootless）

- run_id：`20261113T051949Z_28508`
- evidence 根：`test_reports/f37/drift/anchor-discovery/prebatch/evidence/runs/20261113_prebatchFIX_g6_131948/`
- counts：`{PASS: 6, FAIL: 0, BLOCKED: 0, UNDECIDABLE: 0, STALL: 0, TIMEOUT: 0}`，adapter exit 0
- `whole_wall=120.0s`，`wall_actual_total=16.988s`；六案 `wall_violation=false`、`orphans=[]`
- 资源：adapter RSS ≤27.5MB；child RSS ≤~39MB；avail ≥7000MB
- `cmd.json` `creationflags=134217728 (0x08000000 = CREATE_NO_WINDOW)`
- 九件套（每案）：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json` 全部存在
- 历史轮次（保留可复算）：`20261113T050825Z_21216`（5 案，16.0s，`runs/20261113_prebatchFIX_g2_130825/`）；`20261113T044425Z_41076`（4 案，12.308s，`runs/20261113_prebatchFIX_final_124425/`）；`20261113T044116Z_43408`（4 案，11.691s，`runs/20261113_prebatchFIX_124116/`）。本文件以下逐案证据路径以本轮 `..._g6_131948/` 为准。

> 说明：首次以 `--whole-timeout-s 300` 调用被 F40 审批门 `BLOCKED(approval_required)`（未 spawn，exit 2，见 `runs/20261113_prebatchFIX_124104/`）。按 ≤120s 重跑得正式结果；该 BLOCKED 目录保留为审批门证据，不是本批绿证。

### 1.1 PRE-F1 root_mismatch — **PASS**

- 证据：`runs/20261113_prebatchFIX_g6_131948/root_mismatch/` + `runs/20261113_prebatchFIX_g6_131948/probe_results/root_mismatch/root_mismatch.json`
- 关键观测：ROOT 32B 首字节翻转 1B（sha `e97be36d…`→`ca0c1605…`）后重开 → `attach_error=CuiError`、`attach_error_code=CUI-E-213`；`state=null`（attach 未进入 ready）、无 `verify ok`。
- 红先证：RED `assert attach_error is None and state == "ready"` → `AssertionError`（red_ok=true）；GREEN 显式 typed error → 通过；`non_tautological=true`。
- 恢复证据：写回 ROOT 原始字节（sha 回到 `e97be36d…`）→ 重开 `state=ready`、`tree.verify.ok=true`、`runtime.verify.ok=true`（checked=3，missing_content=[]）。
- 器械自检：ROOT 长度=32、注入前后 sha 变化、恢复后 sha 复原；baseline entries/verify 命中（tree checked=55）。

### 1.2 PRE-F2 cas_missing — **PASS**

- 证据：`runs/20261113_prebatchFIX_g6_131948/cas_missing/` + `probe_results/cas_missing/cas_missing.json`
- 关键观测：删除 `a0.md` 的 `object_oid=581047a1…` blob 后重开 → `runtime.verify() = {ok: false, missing_content: ["a0.md"], checked: 3}`；`cas.get(object_oid)` → `CUI-E-202`（原读侧行为保持）。
- 红先证：RED `assert verify_after_delete["ok"] is True` → `AssertionError`（red_ok=true）；GREEN `ok=False + missing_content` → 通过；`non_tautological=true`。
- 恢复证据：写回同一 stored blob → `cas.get` 还原 8B、`verify.ok=true`、`missing_content=[]`。
- 器械自检：baseline entries=3 且 verify ok；blob 删除前可读 8B、删除后文件不存在。

### 1.3 PRE-F3 checkpoint_bad — **PASS**

- 证据：`runs/20261113_prebatchFIX_g6_131948/checkpoint_bad/` + `probe_results/checkpoint_bad/checkpoint_bad.json`
- ghost root：registry 最新行 root/manifest_oid 改为 ghost `dc6dd7da…` → 重开 `attach_error=CUI-E-304`（root 不可解析），非 ready。
  - RED `assert attach_error is None and state == "ready"` → `AssertionError`；GREEN typed error → 通过。
  - 恢复证据：恢复 root/manifest 原值 → `state=ready`、`last_root` 与注入前一致、`revert_enabled=true`。
- registry 删除（journal 回退）：`checkpoints.jsonl` 删除后重开 → `state=ready`、`seq=2`、`root=14e7158a…`，与丢失前逐字段一致（journal `reverse_delta` 帧携带 `checkpoint_root/checkpoint_seq/checkpoint_manifest_oid`，2 帧）。
  - RED `assert after.seq == 0 and after.root is None` → `AssertionError`；GREEN head 一致 → 通过。
  - 恢复证据：写回 registry → `state=ready, seq=2, root` 复原。
- 不归零：registry 删除后新 checkpoint → `seq=3`（丢失前 2 + 1），`status.last_seq=3`。
  - RED `assert new_seq == 1` → `AssertionError`；GREEN `new_seq == before+1` → 通过。
- 器械自检：registry 行确被改写（root==ghost）、registry 文件确不存在、journal identity 帧 ≥2 且 manifest_oid 齐备。

### 1.4 PRE-F4 reader_not_ready + G-3 guarded read — **PASS**

- 证据：`runs/20261113_prebatchFIX_g6_131948/reader_not_ready/` + `probe_results/reader_not_ready/reader_not_ready.json`
- 关键观测：
  - `coverage=complete`：`readiness={not_ready:false, manifest_status:"complete", ready_for_readers:true}`，`read_guard.ok=true`，`read_entries()` 放行 6 条。
  - `coverage=partial`（发布并重开）：`readiness={not_ready:true, manifest_status:"partial", ready_for_readers:false}`；`status().not_ready=true` / `manifest_status="partial"`；`read_guard.ok=false, code=CUI-E-900, reason="partial"`。
  - **G-3 受 guard 读入口**：partial 下 `read_entries()` 抛 `CUI-E-900`（不再 opt-in）；
  - 既有读路径未封死：partial 状态下 `tree.entries` 仍可读 5 条（f38 正常读路径保持）。
  - 恢复：再发布 `complete` → `not_ready=false`、`read_guard.ok=true`、`read_entries()` 放行 6 条。
- 红先证（两组）：
  - RED `assert not_ready is False`（partial 当就绪）→ `AssertionError`；
  - RED `assert guarded_partial_error is None`（受 guard 读入口放行）→ `AssertionError`；
  - GREEN partial→True/拒读、complete→放行 → 通过；`non_tautological=true`。
- 器械自检：partial checkpoint 确已发布且重开后 `last_coverage=partial`；entries 命中 >0；guarded 读入口错误可观测。

### 1.5 G-2 checkpoint_double_loss — **PASS**

- 证据：`runs/20261113_prebatchFIX_g6_131948/checkpoint_double_loss/` + `probe_results/checkpoint_double_loss/checkpoint_double_loss.json`
- 注入：删除 `checkpoints.jsonl` **与** `journal.log`，保留 32B `ROOT`（此前 seq=2）。
- 关键观测：重开 → `state=degraded, seq=0, root=null, reasons=["checkpoint_registry_unresolved"], not_ready=true`；`status().root_pointer.stale="checkpoint_registry_unresolved"`。**不再是 ready+seq=0。**
- 红先证：RED `assert state=="ready" and seq==0` → `AssertionError`；GREEN `state != ready` + reason + `root_pointer.stale` 显式 → 通过；`non_tautological=true`。
- 恢复证据：写回 registry → `state=ready, seq=2, root=14e7158a…`，与丢失前一致；`root_pointer.stale=null`。
- 器械自检：两文件确删除、ROOT 仍 32B、丢失前 journal 有 2 条 `reverse_delta` 身份帧。

### 1.6 G-6 checkpoint_registry_rootless — **PASS**

- 证据：`runs/20261113_prebatchFIX_g6_131948/checkpoint_registry_rootless/` + `probe_results/checkpoint_registry_rootless/checkpoint_registry_rootless.json`
- 注入 A（journal 完好）：registry 文件仍在，删除最新行的 `root`/`manifest_oid`（保留 `digest`）→ 重开 `state=ready, seq=2, root=14e7158a…`，与丢失前一致（journal `reverse_delta` 重建 head）；无 stale。
- 注入 B（journal 也无）：同样删除 root/manifest **并删除 `journal.log`**，ROOT 仍 32B → 重开 `state=degraded, seq=0, root=null, reasons=["checkpoint_registry_unresolved"]`，`status().root_pointer.stale` 同值。
- 红先证（两组）：RED `assert state=="ready" and seq==0` → `AssertionError`；GREEN A=journal head 复原 / B=显式 UNKNOWN → 通过；`non_tautological=true`。
- 恢复证据：写回 root/manifest → 两组均 `state=ready, seq=2, root` 复原。
- 器械自检：registry 行确存在且无 root/manifest、journal 身份帧存在（A）、journal 确删除且 ROOT 32B（B）。

### 1.7 原探针 superseded（D-T5 契约漂移，显式登记）

原 `lifecycle/evidence/probe_reader_not_ready.py` A 段断言「产品无 `not_ready`/`quarantine` 读侧标记」（`product_has_no_reader_not_ready_gate`）。PRE-F4 落地后该断言自然失效，属 **D-T5 stale 判据（契约漂移）**，**superseded**，不得作为本批绿证。本批证据 = `probe_reader_not_ready_v2.py`。原探针 B 段为对照实现模型，亦非产品证据。

---

## 2. f38 定向回归（F40 执行）

- run_id：`20261113T052012Z_34552`
- evidence：`runs/20261113_f38regression_g6_132012/`
- 命令（经 F40，`--cwd modules/模块14_崔判官系统`）：
  `python -m pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider`
- 结果：`103 passed, 37 subtests passed in 25.54s`；F40 case `PASS`、exit 0、`wall_actual=27.334s`、`orphans=[]`、`wall_violation=false`
- 历史轮次：`run_id=20261113T050846Z_37520`（32.53s）、`20261113T044444Z_28208`（30.29s）、`20261113T044157Z_30816`（28.79s），均 `103 passed`。
- 失败归因：无失败。未放宽任何断言；唯一中途失败（开发期）为 `_FakeTree` 仅带 `content_oid` 的测试替身被 PRE-F2 误判，已按「仅对带真实 `object_oid` 的条目做 CAS 可达性」修正（不改测试）。

---

## 3. 核验发现的处理（M-1 / M-5 口径更正）

### 3.1 M-1 成本口径更正（不改实现）

上一版称 PRE-F2「只做对象可达性（stat）…不读全量字节」**不准确**：`FsCas.stat` 实际为「整对象读 `_read_immutable` + 解压 + 对原始字节重算 content_oid」（`cui/adapters/fs/cas.py:291-302`）。独立核验复算：含 1 MiB blob 的 verify 期间 CAS 读取 1,272,480 B、耗时 0.78s。
- 正确口径：PRE-F2 的 CAS 可达性检查**成本为 O(对象字节)**（读+解压+哈希），不是零字节元数据 stat；`verify` 非热路径，本批判定风险可接受。
- 本批**不为此改实现**（无正确性收益、有引入新风险）；是否改为「仅元数据/存在性」检查或引入独立 `exists()` 端口，属后续性能批。

### 3.2 M-5 RED 语义更正（方法学）

`redfirst_all_non_tautological=true` 的 **RED 是在同一「修复后 build」上执行的反事实断言**（断言坏态必失败），其 `red_ok ⇔ GREEN 的逻辑补集`，**单独不足以证明判据能红**。本批更正口径为：
- RED = 「修复后同一 build 下，坏态断言必抛 `AssertionError`」= **counterfactual self-check**（定义防恒真）；
- 红→绿对比由 **修复前 lifecycle 证据**（`lifecycle/evidence/results/*.json`，2026-11-13 10:56/11:00：root_mismatch `state=ready`、cas_missing `verify.ok=True`、checkpoint_bad `seq=0`、reader_not_ready `UNDECIDABLE`）+ **独立核验消融**（`prebatch/verify/runs/verify_ablation/ablation_results/ablation.json`，F1–F4 打桩回修复前坏态重现）**共同支撑**。
- 因此不得把 `redfirst_all_non_tautological=true` 单独读作「修复前/后红绿对比」；它只证明「判据非恒真」。

### 3.3 G-2 / G-3 / G-6 / M-2 处理

- **G-2（已修）**：`_restore_publisher_from_journal` 在 `head is None` 时读 `ROOT`；ROOT 存在 → `_root_pointer_stale="checkpoint_registry_unresolved"` → 非 ready；仅 ROOT 也缺失（全新工作区）才静默。探针 `probe_checkpoint_double_loss_v2.py` 证据见 §1.5。
- **G-6（已修）**：`_restore_publisher` 的 `root = latest.get("root")` 为空时不再早退；先 `_check_root_pointer`，再 `_restore_publisher_from_journal()` 重建 head；journal 也无法重建且 `ROOT` 存在 → `_root_pointer_stale="checkpoint_registry_unresolved"`。为免污染 DAG，rootless 分支不再 seed 不完整 registry 记录（`_by_seq`/`load_records` 延后到有 root 的正常路径）。探针 `probe_checkpoint_g6_v2.py` 证据见 §1.6。
- **G-3（已补读入口）**：新增 `WorkspaceRuntime.read_entries(prefix=None)`——先 `read_guard("read_entries")`，未就绪抛 typed `CUI-E-900/901`；`tree.entries` 保持原样（f38 兼容）。证据见 §1.4 与 `guarded_read_denies_partial` 红先证。
- **M-2（已修正）**：`api.py` / `runtime.py` 两处注释改为与行为一致（旧代 ROOT.prev 回退 = 保持 ready + `_root_pointer_rollback` 诊断，不冒充 not-ready）；`status()` 新增 additive 字段 `root_pointer: {rollback, stale}`。

---

## 4. 结论与未闭合项（叶自述，不宣称整体闭合）

- 六案均在 F40 入口 PASS；每案 RED（坏态）在修复后抛 `AssertionError` + GREEN（好态）通过；器械自检通过。
- 未启动 dev/live；未重启共享核/桥；未 pip 安装；无窗、无 orphan；写面未越界（见变更档「实施结果」与叶返回）。
- 遗留风险：
  1. PRE-F1 对「ROOT 仅回退到旧代（ROOT.prev）」保留既有 ready 行为（anti-disaster FC27-E 依赖），仅记 `_root_pointer_rollback` 诊断并在 `status().root_pointer.rollback` 露出；严格「必须等于最新 digest」需另立契约批（会改变 f38 语义）。
  2. PRE-F2 CAS 可达性仅覆盖带 `object_oid` 的条目（真实 RootTree 条目均满足）；不覆盖 blob 字节级哈希校验（超出本批范围）；成本为 O(对象字节)（见 §3.1）。
  3. PRE-F3/G-6 journal 回退依赖新增 `checkpoint_manifest_oid` 字段；历史 journal（本改动前）缺该字段时以 root 作 manifest 尝试解析，失败则显式 `CUI-E-304`。marker-only checkpoint 的 head 精度仍未注入验证（U-1，当前不可判定）。G-6 的 journal 可重建分支保留磁盘上的 rootless 记录（head 已由 journal 恢复、seq 不丢）；若后续收紧为「registry 行不完整即 UNKNOWN」需另立契约并同步本探针。
  4. PRE-F4 的 `read_entries()` 为受 guard 读入口，但 `tree.entries` 仍可绕过（按授权保持 f38 兼容）；强制所有读路径接入 guard 属后续落地批。`complete` 仍由调用方声明（无 per-shard manifest，G-4）。
  5. 非 typed 端口异常在 `_content_reachable` / `_require_root_resolvable` 仍按「未知即跳过」处理（G-5，低；生产 FsCas 全为 typed error）。
