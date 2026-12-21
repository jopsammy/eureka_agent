# -*- coding: utf-8 -*-
"""Accurate re-parse of A-08 logs (pytest/vitest counts) -> a08_static_summary.json."""
from __future__ import annotations

import json
import os
import re

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f24", "b4")
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def strip(s: str) -> str:
    return ANSI.sub("", s)


def parse_pytest(t: str) -> dict:
    d = {}
    m = re.search(r"collected (\d+) item", t)
    if m:
        d["collected"] = int(m.group(1))
    lines = [l for l in t.splitlines() if re.search(r"=+ .*(passed|failed|error).* in .* =+", l)]
    if lines:
        line = lines[-1]
        for key in ("passed", "failed", "skipped", "error", "errors"):
            m = re.search(rf"(\d+) {key}\b", line)
            if m:
                d[key] = int(m.group(1))
    return d


def parse_vitest(t: str) -> dict:
    d = {}
    m = re.search(r"Test Files\s+(?:(\d+) failed\s*\|\s*)?(\d+) passed(?:\s*\|\s*(\d+) skipped)?\s*\((\d+)\)", t)
    if m:
        d["files_failed"] = int(m.group(1) or 0)
        d["files_passed"] = int(m.group(2))
        d["files_total"] = int(m.group(4))
    m = re.search(r"(?m)^\s*Tests\s+(?:(\d+) failed\s*\|\s*)?(\d+) passed(?:\s*\|\s*(\d+) skipped)?\s*\((\d+)\)", t)
    if m:
        d["tests_failed"] = int(m.group(1) or 0)
        d["tests_passed"] = int(m.group(2))
        d["tests_skipped"] = int(m.group(3) or 0)
        d["tests_total"] = int(m.group(4))
    return d


def main():
    res = json.load(open(os.path.join(OUT, "a08_static_results.json"), encoding="utf-8"))
    parsed = []
    for r in res["results"]:
        log = os.path.join(ROOT, r["log"])
        text = strip(open(log, encoding="utf-8").read())
        body = text.split("### ---- output ----", 1)[-1]
        if r["layer"] in ("L0", "L1", "L2") and ("pytest" in text or "collected" in body):
            counts = parse_pytest(body)
            kind = "pytest"
        else:
            counts = parse_vitest(body)
            kind = "vitest"
        parsed.append(dict(id=r["id"], layer=r["layer"], label=r["label"], kind=kind,
                           rc=r["rc"], runner_status=r["status"], elapsed_s=r["elapsed_s"],
                           counts=counts, log=r["log"]))
    rer = json.load(open(os.path.join(OUT, "a08_rerun_results.json"), encoding="utf-8")) if os.path.exists(os.path.join(OUT, "a08_rerun_results.json")) else []
    rer_parsed = []
    for r in rer:
        log = os.path.join(ROOT, r["log"])
        body = strip(open(log, encoding="utf-8").read()).split("### ---- output ----", 1)[-1]
        rer_parsed.append(dict(id=r["id"], rc=r["rc"], status=r["status"], elapsed_s=r["elapsed_s"],
                               counts=parse_vitest(body), log=r["log"]))
    out = dict(schema="f24.b4.a08_static_summary/1", results=parsed, reruns=rer_parsed)
    path = os.path.join(OUT, "a08_static_summary.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for r in parsed:
        print(f"{r['id']:<10} rc={str(r['rc']):<12} {r['counts']}")
    print("--- reruns ---")
    for r in rer_parsed:
        print(f"{r['id']:<20} rc={str(r['rc']):<12} {r['counts']}")


if __name__ == "__main__":
    main()
