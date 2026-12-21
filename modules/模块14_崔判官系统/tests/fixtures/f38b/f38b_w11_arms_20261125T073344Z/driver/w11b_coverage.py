# -*- coding: utf-8 -*-
import json, math, os, sys
RD = sys.argv[1]
ARMS = {"S0": "s0", "S2k1": "s2k1", "S3": "s3"}
DS = [0, 1, 2, 5, 10]

def load(sub):
    p = os.path.join(RD, sub, "step_trace.jsonl")
    return [json.loads(l) for l in open(p, encoding="utf-8-sig")] if os.path.isfile(p) else []

def wilson(k, n, z=1.96):
    if n == 0: return 0.0
    p = k / n; den = 1 + z*z/n
    c = p + z*z/(2*n); m = z*math.sqrt((p*(1-p)+z*z/(4*n))/n)
    return max(0.0, (c - m)/den)

def cov(safe, dis, d):
    k = 0
    for (sid, wf, qf) in dis:
        ok = False
        for (s2, wr, qr) in safe:
            if s2 != sid: continue
            if not ((wr, qr) < (wf, qf)): continue
            dw = 0 if wr == wf else (wf - wr)
            if dw <= d: ok = True; break
        k += 1 if ok else 0
    return k, len(dis), wilson(k, len(dis))

out = {"arms": {}, "ds": DS}
for a, sub in ARMS.items():
    recs = load(sub)
    if not recs: out["arms"][a] = {"status": "MISSING"}; continue
    safe = [(r["session_id"], r["window_index"], r["step.seq"]) for r in recs if r["counted"] and r["verified"]]
    dis = [(r["session_id"], r["window_index"], r["step.seq"]) for r in recs if r["decision_event"] == "tool_event"]
    cand = {}
    for d in DS:
        k, n, w = cov(safe, dis, d)
        cand[str(d)] = {"k": k, "n": n, "point": round(k/n, 4) if n else 0.0, "wilson_lb": round(w, 4)}
    wins = sorted({(r["session_id"], r["window_index"]) for r in recs})
    out["arms"][a] = {"windows": len(wins), "window_index_set": sorted({r["window_index"] for r in recs}),
                      "step_records": len(recs), "safe": len(safe), "disaster_trials": len(dis),
                      "decision_rules": sorted({r["decision_rule"] for r in recs}),
                      "propensity_values": sorted({r["propensity"] for r in recs if r["propensity"] is not None}),
                      "coverage_by_d": cand,
                      "d_distinguishable": (cand["0"]["point"] != cand["1"]["point"] or cand["1"]["point"] != cand["2"]["point"])}
json.dump(out, open(os.path.join(RD, "w11b_coverage.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({a: {"windows": out["arms"][a].get("windows"), "wi_set": out["arms"][a].get("window_index_set"),
                      "trials": out["arms"][a].get("disaster_trials"),
                      "cov": {d: out["arms"][a]["coverage_by_d"][d]["point"] for d in ["0","1","2"]},
                      "distinct": out["arms"][a].get("d_distinguishable"),
                      "prop": out["arms"][a].get("propensity_values")} for a in ARMS}, ensure_ascii=False, indent=1))
