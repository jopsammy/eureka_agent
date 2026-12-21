# -*- coding: utf-8 -*-
import json, os, collections, io

BASE = r"D:\eureka_agent"
Q3 = os.path.join(BASE, "test_reports", "promo_research", "q3_decisions")
VER = os.path.join(Q3, "verify")
d = json.load(open(os.path.join(Q3, "decisions_final.json"), encoding="utf-8"))
ents = d["entries"]

empty_quote = [e["id"] for e in ents if not (e["source_main"].get("quote") or "").strip()]
res = {}
res["empty_quote_count"] = len(empty_quote)
res["empty_quote_ids"] = empty_quote

strline = [e for e in ents if isinstance(e["source_main"]["line"], str)]
res["strline_count"] = len(strline)
res["strline_samples"] = [
    {"id": e["id"], "line": e["source_main"]["line"], "path": e["source_main"]["path"],
     "quote": (e["source_main"].get("quote") or "")[:50]} for e in strline[:25]
]
res["strline_forms"] = dict(collections.Counter(
    "num" if str(e["source_main"]["line"]).strip().lstrip("-").isdigit() else "other"
    for e in strline))

none_line = [e for e in ents if e["source_main"]["line"] is None]
res["none_line_count"] = len(none_line)
res["none_line_ids"] = [e["id"] for e in none_line]

# quote-empty tier distribution
res["empty_quote_tier"] = dict(collections.Counter(
    e["tier"] for e in ents if not (e["source_main"].get("quote") or "").strip()))

# basename_md entries sample
base_md = [e for e in ents if ("/" not in e["source_main"]["path"].replace("\\", "/")
                              and e["source_main"]["path"].lower().endswith(".md")
                              and e["source_main"]["path"] not in ("current-note.md", "ANCHORSHISTORY.md"))]
res["basename_md_count"] = len(base_md)
res["basename_md_samples"] = [
    {"id": e["id"], "path": e["source_main"]["path"], "line": e["source_main"]["line"]}
    for e in base_md[:10]]

io.open(os.path.join(VER, "_inspect2_out.json"), "w", encoding="utf-8").write(
    json.dumps(res, ensure_ascii=False, indent=1))
print("done", res["empty_quote_count"], res["strline_count"], res["none_line_count"], res["basename_md_count"])
