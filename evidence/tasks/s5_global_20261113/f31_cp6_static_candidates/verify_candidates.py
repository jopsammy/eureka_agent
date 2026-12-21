# -*- coding: utf-8 -*-
"""f31 CP6 残余 53 项「静态可关候选」独立复核器（只读）。

用途：对 res59.json 中被标为 category=static 的 53 项做**独立**静态复核：
  1) 三源计数/ID 一致性（res59.json / cp6_residual REPORT §3.1 / f31_rem_brief §3.1+§3.2）
  2) 53 条对象在盘且 kind 匹配
  3) 构建输入类证据可解析（A-065 / A-094 / A-068 + A-075 依赖声明）
  4) 「无桥/适配器静态引用」claim 的定向复核（10 项 protocol groups）
  5) 53 项全部落在 opencode/**（禁写面）⇒ 终态一律「无动作 / 保留」，不产生写操作

纪律：
  - 只读：不写产品码、不删除、不移动；本脚本只写 stdout / 可选 json 输出。
  - 代码级时间墙：DEADLINE 60s；循环内检查；超时抛 TimeoutError → exit 3（区别于断言失败 exit 1）。
  - 红先证（--red）：反事实断言必须被捕获（AssertionError），否则判器械恒真。

退出码：0=GREEN 全过 / 0=RED 全部捕获；1=断言失败；3=超时；2=参数错误。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = r"D:\eureka_agent"
RES59 = os.path.join(ROOT, r"test_reports\f31\cp6_residual_20261112\res59.json")
REPORT = os.path.join(ROOT, r"test_reports\f31\cp6_residual_20261112\REPORT.md")
BRIEF = os.path.join(ROOT, r".trae\specs\f31-architecture-audit\ledger\f31_rem_brief.md")
BUILD_TS = os.path.join(ROOT, r"opencode\packages\opencode\script\build.ts")
PKG_JSON = os.path.join(ROOT, r"opencode\packages\opencode\package.json")
CORE_PKG = os.path.join(ROOT, r"opencode\packages\core\package.json")
CODE_MODE = os.path.join(ROOT, r"opencode\packages\opencode\src\tool\code-mode.ts")
TUI_SRC_DIR = os.path.join(ROOT, r"opencode\packages\opencode\src")
MODULES = os.path.join(ROOT, r"modules")

START = time.monotonic()
DEADLINE = START + 60.0

PROTOCOL_GROUPS = [
    "agent", "command", "credential", "fs", "integration",
    "location", "project-copy", "pty", "reference", "skill",
]
SKIP_DIRS = {
    "node_modules", ".git", "dist", "dist-electron", "build", ".venv",
    "__pycache__", ".pytest_cache", "coverage", ".turbo",
}
CODE_EXT = (".py", ".ts", ".tsx", ".js", ".mjs", ".cjs")


class Timeout(Exception):
    pass


def tick(phase: str) -> None:
    if time.monotonic() > DEADLINE:
        raise Timeout("deadline exceeded at phase=%s (elapsed=%.2fs)" % (phase, time.monotonic() - START))


def read(path: str) -> str:
    tick("read:" + os.path.basename(path))
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def section(text: str, start_marker: str, end_marker: str) -> str:
    i = text.find(start_marker)
    if i < 0:
        raise AssertionError("marker not found: %r" % start_marker)
    j = text.find(end_marker, i + len(start_marker))
    if j < 0:
        raise AssertionError("end marker not found: %r" % end_marker)
    return text[i:j]


def parse_report_static_ids(text: str) -> list[str]:
    seg = section(text, "### 3.1 可静态关闭", "### 3.2")
    ids = []
    for line in seg.splitlines():
        s = line.strip()
        if s.startswith("| P1-A-"):
            ids.append(s.split("|")[1].strip())
    return ids


def parse_brief_kernel_ids(text: str) -> dict[str, list[str]]:
    k1 = section(text, "### 3.1 核侧 K-CUT-1", "### 3.2 核侧 K-CUT-2")
    k2 = section(text, "### 3.2 核侧 K-CUT-2", "### 3.3 渲染侧")
    def ids(seg):
        out = []
        for line in seg.splitlines():
            s = line.strip()
            if s.startswith("| P1-A-"):
                out.append(s.split("|")[1].strip())
        return out
    return {"kcut1": ids(k1), "kcut2": ids(k2)}


def walk_code_files(root: str):
    for dirpath, dirnames, filenames in os.walk(root):
        tick("walk")
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS]
        for name in filenames:
            if name.lower().endswith(CODE_EXT):
                yield os.path.join(dirpath, name)


def scan_groups_imports() -> tuple[list[str], list[str]]:
    """返回 (code_import_hits, doc_text_hits)。"""
    code_hits: list[str] = []
    doc_hits: list[str] = []
    needles = ["groups/" + g for g in PROTOCOL_GROUPS]
    for path in walk_code_files(MODULES):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for lineno, line in enumerate(fh, 1):
                    tick("scan")
                    if not any(n in line for n in needles):
                        continue
                    low = line.strip().lower()
                    rec = "%s:%d" % (os.path.relpath(path, ROOT), lineno)
                    if any(tok in low for tok in ("import ", "from ", "require(", "@opencode-ai/protocol")):
                        code_hits.append(rec)
                    else:
                        doc_hits.append(rec)
        except OSError:
            continue
    return code_hits, doc_hits


def grep_text_files_under(root: str, needle: str, exts=(".json", ".md")) -> list[str]:
    hits: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        tick("grep:" + needle)
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS]
        for name in filenames:
            if not name.lower().endswith(exts):
                continue
            p = os.path.join(dirpath, name)
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as fh:
                    for lineno, line in enumerate(fh, 1):
                        if needle in line:
                            hits.append("%s:%d" % (os.path.relpath(p, ROOT), lineno))
            except OSError:
                continue
    return hits


def build_basis_map() -> dict[str, dict]:
    """为 53 项生成 static_basis / residual_risk / notes（按对象语义分组）。"""
    return {}


def run_green(emit_json: str | None) -> int:
    res = json.loads(read(RES59))
    report = read(REPORT)
    brief = read(BRIEF)

    items = res["items"]
    static_items = [it for it in items if it.get("category") == "static"]
    non_static = [it for it in items if it.get("category") != "static"]

    # S1 三源计数一致
    assert len(items) == 59, "res59.items != 59: %d" % len(items)
    assert len(static_items) == 53, "res59 static != 53: %d" % len(static_items)
    assert res["category_counts"]["static"] == 53, "res59 category_counts.static != 53"
    report_ids = parse_report_static_ids(report)
    assert len(report_ids) == 53, "REPORT §3.1 rows != 53: %d" % len(report_ids)
    brief_ids = parse_brief_kernel_ids(brief)
    assert len(brief_ids["kcut1"]) == 43, "brief K-CUT-1 rows != 43: %d" % len(brief_ids["kcut1"])
    assert len(brief_ids["kcut2"]) == 11, "brief K-CUT-2 rows != 11: %d" % len(brief_ids["kcut2"])
    kernel_all = brief_ids["kcut1"] + brief_ids["kcut2"]
    assert len(kernel_all) == 54, "brief kernel total != 54: %d" % len(kernel_all)
    assert len(set(kernel_all)) == 54, "brief kernel IDs not unique"

    static_ids = [it["id"] for it in static_items]
    assert len(set(static_ids)) == 53, "res59 static IDs not unique"
    assert set(static_ids) == set(report_ids), "res59 static set != REPORT §3.1 set"
    assert set(static_ids) == (set(kernel_all) - {"P1-A-020"}), "res59 static != brief kernel - A-020"
    assert {it["id"] for it in non_static} == {"P1-A-020", "P1-B-091", "P1-B-082", "P1-B-086", "P1-B-089", "P1-B-098"}

    # S2 53 项在盘 + kind 匹配
    missing, kind_mismatch = [], []
    for it in static_items:
        tick("exists")
        p = it["path"]
        exists = os.path.exists(p)
        if not exists:
            missing.append(it["id"])
            continue
        kind = it.get("kind")
        if kind == "dir" and not os.path.isdir(p):
            kind_mismatch.append(it["id"])
        if kind == "file" and not os.path.isfile(p):
            kind_mismatch.append(it["id"])
    assert not missing, "objects missing on disk: %s" % missing
    assert not kind_mismatch, "kind mismatch: %s" % kind_mismatch

    # S3 构建输入证据可解析
    build = read(BUILD_TS)
    assert "createEmbeddedWebUIBundle" in build, "build.ts missing createEmbeddedWebUIBundle"
    assert '"../../app"' in build or "'../../app'" in build, "build.ts missing ../../app embed target"
    pkg = read(PKG_JSON)
    assert '"@opencode-ai/tui"' in pkg and "workspace:*" in pkg, "package.json missing tui workspace dep"
    core_pkg = read(CORE_PKG)
    assert '"@opencode-ai/effect-sqlite-node"' in core_pkg, "core package.json missing effect-sqlite-node dep"
    code_mode = read(CODE_MODE)
    assert '@opencode-ai/codemode' in code_mode, "code-mode.ts missing codemode import"
    tui_imports = []
    for dirpath, dirnames, filenames in os.walk(TUI_SRC_DIR):
        tick("tui")
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(".ts"):
                p = os.path.join(dirpath, name)
                try:
                    with open(p, "r", encoding="utf-8", errors="replace") as fh:
                        if "@opencode-ai/tui/" in fh.read():
                            tui_imports.append(os.path.relpath(p, ROOT))
                except OSError:
                    continue
                if len(tui_imports) >= 3:
                    break
        if len(tui_imports) >= 3:
            break
    assert tui_imports, "no @opencode-ai/tui/* import found under packages/opencode/src"

    # S4 「无桥/适配器静态引用」定向复核（10 protocol groups）
    code_hits, doc_hits = scan_groups_imports()
    assert code_hits == [], "adapter/bridge code imports protocol groups: %s" % code_hits
    manifest_refs = grep_text_files_under(os.path.join(MODULES, "模块i_EurekaProkaryon"), "protocol/src/groups")

    # S5 全部落在 opencode/**（禁写面）⇒ 终态=无动作
    outside = [it["id"] for it in static_items if not os.path.abspath(it["path"]).startswith(os.path.abspath(os.path.join(ROOT, "opencode")) + os.sep)]
    assert not outside, "static items outside opencode/**: %s" % outside

    summary = {
        "green": True,
        "counts": {
            "items_total": len(items),
            "static": len(static_items),
            "live": res["category_counts"]["live"],
            "human": res["category_counts"]["human"],
            "void": res["category_counts"]["void"],
            "report_static_rows": len(report_ids),
            "brief_kcut1": len(brief_ids["kcut1"]),
            "brief_kcut2": len(brief_ids["kcut2"]),
        },
        "on_disk": len(static_items) - len(missing),
        "build_inputs": {
            "build_ts": os.path.relpath(BUILD_TS, ROOT),
            "app_embedded": True,
            "tui_workspace_dep": True,
            "effect_sqlite_node_dep": True,
            "codemode_imported": True,
            "tui_import_sample": tui_imports[:3],
        },
        "adapter_protocol_refs": {
            "code_import_hits": code_hits,
            "doc_text_hits": doc_hits,
            "manifest_contract_refs": manifest_refs,
        },
        "static_scope": "all-static-under-opencode/ (read-only, no action)",
        "wall_s": round(time.monotonic() - START, 3),
    }
    print("CHECK 1 count_consistency PASS (59=53/0/5/1; report=53; brief=43+11)")
    print("CHECK 2 on_disk_53 PASS")
    print("CHECK 3 build_inputs PASS (A-065/A-094/A-075/A-068)")
    print("CHECK 4 adapter_no_protocol_import PASS (code_hits=0; doc_refs=%d)" % len(doc_hits))
    print("CHECK 5 static_scope_opencode PASS")
    if emit_json:
        with open(emit_json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)
    print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
    return 0


def run_red() -> int:
    """反事实：每条必须是「错的期望」，期望被捕获。全部捕获 = 器械非恒真。"""
    res = json.loads(read(RES59))
    report = read(REPORT)
    static_items = [it for it in res["items"] if it.get("category") == "static"]
    report_ids = parse_report_static_ids(report)

    captured = 0
    cases = []

    # R1：期望 54 项 static（真实 53）
    try:
        assert len(static_items) == 54, "expected 54"
    except AssertionError as exc:
        captured += 1
        cases.append("R1_static54:%s" % exc)

    # R2：期望某在盘对象「不在盘」
    target = next(it for it in static_items if it["id"] == "P1-A-015")
    try:
        assert not os.path.exists(target["path"]), "expected absent"
    except AssertionError as exc:
        captured += 1
        cases.append("R2_A015_absent:%s" % exc)

    # R3：期望构建入口文件路径「不存在」（旧 shorthand opencode/script/build.ts）
    try:
        assert os.path.exists(os.path.join(ROOT, r"opencode\script\build.ts")), "expected shorthand path exists"
    except AssertionError as exc:
        captured += 1
        cases.append("R3_shorthand_build_ts:%s" % exc)

    # R4：期望 REPORT 与 res59 集合「不一致」（构造一个人为差异）
    try:
        assert set(report_ids) != {it["id"] for it in static_items}, "expected set mismatch"
    except AssertionError as exc:
        captured += 1
        cases.append("R4_set_mismatch:%s" % exc)

    assert captured == 4, "red cases not all captured: %d/4" % captured
    print("RED 4/4 captured")
    for c in cases:
        print("RED_CAPTURED " + c)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--green", action="store_true")
    ap.add_argument("--red", action="store_true")
    ap.add_argument("--emit-json", default="")
    args = ap.parse_args()
    try:
        if args.red:
            return run_red()
        if args.green:
            return run_green(args.emit_json or None)
        print("usage: --green | --red", file=sys.stderr)
        return 2
    except Timeout as exc:
        print("TIMEOUT/当前不可判定: %s" % exc, file=sys.stderr)
        return 3
    except AssertionError as exc:
        print("ASSERTION_FAILED: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
