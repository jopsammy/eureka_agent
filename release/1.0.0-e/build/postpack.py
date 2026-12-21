# -*- coding: utf-8 -*-
"""1.0.0-e post-pack evidence collection (read-only on dist; isolated temp writes only)."""
import datetime
import hashlib
import json
import os
import re
import struct
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = r"D:\eureka_agent\cherry-studio-v1.9"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_e"
BUILD = os.path.join(REL, "build")

NEEDLES_SEARCH_TOOLS = [
    "DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER",
    "def _free_search_provider",
    "def _parse_text_search_blocks",
    "def _provider_keys_overlay",
    "DIRECT_RETRY_USER_AGENT = \"opencode\"",
    "_search_config_candidates",
]

ASAR_NEEDLES = {
    "data_eureka_search_provider_option": b"data-eureka-search-provider-option",
    "eureka_search_provider": b"eureka-search-provider",
    "free_zh_utf8": "免费搜索（OpenCode 同款 Exa / Parallel，无需 API Key）".encode("utf-8"),
    "deepseek_zh_utf8": "DeepSeek 搜索（使用已配置的 DeepSeek Key）".encode("utf-8"),
    "search_plan_zh_utf8": "搜索方案".encode("utf-8"),
    "not_saved_zh_utf8": "尚未保存".encode("utf-8"),
    "provider_free_key": b"providerFree",
    "free_hint_key": b"freeHint",
    "deepseek_hint_key": b"deepseekHint",
    "not_saved_key": b"notSaved",
}

RENDERER_NEEDLES = dict(ASAR_NEEDLES)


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
    res = {k: False for k in needles}
    pats = list(needles.items())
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
    cp = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=30, creationflags=0x08000000,
    )
    try:
        return json.loads(cp.stdout.strip())
    except Exception:  # noqa: BLE001
        return {"rc": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr}


def snapshot_tree(root):
    out = {}
    if os.path.isdir(root):
        for dp, dn, fn in os.walk(root):
            for f in fn:
                fp = os.path.join(dp, f)
                try:
                    st = os.stat(fp)
                    out[os.path.relpath(fp, root)] = [st.st_size, st.st_mtime_ns]
                except OSError:
                    pass
    return out


def extract_asar_json_entry(asar_path, entry_name="package.json"):
    try:
        with open(asar_path, "rb") as f:
            head = f.read(16)
            if len(head) < 16:
                return {"error": "short header"}
            a, header_pickle_size, b, json_len = struct.unpack("<IIII", head)
            if a != 4 or json_len <= 0 or json_len > 64 * 1024 * 1024:
                return {"error": f"unexpected header values {a},{header_pickle_size},{b},{json_len}"}
            header_raw = f.read(json_len)
            header = json.loads(header_raw.decode("utf-8"))
            entry = (header.get("files") or {}).get(entry_name)
            if not entry or "offset" not in entry:
                return {"error": f"{entry_name} not found in header", "top_keys": list((header.get("files") or {}).keys())[:20]}
            data_base = 8 + header_pickle_size
            f.seek(data_base + int(entry["offset"]))
            raw = f.read(int(entry["size"]))
            return {
                "offset": data_base + int(entry["offset"]),
                "size": int(entry["size"]),
                "json": json.loads(raw.decode("utf-8")),
            }
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds")}

# ---- pack_meta.json ----
att2 = json.load(open(os.path.join(BUILD, "pack_attempt2_meta.json"), encoding="utf-8"))
att1 = json.load(open(os.path.join(BUILD, "pack_attempt1_meta.json"), encoding="utf-8"))
pack_meta = {
    "version": "1.0.0-e",
    "attempt": 2,
    "rc": att2["rc"],
    "timed_out": att2["timed_out"],
    "elapsed_s": att2["elapsed_s"],
    "log": att2["log"],
    "log_bytes": att2["log_bytes"],
    "mem_before": att2["mem_before"],
    "mem_after": att2["mem_after"],
    "timeout_s": att2["timeout_s"],
    "create_no_window": att2["create_no_window"],
    "env_cleaned": att2["env_cleaned"],
    "command": att2["command"],
    "cwd": att2["cwd"],
    "attempt1": {
        "rc": att1["rc"],
        "elapsed_s": att1["elapsed_s"],
        "first_error": "7za a -mx=9 EurekaAgent-1.0.0-e-x64.nsis.7z failed exit 8: ERROR: Can't allocate required memory!",
        "log": att1["log"],
        "failed_dist_archive": os.path.join(REL, "dist_failed_attempt1_7za_memory"),
    },
}
with open(os.path.join(BUILD, "pack_meta.json"), "w", encoding="utf-8") as f:
    json.dump(pack_meta, f, ensure_ascii=False, indent=2)
res["pack_meta"] = pack_meta

# ---- dist top / residue ----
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
EXPECTED_TOP = ["Eureka-Agent-1.0.0-e-x64-setup.exe", "builder-debug.yml", "win-unpacked"]
top_info = []
for name in res["dist"]["top"]:
    p = os.path.join(dist, name)
    if os.path.isfile(p):
        top_info.append(info(p))
    else:
        s = snapshot_tree(p)
        top_info.append({
            "path": p,
            "status": "DIR",
            "files": len(s),
            "bytes": sum(v[0] for v in s.values()),
            "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds"),
        })
res["dist_top_info"] = top_info
res["residue_check"] = {
    "expected_top": EXPECTED_TOP,
    "top_matches_expected": res["dist"]["top"] == EXPECTED_TOP,
    "unexpected_top": [n for n in res["dist"]["top"] if n not in EXPECTED_TOP],
    "nsis_7z_present": any(e["rel"].lower().endswith((".7z", ".nsis.7z")) for e in entries),
    "uninstaller_present": any("__uninstaller" in e["rel"].lower() for e in entries),
    "old_version_entries": [e["rel"] for e in entries if re.search(r"1\.0\.0-[abcd](?![0-9A-Za-z])", e["rel"])],
    "attempt1_failed_archive_exists": os.path.isdir(os.path.join(REL, "dist_failed_attempt1_7za_memory")),
    "old_d_archive_exists": os.path.isdir(os.path.join(REL, "dist_1.0.0-d_archive")),
}

# ---- setup exe ----
setup_rel = "Eureka-Agent-1.0.0-e-x64-setup.exe"
setup_path = os.path.join(dist, setup_rel)
res["setup_exe"] = info(setup_path)
if os.path.exists(setup_path):
    with open(setup_path, "rb") as f:
        head = f.read(2)
    res["setup_exe"]["pe_magic"] = head.decode("latin1")
    res["setup_exe"]["is_mz"] = head == b"MZ"
    vinfo = pe_version_info(setup_path)
    res["setup_exe"]["version_info"] = vinfo
    fv = str(vinfo.get("FileVersion") or "")
    pv = str(vinfo.get("ProductVersion") or "")
    res["setup_exe"]["versioninfo_checks"] = {
        "file_version_is_1_0_0_e": fv == "1.0.0-e",
        "product_version_is_1_0_0_e": pv == "1.0.0-e",
        "product_name_is_eureka_agent": str(vinfo.get("ProductName") or "") == "Eureka Agent",
    }
    raw = scan_bytes(setup_path, {
        "ascii_requireAdministrator": b"requireAdministrator",
        "utf8_level_requireAdministrator": b'level="requireAdministrator"',
        "utf16le_requireAdministrator": "requireAdministrator".encode("utf-16-le"),
    })
    res["setup_exe"]["raw_scan"] = raw
    res["setup_exe"]["manifest_level_requireAdministrator_hit"] = bool(
        raw.get("utf8_level_requireAdministrator") or raw.get("ascii_requireAdministrator")
    )

pkg = json.load(open(os.path.join(CH, "package.json"), encoding="utf-8"))
res["package_json_version"] = {"version": pkg.get("version"), "is_1_0_0_e": pkg.get("version") == "1.0.0-e"}

bd = os.path.join(dist, "builder-debug.yml")
res["builder_debug_yml"] = info(bd)
if os.path.exists(bd):
    txt = open(bd, encoding="utf-8", errors="replace").read()
    res["builder_debug_yml"]["is_patterns_only"] = "firstOrDefaultFilePatterns" in txt

wu = os.path.join(dist, "win-unpacked")
wu_snap_pre = snapshot_tree(wu) if os.path.isdir(wu) else {}
res["win_unpacked"] = {
    "exists": os.path.isdir(wu),
    "files": len(wu_snap_pre),
    "bytes": sum(v[0] for v in wu_snap_pre.values()),
}
wr = os.path.join(wu, "resources")
wrt = os.path.join(wr, "runtime")

# ---- pth ----
pth_p = os.path.join(wrt, "python", "python313._pth")
pth_txt = open(pth_p, encoding="utf-8", errors="replace").read() if os.path.exists(pth_p) else ""
res["win_pth"] = {
    "path": pth_p,
    "exists": os.path.exists(pth_p),
    "text": pth_txt,
    "has_rel_modules": "..\\modules" in pth_txt.replace("/", "\\"),
    "has_drive_abs": any(l.strip()[:1].isalpha() and l.strip()[1:2] == ":" for l in pth_txt.splitlines() if l.strip()),
}

# ---- search fix in package ----
src_bt = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
win_bt = os.path.join(wrt, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
staged_bt = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
si, wi, sti = info(src_bt), info(win_bt), info(staged_bt)
bt_txt = open(win_bt, encoding="utf-8", errors="replace").read() if os.path.exists(win_bt) else ""
res["search_fix_builtin_tools"] = {
    "source": si,
    "win_unpacked": wi,
    "staged": sti,
    "win_exists": wi.get("status") == "EXISTS",
    "win_matches_source": wi.get("sha256") is not None and wi.get("sha256") == si.get("sha256"),
    "staged_matches_source": sti.get("sha256") is not None and sti.get("sha256") == si.get("sha256"),
    "text_hits": {n: (n in bt_txt) for n in NEEDLES_SEARCH_TOOLS},
}

# ---- manifest ----
man_win = os.path.join(wrt, "manifest.json")
man_staged = os.path.join(CH, "resources", "runtime", "manifest.json")
res["win_manifest"] = info(man_win)
res["staged_manifest"] = info(man_staged)
mj = sj = None
if os.path.exists(man_win):
    mj = json.load(open(man_win, encoding="utf-8"))
if os.path.exists(man_staged):
    sj = json.load(open(man_staged, encoding="utf-8"))
if mj is not None:
    comps = mj.get("components") or {}
    bgc = comps.get("bridge_guardian")
    bg_win_p = os.path.join(wrt, "bridge_guardian.py")
    bg_win = info(bg_win_p)
    res["win_manifest"].update({
        "keys": list(mj.keys()),
        "schemaVersion": mj.get("schemaVersion"),
        "generatedAt": mj.get("generatedAt"),
        "platform": mj.get("platform"),
        "component_keys": list(comps.keys()),
        "component_versions": {k: (comps.get(k) or {}).get("version") for k in comps},
        "bridge_guardian_component": bgc,
        "bridge_guardian_component_sha_matches_file": bool(
            bgc and (bgc.get("sha256") or "").lower() == (bg_win.get("sha256") or "").lower()
            and bgc.get("size") == bg_win.get("size")),
        "bridge_guardian_sha_is_8bec36e0": bool(
            bgc and (bgc.get("sha256") or "").lower() == "8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399"),
        "bridge_guardian_file": bg_win,
        "modulesMirror_summary": {
            k: (mj.get("modulesMirror") or {}).get(k)
            for k in ["mode", "moduleCount", "totalFiles", "totalBytes"]
        },
        "components_detail": {
            k: {kk: (comps.get(k) or {}).get(kk) for kk in ["version", "size", "fileCount", "paths", "sha256"]}
            for k in comps
        },
    })
    if sj is not None:
        res["manifest_vs_staged"] = {
            "sha_equal": res["win_manifest"].get("sha256") == res["staged_manifest"].get("sha256"),
            "size_equal": res["win_manifest"].get("size") == res["staged_manifest"].get("size"),
            "components_equal": (mj.get("components") or {}) == (sj.get("components") or {}),
            "schemaVersion_equal": mj.get("schemaVersion") == sj.get("schemaVersion"),
            "generatedAt_equal": mj.get("generatedAt") == sj.get("generatedAt"),
            "modulesMirror_equal": (mj.get("modulesMirror") or {}) == (sj.get("modulesMirror") or {}),
        }

# ---- assets unchanged ----
pcs = []
if os.path.exists(wr):
    for dp, dn, fn in os.walk(wr):
        if "provider_contract.json" in fn:
            fp = os.path.join(dp, "provider_contract.json")
            try:
                d = json.load(open(fp, encoding="utf-8"))
                ctx = (d.get("providers", {}).get("deepseek", {}).get("models", {})
                       .get("deepseek-flash", {}).get("limit", {}).get("context"))
            except Exception as e:  # noqa: BLE001
                ctx = f"ERR {e}"
            pcs.append({"path": fp, "sha256": sha256(fp), "deepseek_flash_context": ctx, "size": os.path.getsize(fp)})
res["win_provider_contracts"] = pcs
res["provider_seed_check"] = {
    "count": len(pcs),
    "only_one": len(pcs) == 1,
    "sha_is_dee9a630": all((p.get("sha256") or "") == "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155" for p in pcs),
    "context_is_1000000": all(p.get("deepseek_flash_context") == 1000000 for p in pcs),
}
tui = info(os.path.join(wr, "eureka-tui", "eureka-tui.exe"))
tui["sha_ok"] = (tui.get("sha256") or "") == "571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb"
res["win_tui_exe"] = tui
keep_win = os.path.join(wrt, "git", "tmp", "KEEP.txt")
res["keep_txt"] = {"path": keep_win, **info(keep_win), "tmp_is_dir": os.path.isdir(os.path.join(wrt, "git", "tmp"))}
sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", name)
    winp = os.path.join(wrt, "modules", "模块i_EurekaProkaryon", "session", name)
    staged = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", name)
    si_, wi_, sti_ = info(src), info(winp), info(staged)
    sess[name] = {
        "source_sha256": si_.get("sha256"),
        "win_sha256": wi_.get("sha256"),
        "staged_sha256": sti_.get("sha256"),
        "all_equal": si_.get("sha256") == wi_.get("sha256") == sti_.get("sha256") and si_.get("sha256") is not None,
    }
res["session_three_files"] = sess
res["openapi_spec"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_spec"]["unchanged"] = res["openapi_spec"].get("sha256") == "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"

# ---- forbidden pollution (pre-test) ----
hits = []
for root in [wr, os.path.join(CH, "resources")]:
    if os.path.exists(root):
        for dp, dn, fn in os.walk(root):
            for f in fn:
                if f.startswith("test_context_") and f.endswith(".py"):
                    hits.append(os.path.join(dp, f))
forbidden = {"pycache_dirs": 0, "pyc_files": 0, "test_context": 0, "pyo_files": 0}
if os.path.exists(wrt):
    for dp, dn, fn in os.walk(wrt):
        if os.path.basename(dp) == "__pycache__":
            forbidden["pycache_dirs"] += 1
        for f in fn:
            if f.endswith(".pyc"):
                forbidden["pyc_files"] += 1
            if f.endswith(".pyo"):
                forbidden["pyo_files"] += 1
            if f.startswith("test_context_"):
                forbidden["test_context"] += 1
res["test_context_py_hits"] = sorted(set(hits))
res["win_runtime_forbidden_counts"] = forbidden

# ---- app.asar / renderer ----
app_asar = os.path.join(wr, "app.asar")
res["app_asar"] = info(app_asar)
if os.path.exists(app_asar):
    res["app_asar"]["raw_scan"] = scan_bytes(app_asar, ASAR_NEEDLES)
    res["app_asar"]["scan_note"] = "raw byte scan (UTF-8 for Chinese); no extraction/modification"
    pj = extract_asar_json_entry(app_asar, "package.json")
    if "json" in pj:
        res["app_asar"]["package_json"] = {
            "name": pj["json"].get("name"),
            "version": pj["json"].get("version"),
            "version_is_1_0_0_e": pj["json"].get("version") == "1.0.0-e",
        }
    else:
        res["app_asar"]["package_json"] = pj

out_idx = os.path.join(CH, "out", "main", "index.js")
res["out_main_index"] = info(out_idx)
if os.path.exists(out_idx):
    main_needles = dict(ASAR_NEEDLES)
    main_needles.update({
        "version_plain": b"1.0.0-e",
        "version_json_spaced": b'"version": "1.0.0-e"',
    })
    res["out_main_index"]["raw_scan"] = scan_bytes(out_idx, main_needles)
rend_dir = os.path.join(CH, "out", "renderer")
rend_hits = []
if os.path.isdir(rend_dir):
    for dp, dn, fn in os.walk(rend_dir):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                if os.path.getsize(fp) > 80 * 1024 * 1024:
                    continue
                b = open(fp, "rb").read()
                hit = [k for k, nb in RENDERER_NEEDLES.items() if nb in b]
                if hit:
                    rend_hits.append({"file": os.path.relpath(fp, CH), "hits": hit})
            except OSError:
                pass
res["renderer_hits"] = rend_hits[:60]
res["renderer_hit_labels"] = sorted({h for r in rend_hits for h in r["hits"]})

# ---- pack log scan (attempt2) ----
ll = open(os.path.join(BUILD, "pack_attempt2.log"), encoding="utf-8", errors="replace").read().splitlines()
res["pack_log_scan"] = {
    "total_lines": len(ll),
    "warning_6000_count": sum(1 for l in ll if "warning 6000" in l),
    "warning_6001_count": sum(1 for l in ll if "warning 6001" in l),
    "warning_6000_hits": [l[:240] for l in ll if "warning 6000" in l],
    "warning_6001_hits": [l[:240] for l in ll if "warning 6001" in l],
    "error_colon_count": sum(1 for l in ll if "Error:" in l),
    "cross_mark_count": sum(1 for l in ll if "⨯" in l),
    "exit_code_1_count": sum(1 for l in ll if "Exit code: 1" in l),
    "error_hits": [l[:240] for l in ll if any(k in l for k in ["⨯", "Error:", "ERR_ELECTRON", "ELIFECYCLE", "Exit code: 1", "failedTask"])],
    "nsis_lines": [l[:300] for l in ll if any(k in l for k in ["building        target=nsis", "rename file", "__uninstaller"])],
    "nonfatal_warnings": [l[:220] for l in ll if any(k in l for k in ["Unknown env config", "[EVAL] Warning", "DEP0190", "dependency not found"])],
}

# ---- live Python probes in win-unpacked ----
smoke_tmp = os.path.join(REL, "smoke_tmp")
empty_root = os.path.join(smoke_tmp, "empty_root2")
smoke_cwd = os.path.join(BUILD, "smoke_cwd_attempt2")
os.makedirs(empty_root, exist_ok=True)
os.makedirs(smoke_cwd, exist_ok=True)
# ensure empty_root stays empty
for dp, dn, fn in os.walk(empty_root):
    for f in fn:
        os.remove(os.path.join(dp, f))
py = os.path.join(wrt, "python", "python.exe")
probe_script = os.path.join(BUILD, "live_probe_runner.py")
probe_path = os.path.join(wrt, "modules", "模块i_EurekaProkaryon", "session")

LIVE_ENV_DROP = [
    "PYTHONPATH", "PYTHONHOME",
    "EXA_API_KEY", "PARALLEL_API_KEY", "DEEPSEEK_API_KEY", "EUREKA_DEEPSEEK_API_KEY",
    "EUREKA_SEARCH_PROVIDER", "EUREKA_PROVIDER_KEYS_PATH", "EUREKA_PROJECT_ROOT",
    "EUREKA_FETCH_PROVIDER", "EUREKA_DEEPSEEK_BASE_URL", "F701_MODEL_BASE",
]
env = os.environ.copy()
for k in list(env.keys()):
    if k in LIVE_ENV_DROP or k.upper().startswith("EUREKA_"):
        env.pop(k, None)
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["PYTHONIOENCODING"] = "utf-8"

res["live_smoke"] = {
    "python": py,
    "python_exists": os.path.exists(py),
    "cwd": smoke_cwd,
    "empty_root": empty_root,
    "empty_root_is_empty": not any(f for _, _, fs in os.walk(empty_root) for f in fs),
    "session_dir": probe_path,
    "env_cleaned": sorted(set(LIVE_ENV_DROP)),
    "env_note": "all EUREKA_* removed; PYTHONDONTWRITEBYTECODE=1; replay no config => free default; no provider_keys.json read",
    "calls": {},
}


def run_probe(name, args, allow_retry=True):
    attempts = []
    max_attempts = 2 if allow_retry else 1
    for i in range(max_attempts):
        t0 = datetime.datetime.now()
        rec = {"attempt": i + 1}
        try:
            cp = subprocess.run(
                [py, probe_script] + args,
                cwd=smoke_cwd, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=30,
                creationflags=0x08000000,
            )
            rec.update({
                "rc": cp.returncode,
                "elapsed_s": round((datetime.datetime.now() - t0).total_seconds(), 2),
            })
            try:
                rec["result"] = json.loads(cp.stdout.strip().splitlines()[-1])
            except Exception:  # noqa: BLE001
                rec["result"] = {"raw_stdout": cp.stdout[-2000:], "raw_stderr": cp.stderr[-2000:]}
        except subprocess.TimeoutExpired as e:
            rec.update({
                "rc": None, "timeout": True,
                "elapsed_s": round((datetime.datetime.now() - t0).total_seconds(), 2),
                "stderr": (e.stderr or "")[-1000:] if isinstance(e.stderr, str) else "",
            })
        attempts.append(rec)
        ok = isinstance(rec.get("result"), dict) and rec["result"].get("ok") is True
        if ok or not allow_retry:
            break
    return {"attempts": attempts, "final": attempts[-1]}


if os.path.exists(py):
    res["live_smoke"]["calls"]["fnv_route"] = run_probe("fnv", ["fnv"], allow_retry=False)
    res["live_smoke"]["calls"]["websearch_exa_session_b"] = run_probe(
        "websearch-b",
        ["websearch", "ses_probe_20261219_b", "OpenCode Exa Parallel MCP web search", "3"],
        allow_retry=True,
    )
    res["live_smoke"]["calls"]["websearch_parallel_session_a"] = run_probe(
        "websearch-a",
        ["websearch", "ses_probe_20261219_a", "OpenCode Exa Parallel MCP web search", "3"],
        allow_retry=True,
    )
    res["live_smoke"]["calls"]["webfetch_example"] = run_probe(
        "webfetch",
        ["webfetch", "https://example.com", "text"],
        allow_retry=True,
    )

    def final_ok(key):
        c = res["live_smoke"]["calls"][key]["final"]
        return isinstance(c.get("result"), dict) and c["result"].get("ok") is True
    ws = []
    for key in ["websearch_exa_session_b", "websearch_parallel_session_a"]:
        f = res["live_smoke"]["calls"][key]["final"]
        r = f.get("result") if isinstance(f.get("result"), dict) else {}
        content = r.get("content") if isinstance(r.get("content"), dict) else {}
        ws.append({
            "key": key,
            "ok": r.get("ok"),
            "provider": r.get("provider"),
            "count": r.get("count"),
            "elapsed_s": f.get("elapsed_s"),
            "error_code": r.get("error_code"),
        })
    res["live_smoke"]["checks"] = {
        "fnv_route_ok": final_ok("fnv_route"),
        "websearch_any_ok": any(x["ok"] is True for x in ws),
        "websearch_summary": ws,
        "webfetch_ok": final_ok("webfetch_example"),
    }
else:
    res["live_smoke"]["error"] = "packaged python.exe missing"

# ---- post-test file counts & pollution ----
wu_snap_post = snapshot_tree(wu) if os.path.isdir(wu) else {}
added = sorted(k for k in wu_snap_post if k not in wu_snap_pre)
removed = sorted(k for k in wu_snap_pre if k not in wu_snap_post)
changed = sorted(k for k in wu_snap_post if k in wu_snap_pre and wu_snap_post[k] != wu_snap_pre[k])
post_forbidden = {"pycache_dirs": 0, "pyc_files": 0, "pyo_files": 0, "test_context": 0}
if os.path.exists(wrt):
    for dp, dn, fn in os.walk(wrt):
        if os.path.basename(dp) == "__pycache__":
            post_forbidden["pycache_dirs"] += 1
        for f in fn:
            if f.endswith(".pyc"):
                post_forbidden["pyc_files"] += 1
            if f.endswith(".pyo"):
                post_forbidden["pyo_files"] += 1
            if f.startswith("test_context_"):
                post_forbidden["test_context"] += 1
res["live_smoke"]["win_unpacked_files_before_tests"] = len(wu_snap_pre)
res["live_smoke"]["win_unpacked_files_after_tests"] = len(wu_snap_post)
res["live_smoke"]["win_unpacked_added_after_tests"] = added
res["live_smoke"]["win_unpacked_removed_after_tests"] = removed
res["live_smoke"]["win_unpacked_changed_after_tests"] = changed
res["live_smoke"]["post_tests_forbidden_counts"] = post_forbidden
res["live_smoke"]["post_test_files_unchanged"] = len(added) == 0 and len(removed) == 0 and len(changed) == 0

with open(os.path.join(BUILD, "postpack_evidence.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

# ---- readable report ----
L = []
L.append(f"1.0.0-e postpack evidence @ {res['timestamp']}")
L.append("--- PACK META ---")
L.append(json.dumps(pack_meta, ensure_ascii=False))
L.append("--- DIST ---")
L.append(f"exists={res['dist']['exists']} files={res['dist']['files']} bytes={res['dist']['bytes']} top={res['dist']['top']}")
for it in top_info:
    L.append("TOP " + json.dumps(it, ensure_ascii=False))
L.append("RESIDUE " + json.dumps(res["residue_check"], ensure_ascii=False))
L.append("--- SETUP EXE ---")
L.append(json.dumps(res["setup_exe"], ensure_ascii=False))
L.append("--- PACKAGE/LOG ---")
L.append("package_json=" + json.dumps(res["package_json_version"], ensure_ascii=False))
L.append("builder_debug=" + json.dumps(res["builder_debug_yml"], ensure_ascii=False))
L.append("pack_log_scan=" + json.dumps(res["pack_log_scan"], ensure_ascii=False))
L.append("--- WIN UNPACKED / PTH ---")
L.append("win_unpacked=" + json.dumps(res["win_unpacked"], ensure_ascii=False))
L.append("win_pth=" + json.dumps(res["win_pth"], ensure_ascii=False))
L.append("--- SEARCH FIX (builtin_tools.py) ---")
L.append(json.dumps(res["search_fix_builtin_tools"], ensure_ascii=False))
L.append("--- MANIFEST ---")
L.append("win_manifest=" + json.dumps(res["win_manifest"], ensure_ascii=False))
L.append("staged_manifest=" + json.dumps(res["staged_manifest"], ensure_ascii=False))
L.append("manifest_vs_staged=" + json.dumps(res.get("manifest_vs_staged"), ensure_ascii=False))
L.append("--- ASSETS ---")
L.append("provider_contracts=" + json.dumps(res["win_provider_contracts"], ensure_ascii=False))
L.append("provider_seed_check=" + json.dumps(res["provider_seed_check"], ensure_ascii=False))
L.append("tui=" + json.dumps(res["win_tui_exe"], ensure_ascii=False))
L.append("keep_txt=" + json.dumps(res["keep_txt"], ensure_ascii=False))
L.append("session_three=" + json.dumps(res["session_three_files"], ensure_ascii=False))
L.append("openapi=" + json.dumps(res["openapi_spec"], ensure_ascii=False))
L.append("forbidden_pre=" + json.dumps(res["win_runtime_forbidden_counts"], ensure_ascii=False) + " test_context_hits=" + json.dumps(res["test_context_py_hits"], ensure_ascii=False))
L.append("--- ASAR / RENDERER ---")
L.append("app_asar=" + json.dumps(res["app_asar"], ensure_ascii=False))
L.append("out_main_index=" + json.dumps(res["out_main_index"], ensure_ascii=False))
L.append("renderer_hits=" + json.dumps(res["renderer_hits"], ensure_ascii=False))
L.append("renderer_hit_labels=" + json.dumps(res["renderer_hit_labels"], ensure_ascii=False))
L.append("--- LIVE SMOKE ---")
L.append(json.dumps({k: v for k, v in res["live_smoke"].items() if k != "calls"}, ensure_ascii=False, indent=2))
for name, call in res["live_smoke"].get("calls", {}).items():
    L.append(f"CALL {name}: " + json.dumps(call, ensure_ascii=False))
with open(os.path.join(BUILD, "postpack_evidence.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L))
print("WROTE postpack_evidence.json / postpack_evidence.txt")
