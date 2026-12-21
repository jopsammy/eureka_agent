"""Leaf independent recompute v2 (read-only, mode=ro).
Corrects cum-at-1200 = cumulative at LAST reasoning delta with rel<=1200.
Produces distribution + 2 representative per-event tables proving the 200-char gate.
"""
import sqlite3, os, json, glob, statistics

MODULES = os.path.join("D:\\", "eureka_agent", "modules")
cands = []
for name in os.listdir(MODULES):
    if "EurekaProkaryon" in name:
        cands += glob.glob(os.path.join(MODULES, name, "data", "truth_eureka*.db"))
p = cands[0]
c = sqlite3.connect("file:%s?mode=ro" % p.replace("\\", "/"), uri=True)
c.row_factory = sqlite3.Row

def jload(s):
    if isinstance(s, (bytes, bytearray)):
        s = s.decode('utf-8', 'replace')
    try:
        return json.loads(s)
    except Exception:
        return None

N = 60
rows = list(c.execute(
    "SELECT aggregate_id sid, MAX(appended_at_ms) mx FROM event GROUP BY aggregate_id ORDER BY mx DESC LIMIT ?", (N,)))

def analyze(sid):
    evs = list(c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY appended_at_ms, seq", (sid,)))
    if not evs:
        return None
    created = None
    for e in evs:
        if e["type"] == "session.created":
            created = (jload(e["data"]) or {}).get("created_at_ms") or e["appended_at_ms"]
            break
    if created is None:
        created = evs[0]["appended_at_ms"]
    parts = {}
    text_starts = []
    for e in evs:
        d = jload(e["data"]) or {}
        t = e["appended_at_ms"]; typ = e["type"]
        if typ == "part.reasoning.started":
            pid = d.get("part_id")
            parts.setdefault(pid, {"started": t, "deltas": [], "ended_len": None})
        elif typ == "part.reasoning.delta":
            pid = d.get("part_id")
            pp = parts.setdefault(pid, {"started": t, "deltas": [], "ended_len": None})
            txt = d.get("text") or ""
            cum = (pp["deltas"][-1][1] if pp["deltas"] else 0) + len(txt)
            pp["deltas"].append((t, cum))
        elif typ == "part.reasoning.ended":
            pid = d.get("part_id")
            pp = parts.setdefault(pid, {"started": t, "deltas": [], "ended_len": None})
            pp["ended_len"] = len(d.get("text") or "")
        elif typ == "part.text.started":
            text_starts.append((t, d.get("part_id")))
    preps = []
    for pid, pp in parts.items():
        if not pp["deltas"]:
            continue
        cross = next((t for (t, cum) in pp["deltas"] if cum >= 200), None)
        last_before_1200 = [cum for (t, cum) in pp["deltas"] if (t - created) <= 1200]
        cum1200 = last_before_1200[-1] if last_before_1200 else 0
        final = pp["ended_len"] if pp["ended_len"] is not None else pp["deltas"][-1][1]
        preps.append({
            "pid": pid,
            "started_rel": pp["started"] - created,
            "first_delta_rel": pp["deltas"][0][0] - created,
            "cross200_rel": (cross - created) if cross else None,
            "cum_at_1200": cum1200,
            "final_len": final,
            "deltas_rel": [(t - created, cum) for (t, cum) in pp["deltas"]],
        })
    txt = (min([t for t, _ in text_starts]) - created) if text_starts else None
    return {"sid": sid, "txt1st_rel": txt, "parts": preps}

res = [a for a in (analyze(r["sid"]) for r in rows) if a and a["parts"] and a["txt1st_rel"] is not None]

# ---- distribution over parts ----
allparts = [(a, pp) for a in res for pp in a["parts"]]
cross_times = [pp["cross200_rel"] for a, pp in allparts if pp["cross200_rel"] is not None]
never = [pp for a, pp in allparts if pp["cross200_rel"] is None]
lt1200 = [pp for a, pp in allparts if pp["cum_at_1200"] < 200 and pp["cross200_rel"] is None or (pp["cross200_rel"] is not None and pp["cum_at_1200"] < 200)]
bands = {"<1200": 0, "1200-2500": 0, "2500-3000": 0, "3000-4000": 0, ">4000": 0}
for t in cross_times:
    if t < 1200: bands["<1200"] += 1
    elif t < 2500: bands["1200-2500"] += 1
    elif t < 3000: bands["2500-3000"] += 1
    elif t < 4000: bands["3000-4000"] += 1
    else: bands[">4000"] += 1
crossed_after_text = sum(1 for a, pp in allparts if pp["cross200_rel"] is not None and pp["cross200_rel"] >= a["txt1st_rel"])
crossed_before_text = sum(1 for a, pp in allparts if pp["cross200_rel"] is not None and pp["cross200_rel"] < a["txt1st_rel"])
cum1200_lt200 = sum(1 for a, pp in allparts if pp["cum_at_1200"] < 200)
print("=== sessions analyzed: %d, reasoning parts: %d ===" % (len(res), len(allparts)))
print("cross200 bands:", bands)
print("cross200 median (crossing parts): %.0f ms  (n=%d)" % (statistics.median(cross_times), len(cross_times)))
print("cross200 >= text1st (thinking appears at/after answer):", crossed_after_text)
print("cross200 <  text1st (thinking appears before answer):", crossed_before_text)
print("never cross 200 (reasoning block NEVER renders under old gate):", len(never))
print("cum reasoning < 200 at t=1200ms:", cum1200_lt200, "/", len(allparts))

# ---- select 2 representative sessions: single dominant part, cross200 in [2300,3200], cum1200<200 ----
def dominant(a):
    return max(a["parts"], key=lambda x: x["final_len"])
cand = [a for a in res if dominant(a)["cross200_rel"] is not None
        and 2300 <= dominant(a)["cross200_rel"] <= 3200
        and dominant(a)["cum_at_1200"] < 200]
cand.sort(key=lambda a: dominant(a)["cross200_rel"])
sel = cand[:2] if len(cand) >= 2 else (cand + sorted(res, key=lambda a: (dominant(a)["cross200_rel"] or 99999))[:2])[:2]

out = {"sessions": res, "stats": {
    "n_parts": len(allparts), "bands": bands,
    "cross200_median_ms": statistics.median(cross_times), "n_crossing": len(cross_times),
    "crossed_after_text": crossed_after_text, "crossed_before_text": crossed_before_text,
    "never_cross": len(never), "cum1200_lt200": cum1200_lt200},
    "selected": [a["sid"] for a in sel]}

print("\n=== REPRESENTATIVE EVENT TABLES (old gate: block renders only when cum>=200) ===")
for a in sel:
    dp = dominant(a)
    print("\n---- session %s ----" % a["sid"])
    print("  reasoning.started=%sms  text.started(txt)=%sms  cross200=%sms  final_reasoning_len=%s  cum@1200=%s" % (
        dp["started_rel"], a["txt1st_rel"], dp["cross200_rel"], dp["final_len"], dp["cum_at_1200"]))
    print("  %-10s %-18s %-6s %s" % ("t(ms)", "event", "cum", "old-gate render?"))
    for (rel, cum) in dp["deltas_rel"]:
        ev = "REASONING_DELTA"
        render = "HIDDEN" if cum < 200 else "RENDER"
        mark = ""
        if rel == dp["cross200_rel"]:
            mark = "  <<< 200 crossed -> block first appears"
        print("  %-10s %-18s %-6d %s%s" % (rel, ev, cum, render, mark))
    # text start marker
    print("  %-10s %-18s %-6s %s" % (a["txt1st_rel"], "TEXT_STARTED", "-", "answer begins"))

with open(os.path.join(os.path.dirname(__file__), "t1_analysis_v2.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("\nwrote t1_analysis_v2.json")
