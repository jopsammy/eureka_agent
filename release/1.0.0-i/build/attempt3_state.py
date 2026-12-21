# -*- coding: utf-8 -*-
"""Write attempt3_state.json (read-only facts after attempt3 7za-memory failure)."""
import datetime
import hashlib
import json
import os
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "cherry-studio-v1.9")
REL = os.path.join(REPO, "test_reports", "release_1_0_0_i")
BUILD = os.path.join(REL, "build")


def sha256(p):
    if not os.path.isfile(p):
        return None
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def info(p):
    if not os.path.isfile(p):
        return {"path": p, "status": "MISSING"}
    st = os.stat(p)
    return {
        "path": p,
        "status": "EXISTS",
        "size": st.st_size,
        "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "sha256": sha256(p),
    }


def scan_log(p):
    raw = open(p, "rb").read()
    t = raw.decode("utf-8", errors="replace")
    ll = t.splitlines()
    return {
        "bytes": len(raw),
        "lines": len(ll),
        "warning_6000_count": sum(1 for l in ll if "warning 6000" in l),
        "warning_6001_count": sum(1 for l in ll if "warning 6001" in l),
        "error_colon_count": sum(1 for l in ll if "Error:" in l),
        "error_word_count": sum(1 for l in ll if "Error" in l),
        "exit_code_1_count": sum(1 for l in ll if "Exit code: 1" in l),
        "exit_code_8_count": sum(1 for l in ll if "Exit code: 8" in l),
        "alloc_memory_count": t.count("Can't allocate required memory"),
        "sevenza_failed_8": "7za.exe process failed 8" in t,
    }


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "version": "1.0.0-i"}
res["attempt3_meta"] = json.load(open(os.path.join(BUILD, "pack_attempt3_meta.json"), encoding="utf-8"))
res["attempt3_log_scan"] = scan_log(os.path.join(BUILD, "pack_attempt3.log"))
res["attempt3_failed_archive"] = json.load(open(os.path.join(BUILD, "attempt3_failed_archive.json"), encoding="utf-8"))
res["preflight_attempt3"] = json.load(open(os.path.join(BUILD, "preflight_attempt3_meta.json"), encoding="utf-8"))
res["preflight_attempt3_tail"] = open(os.path.join(BUILD, "preflight_attempt3.txt"), "rb").read().decode("utf-8", errors="replace").splitlines()[-1][-80:]
res["dist_listing"] = sorted(os.listdir(os.path.join(CH, "dist"))) if os.path.isdir(os.path.join(CH, "dist")) else None
res["final_setup_exists"] = os.path.isfile(os.path.join(CH, "dist", "Eureka-Agent-1.0.0-i-x64-setup.exe"))
res["out_main_index"] = info(os.path.join(CH, "out", "main", "index.js"))
res["out_renderer_top"] = sorted(os.listdir(os.path.join(CH, "out", "renderer"))) if os.path.isdir(os.path.join(CH, "out", "renderer")) else None
res["openapi_spec_after"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_unchanged"] = res["openapi_spec_after"].get("sha256") == "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"
man = os.path.join(CH, "resources", "runtime", "manifest.json")
res["runtime_manifest_current"] = info(man)
m = json.load(open(man, encoding="utf-8"))
res["runtime_manifest_generatedAt"] = m.get("generatedAt")
res["runtime_manifest_components_1_0_0"] = {
    k: v.get("version") for k, v in m["components"].items() if str(v.get("version", "")).startswith("1.0.0")
}
bt_src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
bt_staged = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
res["builtin_tools_source"] = info(bt_src)
res["builtin_tools_staged"] = info(bt_staged)
res["builtin_tools_equal"] = res["builtin_tools_source"].get("sha256") == res["builtin_tools_staged"].get("sha256") and res["builtin_tools_source"].get("sha256") is not None
res["builtin_tools_has_free_default"] = b"DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER" in open(bt_src, "rb").read()
wu = os.path.join(REL, "dist_failed_attempt3_7za_memory", "dist", "win-unpacked")
res["attempt3_win_unpacked"] = {
    "exe": info(os.path.join(wu, "Eureka Agent.exe")),
    "app_asar": info(os.path.join(wu, "resources", "app.asar")),
    "runtime_manifest": info(os.path.join(wu, "resources", "runtime", "manifest.json")),
    "builtin_tools_staged": info(os.path.join(wu, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")),
}
ap = os.path.join(wu, "resources", "app.asar")
if os.path.isfile(ap):
    f = open(ap, "rb")
    a, bsz = struct.unpack("<II", f.read(8))
    hdr = f.read(bsz)
    plen, slen = struct.unpack("<II", hdr[:8])
    d = json.loads(hdr[8:8 + slen])
    e = d["files"].get("package.json")
    f.seek(8 + bsz + int(e["offset"]))
    pj = json.loads(f.read(e["size"]))
    res["attempt3_win_unpacked"]["asar_package_json"] = {"name": pj.get("name"), "version": pj.get("version")}
    f.close()
mp = os.path.join(wu, "resources", "runtime", "manifest.json")
if os.path.isfile(mp):
    mw = json.load(open(mp, encoding="utf-8"))
    res["attempt3_win_unpacked"]["manifest_generatedAt"] = mw.get("generatedAt")
    res["attempt3_win_unpacked"]["manifest_components_1_0_0"] = {
        k: v.get("version") for k, v in mw["components"].items() if str(v.get("version", "")).startswith("1.0.0")
    }
res["archive_h_intact"] = sha256(os.path.join(REL, "dist_1.0.0-h_archive", "dist", "Eureka-Agent-1.0.0-h-x64-setup.exe")) == "d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2"
with open(os.path.join(BUILD, "attempt3_state.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps({
    "attempt3_log_scan": res["attempt3_log_scan"],
    "dist_listing": res["dist_listing"],
    "final_setup_exists": res["final_setup_exists"],
    "out_main_index": res["out_main_index"],
    "out_renderer_top": res["out_renderer_top"],
    "openapi_unchanged": res["openapi_unchanged"],
    "runtime_manifest_generatedAt": res["runtime_manifest_generatedAt"],
    "builtin_tools_equal": res["builtin_tools_equal"],
    "builtin_tools_has_free_default": res["builtin_tools_has_free_default"],
    "archive_h_intact": res["archive_h_intact"],
}, ensure_ascii=False, indent=2))
