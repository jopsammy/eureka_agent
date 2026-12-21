import json, os
OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
STATE = os.path.join(OUT, "_state.json")
ev = json.load(open(EVID, encoding="utf-8"))
# archive the outage-contaminated warm attempts, keep cold
ev["warm_outage_attempts"] = ev.get("warm", [])
ev["warm"] = []
ev.pop("_warm_shot_done", None)
ev["warmup"] = ev.get("warmup", [])
json.dump(ev, open(EVID, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
st = json.load(open(STATE, encoding="utf-8"))
st["warm_ok"] = 0
st["warm_attempts"] = 0
st["warm_session"] = {"created": False, "cold_first_done": False, "sid": None, "cherry": None}
json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("reset warm; archived", len(ev["warm_outage_attempts"]))
