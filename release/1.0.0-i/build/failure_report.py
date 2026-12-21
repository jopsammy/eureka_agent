# -*- coding: utf-8 -*-
"""Generate failure_state.json for 1.0.0-i pack blocked state (read-only)."""
import datetime
import hashlib
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "cherry-studio-v1.9")
REL = os.path.join(REPO, "test_reports", "release_1_0_0_i")
BUILD = os.path.join(REL, "build")
VERSION = "1.0.0-i"


def sha256(path):
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def info(path):
    if not os.path.isfile(path):
        return {"path": path, "status": "MISSING"}
    st = os.stat(path)
    return {
        "path": path,
        "status": "EXISTS",
        "size": st.st_size,
        "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "sha256": sha256(path),
    }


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
        "exit_code_8_count": sum(1 for l in ll if "Exit code: 8" in l),
        "sevenza_alloc_memory": "Can't allocate required memory" in text,
        "sevenza_exit8": ("exit code 8" in text.lower()) or ("exit code: 8" in text.lower()),
        "elifeline": [l.strip()[:200] for l in ll if "ELIFECYCLE" in l],
        "error_hits": [l[:240] for l in ll if any(k in l for k in ["Error:", "Error", "ERR_ELECTRON", "ELIFECYCLE", "Exit code: 1", "failedTask"])][:20],
    }


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "version": VERSION, "status": "BLOCKED"}
res["archive"] = json.load(open(os.path.join(BUILD, "archive_before.json"), encoding="utf-8"))
res["preflight_before"] = json.load(open(os.path.join(BUILD, "preflight_before_meta.json"), encoding="utf-8"))
res["preflight_retry"] = json.load(open(os.path.join(BUILD, "preflight_retry_meta.json"), encoding="utf-8"))
res["tests"] = {
    "about_vitest": json.load(open(os.path.join(BUILD, "vitest_about_meta.json"), encoding="utf-8")),
    "search_vitest": json.load(open(os.path.join(BUILD, "vitest_search_meta.json"), encoding="utf-8")),
    "search_pytest": json.load(open(os.path.join(BUILD, "pytest_search_meta.json"), encoding="utf-8")),
}
res["attempt1_meta"] = json.load(open(os.path.join(BUILD, "pack_attempt1_meta.json"), encoding="utf-8"))
res["attempt1_log_scan"] = scan_log(os.path.join(BUILD, "pack_attempt1.log"))
res["attempt1_failed_archive"] = json.load(open(os.path.join(BUILD, "attempt1_failed_archive.json"), encoding="utf-8"))
res["attempt2_meta"] = json.load(open(os.path.join(BUILD, "pack_attempt2_meta.json"), encoding="utf-8"))
res["attempt2_log_scan"] = scan_log(os.path.join(BUILD, "pack_attempt2.log"))
res["attempt2_failure"] = {
    "rc": res["attempt2_meta"].get("rc"),
    "rc_hex": hex(res["attempt2_meta"].get("rc") or 0),
    "elapsed_s": res["attempt2_meta"].get("elapsed_s"),
    "timed_out": res["attempt2_meta"].get("timed_out"),
    "stage": "electron-vite build (renderer environment)",
    "classification": "NOT the allowed 7za exit-8 Can't allocate required memory error; per contract no further retry",
    "last_log_line": open(os.path.join(BUILD, "pack_attempt2.log"), "rb").read().decode("utf-8", errors="replace").splitlines()[-1][:200],
}
res["openapi_spec_after"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_unchanged_vs_before"] = (
    res["openapi_spec_after"].get("sha256") == "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"
)
res["out_main_index"] = info(os.path.join(CH, "out", "main", "index.js"))
res["out_renderer_entries"] = (
    len(os.listdir(os.path.join(CH, "out", "renderer"))) if os.path.isdir(os.path.join(CH, "out", "renderer")) else None
)
res["dist_exists"] = os.path.isdir(os.path.join(CH, "dist"))
res["dist_listing"] = sorted(os.listdir(os.path.join(CH, "dist"))) if os.path.isdir(os.path.join(CH, "dist")) else None
res["final_setup_exists"] = os.path.isfile(os.path.join(CH, "dist", "Eureka-Agent-1.0.0-i-x64-setup.exe"))
man = os.path.join(CH, "resources", "runtime", "manifest.json")
res["runtime_manifest_current"] = info(man)
if os.path.isfile(man):
    m = json.load(open(man, encoding="utf-8"))
    res["runtime_manifest_generatedAt"] = m.get("generatedAt")
    res["runtime_manifest_components_1_0_0"] = {
        k: v.get("version") for k, v in (m.get("components") or {}).items()
        if str(v.get("version", "")).startswith("1.0.0")
    }
bt_src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
bt_staged = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
res["builtin_tools_source"] = info(bt_src)
res["builtin_tools_staged"] = info(bt_staged)
res["builtin_tools_equal"] = res["builtin_tools_source"].get("sha256") == res["builtin_tools_staged"].get("sha256") and res["builtin_tools_source"].get("sha256") is not None
res["builtin_tools_has_free_default"] = (
    b"DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER" in open(bt_src, "rb").read() if os.path.isfile(bt_src) else False
)
wu = os.path.join(REL, "dist_failed_attempt1_7za_memory", "dist", "win-unpacked")
res["attempt1_win_unpacked"] = {
    "exists": os.path.isdir(wu),
    "exe": info(os.path.join(wu, "Eureka Agent.exe")),
    "app_asar": info(os.path.join(wu, "resources", "app.asar")),
    "runtime_manifest": info(os.path.join(wu, "resources", "runtime", "manifest.json")),
    "builtin_tools_staged": info(os.path.join(wu, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")),
}
with open(os.path.join(BUILD, "failure_state.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps({
    "status": res["status"],
    "attempt2": res["attempt2_failure"],
    "openapi_unchanged": res["openapi_unchanged_vs_before"],
    "dist_listing": res["dist_listing"],
    "out_renderer_entries": res["out_renderer_entries"],
    "runtime_manifest_components_1_0_0": res.get("runtime_manifest_components_1_0_0"),
    "builtin_tools_equal": res["builtin_tools_equal"],
    "builtin_tools_has_free_default": res["builtin_tools_has_free_default"],
}, ensure_ascii=False, indent=2))
