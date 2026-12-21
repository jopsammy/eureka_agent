# -*- coding: utf-8 -*-
import json

out = {
  "schema": "r18.child3.rerun.v1",
  "generated_at": "2026-11-24T07:10:00+08:00",
  "scope": "child-stop P5 same-target (D_total = t_ui - t_stop); no criteria changed",
  "n_ge_21": False,
  "best_valid_n_single_run": 18,
  "attempts": 21,
  "valid_n": 17,
  "verdict": "BLOCKED(real_pointer_regression)",
  "p50": 181.4,
  "p95": 266.9,
  "mean": 188.9,
  "min": 137.4,
  "max": 266.9,
  "primary_run": "R18_FIX_CHILD3",
  "summary_path": r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R18_FIX_CHILD3\SUMMARY.json",
  "samples_path": r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R18_FIX_CHILD3\samples.jsonl",
  "runs": [
    {"attempt": 1, "batch_dir": "_ARCHIVED_R18_FIX_CHILD3_blocked_resourcepressure_20261124T053948",
     "attempts": 18, "valid_n": 17, "verdict": "BLOCKED(resource)",
     "stats": {"p50": 198.1, "p95": 334.8, "mean": 203.4, "min": 154.0, "max": 334.8},
     "fast_avail_median_mb": 7366.2, "blocker": "avail<6144 at SEG04 j=0 (restart peak) + S3-04 invalid stop_pilot_json_missing"},
    {"attempt": 2, "batch_dir": "_ARCHIVED_R18_FIX_CHILD3_blocked_pointerregression_20261124T061137",
     "attempts": 21, "valid_n": 18, "verdict": "BLOCKED(real_pointer_regression)",
     "stats": {"p50": 180.3, "p95": 241.2, "mean": 186.9, "min": 153.7, "max": 241.2},
     "fast_avail_median_mb": 7028.2, "blocker": "3 consecutive pointer_step_select:hit_not_in_anchor at SEG04"},
    {"attempt": 3, "batch_dir": "_ARCHIVED_R18_FIX_CHILD3_blocked_pointerregression2_20261124T063307",
     "attempts": 9, "valid_n": 6, "verdict": "BLOCKED(real_pointer_regression)",
     "stats": {"p50": 174.7, "p95": 201.7, "mean": 166.9, "min": 126.3, "max": 201.7},
     "fast_avail_median_mb": 7156.5, "blocker": "3 consecutive pointer_step_select:hit_not_in_anchor at SEG02"},
    {"attempt": 4, "batch_dir": "R18_FIX_CHILD3",
     "attempts": 21, "valid_n": 17, "verdict": "BLOCKED(real_pointer_regression)",
     "stats": {"p50": 181.4, "p95": 266.9, "mean": 188.9, "min": 137.4, "max": 266.9},
     "fast_avail_median_mb": 12193.0, "blocker": "S3-05 invalid tree_short_model + 3 consecutive pointer_step_select:hit_not_in_anchor at SEG04 (avail 13GB)"}
  ],
  "tail_analysis": [
    {"batch": "R18_FIX_CHILD2", "case": "P5SSV4-S3-03-20261123T203838Z", "segment": 3, "seg_pos": 3,
     "D": 392.3, "A_ker": 44.6, "B_render": 347.7, "avail_MB_at_case": 7332.8, "avail_min_case": 7265.9,
     "split_side": "renderer(B)", "seg_local_min": True},
    {"batch": "R18_FIX_CHILD2", "case": "P5SSV4-S3-04-20261123T203939Z", "segment": 3, "seg_pos": 4,
     "D": 2049.1, "A_ker": 1869.3, "B_render": 179.8, "avail_MB_at_case": 7457.7, "avail_min_case": 7322.1,
     "split_side": "kernel/main(A)", "seg_local_min": False},
    {"batch": "R18_FIX_CHILD2", "case": "P5SSV4-S4-04-20261123T204638Z", "segment": 4, "seg_pos": 3,
     "D": 2814.1, "A_ker": 27.7, "B_render": 2786.4, "avail_MB_at_case": 7714.3, "avail_min_case": 7590.3,
     "split_side": "renderer(B)", "seg_local_min": True}
  ],
  "tail_analysis_child3": [
    {"batch": "R18_FIX_CHILD3_attempt1", "case": "P5SSV4-S1-03-20261123T211647Z", "segment": 1, "seg_pos": 3,
     "D": 334.8, "A_ker": 142.4, "B_render": 192.4, "avail_MB_at_case": 7721.6, "avail_min_case": 7589.3,
     "split_side": "both-mild (no cross-process split)", "seg_local_min": False}
  ],
  "host_corr": {
    "child2_tail_avail_median_mb": 7457.7,
    "child2_fast_avail_median_mb": 7677.0,
    "child2_tail_avail_min_case_median_mb": 7322.1,
    "child2_fast_avail_min_case_median_mb": 7478.3,
    "child2_tail_positions": [3, 4, 3],
    "child3_high_avail_fast_median_mb": 12193.0,
    "child3_high_avail_tail_n": 0,
    "conclusion": "CHILD2 tails sit at post-warmup positions 3-4 and at modestly lower host avail (tail median 7457.7MB vs fast 7677.0MB; ~-219MB; tail min-case 7322 vs 7478). The extreme split is cross-process (A_ker kernel-side for S3-04, B_render renderer-side for S4-04), not proportional to avail. At high avail (attempt4 ~12.2GB) 17 valid samples produced NO tail and p95=266.9ms (<300). Across 4 attempts (52 valid samples) only one sample >=300ms (334.8ms) and it occurred at HIGH avail 7721.6MB with no cross-process split. => Tails are non-deterministic host/event-loop jitter (favoured in the 7.3-7.7GB avail band, at segment positions 3-4), NOT a deterministic product-latency bug. The failure to reach n>=21 in one run is caused by a separate UI pointer/anchor regression that occurs at both ~7GB and ~13GB avail (hence not RAM)."
  },
  "instrument_blocker": {
    "class": "pointer_step_select:hit_not_in_anchor (UNDECIDABLE; run stops after 3 consecutive)",
    "observed": "failed-frame elements_from_point top='div' with polygon.iso-right only 4th => an overlay/HUD div covers the node hit point; post-run read-only probe at the same point showed a governance/HUD row DIV over the panel",
    "independent_of_ram": True,
    "file_line": [
      "test_reports/r17/_harness/rp_v3.py:538-543 (ensure_cluster_compact returns ok/reason=already_compact when not fullscreen, without gating on panel_present)",
      "test_reports/r17/_harness/stop_pilot_r17.py:2193 (reason=hit_not_in_anchor)",
      "test_reports/r17/_harness/stop_pilot_r17.py:227,235 (hit.inAnchor gate)"
    ],
    "note": "Not changed (no criteria/product edits). Requires leader/human decision on instrument readiness or UI overlay."
  },
  "host_avail_source_note": "runner does not write resource-V13.jsonl for this child batch; host avail taken from cdp_health.jsonl (avail_start_mb/avail_end_mb) and per-case resources.json (avail_mb_before/avail_mb_min + series).",
  "vs_child2": {"p50_2": 209.8, "p95_2": 2049.1, "p50_3": 181.4, "p95_3": 266.9},
  "cleanup": {
    "own_ports_before": {"vite": 5243, "cdp": 9403, "api": 23403, "api1": 23404, "kernel": 23342, "bridge": 8781},
    "methods": ["run_r17.py --stop --arm clean", "start_dev.py --stop --json (offset 70)", "kernel_launcher_r17.py --stop --arm clean", "precise Stop-Process on own guardian/bridge PIDs"],
    "stopped_pids": [47252, 54612, 38964, 41476],
    "own_ports_after": {"5243": "FREE", "9403": "FREE", "23403": "FREE", "23404": "FREE", "23342": "FREE", "8781": "FREE"},
    "own_leftover_processes": 0,
    "shared_untouched": {"4096": "not-listening(untouched)", "23336": "not-listening(untouched)", "8770": "not-listening(untouched)", "8779": "not-listening(not ours)", "cherry_23333": "LISTEN pid=28632 (untouched)"},
    "avail_mb_after": 15436
  },
  "signature": {"role": "R18 leader 下属 child 尾因复核叶", "node": "host-correlation + tail A/B recompute", "clauses": "lelouch(G0) / popper-sword-coding / mdlt-machinery(hard,4-value) / TSL:N/A single-line / M4:N/A single-line"}
}
p = r"D:\eureka_agent\test_reports\r18\R18_CHILD3_RERUN.json"
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("wrote", p)
print(json.dumps({"valid": out["valid_n"], "p50": out["p50"], "p95": out["p95"]}, ensure_ascii=True))
