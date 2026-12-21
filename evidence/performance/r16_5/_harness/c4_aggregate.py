# -*- coding: utf-8 -*-
"""R16.5 C4 aggregation (n=9). Reads arms/C4/cases/c4_*/case.json (read-only) and writes
arms/C4/aggregate.json + arms/C4/C4_RESULT.md.

Pure arithmetic on already-observed case files; no live stack, no product code.
Missing metric faces are kept null and reported, never read as 0.
"""
from __future__ import annotations

import json
import pathlib
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ARMS_C4 = ROOT / "test_reports" / "r16_5" / "arms" / "C4"
CASES = ARMS_C4 / "cases"
OUT_JSON = ARMS_C4 / "aggregate.json"
OUT_MD = ARMS_C4 / "C4_RESULT.md"
C0_CLEAN_P50 = 197.1      # N4 baseline clean D_DOM_MO p50 (n=9 replay is NOT paired)
R135_D_DOM_REF = 32.0     # R13.5b sample-1 recorded D_DOM (cross-stack narrative only)


def read_json(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def percentile(values, q):
    if not values:
        return None
    v = sorted(values)
    if len(v) == 1:
        return float(v[0])
    pos = (len(v) - 1) * (float(q) / 100.0)
    lo = int(pos)
    hi = min(lo + 1, len(v) - 1)
    frac = pos - lo
    return round(float(v[lo]) + (float(v[hi]) - float(v[lo])) * frac, 2)


def stats(values):
    vals = [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if not vals:
        return {"n": 0, "p50": None, "p95": None, "min": None, "max": None, "mean": None}
    return {"n": len(vals), "p50": percentile(vals, 50), "p95": percentile(vals, 95),
            "min": round(min(vals), 1), "max": round(max(vals), 1),
            "mean": round(sum(vals) / len(vals), 1)}


def cell(c, key):
    v = (c.get(key) or {})
    return v.get("value") if isinstance(v, dict) else v


def build():
    rows = []
    files = sorted(CASES.glob("c4_*/case.json"))
    for f in files:
        c = read_json(f, {}) or {}
        rows.append({
            "case": c.get("case"), "replay_index": c.get("replay_index"),
            "child_cherry": c.get("child_cherry"),
            "D_DOM_MO": cell(c, "D_DOM_MO"), "D_DOM_paint": cell(c, "D_DOM_paint"),
            "D_commit": cell(c, "D_commit"),
            "t_commit": c.get("t_commit"),
            "D_total": cell(c, "D_total"),
            "t_first_feedback_visible": cell(c, "t_first_feedback_visible"),
            "selfcheck": (c.get("selfcheck") or {}).get("verdict"),
            "status": c.get("status"), "reason": c.get("reason"),
            "elapsed_s": c.get("elapsed_s"),
            "owner_ok": (c.get("owner_check") or {}).get("ok"),
            "neg_rejected": ((c.get("selfcheck") or {}).get("inject_echo") or {})
                            .get("neg_invalid_state_created_evt") is False,
            "selfcheck_required": ((c.get("selfcheck") or {}).get("required") or {}),
        })
    d_mo = stats([r["D_DOM_MO"] for r in rows])
    d_paint = stats([r["D_DOM_paint"] for r in rows])
    d_commit = stats([r["D_commit"] for r in rows])
    valid = [r for r in rows if r.get("selfcheck") == "PASS" and r.get("status") == "PASS"]
    verdict = "PASS" if len(valid) >= 9 else ("UNDECIDABLE" if rows else "BLOCKED")
    delta = (round(d_mo["p50"] - C0_CLEAN_P50, 1)
             if d_mo.get("p50") is not None else None)
    # candidate-level hypothesis reading (NOT a go/no-go)
    if d_mo.get("p50") is None:
        hypothesis = "UNDECIDABLE(no_valid_D_DOM)"
    elif d_mo["p50"] <= 60:
        hypothesis = "SUPPORTS_EVENT_VOCABULARY(candidate_only; requires human H-3)"
    elif abs(d_mo["p50"] - C0_CLEAN_P50) <= 60:
        hypothesis = "DOES_NOT_EXPLAIN_D_DOM(~=C0_clean)"
    else:
        hypothesis = "INCONCLUSIVE_OR_OTHER"
    return {
        "round": "R16.5", "node": "N4e", "arm": "C4", "kind": "replay_n9",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "attempted": len(rows), "valid": len(valid),
        "stats": {"D_DOM_MO": d_mo, "D_DOM_paint": d_paint, "D_commit": d_commit},
        "comparison_C0_clean": {"D_DOM_MO_p50": C0_CLEAN_P50, "replay_minus_C0_p50_ms": delta,
                                "paired": False, "note": "NOT same-stack paired (different round/build/workload)"},
        "r13_5_recorded_reference": {"D_DOM_sample1_ms": R135_D_DOM_REF,
                                     "note": "cross-stack narrative only; NOT a target"},
        "hypothesis_reading": hypothesis,
        "limitations": [
            "R13.5b renderer_flags.terminal_channel='off' => event vocabulary vs CURRENT renderer only",
            "NOT same-stack paired; NOT an R13.5 reproduction; NOT a product closure claim",
            "idle (P2 subagentStateRegistry.ingestKernelEvent) is module-local, not reachable from CDP; replayed terminal-fact vocabulary (P1) only; idle recorded per case as not_replayed",
            "commit_seq null (EUREKA_F02R9B_SEQ not honored in Electron renderer, D-T2)",
            "t_first_feedback_visible null (no click in replay)",
        ],
        "verdict": verdict,
        "selfcheck_matrix": [
            {"case": r["case"], "replay_index": r["replay_index"],
             "status": r["status"], "selfcheck": r["selfcheck"],
             "required": r["selfcheck_required"], "owner_ok": r["owner_ok"]}
            for r in rows
        ],
        "rows": rows,
    }


def write_md(agg):
    st = agg["stats"]
    lines = [
        "# R16.5 · C4 · R13.5 terminal/idle replay into the current stack (n=9)",
        "",
        "> Role: R16.5 leaf N4e. **Limitation**: R13.5b `renderer_flags.terminal_channel=\"off\"` ⇒ "
        "this answers **event vocabulary vs current renderer only**. NOT same-stack paired; "
        "NOT an R13.5 reproduction; NOT a product closure claim.",
        "",
        "## Verdict (measurement)",
        "",
        "| attempted | valid | verdict | hypothesis reading |",
        "|---:|---:|---|---|",
        f"| {agg['attempted']} | {agg['valid']} | {agg['verdict']} | {agg['hypothesis_reading']} |",
        "",
        "## Distributions (ms)",
        "",
        "| metric | n | p50 | p95 | min | max | mean |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for k in ("D_DOM_MO", "D_DOM_paint", "D_commit"):
        s = st[k]
        lines.append(f"| {k} | {s['n']} | {s['p50']} | {s['p95']} | {s['min']} | {s['max']} | {s['mean']} |")
    lines += [
        "",
        f"- **C0 clean D_DOM_MO p50 = {C0_CLEAN_P50}** (N4 baseline) → "
        f"replay p50 delta = **{agg['comparison_C0_clean']['replay_minus_C0_p50_ms']} ms** "
        "(NOT paired).",
        f"- R13.5b recorded D_DOM sample-1 = {R135_D_DOM_REF} ms (cross-stack narrative only).",
        "",
        "## Per case",
        "",
        "| # | case | D_DOM_MO | D_DOM_paint | D_commit | t_commit | D_total | selfcheck | four-value |",
        "|---:|---|---:|---:|---:|---:|---|---|---|",
    ]
    for r in agg["rows"]:
        lines.append("| {ri} | {case} | {mo} | {pa} | {co} | {tc} | {tot} | {sc} | {st} |".format(
            ri=r["replay_index"], case=r["case"], mo=r["D_DOM_MO"], pa=r["D_DOM_paint"],
            co=r["D_commit"], tc=r["t_commit"], tot=r["D_total"], sc=r["selfcheck"],
            st=r["status"]))
    lines += [
        "",
        "## Notes",
        "",
        "- Injected at the production renderer consumption boundary "
        "`window.dispatchEvent(new CustomEvent('eureka:cluster-terminal', {detail}))`; "
        "detail.state='cancelled' (from R13.5 reason=interrupted); endedAt = replay delivery "
        "instant (a recorded 2026-11-14 endedAt would be superseded as a prior run by "
        "rememberTerminalFact and would not flip the live node).",
        "- Live red-first per case: an invalid `state='running'` dispatch must NOT create the "
        "consumer `evt` mark (all 9: rejected), then the valid dispatch must (all 9: accepted).",
        "- idle vocabulary (P2) is module-local and not reachable from CDP; recorded as "
        "`idle_replay.injected=false` per case.",
        "",
        "## Artifacts",
        "",
        "- playback cases: `arms/C4/replay/r13_5_replay_cases.json`",
        "- red-first: `_harness/redfirst_c4.json`",
        "- per case: `arms/C4/cases/c4_NN/case.json` + F40 nine-piece: `arms/C4/f40/c4_NN/**`",
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    agg = build()
    OUT_JSON.write_text(json.dumps(agg, ensure_ascii=False, indent=1), encoding="utf-8")
    write_md(agg)
    print(json.dumps({"attempted": agg["attempted"], "valid": agg["valid"],
                      "stats": agg["stats"], "delta": agg["comparison_C0_clean"],
                      "hypothesis": agg["hypothesis_reading"], "verdict": agg["verdict"]},
                     ensure_ascii=False, indent=1))
