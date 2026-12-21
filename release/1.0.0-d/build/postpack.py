# -*- coding: utf-8 -*-
"""1.0.0-d post-pack evidence collection (read-only; python tests in temporary cwd)."""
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
REL = r"D:\eureka_agent\test_reports\release_1_0_0_d"
BUILD = os.path.join(REL, "build")
ARCHIVE_C = os.path.join(REL, "dist_1.0.0-c_archive")

SIX_FILES = [
    "kernel_guardian.py",
    "u0_kernel_standalone.py",
    "f34_hang_guard.py",
    "f34_hang_guard_standalone.py",
    "f34_eureka_guard_standalone.py",
    "u0_aux_guardian.py",
]
OLD_GATE_RE = re.compile(r"(?:^|\n)\s*(?:DEFAULT_)?MIN_AVAIL_MB\s*=\s*6144\b")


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
    """Parse asar header and return parsed JSON content of top-level entry if present."""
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
EXPECTED_TOP = ["Eureka-Agent-1.0.0-d-x64-setup.exe", "builder-debug.yml", "win-unpacked"]
top_info = []
for name in res["dist"]["top"]:
    p = os.path.join(dist, name)
    if os.path.isfile(p):
        top_info.append(info(p))
    else:
        s = snapshot_tree(p)
        top_info.append(
            {
                "path": p,
                "status": "DIR",
                "files": len(s),
                "bytes": sum(v[0] for v in s.values()),
                "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds"),
            }
        )
res["dist_top_info"] = top_info
res["residue_check"] = {
    "expected_top": EXPECTED_TOP,
    "top_matches_expected": res["dist"]["top"] == EXPECTED_TOP,
    "unexpected_top": [n for n in res["dist"]["top"] if n not in EXPECTED_TOP],
    "nsis_7z_present": any(e["rel"].lower().endswith((".7z", ".nsis.7z")) for e in entries),
    "uninstaller_present": any("__uninstaller" in e["rel"].lower() for e in entries),
    "old_version_entries": [
        e["rel"] for e in entries
        if re.search(r"1\.0\.0-[abc](?![0-9A-Za-z])", e["rel"])
    ],
}

setup_rel = "Eureka-Agent-1.0.0-d-x64-setup.exe"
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
        "file_version_is_1_0_0_d": fv == "1.0.0-d",
        "product_version_is_1_0_0_d": pv == "1.0.0-d",
        "product_name_is_eureka_agent": str(vinfo.get("ProductName") or "") == "Eureka Agent",
    }
    raw = scan_bytes(
        setup_path,
        {
            "ascii_requireAdministrator": b"requireAdministrator",
            "utf8_level_requireAdministrator": b'level="requireAdministrator"',
            "utf16le_requireAdministrator": "requireAdministrator".encode("utf-16-le"),
            "utf8_8gb_text": "系统最小内存建议为 8GB".encode("utf-8"),
            "utf16le_8gb_text": "系统最小内存建议为 8GB".encode("utf-16-le"),
        },
    )
    res["setup_exe"]["raw_scan"] = raw
    res["setup_exe"]["manifest_level_requireAdministrator_hit"] = bool(
        raw.get("utf8_level_requireAdministrator") or raw.get("ascii_requireAdministrator")
    )

pkg = json.load(open(os.path.join(CH, "package.json"), encoding="utf-8"))
res["package_json_version"] = {"version": pkg.get("version"), "is_1_0_0_d": pkg.get("version") == "1.0.0-d"}

bd = os.path.join(dist, "builder-debug.yml")
res["builder_debug_yml"] = info(bd)
if os.path.exists(bd):
    txt = open(bd, encoding="utf-8", errors="replace").read()
    res["builder_debug_yml"]["is_patterns_only"] = "firstOrDefaultFilePatterns" in txt

wu = os.path.join(dist, "win-unpacked")
res["win_unpacked"] = {"exists": os.path.isdir(wu)}
if os.path.isdir(wu):
    wu_snap = snapshot_tree(wu)
    res["win_unpacked"].update({"files": len(wu_snap), "bytes": sum(v[0] for v in wu_snap.values())})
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
    "has_drive_abs": any(
        l.strip()[:1].isalpha() and l.strip()[1:2] == ":" for l in pth_txt.splitlines() if l.strip()
    ),
}

# ---- six fixed sources in package ----
src_mod = os.path.join(REPO, "modules", "模块0_核适配层")
win_mod = os.path.join(wrt, "modules", "模块0_核适配层")
staged_mod = os.path.join(CH, "resources", "runtime", "modules", "模块0_核适配层")
fix = {}
for name in SIX_FILES:
    sp = os.path.join(src_mod, name)
    wp = os.path.join(win_mod, name)
    stp = os.path.join(staged_mod, name)
    si, wi, sti = info(sp), info(wp), info(stp)
    fix[name] = {
        "source_sha256": si.get("sha256"),
        "source_size": si.get("size"),
        "win_sha256": wi.get("sha256"),
        "win_size": wi.get("size"),
        "staged_sha256": sti.get("sha256"),
        "win_exists": wi.get("status") == "EXISTS",
        "win_matches_source": wi.get("sha256") is not None and wi.get("sha256") == si.get("sha256"),
        "staged_matches_source": sti.get("sha256") is not None and sti.get("sha256") == si.get("sha256"),
    }
res["fixed_modules"] = fix

kgp = os.path.join(win_mod, "kernel_guardian.py")
kg_txt = open(kgp, encoding="utf-8", errors="replace").read() if os.path.exists(kgp) else ""
res["kernel_guardian_text_checks"] = {
    "MIN_AVAIL_MB = 3072": "MIN_AVAIL_MB = 3072" in kg_txt,
    "MIN_SPAWN_AVAIL_MB = 3072": "MIN_SPAWN_AVAIL_MB = 3072" in kg_txt,
    "RESOURCE_WARN_MB = 6144": "RESOURCE_WARN_MB = 6144" in kg_txt,
    "RESOURCE_POLICY_VERSION = 2": "RESOURCE_POLICY_VERSION = 2" in kg_txt,
}
u0p = os.path.join(win_mod, "u0_kernel_standalone.py")
u0_txt = open(u0p, encoding="utf-8", errors="replace").read() if os.path.exists(u0p) else ""
res["u0_standalone_text_checks"] = {
    "--replace-stale-policy": "--replace-stale-policy" in u0_txt,
    "legacy_guard_stop_failed": "legacy_guard_stop_failed" in u0_txt,
}
gate_checks = {}
for name in [
    "f34_hang_guard.py",
    "f34_hang_guard_standalone.py",
    "f34_eureka_guard_standalone.py",
    "u0_aux_guardian.py",
]:
    p = os.path.join(win_mod, name)
    txt = open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
    lines = [
        l.strip() for l in txt.splitlines()
        if re.search(r"(DEFAULT_)?MIN_(SPAWN_)?AVAIL_MB|RESOURCE_POLICY_VERSION", l)
        and ("=" in l or "3072" in l or "6144" in l)
    ]
    gate_checks[name] = {
        "exists": os.path.exists(p),
        "has_old_6144_default": bool(OLD_GATE_RE.search(txt)),
        "old_default_assignments": re.findall(r"(?:DEFAULT_)?MIN_AVAIL_MB\s*=\s*(\d+)", txt),
        "marker_lines": lines[:12],
    }
res["f34_aux_gate_checks"] = gate_checks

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
    res["win_manifest"].update(
        {
            "keys": list(mj.keys()),
            "schemaVersion": mj.get("schemaVersion"),
            "generatedAt": mj.get("generatedAt"),
            "platform": mj.get("platform"),
            "component_keys": list(comps.keys()),
            "component_versions": {k: (comps.get(k) or {}).get("version") for k in comps},
            "bridge_guardian_component": bgc,
            "bridge_guardian_component_sha_matches_file": bool(
                bgc
                and (bgc.get("sha256") or "").lower() == (bg_win.get("sha256") or "").lower()
                and bgc.get("size") == bg_win.get("size")
            ),
            "bridge_guardian_sha_is_8bec36e0": bool(
                bgc and (bgc.get("sha256") or "").lower() == "8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399"
            ),
            "bridge_guardian_file": bg_win,
            "modulesMirror_summary": {
                k: (mj.get("modulesMirror") or {}).get(k)
                for k in ["mode", "moduleCount", "totalFiles", "totalBytes"]
            },
            "components_detail": {
                k: {kk: (comps.get(k) or {}).get(kk) for kk in ["version", "size", "fileCount", "paths", "sha256"]}
                for k in comps
            },
        }
    )
    if sj is not None:
        res["manifest_vs_staged"] = {
            "sha_equal": res["win_manifest"].get("sha256") == res["staged_manifest"].get("sha256"),
            "size_equal": res["win_manifest"].get("size") == res["staged_manifest"].get("size"),
            "components_equal": (mj.get("components") or {}) == (sj.get("components") or {}),
            "schemaVersion_equal": mj.get("schemaVersion") == sj.get("schemaVersion"),
            "generatedAt_equal": mj.get("generatedAt") == sj.get("generatedAt"),
            "modulesMirror_equal": (mj.get("modulesMirror") or {}) == (sj.get("modulesMirror") or {}),
        }

# ---- aep pool ----
pool_src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "aep", "pool.py")
pool_win = os.path.join(wrt, "modules", "模块i_EurekaProkaryon", "aep", "pool.py")
pool_arch = os.path.join(ARCHIVE_C, "win-unpacked", "resources", "runtime", "modules", "模块i_EurekaProkaryon", "aep", "pool.py")
ps, pw, pa = info(pool_src), info(pool_win), info(pool_arch)
res["aep_pool"] = {
    "source": ps,
    "win_unpacked": pw,
    "archive_1_0_0_c": pa,
    "win_matches_source": pw.get("sha256") == ps.get("sha256") and pw.get("sha256") is not None,
    "unchanged_vs_1_0_0_c": pw.get("sha256") == pa.get("sha256") and pw.get("sha256") is not None,
    "sha_is_4b329984": (pw.get("sha256") or "").startswith("4b329984"),
}

# ---- app.asar / out main / renderer ----
app_asar = os.path.join(wr, "app.asar")
res["app_asar"] = info(app_asar)
if os.path.exists(app_asar):
    needles = {
        "replace_stale_policy": b"--replace-stale-policy",
        "legacy_guard_stop_failed": b"legacy_guard_stop_failed",
        "eureka-diagnostics:export": b"eureka-diagnostics:export",
        "Eureka-Diagnostics": b"Eureka-Diagnostics",
        "EurekaDiagnostics": b"EurekaDiagnostics",
        "export_diag_zh_utf8": "导出诊断包".encode("utf-8"),
        "prewarm_failed_zh_utf8": "预热未完成".encode("utf-8"),
        "system_memory_tight_zh_utf8": "系统内存偏紧".encode("utf-8"),
        "resource_tight": b"resource_tight",
        "model_context_overflow": b"model_context_overflow",
        "EUREKA_SPAWN_UNSUPPORTED_PACKAGED": b"EUREKA_SPAWN_UNSUPPORTED_PACKAGED",
        "version_json_compact": b'"version":"1.0.0-d"',
        "version_json_spaced": b'"version": "1.0.0-d"',
        "version_plain": b"1.0.0-d",
    }
    res["app_asar"]["raw_scan"] = scan_bytes(app_asar, needles)
    res["app_asar"]["scan_note"] = "raw byte scan (UTF-8 for Chinese); no extraction/modification"
    pj = extract_asar_json_entry(app_asar, "package.json")
    if "json" in pj:
        res["app_asar"]["package_json"] = {
            "name": pj["json"].get("name"),
            "version": pj["json"].get("version"),
            "version_is_1_0_0_d": pj["json"].get("version") == "1.0.0-d",
        }
    else:
        res["app_asar"]["package_json"] = pj

out_idx = os.path.join(CH, "out", "main", "index.js")
res["out_main_index"] = info(out_idx)
if os.path.exists(out_idx):
    res["out_main_index"]["raw_scan"] = scan_bytes(
        out_idx,
        {
            "replace_stale_policy": b"--replace-stale-policy",
            "legacy_guard_stop_failed": b"legacy_guard_stop_failed",
            "eureka-diagnostics:export": b"eureka-diagnostics:export",
            "Eureka-Diagnostics": b"Eureka-Diagnostics",
            "EurekaDiagnostics": b"EurekaDiagnostics",
            "export_diag_zh_utf8": "导出诊断包".encode("utf-8"),
            "prewarm_failed_zh_utf8": "预热未完成".encode("utf-8"),
            "resource_tight": b"resource_tight",
            "model_context_overflow": b"model_context_overflow",
            "version_plain": b"1.0.0-d",
        },
    )
rend_dir = os.path.join(CH, "out", "renderer")
rend_hits = []
if os.path.isdir(rend_dir):
    nl = [
        ("导出诊断包".encode("utf-8"), "export_diag_zh"),
        ("预热未完成".encode("utf-8"), "prewarm_failed_zh"),
        (b"eureka-diagnostics:export", "diag_channel"),
        (b"resource_tight", "resource_tight"),
        (b"model_context_overflow", "model_context_overflow"),
    ]
    for dp, dn, fn in os.walk(rend_dir):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                if os.path.getsize(fp) > 80 * 1024 * 1024:
                    continue
                b = open(fp, "rb").read()
                hit = [label for nb, label in nl if nb in b]
                if hit:
                    rend_hits.append({"file": os.path.relpath(fp, CH), "hits": hit})
            except OSError:
                pass
res["renderer_hits"] = rend_hits[:40]
res["renderer_hit_labels"] = sorted({h for r in rend_hits for h in r["hits"]})

# ---- assets unchanged ----
pcs = []
if os.path.exists(wr):
    for dp, dn, fn in os.walk(wr):
        if "provider_contract.json" in fn:
            fp = os.path.join(dp, "provider_contract.json")
            try:
                d = json.load(open(fp, encoding="utf-8"))
                ctx = (
                    d.get("providers", {})
                    .get("deepseek", {})
                    .get("models", {})
                    .get("deepseek-flash", {})
                    .get("limit", {})
                    .get("context")
                )
            except Exception as e:  # noqa: BLE001
                ctx = f"ERR {e}"
            pcs.append({"path": fp, "sha256": sha256(fp), "deepseek_flash_context": ctx, "size": os.path.getsize(fp)})
res["win_provider_contracts"] = pcs
res["provider_seed_check"] = {
    "count": len(pcs),
    "only_one": len(pcs) == 1,
    "sha_is_dee9a630": all(
        (p.get("sha256") or "") == "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155" for p in pcs
    ),
    "context_is_1000000": all(p.get("deepseek_flash_context") == 1000000 for p in pcs),
}
res["win_tui_exe"] = info(os.path.join(wr, "eureka-tui", "eureka-tui.exe"))
res["win_tui_exe"]["sha_ok"] = (res["win_tui_exe"].get("sha256") or "") == "571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb"
keep_win = os.path.join(wrt, "git", "tmp", "KEEP.txt")
res["keep_txt"] = {
    "path": keep_win,
    **info(keep_win),
    "tmp_is_dir": os.path.isdir(os.path.join(wrt, "git", "tmp")),
}

sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", name)
    winp = os.path.join(wrt, "modules", "模块i_EurekaProkaryon", "session", name)
    staged = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", name)
    si, wi, sti = info(src), info(winp), info(staged)
    sess[name] = {
        "source_sha256": si.get("sha256"),
        "win_sha256": wi.get("sha256"),
        "staged_sha256": sti.get("sha256"),
        "all_equal": si.get("sha256") == wi.get("sha256") == sti.get("sha256") and si.get("sha256") is not None,
    }
res["session_three_files"] = sess
res["openapi_spec"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_spec"]["unchanged"] = (
    res["openapi_spec"].get("sha256") == "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"
)

# ---- pollution (pre-test) ----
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

# ---- pack log ----
ll = open(os.path.join(BUILD, "pack_attempt1.log"), encoding="utf-8", errors="replace").read().splitlines()
res["pack_log_scan"] = {
    "total_lines": len(ll),
    "warning_6000_count": sum(1 for l in ll if "warning 6000" in l),
    "warning_6001_count": sum(1 for l in ll if "warning 6001" in l),
    "warning_6000_hits": [l[:240] for l in ll if "warning 6000" in l],
    "warning_6001_hits": [l[:240] for l in ll if "warning 6001" in l],
    "error_colon_count": sum(1 for l in ll if "Error:" in l),
    "cross_mark_count": sum(1 for l in ll if "⨯" in l),
    "exit_code_1_count": sum(1 for l in ll if "Exit code: 1" in l),
    "error_hits": [
        l[:240] for l in ll
        if any(k in l for k in ["⨯", "Error:", "ERR_ELECTRON", "ELIFECYCLE", "Exit code: 1", "failedTask"])
    ],
    "skip_runtime_stage_evidence": [l[:240] for l in ll if "EUREKA_SKIP_RUNTIME_STAGE" in l or "跳过暂存" in l],
    "staging_lines": [l[:260] for l in ll if any(k in l for k in ["runtime stage", "暂存", "runtime bundle", "manifest"])][:20],
    "nsis_lines": [l[:300] for l in ll if any(k in l for k in ["building        target=nsis", "rename file", "__uninstaller"])],
    "nonfatal_warnings": [l[:220] for l in ll if any(k in l for k in ["Unknown env config", "[EVAL] Warning", "DEP0190", "dependency not found"])],
}

# ---- packaged python tests ----
smoke_cwd = os.path.join(BUILD, "smoke_cwd")
os.makedirs(smoke_cwd, exist_ok=True)
py = os.path.join(wrt, "python", "python.exe")
env = os.environ.copy()
for k in ["PYTHONPATH", "PYTHONHOME", "EUREKA_SPECTRUM_OFFSET", "EUREKA_SKIP_RUNTIME_STAGE", "EUREKA_INSTANCE_TAG"]:
    env.pop(k, None)
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["PYTHONIOENCODING"] = "utf-8"
smoke = {
    "cwd": smoke_cwd,
    "python": py,
    "python_exists": os.path.exists(py),
    "env_note": "PYTHONPATH/PYTHONHOME/EUREKA_* removed; PYTHONDONTWRITEBYTECODE=1",
    "tests": {},
}
win_snap_before_tests = snapshot_tree(wu)
if os.path.exists(py):
    py_exe = '"' + py + '"'
    rt_abs = wrt
    tests = [
        (
            "find_spec",
            [py, "-c", "import sys; sys.stdout.reconfigure(encoding='utf-8'); import importlib.util as u; print(u.find_spec('模块0_核适配层'), u.find_spec('模块i_EurekaProkaryon'))"],
            30,
        ),
        (
            "kernel_standalone_help",
            [py, "-m", "模块0_核适配层.u0_kernel_standalone", "--help"],
            30,
        ),
        (
            "constants",
            [
                py, "-c",
                "import sys; sys.stdout.reconfigure(encoding='utf-8'); "
                "import 模块0_核适配层.kernel_guardian as k; "
                "import 模块0_核适配层.f34_hang_guard as f; "
                "import 模块0_核适配层.u0_aux_guardian as a; "
                "print('KG', k.MIN_AVAIL_MB, k.MIN_SPAWN_AVAIL_MB, k.RESOURCE_WARN_MB, k.RESOURCE_POLICY_VERSION); "
                "print('F34', f.DEFAULT_MIN_AVAIL_MB); "
                "print('AUX', a.MIN_AVAIL_MB)",
            ],
            30,
        ),
        (
            "import_bridge_guardian",
            [
                py, "-c",
                "import sys; sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, r'" + rt_abs + "'); "
                "import bridge_guardian; print(bridge_guardian.__file__)",
            ],
            30,
        ),
        (
            "shard_worker_help",
            [py, "-m", "模块i_EurekaProkaryon.aep.shard_worker", "--help"],
            30,
        ),
        (
            "kernel_standalone_status",
            [py, "-m", "模块0_核适配层.u0_kernel_standalone", "--status"],
            30,
        ),
    ]
    for name, cmd, tmo in tests:
        t0 = datetime.datetime.now()
        try:
            cp = subprocess.run(
                cmd, cwd=smoke_cwd, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=tmo,
                creationflags=0x08000000,
            )
            smoke["tests"][name] = {
                "cmd": cmd,
                "rc": cp.returncode,
                "elapsed_sec": round((datetime.datetime.now() - t0).total_seconds(), 2),
                "stdout": cp.stdout[-4000:],
                "stderr": cp.stderr[-4000:],
            }
        except subprocess.TimeoutExpired as e:
            smoke["tests"][name] = {
                "cmd": cmd,
                "rc": None,
                "timeout": True,
                "elapsed_sec": round((datetime.datetime.now() - t0).total_seconds(), 2),
                "stdout": (e.stdout or "")[-2000:] if isinstance(e.stdout, str) else "",
                "stderr": (e.stderr or "")[-2000:] if isinstance(e.stderr, str) else "",
            }
else:
    smoke["error"] = "packaged python.exe missing"

# ---- assertions on python tests ----
t = smoke["tests"]
def _stdout(n):
    return (t.get(n, {}).get("stdout") or "")

checks = {}
if t:
    fs_out = _stdout("find_spec")
    checks["find_spec_rc0"] = t.get("find_spec", {}).get("rc") == 0
    checks["find_spec_both_module_specs"] = (
        fs_out.count("ModuleSpec(name=") >= 2 and "None" not in fs_out
        and "模块0_核适配层" in fs_out and "模块i_EurekaProkaryon" in fs_out
    )
    hp = t.get("kernel_standalone_help", {})
    checks["help_rc0_has_replace_stale_policy"] = (
        hp.get("rc") == 0 and "--replace-stale-policy" in ((hp.get("stdout") or "") + (hp.get("stderr") or ""))
    )
    co_out = _stdout("constants")
    m_kg = re.search(r"KG\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", co_out)
    m_f34 = re.search(r"F34\s+(\d+)", co_out)
    m_aux = re.search(r"AUX\s+(\d+)", co_out)
    checks["constants_rc0"] = t.get("constants", {}).get("rc") == 0
    checks["constants_values_3072_3072_6144_2_3072_3072"] = bool(
        m_kg and m_f34 and m_aux
        and tuple(int(x) for x in m_kg.groups()) == (3072, 3072, 6144, 2)
        and int(m_f34.group(1)) == 3072
        and int(m_aux.group(1)) == 3072
    )
    checks["constants_parsed"] = {
        "kernel_guardian": [int(x) for x in m_kg.groups()] if m_kg else None,
        "f34_hang_guard_DEFAULT_MIN_AVAIL_MB": int(m_f34.group(1)) if m_f34 else None,
        "u0_aux_guardian_MIN_AVAIL_MB": int(m_aux.group(1)) if m_aux else None,
        "raw_stdout": co_out.strip()[:600],
    }
    checks["import_bridge_guardian_rc0"] = (
        t.get("import_bridge_guardian", {}).get("rc") == 0
        and "bridge_guardian.py" in _stdout("import_bridge_guardian")
    )
    checks["shard_worker_help_rc0"] = t.get("shard_worker_help", {}).get("rc") == 0
    checks["status_rc0"] = t.get("kernel_standalone_status", {}).get("rc") == 0
smoke["checks"] = checks

win_snap_after_tests = snapshot_tree(wu)
added = sorted(k for k in win_snap_after_tests if k not in win_snap_before_tests)
removed = sorted(k for k in win_snap_before_tests if k not in win_snap_after_tests)
changed = sorted(
    k for k in win_snap_after_tests if k in win_snap_before_tests and win_snap_after_tests[k] != win_snap_before_tests[k]
)
smoke["win_unpacked_files_before_tests"] = len(win_snap_before_tests)
smoke["win_unpacked_files_after_tests"] = len(win_snap_after_tests)
smoke["win_unpacked_added_after_tests"] = added
smoke["win_unpacked_removed_after_tests"] = removed
smoke["win_unpacked_changed_after_tests"] = changed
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
smoke["post_tests_forbidden_counts"] = post_forbidden
res["smoke"] = smoke

with open(os.path.join(BUILD, "postpack_evidence.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

L = [f"1.0.0-d postpack evidence @ {res['timestamp']}"]
pm = res["pack_meta"]
L.append(f"pack rc={pm['rc']} timed_out={pm['timed_out']} elapsed={pm['elapsed_sec']}s start={pm['start']} end={pm['end']} lines={pm['lines']}")
L.append(f"package.json version={res['package_json_version']}")
L.append(f"dist exists={res['dist']['exists']} files={res['dist']['files']} bytes={res['dist']['bytes']} top={res['dist']['top']}")
L.append("DIST TOP:")
for it in top_info:
    if it.get("status") == "DIR":
        L.append(f"  DIR {it['path']} files={it['files']} bytes={it['bytes']}")
    else:
        L.append(f"  FILE {it['path']} size={it['size']} mtime={it['mtime']} sha256={it.get('sha256','')}")
L.append("RESIDUE: " + json.dumps(res["residue_check"], ensure_ascii=False))
L.append("SETUP EXE: " + json.dumps(res["setup_exe"], ensure_ascii=False))
L.append("builder-debug.yml: " + json.dumps(res["builder_debug_yml"], ensure_ascii=False))
L.append("win-unpacked: " + json.dumps(res["win_unpacked"], ensure_ascii=False))
L.append("win pth: " + json.dumps(res["win_pth"], ensure_ascii=False))
L.append("FIXED MODULES:")
for n in SIX_FILES:
    L.append(f"  {n}: {json.dumps(fix[n], ensure_ascii=False)}")
L.append("kernel_guardian text checks: " + json.dumps(res["kernel_guardian_text_checks"], ensure_ascii=False))
L.append("u0_standalone text checks: " + json.dumps(res["u0_standalone_text_checks"], ensure_ascii=False))
L.append("f34/aux gate checks: " + json.dumps(res["f34_aux_gate_checks"], ensure_ascii=False))
L.append("win manifest: " + json.dumps(res["win_manifest"], ensure_ascii=False))
L.append("staged manifest: " + json.dumps(res["staged_manifest"], ensure_ascii=False))
L.append("manifest_vs_staged: " + json.dumps(res.get("manifest_vs_staged"), ensure_ascii=False))
L.append("aep_pool: " + json.dumps(res["aep_pool"], ensure_ascii=False))
L.append("app.asar: " + json.dumps(res["app_asar"], ensure_ascii=False))
L.append("out/main/index.js: " + json.dumps(res["out_main_index"], ensure_ascii=False))
L.append("renderer hits: " + json.dumps(res["renderer_hits"], ensure_ascii=False))
L.append("renderer hit labels: " + json.dumps(res["renderer_hit_labels"], ensure_ascii=False))
L.append("provider contracts: " + json.dumps(res["win_provider_contracts"], ensure_ascii=False))
L.append("provider seed check: " + json.dumps(res["provider_seed_check"], ensure_ascii=False))
L.append("TUI: " + json.dumps(res["win_tui_exe"], ensure_ascii=False))
L.append("KEEP.txt: " + json.dumps(res["keep_txt"], ensure_ascii=False))
L.append("session three: " + json.dumps(res["session_three_files"], ensure_ascii=False))
L.append("openapi: " + json.dumps(res["openapi_spec"], ensure_ascii=False))
L.append("test_context hits: " + json.dumps(res["test_context_py_hits"], ensure_ascii=False) + " forbidden=" + json.dumps(res["win_runtime_forbidden_counts"], ensure_ascii=False))
L.append("PACK LOG SCAN: " + json.dumps(res["pack_log_scan"], ensure_ascii=False))
L.append("PYTHON TESTS:")
for name, tt in smoke["tests"].items():
    L.append(f"  [{name}] rc={tt.get('rc')} elapsed={tt.get('elapsed_sec')}s")
    if tt.get("stdout"):
        L.append("    stdout: " + tt["stdout"].strip().replace("\n", " | ")[:1200])
    if tt.get("stderr"):
        L.append("    stderr: " + tt["stderr"].strip().replace("\n", " | ")[:1200])
L.append("SMOKE CHECKS: " + json.dumps(smoke["checks"], ensure_ascii=False))
L.append(f"win-unpacked files before/after tests: {smoke['win_unpacked_files_before_tests']} / {smoke['win_unpacked_files_after_tests']}")
L.append("win-unpacked added/removed/changed after tests: " + json.dumps({
    "added": smoke["win_unpacked_added_after_tests"],
    "removed": smoke["win_unpacked_removed_after_tests"],
    "changed": smoke["win_unpacked_changed_after_tests"],
}, ensure_ascii=False))
L.append("post tests forbidden counts: " + json.dumps(smoke["post_tests_forbidden_counts"], ensure_ascii=False))

with open(os.path.join(BUILD, "postpack_evidence.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L))
print("WROTE", os.path.join(BUILD, "postpack_evidence.json"), os.path.join(BUILD, "postpack_evidence.txt"))
