# -*- coding: utf-8 -*-
"""Multi-tier product code scale (T1..T4) + doc scale + Cherry-Eureka file list.

T1  self-built core      = modules + tests + public + tools (established baseline)
T2  full product-related = T1 + Cherry Eureka-integration code + public .pyi stubs
T3  dev-time total code  = T2 + active dev-side code (.opencode/.eureka/mdlt/phaseC/
                           evidence/wave1 + root-level code files)
T4  whole-repo reference = T3 + vendor baseline code (opencode + vscode + full cherry
                           + cherry-studio old), NON-self-built, reference only.

Excluded everywhere (disclosed, not silently dropped):
  node_modules/dist/out/build/target/.venv/venv/__pycache__/site-packages/.pytest_cache/
  .next/.cache/coverage/.git; test_reports artifacts; sandbox scratch; .eureka-self-iteration
  runtime snapshots; .trae historical probe/archive/pipeline-copy scripts (counted as docs only);
  history/thinking root dirs; probe-targets / skill_tune_env scratch.

Outputs: ../data_all_product.json, ../data_cherry_eureka_files.txt
Usage: python scan_all_product.py
"""
import os
import re
import json
import glob

import rubric as R

B = R.PROJECT_ROOT
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "..", "data_all_product.json")
OUT_CHERRY = os.path.join(HERE, "..", "data_cherry_eureka_files.txt")

CORE_EXTS = {".py", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".rs"}
FULL_EXTS = CORE_EXTS | {".jsx", ".css", ".scss", ".sass", ".less", ".svelte", ".vue", ".html", ".htm", ".pyi"}

T1_ROOTS = ["modules", "tests", "public", "tools"]
DEV_ROOTS = [".opencode", ".eureka", "mdlt", "phaseC", "evidence", "wave1"]
VENDOR_ROOTS = ["opencode", "vscode", "cherry-studio-v1.9", "cherry-studio"]

CHERRY_ROOT = os.path.join(B, "cherry-studio-v1.9")
CHERRY_WRITE_SURFACE = os.path.join(B, ".trae", "specs", "s5-finalization", "cherry-write-surface.md")
EUREKA_PATH_TOKENS = ("eureka", "madoka", "idepanel", "ide-panel", "clustertree",
                      "cluster-tree", "blackbox", "prokaryon", "hsg")

# Build-output dir names (e.g. out-offset-343, dist-x, build-y) not covered by exact set.
BUILD_RE = re.compile(r"^(out|dist|build|target|\.next|\.output)([-_.].*)?$", re.I)
# Broad prose tokens that must NOT be expanded (they denote "all renderer src", not a real file set).
BROAD_BASES = {
    "cherry-studio-v1.9", "cherry-studio-v1.9/src",
    "cherry-studio-v1.9/src/renderer", "cherry-studio-v1.9/src/renderer/src",
    "cherry-studio-v1.9/src/main", "cherry-studio-v1.9/src/preload",
}


def _bad_seg(seg):
    return seg in R.PRUNE_DIRS or bool(BUILD_RE.match(seg))


def _is_pruned(dirpath):
    return any(_bad_seg(s) for s in os.path.normpath(dirpath).split(os.sep))


def _filter_dirs(dirs):
    return [d for d in dirs if not _bad_seg(d)]


def norm(p):
    return p.replace("\\", "/")


def count_file(path):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        if b"\x00" in raw[:8192]:
            return 0, 0, 0
        text = raw.decode("utf-8", errors="ignore")
        phys = text.count("\n") + (0 if text.endswith("\n") else (1 if text else 0))
        nonempty = sum(1 for ln in text.splitlines() if ln.strip())
        split = len(text.splitlines())
        return phys, nonempty, split
    except OSError:
        return 0, 0, 0


def aggregate(paths):
    """paths = iterable of absolute file paths. Returns counts + by-ext."""
    code_files = full_files = 0
    core_phys = core_ne = full_phys = full_ne = 0
    core_split = full_split = 0
    by_ext = {}
    for p in paths:
        ext = os.path.splitext(p)[1].lower()
        if ext not in FULL_EXTS:
            continue
        phys, ne, split = count_file(p)
        full_files += 1
        full_phys += phys
        full_ne += ne
        full_split += split
        rec = by_ext.setdefault(ext, {"files": 0, "phys": 0, "ne": 0})
        rec["files"] += 1
        rec["phys"] += phys
        rec["ne"] += ne
        if ext in CORE_EXTS:
            code_files += 1
            core_phys += phys
            core_ne += ne
            core_split += split
    return {
        "code_files": code_files, "core_phys_lines": core_phys, "core_nonempty_lines": core_ne,
        "full_files": full_files, "full_phys_lines": full_phys, "full_nonempty_lines": full_ne,
        "crosscheck_core_lines_splitlines": core_split,
        "crosscheck_core_delta": core_phys - core_split,
        "by_ext": dict(sorted(by_ext.items())),
    }


def walk_code_files(roots):
    for top in roots:
        base = top if os.path.isabs(top) else os.path.join(B, top)
        if os.path.isfile(base):
            yield base
            continue
        if not os.path.isdir(base):
            continue
        for dirpath, dirs, files in os.walk(base):
            if _is_pruned(dirpath):
                dirs[:] = []
                continue
            dirs[:] = _filter_dirs(dirs)
            for fn in files:
                if os.path.splitext(fn)[1].lower() in FULL_EXTS:
                    yield os.path.join(dirpath, fn)


# ---------- Cherry Eureka file resolution ----------

def expand_braces(tok):
    m = re.search(r"\{([^{}]+)\}", tok)
    if not m:
        return [tok]
    out = []
    for alt in m.group(1).split(","):
        out.extend(expand_braces(tok[:m.start()] + alt + tok[m.end():]))
    return out


def resolve_cherry_token(tok):
    """Resolve one write-surface path token to existing cherry files."""
    tok = tok.strip().strip("`").strip()
    if not tok:
        return []
    results = []
    # normalize R/ prefix
    if tok.startswith("R/"):
        tok = "cherry-studio-v1.9/src/renderer/src/" + tok[2:]
    # only cherry paths matter here
    if not tok.startswith("cherry-studio-v1.9/"):
        return []
    for t in expand_braces(tok):
        t = t.rstrip("/")
        # skip broad prose tokens ("R/**", "R/", bare src roots)
        base = t.replace("/**", "").replace("/*", "").rstrip("/")
        if base in BROAD_BASES or t in ("R/", "R/**", "**", "*"):
            continue
        # skip build/dep path segments
        if any(_bad_seg(s) for s in t.split("/")):
            continue
        # glob patterns
        if "*" in t:
            for p in glob.glob(os.path.join(B, t), recursive=True):
                if os.path.isfile(p) and not _is_pruned(p):
                    results.append(p)
            continue
        cand = os.path.join(B, t)
        if os.path.isfile(cand):
            results.append(cand)
        elif os.path.isdir(cand):
            for dirpath, dirs, files in os.walk(cand):
                if _is_pruned(dirpath):
                    dirs[:] = []
                    continue
                dirs[:] = _filter_dirs(dirs)
                for fn in files:
                    results.append(os.path.join(dirpath, fn))
    return results


def cherry_eureka_files():
    """Union of (a) write-surface parsed paths, (b) Eureka-named paths under cherry/src."""
    files = set()
    # (a) write-surface
    if os.path.isfile(CHERRY_WRITE_SURFACE):
        text = open(CHERRY_WRITE_SURFACE, encoding="utf-8", errors="ignore").read()
        for tok in re.findall(r"`([^`]+)`", text):
            for p in resolve_cherry_token(tok):
                files.add(os.path.abspath(p))
    # (b) path-based Eureka-named files under cherry src
    src = os.path.join(CHERRY_ROOT, "src")
    if os.path.isdir(src):
        for dirpath, dirs, fs in os.walk(src):
            if _is_pruned(dirpath):
                dirs[:] = []
                continue
            dirs[:] = _filter_dirs(dirs)
            for fn in fs:
                rel = norm(os.path.relpath(os.path.join(dirpath, fn), CHERRY_ROOT)).lower()
                if "__screenshots__" in rel:
                    continue
                if any(t in rel for t in EUREKA_PATH_TOKENS):
                    files.add(os.path.abspath(os.path.join(dirpath, fn)))
    return sorted(files)


def doc_scale():
    targets = {
        ".trae/documents": os.path.join(B, ".trae", "documents"),
        ".trae/specs": os.path.join(B, ".trae", "specs"),
        ".eureka/specs": os.path.join(B, ".eureka", "specs"),
        "root_AGENTS": os.path.join(B, "AGENTS.md"),
        "root_current-note": os.path.join(B, "current-note.md"),
        "root_ANCHORSHISTORY": os.path.join(B, "ANCHORSHISTORY.md"),
    }
    out = {}
    for name, p in targets.items():
        files = 0
        phys = ne = 0
        if os.path.isfile(p) and p.lower().endswith(".md"):
            files = 1
            a, b, _c = count_file(p)
            phys += a; ne += b
        elif os.path.isdir(p):
            for dirpath, dirs, fs in os.walk(p):
                if _is_pruned(dirpath):
                    dirs[:] = []
                    continue
                dirs[:] = _filter_dirs(dirs)
                for fn in fs:
                    if fn.lower().endswith(".md"):
                        files += 1
                        a, b, _c = count_file(os.path.join(dirpath, fn))
                        phys += a; ne += b
        out[name] = {"files": files, "phys_lines": phys, "nonempty_lines": ne}
    out["__TOTAL__"] = {
        "files": sum(v["files"] for k, v in out.items() if k != "__TOTAL__"),
        "phys_lines": sum(v["phys_lines"] for k, v in out.items() if k != "__TOTAL__"),
        "nonempty_lines": sum(v["nonempty_lines"] for k, v in out.items() if k != "__TOTAL__"),
    }
    return out


def main():
    # T1
    t1_paths = list(walk_code_files(T1_ROOTS))
    t1_set = set(t1_paths)
    # cherry eureka
    cherry = cherry_eureka_files()
    cherry_code = [p for p in cherry if os.path.splitext(p)[1].lower() in FULL_EXTS]
    # public .pyi (already under public in T1 walk? .pyi in FULL_EXTS -> yes included in t1 walk)
    # T2 = T1 ∪ cherry_code
    t2_set = t1_set | set(cherry_code)
    # dev-side roots + root code files
    dev_paths = list(walk_code_files(DEV_ROOTS))
    root_code = [os.path.join(B, f) for f in os.listdir(B)
                 if os.path.isfile(os.path.join(B, f))
                 and os.path.splitext(f)[1].lower() in FULL_EXTS]
    t3_set = t2_set | set(dev_paths) | set(root_code)
    # T4 = T3 ∪ vendor code
    vendor_paths = set(walk_code_files(VENDOR_ROOTS))
    t4_set = t3_set | vendor_paths

    result = {
        "generated_at": "2026-12-05",
        "project_root": B,
        "rubric": {
            "core_exts": sorted(CORE_EXTS),
            "full_exts": sorted(FULL_EXTS),
            "prune_dirs": sorted(R.PRUNE_DIRS),
            "line_semantics": "phys = physical lines (incl blank); nonempty = non-blank lines",
        },
        "tiers": {
            "T1_self_built_core": {"definition": "modules+tests+public+tools", "roots": T1_ROOTS, **aggregate(t1_set)},
            "T2_full_product_related": {"definition": "T1 + Cherry Eureka-integration code + public .pyi stubs",
                                        "roots": T1_ROOTS + ["<cherry eureka files>"], **aggregate(t2_set)},
            "T3_dev_time_total": {"definition": "T2 + active dev-side code (.opencode/.eureka/mdlt/phaseC/evidence/wave1 + root code files)",
                                  "roots": T1_ROOTS + ["<cherry eureka>"] + DEV_ROOTS + ["<root code files>"], **aggregate(t3_set)},
            "T4_whole_repo_reference": {"definition": "T3 + vendor baseline code (opencode+vscode+full cherry+cherry-studio old) — NON-self-built",
                                        "roots": T1_ROOTS + ["<cherry eureka>"] + DEV_ROOTS + ["<root code files>"] + VENDOR_ROOTS, **aggregate(t4_set)},
        },
        "cherry_eureka": {
            "method": "union(write-surface parsed paths, Eureka-named paths under cherry/src)",
            "total_files": len(cherry),
            "code_files": len(cherry_code),
            "code_lines_core": aggregate(cherry_code)["core_phys_lines"],
            "code_lines_full": aggregate(cherry_code)["full_phys_lines"],
            "by_ext_all": aggregate(cherry)["by_ext"],
        },
        "tier_file_sets": {
            "t1": len(t1_set), "t2": len(t2_set), "t3": len(t3_set), "t4": len(t4_set),
        },
        "baseline_note": {
            "T1_delivered_baseline_core_lines": 524895,
            "T1_recomputed_now_core_lines": aggregate(t1_set)["core_phys_lines"],
            "explain": "T1 基线 524,895 为 2026-12-05 早前快照；本轮重算更高系产品仓被并行写入（活仓漂移），同一 rubric、同一脚本。T2–T4 以本轮 T1 为底。",
        },
        "excluded_disclosed": {
            "test_reports": "live-test artifacts (~2.72M files)",
            "sandbox": "scratch test fixtures (~1,508 code files / 9.9k lines)",
            ".eureka-self-iteration": "runtime/self-iteration snapshots (~3,894 code files / 452.6k lines) — copies, not product",
            ".trae": "historical probe/archive/pipeline-copy scripts (~505 code files / 161.8k lines) — counted as docs only",
            "probe-targets / skill_tune_env": "scratch",
            "vendor": "opencode/vscode/cherry originals — only in T4 (non-self-built reference)",
            "history_dirs": "工程预思考/理论基础/etc (root-level thinking material)",
        },
        "doc_scale": doc_scale(),
    }

    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    with open(OUT_CHERRY, "w", encoding="utf-8") as fh:
        for p in cherry:
            fh.write(R.rel(p) + "\n")

    # ---- curated scale_v2.json ----
    def tier_entry(key, confidence):
        v = result["tiers"][key]
        return {
            "definition": v["definition"],
            "files_core": v["code_files"],
            "phys_lines_core": v["core_phys_lines"],
            "nonempty_lines_core": v["core_nonempty_lines"],
            "files_full": v["full_files"],
            "phys_lines_full": v["full_phys_lines"],
            "nonempty_lines_full": v["full_nonempty_lines"],
            "crosscheck_delta": v["crosscheck_core_delta"],
            "confidence": confidence,
        }
    scale_v2 = {
        "generated_at": result["generated_at"],
        "project_root": B,
        "rubric": result["rubric"],
        "tiers": {
            "T1_self_built_core": tier_entry("T1_self_built_core", "已证实"),
            "T2_full_product_related": tier_entry("T2_full_product_related", "已证实（Cherry 为整文件口径=上限）"),
            "T3_dev_time_total": tier_entry("T3_dev_time_total", "已证实（含 active dev-side；已排除项见 excluded）"),
            "T4_whole_repo_reference": tier_entry("T4_whole_repo_reference", "参考/单方法（含 vendor，非自建）"),
        },
        "cherry_eureka": {
            "method": result["cherry_eureka"]["method"],
            "total_files": result["cherry_eureka"]["total_files"],
            "code_files": result["cherry_eureka"]["code_files"],
            "code_lines": result["cherry_eureka"]["code_lines_core"],
            "by_ext_all": result["cherry_eureka"]["by_ext_all"],
            "file_list": "data_cherry_eureka_files.txt",
            "confidence": "已证实（规则+逐文件清单）",
            "note": "整文件行数（含文件内既有 Cherry 原始代码），非仅 diff 增量；因 cherry 未纳入本仓 git 跟踪，无 diff 基线。",
        },
        "doc_scale": result["doc_scale"],
        "excluded_disclosed": result["excluded_disclosed"],
        "baseline_note": result["baseline_note"],
        "reproducible_cmd": "cd test_reports/promo_research/q2_scale/scripts && python scan_all_product.py",
    }
    with open(os.path.join(HERE, "..", "scale_v2.json"), "w", encoding="utf-8") as fh:
        json.dump(scale_v2, fh, ensure_ascii=False, indent=2)

    # console
    print("=" * 66)
    print("MULTI-TIER CODE SCALE (core langs; full = incl css/html/pyi)")
    print("=" * 66)
    for k, v in result["tiers"].items():
        print(f"{k}")
        print(f"   {v['definition']}")
        print(f"   core: files={v['code_files']:5d} phys={v['core_phys_lines']:9d} nonempty={v['core_nonempty_lines']:9d}")
        print(f"   full: files={v['full_files']:5d} phys={v['full_phys_lines']:9d} nonempty={v['full_nonempty_lines']:9d}")
    c = result["cherry_eureka"]
    print(f"\nCherry Eureka files: total={c['total_files']} code={c['code_files']} "
          f"core_lines={c['code_lines_core']} full_lines={c['code_lines_full']}")
    ds = result["doc_scale"]["__TOTAL__"]
    print(f"Doc scale (md): files={ds['files']} phys={ds['phys_lines']} nonempty={ds['nonempty_lines']}")
    print("JSON ->", OUT_JSON)
    print("Cherry list ->", OUT_CHERRY)


if __name__ == "__main__":
    main()
