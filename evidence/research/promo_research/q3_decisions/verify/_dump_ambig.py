# -*- coding: utf-8 -*-
import json, os, io
BASE = r"D:\eureka_agent"
Q3 = os.path.join(BASE, "test_reports", "promo_research", "q3_decisions")
d = json.load(open(os.path.join(Q3, "decisions_final.json"), encoding="utf-8"))
by = {e["id"]: e for e in d["entries"]}
ids = ["Q3-007", "Q3-014", "Q3-017", "Q3-018", "Q3-028", "Q3-037",
       "Q3-067", "Q3-076", "Q3-100", "Q3-103", "DEC-202612-010", "DEC-202612-013"]
out = {}
for i in ids:
    e = by[i]
    out[i] = {"tier": e["tier"], "date": e["date"], "summary": e["summary"],
              "rationale": e.get("rationale"), "source": e["source_main"],
              "merged_from": e.get("merged_from")}
io.open(os.path.join(Q3, "verify", "_ambiguous.json"), "w", encoding="utf-8").write(
    json.dumps(out, ensure_ascii=False, indent=1))
print("ok", len(out))

