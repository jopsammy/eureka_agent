import hashlib
import json
import os
import pathlib
import shutil
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
RT = CHERRY / "resources" / "runtime"
TUI_DIR = CHERRY / "resources" / "eureka-tui"
SRC_MOD = ROOT / "modules" / "模块i_EurekaProkaryon" / "session"
DST_MOD = RT / "modules" / "模块i_EurekaProkaryon" / "session"
SRC_TUI = ROOT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"
EVID = ROOT / "test_reports" / "packaging_prep_20261218" / "prepack_recheck"
EVID.mkdir(parents=True, exist_ok=True)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def fi(p, with_hash=False):
    p = pathlib.Path(p)
    if not p.exists():
        return {"exists": False, "path": str(p)}
    st = p.stat()
    d = {
        "exists": True,
        "path": str(p),
        "size": st.st_size,
        "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
    }
    if with_hash:
        d["sha256"] = sha256_file(p)
    return d


def tree_stats(p):
    files = 0
    total = 0
    for cur, dirs, fs in os.walk(p):
        for f in fs:
            fp = os.path.join(cur, f)
            try:
                st = os.lstat(fp)
                files += 1
                total += st.st_size
            except OSError:
                pass
    return {"files": files, "bytes": total}


def processes():
    import subprocess

    ps = (
        "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'node|electron|python|eureka-tui' } "
        "| Select-Object ProcessId,Name,CommandLine | ConvertTo-Json -Depth 3"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    try:
        data = json.loads(proc.stdout) if proc.stdout.strip() else []
    except Exception:
        data = []
    if isinstance(data, dict):
        data = [data]
    out = []
    for item in data:
        cmd = (item.get("CommandLine") or "")[:220]
        out.append({"pid": item.get("ProcessId"), "name": item.get("Name"), "cmd": cmd})
    return out


result = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}

result["source_vs_staged_session"] = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    result["source_vs_staged_session"][name] = {
        "source": fi(SRC_MOD / name, with_hash=True),
        "staged": fi(DST_MOD / name, with_hash=True),
        "staged_mirror": fi(RT / "modules" / "模块i_EurekaProkaryon" / "session" / name, with_hash=True),
    }

result["tui"] = {
    "release_src": fi(SRC_TUI, with_hash=True),
    "staged_resources_eureka_tui": fi(TUI_DIR / "eureka-tui.exe", with_hash=True),
    "staged_mirror": fi(
        RT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe", with_hash=True
    ),
}

manifest_path = RT / "manifest.json"
manifest = {}
try:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
except Exception as exc:
    manifest = {"parse_error": str(exc)}
result["manifest"] = {
    "file": fi(manifest_path),
    "generatedAt": manifest.get("generatedAt"),
    "components_tui": (manifest.get("components") or {}).get("tui"),
    "components_modules": {
        k: (manifest.get("components") or {}).get("modules", {}).get(k)
        for k in ["sha256", "size", "fileCount", "version"]
    },
    "modulesMirror": {
        "moduleCount": (manifest.get("modulesMirror") or {}).get("moduleCount"),
        "totalFiles": (manifest.get("modulesMirror") or {}).get("totalFiles"),
        "totalBytes": (manifest.get("modulesMirror") or {}).get("totalBytes"),
    },
}

result["runtime_tree"] = {"total": tree_stats(RT)}
# avoid counting 1.8GB hash, just stats
out_main = CHERRY / "out" / "main" / "index.js"
out_info = fi(out_main, with_hash=True)
if out_info.get("exists"):
    b = out_main.read_bytes()
    out_info["markers"] = {
        "model_context_overflow": b"model_context_overflow" in b,
        "last_prompt_tokens": b"last_prompt_tokens" in b,
        "MAX_AUTO_COMPACTION_PER_TURN": b"MAX_AUTO_COMPACTION_PER_TURN" in b,
    }
result["out_main_index_js"] = out_info
result["dist_entries"] = sorted(p.name for p in (CHERRY / "dist").iterdir()) if (CHERRY / "dist").exists() else []
result["setup_exe_hits"] = [
    str(p)
    for base in [CHERRY / "dist", CHERRY / "out"]
    if base.exists()
    for p in base.rglob("*.exe")
]
try:
    result["package_json_version"] = json.loads((CHERRY / "package.json").read_text(encoding="utf-8")).get("version")
except Exception as exc:
    result["package_json_version"] = f"ERROR:{exc}"

tc = []
for p in (ROOT / "modules").rglob("test_context_*.py"):
    tc.append(str(p.relative_to(ROOT)).replace("\\", "/"))
result["source_test_context_files"] = sorted(tc)

result["dev_processes"] = processes()
result["dev_bound"] = {
    "start_dev_running": any("start_dev.py" in (p["cmd"] or "") for p in result["dev_processes"]),
    "electron_vite_preview": any("electron-vite.js preview" in (p["cmd"] or "") for p in result["dev_processes"]),
    "electron_running": any(p["name"] == "electron.exe" for p in result["dev_processes"]),
    "eureka_tui_running": any((p["name"] or "").lower() == "eureka-tui.exe" for p in result["dev_processes"]),
    "kernel_server_src": any("session\\server.py" in (p["cmd"] or "") or "session/server.py" in (p["cmd"] or "") for p in result["dev_processes"]),
    "process_count": len(result["dev_processes"]),
}

for label in ["start_dev_latest.log", "runtime_ports.json"]:
    p = ROOT / "test_reports" / label
    result.setdefault("dev_artifacts", {})[label] = fi(p)

# disk / memory
try:
    result["disk_free_bytes"] = {d: shutil.disk_usage(d).free for d in ["C:\\", "D:\\"]}
except Exception as exc:
    result["disk_free_bytes_error"] = str(exc)

# openapi generated file pre-state (to prove read-only check)
result["openapi_spec"] = fi(CHERRY / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json", with_hash=True)

(EVID / "pre_refresh_snapshot.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("PRE_SNAPSHOT_DONE")
print(
    json.dumps(
        {
            "timestamp": result["timestamp"],
            "exec_eq": result["source_vs_staged_session"]["execution.py"]["source"].get("sha256")
            == result["source_vs_staged_session"]["execution.py"]["staged"].get("sha256"),
            "tui_staged_sha": result["tui"]["staged_resources_eureka_tui"].get("sha256"),
            "tui_release_sha": result["tui"]["release_src"].get("sha256"),
            "manifest_mtime": result["manifest"]["file"].get("mtime"),
            "manifest_generatedAt": result["manifest"]["generatedAt"],
            "dev_bound": result["dev_bound"],
            "out_main_markers": result["out_main_index_js"].get("markers"),
            "dist_entries": result["dist_entries"],
            "setup_exe_hits": result["setup_exe_hits"],
            "source_test_context_files": result["source_test_context_files"],
            "package_json_version": result["package_json_version"],
        },
        ensure_ascii=False,
        indent=2,
    )
)
