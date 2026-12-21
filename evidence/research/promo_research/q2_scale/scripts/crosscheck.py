# -*- coding: utf-8 -*-
"""Independent cross-check of headline numbers.

Deliberately re-implements counting with a DIFFERENT code path
(pathlib-free os.walk + str.splitlines / regex) than scan_code.py's
line reader, and compares against the captured data_*.json.

Also probes pytest config entries + MDLT recipe ids so those are reproducible.

Usage: python crosscheck.py
Writes data_crosscheck.json; prints PASS/DIFF per metric.
"""
import os
import re
import json

import rubric as R

B = R.PROJECT_ROOT
HERE = os.path.dirname(os.path.abspath(__file__))

TS_RE = re.compile(r"\.(test|spec)\.(ts|tsx|js|jsx|mjs|cjs)$", re.I)
PY_TEST_RE = re.compile(r"(^test_.*\.py$)|(.*_test\.py$)|(^conftest\.py$)", re.I)
RE_TS_CASE = re.compile(r"\b(it|test)\s*\(")
RE_PY_DEF = re.compile(r"^\s*(?:async\s+)?def\s+test_", re.M)
RE_RS_TEST = re.compile(r"#\[(tokio::)?test\b")


def load(name):
    p = os.path.join(HERE, "..", name)
    try:
        return json.load(open(p, encoding="utf-8"))
    except OSError:
        return {}


def walk_files(roots):
    for top in roots:
        base = os.path.join(B, top)
        if not os.path.isdir(base):
            continue
        for dirpath, dirs, files in os.walk(base):
            if set(os.path.normpath(dirpath).split(os.sep)) & R.PRUNE_DIRS:
                dirs[:] = []
                continue
            dirs[:] = [d for d in dirs if d not in R.PRUNE_DIRS]
            for fn in files:
                yield os.path.join(dirpath, fn)


def main():
    dc = load("data_code.json")
    dt = load("data_tests.json")
    di = load("data_infra.json")
    out = {"checks": [], "extra": {}}

    # ---- recompute (independent path) ----
    py_files = ts_files = py_lines = ts_lines = 0
    py_cases = ts_cases = 0
    test_files = 0
    for p in walk_files(R.PRODUCT_ROOTS):
        fn = os.path.basename(p)
        ext = os.path.splitext(fn)[1].lower()
        is_py = ext == ".py"
        is_ts = ext in (".ts", ".tsx")
        body = None
        if is_py or is_ts or ext == ".rs":
            try:
                body = open(p, "r", encoding="utf-8", errors="ignore").read()
            except OSError:
                body = ""
        if is_py or is_ts:
            nl = len(body.splitlines())
            if is_py:
                py_files += 1
                py_lines += nl
                py_cases += len(RE_PY_DEF.findall(body))
            else:
                ts_files += 1
                ts_lines += nl
        if ext == ".rs" and body is not None and RE_RS_TEST.search(body):
            test_files += 1
        elif TS_RE.search(fn) or PY_TEST_RE.search(fn):
            test_files += 1
        if TS_RE.search(fn):
            try:
                ts_cases += len(RE_TS_CASE.findall(open(p, encoding="utf-8", errors="ignore").read()))
            except OSError:
                pass

    def add(metric, computed, recorded, tol=0.0, unit=""):
        ok = recorded is not None and abs(computed - recorded) <= max(tol, 0)
        out["checks"].append({
            "metric": metric, "computed": computed, "recorded": recorded,
            "unit": unit, "match": bool(ok),
        })
        mark = "PASS" if ok else "DIFF"
        print(f"  [{mark}] {metric:38s} computed={computed}  recorded={recorded}  {unit}")

    # recorded product totals
    py_rec = dc.get("product", {}).get("__TOTAL__", {}).get("by_language", {}).get("Python", {})
    ts_rec = dc.get("product", {}).get("__TOTAL__", {}).get("by_language", {}).get("TypeScript", {})
    tsx_rec = dc.get("product", {}).get("__TOTAL__", {}).get("by_language", {}).get("TSX", {})
    rec_ts_files = ts_rec.get("files", 0) + tsx_rec.get("files", 0)
    rec_ts_lines = ts_rec.get("lines", 0) + tsx_rec.get("lines", 0)

    print("=" * 62)
    print("CROSS-CHECK (independent re-implementation vs recorded)")
    print("=" * 62)
    add("python files (product)", py_files, py_rec.get("files"))
    add("python lines (product)", py_lines, py_rec.get("lines"))
    add("ts+tsx files (product)", ts_files, rec_ts_files)
    add("ts+tsx lines (product)", ts_lines, rec_ts_lines)
    add("test source files", test_files, dt.get("test_source_files_total"))
    add("py def-test_ (product)", py_cases, dt.get("test_cases_static", {}).get("py_def_test"))
    add("ts it/test (product)", ts_cases, dt.get("test_cases_static", {}).get("ts_it_test"))
    mods = len([m for m in os.listdir(os.path.join(B, "modules"))
                if os.path.isdir(os.path.join(B, "modules", m)) and not m.startswith(".")])
    add("modules", mods, di.get("modules", {}).get("count"))

    # ---- pytest configs ----
    pytest_cfg = []
    for top in ("modules", "tests", ".opencode", ".eureka"):
        base = os.path.join(B, top)
        if not os.path.isdir(base):
            continue
        for dirpath, dirs, files in os.walk(base):
            if set(os.path.normpath(dirpath).split(os.sep)) & R.PRUNE_DIRS:
                dirs[:] = []
                continue
            for fn in files:
                if fn in ("pytest.ini", "tox.ini", "setup.cfg"):
                    pytest_cfg.append(R.rel(os.path.join(dirpath, fn)))
    out["extra"]["pytest_config_entries"] = len(pytest_cfg)

    # ---- MDLT recipes ----
    ry = os.path.join(B, ".opencode", "skills", "mdlt-machinery", "references", "recipes.yaml")
    recipe_ids = []
    if os.path.isfile(ry):
        for line in open(ry, encoding="utf-8", errors="ignore"):
            m = re.search(r"recipe_id\s*:\s*['\"]?([A-Za-z0-9_\-]+)", line)
            if m:
                recipe_ids.append(m.group(1))
    out["extra"]["recipe_ids_count"] = len(set(recipe_ids))
    out["extra"]["recipe_ids_sample"] = sorted(set(recipe_ids))[:20]
    out["extra"]["manifest_md_count"] = di.get("mdlt", {}).get("manifest_md")

    out["all_match"] = all(c["match"] for c in out["checks"])
    with open(os.path.join(HERE, "..", "data_crosscheck.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("-" * 62)
    print("pytest config entries:", out["extra"]["pytest_config_entries"])
    print("MDLT recipe_ids:", out["extra"]["recipe_ids_count"], " manifests:", out["extra"]["manifest_md_count"])
    print("ALL MATCH =", out["all_match"])


if __name__ == "__main__":
    main()
