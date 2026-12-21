#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E0-M2-DIAG report consistency check.

Purpose: prove that the numbers printed in E0_M2_DIAG.md / .html still match the
source JSON in this directory (and that every chart referenced by the HTML exists).

Read-only with respect to evidence. Writes nothing.
Exit code: 0 = PASS, 1 = FAIL.
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN0 = os.path.dirname(HERE)


def j(rel: str):
    with open(os.path.join(RUN0, rel), encoding="utf-8") as f:
        return json.load(f)


def close(a, b, tol=5e-4):
    return abs(float(a) - float(b)) <= tol


results = []


def check(name, ok, detail):
    results.append((name, bool(ok), detail))
    print(("PASS  " if ok else "FAIL  ") + f"{name}: {detail}")


def main() -> int:
    stats = j("diag/fake_proxy_stats.json")
    norm = j("diag/normalization.json")
    tax = j("diag/taxonomy_report.json")
    sem = j("diag/semantic_equiv.json")
    inp = j("diag/input_diff.json")
    dec = norm["decomposition"]
    dims = {d["id"]: d for d in norm["dimensions"]}

    # ---- 6 key number groups (source JSON as truth) ----
    fake_ratio = stats["raw_eps_5s_window"]["fake"]["ratio_base_over_fixed"]
    check("01 fake raw-eps ratio = report 8.70x", close(fake_ratio, 8.7021, 1e-3),
          f"source={fake_ratio:.4f} report=8.70x")

    real_ratio = stats["raw_eps_5s_window"]["real"]["ratio_base_over_fixed"]
    check("02 real raw-eps ratio = report 9.35x", close(real_ratio, 9.352, 1e-3),
          f"source={real_ratio:.4f} report=9.35x")

    rel = stats["fake_proxy_quality"]["ratio_rel_error"]
    check("03 fake proxy relative error = report 6.95%", close(rel, 0.0695, 1e-4),
          f"source={rel:.6f} report=6.95%")

    ps_b = dims["per_session"]["values"]["baseline"]["value"]
    ps_f = dims["per_session"]["values"]["fixed"]["value"]
    check("04 events/session = report 8.55 vs 5.00 (1.71x)",
          close(ps_b, 8.55) and close(ps_f, 5.0) and close(ps_b / ps_f, 1.71, 1e-3),
          f"source={ps_b:.2f}/{ps_f:.2f} ratio={ps_b/ps_f:.4f}")

    wr = dec["whole_run_eps_ratio_baseline_over_fixed"]
    check("05 whole-run eps ratio = report 1.28x", close(wr, 1.279489, 1e-4),
          f"source={wr:.6f}")

    tot = tax["arms"]["baseline"]["taxonomy"]["totals"]
    check("06 baseline 855 = eff 462 + inv 393",
          tot["all_events"] == 855 and tot["effective_events"] == 462 and tot["invalid_events"] == 393,
          f"source all={tot['all_events']} eff={tot['effective_events']} inv={tot['invalid_events']}")

    # ---- secondary numbers used in the answer ----
    gap = dec["gap_ratio_required_over_actual"]
    check("07 12.9x gap = required/actual", close(gap, 12.928009, 1e-4),
          f"source={gap:.6f} required={dec['verdict_required_eps']:.4f} actual={dec['reported_eps']['fixed']:.4f}")

    m1 = stats["m1_p50_ms"]
    check("08 M1 p50 fake=461/58.25 real=404/40.0",
          close(m1["fake"]["baseline"]["mean"], 461.0, 1e-6)
          and close(m1["fake"]["fixed"]["mean"], 58.25, 1e-6)
          and close(m1["real"]["baseline"]["mean"], 404.0, 1e-6)
          and close(m1["real"]["fixed"]["mean"], 40.0, 1e-6),
          "source=fake_proxy_stats.json#/m1_p50_ms")

    # decomposition identity on the run-2 pairing (same-run exactness)
    win_b = norm["columns"]["baseline"]["steady_window_rows"] / norm["columns"]["baseline"]["total_events"]
    win_f = norm["columns"]["fixed"]["steady_window_rows"] / norm["columns"]["fixed"]["total_events"]
    ident = (ps_b / ps_f) * (win_b / win_f) * dec["window_duration_ratio_baseline_over_fixed"]
    measured = dec["reported_eps"]["baseline"] / dec["reported_eps"]["fixed"]
    check("09 decomposition identity (run2) == measured raw ratio",
          close(ident, measured, 0.05),
          f"identity={ident:.4f} measured={measured:.4f}")

    # real whole-run [derived] from case wall + durable event totals on disk
    bwall = [j(f"real_baseline/M2_real_run{i}/result.json")["wall_actual"] for i in (1, 2)]
    fwall = [j(f"real_treatment/M2_real_run{i}/result.json")["wall_actual"] for i in (1, 2)]
    bn = [j(f"real_baseline/M2_real_run{i}/events_dump.json")["events_total"] for i in (1, 2)]
    fn = [j(f"real_treatment/M2_real_run{i}/events_dump.json")["events_total"] for i in (1, 2)]
    beps = sum(n / w for n, w in zip(bn, bwall)) / 2
    feps = sum(n / w for n, w in zip(fn, fwall)) / 2
    check("10 real whole-run eps [derived] ~1.75x (not 1.28x)",
          close(beps / feps, 1.746, 0.01),
          f"baseline={beps:.3f} fixed={feps:.3f} ratio={beps/feps:.4f}")

    # ---- semantic verdicts are as reported ----
    check("11 control plane verdict NOT_EQUIVALENT",
          sem["control_plane"]["verdict"] == "NOT_EQUIVALENT"
          and sem["control_plane"]["terminal_facts"]["baseline"]["terminal_events"] == 0
          and sem["control_plane"]["seq_gapless"]["equivalent"] is True,
          "source=semantic_equiv.json#/control_plane")
    check("12 content level BLOCKED",
          sem["content_level"]["status"] == "BLOCKED"
          and sem["content_level"]["baseline_evidence"]["model_output_present"] is True
          and sem["content_level"]["fixed_evidence"]["model_output_present"] is False,
          "source=semantic_equiv.json#/content_level")
    check("13 input_diff 2 equivalent / >=4 not-equivalent / 2 blocked",
          len(inp["conclusion"]["equivalent"]) == 2
          and len(inp["conclusion"]["not_equivalent"]) >= 4
          and len(inp["conclusion"]["blocked"]) == 2,
          f"source=input_diff.json#/conclusion eq={len(inp['conclusion']['equivalent'])} "
          f"neq={len(inp['conclusion']['not_equivalent'])} blocked={len(inp['conclusion']['blocked'])}")

    # ---- report files + chart references ----
    md_path = os.path.join(HERE, "E0_M2_DIAG.md")
    html_path = os.path.join(HERE, "E0_M2_DIAG.html")
    check("14 E0_M2_DIAG.md exists", os.path.exists(md_path), md_path)
    check("15 E0_M2_DIAG.html exists", os.path.exists(html_path), html_path)

    html = open(html_path, encoding="utf-8").read() if os.path.exists(html_path) else ""
    md = open(md_path, encoding="utf-8").read() if os.path.exists(md_path) else ""
    refs = sorted(set(re.findall(r'src="(charts/[^"]+\.png)"', html)))
    check("16 HTML references >=4 charts", len(refs) >= 4, f"refs={refs}")
    missing = [r for r in refs if not os.path.exists(os.path.join(HERE, r))]
    check("17 every HTML chart file exists", not missing, f"missing={missing}")

    # citation-index integrity: labels must point at the matching dimension id
    md_lines = md.splitlines()
    whole_line = next((l for l in md_lines if "整轮 events / s（case elapsed）" in l), "")
    bytes_line = next((l for l in md_lines if l.startswith("| bytes / event")), "")
    dim_ids = [d["id"] for d in norm["dimensions"]]
    cit_ok = ("#/dimensions/8" in whole_line and dim_ids[8] == "whole_run_eps"
              and "#/dimensions/7" in bytes_line and dim_ids[7] == "bytes_per_event")
    check("21 MD dimension citations map to correct ids", cit_ok,
          f"dims[8]={dim_ids[8]} dims[7]={dim_ids[7]}")

    tokens = {
        "8.70": "8.70", "9.35": "9.35", "6.95": "6.95", "1.71": "1.71",
        "1.28": "1.28", "12.93": "12.93", "855": "855", "462": "462", "393": "393",
        "8.55": "8.55", "5.00": "5.00", "experiment-semantics conclusion": "实验语义缺陷",
        "derived marker": "[derived]", "blocked marker": "[BLOCKED]",
    }
    missing_tok = [k for k, v in tokens.items() if v not in md]
    check("18 MD contains key numbers + explicit markers", not missing_tok,
          f"missing={missing_tok}")

    src_tok = ["fake_proxy_stats.json", "normalization.json", "taxonomy_report.json",
               "semantic_equiv.json", "input_diff.md", "REAL_ARM.md"]
    missing_src = [t for t in src_tok if t not in md]
    check("19 MD cites every evidence source", not missing_src, f"missing={missing_src}")

    # self-check of the checker: a deliberately wrong expectation must fail
    red = not close(8.7021 + 0.5, 8.7021, 1e-3)
    check("20 checker has discrimination (red-side probe)", red, "injected +0.5 must be rejected")

    n = len(results)
    npass = sum(1 for _, ok, _ in results if ok)
    print(f"\nCONSISTENCY {'PASS' if npass == n else 'FAIL'} ({npass}/{n})")
    return 0 if npass == n else 1


if __name__ == "__main__":
    sys.exit(main())
