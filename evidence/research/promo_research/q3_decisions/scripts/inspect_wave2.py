# -*- coding: utf-8 -*-
"""检查 Wave2 各分片 JSON 的 schema、条数、字段、样例，写 UTF-8 报告。"""
import json, io, os, glob

BASE = r"D:\eureka_agent\test_reports\promo_research\q3_decisions\wave2"
OUT = r"D:\eureka_agent\test_reports\promo_research\q3_decisions\out"
files = sorted(glob.glob(BASE + r"\**\decisions_*.json", recursive=True))

lines = []
for fp in files:
    rel = os.path.relpath(fp, BASE)
    try:
        d = json.load(io.open(fp, encoding="utf-8"))
    except Exception as e:
        lines.append(f"### {rel}: READ ERR {e}\n"); continue
    lines.append(f"### {rel}")
    if isinstance(d, dict):
        lines.append(f"top-level type=dict keys={list(d.keys())}")
        # find the list of entries
        entries = None
        for k in ("decisions", "entries", "items", "events"):
            if k in d and isinstance(d[k], list):
                entries = d[k]; lines.append(f"entries key='{k}' n={len(d[k])}"); break
        if entries is None:
            # maybe dict of lists
            for k,v in d.items():
                if isinstance(v, list): lines.append(f"  list key={k} n={len(v)}")
            entries = []
        if entries:
            e = entries[0]
            lines.append(f"entry keys={list(e.keys())}")
            lines.append("sample=" + json.dumps(e, ensure_ascii=False)[:900])
        # any 'already_in_registry' fields
        if "already_in_registry" in d:
            lines.append(f"already_in_registry n={len(d['already_in_registry'])}")
        if "new_count" in d or "total" in d:
            lines.append(f"meta: " + json.dumps({k:d[k] for k in d if k in ('total','new_count','new','notes','count')}, ensure_ascii=False)[:300])
    elif isinstance(d, list):
        lines.append(f"top-level list n={len(d)}")
        if d:
            lines.append(f"entry keys={list(d[0].keys())}")
            lines.append("sample=" + json.dumps(d[0], ensure_ascii=False)[:900])
    lines.append("")

io.open(os.path.join(OUT, "wave2_schema.txt"), "w", encoding="utf-8").write("\n".join(lines))
print("wrote wave2_schema.txt; files:", len(files))
