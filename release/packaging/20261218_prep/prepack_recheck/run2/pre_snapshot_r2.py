import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
RT = CHERRY / "resources" / "runtime"
TUI_DIR = CHERRY / "resources" / "eureka-tui"
SRC_MOD = ROOT / "modules" / "模块i_EurekaProkaryon" / "session"
SRC_PC = ROOT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
DST_PC = RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
SRC_TUI = ROOT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"
SRC_TS = CHERRY / "src" / "main" / "services" / "agents" / "services" / "EurekaAgentService.ts"
EVID = ROOT / "test_reports" / "packaging_prep_20261218" / "prepack_recheck" / "run2"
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
        "mtime_ns": st.st_mtime_ns,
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
    return [
        {"pid": i.get("ProcessId"), "name": i.get("Name"), "cmd": (i.get("CommandLine") or "")[:220]}
        for i in data
    ]


result = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}

# provider_contract pre state (old staged copy + source)
pc_old = json.loads(DST_PC.read_text(encoding="utf-8-sig")) if DST_PC.exists() else None
pc_src = json.loads(SRC_PC.read_text(encoding="utf-8-sig")) if SRC_PC.exists() else None
result["provider_contract"] = {
    "source": fi(SRC_PC, with_hash=True),
    "staged": fi(DST_PC, with_hash=True),
    "source_json": pc_src,
    "staged_json_before": pc_old,
}

# session pre state
sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    sess[name] = {
        "source": fi(SRC_MOD / name, with_hash=True),
        "staged": fi(RT / "modules" / "模块i_EurekaProkaryon" / "session" / name, with_hash=True),
    }
result["session_files"] = sess

result["tui"] = {
    "release_src": fi(SRC_TUI, with_hash=True),
    "staged_resources_eureka_tui": fi(TUI_DIR / "eureka-tui.exe", with_hash=True),
    "staged_mirror": fi(
        RT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe", with_hash=True
    ),
}

mp = RT / "manifest.json"
manifest = json.loads(mp.read_text(encoding="utf-8-sig")) if mp.exists() else {}
result["manifest"] = {
    "file": fi(mp),
    "generatedAt": manifest.get("generatedAt"),
    "components_tui": (manifest.get("components") or {}).get("tui"),
    "components_modules": {
        k: ((manifest.get("components") or {}).get("modules") or {}).get(k)
        for k in ["sha256", "size", "fileCount", "version"]
    },
    "components_templates_version": ((manifest.get("components") or {}).get("templates") or {}).get("version"),
    "modulesMirror": {
        "moduleCount": (manifest.get("modulesMirror") or {}).get("moduleCount"),
        "totalFiles": (manifest.get("modulesMirror") or {}).get("totalFiles"),
        "totalBytes": (manifest.get("modulesMirror") or {}).get("totalBytes"),
    },
}

result["runtime_tree"] = {"total": tree_stats(RT)}

out_main = CHERRY / "out" / "main" / "index.js"
oi = fi(out_main, with_hash=True)
if oi.get("exists"):
    b = out_main.read_bytes()
    oi["markers"] = {
        "model_context_overflow": b"model_context_overflow" in b,
        "last_prompt_tokens": b"last_prompt_tokens" in b,
        "MAX_AUTO_COMPACTION_PER_TURN": b"MAX_AUTO_COMPACTION_PER_TURN" in b,
    }
result["out_main_index_js"] = oi
result["eureka_agent_service_ts"] = fi(SRC_TS, with_hash=True)
if SRC_TS.exists():
    ts_text = SRC_TS.read_text(encoding="utf-8", errors="replace")
    result["eureka_agent_service_markers"] = {
        "terminalErrorCodeOfState": "terminalErrorCodeOfState" in ts_text,
        "terminalReasonOfState": "terminalReasonOfState" in ts_text,
    }

result["dist_entries"] = sorted(p.name for p in (CHERRY / "dist").iterdir()) if (CHERRY / "dist").exists() else []
result["setup_exe_hits"] = [
    str(p)
    for base in [CHERRY / "dist", CHERRY / "out"]
    if base.exists()
    for p in base.rglob("*")
    if p.is_file() and p.name.lower().endswith(".exe") and "setup" in p.name.lower()
]
try:
    result["package_json_version"] = json.loads((CHERRY / "package.json").read_text(encoding="utf-8")).get("version")
except Exception as exc:
    result["package_json_version"] = f"ERROR:{exc}"

tc = []
for p in (ROOT / "modules").rglob("test_context_*.py"):
    tc.append(str(p.relative_to(ROOT)).replace("\\", "/"))
result["source_test_context_files"] = sorted(tc)

procs = processes()
result["dev_processes"] = procs
result["dev_bound"] = {
    "start_dev_running": any("start_dev.py" in (p["cmd"] or "") for p in procs),
    "electron_vite_preview": any("electron-vite.js preview" in (p["cmd"] or "") for p in procs),
    "electron_running": any(p["name"] == "electron.exe" for p in procs),
    "eureka_tui_running": any((p["name"] or "").lower() == "eureka-tui.exe" for p in procs),
    "process_count": len(procs),
}
logp = ROOT / "test_reports" / "start_dev_latest.log"
result["dev_log"] = fi(logp)
result["disk_free_bytes"] = {d: shutil.disk_usage(d).free for d in ["C:\\", "D:\\"]}
result["openapi_spec"] = fi(
    CHERRY / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json", with_hash=True
)

(EVID / "pre_refresh_snapshot_r2.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("PRE_SNAPSHOT_R2_DONE")
print(
    json.dumps(
        {
            "timestamp": result["timestamp"],
            "pc_src_sha": result["provider_contract"]["source"].get("sha256"),
            "pc_staged_sha_before": result["provider_contract"]["staged"].get("sha256"),
            "pc_src_limit_context": pc_src["providers"]["deepseek"]["models"]["deepseek-flash"]["limit"]["context"]
            if pc_src
            else None,
            "pc_staged_limit_context_before": pc_old["providers"]["deepseek"]["models"]["deepseek-flash"]["limit"]["context"]
            if pc_old
            else None,
            "out_main": {
                "mtime": oi.get("mtime"),
                "size": oi.get("size"),
                "sha256": oi.get("sha256"),
                "markers": oi.get("markers"),
            },
            "ts": {
                "mtime": result["eureka_agent_service_ts"].get("mtime"),
                "sha256": result["eureka_agent_service_ts"].get("sha256"),
                "markers": result.get("eureka_agent_service_markers"),
            },
            "manifest": result["manifest"],
            "dev_bound": result["dev_bound"],
            "dist_entries": result["dist_entries"],
            "package_json_version": result["package_json_version"],
        },
        ensure_ascii=False,
        indent=2,
    )
)
