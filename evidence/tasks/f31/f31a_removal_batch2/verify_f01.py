# -*- coding: utf-8 -*-
"""f31-A batch2 static verification (no live, no dev, no kernel/bridge)."""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import threading
import time

_PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE")


class Heartbeat(object):
    def __init__(self, interval=5.0):
        self.interval = interval
        self.stop_event = threading.Event()
        self.thread = None
        self.t0 = time.monotonic()
        self.n = 0

    def start(self):
        if not _PROGRESS:
            return
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while not self.stop_event.wait(self.interval):
            self.beat("alive")

    def beat(self, tag):
        if not _PROGRESS:
            return
        self.n += 1
        try:
            with io.open(_PROGRESS, "a", encoding="utf-8") as f:
                f.write('PROGRESS {"src":"verify_f01","n":%d,"t":%.3f,"tag":"%s"}\n'
                        % (self.n, time.monotonic() - self.t0, tag))
                f.flush()
        except Exception:
            pass

    def stop(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=2.0)

ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
SRC = os.path.join(CHERRY, "src")
OUT = os.path.join(ROOT, "test_reports", "f31", "f31a_removal_batch2", "verify")

DELETED = [
    "src/main/services/OpenClawService.ts",
    "src/main/services/__tests__/OpenClawService.test.ts",
    "src/main/services/utils/openClawParsers.ts",
    "src/renderer/src/store/openclaw.ts",
    "src/renderer/src/store/codeTools.ts",
    "src/renderer/src/hooks/useCodeTools.ts",
]

KEPT = [
    "src/main/services/CodeToolsService.ts",
    "src/main/services/__tests__/CodeToolsService.test.ts",
]

REMOVED_IPC = [
    "CodeTools_Run", "CodeTools_GetAvailableTerminals", "CodeTools_SetCustomTerminalPath",
    "CodeTools_GetCustomTerminalPath", "CodeTools_RemoveCustomTerminalPath",
    "OpenClaw_CheckInstalled", "OpenClaw_Install", "OpenClaw_Uninstall", "OpenClaw_InstallProgress",
    "OpenClaw_StartGateway", "OpenClaw_StopGateway", "OpenClaw_GetStatus", "OpenClaw_CheckHealth",
    "OpenClaw_GetDashboardUrl", "OpenClaw_SyncConfig", "OpenClaw_GetChannels",
    "OpenClaw_CheckUpdate", "OpenClaw_PerformUpdate",
]

checks = []


def add(name, ok, detail):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest().upper()


def read(p):
    return io.open(p, "r", encoding="utf-8", errors="replace").read()


def walk_src():
    for dp, dn, fn in os.walk(SRC):
        dn[:] = [d for d in dn if d not in ("node_modules", "dist", ".git")]
        for f in fn:
            if f.endswith((".ts", ".tsx")):
                yield os.path.join(dp, f)


def main():
    os.makedirs(OUT, exist_ok=True)
    hb = Heartbeat()
    hb.start()
    hb.beat("start")
    lines = []

    # 1. deleted files gone
    for rel in DELETED:
        p = os.path.join(CHERRY, rel)
        add("deleted:" + rel, not os.path.exists(p), "exists=%s" % os.path.exists(p))
    # 2. kept files (red line / associated test) still present
    for rel in KEPT:
        p = os.path.join(CHERRY, rel)
        add("kept:" + rel, os.path.exists(p), "exists=%s" % os.path.exists(p))

    # 3. CodeToolsService.run red line intact
    cts = os.path.join(CHERRY, "src/main/services/CodeToolsService.ts")
    t = read(cts)
    add("redline:run-method-present", "async run(" in t, "contains async run( = %s" % ("async run(" in t))
    add("redline:service-export-present", "export const codeToolsService" in t, "export present")

    # 4. no removed IPC members anywhere under src/packages
    hits = []
    for base in (SRC, os.path.join(CHERRY, "packages")):
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in ("node_modules", "dist", ".git")]
            for f in fn:
                if not f.endswith((".ts", ".tsx", ".js")):
                    continue
                p = os.path.join(dp, f)
                txt = read(p)
                for i, ln in enumerate(txt.splitlines(), 1):
                    for m in REMOVED_IPC:
                        if re.search(r"\b" + re.escape(m) + r"\b", ln):
                            hits.append("%s:L%d:%s" % (p[len(CHERRY) + 1:], i, m))
    add("ipc:no-removed-members", not hits, "hits=%d" % len(hits))

    # 5. IpcChannel .ts/.js bidirectional sync (mirror of ipc-channel-sync.test.ts)
    ts = read(os.path.join(CHERRY, "packages/shared/IpcChannel.ts"))
    js = read(os.path.join(CHERRY, "packages/shared/IpcChannel.js"))
    ts_keys = set(re.findall(r"^\s*([A-Za-z0-9_]+)\s*=\s*['\"]", ts, re.M))
    js_keys = set(re.findall(r'IpcChannel\["([^"]+)"\]', js))
    add("ipcchannel:js-has-all-ts", not (ts_keys - js_keys), "missing=%r" % sorted(ts_keys - js_keys))
    add("ipcchannel:ts-has-all-js", not (js_keys - ts_keys), "extra=%r" % sorted(js_keys - ts_keys))
    add("ipcchannel:eureka-apply-tier", "EurekaApplyTier" in ts and "EurekaApplyTier" in js, "present")

    # 6. renderer wiring: no dangling refs to removed stores/hooks/icons/routes
    dangling = []
    for p in walk_src():
        txt = read(p)
        for pat, label in [
            (r"store/openclaw", "store/openclaw"),
            (r"store/codeTools", "store/codeTools"),
            (r"useCodeTools", "useCodeTools"),
            (r"OpenClawIcon", "OpenClawIcon"),
            (r"OpenClawSidebarIcon", "OpenClawSidebarIcon"),
            (r"'code_tools'", "code_tools-literal"),
            (r"'/openclaw'", "route-/openclaw"),
        ]:
            for i, ln in enumerate(txt.splitlines(), 1):
                if re.search(pat, ln):
                    dangling.append("%s:L%d:%s" % (p[len(CHERRY) + 1:], i, label))
    add("renderer:no-dangling-wiring", not dangling, "hits=%d" % len(dangling))
    for d in dangling:
        lines.append("DANGLING " + d)

    # 7. ALLOWED_ROUTES cleaned (assistant.ts / handle-navigate.ts)
    for rel in ("src/main/mcpServers/assistant.ts", "src/main/services/urlschema/handle-navigate.ts"):
        txt = read(os.path.join(CHERRY, rel))
        has_open = "'/openclaw'" in txt
        has_code = "'/code'" in txt
        add("routes:%s" % rel, not has_open and not has_code, "openclaw=%s code=%s" % (has_open, has_code))

    # 8. post-change hashes of modified files
    modified = [
        "src/main/index.ts", "src/main/ipc.ts", "src/preload/index.ts",
        "src/main/mcpServers/assistant.ts", "src/main/services/urlschema/handle-navigate.ts",
        "src/renderer/src/components/Tab/TabContainer.tsx",
        "src/renderer/src/components/Icons/SVGIcon.tsx",
        "src/renderer/src/pages/settings/DisplaySettings/SidebarIconsManager.tsx",
        "src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/NavigateTool.tsx",
        "src/renderer/src/config/sidebar.ts", "src/renderer/src/types/index.ts",
        "src/renderer/src/i18n/label.ts", "src/renderer/src/store/index.ts",
        "src/renderer/src/store/migrate.ts",
        "packages/shared/IpcChannel.ts", "packages/shared/IpcChannel.js",
    ]
    post = {}
    for rel in modified:
        p = os.path.join(CHERRY, rel)
        post[rel] = {"sha256": sha(p), "bytes": os.path.getsize(p)}

    # 9. direct typecheck exit codes (already run; record fresh)
    tc = {}
    for script in ("typecheck:web", "typecheck:node"):
        hb.beat("typecheck:" + script)
        pr = subprocess.run([sys.executable, os.path.join(ROOT, "run_pnpm.py"), script],
                            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        tc[script] = pr.returncode
        hb.beat("typecheck:" + script + ":exit=%d" % pr.returncode)
        tail = ((pr.stdout or "") + (pr.stderr or "")).strip().splitlines()[-3:]
        lines.append("%s exit=%d :: %s" % (script, pr.returncode, " | ".join(tail)))
    add("typecheck:all-zero", all(v == 0 for v in tc.values()), json.dumps(tc))

    all_ok = all(c["ok"] for c in checks)
    result = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "all_ok": all_ok,
        "checks": checks,
        "post_hashes": post,
        "typecheck": tc,
    }
    with io.open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    with io.open(os.path.join(OUT, "checks.txt"), "w", encoding="utf-8") as f:
        for c in checks:
            f.write("[%s] %s :: %s\n" % ("PASS" if c["ok"] else "FAIL", c["name"], c["detail"]))
        for ln in lines:
            f.write(ln + "\n")
    hb.beat("done")
    hb.stop()
    print(json.dumps(result, ensure_ascii=False, indent=1)[:4000])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
