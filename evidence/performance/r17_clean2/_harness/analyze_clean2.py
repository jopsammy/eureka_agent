# -*- coding: utf-8 -*-
"""Aggregate R17-CLEAN2 clean samples: D_total decomposition + invariants.

Reads the append-only samples jsonl + per-case timing_decomp.json; groups by arm (c2/c0) and by
stack generation (post-restart "clean" vs pre-restart "dirty"). Writes ANALYSIS.json.
Read-only over evidence; writes only under test_reports/r17_clean2/**.
"""
import hashlib
import json
import os
from statistics import mean

ROOT = r"D:\eureka_agent"
MEASURE = os.path.join(ROOT, "test_reports", "r17_clean2", "measure")
JSONL = os.path.join(MEASURE, "samples_clean2.jsonl")


def _finite(x):
    return isinstance(x, (int, float)) and x == x


def _pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 1)


def _stats(vals):
    xs = [round(float(v), 1) for v in vals if _finite(v)]
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "min": min(xs), "p50": _pct(xs, 0.5), "p95": _pct(xs, 0.95),
            "max": max(xs), "mean": round(mean(xs), 1)}


def _decomp(case_id):
    p = os.path.join(MEASURE, "cases", case_id, "timing_decomp.json")
    try:
        with open(p, "r", encoding="utf-8") as fh:
            j = json.load(fh)
    except (OSError, ValueError):
        return {}
    m = j.get("metrics") or {}
    f = (j.get("capture") or {}).get("f02m") or {}
    root = (j.get("target_ids") or [None])[0]
    t_main = j.get("t_main")
    t_ui = j.get("t_ui")
    inner = j.get("inner") or {}
    ids = inner.get("ids_at_stop") or []
    h = hashlib.sha1()
    for i in sorted(str(x) for x in ids):
        h.update(i.encode("utf-8", "replace")); h.update(b"\x00")
    render_start = (f.get("render_start") or {}).get(root) if root else None
    paint = (f.get("paint") or {}).get(root) if root else None
    return {
        "A_main": m.get("A_main"), "B_render": m.get("B_render"), "D_total": m.get("D_total"),
        "D_commit": j.get("D_commit"), "D_DOM": (j.get("D_DOM") or {}).get("D_DOM"),
        "t_ui_root": j.get("t_ui_root"), "t_ui_first_nonroot": j.get("t_ui_first_nonroot"),
        "notify_gap": (round(render_start - t_main, 1) if _finite(render_start) and _finite(t_main) else None),
        "render_ms": (round(t_ui - render_start, 1) if _finite(t_ui) and _finite(render_start) else None),
        "post_paint": (round(paint - t_ui, 1) if _finite(paint) and _finite(t_ui) else None),
        "terminal_count": (j.get("target_terminal") or {}).get("count"),
        "selfcheck_ok": (inner.get("selfcheck") or {}).get("ok"),
        "dom_flip_root": (inner.get("dom_flip") or {}).get("root"),
        "ids_n": len(ids), "ids_unique": len(set(ids)),
        "commit_seq": (j.get("commit_mark") or {}).get("commit_seq"),
        "identity_ok": (m.get("identity") or {}).get("ok"),
        "layout_hash": h.hexdigest()[:12] if ids else None,
        "gate": j.get("gate"), "inner_verdict": j.get("inner_verdict"),
    }


def main():
    rows = []
    if os.path.isfile(JSONL):
        with open(JSONL, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass
    # stack generation: post-restart clean prefixes = cl2e..cl2h (+cl2i degraded); pre = pilot/cl2a..cl2d
    CLEAN_PREFIX = ("cl2e-", "cl2f-", "cl2g-", "cl2h-", "cl2i-")
    DIRTY_PREFIX = ("pilot-", "cl2a-", "cl2b-", "cl2c-", "cl2d-")

    def gen(cid):
        if cid.startswith(CLEAN_PREFIX):
            return "clean"
        if cid.startswith(DIRTY_PREFIX):
            return "dirty"
        return "other"

    for r in rows:
        cid = r.get("case_id") or ""
        r["gen"] = gen(cid)
        r.update(_decomp(cid))

    def subset(g, tok=None, valid_only=True):
        out = [r for r in rows if r["gen"] == g]
        if tok:
            out = [r for r in out if r["token"] == tok]
        if valid_only:
            out = [r for r in out if r.get("valid")]
        return out

    def arm_block(g, tok):
        s = subset(g, tok)
        return {
            "attempted": len([r for r in rows if r["gen"] == g and r["token"] == tok]),
            "valid": len(s),
            "valid_strict": len([r for r in s if r.get("valid_strict")]),
            "D_total": _stats([r.get("D_total") for r in s]),
            "A_main": _stats([r.get("A_main") for r in s]),
            "B_render": _stats([r.get("B_render") for r in s]),
            "D_commit": _stats([r.get("D_commit") for r in s]),
            "D_DOM": _stats([r.get("D_DOM") for r in s]),
            "notify_gap": _stats([r.get("notify_gap") for r in s]),
            "render_ms": _stats([r.get("render_ms") for r in s]),
            "post_paint": _stats([r.get("post_paint") for r in s]),
        }

    clean_all = subset("clean")
    inv = {
        "n_valid": len(clean_all),
        "terminal_count_eq_1": sum(1 for r in clean_all if r.get("terminal_count") == 1),
        "selfcheck_ok": sum(1 for r in clean_all if r.get("selfcheck_ok") is True),
        "dom_flip_root_true": sum(1 for r in clean_all if r.get("dom_flip_root") is True),
        "ids_unique": sum(1 for r in clean_all if r.get("ids_n") == r.get("ids_unique")),
        "commit_seq_present": sum(1 for r in clean_all if r.get("commit_seq") is not None),
        "identity_ok": sum(1 for r in clean_all if r.get("identity_ok") is True),
        "layout_hashes": sorted(set(r.get("layout_hash") for r in clean_all if r.get("layout_hash"))),
        "invalid_reasons": {},
    }
    for r in rows:
        if r["gen"] == "clean" and not r.get("valid"):
            key = (r.get("inner_reason") or r.get("reason") or "unknown")
            key = str(key).split(":")[0]
            inv["invalid_reasons"][key] = inv["invalid_reasons"].get(key, 0) + 1

    out = {
        "schema": "r17.clean2.analysis.v1",
        "generations": {"clean": list(CLEAN_PREFIX), "dirty": list(DIRTY_PREFIX)},
        "clean": {"c2": arm_block("clean", "c2"), "c0": arm_block("clean", "c0"),
                  "all": arm_block("clean", None)},
        "dirty_reference": {"c2": arm_block("dirty", "c2"), "c0": arm_block("dirty", "c0"),
                            "all": arm_block("dirty", None)},
        "invariants_clean": inv,
        "samples": [{k: r.get(k) for k in
                     ("case_id", "gen", "token", "valid", "valid_strict", "D_total", "A_main",
                      "B_render", "D_commit", "D_DOM", "notify_gap", "render_ms", "post_paint",
                      "t_ui_root", "t_ui_first_nonroot", "gate", "terminal_count", "selfcheck_ok",
                      "dom_flip_root", "ids_n", "ids_unique", "commit_seq", "identity_ok",
                      "layout_hash", "inner_verdict", "inner_reason")}
                    for r in rows],
    }
    path = os.path.join(ROOT, "test_reports", "r17_clean2", "ANALYSIS.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({
        "clean_c2_Dtotal": out["clean"]["c2"]["D_total"],
        "clean_c0_Dtotal": out["clean"]["c0"]["D_total"],
        "clean_c2_Brender": out["clean"]["c2"]["B_render"],
        "clean_c0_Brender": out["clean"]["c0"]["B_render"],
        "invariants": {k: v for k, v in inv.items() if k != "layout_hashes"},
        "out": path}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
