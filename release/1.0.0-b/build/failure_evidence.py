import datetime
import hashlib
import json
import os

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_b"
BUILD = os.path.join(REL, "build")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def info(path):
    if not os.path.exists(path):
        return {"path": path, "status": "MISSING"}
    st = os.stat(path)
    d = {"path": path, "status": "EXISTS", "size": st.st_size, "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")}
    if os.path.isfile(path):
        d["sha256"] = sha256(path)
    return d


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds")}
res["pack_meta"] = json.load(open(os.path.join(BUILD, "pack_meta.json"), encoding="utf-8"))

log_lines = open(os.path.join(BUILD, "pack.log"), encoding="utf-8", errors="replace").read().splitlines()
res["pack_log"] = {
    "total_lines": len(log_lines),
    "nsis_warning_lines": [l[:300] for l in log_lines if "warning 600" in l or "warning 6" in l],
    "error_lines": [l[:300] for l in log_lines if any(k in l for k in ["⨯", "ERR_", "failedTask", "Error output", "Error: warning", "ELIFECYCLE", "Exit code:"])],
    "nonfatal_warnings": [l[:200] for l in log_lines if any(k in l for k in ["[EVAL] Warning", "DEP0190", "dependency not found", "Unknown env config"])][:12],
    "runtime_bundle_lines": [l[:240] for l in log_lines if "runtime bundle" in l or "暂存态" in l],
    "artifact_rename_lines": [l[:300] for l in log_lines if "rename" in l.lower() and "artifact" in l.lower()],
}

# dist partial state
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
res["dist_partial"] = {
    "exists": os.path.exists(dist),
    "top": sorted(os.listdir(dist)) if os.path.exists(dist) else [],
    "files": len(entries),
    "bytes": total,
    "top_files": [info(os.path.join(dist, n)) for n in sorted(os.listdir(dist)) if os.path.isfile(os.path.join(dist, n))],
    "installer_exe_present": os.path.exists(os.path.join(dist, "Eureka-Agent-1.0.0-b-x64-setup.exe")),
    "setup_like": [e for e in entries if e["rel"].lower().endswith(".exe") and "setup" in e["rel"].lower()],
}
wu = os.path.join(dist, "win-unpacked")
wuf = 0
wub = 0
if os.path.isdir(wu):
    for dp, dn, fn in os.walk(wu):
        for f in fn:
            wuf += 1
            wub += os.path.getsize(os.path.join(dp, f))
res["win_unpacked_partial"] = {"exists": os.path.isdir(wu), "files": wuf, "bytes": wub}
asar = os.path.join(wu, "resources", "app.asar")
res["app_asar_partial"] = info(asar)
if os.path.exists(asar):
    data = open(asar, "rb").read()
    res["app_asar_partial"]["contains_resource_tight"] = b"resource_tight" in data
    res["app_asar_partial"]["contains_model_context_overflow"] = b"model_context_overflow" in data
    res["app_asar_partial"]["contains_system_memory_tight_text"] = "系统内存偏紧".encode("utf-8") in data

res["out_main_index"] = info(os.path.join(CH, "out", "main", "index.js"))
if os.path.exists(os.path.join(CH, "out", "main", "index.js")):
    data = open(os.path.join(CH, "out", "main", "index.js"), "rb").read()
    res["out_main_index"]["contains_resource_tight"] = b"resource_tight" in data
    res["out_main_index"]["contains_model_context_overflow"] = b"model_context_overflow" in data
    res["out_main_index"]["contains_system_memory_tight_text"] = "系统内存偏紧".encode("utf-8") in data

res["nsis_source_observation"] = {
    "font_var_lines": open(os.path.join(CH, "build", "nsis-installer.nsh"), encoding="utf-8", errors="replace").read().splitlines()[449:454],
    "uninstaller_guard_note": "nsis-installer.nsh line 32 opens !ifndef BUILD_UNINSTALLER, line 446 closes it; font Var declarations at 450-453 (and customWelcomePage macro at 455+) are outside the guard -> uninstaller pass (BUILD_UNINSTALLER) sees EurekaUiFontHero declared but unused -> warning 6001 -> warning treated as error.",
}

res["backup_1_0_0_a"] = {
    "exists": os.path.exists(os.path.join(REL, "dist_1.0.0-a_archive")),
    "setup": info(os.path.join(REL, "dist_1.0.0-a_archive", "Eureka-Agent-1.0.0-a-x64-setup.exe")),
}
res["preflight_before_summary"] = "PASS=320 WARN=0 FAIL=0 (rc=0)"
res["next_action"] = "FAILED at NSIS uninstaller makensis pass (warning 6001 EurekaUiFontHero); no source modified; no retry performed."

with open(os.path.join(BUILD, "failure_evidence.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

L = [
    f"1.0.0-b pack FAILURE evidence @ {res['timestamp']}",
    f"pack rc={res['pack_meta']['rc']} timed_out={res['pack_meta']['timed_out']} elapsed={res['pack_meta']['elapsed_sec']}s start={res['pack_meta']['start']} end={res['pack_meta']['end']} lines={res['pack_meta']['lines']}",
    f"preflight_before: {res['preflight_before_summary']}",
    "FIRST NSIS ERROR: warning 6001: Variable \"EurekaUiFontHero\" not referenced or never set, wasting memory! -> Error: warning treated as error (makensis exit 1, during BUILD_UNINSTALLER pass)",
    "pack log error lines:",
] + ["  " + e for e in res["pack_log"]["error_lines"]] + [
    "pack log nsis warning lines:",
] + ["  " + e for e in res["pack_log"]["nsis_warning_lines"]] + [
    "dist partial top: " + json.dumps(res["dist_partial"]["top"], ensure_ascii=False),
    "dist partial files/bytes: " + f"{res['dist_partial']['files']} / {res['dist_partial']['bytes']}",
    "setup exe present: " + str(res["dist_partial"]["installer_exe_present"]),
    "win-unpacked partial: " + json.dumps(res["win_unpacked_partial"], ensure_ascii=False),
    "app.asar partial: " + json.dumps(res["app_asar_partial"], ensure_ascii=False),
    "out/main/index.js: " + json.dumps(res["out_main_index"], ensure_ascii=False),
    "backup 1.0.0-a: " + json.dumps(res["backup_1_0_0_a"], ensure_ascii=False),
    "nsis source observation: " + json.dumps(res["nsis_source_observation"], ensure_ascii=False),
    "next_action: " + res["next_action"],
]
with open(os.path.join(BUILD, "failure_evidence.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L))
