#!/usr/bin/env python3
"""Per-category table: baseline vs final (round3) vs confirm."""
import json
from collections import OrderedDict
from pathlib import Path

WS = Path(__file__).parent
base = json.loads((WS / "results_round0_baseline.json").read_text(encoding="utf-8"))["results"]
r3 = json.loads((WS / "results_round3_candidate3.json").read_text(encoding="utf-8"))["results"]
r3b = json.loads((WS / "results_round3b_confirm.json").read_text(encoding="utf-8"))["results"]
r1 = json.loads((WS / "results_round1_candidate1.json").read_text(encoding="utf-8"))["results"]
r2 = json.loads((WS / "results_round2_candidate2.json").read_text(encoding="utf-8"))["results"]
r4 = json.loads((WS / "results_round4_candidate4.json").read_text(encoding="utf-8"))["results"]
r4b = json.loads((WS / "results_round4b_confirm.json").read_text(encoding="utf-8"))["results"]


def agg(rows):
    d = OrderedDict()
    for r in rows:
        k = (r["should_trigger"], r["category"])
        v = d.setdefault(k, {"n": 0, "pass": 0, "trig": 0, "runs": 0})
        v["n"] += 1
        v["pass"] += 1 if r["strict_pass"] else 0
        v["trig"] += r["triggers"]
        v["runs"] += r["runs"]
    return d


A = [("基线", base), ("r1", r1), ("r2", r2), ("r3", r3), ("r3b", r3b), ("r4 最终", r4), ("r4b 复跑", r4b)]
aggs = [(name, agg(rows)) for name, rows in A]
keys = list(aggs[0][1].keys())
out = ["| 侧 | 类别 | 例数 | 基线 | r1 | r2 | r3 | r3b | r4 最终 | r4b 复跑 |", "|---|---|---|---|---|---|---|---|---|---|"]
for k in keys:
    should, cat = k
    n = aggs[0][1][k]["n"]
    cells = []
    for name, a in aggs:
        v = a[k]
        cells.append(f"{v['trig']}/{v['runs']}")
    out.append(f"| {'trigger' if should else 'should-not'} | {cat} | {n} | " + " | ".join(cells) + " |")
(WS / "category_table.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
