# -*- coding: utf-8 -*-
import json, io, os, re

EV = r"D:\eureka_agent\test_reports\eureka_skill_recall_20261104"
maps = {
    "A1": ["kongming-spec-forge", "S0-requirement-closure-structuring",
           "S1-generating-multiple-schemes", "S1-merging-schemes",
           "S2-generating-stable-mocks"],
    "A2": ["S3-topology-based-module-splitting", "S5-multi-evidence-closure",
           "S7-adapting-contract-changes", "S7-scanning-technical-debt",
           "eureka-migration"],
    "B1": ["M1-popper-sword", "M2-popper-sword-coding", "M3-popper-sword-agent"],
    "B2": ["M4-tenstoneheartslaws", "X1-anchor-purification", "X2-acp-skill-creator"],
}


def summ(path):
    if not os.path.exists(path):
        return None
    o = json.load(io.open(path, encoding="utf-8"))
    s = o.get("summary", {})
    return (s.get("trigger_pass"), s.get("trigger_total"), s.get("not_pass"),
            s.get("not_total"), s.get("failed"), o.get("aborted"), o.get("outstanding_runs"))


print("leaf skill | baseline T/N | final T/N | failed | changed")
for leaf, skills in maps.items():
    for s in skills:
        d = os.path.join(EV, leaf, s)
        b = summ(os.path.join(d, "baseline_results.json"))
        f = summ(os.path.join(d, "final_results.json"))
        bp = json.load(io.open(os.path.join(d, "baseline_fingerprint.json"), encoding="utf-8"))
        fp = json.load(io.open(os.path.join(d, "final_fingerprint.json"), encoding="utf-8"))
        changed = "YES" if bp["desc_sha256"] != fp["desc_sha256"] else "no"
        print("%-3s %-42s | T %s/%s N %s/%s | T %s/%s N %s/%s | %s | %s" % (
            leaf, s, b[0], b[1], b[2], b[3], f[0], f[1], f[2], f[3], f[4] if f else "?", changed))

# G0 alias case check
g0 = json.load(io.open(os.path.join(EV, "g0", "final_results.json"), encoding="utf-8"))
print("\nG0 cases with alias:")
for r in g0["results"]:
    if any(a in r["id"].lower() for a in ("t01", "t02", "t03")) or r["category"].lower().startswith("alias"):
        print("  ", r["id"], r["expected"], "hits", r["hits"], "pass", r["pass"], [x.get("trigger") for x in r["runs"]])
# also print any case whose id starts with t01/t02/t03
print("  (scan all case ids for t01/t02/t03)")
for r in g0["results"]:
    if r["id"] in ("t01", "t02", "t03", "T01", "T02", "T03"):
        print("  ", r["id"], r["expected"], "hits", r["hits"], "pass", r["pass"])
print("G0 summary:", g0["summary"]["trigger_pass"], g0["summary"]["trigger_total"],
      g0["summary"]["not_pass"], g0["summary"]["not_total"], "failed", g0["summary"]["failed"])
