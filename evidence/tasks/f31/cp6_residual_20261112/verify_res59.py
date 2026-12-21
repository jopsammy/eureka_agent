#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f31 CP6 残余 59 项静态复核器（只读）。

目的：对 `ledger/f31_rem_brief.md` §3.1/§3.2/§3.3 的 59 项做**当前盘面**静态复核，
并按四条判据分类：可静态关闭(static) / 需 live(live) / 需人类(human) / 已失效(void)。

分类判据（写死在 classify()，逐项 basis 输出）：
- void   : 对象已不在盘 → 该项无剩余技术含义。
- human  : 处置涉及删除授权 / 红线段 / 架构契约取舍（机器不得代签）。
- live   : 判定依赖运行期行为，静态不可判。
- static : 终态处置可由静态证据唯一确定（保留/无动作/不可删），无需 live、
           无需新的价值裁决；CP6 仍须人类**聚合接受**（接受 ≠ 闭合）。

只读：不启实例、不连 CDP、不碰核/桥/端口、不改被测对象。
代码级 wall：120s（每循环 check_deadline）。
"""
import json
import os
import re
import sys
import time

ROOT = r"D:\eureka_agent"
BRIEF = os.path.join(ROOT, ".trae", "specs", "f31-architecture-audit", "ledger", "f31_rem_brief.md")
OUT = os.path.join(ROOT, "test_reports", "f31", "cp6_residual_20261112")
K = os.path.join(ROOT, "opencode")
R = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src")
MAIN = os.path.join(ROOT, "cherry-studio-v1.9", "src", "main")
DEADLINE_S = 120.0
_T0 = time.monotonic()

EXEC_BATCH = {"P1-A-020", "P1-B-086", "P1-B-089", "P1-B-098"}
HUMAN_DECISION = {"P1-B-091"}


def check_deadline():
    if time.monotonic() - _T0 > DEADLINE_S:
        raise TimeoutError("verify_res59 exceeded %.0fs code-level deadline" % DEADLINE_S)


def read(p):
    check_deadline()
    with open(p, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def grep_count(path, pattern, flags=0):
    try:
        return len(re.findall(pattern, read(path), flags))
    except OSError:
        return -1


def section_lines(text, heading_prefix):
    lines = text.splitlines()
    out, active, active_level = [], False, 0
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


def exists(kind, p):
    return os.path.isdir(p) if kind == "dir" else os.path.isfile(p)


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


def classify(iid, on_disk):
    """四条判据（见模块 docstring）。返回 (category, basis)。"""
    if not on_disk:
        return "void", "对象不在盘 → 该项已无剩余技术含义（已失效）"
    if iid == "P1-A-020":
        return "human", "在盘（opencode 备份目录）；删除=opencode/** 破坏性操作 + §4.2 基线零改动，须人类授权（G-f31-1）"
    if iid in ("P1-B-086", "P1-B-089", "P1-B-098"):
        return "human", "在盘且 renderer 挂载 0；删除须 G-f31-1 + cherry 逐文件写面授权 + 跨支线(f30/f26/f25)"
    if iid == "P1-B-091":
        return "human", "在盘；run() 永久红线（§4.2）；IPC/preload/main 引用=0；处置=SD-2 终裁（接受 R1 保留 / 解红线才可删）"
    if iid == "P1-A-065":
        return "static", "在盘；script/build.ts createEmbeddedWebUIBundle 嵌入 packages/app（L26-30）→ 活动构建输入，不可删"
    if iid == "P1-A-094":
        return "static", "在盘；package.json workspace 依赖 @opencode-ai/tui + src import（@opencode-ai/tui/logo）→ 硬构建依赖，不可删"
    if iid == "P1-A-068":
        return "static", "在盘；src/tool/code-mode.ts import @opencode-ai/codemode → 不可删源码"
    if iid.startswith("P1-A-09") or iid in ("P1-A-101", "P1-A-103", "P1-A-104", "P1-A-108", "P1-A-110", "P1-A-112", "P1-A-114", "P1-A-068"):
        return "static", "在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作"
    return "static", "在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记"


def main():
    mode = "--red" if "--red" in sys.argv else "--green"
    text = read(BRIEF)
    k1 = parse_rows(section_lines(text, "### 3.1"))
    k2 = parse_rows(section_lines(text, "### 3.2"))
    rr = parse_rows(section_lines(text, "### 3.3"))
    resolved_rows = parse_rows(section_lines(text, "## 二"))
    rows = k1 + k2 + rr

    def _assert(cond, name, value=None):
        if not cond:
            raise AssertionError("%s failed (value=%r)" % (name, value))

    if mode == "--red":
        # 红先证：4 条反事实断言，期望全部 AssertionError（证明判据非恒真）
        reds = [
            ("total_60", lambda: _assert(len(rows) == 60, "total_60", len(rows))),
            ("b082_exists", lambda: _assert(exists(*RENDERER_PATHS["P1-B-082"]), "b082_exists")),
            ("residue_57", lambda: _assert(sum(1 for r in rows if r["cls"] == "residue") == 57, "residue_57")),
            ("dead_mounts_gt0", lambda: _assert(any(v > 0 for v in {
                "P1-B-086": count_mounts("PermissionModeDisplay"),
                "P1-B-089": count_mounts("EurekaQuickStartButton"),
                "P1-B-098": count_mounts("UpdateAppButton"),
            }.values()), "dead_mounts_gt0")),
        ]
        captured = 0
        for name, fn in reds:
            try:
                fn()
                print("RED_UNEXPECTED_PASS %s" % name)
            except AssertionError:
                captured += 1
                print("RED_CAPTURED %s" % name)
        print("RED %d/4" % captured)
        return 0 if captured == 4 else 1

    asserts = []
    total = len(rows)
    classes = {"real": 0, "residue": 0, "dup": 0, "sd": 0}
    for r in rows:
        classes[r["cls"]] = classes.get(r["cls"], 0) + 1
    asserts.append(("total_59", total == 59, total))
    asserts.append(("class_1_56_2_0", classes == {"real": 1, "residue": 56, "dup": 2, "sd": 0}, classes))
    asserts.append(("resolved_rows_8", len(resolved_rows) == 8, len(resolved_rows)))

    items, missing = [], []
    for r in rows:
        if r["id"] in RENDERER_PATHS:
            kind, p = RENDERER_PATHS[r["id"]]
        else:
            kind, p = kernel_path(r["object"])
        on_disk = exists(kind, p)
        if not on_disk:
            missing.append(r["id"])
        cat, basis = classify(r["id"], on_disk)
        items.append({"id": r["id"], "ledger_class": r["cls"], "object": r["object"],
                      "kind": kind, "path": p, "on_disk": on_disk,
                      "category": cat, "basis": basis})

    counts = {"static": 0, "live": 0, "human": 0, "void": 0}
    for it in items:
        counts[it["category"]] += 1
    asserts.append(("items_59", len(items) == 59, len(items)))
    asserts.append(("class_counts_sum", sum(counts.values()) == 59, counts))
    asserts.append(("void_only_b082", counts["void"] == 1 and missing == ["P1-B-082"], missing))
    asserts.append(("distribution_53_0_5_1", counts == {"static": 53, "live": 0, "human": 5, "void": 1}, counts))

    # 8 项已消解（入口/路由/页面）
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
    asserts.append(("resolved_8", all([resolved_checks["pages_code_absent"], resolved_checks["pages_openclaw_absent"],
                                       resolved_checks["router_hits"] == 0, resolved_checks["sidebar_hits"] == 0,
                                       resolved_checks["launchpad_hits"] == 0]), resolved_checks))

    dead = {
        "P1-B-086": count_mounts("PermissionModeDisplay"),
        "P1-B-089": count_mounts("EurekaQuickStartButton"),
        "P1-B-098": count_mounts("UpdateAppButton"),
    }
    asserts.append(("dead_code_mounts_0", all(v == 0 for v in dead.values()), dead))

    svc = RENDERER_PATHS["P1-B-091"][1]
    svc_txt = read(svc)
    b091 = {"bytes": os.path.getsize(svc),
            "lines": len(svc_txt.splitlines()),
            "claude_cs": len(re.findall("claude", svc_txt)),
            "claude_ci": len(re.findall("claude", svc_txt, re.IGNORECASE)),
            "run_anchor": "async run(" in svc_txt}
    asserts.append(("b091_residual_present", b091["claude_cs"] > 0 and b091["run_anchor"], b091))

    ipc_txt = read(os.path.join(MAIN, "ipc.ts"))
    pl_txt = read(os.path.join(MAIN, "..", "preload", "index.ts"))
    main_index = read(os.path.join(MAIN, "index.ts"))
    batch2 = {
        "ipc_CodeTools": len(re.findall("CodeTools_", ipc_txt)),
        "ipc_OpenClaw": len(re.findall("OpenClaw_", ipc_txt)),
        "preload_codeTools": len(re.findall("codeTools", pl_txt)),
        "preload_openclaw": len(re.findall("openClaw|openclaw", pl_txt)),
        "main_index_refs": len(re.findall("CodeToolsService|OpenClawService", main_index)),
    }
    asserts.append(("batch2_channels_closed", all(v == 0 for v in batch2.values()), batch2))

    build_txt = read(os.path.join(K, "packages", "opencode", "script", "build.ts"))
    pkg_txt = read(os.path.join(K, "packages", "opencode", "package.json"))
    codemode_txt = read(os.path.join(K, "packages", "opencode", "src", "tool", "code-mode.ts"))
    build_inputs = {
        "app_embedded": "createEmbeddedWebUIBundle" in build_txt and '"../../app"' in build_txt.replace("'", '"'),
        "tui_workspace_dep": "@opencode-ai/tui" in pkg_txt,
        "codemode_imported": "@opencode-ai/codemode" in codemode_txt,
    }
    asserts.append(("build_inputs_confirmed", all(build_inputs.values()), build_inputs))

    ok = all(a[1] for a in asserts)
    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "source": "ledger/f31_rem_brief.md (parsed) + 现盘静态核验",
        "remaining_ledger": total,
        "resolved_8": [r["id"] for r in resolved_rows],
        "ledger_class_counts": classes,
        "on_disk": 59 - len(missing),
        "missing": missing,
        "category_counts": counts,
        "resolved_checks": resolved_checks,
        "dead_code_mounts": dead,
        "b091": b091,
        "batch2_channels": batch2,
        "build_inputs": build_inputs,
        "items": items,
        "asserts": [{"name": n, "ok": bool(v), "value": val} for n, v, val in asserts],
        "verify_ok": ok,
        "note": "只读静态复核；可静态关闭=终态可由静态证据确定（仍需 CP6 人类聚合接受）；接受 ≠ 闭合；不宣称 f31/CP6 闭合。",
    }
    with open(os.path.join(OUT, "res59.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    for n, v, val in asserts:
        print("%-28s %s" % (n, "OK" if v else "FAIL"))
    print("CATEGORY static=%d live=%d human=%d void=%d" % (counts["static"], counts["live"], counts["human"], counts["void"]))
    print("ON_DISK=%d missing=%s" % (59 - len(missing), missing))
    print("VERIFY_OK" if ok else "VERIFY_FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except TimeoutError as e:
        print("TIMEOUT %s" % e)
        sys.exit(2)
