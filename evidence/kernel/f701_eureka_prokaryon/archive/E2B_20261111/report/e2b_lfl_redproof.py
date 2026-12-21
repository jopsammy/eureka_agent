#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2b like-for-like red-first proof (E2B-REPORT).

Four mutations must each turn `e2b_selfcheck.py` RED (exit 1) before the same
checks are allowed to certify GREEN:

  R1: change one LFL treatment cps          -> must fail
  R2: change a baseline turns_failed 0 -> 312 -> must fail
  R3: change blocking_shard_down 0 -> 200   -> must fail
  R4: change Tier A W2 N=100 A0 cps 9.067 -> 40 -> must fail

The original e2b_stats.json is never modified; mutations happen on a temp copy
selected through E2B_STATS_PATH.  Exit 0 = all RED proofs held and the
restored original is GREEN with an unchanged sha256.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STATS = os.path.join(os.path.dirname(HERE), "stats", "e2b_stats.json")
CHECK = os.path.join(HERE, "e2b_selfcheck.py")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_check(stats_path):
    env = dict(os.environ)
    env["E2B_STATS_PATH"] = stats_path
    fd, log = tempfile.mkstemp(prefix="e2b_redproof_log_", suffix=".txt")
    os.close(fd)
    try:
        with open(log, "w", encoding="utf-8") as fh:
            p = subprocess.run([sys.executable, CHECK], env=env,
                               stdout=fh, stderr=subprocess.STDOUT,
                               timeout=120)
        with open(log, "r", encoding="utf-8", errors="replace") as fh:
            out = fh.read()
    finally:
        if os.path.exists(log):
            os.remove(log)
    fails = [ln for ln in out.splitlines() if ln.startswith("FAIL ")]
    return p.returncode, fails, out


def mutate(fn, label):
    with open(STATS, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    fn(data)
    fd, tmp = tempfile.mkstemp(prefix="e2b_stats_redproof_", suffix=".json")
    os.close(fd)
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    try:
        code, fails, out = run_check(tmp)
        print("MUTATION %s -> selfcheck exit=%d, fails=%d" % (label, code, len(fails)))
        for ln in fails[:4]:
            print("   ", ln)
        return code, fails
    finally:
        os.remove(tmp)


def main():
    orig = sha256(STATS)
    ok = True

    def r1(d):
        cell = d["metrics"]["N_SCALE_LFL"]["workloads"]["W1"]["cells"][0]
        cell["treatment"]["cps"] = cell["treatment"]["cps"] * 1.1

    code, fails = mutate(r1, "R1 cps +10%")
    red1 = code == 1 and any("treatment cps" in f for f in fails)
    print("RED-PROOF R1:", "RED (as required)" if red1 else "NOT RED -> proof failed")
    ok = ok and red1

    def r2(d):
        cells = d["metrics"]["N_SCALE_LFL"]["workloads"]
        for wl in ("W1", "W2"):
            for c in cells[wl]["cells"]:
                if c["baseline"]["turns_failed"] == 0:
                    c["baseline"]["turns_failed"] = 312
                    return
        raise RuntimeError("no baseline turns_failed==0 cell found")

    code, fails = mutate(r2, "R2 baseline turns_failed 0->312")
    red2 = code == 1 and any("turns_failed traced" in f for f in fails)
    print("RED-PROOF R2:", "RED (as required)" if red2 else "NOT RED -> proof failed")
    ok = ok and red2

    def r3(d):
        cap = d["metrics"]["CAPACITY_FIX_LFL"]
        cap["shard_fix"]["blocking_shard_down"] = 200

    code, fails = mutate(r3, "R3 blocking_shard_down 0->200")
    red3 = code == 1 and any("blocking shard-down" in f for f in fails)
    print("RED-PROOF R3:", "RED (as required)" if red3 else "NOT RED -> proof failed")
    ok = ok and red3

    def r4(d):
        for c in d["metrics"]["CAPACITY_FIX_LFL"]["tier_a"]["cells"]:
            if c["workload"] == "W2" and c["n"] == 100 and c["arm"] == "fixed":
                c["cps"] = 40.0
                return
        raise RuntimeError("Tier A W2 N=100 fixed cell not found")

    code, fails = mutate(r4, "R4 Tier A W2 N=100 A0 cps 9.067->40")
    red4 = code == 1 and any("TIER_A W2 N=100 fixed cps" in f for f in fails)
    print("RED-PROOF R4:", "RED (as required)" if red4 else "NOT RED -> proof failed")
    ok = ok and red4

    code, fails, _ = run_check(STATS)
    restored = code == 0 and sha256(STATS) == orig
    print("RESTORE: selfcheck exit=%d; sha256 unchanged=%s" % (code, sha256(STATS) == orig))
    ok = ok and restored

    print("RED-PROOF RESULT:", "4/4 RED + restored GREEN" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
