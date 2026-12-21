import json
import os
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
OUT = ROOT / "test_reports" / "packaging_prep_20261218" / "latest_code_reconfirm"
NODE = Path(r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe")
if not NODE.exists():
    w = shutil.which("node")
    NODE = Path(w) if w else NODE


def sha256(p: Path) -> str:
    h = __import__("hashlib").sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def ts(m):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m))


def stat_rec(p: Path):
    st = p.stat()
    return {"path": str(p), "size": st.st_size, "mtime": ts(st.st_mtime), "mtime_epoch": st.st_mtime, "sha256": sha256(p)}


def walk_files(base: Path, skip_dirs=("node_modules", ".git", "__pycache__", ".pytest_cache")):
    out = []
    for dp, dns, fns in os.walk(base):
        dns[:] = [d for d in dns if d not in skip_dirs]
        for fn in fns:
            out.append(Path(dp) / fn)
    return out


res = {"generated_at": ts(time.time())}

# ---------- 1. Cherry build inputs vs out ----------
src_files = walk_files(CHERRY / "src")
pkg_files = walk_files(CHERRY / "packages")
config_candidates = []
for name in [
    "electron.vite.config.ts", "electron.vite.config.mts", "electron.vite.config.js", "electron.vite.config.mjs",
    "tsconfig.json", "tsconfig.node.json", "tsconfig.web.json", "package.json", "pnpm-workspace.yaml",
    "pnpm-lock.yaml", "biome.jsonc", "postcss.config.js", "postcss.config.mjs", "tailwind.config.js", "tailwind.config.ts",
]:
    p = CHERRY / name
    if p.exists() and p.is_file():
        config_candidates.append(p)
build_inputs = src_files + pkg_files + config_candidates
out_files = walk_files(CHERRY / "out")
out_ref_path = CHERRY / "out" / "main" / "index.js"
out_ref_m = out_ref_path.stat().st_mtime
out_renderer_ref = CHERRY / "out" / "renderer" / "index.html"
out_latest_file = max(out_files, key=lambda p: p.stat().st_mtime)
out_earliest_file = min(out_files, key=lambda p: p.stat().st_mtime)
newer_than_out_main = [p for p in build_inputs if p.stat().st_mtime > out_ref_m]
newer_than_out_earliest = [p for p in build_inputs if p.stat().st_mtime > out_earliest_file.stat().st_mtime]
latest_inputs = sorted(build_inputs, key=lambda p: p.stat().st_mtime, reverse=True)[:12]
# non-test latest
latest_nontest = [p for p in sorted(build_inputs, key=lambda p: p.stat().st_mtime, reverse=True) if "__tests__" not in p.parts and not p.name.endswith((".test.ts", ".test.tsx", ".test.js", ".spec.ts", ".spec.tsx"))][:10]
res["cherry_build_inputs"] = {
    "src_files": len(src_files),
    "packages_files": len(pkg_files),
    "config_files": [str(p.relative_to(CHERRY)).replace("\\", "/") for p in config_candidates],
    "latest_overall": [{"path": str(p.relative_to(CHERRY)), "mtime": ts(p.stat().st_mtime), "size": p.stat().st_size} for p in latest_inputs],
    "latest_nontest": [{"path": str(p.relative_to(CHERRY)), "mtime": ts(p.stat().st_mtime), "size": p.stat().st_size} for p in latest_nontest],
    "newer_than_out_main_count": len(newer_than_out_main),
    "newer_than_out_main": [{"path": str(p.relative_to(CHERRY)), "mtime": ts(p.stat().st_mtime)} for p in newer_than_out_main],
    "newer_than_out_earliest_count": len(newer_than_out_earliest),
    "newer_than_out_earliest": [{"path": str(p.relative_to(CHERRY)), "mtime": ts(p.stat().st_mtime)} for p in newer_than_out_earliest],
}
res["out"] = {
    "files_total": len(out_files),
    "earliest_file": {"path": str(out_earliest_file.relative_to(CHERRY)), "mtime": ts(out_earliest_file.stat().st_mtime)},
    "latest_file": {"path": str(out_latest_file.relative_to(CHERRY)), "mtime": ts(out_latest_file.stat().st_mtime)},
    "main_index": stat_rec(out_ref_path),
    "preload_index": stat_rec(CHERRY / "out" / "preload" / "index.js"),
    "renderer_index_html": stat_rec(out_renderer_ref),
    "dir_mtimes": {d: ts((CHERRY / "out" / d).stat().st_mtime) for d in ["main", "preload", "renderer", "proxy"] if (CHERRY / "out" / d).exists()},
}

# markers
main_markers = [
    b"EUREKA_SPAWN_UNSUPPORTED_PACKAGED", b"preserveAvailableContentState", b"decideRendererCrashRecovery",
    b"oom-auto-reload-suppressed", b"preserveDirectoryDisplayName", b"resolveReorderWorkspaceKey",
    b"kernelMirrorCherryId", b"findLiveRootSessionByKernelId", b"listKnownRootSessionIds",
]
main_bytes = out_ref_path.read_bytes()
res["markers_main"] = {m.decode(): main_bytes.count(m) for m in main_markers}

renderer_markers = [
    b"SessionHistoryFetchGate", b"createEurekaUnicodeWidthProvider", b"allowProposedApi", b"eureka-unicode-width-0.2.3",
    b"EUREKA_UNICODE_VERSION", b"convertEol", b"transportObserved", b"finalReplyReconcile", b"nextAllowedAt",
    b"bypassCooldownOnce", b"workspace_key",
]
renderer_files = sorted((CHERRY / "out" / "renderer").rglob("*.js"))
agg = {m.decode(): 0 for m in renderer_markers}
marker_files = {m.decode(): {} for m in renderer_markers}
for rf in renderer_files:
    b = rf.read_bytes()
    for m in renderer_markers:
        c = b.count(m)
        if c:
            agg[m.decode()] += c
            marker_files[m.decode()][str(rf.relative_to(CHERRY)).replace("\\", "/")] = c
tui_assets = sorted((CHERRY / "out" / "renderer" / "assets").glob("tuiTerminal-*.js"))
res["markers_renderer"] = {
    "js_files_scanned": len(renderer_files),
    "aggregate": agg,
    "files_with_hits": marker_files,
    "tuiTerminal_assets": [{"path": str(p.relative_to(CHERRY)).replace("\\", "/"), "size": p.stat().st_size, "mtime": ts(p.stat().st_mtime), "sha256": sha256(p)} for p in tui_assets],
    "tuiTerminal_allowProposedApi": sum(p.read_bytes().count(b"allowProposedApi") for p in tui_assets),
    "tuiTerminal_unicodeProvider": sum(p.read_bytes().count(b"createEurekaUnicodeWidthProvider") for p in tui_assets),
}

# ---------- 2. TUI ----------
tui_root = ROOT / "modules" / "模块16_TUI终端面"
tui_exe = tui_root / "target" / "release" / "eureka-tui.exe"
tui_src_files = []
for dp, dns, fns in os.walk(tui_root):
    dns[:] = [d for d in dns if d not in ("target", "node_modules", "__pycache__", "data", ".git")]
    for fn in fns:
        tui_src_files.append(Path(dp) / fn)
tui_exe_stat = tui_exe.stat()
tui_newer = [p for p in tui_src_files if p.stat().st_mtime > tui_exe_stat.st_mtime]
tui_src_latest = sorted(tui_src_files, key=lambda p: p.stat().st_mtime, reverse=True)[:12]
res["tui"] = {
    "exe": stat_rec(tui_exe),
    "source_files": len(tui_src_files),
    "latest_sources": [{"path": str(p.relative_to(tui_root)).replace("\\", "/"), "mtime": ts(p.stat().st_mtime), "size": p.stat().st_size} for p in tui_src_latest],
    "source_newer_than_exe_count": len(tui_newer),
    "source_newer_than_exe": [{"path": str(p.relative_to(tui_root)).replace("\\", "/"), "mtime": ts(p.stat().st_mtime)} for p in tui_newer],
    "resources_exe": stat_rec(CHERRY / "resources" / "eureka-tui" / "eureka-tui.exe"),
    "mirror_exe": stat_rec(CHERRY / "resources" / "runtime" / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"),
}

# ---------- 3. Static assets outside out ----------
def dir_stats(p: Path):
    if not p.exists():
        return None
    fs = walk_files(p)
    if not fs:
        return {"files": 0}
    latest = max(fs, key=lambda x: x.stat().st_mtime)
    return {"files": len(fs), "bytes": sum(f.stat().st_size for f in fs), "latest_mtime": ts(latest.stat().st_mtime), "latest_rel": str(latest.relative_to(p)).replace("\\", "/")}


def primary_rec(p: Path):
    if not p.exists():
        return None
    return stat_rec(p)


static = {}
for mod in ["模块8_IDE协同面", "模块9_IDE监视宿主", "模块10_黑盒真相感知", "模块12_集群树可视化", "模块13_Homura-s-gun锚点契约"]:
    mroot = ROOT / "modules" / mod
    entry = {}
    if mod == "模块13_Homura-s-gun锚点契约":
        entry["dist_dir"] = dir_stats(mroot / "ui" / "dist")
        entry["dist_index"] = primary_rec(mroot / "ui" / "dist" / "index.js")
        entry["react_src"] = dir_stats(mroot / "ui" / "react" / "src")
        entry["plain_ui_src"] = dir_stats(mroot / "ui" / "src")
        entry["ui_data"] = dir_stats(mroot / "ui" / "data")
        # latest react/src and plain ui/src
        for lbl, sub in [("react_src_latest", mroot / "ui" / "react" / "src"), ("plain_ui_src_latest", mroot / "ui" / "src")]:
            fs = walk_files(sub) if sub.exists() else []
            if fs:
                l = max(fs, key=lambda x: x.stat().st_mtime)
                entry[lbl] = {"path": str(l.relative_to(mroot)).replace("\\", "/"), "mtime": ts(l.stat().st_mtime)}
    else:
        entry["dist_dir"] = dir_stats(mroot / "dist")
        entry["dist_index"] = primary_rec(mroot / "dist" / "index.js")
        entry["src_dir"] = dir_stats(mroot / "src")
        fs = walk_files(mroot / "src") if (mroot / "src").exists() else []
        if fs:
            l = max(fs, key=lambda x: x.stat().st_mtime)
            entry["src_latest"] = {"path": str(l.relative_to(mroot)).replace("\\", "/"), "mtime": ts(l.stat().st_mtime)}
            nontest = [f for f in fs if "__tests__" not in f.parts and not f.name.endswith((".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx"))]
            if nontest:
                ln = max(nontest, key=lambda x: x.stat().st_mtime)
                entry["src_latest_nontest"] = {"path": str(ln.relative_to(mroot)).replace("\\", "/"), "mtime": ts(ln.stat().st_mtime)}
    if mod == "模块9_IDE监视宿主":
        entry["host_dir"] = dir_stats(mroot / "dist" / "host")
        entry["host_files"] = [str(f.relative_to(mroot)).replace("\\", "/") for f in walk_files(mroot / "dist" / "host")] if (mroot / "dist" / "host").exists() else []
    static[mod] = entry
res["static_assets"] = static

# consumption facts from electron.vite.config.ts / extraResources / module13 serve
vite_cfg = (CHERRY / "electron.vite.config.ts").read_text(encoding="utf-8", errors="replace").splitlines()
alias_lines = [f"{i+1}: {l.strip()}" for i, l in enumerate(vite_cfg) if any(x in l for x in ["@ide-panel", "@watcher-host", "@eureka/blackbox", "@eureka/cluster-tree", "@eureka/session-status", "@eureka/hsg-ui"])]
constellation = (ROOT / "modules" / "模块13_Homura-s-gun锚点契约" / "ui" / "constellation.html")
const_l = constellation.read_text(encoding="utf-8", errors="replace").splitlines() if constellation.exists() else []
script_lines = [f"{i+1}: {l.strip()}" for i, l in enumerate(const_l) if "script" in l and ("src/" in l or "constellation" in l)]
serve_py = ROOT / "modules" / "模块13_Homura-s-gun锚点契约" / "ui" / "serve.py"
serve_l = serve_py.read_text(encoding="utf-8", errors="replace").splitlines() if serve_py.exists() else []
snap_lines = [f"{i+1}: {l.strip()}" for i, l in enumerate(serve_l) if "real_snapshot" in l][:6]
res["consumption"] = {
    "vite_alias_lines": alias_lines,
    "module13_constellation_scripts": script_lines,
    "module13_serve_snapshot_lines": snap_lines,
    "module9_host_dir_extraResources_from": "../modules/模块9_IDE监视宿主/dist/host",
}

# ---------- 4. Config / target / hygiene ----------
res["config"] = {}
yml = CHERRY / "electron-builder.yml"
res["config"]["electron_builder_yml"] = stat_rec(yml)
# YAML parse via node
try:
    proc = subprocess.run(
        [str(NODE), str(OUT / "yaml_inspect.js")],
        cwd=str(CHERRY), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, creationflags=0x08000000,
    )
    (OUT / "yaml_inspect.json").write_bytes(proc.stdout)
    res["config"]["yaml_inspect"] = {"rc": proc.returncode, "stderr": proc.stderr.decode("utf-8", errors="replace")[:1000]}
    if proc.returncode == 0:
        res["config"]["yaml_parsed"] = json.loads(proc.stdout.decode("utf-8"))
except Exception as e:
    res["config"]["yaml_inspect_error"] = repr(e)

nsis = CHERRY / "build" / "nsis-installer.nsh"
beta = CHERRY / "build" / "beta-cleanup" / "EurekaBetaCleanup.exe"
res["config"]["nsis_installer"] = stat_rec(nsis)
res["config"]["beta_cleanup_exe"] = stat_rec(beta)
nsis_txt = nsis.read_text(encoding="utf-8", errors="replace")
res["config"]["nsis_refs"] = {
    "has_File_EurekaBetaCleanup": 'File "/oname=EurekaBetaCleanup.exe"' in nsis_txt and "${BUILD_RESOURCES_DIR}\\beta-cleanup\\EurekaBetaCleanup.exe" in nsis_txt,
    "has_vc_redist_path": "resources\\runtime\\bin\\vc_redist.x64.exe" in nsis_txt,
}
pkg = json.loads((CHERRY / "package.json").read_text(encoding="utf-8"))
res["config"]["package"] = {
    "path": str(CHERRY / "package.json"),
    "stat": stat_rec(CHERRY / "package.json"),
    "name": pkg.get("name"),
    "version": pkg.get("version"),
    "main": pkg.get("main"),
    "pack_win_x64": pkg.get("scripts", {}).get("pack:win:x64"),
    "pack_win_x64_preflight": pkg.get("scripts", {}).get("pack:win:x64:preflight"),
    "build_win_x64": pkg.get("scripts", {}).get("build:win:x64"),
}
artifact_js = (CHERRY / "scripts" / "artifact-build-completed.js").read_text(encoding="utf-8", errors="replace")
prod = (res["config"].get("yaml_parsed") or {}).get("productName")
ver = pkg.get("version")
raw_artifact = (res["config"].get("yaml_parsed") or {}).get("nsis_artifactName", "")
expanded = raw_artifact.replace("${productName}", str(prod)).replace("${version}", str(ver)).replace("${arch}", "x64").replace("${ext}", "exe")
res["config"]["artifact"] = {
    "yaml_raw": raw_artifact,
    "expanded_before_rename": expanded,
    "renamer_replaces_spaces": "replace(/ /g, '-')" in artifact_js or 'replace(/ /g, "-")' in artifact_js,
    "expected_after_rename": expanded.replace(" ", "-"),
}

# dist / stray / quarantine
dist = CHERRY / "dist"
res["config"]["dist_entries"] = sorted(os.listdir(dist)) if dist.exists() else "MISSING"
root_entries = os.listdir(CHERRY)
stray_names = ["0", "opt_env.json", "_tmp_e51_o2_verify.mts", "electron.vite.config.1796390734711.mjs"]
stray_present = {n: (n in root_entries) for n in stray_names}
stray_present["electron.vite.config.*.mjs"] = [n for n in root_entries if n.startswith("electron.vite.config.") and n.endswith(".mjs")]
stray_present["ersjopsaAppDataLocalTemprun*"] = [n for n in root_entries if n.startswith("ersjopsaAppDataLocalTemprun")]
stray_present["rcmainservicesagentsserviceschannelssessionStreamIpc*"] = [n for n in root_entries if n.startswith("rcmainservicesagentsserviceschannelssessionStreamIpc")]
stray_present["_tmp_*"] = [n for n in root_entries if n.startswith("_tmp_")]
stray_present["opt_env.json_exists"] = "opt_env.json" in root_entries
res["config"]["root_stray_check"] = stray_present
quar_stray = OUT.parent / "quarantine" / "cherry-root-stray"
quar_dist = OUT.parent / "quarantine" / "dist_20261126"
res["config"]["quarantine"] = {
    "stray_dir": str(quar_stray),
    "stray_exists": quar_stray.exists(),
    "stray_entries": sorted(os.listdir(quar_stray)) if quar_stray.exists() else [],
    "stray_count": len(os.listdir(quar_stray)) if quar_stray.exists() else 0,
    "dist_dir": str(quar_dist),
    "dist_exists": quar_dist.exists(),
    "dist_entries": sorted(os.listdir(quar_dist)) if quar_dist.exists() else [],
    "win_unpacked_exists": (quar_dist / "win-unpacked").exists(),
    "builder_debug_yml": stat_rec(quar_dist / "builder-debug.yml") if (quar_dist / "builder-debug.yml").exists() else None,
}

# selection-hook / node-pty
sel = CHERRY / "node_modules" / "selection-hook" / "build" / "Release" / "selection-hook.node"
pty_dir = CHERRY / "node_modules" / "@homebridge" / "node-pty-prebuilt-multiarch" / "build" / "Release"
pty_files = ["pty.node", "conpty.node", "conpty_console_list.node", "conpty/conpty.dll", "conpty/OpenConsole.exe"]
res["native"] = {
    "selection_hook_node": stat_rec(sel) if sel.exists() else None,
    "node_pty": {f: (pty_dir / f).exists() for f in pty_files},
}

# env
env_keys = [k for k in os.environ if any(s in k.upper() for s in ("EUREKA", "OFFSET", "CSC_", "WIN_SIGN", "CHERRY_CERT", "APPLE_", "SKIP_RUNTIME", "NODE_OPTIONS"))]
res["env"] = {
    "relevant_keys_present": sorted(env_keys),
    "relevant_values": {k: os.environ[k] for k in sorted(env_keys)},
    "dotenv_file_exists": (CHERRY / ".env").exists(),
}

# processes/ports read-only
ports = {}
for port in [23333, 23336, 8770]:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.6)
    try:
        ports[str(port)] = (s.connect_ex(("127.0.0.1", port)) == 0)
    finally:
        s.close()
res["ports"] = ports
res["process_counts"] = {}
try:
    tl = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, creationflags=0x08000000)
    txt = tl.stdout.decode("utf-8", errors="replace")
    for exe in ["electron.exe", "node.exe", "python.exe"]:
        res["process_counts"][exe] = sum(1 for line in txt.splitlines() if line.lower().startswith('"' + exe.lower() + '"'))
except Exception as e:
    res["process_counts"]["error"] = repr(e)

# ---------- 5. preflight rerun (Python -> node) ----------
pf = CHERRY / "scripts" / "packaging-preflight.js"
t0 = time.time()
try:
    proc = subprocess.run(
        [str(NODE), str(pf)], cwd=str(CHERRY), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240, creationflags=0x08000000,
    )
    out_b, err_b, rc, timed_out = proc.stdout, proc.stderr, proc.returncode, False
except subprocess.TimeoutExpired as e:
    out_b, err_b, rc, timed_out = e.stdout or b"", e.stderr or b"", None, True
elapsed = round(time.time() - t0, 2)
out_txt = out_b.decode("utf-8", errors="replace")
err_txt = err_b.decode("utf-8", errors="replace")
(OUT / "preflight_rerun.txt").write_text(f"rc={rc} timed_out={timed_out} elapsed_s={elapsed}\n---STDOUT---\n{out_txt}\n---STDERR---\n{err_txt}\n", encoding="utf-8")
m = re.search(r"PASS=(\d+)\s+WARN=(\d+)\s+FAIL=(\d+)", out_txt)
res["preflight"] = {
    "node": str(NODE),
    "rc": rc,
    "timed_out": timed_out,
    "elapsed_s": elapsed,
    "stdout_bytes": len(out_b),
    "stderr_bytes": len(err_b),
    "summary": {"PASS": int(m.group(1)) if m else None, "WARN": int(m.group(2)) if m else None, "FAIL": int(m.group(3)) if m else None},
    "pass_lines": sum(1 for l in out_txt.splitlines() if "[PASS]" in l),
    "warn_lines": sum(1 for l in out_txt.splitlines() if "[WARN]" in l),
    "fail_lines": sum(1 for l in out_txt.splitlines() if "[FAIL]" in l),
    "fail_or_warn_excerpt": [l.strip() for l in out_txt.splitlines() if "[FAIL]" in l or "[WARN]" in l][:30],
}
(OUT / "freshness_result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "generated_at": res["generated_at"],
    "cherry_build_inputs": {k: res["cherry_build_inputs"][k] for k in ["src_files", "packages_files", "newer_than_out_main_count", "newer_than_out_earliest_count", "latest_overall"]},
    "out": res["out"],
    "markers_main": res["markers_main"],
    "markers_renderer": {"js_files_scanned": res["markers_renderer"]["js_files_scanned"], "aggregate": res["markers_renderer"]["aggregate"], "tuiTerminal_assets": res["markers_renderer"]["tuiTerminal_assets"], "tuiTerminal_allowProposedApi": res["markers_renderer"]["tuiTerminal_allowProposedApi"], "tuiTerminal_unicodeProvider": res["markers_renderer"]["tuiTerminal_unicodeProvider"]},
    "tui": res["tui"],
    "static_assets": res["static_assets"],
    "consumption": res["consumption"],
    "config": {k: res["config"][k] for k in res["config"] if k not in ("yaml_parsed",)},
    "native": res["native"],
    "env": res["env"],
    "ports": res["ports"],
    "process_counts": res["process_counts"],
    "preflight": res["preflight"],
}, ensure_ascii=False, indent=2))
