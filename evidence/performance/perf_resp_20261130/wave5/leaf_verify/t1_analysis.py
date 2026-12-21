"""Leaf independent recompute (read-only, mode=ro) of root cause:
Did the 200-char near-empty gate delay 'thinking first appearance' to the answer phase?

Mechanism under test: ThinkingBlock hides a reasoning block while
`content.trim().length < 200`. So a reasoning part first renders when its
CUMULATIVE reasoning text reaches 200 chars. We reconstruct, per session,
the wall-clock when cumulative reasoning first crosses 200 vs when the
answer text starts (part.text.started).

Read-only. Prints numeric timeline + per-event tables for >=2 sessions.
"""
import sqlite3, os, json, glob, sys

MODULES = os.path.join("D:\\", "eureka_agent", "modules")
cands = []
for name in os.listdir(MODULES):
    if "EurekaProkaryon" in name:
        cands += glob.glob(os.path.join(MODULES, name, "data", "truth_eureka*.db"))
p = cands[0]
uri = "file:%s?mode=ro" % p.replace("\\", "/")
c = sqlite3.connect(uri, uri=True)
c.row_factory = sqlite3.Row

N = 40
rows = list(c.execute(
    "SELECT aggregate_id sid, MAX(appended_at_ms) mx, COUNT(*) n FROM event GROUP BY aggregate_id ORDER BY mx DESC LIMIT ?", (N,)))

def jload(s):
    if isinstance(s, (bytes, bytearray)):
        s = s.decode('utf-8', 'replace')
    try:
        return json.loads(s)
    except Exception:
        return None

def analyze(sid):
    evs = list(c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY appended_at_ms, seq", (sid,)))
    if not evs:
        return None
    created = None
    for e in evs:
        if e["type"] == "session.created":
            d = jload(e["data"]) or {}
            created = d.get("created_at_ms") or e["appended_at_ms"]
            break
    if created is None:
        created = evs[0]["appended_at_ms"]
    # group reasoning deltas by part_id
    parts = {}  # part_id -> {started, deltas:[(t,cum,chunk)], text_started}
    text_starts = []
    first_reasoning_delta_t = None
    for e in evs:
        d = jload(e["data"]) or {}
        t = e["appended_at_ms"]
        typ = e["type"]
        if typ == "part.reasoning.started":
            pid = d.get("part_id")
            parts.setdefault(pid, {"started": t, "deltas": [], "ended_len": None})
        elif typ == "part.reasoning.delta":
            pid = d.get("part_id")
            pp = parts.setdefault(pid, {"started": t, "deltas": [], "ended_len": None})
            txt = d.get("text") or ""
            cum = (pp["deltas"][-1][1] if pp["deltas"] else 0) + len(txt)
            pp["deltas"].append((t, cum, len(txt)))
            if first_reasoning_delta_t is None:
                first_reasoning_delta_t = t
            if pp.get("started") is None:
                pp["started"] = t
        elif typ == "part.reasoning.ended":
            pid = d.get("part_id")
            pp = parts.setdefault(pid, {"started": t, "deltas": [], "ended_len": None})
            pp["ended_len"] = len(d.get("text") or "")
        elif typ == "part.text.started":
            text_starts.append((t, d.get("part_id")))
    # build result across all reasoning parts (concatenate in time order)
    # For renderer: each part is a separate block; each appears when its own cum>=200.
    part_report = []
    for pid, pp in parts.items():
        if not pp["deltas"]:
            continue
        cross200_t = None
        at12 = None
        for (t, cum, _cl) in pp["deltas"]:
            rel = t - created
            if at12 is None and rel >= 1200:
                at12 = cum
            if cross200_t is None and cum >= 200:
                cross200_t = t
        final = pp["ended_len"] if pp["ended_len"] is not None else pp["deltas"][-1][1]
        part_report.append({
            "pid": pid,
            "started_rel": (pp["started"] - created),
            "first_delta_rel": (pp["deltas"][0][0] - created),
            "cross200_rel": (cross200_t - created) if cross200_t is not None else None,
            "cum_at_1200": at12,
            "final_len": final,
            "deltas": [(t - created, cum) for (t, cum, _cl) in pp["deltas"]],
        })
    first_text_start_rel = (min([ts for ts, _ in text_starts]) - created) if text_starts else None
    return {
        "sid": sid,
        "first_reasoning_delta_rel": (first_reasoning_delta_t - created) if first_reasoning_delta_t else None,
        "first_text_start_rel": first_text_start_rel,
        "parts": part_report,
    }

results = []
for r in rows:
    a = analyze(r["sid"])
    if a and a["parts"] and a["first_text_start_rel"] is not None:
        results.append(a)

print("=== analyzed sessions with reasoning+text: %d ===" % len(results))
print("%-28s %-9s %-9s %-11s %-11s %-8s" % ("sid", "r1st(ms)", "txt1st(ms)", "cross200(ms)", "cum@1200", "final"))
for a in results:
    # aggregate: earliest cross200 across parts, and part with most content
    c200 = [pp["cross200_rel"] for pp in a["parts"] if pp["cross200_rel"] is not None]
    c200min = min(c200) if c200 else None
    biggest = max(a["parts"], key=lambda x: x["final_len"])
    print("%-28s %-9s %-9s %-11s %-11s %-8s" % (
        a["sid"], a["first_reasoning_delta_rel"], a["first_text_start_rel"],
        c200min, biggest["cum_at_1200"], biggest["final_len"]))

# distribution: how many parts cross 200 before text starts, after, never
never = 0
cross_before_text = 0
cross_after_text = 0
cum1200_lt200 = 0
total_parts = 0
for a in results:
    ts = a["first_text_start_rel"]
    for pp in a["parts"]:
        total_parts += 1
        if pp["cross200_rel"] is None:
            never += 1
        elif pp["cross200_rel"] < ts:
            cross_before_text += 1
        else:
            cross_after_text += 1
        if pp["cum_at_1200"] is not None and pp["cum_at_1200"] < 200:
            cum1200_lt200 += 1
print("\n=== distribution over %d reasoning parts ===" % total_parts)
print("cross200 before text-start:", cross_before_text)
print("cross200 after/at text-start:", cross_after_text)
print("never cross 200:", never)
print("cumulative < 200 at t=1200ms:", cum1200_lt200)

# detailed per-event tables for the 2 sessions where crossing is latest relative to text (most damning)
def score(a):
    c200 = [pp["cross200_rel"] for pp in a["parts"] if pp["cross200_rel"] is not None]
    return (min(c200) if c200 else 99999)
sel = sorted(results, key=lambda a: -score(a))[:2]
json_out = {"sessions": results, "selected_for_tables": [a["sid"] for a in sel]}
print("\n=== SELECTED for detailed tables (latest cross200): %s ===" % json_out["selected_for_tables"])
for a in sel:
    print("\n---- session %s (created=t0) ----" % a["sid"])
    print("  first reasoning delta: %sms ; first text.started: %sms" % (a["first_reasoning_delta_rel"], a["first_text_start_rel"]))
    for pp in a["parts"]:
        print("  part %s started=%sms cross200=%sms final_len=%s cum@1200=%s" % (
            pp["pid"], pp["started_rel"], pp["cross200_rel"], pp["final_len"], pp["cum_at_1200"]))
        # print deltas sampled (every delta until cross200+2 then sparse)
        shown = 0
        for (rel, cum) in pp["deltas"]:
            mark = ""
            if pp["cross200_rel"] is not None and rel == pp["cross200_rel"]:
                mark = "  <== CROSS 200"
            if len(pp["deltas"]) <= 40 or shown < 12 or mark:
                print("     t=%5sms cum=%4d%s" % (rel, cum, mark))
                shown += 1
        if len(pp["deltas"]) > 40:
            print("     ... (%d deltas total)" % len(pp["deltas"]))

with open(os.path.join(os.path.dirname(__file__), "t1_analysis.json"), "w", encoding="utf-8") as f:
    json.dump(json_out, f, ensure_ascii=False, indent=2)
print("\nwrote t1_analysis.json")
