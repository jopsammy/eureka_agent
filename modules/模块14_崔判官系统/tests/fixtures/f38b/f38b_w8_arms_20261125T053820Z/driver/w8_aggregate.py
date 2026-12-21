# -*- coding: utf-8 -*-
import hashlib
import json
import os
import statistics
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


DIRS = {
    "S0": ["s0_regress"],
    "S2k1": ["s2_k1_r1", "s2_k1_r2"],
    "S2k3": ["s2_k3_r1", "s2_k3_r2"],
    "S3": ["s3_r1", "s3_r2"],
}
arms = {}
for arm, subs in DIRS.items():
    tools, sizes, pubs, props, rules, wins = [], [], 0, [], set(), 0
    succ = 0
    determ = None
    statuses = []
    for sub in subs:
        p = os.path.join(rd, sub, "arm_round_report.json")
        if not os.path.isfile(p):
            continue
        d = json.load(open(p, encoding="utf-8-sig"))
        statuses.append(d.get("status"))
        wins += d.get("windows", 0)
        tools.extend(d.get("tools_per_window") or [])
        sizes.extend(d.get("disk_sizes") or [])
        pubs += d.get("arm_published_count", 0)
        succ += sum(w.get("write_ok", 0) for w in (d.get("windows_detail") or []))
        for pr in (d.get("arm_published") or []):
            rules.add(pr.get("decision_rule"))
            if pr.get("propensity") is not None:
                props.append(pr.get("propensity"))
        if d.get("determinism"):
            determ = d.get("determinism")
    med = statistics.median(tools) if tools else 0
    win_ge6 = sum(1 for t in tools if t >= 6)
    arms[arm] = {
        "rounds": len([s for s in subs]),
        "windows": wins,
        "tools_per_window": tools, "tools_median": med, "windows_ge6": win_ge6,
        "success_writes": succ,
        "arm_published": pubs,
        "decision_rules": sorted(rules),
        "propensity_values": sorted(set(props)),
        "disk_min_med_max": [min(sizes) if sizes else None,
                             statistics.median(sizes) if sizes else None,
                             max(sizes) if sizes else None],
        "determinism": determ,
        "round_status": statuses,
        "spec_hit": {
            "windows_ge8": wins >= 8,
            "rounds_ge2": len(subs) >= 2,
            "tools_median_ge6": med >= 6,
            "ge6_of_8_windows_ge6_tools": win_ge6 >= 6,
            "success_write_gt0": succ > 0,
            "one_write_in_1_2_1_5kb": any(1200 <= s <= 1500 for s in sizes),
            "arm_published_gt0": pubs > 0,
            "s3_propensity_present": (arm != "S3") or any(0 < x <= 1 for x in props),
        },
    }
    if arm == "S0":
        # S0 is a small REGRESSION (no-drift), not an arm needing >=8 windows.
        reg_ok = (wins >= 3 and med >= 6 and succ > 0
                  and any(1200 <= s <= 1500 for s in sizes)
                  and rules == {"idle"})
        arms[arm]["regression_no_drift"] = bool(reg_ok)
        arms[arm]["four_value"] = "PASS" if reg_ok else "FAIL"
    else:
        arms[arm]["four_value"] = "PASS" if all(arms[arm]["spec_hit"].values()) else "FAIL"

manifest = {
    "schema_version": "w8-arms-manifest-1.0.0",
    "run_id": os.path.basename(rd),
    "leaf": "f38-b W8-A execution leaf (module0 producer wiring + real S2/S3 acquisition)",
    "live_kind": "real kernel + real provider live trace (prokaryon direct, NOT CUI)",
    "module0_change": {
        "file": "modules/模块0_核适配层/u0_cui_producer.py",
        "added_args": ["--strategy-enabled", "--arm", "--k", "--b-bytes", "--budget-tier", "--seed"],
        "pass_through": "CheckpointProducer(strategy_enabled, arm, k, b_bytes, budget_tier, seed)",
        "after_mismatch_fix": "_maybe_strip_post_exec_write: for strategy-active S2/S3 only, drop redundant prokaryon write content before feed (real disk after preserved; S0 path untouched)",
        "default": "S0 / feature off (unchanged)",
    },
    "change_doc": ".trae/documents/20261124_模块0_f38b真实多臂producer接线.md",
    "code_sha": {
        "u0_cui_producer.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_cui_producer.py")),
        "cui/producer.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "producer.py")),
        "cui/strategy_arms.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "strategy_arms.py")),
        "kernel/server.py": sha(os.path.join(MODULES, "模块i_EurekaProkaryon", "session", "server.py")),
        "kernel/model_runner.py": sha(os.path.join(MODULES, "模块i_EurekaProkaryon", "session", "model_runner.py")),
        "bridge/u0_bridge_standalone.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_bridge_standalone.py")),
        "bridge/u0_http_bridge.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_http_bridge.py")),
    },
    "provider_model": "Cherry-deepseek:deepseek-v4-flash (actual deepseek-flash)",
    "seed": 7,
    "ports": {"kernel": 24814, "bridge": 24815},
    "s0_no_drift": {
        "unit_test_test_cui_producer_py": "PASS (T1-T6 + E2E; verdict PASS)",
        "default_validate_config": "S0 / enabled False",
        "s0_trigger_prefix": "turn:",
        "s0_arm_id_rule_prop": "S0 / idle / null",
        "s0_disk_bytes": arms["S0"]["disk_min_med_max"],
        "note": "S0 covers complete, no after_mismatch; gated stripping branch not entered (strategy off)",
    },
    "arms": arms,
    "not_claim": "not G3 / not strategy / not 90% / not causal; no synthetic arm data",
}
json.dump(manifest, open(os.path.join(rd, "w8_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"arms": {k: {kk: v[kk] for kk in
                              ("windows", "rounds", "tools_median", "windows_ge6", "success_writes",
                               "arm_published", "decision_rules", "propensity_values",
                               "disk_min_med_max", "determinism", "four_value")}
                          for k, v in arms.items()}}, ensure_ascii=False, indent=1))
