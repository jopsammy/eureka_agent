# -*- coding: utf-8 -*-
"""B3 补案（案10-14）assertions.json 汇总生成器：从各案 v3_runN.json 抽判据数字与 verdict。

用法：python test_reports/f13_b3_b3b_assertions.py
产出：evidence/B3/{case10_longsession,case11_edit,case12_applypatch,case13_webfetch,case14_combo2}/assertions.json
"""
import json
import os

ROOT = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3"
CASES = {
    "case10_longsession": ("case10_longsession_v3", lambda e: {
        "n_user": e["asserts"]["n_user"], "n_asst": e["asserts"]["n_asst"],
        "K_user_eq_20": e["asserts"]["K_user_eq_20"], "K_asst_eq_20": e["asserts"]["K_asst_eq_20"],
        "K_mark_hits_n/20": e["asserts"]["K_mark_hits_n"],
        "K_mark_miss_rounds": e["asserts"]["K_mark_miss_rounds"],
        "first_page_truth_n": e["asserts"]["first_page_truth_n"],
        "first_page_miss_n": e["asserts"]["first_page_miss_n"],
        "latest_round_mark_in_first_page": e["asserts"]["latest_round_mark_in_first_page"],
        "ui_subset_kernel": e["asserts"]["ui_subset_kernel"],
        "ui_only_markers": e["asserts"]["ui_only_markers"],
        "dom_marker_n": e["asserts"]["dom_marker_n"],
        "compaction_observed": e["asserts"]["compaction"]["observed"],
        "compaction_detail": e["asserts"]["compaction"],
        "reload_effective": e["reload"]["reload_effective"], "sid": e.get("sid")}),
    "case11_edit": ("case11_edit_v3", lambda e: {
        "edit_part_n": e["kernel"]["edit_part_n"], "edit_completed": e["kernel"]["edit_completed"],
        "file_has_new": e["kernel"]["file_has_new"], "file_no_old": e["kernel"]["file_no_old"],
        "file_final_repr": e["kernel"]["file_final_repr"],
        "first_page_truth_n": e["ui"]["first_page_truth_n"],
        "first_page_miss_n": e["ui"]["first_page_miss_n"],
        "user_prompt_old_marker_in_first_page": e["ui"]["user_prompt_old_marker_in_first_page"],
        "reload_effective": e["reload"]["reload_effective"], "sid": e.get("sid")}),
    "case12_applypatch": ("case12_applypatch_v3", lambda e: {
        "applypatch_part_n": e["kernel"]["applypatch_part_n"],
        "applypatch_states": e["kernel"]["applypatch_states"],
        "kernel_tool_names": e["kernel_tool_names"],
        "file_kept_base": e["kernel"]["file_kept_base"], "file_has_add": e["kernel"]["file_has_add"],
        "file_final_repr": e["kernel"]["file_final_repr"],
        "asst_reply_excerpt": e["kernel"]["asst_reply_excerpt"],
        "raw_tool_evidence": e["kernel"]["raw_tool_evidence"],
        "first_page_truth_n": e["ui"]["first_page_truth_n"],
        "first_page_miss_n": e["ui"]["first_page_miss_n"],
        "reload_effective": e["reload"]["reload_effective"], "sid": e.get("sid")}),
    "case13_webfetch": ("case13_webfetch_v3", lambda e: {
        "webfetch_part_n": e["kernel"]["webfetch_part_n"],
        "webfetch_completed": e["kernel"]["webfetch_completed"],
        "output_nonempty": e["kernel"]["output_nonempty"],
        "output_feature_hits": e["kernel"]["output_feature_hits"],
        "output_excerpt_head": e["kernel"]["output_excerpt"][:200],
        "first_page_truth_n": e["ui"]["first_page_truth_n"],
        "first_page_miss_n": e["ui"]["first_page_miss_n"],
        "reload_effective": e["reload"]["reload_effective"], "sid": e.get("sid")}),
    "case14_combo2": ("case14_combo2_v3", lambda e: {
        "tool_names_hit": e["kernel"]["tool_names_hit"],
        "tool_names_missing": e["kernel"]["tool_names_missing"],
        "tool_states": e["kernel"]["tool_states"],
        "bash_output_has_new": e["kernel"]["bash_output_has_new"],
        "bash_output_excerpt": e["kernel"]["bash_output_excerpt"],
        "file_has_new": e["kernel"]["file_has_new"], "file_no_old": e["kernel"]["file_no_old"],
        "file_kept_second": e["kernel"]["file_kept_second"],
        "first_page_truth_n": e["ui"]["first_page_truth_n"],
        "first_page_miss_n": e["ui"]["first_page_miss_n"],
        "reload_effective": e["reload"]["reload_effective"], "sid": e.get("sid")}),
}


def main():
    for case, (stem, extract) in CASES.items():
        runs = {}
        for run in ("run1", "run2"):
            p = os.path.join(ROOT, case, "v3_%s.json" % run)
            if not os.path.exists(p):
                continue
            with open(p, encoding="utf-8") as f:
                e = json.load(f)
            runs[run] = {"verdict": e.get("verdict"), "asserts": extract(e)}
        out = {"case": case, "probe": "test_reports/%s.py" % stem,
               "runs": runs,
               "verdicts": {r: v["verdict"] for r, v in runs.items()}}
        with open(os.path.join(ROOT, case, "assertions.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print(case, "->", json.dumps(out["verdicts"], ensure_ascii=False)[:200])


if __name__ == "__main__":
    main()
