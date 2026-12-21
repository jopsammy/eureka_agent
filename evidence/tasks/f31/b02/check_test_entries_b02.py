#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试入口静态核验器 v2（⑥ 测试入口失效；**不运行测试**——配置枚举 + 引用存在性核验）。

用法：python test_reports/f31/b02/check_test_entries_b02.py --out <txt>
修复 v1 假阴性：brace-glob 展开（fnmatch 不展开 {a,b}）；`**/` 忽略模式不 walk；
外部模块 specifier / 模板串 / 输出目录（runtime 生成）分类跳过；import specifier 上下文相关标注。

分类：OK / MISS（问题） / GLOB(n)（匹配数） / GLOB0（问题：零匹配） / SKIP(类别)。
"""
import argparse
import fnmatch
import itertools
import re
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

REPO = Path(__file__).resolve().parents[3]

CONFIG_FILES = [
    "modules/模块8_IDE协同面/run_tests.py",
    "modules/模块8_IDE协同面/vitest.config.ts",
    "modules/模块9_IDE监视宿主/vitest.config.ts",
    "modules/模块10_黑盒真相感知/vitest.config.ts",
    "cherry-studio-v1.9/vitest.config.ts",
    "cherry-studio-v1.9/playwright.config.ts",
    "cherry-studio/vitest.config.ts",
    "cherry-studio/playwright.config.ts",
    "tests/integration/conftest.py",
]
FIXED_CHECKS = [
    "modules/模块8_IDE协同面/node_modules/vitest/vitest.mjs",
    "tests/contract/blackbox/test_blackbox_contract.py",
    "tests/contract/ide_panel/test_host_protocol_contract.py",
]
ABSENT_EXPECT = ["pyproject.toml", "pytest.ini", "setup.cfg", "tox.ini"]
STR_RX = re.compile(r"""['"]([^'"\n]{2,200})['"]""")
LOCAL_PREFIXES = ("src/", "tests/", "scripts/", "packages/", "resources/", "build/",
                  "docs/", "modules/", "./", "../")
OUTPUT_DIRS = ("test-results", "playwright-report", "coverage", "dist", "out")
SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".pytest_cache", "dist", "out",
             "playwright-report", "test-results", "coverage", ".yarn"}
EXT_RETRY = (".ts", ".tsx", ".js", ".mjs", ".json", ".py", ".md")


def expand_braces(pat):
    m = re.search(r"\{([^{}]+)\}", pat)
    if not m:
        return [pat]
    alts = m.group(1).split(",")
    out = []
    for a in alts:
        out.extend(expand_braces(pat[: m.start()] + a + pat[m.end():]))
    return out


def glob_count(base: Path, rel_glob: str):
    pats = expand_braces(rel_glob.replace("\\", "/"))
    tails = []
    for p in pats:
        tail = p.split("/**/")[-1] if "/**/" in p else p
        tails.append(tail)
    if not base.exists():
        return "BASE_MISSING", 0
    deadline = time.time() + 60
    cap = 20000
    scanned = 0
    matched = 0
    for root, dirs, files in _walk(base):
        for name in files:
            scanned += 1
            if scanned > cap or time.time() > deadline:
                return "CAP_OR_DEADLINE(%d)" % scanned, matched
            try:
                rel = str(Path(root, name).relative_to(base)).replace("\\", "/")
            except Exception:
                continue
            if any(fnmatch.fnmatch(rel, t) or fnmatch.fnmatch(name, t) for t in tails):
                matched += 1
    return "MATCHED=%d" % matched, matched


def _walk(base):
    for dp, dn, fn in _os_walk(base):
        yield dp, dn, fn


def _os_walk(base):
    import os
    for dp, dn, fn in os.walk(str(base)):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        yield dp, dn, fn


def check_token(s, base):
    """返回 (kind, detail)。kind in OK/MISS/GLOB/GLOB0/SKIP。"""
    if s in ("..", "."):
        return "SKIP", "parent"
    if "*" in s:
        if s.startswith("**/"):
            return "SKIP", "exclude-pattern"
        gbase = s.split("*")[0].rstrip("/")
        target = (base / gbase) if gbase else base
        status, count = glob_count(target, s)
        if status == "BASE_MISSING":
            return "MISS", status
        if count == 0:
            return "GLOB0", status
        return "GLOB", status
    if "{" in s or "}" in s:
        return "SKIP", "template"
    rel = s
    while rel.startswith("./"):
        rel = rel[2:]
    if rel in OUTPUT_DIRS:
        return "SKIP", "output-dir(runtime)"
    if not ("/" in rel or s.startswith(".")):
        return "SKIP", "bare"
    first = rel.split("/")[0]
    if "/" in rel and not s.startswith(".") and (first + "/") not in LOCAL_PREFIXES:
        return "SKIP", "external-module"
    cands = [base / rel, REPO / rel]
    for c in cands:
        if c.exists():
            return "OK", str(c.relative_to(REPO)) if str(c).startswith(str(REPO)) else str(c)
    for ext in EXT_RETRY:
        for c in cands:
            if (c.parent / (c.name + ext)).exists():
                return "OK", str(c.relative_to(REPO)) + ext
    if s.startswith(("./", "../")) and "/" not in rel:
        return "SKIP", "import-specifier(unresolved-here)"
    return "MISS", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    lines = []
    lines.append("== check_test_entries_b02 v2 (静态；不运行测试) ==")
    lines.append("REPO=%s" % REPO)

    lines.append("[1] root pytest config presence (expected absent => default discovery):")
    for f in ABSENT_EXPECT:
        lines.append("  %-16s exists=%s" % (f, (REPO / f).exists()))

    lines.append("[2] test inventory:")
    tdir = REPO / "tests"
    py_tests = sorted(p.name for p in tdir.glob("test_*.py"))
    lines.append("  tests/*.py=%d" % len(py_tests))
    contract = sorted(p.name for p in (tdir / "contract").rglob("test_*.py"))
    integ = sorted(p.name for p in (tdir / "integration").glob("test_*.py"))
    lines.append("  tests/contract/**/test_*.py=%d: %s" % (len(contract), ", ".join(contract)))
    lines.append("  tests/integration/test_*.py=%d: %s" % (len(integ), ", ".join(integ)))
    mod_tests = 0
    mod_with = 0
    for m in sorted((REPO / "modules").glob("模块*")):
        n = len(list(m.glob("test_*.py")))
        if n:
            mod_tests += n
            mod_with += 1
    lines.append("  modules/*/test_*.py total=%d (modules with tests=%d)" % (mod_tests, mod_with))
    lines.append("[2b] fixed checks:")
    for f in FIXED_CHECKS:
        lines.append("  %-72s exists=%s" % (f, (REPO / f).exists()))

    lines.append("[3] per-config reference checks:")
    counts = {"OK": 0, "MISS": 0, "GLOB": 0, "GLOB0": 0, "SKIP": 0}
    problems = []
    for cf in CONFIG_FILES:
        p = REPO / cf
        if not p.exists():
            lines.append("  CONFIG-MISSING: %s" % cf)
            continue
        base = p.parent
        text = p.read_text(encoding="utf-8", errors="replace")
        seen = set()
        for m in STR_RX.finditer(text):
            s = m.group(1).strip()
            if s in seen:
                continue
            seen.add(s)
            if s.startswith(("@", "http", "node:", "electron", "vitest", "playwright", "~")):
                continue
            if " " in s or "\\u" in s or "\\n" in s:
                continue
            kind, detail = check_token(s, base)
            counts[kind] += 1
            if kind in ("MISS", "GLOB0"):
                problems.append((cf, s, kind, detail))
                lines.append("  %-46s %-64s %s %s  <-- PROBLEM" % (cf, s, kind, detail))
            elif kind == "GLOB":
                lines.append("  %-46s %-64s %s %s" % (cf, s, kind, detail))
    lines.append("SUMMARY: OK=%d GLOB=%d SKIP=%d MISS=%d GLOB0=%d" % (
        counts["OK"], counts["GLOB"], counts["SKIP"], counts["MISS"], counts["GLOB0"]))
    lines.append("PROBLEM_TOTAL=%d" % len(problems))
    out = "\n".join(lines)
    print(out)
    op = Path(args.out)
    if not op.is_absolute():
        op = REPO / op
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text(out + "\n", encoding="utf-8")
    print("wrote: %s" % op)
    return 0


if __name__ == "__main__":
    sys.exit(main())
