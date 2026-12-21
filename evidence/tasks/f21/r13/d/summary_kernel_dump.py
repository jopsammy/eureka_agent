# -*- coding: utf-8 -*-
"""Concise stdout summary of kernel_dump.json (utf-8 safe)."""
import json, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
data = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "kernel_dump.json", encoding="utf-8"))
for label, d in data.items():
    print(f"== {label}: {len(d['messages'])} messages")
    for m in d["messages"]:
        types = []
        for p in m["parts"]:
            t = p["type"]
            if t == "tool":
                types.append(f"tool:{p['tool']}({p.get('status')})")
            elif t == "text":
                types.append(f"text(len={p['text_len']})")
            else:
                types.append(t)
        print(f"  {m['id']} [{m['role']}] {' | '.join(types)}")
