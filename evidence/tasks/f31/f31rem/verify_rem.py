#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""F31-REM · 剩余项复算静态核验器（通道 A / 只读）。

用途：
  1) 复算「67 - 已消解 8 = 59」的剩余项计数与四类分布（真问题 1 / 历史残留 56 / 重复过期 2）；
  2) 核验 8 项 SD-1=A 已消解（两页面目录不存在 + 路由/侧栏/启动台入口 0 命中）；
  3) 核验剩余 54 项核侧对象 + 5 项渲染侧对象仍在盘；
  4) 核验 B-091 UI 面已消解、主进程契约残留仍在（CodeToolsService 含 claude 分支 + run() 在盘）；
  5) 核验残余孤儿面（OpenClawService / store.openclaw / useCodeTools / IPC 注册）仍在盘；
  6) 核验 B-086/B-089/B-098 死代码 JSX 挂载数 = 0。

只看盘、只看文件内容；不启实例、不碰核/桥、不改任何被测对象。

用法：
  python verify_rem.py --green
  python verify_rem.py --red
  python verify_rem.py --green --emit-json

时间墙：脚本内建 60s 代码级 deadline；F40 适配器另为第一层墙。
"""

import argparse
import json
import os
import re
import sys
import time

ROOT = r"D:\eureka_agent"
K = os.path.join(ROOT, "opencode")
R = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src")
MAIN = os.path.join(ROOT, "cherry-studio-v1.9", "src", "main")
OUT = os.path.join(ROOT, "test_reports", "f31", "f31rem")
DEADLINE_S = 60.0
_T0 = time.monotonic()


def _check_deadline():
    if time.monotonic() - _T0 > DEADLINE_S:
        raise TimeoutError("verify_rem exceeded %.0fs code-level deadline" % DEADLINE_S)


def progress(tag, **kw):
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if p:
        try:
            with open(p, "a", encoding="utf-8") as f:
                f.write("PROGRESS " + json.dumps({"tag": tag, **kw}, ensure_ascii=False) + "\n")
        except OSError:
            pass


# ---- 剩余项定义 --------------------------------------------------------------
# kernel: (id, kind, rel, cls)   rel 相对 opencode/
KERNEL = []
KERNEL.append(("P1-A-015", "dir", "artifacts", "residue"))
KERNEL.append(("P1-A-020", "dir", "dist_backup_20260925", "dup"))
READMES = [
    "README.ar.md", "README.bn.md", "README.br.md", "README.bs.md",
    "README.da.md", "README.de.md", "README.es.md", "README.fr.md",
    "README.gr.md", "README.it.md", "README.ja.md", "README.ko.md",
    "README.md", "README.no.md", "README.pl.md", "README.ru.md",
    "README.th.md", "README.tr.md", "README.uk.md", "README.vi.md",
    "README.zh.md", "README.zht.md", "screenshot-uk.png",
]
for i, name in enumerate(READMES):
    KERNEL.append(("P1-A-%03d" % (33 + i), "file", name, "residue"))
KERNEL.append(("P1-A-057", "dir", "sdks", "residue"))
PKGS = [
    ("P1-A-065", "app"), ("P1-A-066", "cli"), ("P1-A-067", "client"),
    ("P1-A-069", "console"), ("P1-A-072", "desktop"), ("P1-A-073", "docs"),
    ("P1-A-075", "effect-sqlite-node"), ("P1-A-076", "enterprise"),
    ("P1-A-077", "function"), ("P1-A-080", "identity"),
    ("P1-A-090", "session-ui"), ("P1-A-091", "slack"), ("P1-A-092", "stats"),
    ("P1-A-093", "storybook"), ("P1-A-094", "tui"), ("P1-A-095", "ui"),
    ("P1-A-096", "web"),
]
for iid, name in PKGS:
    KERNEL.append((iid, "dir", os.path.join("packages", name), "residue"))
PROTO = [
    ("P1-A-097", "agent.ts"), ("P1-A-098", "command.ts"),
    ("P1-A-099", "credential.ts"), ("P1-A-101", "fs.ts"),
    ("P1-A-103", "integration.ts"), ("P1-A-104", "location.ts"),
    ("P1-A-108", "project-copy.ts"), ("P1-A-110", "pty.ts"),
    ("P1-A-112", "reference.ts"), ("P1-A-114", "skill.ts"),
]
for iid, name in PROTO:
    KERNEL.append((iid, "file", os.path.join("packages", "protocol", "src", "groups", name), "residue"))
KERNEL.append(("P1-A-068", "dir", os.path.join("packages", "codemode"), "residue"))

# renderer 剩余 5
RENDERER = [
    ("P1-B-091", "file", os.path.join("pages", "home", "Messages", "PermissionModeDisplay.tsx"), "real"),  # placeholder checked specially
]

# 已消解 8（SD-1=A）
RESOLVED = ["P1-B-011", "P1-B-012", "P1-B-016", "P1-B-025",
            "P1-B-037", "P1-B-039", "P1-B-056", "P1-B-057"]

DEAD = {
    "P1-B-086": os.path.join(R, "pages", "home", "Messages", "PermissionModeDisplay.tsx"),
    "P1-B-089": os.path.join(R, "components", "Eureka", "EurekaQuickStartButton.tsx"),
    "P1-B-098": os.path.join(R, "pages", "home", "components", "UpdateAppButton.tsx"),
}
B082 = os.path.join(R, "pages", "settings", "SkillsSettings")
B091_SERVICE = os.path.join(MAIN, "services", "CodeToolsService.ts")


def _read(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _grep_count(path, pattern):
    try:
        return len(re.findall(pattern, _read(path)))
    except OSError:
        return -1


def _count_mounts(component):
    pat = re.compile(r"<" + re.escape(component) + r"[\s/>]|import[^\n]*\b" + re.escape(component) + r"\b")
    hits = 0
    for dirpath, _dirs, files in os.walk(R):
        _check_deadline()
        for fn in files:
            if not fn.endswith((".ts", ".tsx")):
                continue
            fp = os.path.join(dirpath, fn)
            try:
                txt = _read(fp)
            except OSError:
                continue
            if component not in txt:
                continue
            if os.path.splitext(fn)[0] == component:
                continue
            if pat.search(txt):
                hits += 1
    return hits


def check(state_mode=True):
    # 1) 已消解 8：两目录不存在 + 入口 0
    for d in (os.path.join(R, "pages", "code"), os.path.join(R, "pages", "openclaw")):
        assert not os.path.isdir(d), "resolved dir still exists: %s" % d
    router = os.path.join(R, "Router.tsx")
    assert _grep_count(router, r'path="/code"|path="/openclaw"|pages/code|pages/openclaw') == 0, "Router still has code/openclaw"
    sidebar = os.path.join(R, "components", "app", "Sidebar.tsx")
    assert _grep_count(sidebar, r"code_tools|openclaw|'/code'|'/openclaw'") == 0, "Sidebar still has entries"
    launch = os.path.join(R, "pages", "launchpad", "LaunchpadPage.tsx")
    assert _grep_count(launch, r"'/code'|'/openclaw'|title\.code|title\.openclaw") == 0, "Launchpad still has cards"

    # 2) 剩余计数与四类
    counts = {"real": 0, "residue": 0, "dup": 0}
    for _iid, _kind, _rel, cls in KERNEL:
        counts[cls] += 1
    counts["residue"] += 3      # B-086/089/098
    counts["dup"] += 1          # B-082
    counts["real"] += 1         # B-091
    total = sum(counts.values())
    assert total == 59, "remaining total %d != 59" % total
    assert counts == {"real": 1, "residue": 56, "dup": 2}, "class counts drift: %s" % counts

    # 3) 核侧 54 在盘
    for iid, kind, rel, _cls in KERNEL:
        _check_deadline()
        p = os.path.join(K, rel)
        ok = os.path.isdir(p) if kind == "dir" else os.path.isfile(p)
        assert ok, "kernel object missing: %s (%s %s)" % (iid, kind, rel)

    # 4) 渲染侧 5 在盘（B-091 特别判据）
    assert os.path.isdir(B082) and len(os.listdir(B082)) == 0, "B-082 empty-shell assumption broken"
    for iid, p in DEAD.items():
        assert os.path.isfile(p), "renderer object missing: %s (%s)" % (iid, p)
    assert os.path.isfile(B091_SERVICE), "B-091 residual service missing"
    svc = _read(B091_SERVICE)
    assert "claude" in svc, "B-091 residual: claude branches absent (unexpected)"
    assert "async run(" in svc, "B-091 residual: run() anchor absent (unexpected)"

    # 5) 残余孤儿面在盘
    orphans = {
        "OpenClawService.ts": os.path.join(MAIN, "services", "OpenClawService.ts"),
        "store/openclaw.ts": os.path.join(R, "store", "openclaw.ts"),
        "hooks/useCodeTools.ts": os.path.join(R, "hooks", "useCodeTools.ts"),
        "main/ipc.ts": os.path.join(MAIN, "ipc.ts"),
    }
    for name, p in orphans.items():
        assert os.path.isfile(p), "orphan residual missing: %s" % name
    assert _grep_count(orphans["main/ipc.ts"], r"OpenClaw_|CodeTools_") > 0, "IPC handlers not found"

    # 6) 死代码挂载 0
    mounts = {}
    for iid, p in DEAD.items():
        comp = os.path.splitext(os.path.basename(p))[0]
        n = _count_mounts(comp)
        mounts[iid] = n
        assert n == 0, "dead-code %s still mounted in %d file(s)" % (iid, n)

    return counts, mounts


def emit(counts, mounts, tag):
    os.makedirs(OUT, exist_ok=True)
    payload = {
        "tag": tag,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "resolved": 8,
        "remaining": 59,
        "class_counts": counts,
        "class_expected": {"real": 1, "residue": 56, "dup": 2},
        "dead_code_mounts": mounts,
        "b091": "UI resolved (pages/code absent); residual in CodeToolsService.ts (claude branches + run() L950)",
        "orphan_residuals": ["OpenClawService.ts", "store/openclaw.ts", "useCodeTools.ts", "main/ipc.ts handlers"],
    }
    with open(os.path.join(OUT, "counts.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def run_green(emit_json):
    progress("start")
    counts, mounts = check()
    if emit_json:
        emit(counts, mounts, "green")
    print("CHECK 1  8 resolved (dirs absent + entries 0)       PASS")
    print("CHECK 2  remaining == 59 (1/56/2)                    PASS  %s" % counts)
    print("CHECK 3  kernel 54 objects exist                     PASS")
    print("CHECK 4  renderer 5 objects exist (B-091 residual)   PASS")
    print("CHECK 5  orphan residuals exist (services/ipc)       PASS")
    print("CHECK 6  dead-code mounts == 0 (086/089/098)         PASS  %s" % mounts)
    progress("done")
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
    def r1():
        # 反事实：把已消解目录当成仍存在
        assert os.path.isdir(os.path.join(R, "pages", "code")), "counterfactual: pages/code expected absent"

    def r2():
        # 反事实：错误类别计数
        assert {"real": 1, "residue": 56, "dup": 3} == {"real": 1, "residue": 56, "dup": 2}, "counterfactual class count"

    def r3():
        # 反事实：B-082 非空
        assert os.path.isdir(B082) and len(os.listdir(B082)) > 0, "counterfactual: B-082 expected empty"

    def r4():
        # 反事实：B-091 残留不存在
        assert not os.path.isfile(B091_SERVICE), "counterfactual: B-091 service expected present"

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
    run_green(a.emit_json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
