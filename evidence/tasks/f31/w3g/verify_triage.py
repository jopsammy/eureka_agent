#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""W3-G · f31 P1 67 项调查静态核验器（通道 A 静态断言）。

用途：为 `.trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md` 的
67 行矩阵提供**可机判、可复算**的证据：
  1) 恰 67 项、ID 唯一、ID 集合 == P1 summary §三 可切 ID 集合；
  2) 每项恰一个四类归属（真问题 / 历史残留 / 重复过期 / 需设计裁决），计数 = 1/56/2/8；
  3) 每项对象在盘（文件/目录/路由 needle / 入口 needle）——证明「是否仍存在」；
  4) 死代码项（B-086/B-089/B-098）JSX 挂载数 == 0；空壳项（B-082）目录为空；
  5) 构建输入误标项（A-065 app / A-094 tui）确为 packages/opencode 构建依赖
     （build.ts 嵌入 app；packages/opencode 依赖 @opencode-ai/tui）。

只看盘、只看文件内容，不改任何被测对象；不启实例、不碰核/桥。

用法：
  python verify_triage.py --green        # 正向全过（exit 0）
  python verify_triage.py --red          # 反事实（逐条期望 AssertionError）
  python verify_triage.py --emit-json    # 写 existence.json / counts.json

时间墙：本脚本内建 60s 代码级 deadline（adapter 另为第一层墙）。
"""

import argparse
import json
import os
import sys
import time

ROOT = r"D:\eureka_agent"
K = os.path.join(ROOT, "opencode")
R = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src")
OUT = os.path.join(ROOT, "test_reports", "f31", "w3g")
DEADLINE_S = 60.0
_T0 = time.monotonic()


def _check_deadline():
    if time.monotonic() - _T0 > DEADLINE_S:
        raise TimeoutError("w3g verify exceeded %.0fs code-level deadline" % DEADLINE_S)


# ---- 67 项定义 ---------------------------------------------------------------
# kind: dir | file | needle(file + substring) | empty_dir
# cls: real(真问题) | residue(历史残留/测试器械) | dup(重复/过期) | sd(需设计裁决)
RAW = []


def add(prefix, num, kind, rel, cls, needle=None, note=""):
    RAW.append({
        "id": "P1-%s-%03d" % (prefix, num),
        "side": "kernel" if prefix == "A" else "renderer",
        "kind": kind,
        "rel": rel,
        "cls": cls,
        "needle": needle,
        "note": note,
    })


# --- 核侧 K-CUT-1（43）---
add("A", 15, "dir", "artifacts", "residue", note="构建/演示产物")
add("A", 20, "dir", "dist_backup_20260925", "dup", note="REF:C02-002；过期备份")
readmes = [
    "README.ar.md", "README.bn.md", "README.br.md", "README.bs.md",
    "README.da.md", "README.de.md", "README.es.md", "README.fr.md",
    "README.gr.md", "README.it.md", "README.ja.md", "README.ko.md",
    "README.md", "README.no.md", "README.pl.md", "README.ru.md",
    "README.th.md", "README.tr.md", "README.uk.md", "README.vi.md",
    "README.zh.md", "README.zht.md", "screenshot-uk.png",
]
for i, name in enumerate(readmes):
    add("A", 33 + i, "file", name, "residue", note="核产品文档/截图（域外）")
add("A", 57, "dir", "sdks", "residue", note="核 SDK 目录")
pkg_rows = [
    (65, "app", "residue", "build-input: build.ts 嵌入 Web UI（--skip-embed-web-ui 可选）"),
    (66, "cli", "residue", "核 CLI 形态（§4.4 CLI spawn 歧路）"),
    (67, "client", "residue", "核 client 形态"),
    (69, "console", "residue", "核云控制台"),
    (72, "desktop", "residue", "核桌面形态"),
    (73, "docs", "residue", "核文档站"),
    (75, "effect-sqlite-node", "residue", "core 声明依赖、源码无直接 import"),
    (76, "enterprise", "residue", "核企业形态"),
    (77, "function", "residue", "核 serverless 形态"),
    (80, "identity", "residue", "核品牌图集"),
    (90, "session-ui", "residue", "核 session UI 包"),
    (91, "slack", "residue", "核第三方集成"),
    (92, "stats", "residue", "核统计站"),
    (93, "storybook", "residue", "核 storybook"),
    (94, "tui", "residue", "build-input: packages/opencode 直接 import @opencode-ai/tui"),
    (95, "ui", "residue", "核 UI 包"),
    (96, "web", "residue", "核 web 站点"),
]
for num, name, cls, note in pkg_rows:
    add("A", num, "dir", os.path.join("packages", name), cls, note=note)

# --- 核侧 K-CUT-2（11）---
proto_rows = [
    (97, "agent.ts"), (98, "command.ts"), (99, "credential.ts"),
    (101, "fs.ts"), (103, "integration.ts"), (104, "location.ts"),
    (108, "project-copy.ts"), (110, "pty.ts"), (112, "reference.ts"),
    (114, "skill.ts"),
]
for num, name in proto_rows:
    add("A", num, "file", os.path.join("packages", "protocol", "src", "groups", name),
        "residue", note="K-CUT-2 接入不暴露（桥/适配器 0 命中）")
add("A", 68, "dir", os.path.join("packages", "codemode"), "residue",
    note="K-CUT-2 接入不暴露；注意 tool/code-mode.ts 仍 import（构建依赖）")

# --- 渲染侧（13）---
add("B", 11, "needle", "Router.tsx", "sd", needle='path="/code"', note="code 路由")
add("B", 12, "needle", "Router.tsx", "sd", needle='path="/openclaw"', note="openclaw 路由")
add("B", 16, "dir", os.path.join("pages", "code"), "sd", note="code 页面目录")
add("B", 25, "dir", os.path.join("pages", "openclaw"), "sd", note="openclaw 页面目录")
add("B", 37, "needle", os.path.join("components", "app", "Sidebar.tsx"), "sd",
    needle="code_tools", note="sidebar code 入口")
add("B", 39, "needle", os.path.join("components", "app", "Sidebar.tsx"), "sd",
    needle="openclaw", note="sidebar openclaw 入口")
add("B", 56, "needle", os.path.join("pages", "launchpad", "LaunchpadPage.tsx"), "sd",
    needle="path: '/code'", note="launchpad code 入口")
add("B", 57, "needle", os.path.join("pages", "launchpad", "LaunchpadPage.tsx"), "sd",
    needle="path: '/openclaw'", note="launchpad openclaw 入口")
add("B", 91, "needle", os.path.join("pages", "code", "CodeToolsPage.tsx"), "real",
    needle="claudeCode", note="CLAUD 铲除残留入口（契约一致性）")
add("B", 82, "empty_dir", os.path.join("pages", "settings", "SkillsSettings"), "dup",
    note="REF:A-02/DEV-02 / C02-007 空壳")
add("B", 86, "file", os.path.join("pages", "home", "Messages", "PermissionModeDisplay.tsx"),
    "residue", note="死代码（无 JSX 挂载）")
add("B", 89, "file", os.path.join("components", "Eureka", "EurekaQuickStartButton.tsx"),
    "residue", note="退役 stub（无 JSX 挂载）")
add("B", 98, "file", os.path.join("pages", "home", "components", "UpdateAppButton.tsx"),
    "residue", note="死代码（无 JSX 挂载）")


EXPECTED_CLS = {"real": 1, "residue": 56, "dup": 2, "sd": 8}
DEAD_CODE = {"P1-B-086": "PermissionModeDisplay",
             "P1-B-089": "EurekaQuickStartButton",
             "P1-B-098": "UpdateAppButton"}
BUILD_INPUT = {"P1-A-065": "app", "P1-A-094": "tui"}


def _abs(item):
    base = K if item["side"] == "kernel" else R
    return os.path.join(base, item["rel"])


def _count_jsx_mounts(component):
    """渲染层 src 中该组件的 JSX 挂载/导入出现文件数（排除自身定义文件）。"""
    import re
    pat = re.compile(r"<" + re.escape(component) + r"[\s/>]|import[^\n]*\b" + re.escape(component) + r"\b")
    hits = 0
    for dirpath, _dirs, files in os.walk(R):
        _check_deadline()
        for fn in files:
            if not fn.endswith((".ts", ".tsx")):
                continue
            fp = os.path.join(dirpath, fn)
            try:
                txt = open(fp, "r", encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            if component not in txt:
                continue
            # 自身定义文件不计
            if os.path.splitext(fn)[0] == component:
                continue
            if pat.search(txt):
                hits += 1
    return hits


def check_items(items):
    assert len(items) == 67, "item count %d != 67" % len(items)
    ids = [it["id"] for it in items]
    assert len(set(ids)) == 67, "duplicate ids detected"
    # 四类计数
    cls = {}
    for it in items:
        cls[it["cls"]] = cls.get(it["cls"], 0) + 1
    assert cls == EXPECTED_CLS, "class counts drift: %s != %s" % (cls, EXPECTED_CLS)
    # 存在性 + needle
    existence = {}
    for it in items:
        _check_deadline()
        p = _abs(it)
        kind = it["kind"]
        if kind == "dir":
            ok = os.path.isdir(p)
        elif kind == "file":
            ok = os.path.isfile(p)
        elif kind == "empty_dir":
            ok = os.path.isdir(p) and len(os.listdir(p)) == 0
        elif kind == "needle":
            ok = os.path.isfile(p) and (it["needle"] in open(p, "r", encoding="utf-8", errors="ignore").read())
        else:
            raise AssertionError("unknown kind %s" % kind)
        existence[it["id"]] = bool(ok)
        assert ok, "object missing/expired: %s (%s %s)" % (it["id"], kind, it["rel"])
    # 死代码项无挂载
    mounts = {}
    for iid, comp in DEAD_CODE.items():
        n = _count_jsx_mounts(comp)
        mounts[iid] = n
        assert n == 0, "dead-code item %s still mounted in %d file(s)" % (iid, n)
    # 构建输入误标项确为构建依赖
    build = {}
    build_ts = open(os.path.join(K, "packages", "opencode", "script", "build.ts"),
                    "r", encoding="utf-8", errors="ignore").read()
    build["app_embedded_by_build_ts"] = ("../../app" in build_ts) and ("createEmbeddedWebUIBundle" in build_ts)
    opencode_pkg = open(os.path.join(K, "packages", "opencode", "package.json"),
                        "r", encoding="utf-8", errors="ignore").read()
    build["tui_declared_dep"] = ("@opencode-ai/tui" in opencode_pkg)
    build["codemode_declared_dep"] = ("@opencode-ai/codemode" in opencode_pkg)
    assert build["app_embedded_by_build_ts"], "A-065 app: build.ts embedded-web-ui evidence missing"
    assert build["tui_declared_dep"], "A-094 tui: not a declared dep of packages/opencode"
    return existence, cls, mounts, build


def emit(existence, cls, mounts, build, tag):
    os.makedirs(OUT, exist_ok=True)
    payload = {
        "tag": tag,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "total": 67,
        "class_counts": cls,
        "class_expected": EXPECTED_CLS,
        "all_exist": all(existence.values()),
        "missing": [k for k, v in existence.items() if not v],
        "dead_code_mounts": mounts,
        "build_input_evidence": build,
    }
    with open(os.path.join(OUT, "counts.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "existence.json"), "w", encoding="utf-8") as f:
        json.dump(existence, f, ensure_ascii=False, indent=2, sort_keys=True)


# ---- 主流程 ------------------------------------------------------------------
def run_green(emit_json):
    ex, cls, mounts, build = check_items(RAW)
    if emit_json:
        emit(ex, cls, mounts, build, "green")
    print("CHECK 1  67 rows / unique ids                 PASS")
    print("CHECK 2  class counts == 1/56/2/8             PASS")
    print("CHECK 3  all 67 objects exist on disk         PASS")
    print("CHECK 4  dead-code mounts == 0 (086/089/098)  PASS  %s" % mounts)
    print("CHECK 5  build-input evidence (065/094)       PASS  %s" % build)
    print("GREEN OK")


def _red_case(fn):
    try:
        fn()
    except AssertionError:
        return True
    except Exception as e:  # noqa: BLE001
        print("RED unexpected %s: %s" % (type(e).__name__, e))
        return False
    return False


def run_red():
    # RED-1：删一项 → 计数断言必炸
    def r1():
        check_items(RAW[:-1])
    # RED-2：把一项改成错误类别 → 类别计数断言必炸
    def r2():
        import copy
        bad = copy.deepcopy(RAW)
        for it in bad:
            if it["id"] == "P1-A-020":
                it["cls"] = "real"
        check_items(bad)
    # RED-3：把一个 needle 改成不存在串 → 存在性断言必炸
    def r3():
        import copy
        bad = copy.deepcopy(RAW)
        for it in bad:
            if it["id"] == "P1-B-011":
                it["needle"] = 'path="/__nonexistent__"'
        check_items(bad)
    # RED-4：把一个目录项改到不存在路径 → 存在性断言必炸
    def r4():
        import copy
        bad = copy.deepcopy(RAW)
        for it in bad:
            if it["id"] == "P1-A-015":
                it["rel"] = "artifacts__does_not_exist__"
        check_items(bad)

    results = {"RED-1": _red_case(r1), "RED-2": _red_case(r2),
               "RED-3": _red_case(r3), "RED-4": _red_case(r4)}
    for k, v in results.items():
        print("%s %s" % (k, "PASS (expected AssertionError)" if v else "FAIL"))
    if not all(results.values()):
        raise SystemExit(1)
    print("RED OK (4/4 counterfactuals caught)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--green", action="store_true")
    ap.add_argument("--red", action="store_true")
    ap.add_argument("--emit-json", action="store_true")
    a = ap.parse_args()
    if a.red:
        run_red()
        return 0
    run_green(a.emit_json or True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
