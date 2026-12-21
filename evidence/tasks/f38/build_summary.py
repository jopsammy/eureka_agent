import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MOD = os.path.join(ROOT, "modules", "模块14_崔判官系统")
EV = os.path.join(MOD, "evidence")


def load(*parts):
    with open(os.path.join(EV, *parts), encoding="utf-8") as fh:
        return json.load(fh)


redteam = load("cui", "verify", "redteam.json")
red_self = load("cui", "verify", "selfcheck.json")
anti = load("cui_anti_disaster", "summary.json")
perf = load("cui_perf", "summary.json")
mapping = load("cui", "migration", "mapping.json")
legacy = load("cui", "migration", "legacy_tests.json")
imp = load("cui", "opensource", "import_boundary.json")

pas = [c for c in redteam["cases"] if c["verdict"] == "PASS"]
und = [c for c in redteam["cases"] if c["verdict"] == "UNDECIDABLE"]

summary = {
    "scope": "F38 A deterministic closure",
    "generated_at": mapping["meta"]["run_at"],
    "test_reports": {
        "full_suite": "test_reports/f38/after_fix_pytest.txt",
        "baseline": "test_reports/f38/baseline_pytest.txt",
        "legacy": "test_reports/f38/legacy_tests_pytest.txt",
        "anti_disaster": "test_reports/f38/anti_disaster_pytest.txt",
        "redteam": "test_reports/f38/redteam_pytest.txt",
        "perf_migration": "test_reports/f38/perf_migration_pytest.txt",
        "native_default": "test_reports/f38/native_pytest_CUI_NATIVE_default.txt",
        "native_on": "test_reports/f38/native_pytest_CUI_NATIVE_1.txt",
        "import_cli": "test_reports/f38/import_boundary_cli.json",
    },
    "tests": {
        "full_suite": {"passed": 208, "failed": 0, "breakdown": "194 core + 14 native; 113 subtests"},
        "legacy_files": {"files": legacy["legacy_test_count"], "tests_passed": 176, "failed": 0},
        "anti_disaster": {"verdict": anti["overall"], "items": list(anti["items"].keys()), "missing": anti["missing_items"]},
        "redteam": redteam["summary"],
        "redteam_pass_red_first_verified": sum(1 for c in pas if c.get("red_first", {}).get("status") == "verified"),
        "redteam_pass_selfcheck_ok": sum(1 for c in pas if c.get("selfcheck", {}).get("ok")),
        "redteam_undecidable_ids": [c["case_id"] for c in und],
        "instrument_selfcheck": red_self["summary"],
    },
    "migration": {
        "map_total": mapping["counts"]["total"],
        "map_complete": mapping["checks"]["map_complete"],
        "unmapped": mapping["checks"]["unmapped_artifacts"],
        "result": mapping["result"],
        "legacy_test_count": legacy["legacy_test_count"],
        "legacy_count_mismatch": legacy["fc26_reference"]["count_mismatch"],
    },
    "perf": {
        "harness_result": perf["harness_result"],
        "red_first_pairs": [perf["red_first"]["pairs_ok"], perf["red_first"]["pairs_total"]],
        "incremental": perf["results"]["incremental"],
        "proof": perf["results"]["proof"],
        "full_550k": perf["results"]["full_550k"],
        "scaled_550k": perf["results"]["scaled_550k"],
    },
    "import_boundary": imp["four_counters"],
    "three_gaps": {
        "550k_cold_build": (
            "UNMEASURED (only %dk scaled: %.1fs / %.1fMB)"
            % (
                perf["results"]["scaled_550k"]["n"] // 1000,
                perf["results"]["scaled_550k"]["total_s"],
                perf["results"]["scaled_550k"]["peak_rss_mb"],
            )
        ),
        "native_three_platform_ci": "UNMEASURED (win_amd64 cp313 measured only)",
        "f38_live_sidecar_ring": "UNDECIDABLE (MDLT v2 method PASS on dev-31; CUI sidecar ring not wired)",
    },
    "still_open": [
        "unit = open",
        "CP4/CP5 = open",
        "WP7-WP14 full implementation not complete",
        "FC22 three-platform CI not done",
        "human [V] V1.1 not happened",
        "GN-004 R4 pending final status",
    ],
}

out = os.path.join(ROOT, "test_reports", "f38", "a_closure_summary.json")
with open(out, "w", encoding="utf-8") as fh:
    json.dump(summary, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print(out)
print(json.dumps(summary, ensure_ascii=False, indent=2))
