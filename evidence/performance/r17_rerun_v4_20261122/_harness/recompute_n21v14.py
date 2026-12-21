# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf N21-V14: read-only recompute of the V14 batch reporting.

Reads (never writes into) runs/R17_ROOT_N21V14/{samples,segments,SUMMARY,resource-V13}
and emits RECOMPUTE_V14.json + RECOMPUTE_V14.md. The frozen VALID predicate stays in
v4_common (imported, unchanged); this script only tabulates/recomputes.
"""
import json
import os
import sys

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
HARNESS = os.path.join(V4, "_harness")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)
import v4_common as C  # noqa: E402

RUN = os.path.join(V4, "runs", "R17_ROOT_N21V14")


def _jsonl(path):
    out = []
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except Exception:  # noqa: BLE001
                        pass
    return out


def main():
    samples = _jsonl(os.path.join(RUN, "samples.jsonl"))
    segments = _jsonl(os.path.join(RUN, "segments.jsonl"))
    timeline = _jsonl(os.path.join(RUN, "resource-V13.jsonl"))
    summary = {}
    sp = os.path.join(RUN, "SUMMARY.json")
    if os.path.isfile(sp):
        with open(sp, "r", encoding="utf-8") as fh:
            summary = json.load(fh)

    valid = [s for s in samples if s.get("valid")]
    invalid = [s for s in samples if not s.get("valid")]
    natural = [s for s in samples if C.is_natural_completion(s)]
    resource_blocks = [s for s in samples
                       if str(s.get("adapter_reason") or "").startswith("resource")]
    by_class = {}
    for s in invalid:
        c = s.get("invalid_class") or C.classify_invalid(s)
        by_class[c] = by_class.get(c, 0) + 1
    raw_by_reason = {}
    for s in invalid:
        r = s.get("invalid_reason") or "unknown"
        raw_by_reason[r] = raw_by_reason.get(r, 0) + 1

    startup = [r for r in timeline if r.get("stage") == "startup"]
    pre_case = [r for r in timeline if r.get("stage") == "pre_case"]
    pre_restart = [r for r in timeline if r.get("stage") == "pre_restart"]
    waited_stages = [r for r in timeline if r.get("waited_ms")]

    rec = {
        "batch": "R17_ROOT_N21V14",
        "attempts": len(samples),
        "valid_n": len(valid),
        "target_valid": summary.get("target_valid", 21),
        "four_value": summary.get("verdict"),
        "four_value_reason": summary.get("verdict_reason"),
        "natural_completion_n": len(natural),
        "natural_completion_cases": [s.get("case_id") for s in natural],
        "excluded_child_stop_n": sum(1 for s in samples
                                     if s.get("record_mode") == "child-stop"),
        "invalid_by_class": by_class,
        "invalid_raw_by_reason": raw_by_reason,
        "adapter_resource_avail_low_n": len(resource_blocks),
        "adapter_resource_avail_low_cases": [s.get("case_id") for s in resource_blocks],
        "D_total_ms": C.dist_stats([s.get("D_total") for s in valid]),
        "identity_ms": C.dist_stats([s.get("identity_ms") for s in valid]),
        "max_node_ms": C.dist_stats([s.get("max_node") for s in valid]),
        "flip_wait_ms": C.dist_stats([s.get("flip_wait_ms") for s in samples]),
        "flip_window_s": sorted({s.get("flip_window_s") for s in samples
                                 if s.get("flip_window_s") is not None}),
        "flip_late_rescued_n": sum(1 for s in samples
                                   if s.get("flip_late_rescued") is True),
        "flip_late_rescued_cases": [s.get("case_id") for s in samples
                                    if s.get("flip_late_rescued") is True],
        "dom_succeeded_vs_interrupted_n": sum(
            1 for s in samples if s.get("dom_succeeded_vs_interrupted") is True),
        "dom_succeeded_vs_interrupted_cases": [
            s.get("case_id") for s in samples
            if s.get("dom_succeeded_vs_interrupted") is True],
        "tree_short_n": sum(1 for s in samples if s.get("tree_short") is True),
        "case_seconds": C.dist_stats([s.get("wall_actual_s") for s in samples]),
        "adapter_case_seconds_all_attempts": C.dist_stats(
            [s.get("adapter_wall_actual_s") for s in samples]),
        "wall_s": (summary.get("budget") or {}).get("elapsed_s"),
        "wall_budget_s": (summary.get("budget") or {}).get("wall_budget_s"),
        "segments_n": len(segments),
        "segment_stop_reasons": {str(s.get("segment")): s.get("stop_reason")
                                 for s in segments},
        "restart_skipped_low_mem_n": sum(
            1 for s in segments
            if s.get("restart_skipped_low_mem")
            or (s.get("restart") or {}).get("restart_skipped_low_mem")),
        "restart_skipped_low_mem_segments": [
            s.get("segment") for s in segments
            if s.get("restart_skipped_low_mem")
            or (s.get("restart") or {}).get("restart_skipped_low_mem")],
        "restart_mem_gate_detail": [
            {"segment": s.get("segment"),
             "avail_mb": (s.get("restart") or {}).get("restart_mem_gate", {}).get("avail_mb"),
             "waited_ms": (s.get("restart") or {}).get("restart_mem_gate", {}).get("waited_ms"),
             "polls_n": (s.get("restart") or {}).get("restart_mem_gate", {}).get("polls_n"),
             "skipped": bool(s.get("restart_skipped_low_mem")
                             or (s.get("restart") or {}).get("restart_skipped_low_mem"))}
            for s in segments
            if (s.get("restart") or {}).get("restart_mem_gate")],
        "resource_timeline": {
            "file": os.path.join(RUN, "resource-V13.jsonl"),
            "entries": len(timeline),
            "startup_gate": startup[-1] if startup else None,
            "pre_case_waits_n": len(pre_case),
            "pre_case_waited_ms_total": round(sum(
                float(r.get("waited_ms") or 0) for r in pre_case), 1),
            "pre_restart_waits": [
                {"ts": r.get("ts"), "avail_mb": r.get("avail_mb"),
                 "waited_ms": r.get("waited_ms"), "ok": r.get("ok"),
                 "polls_n": r.get("polls_n")} for r in pre_restart],
            "avail_min_mb": min([r.get("avail_mb") for r in timeline
                                 if r.get("avail_mb") is not None] or [None]),
            "avail_max_mb": max([r.get("avail_mb") for r in timeline
                                 if r.get("avail_mb") is not None] or [None]),
            "waited_events_n": len(waited_stages),
            "waited_ms_total": round(sum(float(r.get("waited_ms") or 0)
                                         for r in waited_stages), 1),
        },
        "samples_file": os.path.join(RUN, "samples.jsonl"),
        "summary_file": sp,
        "report_file": os.path.join(RUN, "REPORT.md"),
    }
    if rec["four_value"] is None and not summary:
        rec["note"] = "SUMMARY.json not written yet (run still in flight or killed)"
    out = os.path.join(RUN, "RECOMPUTE_V14.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)

    lines = ["# R17_ROOT_N21V14 recompute (read-only)\n",
             "- four-value: `%s` 鈥?%s" % (rec["four_value"], rec["four_value_reason"]),
             "- attempts: %d; valid_n: %d / %d; natural_completion_n: %d; "
             "adapter_resource_avail_low_n: %d"
             % (rec["attempts"], rec["valid_n"], rec["target_valid"],
                rec["natural_completion_n"], rec["adapter_resource_avail_low_n"]),
             "- invalid_by_class: `%s`" % json.dumps(by_class, ensure_ascii=False),
             "- invalid_raw_by_reason: `%s`" % json.dumps(raw_by_reason, ensure_ascii=False),
             "- D_total(ms): `%s`" % json.dumps(rec["D_total_ms"], ensure_ascii=False),
             "- identity(ms): `%s`" % json.dumps(rec["identity_ms"], ensure_ascii=False),
             "- flip_wait(ms): `%s`; flip_window_s: %s"
             % (json.dumps(rec["flip_wait_ms"], ensure_ascii=False),
                rec["flip_window_s"]),
             "- flip_late_rescued_n: %d; dom_succeeded_vs_interrupted_n: %d; tree_short_n: %d"
             % (rec["flip_late_rescued_n"], rec["dom_succeeded_vs_interrupted_n"],
                rec["tree_short_n"]),
             "- case_seconds: `%s`; wall: %ss / %ss"
             % (json.dumps(rec["case_seconds"], ensure_ascii=False), rec["wall_s"],
                rec["wall_budget_s"]),
             "- adapter_case_seconds (all attempts, incl BLOCKED): `%s`"
             % json.dumps(rec["adapter_case_seconds_all_attempts"], ensure_ascii=False),
             "- segments: %d; restart_skipped_low_mem_n: %d %s"
             % (rec["segments_n"], rec["restart_skipped_low_mem_n"],
                rec["restart_skipped_low_mem_segments"]),
             "- resource timeline: `%s`" % json.dumps(rec["resource_timeline"],
                                                      ensure_ascii=False)]
    with open(os.path.join(RUN, "RECOMPUTE_V14.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(json.dumps({"out": out, "valid_n": rec["valid_n"],
                      "attempts": rec["attempts"],
                      "four_value": rec["four_value"],
                      "resource_blocks": rec["adapter_resource_avail_low_n"],
                      "restart_skipped": rec["restart_skipped_low_mem_n"]},
                     ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


