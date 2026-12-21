import datetime
import hashlib
import json
import os
import subprocess

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REPO = r"D:\eureka_agent"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_b"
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
    res = {n: False for n in needles}
    if not os.path.exists(path):
        return res
    overlap = max(len(n) for n in needles)
    carry = b""
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            buf = carry + chunk
            for n in needles:
                if not res[n] and n in buf:
                    res[n] = True
            carry = buf[-overlap:]
    return res


def pe_version_info(path):
    ps = (
        "$v=(Get-Item -LiteralPath '" + path.replace("'", "''") + "').VersionInfo;"
        "$o=[ordered]@{"
        "FileVersion=$v.FileVersion;"
        "ProductVersion=$v.ProductVersion;"
        "ProductName=$v.ProductName;"
        "FileDescription=$v.FileDescription;"
        "CompanyName=$v.CompanyName;"
        "OriginalFilename=$v.OriginalFilename;"
        "InternalName=$v.InternalName;"
        "FileMajorPart=$v.FileMajorPart;"
        "FileMinorPart=$v.FileMinorPart;"
        "FileBuildPart=$v.FileBuildPart;"
        "FilePrivatePart=$v.FilePrivatePart"
        "};"
        "$o | ConvertTo-Json -Compress"
    )
    cp = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        creationflags=0x08000000,
    )
    out = cp.stdout.strip()
    try:
        return json.loads(out)
    except Exception:
        return {"rc": cp.returncode, "stdout": out, "stderr": cp.stderr}


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds")}
meta_p = os.path.join(BUILD, "pack_attempt2_meta.json")
res["pack_meta"] = json.load(open(meta_p, encoding="utf-8"))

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
    "entries": sorted(entries, key=lambda x: x["rel"]),
}
top_info = []
for name in res["dist"]["top"]:
    p = os.path.join(dist, name)
    if os.path.isfile(p):
        top_info.append(info(p))
    else:
        n = 0
        b = 0
        for dp, dn, fn in os.walk(p):
            for f in fn:
                n += 1
                try:
                    b += os.path.getsize(os.path.join(dp, f))
                except OSError:
                    pass
        top_info.append({"path": p, "status": "DIR", "files": n, "bytes": b, "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds")})
res["dist_top_info"] = top_info

setup_files = [e for e in res["dist"]["entries"] if e["rel"].lower().endswith(".exe") and "setup" in e["rel"].lower()]
res["setup_files"] = [info(os.path.join(dist, e["rel"])) for e in setup_files]
res["non_top_residue_check"] = {
    "nsis_7z_present": any(e["rel"].lower().endswith(".nsis.7z") for e in res["dist"]["entries"]),
    "uninstaller_present": any("__uninstaller" in e["rel"].lower() for e in res["dist"]["entries"]),
    "version_1_0_0_a_entries": [e["rel"] for e in res["dist"]["entries"] if "1.0.0-a" in e["rel"]],
}
res["setup_exe_present"] = any(os.path.basename(s.get("path", "")) == "Eureka-Agent-1.0.0-b-x64-setup.exe" for s in res["setup_files"])
if setup_files:
    sp = os.path.join(dist, setup_files[0]["rel"])
    with open(sp, "rb") as f:
        head = f.read(2)
    res["setup_pe"] = {"path": sp, "magic2": head.decode("latin1"), "is_mz": head == b"MZ", "version_info": pe_version_info(sp)}
else:
    res["setup_pe"] = {"status": "NO_SETUP_EXE"}

# builder-debug.yml
bdyd = os.path.join(dist, "builder-debug.yml")
res["builder_debug_yml"] = info(bdyd)
if os.path.exists(bdyd):
    txt = open(bdyd, encoding="utf-8", errors="replace").read()
    res["builder_debug_yml"]["contains_1_0_0_b"] = "1.0.0-b" in txt
    res["builder_debug_yml"]["contains_1_0_0_a"] = "1.0.0-a" in txt
    res["builder_debug_yml"]["mentions_setup_name"] = "Eureka-Agent-1.0.0-b-x64-setup.exe" in txt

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
wruntime = os.path.join(wr, "runtime")

# new code markers in app.asar / out
app_asar = os.path.join(wr, "app.asar")
res["app_asar"] = info(app_asar)
needles = {
    "resource_tight": b"resource_tight",
    "model_context_overflow": b"model_context_overflow",
    "system_memory_tight_zh_utf8": "系统内存偏紧".encode("utf-8"),
    "system_memory_tight_zh_utf16le": "系统内存偏紧".encode("utf-16-le"),
    "EUREKA_SPAWN_UNSUPPORTED_PACKAGED": b"EUREKA_SPAWN_UNSUPPORTED_PACKAGED",
}
if os.path.exists(app_asar):
    sc = scan_bytes(app_asar, list(needles.values()))
    res["app_asar"]["raw_scan"] = {k: sc[needles[k]] for k in needles}
    res["app_asar"]["scan_note"] = "raw byte scan of app.asar (UTF-8 encode for Chinese, also UTF-16LE checked); no extraction/modification"

out_idx = os.path.join(CH, "out", "main", "index.js")
res["out_main_index"] = info(out_idx)
if os.path.exists(out_idx):
    sc = scan_bytes(out_idx, list(needles.values()))
    res["out_main_index"]["raw_scan"] = {k: sc[needles[k]] for k in needles}
erm = os.path.join(CH, "src", "main", "services", "EurekaRuntimeManager.ts")
res["eureka_runtime_manager_ts"] = info(erm)
if os.path.exists(erm) and os.path.exists(out_idx):
    res["erm_mtime_before_out_main"] = os.stat(erm).st_mtime < os.stat(out_idx).st_mtime
# renderer scan
rend_dir = os.path.join(CH, "out", "renderer")
rend_hits = []
if os.path.isdir(rend_dir):
    for dp, dn, fn in os.walk(rend_dir):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                if os.path.getsize(fp) > 60 * 1024 * 1024:
                    continue
                b = open(fp, "rb").read()
                if b"resource_tight" in b or "系统内存偏紧".encode("utf-8") in b:
                    rend_hits.append(os.path.relpath(fp, CH))
            except OSError:
                pass
res["renderer_files_with_new_markers"] = sorted(set(rend_hits))[:30]
res["renderer_marker_hit_count"] = len(set(rend_hits))

# provider contracts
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
EXPECTED_PC_SHA = "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155"
EXPECTED_TUI_SHA = "571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb"
res["expected"] = {"provider_contract_sha256": EXPECTED_PC_SHA, "tui_sha256": EXPECTED_TUI_SHA, "keep_sha256": "2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373"}
target_pc = os.path.join(wruntime, "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
res["target_provider_contract"] = info(target_pc)
if os.path.exists(target_pc):
    d = json.load(open(target_pc, encoding="utf-8"))
    res["target_provider_contract"]["deepseek_flash_context"] = d.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
    res["target_provider_contract"]["matches_expected_sha"] = res["target_provider_contract"]["sha256"] == EXPECTED_PC_SHA
    res["target_provider_contract"]["matches_1000000"] = res["target_provider_contract"]["deepseek_flash_context"] == 1000000

tui_wu = os.path.join(wr, "eureka-tui", "eureka-tui.exe")
res["win_tui_exe"] = info(tui_wu)
if os.path.exists(tui_wu):
    res["win_tui_exe"]["matches_expected_sha"] = res["win_tui_exe"]["sha256"] == EXPECTED_TUI_SHA
res["source_tui_exe"] = info(os.path.join(REPO, "modules", "模块16_TUI终端面", "target", "release", "eureka-tui.exe"))
res["staged_tui_exe"] = info(os.path.join(CH, "resources", "eureka-tui", "eureka-tui.exe"))

keep_win = os.path.join(wruntime, "git", "tmp", "KEEP.txt")
keep_staged = os.path.join(CH, "resources", "runtime", "git", "tmp", "KEEP.txt")
res["keep_txt"] = {
    "win_tmp_is_dir": os.path.isdir(os.path.join(wruntime, "git", "tmp")),
    "win_keep": info(keep_win),
    "staged_tmp_is_dir": os.path.isdir(os.path.join(CH, "resources", "runtime", "git", "tmp")),
    "staged_keep": info(keep_staged),
}
if os.path.exists(keep_win):
    res["keep_txt"]["win_keep"]["text"] = open(keep_win, encoding="utf-8", errors="replace").read()
res["keep_txt"]["win_keep_matches_staged"] = (
    res["keep_txt"]["win_keep"].get("sha256") == res["keep_txt"]["staged_keep"].get("sha256") is not None
)

key_rels = [
    "python/python.exe",
    "python/python313._pth",
    "node/node.exe",
    "git/cmd/git.exe",
    "git/usr/bin/bash.exe",
    "git/usr/bin/msys-2.0.dll",
    "git/tmp/KEEP.txt",
    "llama/cpu/llama-server.exe",
    "llama/cuda/llama-server.exe",
    "llama/vulkan/llama-server.exe",
    "models/qwen2.5-0.5b-instruct-q3_k_m.gguf",
    "bin/vc_redist.x64.exe",
    "modules/模块i_EurekaProkaryon/session/server.py",
    "modules/模块i_EurekaProkaryon/session/execution.py",
    "modules/模块i_EurekaProkaryon/session/model_runner.py",
    "modules/模块i_EurekaProkaryon/session/provider_runner_pool.py",
    "modules/模块17_anyaforger-system/anyaforger_public.py",
    "modules/模块17_anyaforger-system/state_envelope.py",
    "manifest.json",
]
key_info = {}
for rel in key_rels:
    p = os.path.normpath(os.path.join(wruntime, *rel.split("/")))
    key_info[rel] = info(p)
res["win_runtime_key_files"] = key_info
res["win_runtime_templates"] = {sub: os.path.isdir(os.path.join(wruntime, "templates", "eureka", sub)) for sub in ["rules", "skills", "agents"]}

sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", name)
    staged = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", name)
    winp = os.path.join(wruntime, "modules", "模块i_EurekaProkaryon", "session", name)
    si, sti, wi = info(src), info(staged), info(winp)
    sess[name] = {
        "source": si,
        "staged": sti,
        "win_unpacked": wi,
        "source_eq_staged": si.get("sha256") == sti.get("sha256"),
        "source_eq_win_unpacked": si.get("sha256") == wi.get("sha256"),
        "staged_eq_win_unpacked": sti.get("sha256") == wi.get("sha256"),
    }
res["session_three_files"] = sess

man = os.path.join(wruntime, "manifest.json")
if os.path.exists(man):
    try:
        mj = json.load(open(man, encoding="utf-8"))
        res["win_manifest"] = {
            "keys": list(mj.keys()),
            "generatedAt": mj.get("generatedAt"),
            "modulesMirror": mj.get("modulesMirror"),
            "components_keys": list((mj.get("components") or {}).keys()),
        }
    except Exception as e:
        res["win_manifest"] = {"error": str(e)}
res["staged_manifest"] = info(os.path.join(CH, "resources", "runtime", "manifest.json"))

res["openapi_spec"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_spec"]["expected_unchanged_sha256"] = "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"
res["openapi_spec"]["unchanged"] = res["openapi_spec"].get("sha256") == res["openapi_spec"]["expected_unchanged_sha256"]

hits = []
for root in [wr, os.path.join(CH, "resources")]:
    if os.path.exists(root):
        for dp, dn, fn in os.walk(root):
            for f in fn:
                if f.startswith("test_context_") and f.endswith(".py"):
                    hits.append(os.path.join(dp, f))
res["test_context_py_hits"] = sorted(set(hits))
forbidden = {"pycache_dirs": 0, "pyc_files": 0, "test_context": 0}
if os.path.exists(wruntime):
    for dp, dn, fn in os.walk(wruntime):
        if os.path.basename(dp) == "__pycache__":
            forbidden["pycache_dirs"] += 1
        for f in fn:
            if f.endswith((".pyc", ".pyo")):
                forbidden["pyc_files"] += 1
            if f.startswith("test_context_"):
                forbidden["test_context"] += 1
res["win_runtime_forbidden_counts"] = forbidden

# pack log scan
logp = os.path.join(BUILD, "pack_attempt2.log")
ll = open(logp, encoding="utf-8", errors="replace").read().splitlines()
res["pack_log_scan"] = {
    "total_lines": len(ll),
    "warning_6000_hits": [l[:240] for l in ll if "warning 6000" in l],
    "warning_6001_hits": [l[:240] for l in ll if "warning 6001" in l],
    "error_marker_hits": [l[:240] for l in ll if any(k in l for k in ["⨯", "Error:", "ERR_ELECTRON", "ELIFECYCLE", "Exit code: 1", "failedTask"])],
    "nsis_lines": [l[:240] for l in ll if "nsis" in l.lower() or "makensis" in l.lower() or "UNINSTALLER_OUT_FILE" in l or "BUILD_UNINSTALLER" in l or "Processed " in l] [-40:],
    "artifact_rename_lines": [l[:300] for l in ll if "rename" in l.lower() and "artifact" in l.lower()],
    "nonfatal_warnings": [l[:220] for l in ll if any(k in l for k in ["Unknown env config", "[EVAL] Warning", "DEP0190", "dependency not found"])],
}

out_json = os.path.join(BUILD, "postpack_evidence_attempt2.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

L = [f"1.0.0-b attempt2 postpack evidence @ {res['timestamp']}"]
L.append(f"pack rc={res['pack_meta']['rc']} timed_out={res['pack_meta']['timed_out']} elapsed={res['pack_meta']['elapsed_sec']}s start={res['pack_meta']['start']} end={res['pack_meta']['end']} lines={res['pack_meta']['lines']}")
L.append(f"dist exists={res['dist']['exists']} files={res['dist']['files']} bytes={res['dist']['bytes']} top={res['dist']['top']}")
L.append("DIST TOP-LEVEL:")
for t in top_info:
    if t.get("status") == "DIR":
        L.append(f"  DIR {t['path']} files={t['files']} bytes={t['bytes']}")
    else:
        L.append(f"  FILE {t['path']} size={t['size']} mtime={t['mtime']} sha256={t.get('sha256','')}")
L.append("SETUP FILES: " + json.dumps(res["setup_files"], ensure_ascii=False))
L.append("SETUP PE: " + json.dumps(res["setup_pe"], ensure_ascii=False))
L.append("RESIDUE CHECK: " + json.dumps(res["non_top_residue_check"], ensure_ascii=False))
L.append("builder-debug.yml: " + json.dumps(res["builder_debug_yml"], ensure_ascii=False))
L.append("win-unpacked: " + json.dumps(res["win_unpacked"], ensure_ascii=False))
L.append("app.asar: " + json.dumps(res["app_asar"], ensure_ascii=False))
L.append("out/main/index.js: " + json.dumps(res["out_main_index"], ensure_ascii=False))
L.append("EurekaRuntimeManager.ts: " + json.dumps(res["eureka_runtime_manager_ts"], ensure_ascii=False) + " mtime_before_out=" + str(res.get("erm_mtime_before_out_main")))
L.append("renderer marker files: " + json.dumps(res["renderer_files_with_new_markers"], ensure_ascii=False) + " count=" + str(res["renderer_marker_hit_count"]))
L.append("WIN PROVIDER CONTRACTS: " + json.dumps(res["win_provider_contracts"], ensure_ascii=False))
L.append("TARGET PROVIDER CONTRACT: " + json.dumps(res["target_provider_contract"], ensure_ascii=False))
L.append("WIN TUI: " + json.dumps(res["win_tui_exe"], ensure_ascii=False))
L.append("SOURCE/STAGED TUI: " + json.dumps({"source": res["source_tui_exe"], "staged": res["staged_tui_exe"]}, ensure_ascii=False))
L.append("KEEP.TXT: " + json.dumps(res["keep_txt"], ensure_ascii=False))
L.append("WIN RUNTIME KEY FILES:")
for k, v in res["win_runtime_key_files"].items():
    L.append(f"  {k} -> {v.get('status')} size={v.get('size')} sha256={v.get('sha256','')}")
L.append("templates: " + json.dumps(res["win_runtime_templates"], ensure_ascii=False))
L.append("SESSION THREE FILES:")
for name, v in res["session_three_files"].items():
    L.append(f"  {name}: src={v['source'].get('sha256')} staged={v['staged'].get('sha256')} win={v['win_unpacked'].get('sha256')} eq={v['source_eq_staged'] and v['source_eq_win_unpacked']}")
L.append("win manifest: generatedAt=" + str((res.get("win_manifest") or {}).get("generatedAt")) + " modulesMirror=" + json.dumps((res.get("win_manifest") or {}).get("modulesMirror"), ensure_ascii=False))
L.append("staged manifest: " + json.dumps(res["staged_manifest"], ensure_ascii=False))
L.append("openapi-spec: " + json.dumps(res["openapi_spec"], ensure_ascii=False))
L.append("test_context_py_hits: " + json.dumps(res["test_context_py_hits"], ensure_ascii=False))
L.append("forbidden counts: " + json.dumps(res["win_runtime_forbidden_counts"], ensure_ascii=False))
L.append("PACK LOG SCAN: " + json.dumps(res["pack_log_scan"], ensure_ascii=False))

with open(os.path.join(BUILD, "postpack_evidence_attempt2.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L))
print("WROTE", out_json, os.path.join(BUILD, "postpack_evidence_attempt2.txt"))
