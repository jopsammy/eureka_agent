import json, os
OUT = os.path.dirname(os.path.abspath(__file__))
ev = json.load(open(os.path.join(OUT, "evidence.json"), encoding="utf-8"))
cur = ev.get("warm", [])
if cur:
    ev.setdefault("warm_partial_runs", []).append(cur)
ev["warm"] = []
ev.pop("_warm_shot_done", None)
json.dump(ev, open(os.path.join(OUT, "evidence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
st = json.load(open(os.path.join(OUT, "_state.json"), encoding="utf-8"))
st["warm_ok"] = 0
st["warm_attempts"] = 0
st["seen_tails"] = []
st["warm_session"] = {"created": False, "cold_first_done": False, "sid": None, "cherry": None}
json.dump(st, open(os.path.join(OUT, "_state.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("reset; archived run with", len(cur), "entries")
