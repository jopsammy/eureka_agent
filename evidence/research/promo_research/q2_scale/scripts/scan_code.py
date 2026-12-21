# -*- coding: utf-8 -*-
"""Code / engineering scale by language, with module-level breakdown.

Rubric:
  INCLUDE  = PRODUCT_ROOTS (modules, tests, public, tools), build/dep dirs pruned.
  SEPARATE = DEV_INFRA_ROOTS (.opencode, .eureka)  -> infra asset code
  EXCLUDE from product = vendor roots, historical roots, evidence roots.

Usage:  python scan_code.py [--json out.json]
"""
import os
import sys
import json
import argparse
from collections import defaultdict, Counter

import rubric as R


def scan_tree(root, do_lines=True):
    """Return dict: ext -> {files, lines, nonempty}; plus lang aggregation."""
    per_ext = defaultdict(lambda: {"files": 0, "lines": 0, "nonempty": 0})
    if not os.path.isdir(root):
        return per_ext
    for dirpath, files in R.walk(root):
        for fn in files:
            ext = os.path.splitext(fn)[1].lower()
            rec = per_ext[ext]
            rec["files"] += 1
            if do_lines and ext in (R.CODE_EXTS | R.DATA_EXTS | R.DOC_EXTS):
                t, ne = R.count_lines(os.path.join(dirpath, fn))
                rec["lines"] += t
                rec["nonempty"] += ne
    return per_ext


def lang_summary(per_ext):
    """Aggregate per_ext into LANG_BY_EXT buckets."""
    out = defaultdict(lambda: {"files": 0, "lines": 0, "nonempty": 0})
    for ext, rec in per_ext.items():
        lang = R.LANG_BY_EXT.get(ext, ext or "(no-ext)")
        for k in ("files", "lines", "nonempty"):
            out[lang][k] += rec[k]
    return out


def bucket_totals(per_ext):
    code = {"files": 0, "lines": 0}
    data = {"files": 0, "lines": 0}
    doc = {"files": 0, "lines": 0}
    other = {"files": 0, "lines": 0}
    for ext, rec in per_ext.items():
        if ext in R.CODE_EXTS:
            tgt = code
        elif ext in R.DATA_EXTS:
            tgt = data
        elif ext in R.DOC_EXTS:
            tgt = doc
        else:
            tgt = other
        tgt["files"] += rec["files"]
        tgt["lines"] += rec["lines"]
    return {"code": code, "data": data, "doc": doc, "other": other}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(os.path.dirname(__file__), "..", "data_code.json"))
    args = ap.parse_args()

    result = {
        "generated_at": "2026-12-05",
        "rubric_prune_dirs": sorted(R.PRUNE_DIRS),
        "product_roots": R.PRODUCT_ROOTS,
        "dev_infra_roots": R.DEV_INFRA_ROOTS,
        "vendor_roots_excluded": R.VENDOR_ROOTS,
        "product": {},
        "dev_infra": {},
        "vendor_reference": {},
        "modules_breakdown": {},
    }

    # --- product roots aggregate + per-root ---
    product_all = defaultdict(lambda: {"files": 0, "lines": 0, "nonempty": 0})
    for root in R.PRODUCT_ROOTS:
        pe = scan_tree(os.path.join(R.PROJECT_ROOT, root))
        for ext, rec in pe.items():
            for k in ("files", "lines", "nonempty"):
                product_all[ext][k] += rec[k]
        bt = bucket_totals(pe)
        result["product"][root] = {
            "by_language": {k: v for k, v in lang_summary(pe).items()},
            "buckets": bt,
        }
    result["product"]["__TOTAL__"] = {
        "by_language": {k: v for k, v in lang_summary(product_all).items()},
        "buckets": bucket_totals(product_all),
    }

    # --- dev infra roots ---
    for root in R.DEV_INFRA_ROOTS:
        pe = scan_tree(os.path.join(R.PROJECT_ROOT, root))
        result["dev_infra"][root] = {
            "by_language": {k: v for k, v in lang_summary(pe).items()},
            "buckets": bucket_totals(pe),
        }

    # --- vendor reference (file counts only, pruned) ---
    for root in R.VENDOR_ROOTS:
        p = os.path.join(R.PROJECT_ROOT, root)
        if not os.path.isdir(p):
            continue
        c = Counter()
        for dirpath, files in R.walk(p):
            for fn in files:
                c[os.path.splitext(fn)[1].lower()] += 1
        result["vendor_reference"][root] = {
            "files": sum(c.values()),
            "code_files": sum(v for k, v in c.items() if k in R.CODE_EXTS),
        }

    # --- per-module breakdown (modules/* only) ---
    modroot = os.path.join(R.PROJECT_ROOT, "modules")
    for m in sorted(os.listdir(modroot)):
        mp = os.path.join(modroot, m)
        if not os.path.isdir(mp) or m in R.PRUNE_DIRS:
            continue
        pe = scan_tree(mp)
        ls = lang_summary(pe)
        bt = bucket_totals(pe)
        result["modules_breakdown"][m] = {
            "code_files": bt["code"]["files"],
            "code_lines": bt["code"]["lines"],
            "by_language": {k: v["lines"] for k, v in sorted(ls.items()) if v["lines"] > 0},
            "all_files": sum(v["files"] for v in pe.values()),
        }

    # --- headline core (JS family includes .js + .mjs(ESM) + .cjs(CJS)) ---
    langs_total = result["product"]["__TOTAL__"]["by_language"]
    core_l = {k: langs_total.get(k, {"files": 0, "lines": 0, "nonempty": 0}) for k in R.CORE_LANGS}
    core_files = sum(v["files"] for v in core_l.values())
    core_lines = sum(v["lines"] for v in core_l.values())
    js_only_lines = langs_total.get("JavaScript", {}).get("lines", 0)
    esm_lines = langs_total.get("JavaScript(ESM)", {}).get("lines", 0)
    cjs_lines = langs_total.get("JavaScript(CJS)", {}).get("lines", 0)
    result["product"]["__HEADLINE__"] = {
        "core_langs": list(R.CORE_LANGS),
        "core_files": core_files,
        "core_lines_js_family": core_lines,
        "core_lines_js_only": core_lines - esm_lines - cjs_lines,
        "js_js": js_only_lines, "js_esm": esm_lines, "js_cjs": cjs_lines,
        "js_family_lines": js_only_lines + esm_lines + cjs_lines,
        "js_family_files": sum(langs_total.get(k, {}).get("files", 0)
                               for k in ("JavaScript", "JavaScript(ESM)", "JavaScript(CJS)")),
    }
    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)

    # --- console summary ---
    tot = result["product"]["__TOTAL__"]
    print("=" * 62)
    print("PRODUCT CODE (modules+tests+public+tools, build/deps pruned)")
    print("=" * 62)
    for lang, v in sorted(tot["by_language"].items(), key=lambda x: -x[1]["lines"]):
        if v["files"] and (lang in ("Python", "TypeScript", "TSX", "JavaScript", "Rust", "CSS", "SCSS")):
            print(f"  {lang:16s} files={v['files']:6d} lines={v['lines']:9d} nonempty={v['nonempty']:8d}")
    b = tot["buckets"]
    print(f"  [buckets] code files={b['code']['files']} lines={b['code']['lines']} | "
          f"data files={b['data']['files']} lines={b['data']['lines']} | "
          f"doc files={b['doc']['files']} lines={b['doc']['lines']}")
    print("-" * 62)
    hd = result["product"]["__HEADLINE__"]
    print(f"  HEADLINE core code (PY+TS+TSX+JS[.js+.mjs+.cjs]+RS): files={hd['core_files']} lines={hd['core_lines_js_family']}")
    print(f"    JS family: .js={hd['js_js']} + ESM={hd['js_esm']} + CJS={hd['js_cjs']} "
          f"= {hd['js_family_lines']} lines / {hd['js_family_files']} files")
    print(f"    (JS-only-core variants: js_only={hd['core_lines_js_only']} | js_family={hd['core_lines_js_family']})")
    print("  per-module code lines:")
    for m, v in sorted(result["modules_breakdown"].items(), key=lambda x: -x[1]["code_lines"]):
        print(f"    {m:36s} code_files={v['code_files']:5d} code_lines={v['code_lines']:8d}")
    print("  vendor reference (excluded):",
          {k: v["files"] for k, v in result["vendor_reference"].items()})
    print("JSON ->", args.json)


if __name__ == "__main__":
    main()
