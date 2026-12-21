import json, glob, os, collections

ROOT = r"D:\eureka_agent\test_reports\f38"
files = sorted(glob.glob(os.path.join(ROOT, "*", "*", "step_trace.jsonl")))
print("total step_trace files:", len(files))
rows_out = []
for f in files:
    try:
        rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    except Exception as e:
        print("ERR", f, e); continue
    if not rows: continue
    by = collections.defaultdict(list)
    for r in rows:
        by[r["session_id"]].append(r)
    nte = sum(1 for r in rows if r.get("decision_event") == "tool_event")
    rules = sorted({r.get("decision_rule") for r in rows})
    arms = sorted({r.get("arm_id") for r in rows})
    run = os.path.basename(os.path.dirname(os.path.dirname(f)))
    case = os.path.basename(os.path.dirname(f))
    # dense heuristic: rule has per_k and no random sampling and propensity null -> k=1 emits all
    dense = ("per_k" in rules and all(r.get("propensity") is None for r in rows))
    rows_out.append((run, case, len(rows), len(by), nte, arms, rules, dense))

print(f"{'run':48} {'case':8} {'recs':>5} {'sess':>4} {'te':>4} {'arms':14} {'dense':>5} rules")
for r in rows_out:
    print(f"{r[0][:48]:48} {r[1]:8} {r[2]:5} {r[3]:4} {r[4]:4} {str(r[5]):14} {str(r[7]):>5} {r[6]}")

# aggregate dense per_k (S2 k=1) traces by run
print("\n=== dense per_k runs ===")
agg = collections.Counter()
for r in rows_out:
    if r[7]:
        agg[r[0]] += r[4]
for k,v in sorted(agg.items()):
    print(k, "tool_events=", v)
