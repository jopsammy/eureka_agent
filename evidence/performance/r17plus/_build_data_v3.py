# -*- coding: utf-8 -*-
"""Rebuild R17PLUS_DATA.json for the R17+ semantic-aligned redo (v3).

Headline root comparison = V16 frozen FLIP policy, 10-node tree, n=21 both arms:
  old (opencode 1.19.0, isolated)  p50 993.5 / p95 1144.8
  new (V16, prokaryon)             p50 1179.6 / p95 1357.7
Decomposition (means, additive): A_kernel / B_bridge / C_render.
The retired 13n waiting_children 808.2 and the stricter activity=terminal
diagnostic are kept OUT of the headline and only registered as retired/diagnostic.
"""
from __future__ import annotations

import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "R17PLUS_DATA.json")

with open(DATA, encoding="utf-8") as fh:
    old = json.load(fh)

child_stop = old["child_stop"]  # unchanged; Fig1 already carried verbatim

root_old = {
    "id": "O-R-10n-ALIGNED", "round": "R17+", "scope": "root", "arm": "old",
    "kernel": "old", "strategy": "old kernel, V16 frozen flip predicate, 10-node",
    "d_total_p50": 993.5, "d_total_p95": 1144.8,
    "d_total_min": 626.5, "d_total_max": 1172.2, "d_total_mean": 960.9,
    "n": 21, "n_attempted": 21, "valid_n": 21, "invalid_n": 0,
    "headline": True,
    "semantics": "v16_frozen_flip_policy",
    "source": "test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/SUMMARY.json",
    "note": "same predicate as V16; 10 nodes; real trusted pointer; terminal_count=1",
}
root_new = {
    "id": "R17-V16", "round": "R17", "scope": "root", "arm": "new",
    "kernel": "new", "strategy": "V16, V16 frozen flip predicate, 10-node",
    "d_total_p50": 1179.6, "d_total_p95": 1357.7,
    "d_total_min": 841.6, "d_total_max": 1358.4, "d_total_mean": 1175.2,
    "n": 21, "n_attempted": 23, "valid_n": 21, "invalid_n": 2,
    "headline": True,
    "semantics": "v16_frozen_flip_policy",
    "source": "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/REPORT.md",
    "note": "invalid 2 = dom_flip_missing (natural completion, not a stop sample)",
}

root_decomp = {
    "unit": "mean_ms (additive)",
    "segments": ["A_kernel", "B_bridge", "C_render"],
    "labels": {
        "A_kernel": "t_stop -> kernel terminal anchor",
        "B_bridge": "kernel terminal -> renderer eureka:cluster-terminal event (bridge + main process)",
        "C_render": "renderer event -> root DOM flip (commit + render)",
    },
    "old": {"A_kernel": 495.0, "B_bridge": 300.3, "C_render": 165.6,
            "D_mean": 960.9, "D_p50": 993.5, "D_p95": 1144.8},
    "new": {"A_kernel": 404.7, "B_bridge": 629.1, "C_render": 141.3,
            "D_mean": 1175.2, "D_p50": 1179.6, "D_p95": 1357.7},
    "old_p50_segments": {"A_kernel": 413.7, "B_bridge": 272.3, "C_render": 146.3},
    "new_p50_segments": {"A_kernel": 393.3, "B_bridge": 604.5, "C_render": 137.1},
    "old_p95_segments": {"A_kernel": 702.6, "B_bridge": 470.8, "C_render": 264.6},
    "new_p95_segments": {"A_kernel": 473.0, "B_bridge": 783.9, "C_render": 211.5},
    "delta_mean": {"A_kernel": -90.3, "B_bridge": 328.8, "C_render": -24.3, "D_mean": 214.3},
    "delta_p50": {"A_kernel": -20.4, "B_bridge": 332.2, "C_render": -9.2, "D_p50": 186.1},
    "delta_p95": {"A_kernel": -229.6, "B_bridge": 313.1, "C_render": -53.1, "D_p95": 212.9},
    "n": {"old": 21, "new": 21},
    "sources": {
        "old": "test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/DECOMP.json",
        "new": "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/DECOMP.json",
    },
    "note": "p50 segment deltas are not additive (percentiles); the waterfall uses means.",
}

root_semantic = {
    "one_liner": ("两端都按 V16 冻结谓词取首个根终止 DOM flip（state cancelled/failed 优先），"
                  "同为 10 节点、真实可信指针、n=21；旧核不再用 13n 口径。waiting_children 只是"
                  "子树投影未结算的同一 root-cancel 事件（V16 自身 6/21 亦然），不另立整树终态口径。"),
    "definition": {
        "flip_predicate": "state in {cancelled,failed} | terminated=true | activity=terminal | node_terminal in {cancelled,failed} (first wins, V16 frozen order)",
        "tree": "root 1 + 3 root children + 6 grandchildren = 10",
        "t_stop": "CDP trusted pointer pause click",
        "t_ui": "first root DOM flip under the predicate",
        "D_total": "t_ui - t_stop",
        "n": 21,
    },
    "validation": {
        "old_max_node": 10, "old_terminal_count": 1, "old_pointer_real": True,
        "old_dom_click": False, "old_valid_n": 21, "old_invalid_n": 0,
        "new_max_node": 10, "new_terminal_count": 1, "new_pointer_real": True,
        "new_dom_click": False, "new_valid_n": 21, "new_invalid_n": 2,
    },
}

retired = {
    "id": "O-R-13n-808.2", "status": "retired", "value_p50": 808.2,
    "reason": "13 nodes and root activity=waiting_children (early flip); not the V16 10-node event",
    "source": "test_reports/r17plus/arms/old_root/runs/OR_N21_13node/SUMMARY.json",
    "used_in_headline": False,
}

strict_diag = {
    "id": "O-R-10n-STRICT-TERMINAL", "status": "diagnostic_only",
    "old_p50": 3875.9, "old_p95": 5349.3, "old_n": 21,
    "new_single": 4204.7, "new_n": 1,
    "reason": ("stricter than V16: requires root activity=terminal. Both arms are dominated by a "
               "~3-4s subtree-activity projection lag (old 3875.9 n=21; new single 4204.7), so it is "
               "not the V16 comparator."),
    "sources": {
        "old": "test_reports/r17plus/arms/old_root/runs/OR_N21_10N_ALIGNED/SUMMARY.json",
        "new_single": "test_reports/r17plus/arms/old_root/runs/NEW_STRICT_SMOKE1/ORA-10N-01/run/stop_pilot.json",
    },
    "used_in_headline": False,
}

predicate_composition = {
    "note": ("Both arms use the SAME V16 frozen predicate. At the flip the DOM activity label may "
             "still be waiting_children (the subtree projection has not settled); that is the same "
             "root-cancel event, not a second terminal definition."),
    "old": {"n": 21, "terminal_at_flip": 3, "waiting_children_at_flip": 18,
            "root_resumed_after_cancel": 6,
            "p50_all": 993.5, "p50_non_resumed": 1058.7, "p95_non_resumed": 1144.8,
            "n_non_resumed": 15},
    "new": {"n": 21, "terminal_at_flip": 15, "waiting_children_at_flip": 6,
            "root_resumed_after_cancel": 0, "p50_all": 1179.6},
}

meta = {
    "report": "R17+", "version": "v3-semantic-aligned",
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "author_role": "R17+ semantic-aligned group lead (middle layer)",
    "write_surface": ["test_reports/r17plus/**",
                      ".trae/documents/20261123_模块0_R17plus实施记录.md"],
    "semantics": root_semantic["one_liner"],
    "verdicts": {
        "child_stop": "PASS (reused; n>=21 headline points verified from source)",
        "root_old_aligned": "PASS (21/21 valid; V16 predicate; 10 nodes)",
        "root_new_V16": "PASS (21/21 valid)",
        "root_gap": "old faster by 186.1ms p50 (+18.7% for new); gap located in B_bridge",
    },
    "sources_of_truth": "Each plotted point carries a source file; nothing is interpolated.",
}

attribution = old.get("attribution") or {}

data = {
    "meta": meta,
    "child_stop": child_stop,
    "root_stop": [root_old, root_new],
    "root_decomp": root_decomp,
    "root_semantic": root_semantic,
    "retired_root": retired,
    "strict_diagnostic": strict_diag,
    "predicate_composition": predicate_composition,
    "attribution": attribution,
}

with open(DATA, "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=1)
print(json.dumps({"ok": True, "child": len(child_stop), "root": len(data["root_stop"]),
                  "generated_at": meta["generated_at"]}, ensure_ascii=False))
