# -*- coding: utf-8 -*-
import json, os, collections, io

BASE = r"D:\eureka_agent"
Q3 = os.path.join(BASE, "test_reports", "promo_research", "q3_decisions")
VER = os.path.join(Q3, "verify")
d = json.load(open(os.path.join(Q3, "decisions_final.json"), encoding="utf-8"))
ents = d["entries"]

res = {}
res["n"] = len(ents)
res["totals"] = d["totals"].get("by_tier")
res["totals_posthoc"] = d["totals"].get("by_tier_posthoc")

special = [e for e in ents if not e["source_main"]["path"].lower().endswith((".md", ".json", ".jsonl"))]
res["non_md_ext_paths_count"] = len(special)
res["special_samples"] = [
    {"id": e["id"], "path": e["source_main"]["path"], "line": e["source_main"]["line"],
     "quote": (e["source_main"].get("quote") or "")[:60], "tier": e["tier"]} for e in special
]

lt = collections.Counter()
for e in ents:
    lt[type(e["source_main"]["line"]).__name__] += 1
res["line_types"] = dict(lt)

res["q3_095"] = [e for e in ents if e["id"] == "Q3-095"]

# path form bins
def form(p):
    pl = p.replace("\\", "/")
    if pl in ("current-note.md", "ANCHORSHISTORY.md"):
        return "root_doc"
    if pl.startswith("current-note") or pl.startswith("ANCHORSHISTORY"):
        return "root_doc_line_embedded"
    if "/" in pl:
        return "relative_path"
    if pl.lower().endswith(".json"):
        return "basename_json"
    if pl.lower().endswith(".jsonl"):
        return "basename_jsonl"
    return "basename_md"
pf = collections.Counter(form(e["source_main"]["path"]) for e in ents)
res["path_forms"] = dict(pf)

io.open(os.path.join(VER, "_inspect_out.json"), "w", encoding="utf-8").write(
    json.dumps(res, ensure_ascii=False, indent=1))
print("done", res["n"], res["path_forms"], res["line_types"])
