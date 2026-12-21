#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, re
ROOT = r"D:\eureka_agent"
EXCL = {"node_modules","dist","out","build","target",".next",".git","__pycache__",".pytest_cache","venv",".venv","site-packages","coverage"}

def loc(p):
    try:
        return len(open(p, encoding="utf-8", errors="ignore").read().splitlines())
    except Exception:
        return 0

# 1) interface_stub tree
base = os.path.join(ROOT, "public", "interface_stub")
print("=== interface_stub tree ===")
for dp, dn, fn in os.walk(base):
    dn[:] = [d for d in dn if d != "__pycache__"]
    rel = os.path.relpath(dp, base)
    for f in sorted(fn):
        print("  ", os.path.join(rel, f) if rel != "." else f)

# 2) Rust #[test] across all .rs files
PAT_RS = re.compile(r"#\[(?:\w+::)*test\]")
tr = tf = rsfiles = 0
for r in ["modules", "tests", "public", "tools"]:
    for dp, dn, fn in os.walk(os.path.join(ROOT, r)):
        dn[:] = [d for d in dn if d not in EXCL]
        for f in fn:
            if f.lower().endswith(".rs"):
                rsfiles += 1
                t = open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read()
                c = len(PAT_RS.findall(t))
                if c:
                    tf += 1
                    tr += c
print("Rust: .rs files=%d with#test files=%d #test occurrences=%d" % (rsfiles, tf, tr))

# 3) test files by language (content-aware: Rust by #test; py/js by name)
def is_test_name(fn):
    l = fn.lower()
    return (".test." in l or ".spec." in l or (l.startswith("test_") and l.endswith(".py"))
            or l.endswith("_test.py") or l.endswith("_test.rs") or (l.startswith("test_") and l.endswith(".rs")))

from collections import Counter
def files_by_ext(rowego):
    c = Counter(); named = 0; content_rs = set()
    for dp, dn, fn in os.walk(rowego):
        dn[:] = [d for d in dn if d not in EXCL]
        for f in fn:
            p = os.path.join(dp, f)
            e = os.path.splitext(f)[1].lower()
            if is_test_name(f):
                c[e] += 1; named += 1
            elif e == ".rs":
                try:
                    if PAT_RS.search(open(p, encoding="utf-8", errors="ignore").read()):
                        content_rs.add(p)
                except Exception:
                    pass
    return c, named, content_rs

print("\n=== test files (modules+tests+public+tools) ===")
tot = Counter()
for r in ["modules", "tests", "public", "tools"]:
    c, n, crs = files_by_ext(os.path.join(ROOT, r))
    tot += c
    print(f"  {r}: by-name={n}, rust-by-content={len(crs)}")
c, n, crs = files_by_ext(os.path.join(ROOT, "modules"))
# combine all roots properly
allc = Counter(); allnamed = 0; allrs = set()
for r in ["modules", "tests", "public", "tools"]:
    x, y, z = files_by_ext(os.path.join(ROOT, r))
    allc += x; allnamed += y; allrs |= z
print("  TOTAL by-name by ext:", dict(allc), "named_total=", allnamed)
print("  rust-by-content files=", len(allrs), "combined test files=", allnamed + len(allrs))

# 4) dirs containing .md under test_reports
tr_base = os.path.join(ROOT, "test_reports")
md_dirs = 0
for dp, dn, fn in os.walk(tr_base):
    if any(f.lower().endswith(".md") for f in fn):
        md_dirs += 1
print("\ntest_reports dirs containing >=1 .md:", md_dirs)

# 5) count test cases content-aware scope modules+tests+public+tools
PAT_JS = re.compile(r"\b(?:it|test)(?:\.(?:each|skip|only|concurrent|failing|todo|skipIf|runIf))?\s*\(")
PAT_PY = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)\s*\(", re.M)
js = py = rs = 0
for r in ["modules", "tests", "public", "tools"]:
    for dp, dn, fn in os.walk(os.path.join(ROOT, r)):
        dn[:] = [d for d in dn if d not in EXCL]
        for f in fn:
            e = os.path.splitext(f)[1].lower()
            p = os.path.join(dp, f)
            try:
                t = open(p, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            if e in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
                if is_test_name(f):
                    js += len(PAT_JS.findall(t))
            elif e == ".py":
                if is_test_name(f):
                    py += len(PAT_PY.findall(t))
            elif e == ".rs":
                rs += len(PAT_RS.findall(t))
print("\ncases scope modules+tests+public+tools: js(name)=", js, "py(name)=", py, "rs(all content)=", rs, "TOTAL=", js + py + rs)
