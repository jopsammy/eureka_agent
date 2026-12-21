import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MB = os.path.join(REPO, "test_reports", "f701a", "mb")
BUNDLE = os.path.join(MB, "bundle")

COMMANDS = {
    "env_manifest": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/cp0/collect_env.py --case-id mb_cp0_env --evidence-dir test_reports/f701a/mb/runs/<utc>_cp0_env --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "cp0_validate": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/cp0/validate_cp0.py --case-id mb_cp0_validate --evidence-dir test_reports/f701a/mb/runs/<utc>_cp0_validate --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "n_scan_analyze": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/analyze_n_scan.py --script-arg --fixture-dir --script-arg test_reports/f701a/mb/n_scan/fixtures --script-arg --out --script-arg test_reports/f701a/mb/n_scan/n_scan_summary.json --script-arg --csv --script-arg test_reports/f701a/mb/n_scan/n_scan_summary.csv --script-arg --redfirst-ref --script-arg test_reports/f701a/mb/n_scan/redfirst_n_scan.json --case-id mb_n_scan_analyze_green --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_green --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "n_scan_live": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/run_n_scan.py --case-id mb_n_scan_live --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_live --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "n_scan_live_analysis": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/analyze_n_scan.py --script-arg --input --script-arg test_reports/f701a/mb/n_scan/n_scan_result.json --case-id mb_n_scan_analyze_live --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_analyze_live --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "profiler_green": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/profiler/analyze_trace.py --script-arg --trace --script-arg test_reports/f701a/mb/profiler/fixtures/terminal.trace.json --script-arg --event --script-arg terminal --case-id mb2_green_terminal --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_green --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "profiler_live": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/profiler/capture_trace.py --script-arg --event --script-arg terminal --case-id mb2_live_terminal --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_live --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "bridge_probe": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/bridge_probe/probe_bridge.py --case-id mb3_bridge --evidence-dir test_reports/f701a/mb/runs/<utc>_mb3_bridge --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "slo_live": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --script-arg --mode --script-arg live --case-id mb4_slo_live --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_live --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "redfirst": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/redfirst/rf_sampling.py --script-arg --mode --script-arg red --case-id rf_mb5_sampling_red --evidence-dir test_reports/f701a/mb/runs/<utc>_rf_mb5_sampling_red --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "lead_verify": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/verify/verify_mb.py --case-id mb_lead_independent_verify --evidence-dir test_reports/f701a/mb/runs/<utc>_lead_verify --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30",
    "nscan_live": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/analyze_live.py --script-arg --live-dir --script-arg test_reports/f701a/mb/n_scan/live --case-id mb_nscan_live_analyze --evidence-dir test_reports/f701a/mb/runs/<utc>_nscan_live_analyze --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300",
    "profiler_live": "see test_reports/f701a/mb/profiler/live/report_live.md (capture_trace_live.py --arm noop|state_only|terminal)",
    "bridge_live": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/bridge_probe/probe_bridge.py --case-id mb3_live --evidence-dir test_reports/f701a/mb/runs/<utc>_mb3_live --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300",
    "slo_live2": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/live/compute_slo_live.py --case-id mb4_slo_live --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_slo_live --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300",
    "redfirst_live": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/redfirst/live/build_selfcheck.py --case-id mb5_live_selfcheck --evidence-dir test_reports/f701a/mb/runs/<utc>_mb5_live_selfcheck --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300",
    "lead_verify_live": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/verify/verify_mb_live.py --case-id mb_lead_verify_live --evidence-dir test_reports/f701a/mb/runs/<utc>_lead_verify_live --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300",
    "probe_summary": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/probe/build_probe_summary.py --case-id mb_probe_summary --evidence-dir test_reports/f701a/mb/runs/<utc>_probe_summary --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300",
    "xinst": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/redfirst/live/rf_cross_instance.py --script-arg --mode --script-arg red --case-id rf_cross_instance_red --evidence-dir test_reports/f701a/mb/runs/<utc>_rf_cross_red --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref human-20261115-MB-live-300",
    "incident_doc": "read test_reports/f701a/mb/dev/INCIDENT_20261115_db_crosswrite.md (device fix + red-first record)",
    "lead_verify_probe": "python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/verify/verify_mb_probe.py --case-id mb_lead_verify_probe --evidence-dir test_reports/f701a/mb/runs/<utc>_lead_verify_probe --cwd D:\\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 1024 --approved-overrun --approval-ref human-20261115-MB-live-300",
}

ITEMS = [
    ("MB.ENV", "env/env_manifest.json", "EXECUTED(fixture-scope env capture)", "env_manifest"),
    ("MB.CP0", "cp0/cp0_result.json", "PASS (21/21 checks)", "cp0_validate"),
    ("MB.NSCAN.FIXTURE", "n_scan/n_scan_summary.json", "PASS (fixture only; 6 tiers x 7 samples; NOT live)", "n_scan_analyze"),
    ("MB.NSCAN.LIVE", "n_scan/n_scan_result.json", "BLOCKED(no_dev_instance)", "n_scan_live"),
    ("MB.NSCAN.LIVE.ANALYSIS", "n_scan/n_scan_summary_from_live.json", "UNDECIDABLE(insufficient_samples)", "n_scan_live_analysis"),
    ("MB.PROFILER.FIXTURE", "profiler/profiler_terminal.json", "PASS (fixture trace; abs_err=0.0ms; NOT live)", "profiler_green"),
    ("MB.PROFILER.LIVE", "profiler/profiler_result.json", "BLOCKED(no_dev_instance)", "profiler_live"),
    ("MB.BRIDGE", "bridge_probe/bridge_probe.json", "BLOCKED(bridge_unreachable); 5 probes all unavailable", "bridge_probe"),
    ("MB.SLO.LIVE", "slo/slo_baseline.json", "UNDECIDABLE(insufficient_samples); metrics=[]; threshold_ref=V4-pending", "slo_live"),
    ("MB.REDFIRST", "redfirst/redfirst.json", "PASS (3 classes RED actually red / GREEN actually green)", "redfirst"),
    ("MB.NSCAN.LIVE.L1", "n_scan/live/n_scan_live_summary.json", "PASS arm (live; rendered cap 65 for N>65; VM/label null+reason)", "nscan_live"),
    ("MB.PROFILER.LIVE.L1", "profiler/live/profiler_live_noop.json", "noop PASS (commit=0); terminal/state_only UNDECIDABLE", "profiler_live"),
    ("MB.BRIDGE.LIVE.L1", "bridge_probe/live/bridge_probe.json", "PASS arm (4 unavailable + 1 need_confirm; not product verdict)", "bridge_live"),
    ("MB.SLO.LIVE.L1", "slo/live/slo_live.json", "UNDECIDABLE(partial_live_coverage); judgement met=0 (cap/coupling)", "slo_live2"),
    ("MB.REDFIRST.LIVE.L1", "redfirst/live/redfirst_live.json", "PASS (3 live assertions RED red / GREEN green)", "redfirst_live"),
    ("MB.LEAD.VERIFY.LIVE", "verify/independent_verify_live.json", "PASS (57/57 checks; 24 stats recomputed)", "lead_verify_live"),
    ("MB.INCIDENT.DBCROSSWRITE", "dev/INCIDENT_20261115_db_crosswrite.md", "FIXED (path gate) + red-first PASS", "incident_doc"),
    ("MB.REDFIRST.CROSSINSTANCE", "redfirst/live/rf_cross_instance.py", "PASS (RED refused x2 with AssertionError; GREEN own-instance accepted)", "xinst"),
    ("MB.NSCAN.PROBE", "n_scan/live/probe/n_scan_probe_summary.json", "PASS arm (6 tiers x 2 arms x 7 samples; 8 counters observed; NOT 'incremental proven')", "probe_summary"),
    ("MB.LEAD.VERIFY.PROBE", "verify/independent_verify_probe.json", "PASS (114/114 checks; 96 counter stats recomputed)", "lead_verify_probe"),
    ("MB.LEAD.VERIFY", "verify/independent_verify.json", "PASS (34/34 checks; 72 metrics independently recomputed)", "lead_verify"),
]

SCHEMAS = ["n_scan.schema.json", "profiler.schema.json", "bridge_probe.schema.json",
           "slo.schema.json", "redfirst.schema.json"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=BUNDLE)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    manifest = json.load(open(os.path.join(MB, "env", "env_manifest.json"), encoding="utf-8"))
    manifest_live_path = os.path.join(MB, "env", "env_manifest_live.json")
    manifest_live = json.load(open(manifest_live_path, encoding="utf-8")) if os.path.exists(manifest_live_path) else None
    claims = []
    missing = []
    for key, rel, status, cmd in ITEMS:
        path = os.path.join(MB, rel.replace("/", os.sep))
        if not os.path.exists(path):
            missing.append(rel)
            continue
        claims.append({
            "key": key,
            "path": "test_reports/f701a/mb/" + rel,
            "sha256": sha256(path),
            "status": status,
            "measurement_scope": ({
                "MB.ENV": "env_facts",
                "MB.CP0": "offline",
                "MB.LEAD.VERIFY": "derived",
                "MB.REDFIRST": "fixture",
                "MB.NSCAN.LIVE.L1": "live",
                "MB.PROFILER.LIVE.L1": "live",
                "MB.BRIDGE.LIVE.L1": "live",
                "MB.SLO.LIVE.L1": "live",
                "MB.REDFIRST.LIVE.L1": "live",
                "MB.LEAD.VERIFY.LIVE": "derived_live",
                "MB.INCIDENT.DBCROSSWRITE": "device",
                "MB.REDFIRST.CROSSINSTANCE": "device",
                "MB.NSCAN.PROBE": "live",
                "MB.LEAD.VERIFY.PROBE": "derived_live",
            }.get(key) or ("fixture" if ".FIXTURE" in key else
                           "live" if ".LIVE" in key or key in ("MB.BRIDGE",) else "n/a")),
            "artifact_env_id": (manifest_live or {}).get("env_id") if (
                key.startswith("MB.NSCAN.LIVE.L1") or key in ("MB.PROFILER.LIVE.L1", "MB.BRIDGE.LIVE.L1",
                                                              "MB.SLO.LIVE.L1", "MB.REDFIRST.LIVE.L1",
                                                              "MB.LEAD.VERIFY.LIVE")) else manifest.get("env_id"),
            "recompute": {"cmd": COMMANDS[cmd], "cwd": REPO},
            "residual": [],
        })
    for claim in claims:
        if "BLOCKED" in claim["status"]:
            claim["residual"].append("装置不可用（kernel 4096 / bridge 8770 DOWN，无 dev 实例）；本批不补样本")
        if claim["measurement_scope"] == "fixture":
            claim["residual"].append("fixture 结果仅证明器械/分析逻辑，不得当 live 产品基线消费")
        if claim["key"] == "MB.REDFIRST":
            claim["residual"].append("redfirst 断言基于 fixture/本地 socket；live 器械自检（IS-MB-1/2/3）待 dev")
        if claim["key"] in ("MB.SLO.LIVE",):
            claim["residual"].append("SLO 阈值待 V4 裁决；judgement=pending，不得自判 met")
        if claim["key"].endswith("LIVE.ANALYSIS"):
            claim["residual"].append("live 分析基于 0 条 live 样本（来源 BLOCKED(no_dev_instance)）；不得报分布")
        if claim["key"] == "MB.NSCAN.LIVE.L1":
            claim["residual"].append("rendered_nodes=min(N,65)（产品 MAX_SUBTREE_NODES=64）；N=100/160/200 档结构上不可达")
            claim["residual"].append("VM rebuild / label solve 计数=null+reason(no_instrumentation)；commit_count=null(first-only marks)；state-only 注入不可用")
        if claim["key"] == "MB.SLO.LIVE.L1":
            claim["residual"].append("fps 与显示器刷新耦合（≥100Hz 面板，实测 108–119）；V4 假设 60Hz → judgement=undecidable")
            claim["residual"].append("3/5 指标无 live 来源已剔除（terminal_feedback / full_tree_settled / state_only_commit）；met 计数=0")
        if claim["key"] == "MB.BRIDGE.LIVE.L1":
            claim["residual"].append("4 类 unavailable + 1 类 need_confirm：探针假定契约面在现桥不存在/不生效（BP 未落地）；sse_replay 重放不可判定")
        if claim["key"] == "MB.PROFILER.LIVE.L1":
            claim["residual"].append("仅 noop 取得 trace；terminal/state_only = UNDECIDABLE(no_terminal_event_available / no_injection_surface)")
        if claim["key"] == "MB.NSCAN.PROBE":
            claim["residual"].append("A-6: DUT/tree RSS report-only; hard gates are avail>=6144 and probe/adapter RSS<=1024")
            claim["residual"].append("N=100/160/200 rendered at 65 (MAX_SUBTREE_NODES=64) -> counters are post-cap, not large-N proof")
            claim["residual"].append("counters are observation only; OFF arm is non-zero (product counters always bump) -> NOT 'incremental proven'")
            claim["residual"].append("state-only 20-tick = UNDECIDABLE(no_state_only_injection_surface)")

    schema_entries = []
    for name in SCHEMAS:
        p = os.path.join(MB, "schema", name)
        schema_entries.append({"path": "test_reports/f701a/mb/schema/" + name, "sha256": sha256(p)})

    bundle = {
        "bundle_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "subline": "F701-a-MB",
        "closure_state": "未闭合",
        "is_gate": False,
        "env": {
            "env_id": manifest["env_id"],
            "measurement_scope": manifest["measurement_scope"],
            "kernel_reachable": manifest["facts"]["kernel_reachable"],
            "bridge_reachable": manifest["facts"]["bridge_reachable"],
            "git_rev": manifest["facts"]["git_rev"],
            "node": manifest["facts"]["node"],
            "electron": manifest["facts"]["electron"],
            "os": manifest["facts"]["os"],
            "env_id_live": (manifest_live or {}).get("env_id"),
            "live_facts": ({k: manifest_live["facts"].get(k) for k in
                            ("captured_at", "dev_offset", "vite_port", "cdp_port", "kernel_reachable",
                             "bridge_reachable", "chrome", "viewport", "dpr", "launcher_pid", "main_pid")}
                           if manifest_live else None),
            "note": "fixture/CP0 artifacts use env_id=%s; live W1 artifacts use env_id=%s (never merge across env)" %
                    (manifest["env_id"], (manifest_live or {}).get("env_id")),
        },
        "claims": claims,
        "schemas": schema_entries,
        "canonical_artifacts": {
            "live": {
                "n_scan_summary": "test_reports/f701a/mb/n_scan/live/n_scan_live_summary.json",
                "n_scan_tiers": "test_reports/f701a/mb/n_scan/live/n_scan_live_N{10,20,50,100,160,200}.json",
                "profiler_noop": "test_reports/f701a/mb/profiler/live/profiler_live_noop.json",
                "profiler_terminal": "test_reports/f701a/mb/profiler/live/profiler_live_terminal.json",
                "bridge": "test_reports/f701a/mb/bridge_probe/live/bridge_probe.json",
                "slo": "test_reports/f701a/mb/slo/live/slo_live.json",
                "redfirst": "test_reports/f701a/mb/redfirst/live/redfirst_live.json",
                "lead_verify": "test_reports/f701a/mb/verify/independent_verify_live.json",
            },
            "live_arm_attempts_pre_dev": {
                "n_scan_run": "test_reports/f701a/mb/n_scan/n_scan_result.json",
                "n_scan_analysis": "test_reports/f701a/mb/n_scan/n_scan_summary_from_live.json",
                "profiler": "test_reports/f701a/mb/profiler/profiler_result.json",
                "bridge": "test_reports/f701a/mb/bridge_probe/bridge_probe.json",
                "slo": "test_reports/f701a/mb/slo/slo_baseline.json",
                "note": "these are BLOCKED/UNDECIDABLE attempt artifacts from the pre-dev batch (env_id=483ce87b); for current live results use the live slot above",
            },
            "fixture_selftest": {
                "n_scan": "test_reports/f701a/mb/n_scan/n_scan_summary.json",
                "profiler": "test_reports/f701a/mb/profiler/profiler_terminal.json",
                "slo": "test_reports/f701a/mb/slo/slo_fixture_selftest.json",
                "redfirst": "test_reports/f701a/mb/redfirst/redfirst.json",
            },
            "rule": "live 消费方只能读 live 槽；fixture 槽仅证明器械/分析逻辑，禁止当 live 基线；不同 env_id 不得合并",
        },
        "missing": missing,
        "unresolved": [
            "N=100/160/200 被产品 MAX_SUBTREE_NODES=64 封顶（rendered=65）；V4 三行阈值结构上不可达 → 需 PL/IS/V4 裁决（提限或改测 min(N,65)）",
            "fps 与显示器刷新耦合（≥100Hz）；V4 假设 60Hz 基线 → 需 60Hz 装置或归一化规则",
            "terminal 事件 / state-only 注入面缺失 → MB-2 live 仅 noop；需 TX/BP 终止窗口 + IS 只读注入面",
            "桥 4 类契约面未暴露 + SSE 无重放（BP 未落地）；sse_replay 重放 current 不可判定",
            "commit_count / VM rebuild / label solve 计数不可得（first-only marks / 无计数器）",
            "SLO 3/5 指标无 live 来源（已剔除登记，未零填充）",
            "GN-004 独立复核未执行；MB 未闭合",
        ],
    }
    out = os.path.join(args.out_dir, "baseline_manifest.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, indent=2)
        f.write("\n")

    lines = [
        "# F701-a-MB baseline bundle reproduce",
        "",
        f"env_id: `{manifest['env_id']}`  ·  measurement_scope: `{manifest['measurement_scope']}`  ·  closure_state: `未闭合`  ·  is_gate: `false`",
        "",
        "所有命令经唯一入口 `test_reports/_harness/test_entry_adapter.py`；`<utc>` 替换为当前 UTC 时间戳。",
        "`case=120s / whole=120s / step=30s / stall=30s`；九件套齐才算证据。",
        "",
        "## 1 环境与 CP0",
        "",
        "```powershell",
        COMMANDS["env_manifest"],
        COMMANDS["cp0_validate"],
        "```",
        "",
        "期望：`cp0_result.json` → `status=PASS`, `checks_total=21`。",
        "",
        "## 2 MB-1 N 扫描（fixture 复算 + live 臂）",
        "",
        "```powershell",
        COMMANDS["n_scan_analyze"],
        COMMANDS["n_scan_live"],
        "```",
        "",
        "期望：fixture `PASS`（6 档 × 7 样本，`n_scan_summary.json`）；live `BLOCKED(no_dev_instance)`。",
        "fixture 结果**不是** live 基线。",
        "",
        "## 3 MB-2 Profiler（fixture 复算 + live 臂）",
        "",
        "```powershell",
        COMMANDS["profiler_green"],
        COMMANDS["profiler_live"],
        "```",
        "",
        "期望：fixture `PASS`，`segment_sum_check.abs_err_ms=0.0 ≤ 1.0`；live `BLOCKED(no_dev_instance)`。",
        "",
        "## 4 MB-3 桥只读探针",
        "",
        "```powershell",
        COMMANDS["bridge_probe"],
        "```",
        "",
        "期望：`status=BLOCKED`, `reason=BLOCKED(bridge_unreachable)`；五类探针各给三态结论。",
        "",
        "## 5 MB-4 SLO（live 基线）",
        "",
        "```powershell",
        COMMANDS["slo_live"],
        "```",
        "",
        "期望：`status=UNDECIDABLE`, `reason=UNDECIDABLE(insufficient_samples)`, `metrics=[]`, `threshold_ref=V4-pending`。",
        "",
        "## 6 MB-5 红先证",
        "",
        "```powershell",
        COMMANDS["redfirst"],
        "```",
        "",
        "RED 期望 adapter `FAIL`/`exit_code=1` 且 stderr 含 `AssertionError`；GREEN 期望 `PASS`/`exit_code=0`。",
        "",
        "## 7 Lead 独立复核",
        "",
        "```powershell",
        COMMANDS["lead_verify"],
        "```",
        "",
        "期望：`independent_verify.json` → `status=PASS`, `checks_total=34`（含 72 个 metric 独立重算，mismatch=0）。",
        "",
        "## 8 不能说什么",
        "",
        "- 不得说「MB 已闭合」——MB 未闭合；不是 gate。",
        "- 不得把 fixture 数字当 live 基线。",
        "- 不得把 BLOCKED/UNDECIDABLE 写成「基本可用」或产品红/绿。",
        "- 不得在 SLO 阈值未由 V4 冻结时写 `met`。",
        "",
    ]
    with open(os.path.join(args.out_dir, "reproduce.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("BUNDLE", out, "claims", len(claims), "missing", missing)
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
