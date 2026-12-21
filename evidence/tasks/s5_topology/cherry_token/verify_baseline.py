#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S5 cherry token baseline verifier (read-only).

Usage:
    python verify_baseline.py [--strict-intersections]

Checks:
  1. The four token files still match the hashes captured in hashes_before.json.
  2. Alias targets exist (and report hash drift, informational).
  3. Alias keys are present the expected number of times in the three configs.
  4. AgentNavbar keeps exactly one mount per eureka feature.

Exit codes:
  0 = token baseline intact (intersection drift is informational unless --strict-intersections)
  1 = token baseline violated (token file changed / alias key missing / mount duplicated)
  2 = environment error (missing json / missing file)
"""
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))  # D:/eureka_agent
CHERRY = os.path.join(BASE, "cherry-studio-v1.9")
DATA = os.path.join(HERE, "hashes_before.json")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    strict = "--strict-intersections" in sys.argv
    if not os.path.exists(DATA):
        print("ENV: hashes_before.json not found")
        return 2
    with io.open(DATA, encoding="utf-8") as f:
        data = json.load(f)

    failures = []
    print("== token files ==")
    for item in data["token_files"]:
        path = os.path.join(CHERRY, item["path"])
        if not os.path.exists(path):
            failures.append("MISSING " + item["path"])
            print("MISSING", item["path"])
            continue
        actual = sha256(path)
        ok = actual == item["sha256"].upper()
        print(("OK  " if ok else "DRIFT"), item["id"], item["path"], actual[:16])
        if not ok:
            failures.append("DRIFT " + item["path"])

    print("== alias targets ==")
    for item in data["alias_targets"]:
        path = item["path"]
        if not os.path.exists(path):
            failures.append("MISSING TARGET " + path)
            print("MISSING", path)
            continue
        actual = sha256(path)
        drift = actual != item["sha256"].upper()
        print(("drift" if drift else "OK   "), item["alias"], actual[:16])

    print("== intersection snapshot (informational) ==")
    for item in data.get("intersection_snapshot", []):
        path = os.path.join(CHERRY, item["path"])
        if not os.path.exists(path):
            print("MISSING", item["path"])
            if strict:
                failures.append("MISSING INTERSECTION " + item["path"])
            continue
        actual = sha256(path)
        drift = actual != item["sha256"].upper()
        tag = "moving" if item.get("moving") else ("drift" if drift else "OK   ")
        print(tag, item.get("owner", "?"), item["path"], actual[:16])
        if drift and strict and not item.get("moving"):
            failures.append("INTERSECTION DRIFT " + item["path"])

    print("== alias key inventory ==")
    for cfg, expected in data["alias_key_inventory"].items():
        path = os.path.join(CHERRY, cfg)
        if not os.path.exists(path):
            failures.append("MISSING CONFIG " + cfg)
            continue
        with io.open(path, encoding="utf-8") as f:
            text = f.read()
        for key, count in expected.items():
            got = len(re.findall(r"[\"']" + re.escape(key) + r"[\"']", text))
            ok = got == count
            print(("OK  " if ok else "BAD "), cfg, key, "expected", count, "got", got)
            if not ok:
                failures.append("ALIAS KEY COUNT " + cfg + " " + key)

    print("== AgentNavbar mounts ==")
    navbar = os.path.join(CHERRY, "src/renderer/src/pages/agents/AgentNavbar.tsx")
    if not os.path.exists(navbar):
        failures.append("MISSING AgentNavbar.tsx")
    else:
        with io.open(navbar, encoding="utf-8") as f:
            text = f.read()
        for name, count in data["agent_navbar_mounts"].items():
            got = len(re.findall(r"<" + re.escape(name) + r"\b", text))
            ok = got == count
            print(("OK  " if ok else "BAD "), name, "expected", count, "got", got)
            if not ok:
                failures.append("MOUNT COUNT " + name)

    print()
    if failures:
        print("RESULT: FAIL (%d)" % len(failures))
        for f in failures:
            print(" -", f)
        return 1
    print("RESULT: PASS (token baseline intact)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
