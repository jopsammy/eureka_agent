# -*- coding: utf-8 -*-
"""Test-suite scale: test source files, test-case counts, projects, evidence dirs.

Rubric:
  TEST SOURCES  = files in PRODUCT_ROOTS matching language-specific test patterns.
  TEST CASES    = static occurrence counts (TS it()/test(), PY def test_, RS #[test]).
                  A static proxy for executable case count (parameterized/each expands at runtime).
  EVIDENCE DIRS = report directories under test_reports (bounded; artifact dumps pruned).

Usage: python scan_tests.py [--json out.json]
"""
import os
import re
import json
import glob
import argparse
from collections import defaultdict

import rubric as R

B = R.PROJECT_ROOT

TS_TEST_RE = re.compile(r"\.(test|spec)\.(ts|tsx|js|jsx|mjs|cjs)$", re.I)
PY_TEST_RE = re.compile(r"(^test_.*\.py$)|(.*_test\.py$)|(^conftest\.py$)", re.I)

# Case-count regexes
RE_TS_CASE = re.compile(r"\b(it|test)\s*\(")
RE_TS_EACH = re.compile(r"\b(it|test)\.(each|skip|only|todo|skipIf|runIf)\b")
RE_TS_DESC = re.compile(r"\b(describe|suite)\s*\(")
RE_PY_DEF = re.compile(r"^\s*(async\s+)?def\s+test_", re.M)
RE_RS_TEST = re.compile(r"#\[(tokio::)?test\b")


def is_ts_test(fn):
    return bool(TS_TEST_RE.search(fn))


def is_py_test(fn):
    return bool(PY_TEST_RE.search(fn))


def is_rs_test(path):
    return path.lower().endswith(".rs")


def walk_product():
    for root in R.PRODUCT_ROOTS:
        base = os.path.join(B, root)
        if not os.path.isdir(base):
            continue
        for dirpath, files in R.walk(base):
            for fn in files:
                yield os.path.join(dirpath, fn)


def collect():
    test_files = []          # dicts
    per_module = defaultdict(int)
    lang_test_files = defaultdict(int)
    cases = {"ts_it_test": 0, "ts_each": 0, "ts_describe": 0, "py_def_test": 0, "rs_test": 0}
    case_by_module = defaultdict(int)

    for path in walk_product():
        fn = os.path.basename(path)
        rel = R.rel(path)
        top = rel.split("/")[0]
        m = None
        if rel.startswith("modules/"):
            m = rel.split("/")[1]
        is_test = is_ts_test(fn) or is_py_test(fn)
        # Rust: detect by content later only for .rs under a tests dir or with #[test]
        is_rs = False
        if is_rs_test(path):
            # only count as test source if it contains #[test]
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                    body = fh.read()
            except OSError:
                body = ""
            if RE_RS_TEST.search(body):
                is_rs = True
                cnt = len(RE_RS_TEST.findall(body))
                cases["rs_test"] += cnt
                case_by_module[m or top] += cnt
                is_test = True
        if not is_test:
            continue
        test_files.append({"path": rel, "top": top, "module": m})
        per_module[m or top] += 1
        ext = os.path.splitext(fn)[1].lower()
        lang_test_files[ext] += 1
        if not is_rs:
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                    body = fh.read()
            except OSError:
                body = ""
            c_it = len(RE_TS_CASE.findall(body))
            c_each = len(RE_TS_EACH.findall(body))
            c_desc = len(RE_TS_DESC.findall(body))
            c_py = len(RE_PY_DEF.findall(body))
            cases["ts_it_test"] += c_it
            cases["ts_each"] += c_each
            cases["ts_describe"] += c_desc
            cases["py_def_test"] += c_py
            case_by_module[m or top] += c_it + c_py

    return test_files, per_module, lang_test_files, cases, case_by_module


def vitest_projects():
    """Find vitest config files and project-name entries (bounded)."""
    configs = []
    for root in R.PRODUCT_ROOTS + [".opencode"]:
        base = os.path.join(B, root)
        if not os.path.isdir(base):
            continue
        for dirpath, files in R.walk(base):
            for fn in files:
                if fn.startswith("vitest") and fn.endswith((".ts", ".js", ".mjs", ".config.ts", ".config.js")):
                    configs.append(R.rel(os.path.join(dirpath, fn)))
    # also the presentation base config (excluded from product, but defines renderer projects)
    for pat in ("cherry-studio-v1.9/vitest.config.*", "cherry-studio-v1.9/**/vitest.config.*"):
        configs += [R.rel(p) for p in glob.glob(os.path.join(B, pat), recursive=True)]
    configs = sorted(set(configs))
    projects = set()
    for c in configs:
        p = os.path.join(B, *c.split("/"))
        try:
            body = open(p, "r", encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for name in ("renderer-browser", "renderer", "main", "web", "node", "browser", "jsdom"):
            if re.search(r"name\s*:\s*['\"]" + re.escape(name) + r"['\"]", body):
                projects.add(name)
    return configs, sorted(projects)


def evidence_dirs():
    """Bounded proxy: dirs under test_reports directly holding a .md report,
    pruning artifact dumps (instances/userdata/frames/node_modules)."""
    base = os.path.join(B, "test_reports")
    if not os.path.isdir(base):
        return {"report_dirs": 0, "top_level_dirs": 0}
    prune_substrings = ("userdata", "frames", "screenshots", "node_modules")
    prune_names = {"instances", "logs", "data", ".git"}
    report_dirs = 0
    top = 0
    for entry in os.listdir(base):
        if os.path.isdir(os.path.join(base, entry)):
            top += 1
    for dirpath, dirs, files in os.walk(base):
        low = dirpath.lower()
        dirs[:] = [d for d in dirs
                   if d not in prune_names and not any(s in d.lower() for s in prune_substrings)]
        if any(s in os.path.basename(dirpath).lower() for s in prune_substrings):
            continue
        if any(f.lower().endswith(".md") for f in files):
            report_dirs += 1
    return {"report_dirs": report_dirs, "top_level_dirs": top}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(os.path.dirname(__file__), "..", "data_tests.json"))
    args = ap.parse_args()

    test_files, per_module, lang_test_files, cases, case_by_module = collect()
    cfg, projects = vitest_projects()
    ev = evidence_dirs()

    res = {
        "generated_at": "2026-12-05",
        "test_source_files_total": len(test_files),
        "test_source_by_lang": dict(lang_test_files),
        "test_source_by_module": dict(sorted(per_module.items(), key=lambda x: -x[1])),
        "test_cases_static": cases,
        "test_cases_static_total": cases["ts_it_test"] + cases["py_def_test"] + cases["rs_test"],
        "test_cases_by_module": dict(sorted(case_by_module.items(), key=lambda x: -x[1])),
        "vitest_configs": cfg,
        "vitest_projects_detected": projects,
        "evidence": ev,
    }
    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)

    print("=" * 62)
    print("TEST SUITE SCALE")
    print("=" * 62)
    print(f"  test source files total : {len(test_files)}")
    print(f"    by ext                : {dict(lang_test_files)}")
    print(f"  static test cases       : {cases}")
    print(f"  static case total       : {res['test_cases_static_total']}")
    print(f"  vitest configs          : {cfg}")
    print(f"  vitest projects detected: {projects}")
    print(f"  evidence report dirs    : {ev}")
    print("  test source files per module:")
    for m, n in sorted(per_module.items(), key=lambda x: -x[1]):
        print(f"    {m:36s} test_files={n:4d} static_cases={case_by_module.get(m,0):5d}")
    print("JSON ->", args.json)


if __name__ == "__main__":
    main()
