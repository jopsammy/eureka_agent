#!/usr/bin/env python3
import json
import sys
from collections import defaultdict
from pathlib import Path


def summarize(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data["results"]
    print(f"\n=== {path} | {data.get('label')} | chars={data.get('description_chars')} | {data['summary']}")
    by = defaultdict(lambda: {"n": 0, "pass": 0, "trig": 0, "runs": 0, "side": set()})
    for r in rows:
        k = r["category"]
        by[k]["n"] += 1
        by[k]["pass"] += 1 if r["strict_pass"] else 0
        by[k]["trig"] += r["triggers"]
        by[k]["runs"] += r["runs"]
        by[k]["side"].add(r["should_trigger"])
    for k, v in by.items():
        side = "TRIG" if True in v["side"] else "NOT "
        print(f"  [{side}] {k}: {v['pass']}/{v['n']} cases pass | {v['trig']}/{v['runs']} raw triggers")
    fails = [r for r in rows if not r["strict_pass"]]
    if fails:
        print("  FAILS:")
        for r in fails:
            print(f"    id={r['id']} {r['triggers']}/{r['runs']} expected={r['should_trigger']} ({r['category']}) :: {r['query']}")
    return data


if __name__ == "__main__":
    for p in sys.argv[1:]:
        summarize(p)
