import json, os

BASE = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122"
MATRIX_JSON = os.path.join(BASE, "COMPARISON_MATRIX_V4.json")
MATRIX_MD = os.path.join(BASE, "COMPARISON_MATRIX_V4.md")
REPORT_MD = os.path.join(BASE, "COMPARISON_REPORT_V4.md")

# ---------------------------------------------------------------- v16 JSON block
v16 = {
    "v16_role": "independent comparison leaf CMP8 (read-only evidence + test-domain report; independent recheck of V16; not the executor, not self-review)",
    "v16_appended_at": "2026-11-23",
    "v16_run_dir": "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16",
    "v16_recompute_artifact": "test_reports/r17_rerun_v4_20261122/_cmp8/cmp8_recompute_v16.json (script _cmp8/recompute_cmp8_v16.py; independent recompute from samples.jsonl)",
    "v16_method": "valid = per-sample CONTRACT_V4 §5 frozen predicate (sum of sample.valid, flag NOT trusted); percentile = nearest-rank rank=ceil(q/100*n) index=rank-1; D_total stats computed on valid samples only",
    "v16_input_sha256": {
        "samples.jsonl": "0a128d209b11175ad334b396465877f0856e4c57e21ac2735bfcff38bf6c99fa",
        "segments.jsonl": "7e277e52b52567c10e979e7251ef2dd9f5ef859c72ae9d28cb6addbb6b5c8f0b",
        "SUMMARY.json": "5ae47aebfeafe11a807dcc0a7165ef8dce6b3d6ab82ca24043f22c995f8b1ac2",
    },
    "v16_recompute": {
        "attempts": 23,
        "valid_n": 21,
        "invalid_n": 2,
        "invalid_by_class": {"invalid(dom_flip_missing)": 2},
        "invalid_by_reason": {"no_terminal_dom_flip_observed": 2},
        "natural_completion_n": 0,
        "natural_completion_cases": [],
        "dom_succeeded_vs_interrupted_n": 2,
        "dom_succeeded_vs_interrupted_cases": [
            "R17ROOTV4-S1-06-20261123T064144Z",
            "R17ROOTV4-S3-04-20261123T065319Z",
        ],
        "segments_n": 4,
        "segments_valid": {"seg1": "5/6", "seg2": "6/6", "seg3": "5/6", "seg4": "5/5 (target_met)"},
        "D_total_ms": {"n": 21, "p50": 1179.6, "p95": 1357.7, "min": 841.6, "max": 1358.4, "mean": 1175.1762},
        "identity_ms": {"n": 21, "p50": 0.0, "p95": 0.0, "min": 0.0, "max": 0.0, "mean": 0.0},
        "identity_scope": "instrument_consistency(t_ui-t_stop) — NOT cross-process identity (no A_main/B_render)",
        "max_node": {"n": 21, "min": 10, "max": 10, "all_ge_10": True},
        "case_seconds_all_attempts": {"n": 23, "p50": 43.113, "p95": 98.385, "min": 40.048, "max": 99.118, "mean": 47.6573},
        "valid_all_interrupted": True,
        "valid_t_ui_basis_set": ["state:cancelled"],
        "valid_t_ui_basis_has_kernel_or_reveal": False,
        "valid_root_dom_state_at_flip_set": ["cancelled"],
        "valid_target_terminal_basis_set": ["n/a(root arm)"],
        "valid_pre_stop_root_terminal_reason_set": ["None"],
        "per_case_seconds_mean_summary": 47.7,
    },
    "v16_recompute_vs_summary": {
        "count_attempted": {"mine": 23, "summary": 23, "match": True},
        "valid_n": {"mine": 21, "summary": 21, "match": True},
        "invalid_n": {"mine": 2, "summary": 2, "match": True},
        "invalid_by_class": {"match": True},
        "invalid_by_reason": {"match": True},
        "natural_completion_n": {"mine": 0, "summary": 0, "match": True},
        "dom_succeeded_vs_interrupted_n": {"mine": 2, "summary": 2, "match": True},
        "identity_ms": {"match": True, "all_zero": True},
        "max_node": {"match": True, "all_10": True},
        "D_total_ms": {"match": "p50/p95/min/max identical; mean 1175.1762 vs SUMMARY 1175.2 = rounding only"},
        "case_seconds": {"match": "raw (43.113/98.385/40.048/99.118/47.6573) vs SUMMARY 1-dp (43.1/98.4/40.0/99.1/47.7) = rounding only"},
        "substantive_mismatches": 0,
        "rounding_only_fields": ["D_total_ms.mean", "case_seconds.*"],
    },
    "v16_valid5_per_sample": {
        "predicate": "verdict==PASS AND pointer_mode==real AND dom_click_used is False AND trusted_n>=2 AND hit_inAnchor is True AND t_stop_from_trusted is True AND terminal_count==1 AND D_total is not None AND max_node>=10 AND identity_ms<=2",
        "valid_checked": 21,
        "pass_all": 21,
        "fail_count": 0,
        "fails": {},
    },
    "v16_real_pointer": {
        "attempts": 23,
        "pointer_mode_real": 23,
        "trusted_n_ge2": 23,
        "hit_inAnchor_true": 23,
        "dom_click_used_false": 23,
        "kpi_dom_click_count": 0,
        "smoke8_attempts": 8,
        "smoke8_all_real": True,
        "note": "V16 has 23 attempts (21 valid), not 27. '27' not observed; combined V16(23)+smoke(8)=31 attempts all real, DOM click used = 0.",
    },
    "v16_authenticity_forbidden_merge": {
        "new_batch": True,
        "archived_first_run_dir": "runs/_ARCHIVED_N21V16_blocked_resourcepressure_20261123T143549",
        "archived_first_run_verdict": "BLOCKED(resource_pressure)",
        "archived_first_run_valid_n": 10,
        "archived_first_run_counted_in_v16": False,
        "case_id_overlap": {
            "ARCHIVED_N21V16": 0, "V15": 0, "V14": 0, "V13": 0, "V12": 0,
            "V8": 0, "V7": 0, "V6": 0, "V4": 0,
        },
        "union_intersection_total": 0,
        "no_old_sample_merged": True,
    },
    "v16_completed_bucket": {
        "natural_n": 0,
        "natural_cases": [],
        "natural_in_valid_set": False,
        "excluded_from_kpi": True,
        "dom_succeeded_vs_interrupted_n": 2,
        "dom_succeeded_vs_interrupted_cases": [
            "R17ROOTV4-S1-06-20261123T064144Z",
            "R17ROOTV4-S3-04-20261123T065319Z",
        ],
        "succeeded_counted_as_stop": False,
        "succeeded_invalid_class": "invalid(dom_flip_missing)",
    },
    "v16_runtime_fix": {
        "kernel_dropout_n": 0,
        "orphan_reap_batch_reaped_n": 0,
        "orphan_reap_manual_pre_smoke": {"reaped_n": 246, "alive_after": 0, "kept_n": 0},
        "kernel_log": "test_reports/r17/arms/clean/kernel-data-70/logs/kernel_r155f_70.log",
        "win10048_total": 18,
        "win10048_unchanged_vs_diag": True,
        "shard_down_total": 6,
        "shard_down_unchanged_vs_diag": True,
        "winerror_total": 40,
        "winerror_delta_vs_diag": "28 -> 40 (+12); new lines are WinError 10053/10054 (client disconnect), NOT 10048",
        "win10048_new_in_v16_window": 0,
        "event_port_change": {
            "file": "modules/模块i_EurekaProkaryon/session/event_port.py",
            "sha256": "7cf240e620cdc29fbf818eabaf91df91c4b91a6ca5fb484d18ce618a3d38b3ec",
            "sha256_matches_claimed": True,
            "import_HttpKeepAlivePool_line": 33,
            "import_threading_line": 24,
            "_get_pool_def_line": 355,
            "HttpKeepAlivePool_instantiation_line": 359,
            "_get_def_line": 371,
            "pool_request_in__get_line": "383-385",
            "urlopen_removed_from__get": True,
            "read_face_uses_HttpKeepAlivePool": True,
        },
        "driver": {
            "file": "test_reports/r17_rerun_v4_20261122/_harness/run_r17_root_n21_v4.py",
            "sha256": "43d1bc3aa1c3eb2016b6fbf187c79d6e971101e950713cf1981fee50847a9886",
            "sha256_matches_claimed": True,
        },
        "public_contract_change": False,
        "public_files_modified_in_run_window": 0,
        "change_doc_related_files_exclude_public": True,
        "redfirst_overall": "PASS (offline RED/GREEN + ast.parse; _runtime/redfirst_runtime_v4.json)",
        "effectiveness_verdict": "effective — 10048/SHARD_DOWN 0 new in run window; read face now pooled; no public/ change",
    },
    "v16_scope_ratio": {
        "root_p50_ms": 1179.6,
        "p5_canon_p50_ms": 207.3,
        "root_p95_ms": 1357.7,
        "p5_canon_p95_ms": 258.6,
        "p50_ratio": 5.6903,
        "p95_ratio": 5.2502,
        "expected_gt_2x": True,
        "lt_1_2x_confusion_flag": False,
        "reading": "root-stop D_total ~5.3-5.7x P5 child-stop; consistent with scope difference (stop-all vs stop-one), NOT a regression (C3/C1 forbid cross-target ratio as regression).",
    },
    "v16_comparisons": {
        "C1_r17_v4_vs_r17_hist": "same target/click/oracle; V16 is a new clean batch, case_id overlap 0; D_total within R17-root historical band (no <300ms gate). Informational, not a regression claim.",
        "C2_p5_canon_vs_p5_ss": "cannot_compare — P5 same-stack (P5_SS_N21V4) valid_n=0 (UNDECIDABLE, wall budget). No P5-ss distribution exists.",
        "C3_public_decomposition": "no_data — V16 root samples carry no A_main/B_render split (only instrument-consistency identity).",
        "root_vs_p5_canon_scope": "scope-only ratio 5.69x/5.25x (>2x expected); not an equality or regression statement (CONTRACT_V4 §1/§3).",
    },
    "v16_four_value": {
        "V16": "PASS",
        "reason": "valid_n=21>=21; all 21 valid satisfy CONTRACT_V4 §5 (0 per-sample fails); no forbidden merge (case_id overlap 0); natural=0 not in KPI; succeeded(2) not counted as stop.",
        "not_undecidable": "no valid fails §5 and no sample merged from archived/old batches",
        "not_fail": "no instrument-established product anomaly on the valid set",
        "not_blocked": "preflight ok; resource gates ok (avail_min 8131.5MB); CDP stable (cdp_dead_segments_consecutive=0)",
        "identity_caveat": "identity is instrument-consistency (0ms), not cross-process; §5 numeric<=2 holds but cross-process identity is NOT established",
        "smoke8": "UNDECIDABLE(insufficient_valid_samples) 7/8 (probe arm, not KPI)",
    },
    "v16_discrepancies": [
        "C8-D1: identity_ms is instrument-consistency |D_total-(t_ui-t_stop)|=0, NOT cross-process identity; §5 numeric holds but no cross-process identity claim (inherits C6-D2/C7-D1).",
        "C8-D2: 'root p50/p95 1179.6/1357.7' independently reproduced; mean 1175.1762 vs SUMMARY 1175.2 and case_seconds raw vs 1-dp = rounding only.",
        "C8-D3: real-pointer count is 23 attempts (V16) / 21 valid, not 27; combined with smoke 8 = 31, all real; DOM click used = 0.",
        "C8-D4: 10048/SHARD_DOWN totals (18/6) are HISTORICAL; 0 new in V16 window. WinError rose 28->40 but all new are 10053/10054 (client disconnect), so the 10048 fix holds.",
    ],
    "v16_unclosed_items": [
        "T10/main runId 逐字一致 (outside this leaf scope) — not assessed here.",
        "COLD_TERMINAL_DUPLICATE retry loop in kernel tail (observed, not related to read-face reuse) — needs separate branch; not assessed.",
        "cross-process identity (A_main/B_render) NOT established for V16; only instrument-consistency.",
        "C3 public decomposition = no_data; C2 = cannot_compare (P5-ss=0).",
        "runtime fix is a product code change (event_port.py); this leaf only verifies mechanism effectiveness, NOT product closure.",
    ],
    "v16_non_claims": [
        "No product performance regression/improvement claim.",
        "No F701-a declaration.",
        "No global closure.",
        "No human live-test conclusion.",
        "No R17==P5 or R17/P5 ratio-as-regression statement.",
        "No cross-process identity claim.",
        "No claim that root samples enter P5 denominator.",
        "No claim that DOM-click results are in KPI.",
    ],
}

with open(MATRIX_JSON, encoding="utf-8") as f:
    m = json.load(f)
for k, val in v16.items():
    m[k] = val
with open(MATRIX_JSON, "w", encoding="utf-8", newline="\r\n") as f:
    json.dump(m, f, ensure_ascii=False, indent=2)
    f.write("\n")
print("matrix json keys now:", len(m))

# ---------------------------------------------------------------- MD append texts
matrix_md = """

---

## V16 — R17_ROOT_N21V16 独立复算与核验（CMP8）

> 角色：独立比较叶 CMP8（只读证据 + 测试域报告；非执行者、非自审）。run = `runs/R17_ROOT_N21V16`。
> 复算件：`_cmp8/cmp8_recompute_v16.json`（脚本 `_cmp8/recompute_cmp8_v16.py`，直接读 `samples.jsonl` 逐行重算）。
> 输入 sha256：samples `0a128d20…c99fa`；segments `7e277e52…5c8f0b`；SUMMARY `5ae47aeb…b1ac2`。

### V16-1. 独立复算（vs SUMMARY）

| 项 | 独立复算 | SUMMARY | 一致 |
|---|---:|---:|---|
| attempts | 23 | 23 | ✅ |
| valid_n | 21 | 21 | ✅ |
| invalid_n | 2 (`invalid(dom_flip_missing)`×2 / `no_terminal_dom_flip_observed`×2) | 同 | ✅ |
| natural_completion_n | 0 `[]` | 0 `[]` | ✅ |
| dom_succeeded_vs_interrupted_n | 2（S1-06, S3-04） | 2 | ✅ |
| D_total n / p50 / p95 / min / max | 21 / 1179.6 / 1357.7 / 841.6 / 1358.4 | 同 | ✅ |
| D_total mean | 1175.1762 | 1175.2 | 四舍五入 |
| identity n / max | 21 / 0.0ms | 21 / 0.0ms | ✅ |
| max_node | 全 10（min=max=10） | 全 10 | ✅ |
| case_seconds(全 attempts) | n23 p50 43.113 / p95 98.385 / min 40.048 / max 99.118 / mean 47.6573 | 43.1 / 98.4 / 40.0 / 99.1 / 47.7 | 四舍五入 |

**实质差异 = 0**；仅 `D_total.mean` 与 `case_seconds` 为 1 位小数四舍五入。段：seg1 5/6、seg2 6/6、seg3 5/6、seg4 5/5(target_met)，合计 valid 21。

### V16-2. §5 逐样本核验

- 谓词 = `PASS + real + 非DOMclick + trusted≥2 + inAnchor + t_stop_from_trusted + terminal_count==1 + D_total非空 + max_node≥10 + identity≤2`。
- **valid 21 / 21 全通过；fail_count = 0（fails={}）**。
- valid 全 `terminal_reason=interrupted`；`t_ui_basis` 全 `state:cancelled`（root DOM flip），**不含 kernel/reveal**；`root_dom_state_at_flip=cancelled`；`target_terminal_basis=n/a(root arm)`；`pre_stop_root_terminal_reason=None`；`tree_short=false`。
- **口径注**：`identity_ms=0` 的 scope = `instrument_consistency(|D_total-(t_ui-t_stop)|)`，**非跨进程 identity**（无 A_main/B_render）。§5 数值 ≤2 成立，但不宣称跨进程 identity（承 C6-D2/C7-D1）。

### V16-3. 禁拼样本（case_id 交集）

| 对照 | case 数 | 与 V16 交集 |
|---|---:|---:|
| `_ARCHIVED_N21V16_blocked_resourcepressure_20261123T143549` | 11 | **0** |
| R17_ROOT_N21V15 | 29 | **0** |
| R17_ROOT_N21V14 | 30 | **0** |
| R17_ROOT_N21V13 | 15 | **0** |
| R17_ROOT_N21V12 / V8 / V7 / V6 / V4 | 6 / 34 / 30 / 32 / 39 | **0** |

归档首跑 = `BLOCKED(resource_pressure)`，valid_n=10，**未计入 V16 的 21**（V16 为全新干净 batch，23 个 case_id 全部独立）。`no_old_sample_merged=true`。

### V16-4. completed / succeeded

- `natural_completion_n=0`（root truth terminal reason==completed 的 pre-stop/观测终态为 0）→ 无 completed 混入 KPI。
- `dom_succeeded_vs_interrupted_n=2`（S1-06 / S3-04）= DOM 自然收束、非 stop；二者 invalid(dom_flip_missing)，**不计入 valid_n，不作 stop**。

### V16-5. 运行时修复有效性

| 项 | 结果 |
|---|---|
| `kernel_dropout_n` | **0** |
| 孤儿 shard reap | 批量起点 reaped 0（已清）；手工 pre-smoke reap **246**，`alive_after=[]`、`kept_n=0`（`_runtime/orphan_reap_manual.json`） |
| 核日志 10048 / SHARD_DOWN | **18 / 6（与诊断一致，未增）**；本 run 窗口 **0 新增**（最后一次 10048 在 L1437，尾部为 COLD 重试） |
| WinError 总数 | 28 → 40（+12），新增均为 **10053/10054（客户端断连）**，非 10048 |
| `event_port.py` 读面 | `_get`（L371）改走 `_get_pool().request(...)`（L383-385）；`_get_pool`（L355）实例化 `HttpKeepAlivePool`（L359）；`import threading`（L24）、`from http_keepalive import HttpKeepAlivePool`（L33）；`_get` 内 **无 urlopen** |
| sha256 | event_port = `7cf240e6…d38b3ec`（与变更档/红先证一致）；driver = `43d1bc3a…a47a9886`（一致） |
| public/ 契约 | **未改**：run 窗口内 public/ 改动文件=0；变更档 related_files 仅 modules/_harness/doc，不含 public/ |
| 红先证 | `_runtime/redfirst_runtime_v4.json` overall=PASS（RED 反事实断言 + GREEN 正向 + ast.parse） |

**结论**：读面复用机制生效，10048/SHARD_DOWN 在本 run 0 新增；产品 `event_port.py` 改动为模块内代码（非 public/ 契约）。

### V16-6. 真实指针

- V16：attempts **23**（valid 21）；`pointer_mode=real` **23/23**、`trusted_n≥2` **23/23**、`hit_inAnchor=true` **23/23**、`dom_click_used=false` **23/23**；**KPI DOM click = 0**。
- Smoke8：8 attempts，全 real（7/8 valid）。
- 注：**不是 27**；V16 实际 23、smoke 8，合计 31 全 real。

### V16-7. Scope 比值（不判回归）

| 量纲 | root(V16) | P5-canon | 比值 |
|---|---:|---:|---:|
| p50 | 1179.6 | 207.3 | **5.69×** |
| p95 | 1357.7 | 258.6 | **5.25×** |

>2× 预期成立；不触发 <1.2× 的 target/oracle 混淆排查。C2 = **cannot_compare**（P5 same-stack `P5_SS_N21V4` valid_n=0）。C3 = no_data（root 样本无 A_main/B_render）。比值仅 scope 对照，**不作回归**。

### V16-8. 四值裁定

**V16 = `PASS`**（valid_n=21≥21；21/21 满足 §5；拼接交集=0；natural=0 且 succeeded 未计）。非 UNDECIDABLE（无 valid 违反 §5、无拼接）、非 FAIL、非 BLOCKED（preflight ok，avail_min 8131.5MB>6144，CDP `cdp_dead_segments_consecutive=0`）。Smoke8 = UNDECIDABLE(7/8 探路)。

**差异**：C8-D1 identity scope（instrument-consistency 非跨进程）；C8-D2 仅四舍五入；C8-D3 真实指针=23 非 27；C8-D4 10048/6 为历史、WinError +12 全为 10053/10054。
**未闭合**：跨进程 identity 未建立；C2 cannot_compare / C3 no_data；kernel `COLD_TERMINAL_DUPLICATE` 另立支线；本叶只验机制、不宣称产品闭合。
**不宣称**：产品回归/改进、F701-a、全局闭合、人类活测；R17==P5 / 比值作回归；root 样本入 P5 分母；DOM-click 入 KPI。
"""

report_md = """

---

## V16 — R17_ROOT_N21V16 独立复算与核验（CMP8）

> 角色：独立比较叶 CMP8（只读证据 + 测试域报告；**独立复核 V16 PASS，不自审**）。run = `runs/R17_ROOT_N21V16`；复算件 `_cmp8/cmp8_recompute_v16.json`。写面仅 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段，未启停栈、未采样。

### V16.1 独立复算

直接从 `samples.jsonl` 逐行重算（不信任 `valid` 标志），与 SUMMARY 对照：

- **attempts=23 / valid_n=21 / invalid_n=2**（`invalid(dom_flip_missing)`×2 = `no_terminal_dom_flip_observed`×2）。
- **D_total(valid n=21, nearest-rank)**：p50=**1179.6**、p95=**1357.7**、min=841.6、max=1358.4、mean=1175.1762（SUMMARY 1175.2，四舍五入）。
- **identity_ms**：21 个全 0.0（scope=instrument-consistency，非跨进程）。
- **max_node**：全 10。**per-case 秒**（全 23 attempts）：p50 43.113 / p95 98.385 / min 40.048 / max 99.118 / mean 47.6573（SUMMARY 1 位小数）。
- 段：seg1 5/6、seg2 6/6、seg3 5/6、seg4 5/5(target_met)。
- **实质差异 = 0**；仅 mean 与 case_seconds 的四舍五入。

### V16.2 §5 逐样本 PASS 核验

21/21 valid 全部满足 §5（`PASS + real + 非DOMclick + trusted≥2 + inAnchor + t_stop_from_trusted + terminal_count==1 + D_total非空 + max_node≥10 + identity≤2`）；**不一致数 = 0**。valid 全 `interrupted`；`t_ui_basis` 全 `state:cancelled`（root DOM flip），非 kernel/reveal；`target_terminal_basis=n/a(root arm)`；`tree_short=false`。

**口径注**：`identity=0` 为 instrument-consistency（`|D_total-(t_ui-t_stop)|`），**不是跨进程 identity**；§5 数值≤2 成立，但不作跨进程 identity 声明。

### V16.3 禁拼样本

V16 为全新 batch；与 `_ARCHIVED_N21V16_blocked_resourcepressure_*`（11 case）、V15(29)/V14(30)/V13(15)/V12(6)/V8(34)/V7(30)/V6(32)/V4(39) 的 **case_id 交集均为 0**。归档首跑 `BLOCKED(resource_pressure)`（valid_n=10）**未计入 21**。

### V16.4 completed / succeeded

`natural_completion_n=0`（无 completed 入 KPI）；`dom_succeeded_vs_interrupted_n=2`（S1-06、S3-04）为 DOM 自然收束、非 stop，二者 `invalid(dom_flip_missing)`，**未计入 valid、未作 stop**。

### V16.5 运行时修复有效性

- `kernel_dropout_n=0`；孤儿 shard：批量起点 reaped 0（已清），手工 pre-smoke reap **246**（`alive_after=[]`）。
- 核日志 `kernel_r155f_70.log`：**10048=18 / SHARD_DOWN=6，与诊断一致，本 run 窗口 0 新增**（最后 10048 在 L1437，尾部是 COLD 重试）。WinError 28→40，新增 12 条**全为 10053/10054（客户端断连）**，非 10048。
- 产品改动核验：`event_port.py` `_get`（L371）→ `_get_pool().request(...)`（L383-385）；`_get_pool`（L355）实例化 `HttpKeepAlivePool`（L359）；`import` 在 L24/L33；`_get` 内无 urlopen。sha256=`7cf240e6…d38b3ec`，与变更档/红先证一致。**读面确已接入 HttpKeepAlivePool**。
- **public/ 契约未改**：run 窗口内 public/ 改动文件=0；变更档 related_files 不含 public/。

### V16.6 真实指针

V16 23 attempts 中 `real` 23/23、`trusted≥2` 23/23、`inAnchor` 23/23、`dom_click=false` 23/23；**KPI DOM click = 0**。Smoke8 8/8 real。**实际为 23（V16）非 27**（加 smoke 合计 31）。

### V16.7 Scope（不判回归）

root p50/p95 = 1179.6/1357.7 vs P5-canon 207.3/258.6 → **5.69× / 5.25×**（>2× 预期）。属 stop-all vs stop-one 的 scope 表现；**不作回归**。**C2 = cannot_compare**（`P5_SS_N21V4` valid_n=0）；C3 = no_data（无 A_main/B_render）。

### V16.8 四值裁定

**V16 = `PASS`**。理由：valid_n=21≥21，21/21 满足 §5（不一致 0），拼接交集 0，natural=0 且 succeeded 未计；preflight ok、资源门 ok（avail_min 8131.5MB）、CDP 稳定（连续死段 0）。非 UNDECIDABLE / FAIL / BLOCKED。Smoke8 = UNDECIDABLE(7/8 探路)。

**差异**：C8-D1 identity scope；C8-D2 四舍五入；C8-D3 指针数=23 非 27；C8-D4 10048/6 历史、WinError +12 全 10053/10054。
**未闭合**：跨进程 identity 未建立；C2 cannot_compare / C3 no_data；`COLD_TERMINAL_DUPLICATE` 另立支线；本叶只验机制不宣称产品闭合。
**不宣称**：产品回归/改进、F701-a、全局闭合、人类活测；R17==P5 或比值作回归；root 入 P5 分母；DOM-click 入 KPI。
"""

with open(MATRIX_MD, "a", encoding="utf-8", newline="") as f:
    f.write(matrix_md.replace("\n", "\r\n"))

with open(REPORT_MD, "a", encoding="utf-8", newline="") as f:
    f.write(report_md.replace("\n", "\r\n"))

print("appended V16 section to matrix.md and report.md")
