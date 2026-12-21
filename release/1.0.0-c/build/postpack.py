import ctypes
import datetime
import hashlib
import json
import os
import shutil
import subprocess

from ctypes import wintypes

REPO = r"D:\eureka_agent"
CH = r"D:\eureka_agent\cherry-studio-v1.9"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_c"
BUILD = os.path.join(REL, "build")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def info(path, do_hash=True):
    if not os.path.exists(path):
        return {"path": path, "status": "MISSING"}
    st = os.stat(path)
    d = {
        "path": path,
        "status": "EXISTS",
        "size": st.st_size,
        "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
    }
    if os.path.isfile(path) and do_hash:
        d["sha256"] = sha256(path)
    return d


def scan_bytes(path, needles):
    if isinstance(needles, dict):
        items = list(needles.items())
        res = {k: False for k, _ in items}
        pats = [(k, v) for k, v in items]
    else:
        res = {n: False for n in needles}
        pats = [(n, n) for n in needles]
    if not os.path.exists(path):
        return res
    overlap = max(len(v) for _, v in pats)
    carry = b""
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            buf = carry + chunk
            for k, n in pats:
                if not res[k] and n in buf:
                    res[k] = True
            carry = buf[-overlap:]
    return res


def pe_version_info(path):
    ps = (
        "$v=(Get-Item -LiteralPath '" + path.replace("'", "''") + "').VersionInfo;"
        "$o=[ordered]@{FileVersion=$v.FileVersion;ProductVersion=$v.ProductVersion;ProductName=$v.ProductName;"
        "FileDescription=$v.FileDescription;CompanyName=$v.CompanyName;OriginalFilename=$v.OriginalFilename};"
        "$o | ConvertTo-Json -Compress"
    )
    cp = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, creationflags=0x08000000)
    try:
        return json.loads(cp.stdout.strip())
    except Exception:
        return {"rc": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr}


def read_pe_manifest(path):
    """Read RT_MANIFEST (24) resource via LoadLibraryExW LOAD_LIBRARY_AS_DATAFILE (no execution)."""
    out = {"ok": False}
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.LoadLibraryExW.restype = wintypes.HMODULE
    k32.LoadLibraryExW.argtypes = [wintypes.LPCWSTR, wintypes.HANDLE, wintypes.DWORD]
    k32.FindResourceW.restype = wintypes.HRSRC
    k32.FindResourceW.argtypes = [wintypes.HMODULE, ctypes.c_void_p, ctypes.c_void_p]
    k32.LoadResource.restype = wintypes.HGLOBAL
    k32.LoadResource.argtypes = [wintypes.HMODULE, wintypes.HRSRC]
    k32.LockResource.restype = ctypes.c_void_p
    k32.LockResource.argtypes = [wintypes.HGLOBAL]
    k32.SizeofResource.restype = wintypes.DWORD
    k32.SizeofResource.argtypes = [wintypes.HMODULE, wintypes.HRSRC]
    k32.FreeLibrary.argtypes = [wintypes.HMODULE]
    h = k32.LoadLibraryExW(path, None, 0x00000002 | 0x00000020)
    if not h:
        out["error"] = f"LoadLibraryExW failed err={ctypes.get_last_error()}"
        return out
    try:
        hr = k32.FindResourceW(h, ctypes.c_void_p(24), ctypes.c_void_p(1))
        if not hr:
            out["error"] = f"FindResourceW(RT_MANIFEST) failed err={ctypes.get_last_error()}"
            return out
        size = k32.SizeofResource(h, hr)
        ptr = k32.LockResource(k32.LoadResource(h, hr))
        if not ptr or not size:
            out["error"] = "LoadResource/LockResource failed"
            return out
        data = ctypes.string_at(ptr, size)
        out["ok"] = True
        out["size"] = size
        out["text"] = data.decode("utf-8", errors="replace")
    finally:
        k32.FreeLibrary(h)
    return out


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds")}
res["pack_meta"] = json.load(open(os.path.join(BUILD, "pack_meta.json"), encoding="utf-8"))

dist = os.path.join(CH, "dist")
entries = []
total = 0
if os.path.exists(dist):
    for dp, dn, fn in os.walk(dist):
        for f in fn:
            fp = os.path.join(dp, f)
            sz = os.path.getsize(fp)
            total += sz
            entries.append({"rel": os.path.relpath(fp, dist), "size": sz})
res["dist"] = {
    "exists": os.path.exists(dist),
    "top": sorted(os.listdir(dist)) if os.path.exists(dist) else [],
    "files": len(entries),
    "bytes": total,
}
top_info = []
for name in res["dist"]["top"]:
    p = os.path.join(dist, name)
    if os.path.isfile(p):
        top_info.append(info(p))
    else:
        s = {"exists": os.path.exists(p), "files": 0, "bytes": 0}
        for dp, dn, fn in os.walk(p):
            for f in fn:
                s["files"] += 1
                try:
                    s["bytes"] += os.path.getsize(os.path.join(dp, f))
                except OSError:
                    pass
        top_info.append({"path": p, "status": "DIR", "files": s["files"], "bytes": s["bytes"], "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds")})
res["dist_top_info"] = top_info
res["residue_check"] = {
    "nsis_7z_present": any(e["rel"].lower().endswith(".nsis.7z") for e in entries),
    "uninstaller_present": any("__uninstaller" in e["rel"].lower() for e in entries),
    "old_version_entries": [e["rel"] for e in entries if "1.0.0-a" in e["rel"] or "1.0.0-b" in e["rel"]],
    "unexpected_top": [n for n in res["dist"]["top"] if n not in ("Eureka-Agent-1.0.0-c-x64-setup.exe", "builder-debug.yml", "win-unpacked")],
}

setup_rel = "Eureka-Agent-1.0.0-c-x64-setup.exe"
setup_path = os.path.join(dist, setup_rel)
res["setup_exe"] = info(setup_path)
if os.path.exists(setup_path):
    with open(setup_path, "rb") as f:
        head = f.read(2)
    res["setup_exe"]["pe_magic"] = head.decode("latin1")
    res["setup_exe"]["is_mz"] = head == b"MZ"
    res["setup_exe"]["version_info"] = pe_version_info(setup_path)
    man = read_pe_manifest(setup_path)
    res["setup_exe"]["manifest"] = {
        "ok": man.get("ok"),
        "size": man.get("size"),
        "error": man.get("error"),
        "contains_level_requireAdministrator": 'level="requireAdministrator"' in (man.get("text") or ""),
        "contains_requireAdministrator": "requireAdministrator" in (man.get("text") or ""),
        "text_head": (man.get("text") or "")[:1200],
    }
    raw = scan_bytes(setup_path, {
        "ascii_requireAdministrator": b"requireAdministrator",
        "utf8_level_requireAdministrator": b'level="requireAdministrator"',
        "utf16le_requireAdministrator": "requireAdministrator".encode("utf-16-le"),
        "utf8_8gb_text": "系统最小内存建议为 8GB".encode("utf-8"),
        "utf16le_8gb_text": "系统最小内存建议为 8GB".encode("utf-16-le"),
        "ascii_Eureka-Diagnostics": b"Eureka-Diagnostics",
        "utf8_export_diag": "导出诊断包".encode("utf-8"),
    })
    res["setup_exe"]["raw_scan"] = {k.decode() if isinstance(k, bytes) else k: v for k, v in raw.items()}

bd = os.path.join(dist, "builder-debug.yml")
res["builder_debug_yml"] = info(bd)
if os.path.exists(bd):
    txt = open(bd, encoding="utf-8", errors="replace").read()
    res["builder_debug_yml"]["mentions_1_0_0_c"] = "1.0.0-c" in txt
    res["builder_debug_yml"]["is_patterns_only"] = ("firstOrDefaultFilePatterns" in txt)

wu = os.path.join(dist, "win-unpacked")
wu_files = 0
wu_bytes = 0
if os.path.exists(wu):
    for dp, dn, fn in os.walk(wu):
        for f in fn:
            wu_files += 1
            try:
                wu_bytes += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
res["win_unpacked"] = {"exists": os.path.exists(wu), "files": wu_files, "bytes": wu_bytes}
wr = os.path.join(wu, "resources")
wrt = os.path.join(wr, "runtime")

# pth in win-unpacked
pth_p = os.path.join(wrt, "python", "python313._pth")
pth_txt = open(pth_p, encoding="utf-8", errors="replace").read() if os.path.exists(pth_p) else ""
res["win_pth"] = {
    "path": pth_p,
    "exists": os.path.exists(pth_p),
    "text": pth_txt,
    "has_rel_modules": "..\\modules" in pth_txt.replace("/", "\\"),
    "has_drive_abs": any(l.strip()[:1].isalpha() and l.strip()[1:2] == ":" for l in pth_txt.splitlines() if l.strip()),
}

# bridge_guardian in win-unpacked
bg_src = os.path.join(REPO, "bridge_guardian.py")
bg_win = os.path.join(wrt, "bridge_guardian.py")
res["bridge_guardian"] = {"source": info(bg_src), "win_unpacked": info(bg_win)}
res["bridge_guardian"]["same_sha"] = res["bridge_guardian"]["source"].get("sha256") == res["bridge_guardian"]["win_unpacked"].get("sha256")

# aep pool in win-unpacked
pool_win = os.path.join(wrt, "modules", "模块i_EurekaProkaryon", "aep", "pool.py")
pool_src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "aep", "pool.py")
pt = open(pool_win, encoding="utf-8", errors="replace").read() if os.path.exists(pool_win) else ""
res["aep_pool"] = {
    "source": info(pool_src),
    "win_unpacked": info(pool_win),
    "has_new_entry": "模块i_EurekaProkaryon.aep.shard_worker" in pt,
    "has_old_bare_cmd": '"-m", "aep.shard_worker"' in pt,
    "worker_cmd_return_lines": [l.strip() for l in pt.splitlines() if "return [sys.executable" in l or "_worker_cmd" in l][:8],
}
res["aep_pool"]["same_sha"] = res["aep_pool"]["source"].get("sha256") == res["aep_pool"]["win_unpacked"].get("sha256")

# manifest
man_p = os.path.join(wrt, "manifest.json")
res["win_manifest"] = info(man_p)
if os.path.exists(man_p):
    mj = json.load(open(man_p, encoding="utf-8"))
    comps = mj.get("components") or {}
    res["win_manifest"].update({
        "keys": list(mj.keys()),
        "generatedAt": mj.get("generatedAt"),
        "components_keys": list(comps.keys()),
        "bridge_guardian_component": comps.get("bridge_guardian"),
        "modulesMirror_summary": {k: (mj.get("modulesMirror") or {}).get(k) for k in ["mode", "moduleCount", "totalFiles", "totalBytes"]},
        "components_modules": {k: {kk: (comps.get(k) or {}).get(kk) for kk in ["files", "size", "fileCount", "paths", "sha256"]} for k in comps if k in ("modules", "public", "templates", "tui", "git", "python")},
    })
res["staged_manifest"] = info(os.path.join(CH, "resources", "runtime", "manifest.json"))

# app.asar markers
app_asar = os.path.join(wr, "app.asar")
res["app_asar"] = info(app_asar)
if os.path.exists(app_asar):
    needles = {
        "eureka-diagnostics:export": b"eureka-diagnostics:export",
        "Eureka-Diagnostics": b"Eureka-Diagnostics",
        "EurekaDiagnostics": b"EurekaDiagnostics",
        "export_diag_zh_utf8": "导出诊断包".encode("utf-8"),
        "prewarm_failed_zh_utf8": "预热未完成".encode("utf-8"),
        "system_memory_tight_zh_utf8": "系统内存偏紧".encode("utf-8"),
        "resource_tight": b"resource_tight",
        "model_context_overflow": b"model_context_overflow",
        "EUREKA_SPAWN_UNSUPPORTED_PACKAGED": b"EUREKA_SPAWN_UNSUPPORTED_PACKAGED",
    }
    sc = scan_bytes(app_asar, list(needles.values()))
    res["app_asar"]["raw_scan"] = {k: sc[needles[k]] for k in needles}
    res["app_asar"]["scan_note"] = "raw byte scan (UTF-8 for Chinese); no extraction/modification"

# out/main/index.js
out_idx = os.path.join(CH, "out", "main", "index.js")
res["out_main_index"] = info(out_idx)
if os.path.exists(out_idx):
    needles = {
        "eureka-diagnostics:export": b"eureka-diagnostics:export",
        "Eureka-Diagnostics": b"Eureka-Diagnostics",
        "EurekaDiagnostics": b"EurekaDiagnostics",
        "resource_tight": b"resource_tight",
        "model_context_overflow": b"model_context_overflow",
        "EUREKA_SPAWN_UNSUPPORTED_PACKAGED": b"EUREKA_SPAWN_UNSUPPORTED_PACKAGED",
    }
    sc = scan_bytes(out_idx, list(needles.values()))
    res["out_main_index"]["raw_scan"] = {k: sc[needles[k]] for k in needles}
diag_src = os.path.join(CH, "src", "main", "services", "EurekaDiagnostics.ts")
res["diag_src"] = info(diag_src)
if os.path.exists(diag_src) and os.path.exists(out_idx):
    res["diag_src_mtime_before_out"] = os.stat(diag_src).st_mtime < os.stat(out_idx).st_mtime

# out/renderer markers
rend_dir = os.path.join(CH, "out", "renderer")
rend_hits = []
if os.path.isdir(rend_dir):
    needle_list = [("导出诊断包".encode("utf-8"), "export_diag_zh"), ("预热未完成".encode("utf-8"), "prewarm_failed_zh"), (b"eureka-diagnostics:export", "diag_channel"), (b"resource_tight", "resource_tight")]
    for dp, dn, fn in os.walk(rend_dir):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                if os.path.getsize(fp) > 80 * 1024 * 1024:
                    continue
                b = open(fp, "rb").read()
                hit = [label for nb, label in needle_list if nb in b]
                if hit:
                    rend_hits.append({"file": os.path.relpath(fp, CH), "hits": hit})
            except OSError:
                pass
res["renderer_hits"] = rend_hits[:40]
res["renderer_hit_count"] = len(rend_hits)

# provider / TUI / KEEP
pcs = []
if os.path.exists(wr):
    for dp, dn, fn in os.walk(wr):
        if "provider_contract.json" in fn:
            fp = os.path.join(dp, "provider_contract.json")
            try:
                d = json.load(open(fp, encoding="utf-8"))
                ctx = d.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
            except Exception as e:
                ctx = f"ERR {e}"
            pcs.append({"path": fp, "sha256": sha256(fp), "deepseek_flash_context": ctx, "size": os.path.getsize(fp)})
res["win_provider_contracts"] = pcs
tui_wu = os.path.join(wr, "eureka-tui", "eureka-tui.exe")
res["win_tui_exe"] = info(tui_wu)
keep_win = os.path.join(wrt, "git", "tmp", "KEEP.txt")
res["keep_txt"] = {"path": keep_win, **info(keep_win), "tmp_is_dir": os.path.isdir(os.path.join(wrt, "git", "tmp"))}

# session three files
sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", name)
    winp = os.path.join(wrt, "modules", "模块i_EurekaProkaryon", "session", name)
    staged = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", name)
    si, wi, sti = info(src), info(winp), info(staged)
    sess[name] = {"source_sha256": si.get("sha256"), "win_sha256": wi.get("sha256"), "staged_sha256": sti.get("sha256"), "all_equal": si.get("sha256") == wi.get("sha256") == sti.get("sha256") and si.get("sha256") is not None}
res["session_three_files"] = sess

# openapi
res["openapi_spec"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_spec"]["unchanged"] = res["openapi_spec"].get("sha256") == "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"

# contamination
hits = []
for root in [wr, os.path.join(CH, "resources")]:
    if os.path.exists(root):
        for dp, dn, fn in os.walk(root):
            for f in fn:
                if f.startswith("test_context_") and f.endswith(".py"):
                    hits.append(os.path.join(dp, f))
forbidden = {"pycache_dirs": 0, "pyc_files": 0, "test_context": 0}
if os.path.exists(wrt):
    for dp, dn, fn in os.walk(wrt):
        if os.path.basename(dp) == "__pycache__":
            forbidden["pycache_dirs"] += 1
        for f in fn:
            if f.endswith((".pyc", ".pyo")):
                forbidden["pyc_files"] += 1
            if f.startswith("test_context_"):
                forbidden["test_context"] += 1
res["test_context_py_hits"] = sorted(set(hits))
res["win_runtime_forbidden_counts"] = forbidden

# pack log scan
ll = open(os.path.join(BUILD, "pack.log"), encoding="utf-8", errors="replace").read().splitlines()
res["pack_log_scan"] = {
    "total_lines": len(ll),
    "warning_6000_hits": [l[:240] for l in ll if "warning 6000" in l],
    "warning_6001_hits": [l[:240] for l in ll if "warning 6001" in l],
    "error_marker_hits": [l[:240] for l in ll if any(k in l for k in ["⨯", "Error:", "ERR_ELECTRON", "ELIFECYCLE", "Exit code: 1", "failedTask"])],
    "skip_runtime_stage_evidence": [l[:240] for l in ll if "EUREKA_SKIP_RUNTIME_STAGE" in l or "跳过暂存" in l],
    "staging_summary": [l[:240] for l in ll if "runtime stage" in l or "runtime bundle" in l or "bridge_guardian" in l],
    "nsis_rename_lines": [l[:300] for l in ll if "rename file" in l.lower() or "building        target=nsis" in l or "__uninstaller" in l or "setup.exe" in l and "signing" in l],
    "nonfatal_warnings": [l[:220] for l in ll if any(k in l for k in ["Unknown env config", "[EVAL] Warning", "DEP0190", "dependency not found"])],
}

# ---------- packaged python smoke tests ----------
smoke = {"cwd": os.path.join(BUILD, "smoke_cwd"), "python": os.path.join(wrt, "python", "python.exe"), "tests": {}}
os.makedirs(smoke["cwd"], exist_ok=True)
py = smoke["python"]
env = os.environ.copy()
for k in ["PYTHONPATH", "PYTHONHOME", "EUREKA_SPECTRUM_OFFSET", "EUREKA_SKIP_RUNTIME_STAGE", "EUREKA_INSTANCE_TAG"]:
    env.pop(k, None)
env["PYTHONDONTWRITEBYTECODE"] = "1"
smoke["env_note"] = "PYTHONPATH/PYTHONHOME removed; EUREKA_* removed; PYTHONDONTWRITEBYTECODE=1 to avoid writing pycache into dist"
if os.path.exists(py):
    rt_abs = wrt
    tests = [
        ("find_spec", [py, "-c", "import importlib.util; print(importlib.util.find_spec('模块0_核适配层')); print(importlib.util.find_spec('模块i_EurekaProkaryon'))"]),
        ("kernel_standalone_status", [py, "-m", "模块0_核适配层.u0_kernel_standalone", "--status"]),
        ("import_bridge_guardian", [py, "-c", "import sys; sys.path.insert(0, r'" + rt_abs + "'); import bridge_guardian; print(bridge_guardian.__file__)"]),
        ("shard_worker_help", [py, "-m", "模块i_EurekaProkaryon.aep.shard_worker", "--help"]),
    ]
    for name, cmd in tests:
        t0 = datetime.datetime.now()
        try:
            cp = subprocess.run(cmd, cwd=smoke["cwd"], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, creationflags=0x08000000)
            smoke["tests"][name] = {
                "cmd": cmd,
                "rc": cp.returncode,
                "elapsed_sec": round((datetime.datetime.now() - t0).total_seconds(), 2),
                "stdout": cp.stdout[-3000:],
                "stderr": cp.stderr[-3000:],
            }
        except subprocess.TimeoutExpired as e:
            smoke["tests"][name] = {"cmd": cmd, "rc": None, "timeout": True, "stdout": (e.stdout or "")[-1000:] if isinstance(e.stdout, str) else "", "stderr": (e.stderr or "")[-1000:] if isinstance(e.stderr, str) else ""}
else:
    smoke["error"] = "packaged python.exe missing"
# post-smoke pollution check
post_forbidden = {"pycache_dirs": 0, "pyc_files": 0}
if os.path.exists(wrt):
    for dp, dn, fn in os.walk(wrt):
        if os.path.basename(dp) == "__pycache__":
            post_forbidden["pycache_dirs"] += 1
        for f in fn:
            if f.endswith((".pyc", ".pyo")):
                post_forbidden["pyc_files"] += 1
smoke["post_smoke_pollution"] = post_forbidden
res["smoke"] = smoke

out_json = os.path.join(BUILD, "postpack_evidence.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

L = [f"1.0.0-c postpack evidence @ {res['timestamp']}"]
L.append(f"pack rc={res['pack_meta']['rc']} timed_out={res['pack_meta']['timed_out']} elapsed={res['pack_meta']['elapsed_sec']}s start={res['pack_meta']['start']} end={res['pack_meta']['end']} lines={res['pack_meta']['lines']}")
L.append(f"dist exists={res['dist']['exists']} files={res['dist']['files']} bytes={res['dist']['bytes']} top={res['dist']['top']}")
L.append("DIST TOP:")
for t in top_info:
    if t.get("status") == "DIR":
        L.append(f"  DIR {t['path']} files={t['files']} bytes={t['bytes']}")
    elif t.get("status") == "EXISTS":
        L.append(f"  FILE {t['path']} size={t['size']} mtime={t['mtime']} sha256={t.get('sha256','')}")
L.append("RESIDUE: " + json.dumps(res["residue_check"], ensure_ascii=False))
L.append("SETUP EXE: " + json.dumps(res["setup_exe"], ensure_ascii=False))
L.append("builder-debug.yml: " + json.dumps(res["builder_debug_yml"], ensure_ascii=False))
L.append("win-unpacked: " + json.dumps(res["win_unpacked"], ensure_ascii=False))
L.append("win pth: " + json.dumps(res["win_pth"], ensure_ascii=False))
L.append("bridge_guardian: " + json.dumps(res["bridge_guardian"], ensure_ascii=False))
L.append("aep_pool: " + json.dumps(res["aep_pool"], ensure_ascii=False))
L.append("win manifest: " + json.dumps(res["win_manifest"], ensure_ascii=False))
L.append("staged manifest: " + json.dumps(res["staged_manifest"], ensure_ascii=False))
L.append("app.asar: " + json.dumps(res["app_asar"], ensure_ascii=False))
L.append("out/main/index.js: " + json.dumps(res["out_main_index"], ensure_ascii=False))
L.append("diag src: " + json.dumps(res["diag_src"], ensure_ascii=False) + " mtime_before_out=" + str(res.get("diag_src_mtime_before_out")))
L.append("renderer hits: " + json.dumps(res["renderer_hits"], ensure_ascii=False))
L.append("provider contracts: " + json.dumps(res["win_provider_contracts"], ensure_ascii=False))
L.append("win TUI: " + json.dumps(res["win_tui_exe"], ensure_ascii=False))
L.append("KEEP.txt: " + json.dumps(res["keep_txt"], ensure_ascii=False))
L.append("session three: " + json.dumps(res["session_three_files"], ensure_ascii=False))
L.append("openapi: " + json.dumps(res["openapi_spec"], ensure_ascii=False))
L.append("test_context hits: " + json.dumps(res["test_context_py_hits"], ensure_ascii=False) + " forbidden=" + json.dumps(res["win_runtime_forbidden_counts"]))
L.append("PACK LOG SCAN: " + json.dumps(res["pack_log_scan"], ensure_ascii=False))
L.append("SMOKE TESTS:")
for name, t in smoke["tests"].items():
    L.append(f"  [{name}] rc={t.get('rc')} elapsed={t.get('elapsed_sec')}s")
    if t.get("stdout"):
        L.append("    stdout: " + t["stdout"].strip().replace("\n", " | ")[:800])
    if t.get("stderr"):
        L.append("    stderr: " + t["stderr"].strip().replace("\n", " | ")[:800])
L.append("smoke post pollution: " + json.dumps(smoke.get("post_smoke_pollution"), ensure_ascii=False))

with open(os.path.join(BUILD, "postpack_evidence.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L))
print("WROTE", out_json, os.path.join(BUILD, "postpack_evidence.txt"))
