# -*- coding: utf-8 -*-
import hashlib
import json
import os
import sqlite3
import sys

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
rd = sys.argv[1]


def sha(p):
    try:
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for c in iter(lambda: fh.read(1 << 20), b""):
                h.update(c)
        return "sha256:" + h.hexdigest()
    except Exception as e:  # noqa: BLE001
        return "ERR:%s" % e


def jload(p):
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except Exception:
        return None


cov = jload(os.path.join(rd, "coverage_report.json"))
arms = {}
for a, sub in {"S0": "s0", "S2k1": "s2k1", "S2k3": "s2k3", "S3": "s3"}.items():
    s = jload(os.path.join(rd, sub, "arm_step_summary.json")) or {}
    tp = os.path.join(rd, sub, "step_trace.jsonl")
    lines = sum(1 for _ in open(tp, encoding="utf-8-sig")) if os.path.isfile(tp) else 0
    arms[a] = {"status": s.get("status"), "windows": s.get("windows"),
               "tools_per_window": s.get("tools_per_window"), "tools_median": s.get("tools_median"),
               "success_writes": s.get("success_writes"), "step_records": s.get("step_records"),
               "step_trace_lines": lines, "decision_rules": s.get("decision_rules"),
               "propensity_values": s.get("propensity_values"),
               "disk_sizes": s.get("disk_sizes")}
    if cov and a in cov.get("arms", {}):
        arms[a]["coverage"] = cov["arms"][a].get("coverage")
        arms[a]["false_protection"] = cov["arms"][a].get("false_protection")
        arms[a]["density_ckpt_per_window"] = cov["arms"][a].get("density_ckpt_per_window")
        arms[a]["cost_logical_bytes_per_window"] = cov["arms"][a].get("cost_logical_bytes_per_window")

db = os.path.join(rd, "kernel", "truth_eureka.db")
rows = {}
if os.path.isfile(db):
    c = sqlite3.connect(db)
    for t in [r[0] for r in c.execute("select name from sqlite_master where type='table'")]:
        try:
            rows[t] = c.execute('select count(*) from "%s"' % t).fetchone()[0]
        except Exception:
            pass
    c.close()

disk_total = sum(len(a.get("disk_sizes") or []) for a in arms.values())
trace_lines_total = sum(a["step_trace_lines"] for a in arms.values())
manifest = {
    "schema_version": "w9-step-manifest-1.0.0",
    "run_id": os.path.basename(rd),
    "leaf": "f38-b W9-B execution leaf (real step-level trace + offline coverage@loss + real oracle/random)",
    "live_kind": "real kernel + real provider live trace (prokaryon direct, NOT CUI)",
    "measure": {"coverage": "GROUP_CONTRACT §4.1", "bytes_logical/window_cost": "§4.2",
                "disk_size": "self-check only", "verified": "size>0 only"},
    "ports": {"kernel": 24814, "bridge": 24815},
    "provider_model": "Cherry-deepseek:deepseek-v4-flash (actual deepseek-flash)",
    "seed": 7,
    "arms": arms,
    "coverage_summary": {"real_oracle": cov.get("real_oracle") if cov else None,
                         "real_random": cov.get("real_random") if cov else None,
                         "red_first": cov.get("red_first") if cov else None,
                         "window_depth_note": cov.get("window_depth_note") if cov else None},
    "selfcheck_three_source": {"step_trace_lines_total": trace_lines_total,
                               "disk_files_total": disk_total,
                               "truth_db_rows": rows},
    "code_sha": {
        "u0_cui_producer.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_cui_producer.py")),
        "cui/producer.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "producer.py")),
        "cui/strategy_arms.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "strategy_arms.py")),
        "kernel/server.py": sha(os.path.join(MODULES, "模块i_EurekaProkaryon", "session", "server.py")),
        "kernel/model_runner.py": sha(os.path.join(MODULES, "模块i_EurekaProkaryon", "session", "model_runner.py")),
        "bridge/u0_bridge_standalone.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_bridge_standalone.py")),
        "bridge/u0_http_bridge.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_http_bridge.py")),
    },
    "cleanup": {"ts": 1795590000000,
                "killed": {"kernel_tree": [28408, 28468, 14652, 27912], "bridge_tree": [13368]},
                "verification": {"ports": {"24814": "FREE", "24815": "FREE"},
                                 "human_cherry_23333": "LISTEN pid=10524 untouched"},
                "cleanup_pending": False},
    "not_claim": "not G3 / not strategy ranking / not 90% / not causal; no synthetic arm data",
    "cleanup_pending": False,
}
json.dump(manifest, open(os.path.join(rd, "w9_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"selfcheck": manifest["selfcheck_three_source"],
                  "code_sha": list(manifest["code_sha"].keys()),
                  "arms_status": {a: arms[a]["status"] for a in arms}}, ensure_ascii=False))
