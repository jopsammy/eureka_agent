import datetime
import hashlib
import json
import os

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REPO = r"D:\eureka_agent"
EVID = r"D:\eureka_agent\test_reports\packaging_run_20261218"
A3 = os.path.join(EVID, "attempt3")
os.makedirs(A3, exist_ok=True)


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


def scan_contains(path, needles):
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


res = {}
res["timestamp"] = datetime.datetime.now().isoformat(timespec="seconds")
res["pack_meta"] = json.load(open(os.path.join(A3, "pack_meta.json"), encoding="utf-8"))

# --- dist ---
dist = os.path.join(CH, "dist")
dist_entries = []
total = 0
if os.path.exists(dist):
    for dp, dn, fn in os.walk(dist):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                st = os.stat(fp)
                sz = st.st_size
            except OSError:
                sz = -1
            total += max(sz, 0)
            rel = os.path.relpath(fp, dist)
            dist_entries.append({"rel": rel, "size": sz, "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")})
res["dist"] = {
    "exists": os.path.exists(dist),
    "file_count": len(dist_entries),
    "total_bytes": total,
    "top": sorted(os.listdir(dist)) if os.path.exists(dist) else [],
    "entries": sorted(dist_entries, key=lambda x: x["rel"]),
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
setup_candidates = [e for e in res["dist"]["entries"] if e["rel"].lower().endswith("setup.exe")]
res["setup_candidates"] = [info(os.path.join(dist, e["rel"])) for e in setup_candidates]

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

# --- KEY NEW: KEEP.txt ---
keep_win = os.path.join(wruntime, "git", "tmp", "KEEP.txt")
keep_staged = os.path.join(CH, "resources", "runtime", "git", "tmp", "KEEP.txt")
res["keep_txt"] = {
    "win_tmp_is_dir": os.path.isdir(os.path.join(wruntime, "git", "tmp")),
    "win_keep": info(keep_win),
    "staged_tmp_is_dir": os.path.isdir(os.path.join(CH, "resources", "runtime", "git", "tmp")),
    "staged_keep": info(keep_staged),
}
if os.path.exists(keep_win):
    try:
        res["keep_txt"]["win_keep"]["text"] = open(keep_win, encoding="utf-8", errors="replace").read()
    except Exception as e:
        res["keep_txt"]["win_keep"]["text_error"] = str(e)
if os.path.exists(keep_staged):
    try:
        res["keep_txt"]["staged_keep"]["text"] = open(keep_staged, encoding="utf-8", errors="replace").read()
    except Exception as e:
        res["keep_txt"]["staged_keep"]["text_error"] = str(e)
res["keep_txt"]["win_keep_matches_staged"] = (
    res["keep_txt"]["win_keep"].get("sha256") == res["keep_txt"]["staged_keep"].get("sha256")
    and res["keep_txt"]["win_keep"].get("sha256") is not None
)

# --- pack.log scan ---
logp = os.path.join(A3, "pack.log")
log_lines = open(logp, encoding="utf-8", errors="replace").read().splitlines()
err_pat = ["⨯", "ERR_", "failedTask", "Error output", "ELIFECYCLE", "Command failed", "warning 6000"]
res["pack_log_scan"] = {
    "total_lines": len(log_lines),
    "git_tmp_lines": [l[:240] for l in log_lines if "git/tmp" in l or "git\\tmp" in l or "KEEP.txt" in l],
    "error_hits": [l[:240] for l in log_lines if any(p in l for p in err_pat)],
    "runtime_bundle_lines": [l[:240] for l in log_lines if "runtime bundle" in l or "暂存态" in l],
}

# --- providers ---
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
res["expected"] = {"provider_contract_sha256": EXPECTED_PC_SHA, "tui_sha256": EXPECTED_TUI_SHA}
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

key_rels = [
    "python/python.exe",
    "python/python313._pth",
    "node/node.exe",
    "git/cmd/git.exe",
    "git/usr/bin/bash.exe",
    "git/usr/bin/sh.exe",
    "git/usr/bin/msys-2.0.dll",
    "git/tmp/KEEP.txt",
    "llama/cpu/llama-server.exe",
    "llama/cuda/llama-server.exe",
    "llama/vulkan/llama-server.exe",
    "models/qwen2.5-0.5b-instruct-q3_k_m.gguf",
    "bin/vc_redist.x64.exe",
    "modules/模块0_核适配层/u0_http_bridge.py",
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
res["win_runtime_git_tmp_exists"] = os.path.isdir(os.path.join(wruntime, "git", "tmp"))
res["win_runtime_git_entries"] = sorted(os.listdir(os.path.join(wruntime, "git"))) if os.path.isdir(os.path.join(wruntime, "git")) else []
res["win_runtime_git_tmp_entries"] = sorted(os.listdir(os.path.join(wruntime, "git", "tmp"))) if os.path.isdir(os.path.join(wruntime, "git", "tmp")) else []
res["win_runtime_templates"] = {sub: os.path.isdir(os.path.join(wruntime, "templates", "eureka", sub)) for sub in ["rules", "skills", "agents"]}
pth = os.path.join(wruntime, "python", "python313._pth")
if os.path.exists(pth):
    res["win_python_pth_text"] = open(pth, encoding="utf-8", errors="replace").read()

# session 三文件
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

ex_p = os.path.join(wruntime, "modules", "模块i_EurekaProkaryon", "session", "execution.py")
if os.path.exists(ex_p):
    b = open(ex_p, "rb").read()
    res["execution_py_markers"] = {m: (m.encode() in b) for m in ["last_prompt_tokens", "MAX_AUTO_COMPACTION_PER_TURN", "model_context_overflow"]}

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

app_asar = os.path.join(wr, "app.asar")
res["app_asar"] = info(app_asar)
if os.path.exists(app_asar):
    raw = scan_contains(app_asar, [b"model_context_overflow", b"EUREKA_SPAWN_UNSUPPORTED_PACKAGED"])
    res["app_asar"]["contains_model_context_overflow"] = raw.get(b"model_context_overflow", False)
    res["app_asar"]["contains_spawn_unsupported_packaged"] = raw.get(b"EUREKA_SPAWN_UNSUPPORTED_PACKAGED", False)

out_idx = os.path.join(CH, "out", "main", "index.js")
res["out_main_index"] = info(out_idx)
if os.path.exists(out_idx):
    res["out_main_index"]["contains_model_context_overflow"] = b"model_context_overflow" in open(out_idx, "rb").read()

res["openapi_spec"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_spec"]["before_sha256"] = "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"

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

# compare with attempt2 success backup
a2 = os.path.join(EVID, "attempt2_dist_success")
if os.path.exists(a2):
    a2_wu = os.path.join(a2, "win-unpacked")
    a2_files = 0
    a2_bytes = 0
    if os.path.exists(a2_wu):
        for dp, dn, fn in os.walk(a2_wu):
            for f in fn:
                a2_files += 1
                try:
                    a2_bytes += os.path.getsize(os.path.join(dp, f))
                except OSError:
                    pass
    a2_asar = os.path.join(a2_wu, "resources", "app.asar")
    a2_tmp = os.path.join(a2_wu, "resources", "runtime", "git", "tmp")
    res["compare_attempt2"] = {
        "attempt2_dist_top": sorted(os.listdir(a2)),
        "attempt2_win_unpacked": {"files": a2_files, "bytes": a2_bytes},
        "attempt2_git_tmp_exists": os.path.isdir(a2_tmp),
        "attempt2_app_asar_sha256": sha256(a2_asar) if os.path.exists(a2_asar) else None,
        "attempt3_app_asar_sha256": sha256(app_asar) if os.path.exists(app_asar) else None,
        "app_asar_changed": (sha256(a2_asar) != sha256(app_asar)) if (os.path.exists(a2_asar) and os.path.exists(app_asar)) else None,
        "attempt2_setup": info(os.path.join(a2, "Eureka-Agent-1.0.0-a-x64-setup.exe")),
        "attempt3_setup": res["setup_candidates"][0] if res["setup_candidates"] else None,
    }
else:
    res["compare_attempt2"] = {"attempt2_dist_success_exists": False}

out_json = os.path.join(A3, "postpack_evidence.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

L = []
L.append(f"attempt3 postpack evidence @ {res['timestamp']}")
L.append(f"pack rc={res['pack_meta']['rc']} timed_out={res['pack_meta']['timed_out']} elapsed={res['pack_meta']['elapsed_sec']}s lines={res['pack_meta']['lines']} start={res['pack_meta']['start']} end={res['pack_meta']['end']}")
L.append(f"dist exists={res['dist']['exists']} files={res['dist']['file_count']} bytes={res['dist']['total_bytes']} top={res['dist']['top']}")
L.append("DIST TOP-LEVEL:")
for t in top_info:
    if t.get("status") == "DIR":
        L.append(f"  DIR {t['path']} files={t['files']} bytes={t['bytes']}")
    elif t.get("status") == "EXISTS":
        L.append(f"  FILE {t['path']} size={t['size']} mtime={t['mtime']} sha256={t.get('sha256','')}")
L.append("SETUP CANDIDATES: " + json.dumps(res["setup_candidates"], ensure_ascii=False))
L.append(f"win-unpacked: files={res['win_unpacked']['files']} bytes={res['win_unpacked']['bytes']}")
L.append("KEEP.TXT CHECK: " + json.dumps(res["keep_txt"], ensure_ascii=False))
L.append("PACK LOG SCAN: " + json.dumps(res["pack_log_scan"], ensure_ascii=False))
L.append("WIN PROVIDER CONTRACTS: " + json.dumps(res["win_provider_contracts"], ensure_ascii=False))
L.append("TARGET PROVIDER CONTRACT: " + json.dumps(res["target_provider_contract"], ensure_ascii=False))
L.append("WIN TUI: " + json.dumps(res["win_tui_exe"], ensure_ascii=False))
L.append("SOURCE/STAGED TUI: " + json.dumps({"source": res["source_tui_exe"], "staged": res["staged_tui_exe"]}, ensure_ascii=False))
L.append(f"win git entries={res['win_runtime_git_entries']} tmp_exists={res['win_runtime_git_tmp_exists']} tmp_entries={res['win_runtime_git_tmp_entries']}")
L.append("WIN RUNTIME KEY FILES:")
for k, v in res["win_runtime_key_files"].items():
    L.append(f"  {k} -> {v.get('status')} size={v.get('size')} sha256={v.get('sha256','')} mtime={v.get('mtime','')}")
L.append("templates=" + json.dumps(res.get("win_runtime_templates")) + " pth=" + repr(res.get("win_python_pth_text")))
L.append("SESSION THREE FILES:")
for name, v in res["session_three_files"].items():
    L.append(f"  {name}: src={v['source'].get('sha256')} staged={v['staged'].get('sha256')} win={v['win_unpacked'].get('sha256')} src==staged={v['source_eq_staged']} src==win={v['source_eq_win_unpacked']} size={v['win_unpacked'].get('size')}")
L.append("execution.py markers: " + json.dumps(res.get("execution_py_markers")))
wm = res.get("win_manifest") or {}
mm = wm.get("modulesMirror") or {}
L.append(f"win manifest: keys={wm.get('keys')} generatedAt={wm.get('generatedAt')} components={wm.get('components_keys')} modulesMirror=({mm.get('moduleCount')}/{mm.get('totalFiles')}/{mm.get('totalBytes')})")
L.append("staged manifest: " + json.dumps(res["staged_manifest"], ensure_ascii=False))
L.append("app.asar: " + json.dumps(res["app_asar"], ensure_ascii=False))
L.append("out/main/index.js: " + json.dumps(res["out_main_index"], ensure_ascii=False))
L.append("openapi-spec: " + json.dumps(res["openapi_spec"], ensure_ascii=False))
L.append("test_context_py_hits: " + json.dumps(res["test_context_py_hits"], ensure_ascii=False))
L.append("win_runtime_forbidden_counts: " + json.dumps(res["win_runtime_forbidden_counts"], ensure_ascii=False))
L.append("compare_attempt2: " + json.dumps(res["compare_attempt2"], ensure_ascii=False))

with open(os.path.join(A3, "postpack_evidence.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L))
print("WROTE", out_json, os.path.join(A3, "postpack_evidence.txt"))
