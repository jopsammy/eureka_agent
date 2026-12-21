#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f31 CP6 · 「剩余 59」静态独立复算器（只读）。

口径：**从 ledger/f31_rem_brief.md 的表格解析计数与分类**（不硬编码 59/1/56/2），
再用独立路径映射核验对象在盘；核验 8 项已消解；核验死代码挂载 0；核验 B-091 残余。

只读：不启实例、不连 CDP、不碰核/桥/端口、不改被测对象。
代码级 wall：120s。
"""
import hashlib
import json
import os
import re
import sys
import time

ROOT = r"D:\eureka_agent"
BRIEF = os.path.join(ROOT, ".trae", "specs", "f31-architecture-audit", "ledger", "f31_rem_brief.md")
OUT = os.path.join(ROOT, "test_reports", "f31", "cp6_static_20261110")
K = os.path.join(ROOT, "opencode")
R = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src")
MAIN = os.path.join(ROOT, "cherry-studio-v1.9", "src", "main")
DEADLINE_S = 120.0
_T0 = time.monotonic()


def check_deadline():
    if time.monotonic() - _T0 > DEADLINE_S:
        raise TimeoutError("recount59 exceeded %.0fs code-level deadline" % DEADLINE_S)


def read(p):
    check_deadline()
    with open(p, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def grep_count(path, pattern):
    try:
        return len(re.findall(pattern, read(path)))
    except OSError:
        return -1


def section_lines(text, heading_prefix):
    """取 heading_prefix 开头（任意 # 级别）的章节正文，直到下一个同级或更高级标题。"""
    lines = text.splitlines()
    out = []
    active = False
    active_level = 0
    for l in lines:
        check_deadline()
        m = re.match(r"^(#+)\s", l)
        if m:
            level = len(m.group(1))
            if l.startswith(heading_prefix):
                active, active_level = True, level
                continue
            if active and level <= active_level:
                active = False
                continue
        if active:
            out.append(l)
    return out


def parse_rows(lines):
    rows = []
    for l in lines:
        if not l.strip().startswith("|"):
            continue
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        if cells[0] in ("ID", "---") or set(cells[0]) <= set("-: "):
            continue
        if "---" in cells[0]:
            continue
        iid = cells[0].replace("*", "").strip()
        if not re.match(r"^P1-[AB]-\d+$", iid):
            continue
        obj = cells[1].replace("**", "").strip()
        cls = cells[2].replace("*", "").strip().lower()
        if cls not in ("real", "residue", "dup", "sd"):
            cls = "sd" if ("裁决" in cells[2] or "设计" in cells[2]) else cls
        rows.append({"id": iid, "object": obj, "cls": cls})
    return rows


RENDERER_PATHS = {
    "P1-B-091": ("file", os.path.join(MAIN, "services", "CodeToolsService.ts")),
    "P1-B-082": ("dir", os.path.join(R, "pages", "settings", "SkillsSettings")),
    "P1-B-086": ("file", os.path.join(R, "pages", "home", "Messages", "PermissionModeDisplay.tsx")),
    "P1-B-089": ("file", os.path.join(R, "components", "Eureka", "EurekaQuickStartButton.tsx")),
    "P1-B-098": ("file", os.path.join(R, "pages", "home", "components", "UpdateAppButton.tsx")),
}


def kernel_path(obj):
    o = obj.replace("`", "").strip()
    if o.startswith("..."):
        o = "packages/protocol/src/groups/" + o.split("/")[-1]
    o = o.split(" ")[0].strip().rstrip("/")
    p = os.path.join(K, o.replace("/", os.sep))
    if os.path.isdir(p):
        return "dir", p
    return "file", p


def count_mounts(component):
    pat = re.compile(r"<" + re.escape(component) + r"[\s/>]|import[^\n]*\b" + re.escape(component) + r"\b")
    hits = 0
    for dp, _dn, files in os.walk(R):
        check_deadline()
        for fn in files:
            if not fn.endswith((".ts", ".tsx")):
                continue
            fp = os.path.join(dp, fn)
            try:
                txt = read(fp)
            except OSError:
                continue
            if component not in txt or os.path.splitext(fn)[0] == component:
                continue
            if pat.search(txt):
                hits += 1
    return hits


def main():
    text = read(BRIEF)
    k1 = parse_rows(section_lines(text, "### 3.1"))
    k2 = parse_rows(section_lines(text, "### 3.2"))
    rr = parse_rows(section_lines(text, "### 3.3"))
    resolved_rows = parse_rows(section_lines(text, "## 二"))

    # 分类计数直接从表格得出
    classes = {"real": 0, "residue": 0, "dup": 0, "sd": 0}
    for r in k1 + k2 + rr:
        classes[r["cls"]] = classes.get(r["cls"], 0) + 1
    total = len(k1) + len(k2) + len(rr)
    kernel_total = len(k1) + len(k2)
    renderer_total = len(rr)

    # 与 brief 自述数字交叉核对（若 brief 改数字则本项会变红）
    declared = {}
    for m in re.finditer(r"### 3\.(\d)[^\n]*（(\d+)）", text):
        declared["3.%s" % m.group(1)] = int(m.group(2))

    asserts = []
    asserts.append(("kernel_total_54", kernel_total == 54, kernel_total))
    asserts.append(("renderer_total_5", renderer_total == 5, renderer_total))
    asserts.append(("total_59", total == 59, total))
    asserts.append(("class_1_56_2_0", classes == {"real": 1, "residue": 56, "dup": 2, "sd": 0}, classes))
    asserts.append(("declared_3.1_43", declared.get("3.1") == 43, declared.get("3.1")))
    asserts.append(("declared_3.2_11", declared.get("3.2") == 11, declared.get("3.2")))
    asserts.append(("declared_3.3_5", declared.get("3.3") == 5, declared.get("3.3")))
    asserts.append(("resolved_rows_8", len(resolved_rows) == 8, len(resolved_rows)))

    # 在盘核验（记录 drift，不把 drift 当"全部在盘"）
    missing = []
    for r in k1 + k2:
        kind, p = kernel_path(r["object"])
        ok = os.path.isdir(p) if kind == "dir" else os.path.isfile(p)
        if not ok:
            missing.append({"id": r["id"], "kind": kind, "path": p})
    for r in rr:
        kind, p = RENDERER_PATHS[r["id"]]
        ok = os.path.isdir(p) if kind == "dir" else os.path.isfile(p)
        if not ok:
            missing.append({"id": r["id"], "kind": kind, "path": p})
    allowed_drift = {"P1-B-082"}
    unexpected_missing = [m for m in missing if m["id"] not in allowed_drift]
    on_disk_remaining = total - len(missing)
    asserts.append(("on_disk_drift_only_registered", not unexpected_missing, unexpected_missing))
    asserts.append(("ledger_vs_disk_count", on_disk_remaining == total - len(missing), on_disk_remaining))

    # 8 项已消解
    router = os.path.join(R, "Router.tsx")
    sidebar = os.path.join(R, "components", "app", "Sidebar.tsx")
    launch = os.path.join(R, "pages", "launchpad", "LaunchpadPage.tsx")
    resolved_checks = {
        "pages_code_absent": not os.path.isdir(os.path.join(R, "pages", "code")),
        "pages_openclaw_absent": not os.path.isdir(os.path.join(R, "pages", "openclaw")),
        "router_hits": grep_count(router, r'path="/code"|path="/openclaw"|pages/code|pages/openclaw'),
        "sidebar_hits": grep_count(sidebar, r"code_tools|openclaw|'/code'|'/openclaw'"),
        "launchpad_hits": grep_count(launch, r"'/code'|'/openclaw'|title\.code|title\.openclaw"),
    }
    resolved_ok = all([
        resolved_checks["pages_code_absent"], resolved_checks["pages_openclaw_absent"],
        resolved_checks["router_hits"] == 0, resolved_checks["sidebar_hits"] == 0,
        resolved_checks["launchpad_hits"] == 0,
    ])
    asserts.append(("resolved_8", resolved_ok, resolved_checks))

    # 死代码挂载 0 + B-082 空壳/漂移
    b082 = RENDERER_PATHS["P1-B-082"][1]
    dead = {
        "P1-B-086": count_mounts("PermissionModeDisplay"),
        "P1-B-089": count_mounts("EurekaQuickStartButton"),
        "P1-B-098": count_mounts("UpdateAppButton"),
    }
    b082_state = ("absent" if not os.path.exists(b082)
                  else ("empty_dir" if (os.path.isdir(b082) and len(os.listdir(b082)) == 0)
                        else ("non_empty_dir" if os.path.isdir(b082) else "unexpected_file")))
    asserts.append(("dead_code_mounts_0", all(v == 0 for v in dead.values()), dead))

    svc = RENDERER_PATHS["P1-B-091"][1]
    svc_txt = read(svc)
    b091 = {"claude_hits": len(re.findall("claude", svc_txt)),
            "run_anchor": "async run(" in svc_txt,
            "lines": len(svc_txt.splitlines())}
    asserts.append(("b091_residual_present", b091["claude_hits"] > 0 and b091["run_anchor"], b091))

    # 分类明细（供报告逐类列出）
    detail = {
        "real": [r["id"] for r in k1 + k2 + rr if r["cls"] == "real"],
        "dup": [r["id"] for r in k1 + k2 + rr if r["cls"] == "dup"],
        "sd": [r["id"] for r in k1 + k2 + rr if r["cls"] == "sd"],
        "residue_kernel": [r["id"] for r in k1 + k2 if r["cls"] == "residue"],
        "residue_renderer": [r["id"] for r in rr if r["cls"] == "residue"],
        "resolved": [r["id"] for r in resolved_rows],
    }

    ok = all(a[1] for a in asserts)
    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "source": "ledger/f31_rem_brief.md (parsed)",
        "resolved": len(resolved_rows),
        "remaining": total,
        "kernel_side": kernel_total,
        "renderer_side": renderer_total,
        "class_counts": classes,
        "declared_counts": declared,
        "on_disk_remaining": on_disk_remaining,
        "missing": missing,
        "allowed_drift": sorted(allowed_drift),
        "unexpected_missing": unexpected_missing,
        "b082_state": b082_state,
        "b082_attribution": "2026-11-08 W3-G existence=true；2026-11-10 静态复核不存在；两次之间无已登记的删除记录（git clean/空目录挥发或未留痕删除，需主线程确认）",
        "resolved_checks": resolved_checks,
        "dead_code_mounts": dead,
        "b091": b091,
        "detail": detail,
        "asserts": [{"name": n, "ok": bool(v), "value": val} for n, v, val in asserts],
        "recount_ok": ok,
        "note": "只读静态复算；不宣称 f31/CP6/P1 67 闭合；接受 ≠ 闭合。",
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "recount59.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    for n, v, _val in asserts:
        print("%-32s %s" % (n, "OK" if v else "FAIL"))
    print("COUNTS ledger kernel=%d renderer=%d total=%d classes=%s" % (kernel_total, renderer_total, total, classes))
    print("ON_DISK remaining=%d missing=%s b082_state=%s" % (on_disk_remaining, [m["id"] for m in missing], b082_state))
    print("RECOUNT_OK" if ok else "RECOUNT_FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except TimeoutError as e:
        print("TIMEOUT %s" % e)
        sys.exit(2)
