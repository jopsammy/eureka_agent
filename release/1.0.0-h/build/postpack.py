# -*- coding: utf-8 -*-
"""1.0.0-h post-pack evidence collection (static/text checks only; read-only on dist; no app launch)."""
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
REL = r"D:\eureka_agent\test_reports\release_1_0_0_h"
BUILD = os.path.join(REL, "build")
VERSION = "1.0.0-h"
SETUP_NAME = "Eureka-Agent-1.0.0-h-x64-setup.exe"
OLD_G_SETUP_SHA = "e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad"
OLD_F_ARCHIVE_SETUP = os.path.join(REPO, "test_reports", "release_1_0_0_g", "dist_1.0.0-f_archive", "dist",
                                   "Eureka-Agent-1.0.0-f-x64-setup.exe")
OLD_F_SHA = "7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46"

MAIN_NEEDLES = [
    "EUREKA_SPAWN_UNSUPPORTED_PACKAGED",
    "PACKAGED_SELF_ITERATION",
    "self-iteration",
    "23336",
    "EUREKA_SELF_ITERATION",
    "EUREKA_ISOLATION",
    "auxiliary",
    "target-diagnostics.json",
    "app-error-digest.json",
    "EUREKA_PROKARYON_PORT",
    "instances",
    "instance_launch.log",
    # identifiers / legacy-compatible markers recorded for context
    "打包态仅支持多开浅隔离",
    "eureka_config_seed.json",
    "EUREKA_SPECTRUM_OFFSET",
    "EUREKA_CACHE_DIR",
    "EUREKA_API_PORT",
    "EUREKA_IS_PACKAGED",
    "EUREKA_INSTANCE_TAG",
    "buildPackagedRegularSpawnEnv",
    "packagedInstanceUserDataDir",
    "packagedSeedPath",
    "packagedRuntimePortsPath",
    "packagedLogFilePath",
    "PACKAGED_AUX_CWD_SUBDIR",
]
MAIN_REQUIRED = [
    "EUREKA_SPAWN_UNSUPPORTED_PACKAGED",
    "PACKAGED_SELF_ITERATION",
    "self-iteration",
    "23336",
    "EUREKA_SELF_ITERATION",
    "EUREKA_ISOLATION",
    "auxiliary",
    "target-diagnostics.json",
    "app-error-digest.json",
    "EUREKA_PROKARYON_PORT",
    "instances",
    "instance_launch.log",
    "PACKAGED_AUX_CWD_SUBDIR",
]
MAIN_IDENTIFIERS = [
    "buildPackagedRegularSpawnEnv",
    "packagedInstanceUserDataDir",
    "packagedSeedPath",
    "packagedRuntimePortsPath",
    "packagedLogFilePath",
    "EUREKA_CACHE_DIR",
    "EUREKA_API_PORT",
    "EUREKA_IS_PACKAGED",
    "EUREKA_INSTANCE_TAG",
]
RENDERER_NEEDLES = [
    "共享核",
    "共享桥",
    "浅隔离，新窗口并行",
    "eureka-spawn-status",
    "拉起多开实例（浅隔离，新窗口并行）",
    "spawn-preview",
]
RENDERER_REQUIRED = ["共享核", "共享桥", "浅隔离，新窗口并行", "eureka-spawn-status"]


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
    if not os.path.exists(path):
        return res
    pats = {k: k.encode("utf-8") for k in needles}
    overlap = max(len(v) for v in pats.values())
    carry = b""
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            buf = carry + chunk
            for k, n in pats.items():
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
                return {"error": f"{entry_name} not found in header",
                        "top_keys": list((header.get("files") or {}).keys())[:20]}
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


def asar_entries(asar_path):
    f = open(asar_path, "rb")
    a, bsz = struct.unpack("<II", f.read(8))
    hdr = f.read(bsz)
    payload_size, strlen = struct.unpack("<II", hdr[:8])
    d = json.loads(hdr[8:8 + strlen].decode("utf-8"))
    out = []

    def walk(node, prefix=""):
        for k, v in node.get("files", {}).items():
            name = prefix + "/" + k if prefix else k
            if "files" in v:
                walk(v, name)
            else:
                out.append((name, v))

    walk(d)
    f.seek(0)
    return f, 8 + bsz, out, list((d.get("files") or {}).keys())


def scan_log(log_path):
    raw = open(log_path, "rb").read()
    text = raw.decode("utf-8", errors="replace")
    ll = text.splitlines()
    return {
        "path": log_path,
        "bytes": len(raw),
        "lines": len(ll),
        "warning_6000_count": sum(1 for l in ll if "warning 6000" in l),
        "warning_6001_count": sum(1 for l in ll if "warning 6001" in l),
        "error_colon_count": sum(1 for l in ll if "Error:" in l),
        "error_word_count": sum(1 for l in ll if "Error" in l),
        "exit_code_1_count": sum(1 for l in ll if "Exit code: 1" in l),
        "sevenza_alloc_memory": "Can't allocate required memory" in text,
        "sevenza_exit8": ("exit code 8" in text.lower()) or ("exit code: 8" in text.lower()),
        "error_hits": [l[:240] for l in ll if any(k in l for k in ["Error:", "Error", "ERR_ELECTRON", "ELIFECYCLE", "Exit code: 1", "failedTask"])][:20],
        "nsis_lines": [l[:300] for l in ll if any(k in l for k in ["building        target=nsis", "rename file", "__uninstaller"])][:20],
        "nonfatal_warnings": [l[:220] for l in ll if any(k in l for k in ["Unknown env config", "[EVAL] Warning", "DEP0190", "dependency not found"])][:20],
    }


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "version": VERSION}

# ---- pack_meta.json (attempt1 failed 7za memory, attempt2 ok) ----
m1 = json.load(open(os.path.join(BUILD, "pack_attempt1_meta.json"), encoding="utf-8"))
m2 = json.load(open(os.path.join(BUILD, "pack_attempt2_meta.json"), encoding="utf-8"))
log1 = os.path.join(BUILD, "pack_attempt1.log")
log2 = os.path.join(BUILD, "pack_attempt2.log")
scan1 = scan_log(log1)
scan2 = scan_log(log2)
def end_ts(m):
    t0 = datetime.datetime.fromisoformat(m["timestamp"])
    return (t0 + datetime.timedelta(seconds=float(m.get("elapsed_s") or 0))).isoformat(timespec="seconds")
pack_meta = {
    "version": VERSION,
    "command": "pnpm.cmd pack:win:x64",
    "cwd": CH,
    "start": m1.get("timestamp"),
    "end": end_ts(m2),
    "elapsed_s": round(float(m1.get("elapsed_s") or 0) + float(m2.get("elapsed_s") or 0), 2),
    "rc": m2.get("rc"),
    "timed_out": m2.get("timed_out"),
    "retry": True,
    "retry_count": 1,
    "retry_reason": "attempt1 rc=1 due only to 7za.exe exit 8: ERROR: Can't allocate required memory! (NSIS nsis.7z step); partial dist archived to dist_failed_attempt1_7za_memory/dist then retried once",
    "env_cleaned": ["EUREKA_*", "XDG_*", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"],
    "env_removed_from_subprocess": sorted(set(m1.get("env_removed_from_subprocess", []) + m2.get("env_removed_from_subprocess", []))),
    "attempts": [
        {"attempt": 1, "timestamp": m1.get("timestamp"), "end": end_ts(m1), "rc": m1.get("rc"),
         "elapsed_s": m1.get("elapsed_s"), "timed_out": m1.get("timed_out"), "log": log1,
         "log_bytes": scan1["bytes"], "log_lines": scan1["lines"],
         "failure": "7za.exe exit 8: Can't allocate required memory!",
         "archive": os.path.join(REL, "dist_failed_attempt1_7za_memory", "dist")},
        {"attempt": 2, "timestamp": m2.get("timestamp"), "end": end_ts(m2), "rc": m2.get("rc"),
         "elapsed_s": m2.get("elapsed_s"), "timed_out": m2.get("timed_out"), "log": log2,
         "log_bytes": scan2["bytes"], "log_lines": scan2["lines"]},
    ],
}
with open(os.path.join(BUILD, "pack_meta.json"), "w", encoding="utf-8") as f:
    json.dump(pack_meta, f, ensure_ascii=False, indent=2)
res["pack_meta"] = pack_meta
res["pack_log_scan_attempt1"] = scan1
res["pack_log_scan_attempt2"] = scan2

# ---- archive before / attempt1 failure archive ----
res["archive_before"] = json.load(open(os.path.join(BUILD, "archive_before.json"), encoding="utf-8"))
res["attempt1_failed_archive"] = json.load(open(os.path.join(BUILD, "attempt1_failed_archive.json"), encoding="utf-8"))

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
EXPECTED_TOP = [SETUP_NAME, "builder-debug.yml", "win-unpacked"]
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
old_g_archive_setup = os.path.join(REL, "dist_1.0.0-g_archive", "dist",
                                   "Eureka-Agent-1.0.0-g-x64-setup.exe")
old_g_sha = sha256(old_g_archive_setup) if os.path.isfile(old_g_archive_setup) else None
old_f_sha = sha256(OLD_F_ARCHIVE_SETUP) if os.path.isfile(OLD_F_ARCHIVE_SETUP) else None
res["residue_check"] = {
    "expected_top": EXPECTED_TOP,
    "top_matches_expected": res["dist"]["top"] == EXPECTED_TOP,
    "unexpected_top": [n for n in res["dist"]["top"] if n not in EXPECTED_TOP],
    "missing_expected_top": [n for n in EXPECTED_TOP if n not in res["dist"]["top"]],
    "nsis_7z_present": any(e["rel"].lower().endswith((".7z", ".nsis.7z")) for e in entries),
    "uninstaller_present": any("__uninstaller" in e["rel"].lower() for e in entries),
    "old_version_entries_any": [e["rel"] for e in entries if re.search(r"1\.0\.0-[a-g](?![0-9A-Za-z])", e["rel"])],
    "old_g_setup_in_dist": any("1.0.0-g" in e["rel"] for e in entries),
    "old_f_setup_in_dist": any("1.0.0-f" in e["rel"] for e in entries),
    "old_g_archive_exists": os.path.isdir(os.path.join(REL, "dist_1.0.0-g_archive")),
    "old_g_archive_setup_sha256": old_g_sha,
    "old_g_archive_setup_sha_matches_e23e": old_g_sha == OLD_G_SETUP_SHA,
    "attempt1_failed_archive_exists": os.path.isdir(os.path.join(REL, "dist_failed_attempt1_7za_memory")),
    "old_f_archive_exists": os.path.isdir(os.path.join(REPO, "test_reports", "release_1_0_0_g", "dist_1.0.0-f_archive")),
    "old_f_archive_setup_sha256": old_f_sha,
    "old_f_archive_setup_sha_matches_7295": old_f_sha == OLD_F_SHA,
}

# ---- setup exe ----
setup_path = os.path.join(dist, SETUP_NAME)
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
    fd = str(vinfo.get("FileDescription") or "")
    pn = str(vinfo.get("ProductName") or "")
    g_archive_setup = os.path.join(REL, "dist_1.0.0-g_archive", "dist", "Eureka-Agent-1.0.0-g-x64-setup.exe")
    g_vinfo = pe_version_info(g_archive_setup) if os.path.isfile(g_archive_setup) else {}
    pkg_desc = json.load(open(os.path.join(CH, "package.json"), encoding="utf-8")).get("description")
    res["setup_exe"]["versioninfo_checks"] = {
        "file_version_is_1_0_0_h": fv == VERSION,
        "product_version_is_1_0_0_h": pv == VERSION,
        "product_name_is_eureka_agent": pn == "Eureka Agent",
        "file_description_is_eureka_agent": fd == "Eureka Agent",
        "file_description_matches_package_description": fd == str(pkg_desc or ""),
        "file_description_same_as_1_0_0_g_baseline": fd == str(g_vinfo.get("FileDescription") or ""),
        "company_name_is_eureka_agent": str(vinfo.get("CompanyName") or "") == "Eureka Agent",
        "file_version": fv,
        "product_version": pv,
        "product_name": pn,
        "file_description": fd,
        "expected_file_description_literal": "Eureka Agent",
        "package_json_description": pkg_desc,
        "g_archive_file_description": g_vinfo.get("FileDescription"),
        "company_name": vinfo.get("CompanyName"),
    }
    with open(setup_path, "rb") as fh:
        c_ascii = b"requireAdministrator"
        c_utf8 = b'level="requireAdministrator"'
        c_utf16 = "requireAdministrator".encode("utf-16-le")
        carry = b""
        hit_ascii = hit_utf8 = hit_utf16 = False
        while True:
            chunk = fh.read(8 * 1024 * 1024)
            if not chunk:
                break
            buf = carry + chunk
            if c_ascii in buf:
                hit_ascii = True
            if c_utf8 in buf:
                hit_utf8 = True
            if c_utf16 in buf:
                hit_utf16 = True
            carry = buf[-max(len(c_ascii), len(c_utf8), len(c_utf16)):]
    res["setup_exe"]["raw_scan"] = {
        "ascii_requireAdministrator": hit_ascii,
        "utf8_level_requireAdministrator": hit_utf8,
        "utf16le_requireAdministrator": hit_utf16,
    }
    res["setup_exe"]["manifest_level_requireAdministrator_hit"] = bool(hit_utf8 or hit_ascii)

pkg = json.load(open(os.path.join(CH, "package.json"), encoding="utf-8"))
res["package_json_version"] = {"version": pkg.get("version"), "is_1_0_0_h": pkg.get("version") == VERSION}

bd = os.path.join(dist, "builder-debug.yml")
res["builder_debug_yml"] = info(bd)
if os.path.exists(bd):
    txt = open(bd, encoding="utf-8", errors="replace").read()
    res["builder_debug_yml"]["is_patterns_only"] = "firstOrDefaultFilePatterns" in txt

# ---- out / win-unpacked counts ----
out_dir = os.path.join(CH, "out")
out_snap = snapshot_tree(out_dir) if os.path.isdir(out_dir) else {}
res["out_dir"] = {
    "exists": os.path.isdir(out_dir),
    "files": len(out_snap),
    "bytes": sum(v[0] for v in out_snap.values()),
}
wu = os.path.join(dist, "win-unpacked")
wu_snap = snapshot_tree(wu) if os.path.isdir(wu) else {}
res["win_unpacked"] = {
    "exists": os.path.isdir(wu),
    "files": len(wu_snap),
    "bytes": sum(v[0] for v in wu_snap.values()),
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
    "has_drive_abs": any(
        l.strip()[:1].isalpha() and l.strip()[1:2] == ":"
        for l in pth_txt.splitlines() if l.strip()
    ),
}

# ---- out/main/index.js ----
app_asar = os.path.join(wr, "app.asar")
ALL_NEEDLES = MAIN_NEEDLES + [n for n in RENDERER_NEEDLES if n not in MAIN_NEEDLES]
res["app_asar"] = info(app_asar)
out_idx = os.path.join(CH, "out", "main", "index.js")
out_idx_raw = open(out_idx, "rb").read()
out_idx_sha = hashlib.sha256(out_idx_raw).hexdigest()
res["out_main_index"] = info(out_idx)
res["out_main_index"]["raw_scan"] = scan_bytes(out_idx, MAIN_NEEDLES)
res["out_main_index"]["required_hits"] = {k: res["out_main_index"]["raw_scan"].get(k, False) for k in MAIN_REQUIRED}
res["out_main_index"]["identifier_hits"] = {k: res["out_main_index"]["raw_scan"].get(k, False) for k in MAIN_IDENTIFIERS}

# aux legacy literal analysis in out/main/index.js
aux_lit = list(re.finditer(rb"[\"']aux[\"']", out_idx_raw))
aux_lit_ctx = []
for m in aux_lit:
    s = max(0, m.start() - 120)
    e = min(len(out_idx_raw), m.end() + 120)
    aux_lit_ctx.append({"offset": m.start(), "context": out_idx_raw[s:e].decode("utf-8", errors="replace").replace("\n", " ")[:300]})
aux_resolve_bad = list(re.finditer(rb"resolveEurekaDataSubdir\([^\n]{0,120}\[[^\]]{0,30}[\"']aux[\"']", out_idx_raw))
res["out_main_index"]["aux_legacy_scan"] = {
    "single_quoted_or_double_quoted_aux_literal_count": len(aux_lit),
    "literal_contexts": aux_lit_ctx,
    "eureka_slash_aux_count": out_idx_raw.count(b"eureka/aux"),
    "resolveEurekaDataSubdir_with_aux_list_count": len(aux_resolve_bad),
    "packaged_aux_cwd_subdir_present": b'PACKAGED_AUX_CWD_SUBDIR = "auxiliary"' in out_idx_raw,
    "packaged_aux_cwd_uses_auxiliary": b"resolveEurekaDataSubdir(e$7, [PACKAGED_AUX_CWD_SUBDIR]" in out_idx_raw,
    "note": "remaining ['aux']/\"aux\" literals are shutdown step label and blackbox target-diagnostics legacy dir inspection (not packaged spawn cwd); packaged cwd = PACKAGED_AUX_CWD_SUBDIR='auxiliary'",
}

# ---- out/renderer disk ----
renderer_disk = {}
rend_dir = os.path.join(CH, "out", "renderer")
if os.path.isdir(rend_dir):
    for n in RENDERER_NEEDLES:
        renderer_disk[n] = []
        nb = n.encode("utf-8")
        for dp, dn, fn in os.walk(rend_dir):
            for f in fn:
                fp = os.path.join(dp, f)
                try:
                    if os.path.getsize(fp) > 80 * 1024 * 1024:
                        continue
                    if nb in open(fp, "rb").read():
                        renderer_disk[n].append(os.path.relpath(fp, CH))
                except OSError:
                    pass
res["out_renderer_disk_hits"] = renderer_disk

# ---- app.asar ----
if os.path.exists(app_asar):
    res["app_asar"]["raw_scan"] = scan_bytes(app_asar, ALL_NEEDLES)
    res["app_asar"]["scan_note"] = "raw byte scan (UTF-8 for Chinese); no extraction/modification/write"
    pj = extract_asar_json_entry(app_asar, "package.json")
    if "json" in pj:
        res["app_asar"]["package_json"] = {
            "name": pj["json"].get("name"),
            "version": pj["json"].get("version"),
            "version_is_1_0_0_h": pj["json"].get("version") == VERSION,
        }
    else:
        res["app_asar"]["package_json"] = pj
    try:
        af, abase, aentries, top_keys = asar_entries(app_asar)
        main_hits = {}
        rend_hits = {}
        a_pkg = None
        main_idx_info = None
        main_idx_bytes_equal = None
        prefix_counts = {}
        for name, e in aentries:
            top = name.split("/")[0]
            prefix_counts[top] = prefix_counts.get(top, 0) + 1
            if name == "package.json":
                af.seek(abase + int(e.get("offset", 0)))
                a_pkg = json.loads(af.read(e["size"]).decode("utf-8"))
            if e.get("unpacked"):
                continue
            is_main = name.startswith("out/main/")
            is_rend = name.startswith("out/renderer/") and name.endswith((".js", ".json", ".html"))
            if not (is_main or is_rend):
                continue
            if int(e.get("size", 0)) > 80 * 1024 * 1024:
                continue
            af.seek(abase + int(e.get("offset", 0)))
            data = af.read(e["size"])
            if name == "out/main/index.js":
                h = hashlib.sha256()
                h.update(data)
                main_idx_info = {"entry": name, "size": len(data), "sha256": h.hexdigest()}
                main_idx_bytes_equal = data == out_idx_raw
            if is_main:
                for n in MAIN_NEEDLES:
                    if n.encode("utf-8") in data:
                        main_hits.setdefault(n, []).append(name)
            if is_rend:
                for n in RENDERER_NEEDLES:
                    if n.encode("utf-8") in data:
                        rend_hits.setdefault(n, []).append(name)
        af.close()
        res["app_asar"]["entries_total"] = len(aentries)
        res["app_asar"]["top_keys"] = top_keys
        res["app_asar"]["prefix_counts"] = prefix_counts
        res["app_asar"]["entry_package_version"] = (a_pkg or {}).get("version")
        res["app_asar"]["entry_main_index"] = main_idx_info
        res["app_asar"]["entry_main_index_equals_disk"] = {
            "size_equal": bool(main_idx_info and main_idx_info["size"] == res["out_main_index"].get("size")),
            "sha256_equal": bool(main_idx_info and main_idx_info["sha256"] == out_idx_sha),
            "bytes_equal": main_idx_bytes_equal is True,
            "disk_size": res["out_main_index"].get("size"),
            "disk_sha256": out_idx_sha,
        }
        res["app_asar"]["entry_main_hits"] = {k: v[:10] for k, v in main_hits.items()}
        res["app_asar"]["entry_main_hit_needles"] = sorted(main_hits.keys())
        res["app_asar"]["entry_main_required_all_hit"] = all(n in main_hits for n in MAIN_REQUIRED)
        res["app_asar"]["entry_main_identifiers_hit"] = {n: (n in main_hits) for n in MAIN_IDENTIFIERS}
        res["app_asar"]["entry_renderer_hits"] = {k: v[:10] for k, v in rend_hits.items()}
        res["app_asar"]["entry_renderer_hit_needles"] = sorted(rend_hits.keys())
        res["app_asar"]["entry_renderer_required_all_hit"] = all(n in rend_hits for n in RENDERER_REQUIRED)
        res["app_asar"]["key_files_reasonable"] = {
            "node_modules_entries": prefix_counts.get("node_modules", 0),
            "out_entries": prefix_counts.get("out", 0),
            "out_main_entries": sum(1 for n, _ in aentries if n.startswith("out/main/")),
            "out_renderer_entries": sum(1 for n, _ in aentries if n.startswith("out/renderer/")),
            "resources_entries": prefix_counts.get("resources", 0),
            "dist_entries": prefix_counts.get("dist", 0),
            "package_json_present": "package.json" in top_keys,
        }
    except Exception as exc:  # noqa: BLE001
        res["app_asar"]["entries_error"] = f"{type(exc).__name__}: {exc}"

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
    man_raw = open(man_win, encoding="utf-8", errors="replace").read()
    res["win_manifest"].update({
        "keys": list(mj.keys()),
        "schemaVersion": mj.get("schemaVersion"),
        "generatedAt": mj.get("generatedAt"),
        "platform": mj.get("platform"),
        "component_keys": list(comps.keys()),
        "component_versions": {k: (comps.get(k) or {}).get("version") for k in comps},
        "components_1_0_0_h": sorted([k for k in comps if (comps.get(k) or {}).get("version") == VERSION]),
        "components_old_version": sorted([k for k in comps if (comps.get(k) or {}).get("version") not in (VERSION, None) and str((comps.get(k) or {}).get("version")).startswith("1.0.0-")]),
        "old_version_hits_in_manifest_text": re.findall(r"1\.0\.0-[a-g](?![0-9A-Za-z])", man_raw),
        "package_version": VERSION,
        "manifest_versions_match_package": sorted([k for k in comps if str((comps.get(k) or {}).get("version", "")).startswith("1.0.0-")]) == sorted([k for k in comps if (comps.get(k) or {}).get("version") == VERSION]) and all((comps.get(k) or {}).get("version") == VERSION for k in ["bridge_guardian", "templates", "modules", "public"] if k in comps),
        "bridge_guardian_component": bgc,
        "bridge_guardian_component_sha_matches_file": bool(
            bgc and (bgc.get("sha256") or "").lower() == (bg_win.get("sha256") or "").lower()
            and bgc.get("size") == bg_win.get("size")),
        "bridge_guardian_sha_is_8bec36e0_a399": bool(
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

# ---- seed / unchanged assets ----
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
    "sha_is_dee9a630_40155": all(
        (p.get("sha256") or "") == "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155" for p in pcs
    ),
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

# ---- pollution: whole dist scan for pycache/pyc/pyo + test_context ----
poll = {"pycache_dirs": 0, "pyc_files": 0, "pyo_files": 0, "test_context": 0}
if os.path.exists(dist):
    for dp, dn, fn in os.walk(dist):
        if os.path.basename(dp) == "__pycache__":
            poll["pycache_dirs"] += 1
        for f in fn:
            if f.endswith(".pyc"):
                poll["pyc_files"] += 1
            if f.endswith(".pyo"):
                poll["pyo_files"] += 1
            if f.startswith("test_context_"):
                poll["test_context"] += 1
hits = []
for root in [wr, os.path.join(CH, "resources")]:
    if os.path.exists(root):
        for dp, dn, fn in os.walk(root):
            for f in fn:
                if f.startswith("test_context_") and f.endswith(".py"):
                    hits.append(os.path.join(dp, f))
res["test_context_py_hits"] = sorted(set(hits))
res["win_runtime_forbidden_counts"] = poll

# ---- explicit no-live-launch declaration ----
res["static_only"] = {
    "launched_packaged_app": False,
    "ran_installer": False,
    "ran_live_python_probes": False,
    "read_real_secrets": False,
    "touched_real_eurekacache": False,
    "note": "本叶仅做静态/文本 checks；未启动真实打包 app、未运行安装器、未执行 live probe；安装/首启/多开实机闭合不在本叶结论内",
}

# ---- checks summary ----
setup_checks = res.get("setup_exe", {}).get("versioninfo_checks", {})
ma = res.get("app_asar", {})
wm = res.get("win_manifest", {})
mv = res.get("manifest_vs_staged", {})
auxs = res.get("out_main_index", {}).get("aux_legacy_scan", {})
checks = {
    "archive_ok": bool((res.get("archive_before") or {}).get("ok")),
    "retry_was_only_7za_memory_exit8": (
        res["pack_log_scan_attempt1"]["sevenza_alloc_memory"] is True
        and res["pack_log_scan_attempt1"]["sevenza_exit8"] is True
        and bool(res.get("attempt1_failed_archive", {}).get("dist_recreated_empty"))
    ),
    "attempt2_rc_zero": res["pack_meta"]["attempts"][1]["rc"] == 0 and res["pack_meta"]["attempts"][1]["timed_out"] is False,
    "dist_top_matches_expected": res["residue_check"]["top_matches_expected"],
    "no_7z": not res["residue_check"]["nsis_7z_present"],
    "no_uninstaller": not res["residue_check"]["uninstaller_present"],
    "no_old_version_entries": len(res["residue_check"]["old_version_entries_any"]) == 0,
    "old_g_archive_intact": res["residue_check"]["old_g_archive_setup_sha_matches_e23e"],
    "old_f_archive_intact": res["residue_check"]["old_f_archive_setup_sha_matches_7295"],
    "setup_is_mz": res.get("setup_exe", {}).get("is_mz") is True,
    "setup_file_version_1_0_0_h": setup_checks.get("file_version_is_1_0_0_h") is True,
    "setup_product_version_1_0_0_h": setup_checks.get("product_version_is_1_0_0_h") is True,
    "setup_product_name_eureka_agent": setup_checks.get("product_name_is_eureka_agent") is True,
    "setup_file_description_eureka_agent_literal": setup_checks.get("file_description_is_eureka_agent") is True,
    "setup_file_description_matches_package_description": setup_checks.get("file_description_matches_package_description") is True,
    "setup_file_description_same_as_1_0_0_g_baseline": setup_checks.get("file_description_same_as_1_0_0_g_baseline") is True,
    "setup_requireAdministrator_hit": res.get("setup_exe", {}).get("manifest_level_requireAdministrator_hit") is True,
    "package_json_1_0_0_h": res["package_json_version"]["is_1_0_0_h"],
    "log2_warning_6000_zero": res["pack_log_scan_attempt2"]["warning_6000_count"] == 0,
    "log2_warning_6001_zero": res["pack_log_scan_attempt2"]["warning_6001_count"] == 0,
    "log2_error_colon_zero": res["pack_log_scan_attempt2"]["error_colon_count"] == 0,
    "log2_error_word_zero": res["pack_log_scan_attempt2"]["error_word_count"] == 0,
    "log2_exit_code_1_zero": res["pack_log_scan_attempt2"]["exit_code_1_count"] == 0,
    "out_main_required_hits_all": all((res.get("out_main_index", {}).get("raw_scan") or {}).get(k) for k in MAIN_REQUIRED),
    "out_main_identifiers_hit": all(
        (res.get("out_main_index", {}).get("raw_scan") or {}).get(k) for k in MAIN_IDENTIFIERS
    ),
    "out_main_aux_legacy_not_packaged_cwd": (
        auxs.get("eureka_slash_aux_count") == 0
        and auxs.get("resolveEurekaDataSubdir_with_aux_list_count") == 0
        and auxs.get("packaged_aux_cwd_subdir_present") is True
        and auxs.get("packaged_aux_cwd_uses_auxiliary") is True
    ),
    "asar_package_version_1_0_0_h": ma.get("package_json", {}).get("version_is_1_0_0_h") is True,
    "asar_entry_main_index_equals_disk": all((ma.get("entry_main_index_equals_disk") or {}).get(k) for k in ["size_equal", "sha256_equal", "bytes_equal"]),
    "asar_entry_main_required_all_hit": ma.get("entry_main_required_all_hit") is True,
    "asar_entry_main_identifiers_hit": ma.get("entry_main_identifiers_hit") is not None and all(ma.get("entry_main_identifiers_hit").values()),
    "asar_entry_renderer_required_all_hit": ma.get("entry_renderer_required_all_hit") is True,
    "asar_key_files_reasonable": (
        (ma.get("key_files_reasonable") or {}).get("package_json_present") is True
        and (ma.get("key_files_reasonable") or {}).get("node_modules_entries", 0) > 1000
        and (ma.get("key_files_reasonable") or {}).get("out_main_entries", 0) >= 1
        and (ma.get("key_files_reasonable") or {}).get("out_renderer_entries", 0) > 50
    ),
    "out_renderer_disk_required_all_hit": all(len(renderer_disk.get(k, [])) > 0 for k in RENDERER_REQUIRED),
    "manifest_components_1_0_0_h_four": wm.get("components_1_0_0_h") == ["bridge_guardian", "modules", "public", "templates"],
    "manifest_no_old_version_text": len(wm.get("old_version_hits_in_manifest_text") or []) == 0,
    "manifest_bridge_guardian_sha_ok": wm.get("bridge_guardian_sha_is_8bec36e0_a399") is True,
    "manifest_bridge_guardian_sha_matches_file": wm.get("bridge_guardian_component_sha_matches_file") is True,
    "manifest_win_vs_staged_equal": all(mv.get(k, False) for k in ["sha_equal", "size_equal", "components_equal", "schemaVersion_equal", "generatedAt_equal", "modulesMirror_equal"]),
    "pth_rel_modules": res["win_pth"]["has_rel_modules"] is True,
    "pth_no_drive_abs": res["win_pth"]["has_drive_abs"] is False,
    "seed_single_sha_ok": res["provider_seed_check"]["only_one"] and res["provider_seed_check"]["sha_is_dee9a630_40155"],
    "seed_context_1000000": res["provider_seed_check"]["context_is_1000000"],
    "tui_sha_ok": tui["sha_ok"],
    "keep_txt_exists_tmp_dir": res["keep_txt"].get("status") == "EXISTS" and res["keep_txt"].get("tmp_is_dir") is True,
    "openapi_unchanged": res["openapi_spec"]["unchanged"] is True,
    "session_three_files_equal": all(v["all_equal"] for v in sess.values()),
    "forbidden_zero": all(v == 0 for v in poll.values()) and len(res["test_context_py_hits"]) == 0,
}
res["checks"] = checks
res["all_checks_pass"] = all(checks.values())
res["failed_checks"] = sorted(k for k, v in checks.items() if not v)
res["expectation_discrepancies"] = [
    {
        "item": "FileDescription Eureka Agent",
        "expected": "Eureka Agent",
        "actual": setup_checks.get("file_description"),
        "status": "non-blocking factual discrepancy (pre-existing baseline)",
        "explanation": "electron-builder fills PE FileDescription from package.json description ('A powerful AI assistant for producer.'); ProductName and CompanyName are 'Eureka Agent'. 1.0.0-g archive setup has identical FileDescription; not caused by 1.0.0-h changes; source/config not modified per leaf boundary.",
    }
] if setup_checks.get("file_description_is_eureka_agent") is not True else []

with open(os.path.join(BUILD, "postpack_evidence.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

# ---- readable evidence ----
L = []
L.append(f"1.0.0-h postpack evidence @ {res['timestamp']}")
L.append("MODE static/text checks only; no packaged app launched; no installer run; no live probes")
L.append("--- PACK META ---")
L.append(json.dumps(pack_meta, ensure_ascii=False))
L.append("--- ATTEMPT1 LOG SCAN ---")
L.append(json.dumps(scan1, ensure_ascii=False))
L.append("--- ATTEMPT2 LOG SCAN ---")
L.append(json.dumps(scan2, ensure_ascii=False))
L.append("--- ARCHIVE BEFORE ---")
L.append(json.dumps(res.get("archive_before"), ensure_ascii=False))
L.append("--- ATTEMPT1 FAILED ARCHIVE ---")
L.append(json.dumps(res.get("attempt1_failed_archive"), ensure_ascii=False))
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
L.append("out_dir=" + json.dumps(res["out_dir"], ensure_ascii=False))
L.append("--- WIN UNPACKED / PTH ---")
L.append("win_unpacked=" + json.dumps(res["win_unpacked"], ensure_ascii=False))
L.append("win_pth=" + json.dumps(res["win_pth"], ensure_ascii=False))
L.append("--- SELF ITERATION / AUX / BLACKBOX MAIN/RENDERER ---")
L.append("out_main_index=" + json.dumps(res["out_main_index"], ensure_ascii=False))
L.append("out_renderer_disk_hits=" + json.dumps(res.get("out_renderer_disk_hits"), ensure_ascii=False))
L.append("app_asar=" + json.dumps(ma, ensure_ascii=False))
L.append("--- MANIFEST ---")
L.append("win_manifest=" + json.dumps(res["win_manifest"], ensure_ascii=False))
L.append("staged_manifest=" + json.dumps(res["staged_manifest"], ensure_ascii=False))
L.append("manifest_vs_staged=" + json.dumps(mv, ensure_ascii=False))
L.append("--- ASSETS ---")
L.append("provider_contracts=" + json.dumps(res["win_provider_contracts"], ensure_ascii=False))
L.append("provider_seed_check=" + json.dumps(res["provider_seed_check"], ensure_ascii=False))
L.append("tui=" + json.dumps(res["win_tui_exe"], ensure_ascii=False))
L.append("keep_txt=" + json.dumps(res["keep_txt"], ensure_ascii=False))
L.append("session_three=" + json.dumps(res["session_three_files"], ensure_ascii=False))
L.append("openapi=" + json.dumps(res["openapi_spec"], ensure_ascii=False))
L.append("forbidden=" + json.dumps(res["win_runtime_forbidden_counts"], ensure_ascii=False) + " test_context_hits=" + json.dumps(res["test_context_py_hits"], ensure_ascii=False))
L.append("--- EXPECTATION DISCREPANCIES ---")
L.append(json.dumps(res["expectation_discrepancies"], ensure_ascii=False))
L.append("--- CHECKS ---")
L.append(json.dumps(checks, ensure_ascii=False, indent=2))
L.append("all_checks_pass=" + str(res["all_checks_pass"]) + " failed_checks=" + json.dumps(res["failed_checks"], ensure_ascii=False))
with open(os.path.join(BUILD, "postpack_evidence.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L[-80:]))
print("WROTE postpack_evidence.json / postpack_evidence.txt")
