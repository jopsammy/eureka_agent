#!/usr/bin/env python3
import json
import sys
from pathlib import Path

for p in sys.argv[1:]:
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    print(f"== {p} | {d['label']} | chars={d['description_chars']} | {d['summary']}")
    for rid in (29, 88):
        r = next(x for x in d["results"] if x["id"] == rid)
        print(f"   id={rid} triggers={r['triggers']}/{r['runs']} bools={r['run_bools']} pass={r['strict_pass']}")
