# -*- coding: utf-8 -*-
"""Test-volume estimation with defensible tiers.

Counts static case definitions and parametrization/skip markers to build
lower / estimate / upper tiers for executable test volume.

Usage: python estimate_volume.py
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
RE_TS_EACH = re.compile(r"\b(it|test)\.each\b")
RE_TS_SKIP = re.compile(r"\b(it|test|describe)\.(skip|todo)\b")
RE_PY_DEF = re.compile(r"^\s*(?:async\s+)?def\s+test_", re.M)
RE_PY_PARAM = re.compile(r"@pytest\.mark\.parametrize")
RE_PY_SKIP = re.compile(r"@pytest\.mark\.(skip|skipif|xfail)")
RE_RS_TEST = re.compile(r"#\[(tokio::)?test\b")


def walk_product():
    for top in R.PRODUCT_ROOTS:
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
    m = {"ts_case": 0, "py_case": 0, "rs_case": 0,
         "ts_each": 0, "ts_skip": 0, "py_param": 0, "py_skip": 0,
         "test_files": 0}
    for p in walk_product():
        fn = os.path.basename(p)
        is_ts = bool(TS_RE.search(fn))
        is_py_test = bool(PY_TEST_RE.search(fn))
        ext = os.path.splitext(fn)[1].lower()
        body = None
        if is_ts or is_py_test or ext == ".rs":
            try:
                body = open(p, "r", encoding="utf-8", errors="ignore").read()
            except OSError:
                body = ""
        if is_ts:
            m["test_files"] += 1
            m["ts_case"] += len(RE_TS_CASE.findall(body))
            m["ts_each"] += len(RE_TS_EACH.findall(body))
            m["ts_skip"] += len(RE_TS_SKIP.findall(body))
        if is_py_test:
            m["test_files"] += 1
            m["py_case"] += len(RE_PY_DEF.findall(body))
            m["py_param"] += len(RE_PY_PARAM.findall(body))
            m["py_skip"] += len(RE_PY_SKIP.findall(body))
        if ext == ".rs" and body is not None and RE_RS_TEST.search(body):
            m["test_files"] += 1
            m["rs_case"] += len(RE_RS_TEST.findall(body))

    static_defs = m["ts_case"] + m["py_case"] + m["rs_case"]
    param_markers = m["py_param"] + m["ts_each"]
    skip_markers = m["py_skip"] + m["ts_skip"]

    # Tiers (documented rationale):
    #  lower  = static defs minus skip markers (each def ~1 exec; ignores parametrize expansion)
    #  est    = static defs + 2 extra cases per parametrize marker (avg ~3 cases/marker)
    #  upper  = static defs + 4 extra cases per parametrize marker (avg ~5 cases/marker)
    lower = max(static_defs - skip_markers, 0)
    est = static_defs + 2 * param_markers
    upper = static_defs + 4 * param_markers

    out = {
        "generated_at": "2026-12-05",
        "raw_markers": m,
        "static_case_defs": static_defs,
        "parametrize_markers": param_markers,
        "skip_markers": skip_markers,
        "tiers": {
            "lower": lower,
            "estimate": est,
            "upper": upper,
            "rationale": ("lower = static - skips; estimate = static + 2*param_markers "
                          "(~3 combos/marker); upper = static + 4*param_markers (~5 combos/marker). "
                          "Live/MDLT runs are counted separately (evidence dirs), not here."),
        },
    }
    with open(os.path.join(HERE, "..", "data_volume.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    print("static case defs     :", static_defs,
          f"(ts={m['ts_case']} py={m['py_case']} rs={m['rs_case']})")
    print("test source files    :", m["test_files"])
    print("parametrize markers  :", param_markers, f"(py_param={m['py_param']} ts_each={m['ts_each']})")
    print("skip/xfail markers   :", skip_markers)
    print("TOTAL test volume tiers (executable cases):")
    print(f"  lower   ~ {lower}")
    print(f"  estimate~ {est}")
    print(f"  upper   ~ {upper}")


if __name__ == "__main__":
    main()
