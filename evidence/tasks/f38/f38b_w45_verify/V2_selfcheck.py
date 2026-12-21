# -*- coding: utf-8 -*-
"""V2 instrument self-check: synthetic control with hand-computed expected values.

Proves the coverage function discriminates (returns both covered / uncovered) and
matches an independent hand calculation, so a reported number is not a dead check.
"""
import importlib.util, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("v2", os.path.join(HERE, "V2_compute.py"))
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)   # __name__ != '__main__' so main() does NOT run

# synthetic: 1 session, two windows
windows = {"S": {2: [1, 2, 3], 3: [4, 5]}}
disasters = [("S", 2, 1), ("S", 2, 2), ("S", 2, 3), ("S", 3, 4), ("S", 3, 5)]
n = len(disasters)

def cov(kind, d, mode):
    cps = v2.make_placement(windows, kind)
    return v2.covered_count(disasters, cps, d, mode)

# hand-computed expectations (see derivation in V2_BLIND.md)
expected = {
    ("window", "S0", 1): 0.4,     # only (3,4),(3,5) coverable via prev window w2
    ("window", "FIRST", 1): 0.8,  # first-window same-window covers (2,2),(2,3); +w3 two
    ("window", "S0", 0): 0.0,     # no earlier-window use at d=0, S0 at last step -> none
    ("window", "FIRST", 0): 0.6,  # (2,2),(2,3) before (2,1); (3,5) after same-win (3,4)
    ("event", "S0", 1): 0.2,      # only (3,4) via (2,3) seq-gap 1
}
res = {}
ok = True
for (mode, kind, d), exp in expected.items():
    got = cov(kind, d, mode) / n
    match = abs(got - exp) < 1e-9
    ok = ok and match
    res["%s|%s|d%d" % (mode, kind, d)] = {"got": got, "expected": exp, "ok": match}

# discrimination: FIRST must differ from S0 (proves not a dead/constant check)
discriminates = cov("FIRST", 1, "window") != cov("S0", 1, "window")

print(json.dumps({"n": n, "cases": res, "all_match": ok,
                  "discriminates": discriminates}, ensure_ascii=False, indent=2))
print("SELFCHECK", "PASS" if (ok and discriminates) else "FAIL")
