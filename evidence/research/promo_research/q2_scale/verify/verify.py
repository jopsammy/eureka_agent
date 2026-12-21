#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Q2 规模指标独立盲复算脚本 (leaf 独立核对)
- 只读产品根 D:\\eureka_agent
- 先跑本脚本得出独立数字，再与 scale.json 比对
- 输出: verify_out.json (机器可读) + 控制台摘要
所有口径在脚本内显式声明，可复算。
"""
import os
import re
import json
import sys
from collections import Counter, defaultdict

ROOT = r"D:\eureka_agent"

# ---- 排除集合（vendor / 构建产物 / 历史样本 / 证据区）----
VENDOR = {"opencode", "cherry-studio", "cherry-studio-v1.9", "vscode"}
EXCLUDE_NAMES = {
    "node_modules", "dist", "out", "build", "target", ".next",
    ".git", "__pycache__", ".pytest_cache", ".tsbuildinfo",
}
# 历史/研究/试验/证据目录（不属于产品核心源码）
HISTORY_TOPS = {
    "test_reports",
    ".eureka-self-iteration",
    "eureka规划前置思考与资料",
    "工程预思考",
    "理论基础",
    "关于aisdk的useChat与长程实践的理解",
    "每周前沿临时测试框架分享-硬件",
    "sandbox",
    "evidence",
    "phaseC",
    "mdlt",
    "skill_tune_env",
    "probe-targets",
    ".dbg",
    ".screenshots",
    ".tsc-verify",
}

SRC_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".rs"}


def walk(roots, skip_trae_documents=False, extra_skip_top=None):
    """yield absolute file paths under given top-level roots, applying exclusions."""
    extra_skip_top = extra_skip_top or set()
    for top in roots:
        base = os.path.join(ROOT, top) if top != "." else ROOT
        if os.path.isfile(base):
            yield base
            continue
        if not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in EXCLUDE_NAMES]
            rel = os.path.relpath(dp, ROOT)
            topseg = rel.split(os.sep)[0] if rel != "." else "."
            if topseg in VENDOR or topseg in HISTORY_TOPS or topseg in extra_skip_top:
                dn[:] = []
                continue
            if skip_trae_documents and rel.startswith(os.path.join(".trae", "documents")):
                dn[:] = []
                continue
            for f in fn:
                yield os.path.join(dp, f)


def is_src(path):
    return os.path.splitext(path)[1].lower() in SRC_EXT


def loc_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return len(fh.read().splitlines())
    except Exception:
        return 0


def loc_binary(path):
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        n = data.count(b"\n")
        if data and not data.endswith(b"\n"):
            n += 1
        return n
    except Exception:
        return 0


def root_level_src_files():
    return [os.path.join(ROOT, f) for f in os.listdir(ROOT)
            if os.path.isfile(os.path.join(ROOT, f)) and is_src(os.path.join(ROOT, f))]


def compute_scope(roots, skip_trae_documents=False, include_root_files=False):
    files = 0
    loc_t = 0
    loc_b = 0
    by_ext = Counter()
    paths = list(walk(roots, skip_trae_documents=skip_trae_documents))
    if include_root_files:
        paths += root_level_src_files()
    for p in paths:
        if not is_src(p):
            continue
        files += 1
        by_ext[os.path.splitext(p)[1].lower()] += 1
        loc_t += loc_text(p)
        loc_b += loc_binary(p)
    return {"files": files, "loc_text": loc_t, "loc_binary": loc_b,
            "by_ext": dict(by_ext)}


# ---- 测试文件 / 用例 ----
def is_test_file(fn):
    l = fn.lower()
    return (
        ".test." in l
        or ".spec." in l
        or (l.startswith("test_") and l.endswith(".py"))
        or l.endswith("_test.py")
        or l.endswith("_test.rs")
        or (l.startswith("test_") and l.endswith(".rs"))
    )


PAT_JS = re.compile(r"\b(?:it|test)(?:\.(?:each|skip|only|concurrent|failing|todo|skipIf|runIf))?\s*\(")
PAT_PY = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)\s*\(", re.M)
PAT_RS = re.compile(r"#\[(?:\w+::)*test\]")


def scan_tests(roots, skip_trae_documents=False, include_root_files=False):
    tfiles = []
    paths = list(walk(roots, skip_trae_documents=skip_trae_documents))
    if include_root_files:
        paths += [os.path.join(ROOT, f) for f in os.listdir(ROOT)
                  if os.path.isfile(os.path.join(ROOT, f))]
    for p in paths:
        if is_test_file(os.path.basename(p)):
            tfiles.append(p)
    by_top = Counter(os.path.relpath(p, ROOT).split(os.sep)[0] for p in tfiles)

    # method1: regex whole-text
    m1 = {"js": 0, "py": 0, "rs": 0}
    # method2: line-by-line (independent traversal)
    m2 = {"js": 0, "py": 0, "rs": 0}
    for p in tfiles:
        l = p.lower()
        try:
            txt = open(p, "r", encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        if l.endswith((".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")):
            m1["js"] += len(PAT_JS.findall(txt))
            for line in txt.splitlines():
                m2["js"] += len(PAT_JS.findall(line))
        elif l.endswith(".py"):
            m1["py"] += len(PAT_PY.findall(txt))
            for line in txt.splitlines():
                m2["py"] += len(PAT_PY.findall(line))
        elif l.endswith(".rs"):
            m1["rs"] += len(PAT_RS.findall(txt))
            for line in txt.splitlines():
                m2["rs"] += len(PAT_RS.findall(line))
    return {
        "test_files": len(tfiles),
        "test_files_by_top": dict(by_top),
        "cases_method1": m1,
        "cases_method1_total": sum(m1.values()),
        "cases_method2": m2,
        "cases_method2_total": sum(m2.values()),
    }


SCALE_PRUNE = set(EXCLUDE_NAMES) | {
    "venv", ".venv", "site-packages", "coverage", ".cache", ".turbo",
    ".pnpm-store", ".parcel-cache", ".svelte-kit", ".env.d", ".tsc-verify", ".dbg",
}
LANG_MAP = {
    ".py": "Python", ".ts": "TypeScript", ".tsx": "TSX",
    ".js": "JavaScript", ".mjs": "JavaScript(ESM)", ".cjs": "JavaScript(CJS)",
    ".jsx": "JavaScript", ".rs": "Rust",
    ".css": "CSS", ".html": "HTML", ".svelte": "Svelte",
}
CODE_BUCKETS = {"Python", "TypeScript", "TSX", "JavaScript", "JavaScript(ESM)",
                "JavaScript(CJS)", "Rust"}


def compute_scale_rubric():
    """按 scale.json 的 product 口径(modules+tests+public+tools)复算，含逐语言分桶。"""
    roots = ["modules", "tests", "public", "tools"]
    bylang_files = Counter()
    bylang_loc = Counter()
    all_code_files = all_code_loc = 0
    for r in roots:
        base = os.path.join(ROOT, r)
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in SCALE_PRUNE]
            for f in fn:
                e = os.path.splitext(f)[1].lower()
                lang = LANG_MAP.get(e)
                if not lang:
                    continue
                p = os.path.join(dp, f)
                l = loc_text(p)
                if lang in CODE_BUCKETS:
                    bylang_files[lang] += 1
                    bylang_loc[lang] += l
                all_code_files += 1
                all_code_loc += l
    core_loc = sum(bylang_loc[b] for b in CODE_BUCKETS)
    core_files = sum(bylang_files[b] for b in CODE_BUCKETS)
    js_only_loc = bylang_loc.get("JavaScript", 0)
    js_family_loc = js_only_loc + bylang_loc.get("JavaScript(ESM)", 0) + bylang_loc.get("JavaScript(CJS)", 0)
    # 内容感知测试统计：Rust #[test] 全量扫描，py/js 按文件名模式
    tfiles = 0
    by_lang_tf = Counter()
    cases = {"js": 0, "py": 0, "rs": 0}
    for r in roots:
        base = os.path.join(ROOT, r)
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in SCALE_PRUNE]
            for f in fn:
                e = os.path.splitext(f)[1].lower()
                p = os.path.join(dp, f)
                try:
                    txt = open(p, encoding="utf-8", errors="ignore").read()
                except Exception:
                    txt = ""
                if is_test_file(f):
                    tfiles += 1
                    by_lang_tf[e] += 1
                    if e in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
                        cases["js"] += len(PAT_JS.findall(txt))
                    elif e == ".py":
                        cases["py"] += len(PAT_PY.findall(txt))
                elif e == ".rs":
                    nrs = len(PAT_RS.findall(txt))
                    if nrs:
                        tfiles += 1
                        by_lang_tf[e] += 1
                        cases["rs"] += nrs
    return {
        "scope": "modules+tests+public+tools",
        "by_language_files": dict(bylang_files),
        "by_language_loc": dict(bylang_loc),
        "core_code_files": core_files,
        "core_code_loc": core_loc,
        "core_code_loc_js_only": core_loc - js_family_loc + js_only_loc,
        "js_family_loc": js_family_loc,
        "all_code_files_incl_css_html": all_code_files,
        "all_code_loc_incl_css_html": all_code_loc,
        "test_files_content_aware": tfiles,
        "test_files_by_lang": dict(by_lang_tf),
        "cases_content_aware": cases,
        "cases_content_aware_total": sum(cases.values()),
    }


def main():
    out = {}

    # Metric 1: source LOC / files, 多口径
    scopes = {
        "strict_modules": (["modules"], False, False),
        "core_modules_tests_tools_public_root": (["modules", "tests", "tools", "public"], False, True),
        "product_add_devtooling": (["modules", "tests", "tools", "public", ".opencode", ".eureka"], False, True),
        "broad_add_trae_no_documents": (["modules", "tests", "tools", "public", ".opencode", ".eureka"], False, True),
    }
    m1 = {}
    for name, (roots, skipd, rootfiles) in scopes.items():
        if name == "broad_add_trae_no_documents":
            base = compute_scope(roots, skip_trae_documents=False, include_root_files=rootfiles)
            trae = compute_scope([".trae"], skip_trae_documents=True)
            m1[name] = {
                "files": base["files"] + trae["files"],
                "loc_text": base["loc_text"] + trae["loc_text"],
                "loc_binary": base["loc_binary"] + trae["loc_binary"],
                "by_ext": {k: base["by_ext"].get(k, 0) + trae["by_ext"].get(k, 0)
                           for k in set(base["by_ext"]) | set(trae["by_ext"])},
            }
        else:
            m1[name] = compute_scope(roots, skip_trae_documents=skipd, include_root_files=rootfiles)
    out["metric1_source"] = m1

    # Metric 2: modules 真实目录
    moddir = os.path.join(ROOT, "modules")
    mods = sorted(d for d in os.listdir(moddir)
                  if os.path.isdir(os.path.join(moddir, d))
                  and d not in EXCLUDE_NAMES and not d.startswith(".")
                  )
    out["metric2_modules"] = {"count": len(mods), "dirs": mods}

    # Metric 3: 任务 spec 目录
    trae_specs = os.path.join(ROOT, ".trae", "specs")
    eureka_specs = os.path.join(ROOT, ".eureka", "specs")
    ts = sorted(d for d in os.listdir(trae_specs) if os.path.isdir(os.path.join(trae_specs, d))) if os.path.isdir(trae_specs) else []
    es = sorted(d for d in os.listdir(eureka_specs) if os.path.isdir(os.path.join(eureka_specs, d))) if os.path.isdir(eureka_specs) else []
    out["metric3_specs"] = {
        "trae_specs": len(ts),
        "eureka_specs": len(es),
        "total": len(ts) + len(es),
        "eureka_has_template": "_template" in es,
        "total_excl_template": len(ts) + len([x for x in es if x != "_template"]),
    }

    # Metric 4: 变更档 md 数 (.trae/documents 递归)
    docdir = os.path.join(ROOT, ".trae", "documents")
    md_count = 0
    md_files = 0
    for dp, dn, fn in os.walk(docdir):
        dn[:] = [d for d in dn if d not in {"__pycache__"}]
        for f in fn:
            if f.lower().endswith(".md"):
                md_count += 1
    out["metric4_change_docs_md"] = {"count_recursive_md": md_count}

    # Metric 5: 契约文件
    def files_in(sub):
        p = os.path.join(ROOT, "public", sub)
        res = Counter()
        if os.path.isdir(p):
            for dp, dn, fn in os.walk(p):
                dn[:] = [d for d in dn if d != "__pycache__"]
                for f in fn:
                    res[os.path.splitext(f)[1].lower()] += 1
        return res
    sch = files_in("schema")
    ist = files_in("interface_stub")
    cfg = files_in("config_template")
    out["metric5_contracts"] = {
        "schema": dict(sch),
        "interface_stub": dict(ist),
        "config_template": dict(cfg),
        "total_files_all": sum(sch.values()) + sum(ist.values()) + sum(cfg.values()),
        "total_excl_md": (sum(sch.values()) - sch.get(".md", 0)) + sum(ist.values()) + sum(cfg.values()),
        "total_json_pyi": sch.get(".json", 0) + ist.get(".pyi", 0) + cfg.get(".json", 0),
    }

    # Metric 6: Skill 数（含 SKILL.md 的目录）
    skill_dirs = {}
    for base in [".opencode/skills", ".eureka/skills"]:
        p = os.path.join(ROOT, base)
        names = []
        if os.path.isdir(p):
            for d in os.listdir(p):
                if os.path.isdir(os.path.join(p, d)) and os.path.isfile(os.path.join(p, d, "SKILL.md")):
                    names.append(d)
        skill_dirs[base] = sorted(names)
    all_names = skill_dirs[".opencode/skills"] + skill_dirs[".eureka/skills"]
    out["metric6_skills"] = {
        "opencode_skills": len(skill_dirs[".opencode/skills"]),
        "eureka_skills": len(skill_dirs[".eureka/skills"]),
        "total_dirs": len(all_names),
        "unique_names": len(set(all_names)),
    }

    # Metric 7 & 8: 测试文件 / 用例，多口径
    test_scopes = {
        "modules": (["modules"], False, False),
        "modules_tests": (["modules", "tests"], False, False),
        "product": (["modules", "tests", "tools", "public", ".opencode", ".eureka"], False, True),
    }
    m78 = {}
    for name, (roots, skipd, rootfiles) in test_scopes.items():
        if name == "product":
            base = scan_tests(roots, skip_trae_documents=False, include_root_files=rootfiles)
            trae = scan_tests([".trae"], skip_trae_documents=True)
            combined_top = dict(base["test_files_by_top"])
            for k, v in trae["test_files_by_top"].items():
                combined_top[k] = combined_top.get(k, 0) + v
            m78[name] = {
                "test_files": base["test_files"] + trae["test_files"],
                "test_files_by_top": combined_top,
                "cases_method1_total": base["cases_method1_total"] + trae["cases_method1_total"],
                "cases_method2_total": base["cases_method2_total"] + trae["cases_method2_total"],
                "cases_method1": {k: base["cases_method1"][k] + trae["cases_method1"][k] for k in ("js", "py", "rs")},
                "cases_method2": {k: base["cases_method2"][k] + trae["cases_method2"][k] for k in ("js", "py", "rs")},
            }
        else:
            m78[name] = scan_tests(roots, skip_trae_documents=skipd, include_root_files=rootfiles)
    out["metric78_tests"] = m78

    # Metric 9: 活测/证据目录（口径：test_reports 顶层批次/运行目录 + evidence 目录）
    tr = os.path.join(ROOT, "test_reports")
    INFRA = {".pytest_cache", "__pycache__", "_harness", "lib", "logs", "instances", "runs"}
    tr_dirs = sorted(d for d in os.listdir(tr) if os.path.isdir(os.path.join(tr, d))) if os.path.isdir(tr) else []
    tr_run_dirs = [d for d in tr_dirs if d not in INFRA and not d.startswith("_cleanup")]
    tr_cleanup = [d for d in tr_dirs if d.startswith("_cleanup")]
    # evidence-named dirs (basename == evidence) across product excluding vendor/test_reports snapshots
    ev_names = 0
    ev_top = Counter()
    for dp, dn, fn in os.walk(ROOT):
        rel = os.path.relpath(dp, ROOT)
        top = rel.split(os.sep)[0] if rel != "." else "."
        dn[:] = [d for d in dn if d not in EXCLUDE_NAMES]
        if top in VENDOR or top in {"test_reports"}:
            dn[:] = []
            continue
        if os.path.basename(dp) == "evidence":
            ev_names += 1
            ev_top[top] += 1
    out["metric9_livetest_evidence"] = {
        "test_reports_top_dirs_all": len(tr_dirs),
        "test_reports_run_dirs": len(tr_run_dirs),
        "test_reports_cleanup_dirs": len(tr_cleanup),
        "test_reports_total_files": sum(len(fn) for _, _, fn in os.walk(tr)) if os.path.isdir(tr) else 0,
        "evidence_named_dirs_excl_vendor_test_reports": ev_names,
        "evidence_named_by_top": dict(ev_top),
    }

    # Metric 10: 交叉核对（LOC text vs binary；用例 method1 vs method2）
    cross = {}
    for k, v in m1.items():
        diff = abs(v["loc_text"] - v["loc_binary"])
        cross[f"loc_{k}"] = {
            "loc_text": v["loc_text"],
            "loc_binary": v["loc_binary"],
            "abs_diff": diff,
            "agree": diff == 0,
            "pct_diff": round(diff / v["loc_binary"] * 100, 4) if v["loc_binary"] else 0.0,
        }
    for k, v in m78.items():
        d = abs(v["cases_method1_total"] - v["cases_method2_total"])
        cross[f"cases_{k}"] = {
            "method1": v["cases_method1_total"],
            "method2": v["cases_method2_total"],
            "abs_diff": d,
            "agree": d == 0,
        }
    out["metric10_crosscheck"] = cross

    # 按 scale.json rubric 口径的复算（供逐项比对）
    out["scale_rubric"] = compute_scale_rubric()

    return {"root": ROOT, "metrics": out}


if __name__ == "__main__":
    res = main()
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_out.json")
    with open(outp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print(json.dumps(res["metrics"], ensure_ascii=False, indent=2))
    print("\n[saved]", outp)
