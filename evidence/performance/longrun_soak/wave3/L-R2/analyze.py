# -*- coding: utf-8 -*-
"""L-R2 analysis: load run_* dirs, compute steady-state slopes + H15 ratios + totals.

Slopes are per-minute linear regressions over warm samples (drops first 2 samples).
Renderer RSS = sum of proc rows with role renderer; main RSS = role electron_main.
"""
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))


def load_jsonl(p):
    rows = []
    if not os.path.isfile(p):
        return rows
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            pass
    return rows


def slope_per_min(pts):
    pts = [(x, y) for x, y in pts if isinstance(x, (int, float)) and isinstance(y, (int, float))]
    n = len(pts)
    if n < 3:
        return None
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    num = sum((p[0] - mx) * (p[1] - my) for p in pts)
    den = sum((p[0] - mx) ** 2 for p in pts)
    if den == 0:
        return None
    return round((num / den) * 60.0, 4)


def sum_role(proc, roles):
    vals = [p.get("rss_mb") for p in proc
            if p.get("role") in roles and isinstance(p.get("rss_mb"), (int, float))]
    return round(sum(vals), 2) if vals else None


def analyze_run(run_dir):
    samples = load_jsonl(os.path.join(run_dir, "samples.jsonl"))
    result = {}
    rp = os.path.join(run_dir, "result.json")
    if os.path.isfile(rp):
        try:
            result = json.load(open(rp, encoding="utf-8"))
        except Exception:
            result = {}
    warm = samples[2:] if len(samples) > 4 else samples
    keys = ("nodes", "msg_like", "doc_listeners", "win_listeners", "heap_used",
            "cluster", "monaco", "xterm", "renderer_rss", "main_rss",
            "utility_rss", "gpu_rss", "kernel_rss", "avail")
    series = {k: [] for k in keys}
    t0 = None
    for s in warm:
        try:
            ts = datetime.fromisoformat(s["ts"]).timestamp()
        except Exception:
            continue
        if t0 is None:
            t0 = ts
        x = ts - t0
        r = s.get("renderer") or {}
        proc = s.get("proc") or []
        series["nodes"].append((x, r.get("nodes")))
        series["msg_like"].append((x, r.get("msg_like")))
        series["doc_listeners"].append((x, r.get("doc_listeners")))
        series["win_listeners"].append((x, r.get("win_listeners")))
        series["heap_used"].append((x, r.get("heap_used")))
        series["cluster"].append((x, r.get("cluster")))
        series["monaco"].append((x, r.get("monaco")))
        series["xterm"].append((x, r.get("xterm")))
        series["renderer_rss"].append((x, sum_role(proc, ("renderer",))))
        series["main_rss"].append((x, sum_role(proc, ("electron_main",))))
        series["utility_rss"].append((x, sum_role(proc, ("utility",))))
        series["gpu_rss"].append((x, sum_role(proc, ("gpu",))))
        series["kernel_rss"].append((x, sum_role(proc, ("kernel",))))
        series["avail"].append((x, s.get("avail_mb")))
    slopes = {k: slope_per_min(v) for k, v in series.items()}
    firsts = {k: (v[0][1] if v else None) for k, v in series.items()}
    lasts = {k: (v[-1][1] if v else None) for k, v in series.items()}
    return {
        "run_dir": os.path.basename(run_dir),
        "phase": result.get("phase"),
        "status": result.get("status"),
        "n_samples": len(samples),
        "turns_done": result.get("turns_done"),
        "turns_posted": result.get("turns_posted"),
        "turn_ack_miss": result.get("turn_ack_miss"),
        "conv_errors": result.get("conv_errors"),
        "acked_live_ratio": result.get("acked_live_ratio"),
        "db_truth": (result.get("extra") or {}).get("db_truth"),
        "elapsed_s": result.get("elapsed_s"),
        "avail_start_mb": result.get("avail_start_mb"),
        "avail_end_mb": result.get("avail_end_mb"),
        "slopes_per_min": slopes,
        "first": firsts,
        "last": lasts,
    }


def main(argv):
    dirs = argv or [os.path.join(HERE, d) for d in sorted(os.listdir(HERE))
                    if d.startswith("run_") and os.path.isdir(os.path.join(HERE, d))]
    out = []
    totals = {"turns": 0, "posted": 0, "ack_miss": 0, "conv": 0,
              "db_assistant_nonce": 0, "db_user_nonce": 0}
    for d in dirs:
        a = analyze_run(d)
        out.append(a)
        totals["turns"] += a.get("turns_done") or 0
        totals["posted"] += a.get("turns_posted") or 0
        totals["ack_miss"] += a.get("turn_ack_miss") or 0
        totals["conv"] += a.get("conv_errors") or 0
        dt = a.get("db_truth") or {}
        totals["db_assistant_nonce"] += dt.get("assistant_nonce") or 0
        totals["db_user_nonce"] += dt.get("user_nonce") or 0
    totals["acked_live_ratio"] = round((totals["posted"] - totals["ack_miss"]) / totals["posted"], 4) if totals["posted"] else None
    payload = {"runs": out, "totals": totals}
    with open(os.path.join(HERE, "analysis.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
