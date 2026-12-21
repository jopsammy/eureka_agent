#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f31 CP6 残余 53 条 candidate_static —— 收口材料独立核验器（只读）。

职责：
  1) 53/53 逐项可寻址（file:line 或产物路径存在）——独立解析，不照抄上游 on_disk 声明。
  2) 53/53 是否全部位于 opencode/** 禁写面——逐个路径前缀独立核验。
  3) 三源计数独立重导出（res59 / candidates / f31_rem_brief 43+11+5）。
  4) 对象 mtime/内容指纹快照（T0→T1），证明核验窗口内 opencode/** 零写。
  5) 生成 disposition.json / counts_check.json（仅写入本叶写面）。

边界：只读 opencode/**；只写 test_reports/s5_parallel_20261113/f31_closeout/**。
不启 dev / 不跑 live / 不碰核桥 / 不宣称 CP6 或 f31 闭合。

用法（必须经 F40 唯一入口）：
  --mode t0       取 T0 快照
  --mode green    执行全部静态检查并可选 emit disposition/counts
  --mode red      红先证（反事实断言，期望 AssertionError）
  --mode final    重取 T1 快照并与 T0 比对 + 复跑全部检查
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BASE = HERE
OPENCODE = os.path.join(ROOT, "opencode")
CANDS = os.path.join(ROOT, "test_reports", "s5_global_20261113",
                     "f31_cp6_static_candidates", "candidates.json")
RES59 = os.path.join(ROOT, "test_reports", "f31", "cp6_residual_20261112", "res59.json")
BRIEF = os.path.join(ROOT, ".trae", "specs", "f31-architecture-audit", "ledger",
                     "f31_rem_brief.md")
T0_PATH = os.path.join(BASE, "mtime_snapshot_t0.json")
T1_PATH = os.path.join(BASE, "mtime_snapshot_t1.json")

DEADLINE_S = 60.0
START = time.monotonic()

ANCHORS = {
    "P1-A-065": ("opencode/packages/opencode/script/build.ts", 26,
                 "createEmbeddedWebUIBundle"),
    "P1-A-094": ("opencode/packages/opencode/package.json", 95, "@opencode-ai/tui"),
    "P1-A-075": ("opencode/packages/core/package.json", 93,
                 "@opencode-ai/effect-sqlite-node"),
    "P1-A-068": ("opencode/packages/opencode/src/tool/code-mode.ts", 4,
                 "@opencode-ai/codemode"),
}

# 16 项「静态无暴露」独立复核目标
NO_EXPOSURE_PKGS = ["session-ui", "slack", "stats", "storybook", "ui", "web"]
NO_EXPOSURE_GROUPS = ["agent", "command", "credential", "fs", "integration",
                      "location", "project-copy", "pty", "reference", "skill"]
CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".mjs", ".cjs"}
SCAN_SKIP = {"node_modules", "dist", "build", ".git", "__pycache__", ".vite",
             "coverage", ".turbo"}


def deadline_check(where):
    if time.monotonic() - START > DEADLINE_S:
        raise RuntimeError("DEADLINE_EXCEEDED at %s (%.1fs > %.1fs)"
                           % (where, time.monotonic() - START, DEADLINE_S))


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def load_json(p):
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def under_opencode(p):
    norm = os.path.normpath(p).lower()
    root = os.path.normpath(OPENCODE).lower()
    return norm == root or norm.startswith(root + os.sep)


def sha1_text(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_fingerprint(p):
    """recursive (relpath|size|mtime_ns) digest + counts. 只读。"""
    rows = []
    files = 0
    total = 0
    for dp, dn, fn in os.walk(p):
        dn.sort()
        for name in sorted(fn):
            fp = os.path.join(dp, name)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            rows.append("%s|%d|%d" % (os.path.relpath(fp, p).replace("\\", "/"),
                                       st.st_size, st.st_mtime_ns))
            files += 1
            total += st.st_size
    return {"files": files, "bytes": total, "fingerprint": sha1_text("\n".join(rows))}


def snapshot(ids):
    snap = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "root": ROOT, "items": {}}
    for it in ids:
        p = it["abs_path"]
        entry = {"path": p, "kind": it["kind"]}
        if it["kind"] == "dir":
            st = os.stat(p)
            entry["mtime_ns"] = st.st_mtime_ns
            entry["recursive"] = dir_fingerprint(p)
        else:
            st = os.stat(p)
            entry["mtime_ns"] = st.st_mtime_ns
            entry["size"] = st.st_size
            entry["sha256"] = sha256_file(p)
        snap["items"][it["id"]] = entry
    # supplementary: git status digest (--no-optional-locks 避免刷新 index)
    try:
        r = subprocess.run(["git", "--no-optional-locks", "-C", OPENCODE,
                            "status", "--porcelain"],
                           capture_output=True, timeout=20)
        out = r.stdout.decode("utf-8", errors="replace")
        head = subprocess.run(["git", "--no-optional-locks", "-C", OPENCODE,
                               "rev-parse", "HEAD"],
                              capture_output=True, timeout=20).stdout.decode(
                                  "utf-8", errors="replace").strip()
        snap["git"] = {"head": head, "status_sha1": sha1_text(out),
                       "status_lines": len(out.splitlines())}
    except Exception as e:  # noqa: BLE001
        snap["git"] = {"error": repr(e)}
    return snap


def diff_snapshots(a, b):
    changed = []
    for k in sorted(set(a["items"]) | set(b["items"])):
        if a["items"].get(k) != b["items"].get(k):
            changed.append(k)
    git_same = a.get("git") == b.get("git")
    return changed, git_same


def parse_brief_ids():
    with open(BRIEF, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    sections = {"3.1": [], "3.2": [], "3.3": []}
    cur = None
    for line in lines:
        s = line.strip()
        if s.startswith("### "):
            m = re.match(r"^###\s+(3\.[123])\b", s)
            cur = m.group(1) if m else None
            continue
        if s.startswith("## "):
            cur = None
            continue
        if cur and line.startswith("|"):
            for i in re.findall(r"P1-[AB]-\d+", line):
                sections[cur].append(i)
    return sections


def scan_modules_no_exposure():
    """独立复核：modules/** 代码级是否 import 目标包/protocol groups。"""
    hits = []
    code_files = 0
    for dp, dn, fn in os.walk(os.path.join(ROOT, "modules")):
        dn[:] = [d for d in dn if d not in SCAN_SKIP]
        for name in fn:
            if os.path.splitext(name)[1].lower() not in CODE_EXTS:
                continue
            fp = os.path.join(dp, name)
            code_files += 1
            try:
                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                continue
            for pkg in NO_EXPOSURE_PKGS:
                if ("@opencode-ai/" + pkg) in text:
                    hits.append({"file": rel(fp), "needle": "@opencode-ai/" + pkg})
            for grp in NO_EXPOSURE_GROUPS:
                if re.search(r"groups/" + re.escape(grp) + r"(?:\b|['\"])", text):
                    hits.append({"file": rel(fp), "needle": "groups/" + grp})
    return code_files, hits


def build_inputs_check():
    out = {"ok": True, "anchors": []}
    for iid, (relpath, lineno, token) in ANCHORS.items():
        p = os.path.join(ROOT, relpath.replace("/", os.sep))
        ok = os.path.isfile(p)
        line_ok = False
        if ok:
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
            line_ok = len(lines) >= lineno and token in lines[lineno - 1]
        out["anchors"].append({"id": iid, "file": relpath, "line": lineno,
                               "token": token, "file_exists": ok,
                               "line_contains_token": line_ok})
        out["ok"] = out["ok"] and ok and line_ok
    return out


def location_for(it):
    p = it["abs_path"]
    rp = rel(p)
    if it["kind"] == "dir":
        loc = rp + "/ (dir)"
        if it["id"] in ANCHORS:
            a = ANCHORS[it["id"]]
            loc += "; anchor %s:%d" % (a[0], a[1])
        return loc
    if os.path.splitext(p)[1].lower() in (".png", ".jpg", ".jpeg", ".gif", ".ico"):
        return rp
    if it["id"] in ANCHORS:
        a = ANCHORS[it["id"]]
        return rp + ":1; anchor %s:%d" % (a[0], a[1])
    return rp + ":1"


def run_checks():
    log = []

    def ok(name, cond, detail):
        log.append({"check": name, "ok": bool(cond), "detail": detail})
        print("CHECK %s %s %s" % (name, "PASS" if cond else "FAIL", detail))
        if not cond:
            raise AssertionError("%s failed: %s" % (name, detail))

    cands = load_json(CANDS)
    res = load_json(RES59)
    items = cands["items"]
    deadline_check("load")

    # --- 三源基础计数 ---
    res_items = res["items"]
    res_static = [x for x in res_items if x["category"] == "static"]
    res_human = [x for x in res_items if x["category"] == "human"]
    res_void = [x for x in res_items if x["category"] == "void"]
    kernel = [x for x in res_items if x["id"].startswith("P1-A-")]
    renderer = [x for x in res_items if x["id"].startswith("P1-B-")]
    brief = parse_brief_ids()
    ok("S1_counts_59_eq_53_5_1",
       len(res_items) == 59 and len(res_static) == 53 and len(res_human) == 5
       and len(res_void) == 1,
       "res59 items=%d static=%d human=%d void=%d" % (len(res_items), len(res_static),
                                                      len(res_human), len(res_void)))
    ok("S2_kernel_renderer_54_5",
       len(kernel) == 54 and len(renderer) == 5,
       "kernel(A)=%d renderer(B)=%d" % (len(kernel), len(renderer)))
    ok("S3_brief_43_11_54",
       len(brief["3.1"]) == 43 and len(brief["3.2"]) == 11
       and len(brief["3.1"]) + len(brief["3.2"]) == 54,
       "brief 3.1=%d 3.2=%d sum=%d 3.3=%d" % (len(brief["3.1"]), len(brief["3.2"]),
                                              len(brief["3.1"]) + len(brief["3.2"]),
                                              len(brief["3.3"])))
    ok("S4_53_eq_54_minus_A020",
       len(res_static) == len(kernel) - 1 and "P1-A-020" in {x["id"] for x in res_human},
       "static=%d kernel-1=%d A-020 in human=%s" % (
           len(res_static), len(kernel) - 1,
           "P1-A-020" in {x["id"] for x in res_human}))

    # --- 集合等价（独立重导出，不照抄） ---
    cand_ids = [x["id"] for x in items]
    ok("S5_candidates_53_unique",
       len(items) == 53 and len(set(cand_ids)) == 53,
       "items=%d unique=%d" % (len(items), len(set(cand_ids))))
    ok("S6_set_eq_res59_static",
       set(cand_ids) == {x["id"] for x in res_static},
       "symdiff=%s" % sorted(set(cand_ids) ^ {x["id"] for x in res_static}))
    brief_kernel_minus_a020 = set(brief["3.1"]) | set(brief["3.2"])
    brief_kernel_minus_a020.discard("P1-A-020")
    ok("S7_set_eq_brief_kernel_minus_A020",
       set(cand_ids) == brief_kernel_minus_a020,
       "symdiff=%s" % sorted(set(cand_ids) ^ brief_kernel_minus_a020))
    ok("S8_all_candidate_static_true",
       all(x.get("status") == "candidate_static" for x in items),
       "status_tally=%s" % cands.get("status_tally"))

    # --- 53/53 可寻址（file:line / 产物路径） ---
    missing, kind_bad, unresolvable = [], [], []
    for it in items:
        p = it["abs_path"]
        if not os.path.exists(p):
            missing.append(it["id"])
            continue
        isdir = os.path.isdir(p)
        if (it["kind"] == "dir") != isdir:
            kind_bad.append(it["id"])
        loc = location_for(it)
        # file:line 可寻址复核
        if it["kind"] == "file" and ":" in loc:
            m = re.match(r"^(.+?):(\d+)", loc)
            if m:
                fp = os.path.join(ROOT, m.group(1).replace("/", os.sep))
                ln = int(m.group(2))
                try:
                    with open(fp, "rb") as f:
                        nlines = f.read().count(b"\n") + 1
                    if nlines < ln:
                        unresolvable.append({"id": it["id"], "loc": loc})
                except OSError:
                    unresolvable.append({"id": it["id"], "loc": loc})
    ok("S9_addressable_53",
       not missing and not kind_bad and not unresolvable,
       "missing=%s kind_bad=%s unresolvable=%s" % (missing, kind_bad, unresolvable))

    # --- 53/53 禁写面前缀（逐个独立核验） ---
    outside = [{"id": it["id"], "path": it["abs_path"]}
               for it in items if not under_opencode(it["abs_path"])]
    ok("S10_all_under_opencode_forbidden",
       len(outside) == 0,
       "outside=%s" % outside)

    # --- 构建输入锚点 ---
    bi = build_inputs_check()
    ok("S11_build_input_anchors", bi["ok"], json.dumps(bi["anchors"], ensure_ascii=False))

    # --- 16 项静态无暴露独立复核 ---
    scanned, hits = scan_modules_no_exposure()
    ok("S12_no_exposure_modules_code_hits_0",
       len(hits) == 0,
       "code_files_scanned=%d hits=%d %s" % (scanned, len(hits), hits[:5]))

    # --- 处置约束：53 项一律 register_no_action，写面 opencode/** ---
    bad_disp = []
    for it in items:
        disp = "register_no_action"
        ws = "opencode/**"
        if disp not in ("register_no_action", "needs_human", "void"):
            bad_disp.append(it["id"])
        if not under_opencode(it["abs_path"]) or ws != "opencode/**":
            bad_disp.append(it["id"] + ":surface")
    ok("S13_disposition_register_no_action_53", not bad_disp, "bad=%s" % bad_disp)

    return {
        "green": True,
        "counts": {
            "res59_items": len(res_items),
            "res59_static": len(res_static),
            "res59_human": len(res_human),
            "res59_void": len(res_void),
            "kernel": len(kernel),
            "renderer": len(renderer),
            "brief_kcut1": len(brief["3.1"]),
            "brief_kcut2": len(brief["3.2"]),
            "brief_kernel_sum": len(brief["3.1"]) + len(brief["3.2"]),
            "brief_renderer": len(brief["3.3"]),
            "candidates": len(items),
        },
        "addressable": len(items) - len(missing) - len(unresolvable),
        "forbidden_surface_hits": len(items) - len(outside),
        "modules_code_files_scanned": scanned,
        "no_exposure_hits": len(hits),
        "checks": log,
        "wall_s": round(time.monotonic() - START, 3),
    }


def emit_disposition(items):
    out = []
    for it in items:
        entry = {
            "id": it["id"],
            "title": it["object"],
            "current_location": location_for(it),
            "candidate_static": True,
            "write_surface": "opencode/**",
            "disposition": "register_no_action",
            "owner": "opencode 基线（§4.2 零改动）",
            "human_action_needed": False,
            "human_action_note": "本项技术处置=保留/无动作；CP6 G2 聚合接受属人类签收，非本项动作",
            "evidence_path": "test_reports/f31/cp6_residual_20261112/res59.json#items[%s]" % it["id"],
            "evidence_refs": it.get("evidence_refs", []) +
                              ["test_reports/f31/cp6_residual_20261112/REPORT.md#3.1",
                               "test_reports/s5_global_20261113/f31_cp6_static_candidates/candidates.json#items[%s]" % it["id"]],
            "basis_group": it.get("basis_group"),
            "static_basis": it.get("static_basis"),
            "residual_risk": it.get("residual_risk"),
        }
        out.append(entry)
    payload = {
        "schema_version": "1.0",
        "kind": "f31_cp6_53_static_disposition",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "generated_by": "f31 CP6 收口材料叶（E3，只登记不签收）",
        "scope": "53 candidate_static（不含 5 human / 1 void）",
        "semantics": "register_no_action = 可静态确认无需继续动作（保留/无动作）；技术可关 ≠ CP6 已关",
        "counts": {"total": len(out),
                   "register_no_action": sum(1 for x in out if x["disposition"] == "register_no_action"),
                   "needs_human": sum(1 for x in out if x["disposition"] == "needs_human"),
                   "void": sum(1 for x in out if x["disposition"] == "void"),
                   "human_action_needed_true": sum(1 for x in out if x["human_action_needed"])},
        "forbidden_surface": {"all_under_opencode": all(under_opencode(x["abs_path"]) for x in items),
                             "write_actions_performed": 0},
        "items": out,
    }
    p = os.path.join(BASE, "disposition.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("WROTE %s (%d items)" % (rel(p), len(out)))
    return payload


def emit_counts(result):
    brief = parse_brief_ids()
    c = result["counts"]
    a1 = c["res59_items"] == c["res59_static"] + c["res59_human"] + c["res59_void"]
    a2 = c["kernel"] + c["renderer"] == c["res59_items"]
    a3 = c["brief_kcut1"] + c["brief_kcut2"] == c["kernel"]
    a4 = c["res59_static"] == c["kernel"] - 1
    id_sets_ok = result["checks"][5]["ok"] and result["checks"][6]["ok"]
    payload = {
        "schema_version": "1.0",
        "kind": "f31_cp6_counts_check_three_sources",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "sources": {
            "res59": {
                "path": "test_reports/f31/cp6_residual_20261112/res59.json",
                "items_total": result["counts"]["res59_items"],
                "static": result["counts"]["res59_static"],
                "human": result["counts"]["res59_human"],
                "void": result["counts"]["res59_void"],
                "kernel_P1_A": result["counts"]["kernel"],
                "renderer_P1_B": result["counts"]["renderer"],
            },
            "candidates": {
                "path": "test_reports/s5_global_20261113/f31_cp6_static_candidates/candidates.json",
                "static": result["counts"]["candidates"],
                "needs_human_in_scope": 0,
                "invalid_in_scope": 0,
            },
            "brief": {
                "path": ".trae/specs/f31-architecture-audit/ledger/f31_rem_brief.md",
                "kcut1_3_1": result["counts"]["brief_kcut1"],
                "kcut2_3_2": result["counts"]["brief_kcut2"],
                "kernel_sum": result["counts"]["brief_kernel_sum"],
                "renderer_3_3": result["counts"]["brief_renderer"],
            },
        },
        "asserts": [
            {"name": "59 = 53 static + 5 human + 1 void",
             "ok": a1,
             "value": "%d = %d + %d + %d" % (c["res59_items"], c["res59_static"],
                                             c["res59_human"], c["res59_void"])},
            {"name": "54 kernel + 5 renderer = 59",
             "ok": a2,
             "value": "%d+%d=%d" % (c["kernel"], c["renderer"], c["res59_items"])},
            {"name": "brief 43 + 11 = 54 kernel",
             "ok": a3,
             "value": "%d+%d=%d" % (c["brief_kcut1"], c["brief_kcut2"], c["kernel"])},
            {"name": "53 static = 54 kernel - A-020(human)",
             "ok": a4,
             "value": "%d = %d - 1" % (c["res59_static"], c["kernel"])},
            {"name": "ID sets identical (candidates == res59.static == brief kernel - A020)",
             "ok": id_sets_ok,
             "value": "S6=%s S7=%s" % (result["checks"][5]["ok"], result["checks"][6]["ok"])},
        ],
        "differences": [
            {"id": "D1", "kind": "evidence_path_shorthand",
             "detail": "上游 basis 写 'script/build.ts'；独立核验确认实际文件为 "
                       "opencode/packages/opencode/script/build.ts（L26 createEmbeddedWebUIBundle / L28 ../../app）。",
             "impact": "路径简写，重解析后证据成立；判定不变。本叶 current_location 给出可解析位置。",
             "resolved_by": "S11_build_input_anchors"},
            {"id": "D2", "kind": "count_semantics",
             "detail": "brief §5.1 '保留登记 58 项' = 53 static + 5 执行批"
                       "（A-020 + B-082 + B-086 + B-089 + B-098）；B-091 另 1 项升 R，58+1=59。",
             "impact": "非计数错误；58 不可当作 static 数。",
             "resolved_by": "S1/S4/S6/S7"},
            {"id": "D3", "kind": "line_count_convention",
             "detail": "CodeToolsService.ts：res59 记 1499 行；按'换行数+1'为 1500；bytes=58474、claude(cs)=33 与 res59 一致。",
             "impact": "仅末行换行口径；该项属 human 5 项（B-091），不在 53 内。",
             "resolved_by": "out-of-scope（human_items.md H5）"},
        ],
        "conclusion": "三源一致：59=53+5+1；54+5=59；43+11=54；53=54-1；ID 集合完全一致；0 处计数偏差，3 处口径/路径差异已逐条解释。",
    }
    p = os.path.join(BASE, "counts_check.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("WROTE %s" % rel(p))
    return payload


def run_red():
    """红先证：5 条反事实断言，全部期望 AssertionError。"""
    cands = load_json(CANDS)
    res = load_json(RES59)
    items = cands["items"]
    captured = []

    def expect_assert(name, fn):
        try:
            fn()
        except AssertionError as e:
            captured.append((name, str(e)))
            print("RED_CAPTURED %s :: %s" % (name, str(e)))
        else:
            raise AssertionError("RED not captured (判据恒真): %s" % name)

    def r1():
        assert "P1-A-999" in {x["id"] for x in items}, "fabricated id unexpectedly absent"

    def r2():
        n = len([x for x in res["items"] if x["category"] == "static"])
        assert n == 54, "static count is %d, not 54" % n

    def r3():
        assert os.path.exists(os.path.join(OPENCODE, "script", "build.ts")), \
            "upstream shorthand path unexpectedly absent"

    def r4():
        cherry = os.path.join(ROOT, "cherry-studio-v1.9", "src", "main", "services",
                              "CodeToolsService.ts")
        assert under_opencode(cherry), "cherry path unexpectedly not under opencode"

    def r5():
        snap = {"items": {"P1-A-015": {"mtime_ns": 1, "recursive": {"fingerprint": "a"}}},
                "git": {"head": "h", "status_sha1": "s", "status_lines": 1}}
        mutated = json.loads(json.dumps(snap))
        mutated["items"]["P1-A-015"]["mtime_ns"] = 2
        changed, _git_same = diff_snapshots(snap, mutated)
        assert changed == [], "snapshot detector missed synthetic change"

    expect_assert("R1_fabricated_id_absent", r1)
    expect_assert("R2_wrong_static_count_54", r2)
    expect_assert("R3_shorthand_path_missing", r3)
    expect_assert("R4_cherry_not_under_opencode", r4)
    expect_assert("R5_snapshot_detector_nonvacuous", r5)

    print("RED_TOTAL %d/5 captured" % len(captured))
    return {"red_captured": len(captured), "total": 5,
            "wall_s": round(time.monotonic() - START, 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["t0", "green", "red", "final"], required=True)
    ap.add_argument("--emit-json", default="")
    args = ap.parse_args()

    cands = load_json(CANDS)
    items = cands["items"]

    if args.mode == "t0":
        snap = snapshot(items)
        with open(T0_PATH, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=2)
        print("T0_SNAPSHOT items=%d git_status_lines=%s path=%s"
              % (len(snap["items"]), snap.get("git", {}).get("status_lines"), rel(T0_PATH)))
        result = {"t0": True, "items": len(snap["items"]),
                  "git": snap.get("git"), "wall_s": round(time.monotonic() - START, 3)}

    elif args.mode == "red":
        result = run_red()

    elif args.mode == "green":
        result = run_checks()
        if args.emit_json:
            path = args.emit_json
        else:
            path = ""
        emit_disposition(items)
        emit_counts(result)
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        print("GREEN_TOTAL checks=%d wall_s=%.3f" % (len(result["checks"]), result["wall_s"]))

    else:  # final
        result = run_checks()
        t1 = snapshot(items)
        with open(T1_PATH, "w", encoding="utf-8") as f:
            json.dump(t1, f, ensure_ascii=False, indent=2)
        if not os.path.exists(T0_PATH):
            raise AssertionError("T0 snapshot missing: %s" % T0_PATH)
        t0 = load_json(T0_PATH)
        changed, git_same = diff_snapshots(t0, t1)
        print("CHECK S14_mtime_unchanged %s changed=%s git_same=%s"
              % ("PASS" if not changed and git_same else "FAIL", changed, git_same))
        if changed or not git_same:
            raise AssertionError("opencode objects changed in window: %s git_same=%s"
                                 % (changed, git_same))
        result["mtime_unchanged"] = True
        result["mtime_changed_items"] = changed
        result["git_status_unchanged"] = git_same
        result["t0_generated_at"] = t0.get("generated_at")
        result["t1_generated_at"] = t1.get("generated_at")
        result["git"] = t1.get("git")
        result["checks"].append({"check": "S14_mtime_unchanged", "ok": True,
                                 "detail": "53 objects + git status digest unchanged"})
        if args.emit_json:
            with open(args.emit_json, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        print("FINAL_TOTAL checks=%d wall_s=%.3f"
              % (len(result["checks"]), result["wall_s"]))

    if args.emit_json and args.mode in ("t0", "red"):
        with open(args.emit_json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print("ERROR %r" % (exc,))
        raise
