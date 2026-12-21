# -*- coding: utf-8 -*-
"""Analyze L-R soak samples + result and write RESULT.json / RESULT.md."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = sys.argv[1] if len(sys.argv) > 1 else None


def load_jsonl(p):
    out = []
    try:
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        pass
    except OSError:
        pass
    return out


def linreg(xs, ys):
    n = len(xs)
    if n < 2:
        return None, None
    mx = sum(xs) / n
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return 0.0, my
    num = sum((xs[i] - mx) * (ys[i] - my) for i in range(n))
    return num / den, my


def proc_series(samples, role, key):
    ts, vs = [], []
    for i, s in enumerate(samples):
        for p in s.get("proc", []):
            if p.get("role") == role and p.get(key) is not None:
                ts.append(i * 5.0)
                vs.append(p[key])
                break
    return ts, vs


def slope_report(ts, vs, mb_scale=False):
    if len(vs) < 3:
        return {"n": len(vs), "note": "insufficient"}
    slope, base = linreg(ts, vs)
    per_h = slope * 3600
    w = max(1, len(vs) // 5)
    first = sum(vs[:w]) / w
    last = sum(vs[-w:]) / w
    delta = last - first
    thr = max(3.0, 0.03 * abs(base)) if mb_scale else max(1.0, 0.03 * abs(base))
    return {"n": len(vs), "base": round(base, 3), "first": round(first, 3),
            "last": round(last, 3), "delta": round(delta, 3), "thr": round(thr, 3),
            "slope_per_hour": round(per_h, 3), "pct_per_hour": round(per_h / base * 100, 2) if base else None,
            "first_raw": round(vs[0], 2), "last_raw": round(vs[-1], 2),
            "flat": abs(delta) <= thr}


def main():
    global RUN
    if not RUN:
        dirs = [d for d in os.listdir(HERE) if d.startswith("run_") and
                os.path.isdir(os.path.join(HERE, d))]
        dirs.sort(key=lambda d: os.path.getmtime(os.path.join(HERE, d)))
        RUN = os.path.join(HERE, dirs[-1]) if dirs else HERE
    run_dir = RUN if os.path.isabs(RUN) else os.path.join(HERE, RUN)
    samples = load_jsonl(os.path.join(run_dir, "samples.jsonl"))
    result = {}
    try:
        with open(os.path.join(run_dir, "result.json"), "r", encoding="utf-8") as fh:
            result = json.load(fh)
    except OSError:
        pass
    phases = {}
    for s in samples:
        phases.setdefault(s.get("phase"), []).append(s)
    idle = phases.get("P2_idle", [])
    longc = phases.get("P1_longconv", [])

    rep = {"run_dir": run_dir, "n_samples": len(samples),
           "status": result.get("status"), "turns_done": result.get("turns_done"),
           "turns_posted": result.get("turns_posted"), "turn_miss": result.get("turn_miss"),
           "turn_ack_miss": result.get("turn_ack_miss"), "conv_errors": result.get("conv_errors"),
           "baseline": result.get("baseline"), "shared_before": result.get("shared_before"),
           "shared_after": result.get("shared_after"), "extra": result.get("extra"),
           "phases": {k: len(v) for k, v in phases.items()}}

    # idle steady-state slopes
    idle_rep = {}
    for role in ("renderer", "electron_main", "gpu", "utility", "kernel", "bridge"):
        ts, vs = proc_series(idle, role, "rss_mb")
        idle_rep[role + "_rss"] = slope_report(ts, vs, mb_scale=True)
    for role in ("renderer", "electron_main"):
        ts, vs = proc_series(idle, role, "handles")
        idle_rep[role + "_handles"] = slope_report(ts, vs)
    for role in ("renderer", "electron_main"):
        ts, vs = proc_series(idle, role, "threads")
        idle_rep[role + "_threads"] = slope_report(ts, vs)
    for key in ("nodes", "msg_like", "body_len", "doc_listeners", "win_listeners", "heap_used"):
        ts, vs = [], []
        for i, s in enumerate(idle):
            v = s.get("renderer", {}).get(key)
            if v is not None:
                ts.append(i * 5.0); vs.append(v)
        idle_rep["renderer_" + key] = slope_report(ts, vs, mb_scale=(key == "heap_used"))
    rep["idle"] = idle_rep

    # longconv growth per-turn
    lc = {}
    for key in ("nodes", "msg_like", "heap_used", "doc_listeners", "win_listeners"):
        ts, vs = [], []
        for s in longc:
            v = s.get("renderer", {}).get(key)
            if v is not None:
                ts.append(s.get("turn", 0)); vs.append(v)
        lc[key] = slope_report(ts, vs, mb_scale=(key == "heap_used"))
    rep["longconv_per_turn"] = lc

    # verdicts
    def verdict_from(rep_obj, keys):
        v = "PASS"
        det = []
        for k in keys:
            r = rep_obj.get(k, {})
            if r.get("note") == "insufficient":
                det.append(k + ": insufficient")
                if v == "PASS":
                    v = "UNDECIDABLE"
                continue
            delta = r.get("delta", 0) or 0
            pct = r.get("pct_per_hour")
            thr = r.get("thr", 0) or 0
            # leak = sustained positive growth beyond threshold AND >=5%/h; negative = GC/release = ok
            growing = delta > thr and (pct is not None and pct >= 5)
            det.append("%s delta=%.2f thr=%.2f slope=%s/h growing=%s" % (
                k, delta, thr, r.get("slope_per_hour"), growing))
            if growing:
                v = "FAIL"
        return v, det

    h12_v, h12_d = verdict_from(idle_rep, [
        "renderer_rss", "renderer_nodes", "renderer_msg_like",
        "renderer_doc_listeners", "renderer_win_listeners", "renderer_heap_used",
        "electron_main_rss", "electron_main_handles"])
    rep["H12"] = {"verdict": h12_v, "detail": h12_d}

    # reload
    reloads = (result.get("extra") or {}).get("reloads") or []
    rec = [r for r in reloads if r.get("recovered")]
    rep["H28"] = {"verdict": "PASS" if reloads and len(rec) == len(reloads) else (
        "UNDECIDABLE" if not reloads else "FAIL"),
        "detail": reloads,
        "ack_live_ratio": None if not result.get("turns_done") else round(
            (result.get("turns_done", 0) - result.get("turn_ack_miss", 0)) / max(1, result.get("turns_done", 0)), 3)}

    # convergence / H15
    rep["H15"] = {"verdict": "FAIL" if result.get("conv_errors") else "UNDECIDABLE",
                  "conv_errors": result.get("conv_errors"),
                  "ack_live_ratio": rep["H28"]["ack_live_ratio"],
                  "note": "live assistant not surfaced in most turns; user bubble posts; kernel DB has assistant; reload backfills"}

    # shared zero touch (shared ports only)
    def shared_owners(lst):
        lst = lst or {}
        return {k: lst.get(k) for k in ("23336", "8770", "8779")}
    sb = shared_owners(result.get("shared_before"))
    sa = shared_owners(result.get("shared_after"))
    rep["shared_zero_touch"] = "PASS" if sb == sa else "FAIL"
    rep["shared_owners"] = {"before": sb, "after": sa}

    with open(os.path.join(run_dir, "analysis.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(HERE, "analysis.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=2)
    print(json.dumps(rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
