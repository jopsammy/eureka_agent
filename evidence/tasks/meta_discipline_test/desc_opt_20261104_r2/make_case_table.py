#!/usr/bin/env python3
"""Build markdown tables (per-case + per-round) from the result JSONs."""
import json
from pathlib import Path

WS = Path(__file__).parent
ROUNDS = [
    ("baseline", "results_round0_baseline.json"),
    ("r1", "results_round1_candidate1.json"),
    ("r2", "results_round2_candidate2.json"),
    ("r3", "results_round3_candidate3.json"),
    ("r3b", "results_round3b_confirm.json"),
    ("r4", "results_round4_candidate4.json"),
    ("r4b", "results_round4b_confirm.json"),
    ("lead", "results_lead_confirm.json"),
]

data = {label: json.loads((WS / fn).read_text(encoding="utf-8")) for label, fn in ROUNDS}
base = data["baseline"]["results"]

lines = []
lines.append("| id | side | category | lang | " + " | ".join(l for l, _ in ROUNDS) + " |")
lines.append("|---|---|---|---|" + "|".join(["---"] * len(ROUNDS)) + "|")
for row in base:
    cells = []
    for label, _ in ROUNDS:
        rr = next(x for x in data[label]["results"] if x["id"] == row["id"])
        mark = "PASS" if rr["strict_pass"] else "FAIL"
        cells.append(f"{rr['triggers']}/{rr['runs']} {mark}")
    lines.append(
        f"| {row['id']} | {'T' if row['should_trigger'] else 'N'} | {row['category']} | {row['lang']} | "
        + " | ".join(cells) + " |"
    )
(WS / "case_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

# per-round summary
s = ["| round | chars | passed | recall | false-trigger | errors | elapsed_s |",
     "|---|---|---|---|---|---|---|"]
for label, _ in ROUNDS:
    d = data[label]
    su = d["summary"]
    s.append(f"| {label} | {d['description_chars']} | {su['passed']}/100 | "
             f"{su['recall_should_trigger']*100:.0f}% | {su['false_trigger_rate_should_not']*100:.0f}% | "
             f"{su['errors']} | {d['elapsed_s']} |")
(WS / "round_summary.md").write_text("\n".join(s) + "\n", encoding="utf-8")
print("wrote case_table.md + round_summary.md")
