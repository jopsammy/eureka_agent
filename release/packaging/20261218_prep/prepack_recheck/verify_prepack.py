import hashlib
import json
import os
import pathlib
import re
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
RT = CHERRY / "resources" / "runtime"
TUI_DIR = CHERRY / "resources" / "eureka-tui"
SRC_MOD = ROOT / "modules" / "模块i_EurekaProkaryon" / "session"
DST_MOD = RT / "modules" / "模块i_EurekaProkaryon" / "session"
SRC_TUI = ROOT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"
EVID = ROOT / "test_reports" / "packaging_prep_20261218" / "prepack_recheck"
EXPECTED_TUI_SHA = "571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB"
EXPECTED_TUI_SIZE = 2949632
WHITELIST = [
    "modules/模块3_控制面闸门/data/capability_semantics.projection.json",
    "modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json",
]


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def fi(p, with_hash=True):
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


result = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}
checks = {}


def add(name, ok, detail=None):
    checks[name] = {"ok": bool(ok), "detail": detail}
    return bool(ok)


# --- 1. session files source == staged == mirror + markers ---
sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    s = fi(SRC_MOD / name)
    d = fi(DST_MOD / name)
    m = fi(RT / "modules" / "模块i_EurekaProkaryon" / "session" / name)
    sess[name] = {"source": s, "staged": d, "mirror": m}
    add(
        f"session_hash_equal::{name}",
        s.get("sha256") == d.get("sha256") == m.get("sha256"),
        {"source": s.get("sha256"), "staged": d.get("sha256"), "mirror": m.get("sha256")},
    )
result["session_files"] = sess

exec_staged_text = (DST_MOD / "execution.py").read_text(encoding="utf-8", errors="replace")
markers = {
    "last_prompt_tokens": "last_prompt_tokens" in exec_staged_text,
    "MAX_AUTO_COMPACTION_PER_TURN": "MAX_AUTO_COMPACTION_PER_TURN" in exec_staged_text,
    "model_context_overflow": "model_context_overflow" in exec_staged_text,
}
result["execution_markers_staged"] = markers
for k, v in markers.items():
    add(f"execution_marker::{k}", v, {"present": v})

# --- 2. TUI hashes ---
tui = {
    "release_src": fi(SRC_TUI),
    "staged_resources_eureka_tui": fi(TUI_DIR / "eureka-tui.exe"),
    "staged_mirror": fi(RT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"),
    "expected_sha256": EXPECTED_TUI_SHA,
    "expected_size": EXPECTED_TUI_SIZE,
}
result["tui"] = tui
add(
    "tui_release_matches_expected",
    tui["release_src"].get("sha256") == EXPECTED_TUI_SHA and tui["release_src"].get("size") == EXPECTED_TUI_SIZE,
    {"sha256": tui["release_src"].get("sha256"), "size": tui["release_src"].get("size")},
)
add(
    "tui_staged_resources_matches_expected",
    tui["staged_resources_eureka_tui"].get("sha256") == EXPECTED_TUI_SHA,
    {"sha256": tui["staged_resources_eureka_tui"].get("sha256"), "size": tui["staged_resources_eureka_tui"].get("size")},
)
add(
    "tui_mirror_matches_expected_and_release",
    tui["staged_mirror"].get("sha256") == EXPECTED_TUI_SHA == tui["release_src"].get("sha256"),
    {"sha256": tui["staged_mirror"].get("sha256"), "size": tui["staged_mirror"].get("size")},
)

# --- 3. manifest ---
manifest_path = RT / "manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
runner = None
if (EVID / "node_runner_result.json").exists():
    runner = json.loads((EVID / "node_runner_result.json").read_text(encoding="utf-8"))
amm = (runner or {}).get("analyzeModuleMirror", {})
ars = (runner or {}).get("analyzeRuntimeStaging", {})
manifest_summary = {
    "file": fi(manifest_path, with_hash=True),
    "generatedAt": manifest.get("generatedAt"),
    "schemaVersion": manifest.get("schemaVersion"),
    "platform": manifest.get("platform"),
    "components_tui": (manifest.get("components") or {}).get("tui"),
    "components_modules": {
        k: ((manifest.get("components") or {}).get("modules") or {}).get(k)
        for k in ["sha256", "size", "fileCount", "version"]
    },
    "components_templates": {
        k: ((manifest.get("components") or {}).get("templates") or {}).get(k) for k in ["sha256", "size", "fileCount", "version"]
    },
    "modulesMirror": {
        "moduleCount": (manifest.get("modulesMirror") or {}).get("moduleCount"),
        "totalFiles": (manifest.get("modulesMirror") or {}).get("totalFiles"),
        "totalBytes": (manifest.get("modulesMirror") or {}).get("totalBytes"),
        "mode": (manifest.get("modulesMirror") or {}).get("mode"),
        "modules": [
            {"name": m.get("name"), "form": m.get("form"), "files": m.get("files"), "size": m.get("size")}
            for m in (manifest.get("modulesMirror") or {}).get("modules", [])
        ],
    },
}
result["manifest"] = manifest_summary
mm = manifest_summary["modulesMirror"]
add(
    "manifest_generated_at_fresh",
    bool(manifest_summary["generatedAt"]),
    {"generatedAt": manifest_summary["generatedAt"]},
)
add(
    "manifest_tui_matches_expected",
    (manifest_summary["components_tui"] or {}).get("sha256") == EXPECTED_TUI_SHA
    and (manifest_summary["components_tui"] or {}).get("size") == EXPECTED_TUI_SIZE,
    manifest_summary["components_tui"],
)
add(
    "manifest_modules_mirror_counts_match_runner",
    mm["moduleCount"] == amm.get("moduleCount")
    and mm["totalFiles"] == amm.get("totalFiles")
    and mm["totalBytes"] == amm.get("totalBytes"),
    {
        "manifest": {"moduleCount": mm["moduleCount"], "totalFiles": mm["totalFiles"], "totalBytes": mm["totalBytes"]},
        "runner": {
            "moduleCount": amm.get("moduleCount"),
            "totalFiles": amm.get("totalFiles"),
            "totalBytes": amm.get("totalBytes"),
            "violations": amm.get("violations"),
        },
    },
)
add("runner_violations_empty", amm.get("violations") == [], {"violations": amm.get("violations")})
add(
    "manifest_components_modules_match_runner",
    manifest_summary["components_modules"].get("fileCount") == amm.get("totalFiles")
    and manifest_summary["components_modules"].get("size") == amm.get("totalBytes"),
    {
        "manifest_components_modules": manifest_summary["components_modules"],
        "runner_total": {"totalFiles": amm.get("totalFiles"), "totalBytes": amm.get("totalBytes")},
    },
)
# TUI mirror module entry in manifest
tui_mod_entry = next((m for m in mm["modules"] if m["name"] == "模块16_TUI终端面"), None)
add(
    "manifest_tui_mirror_entry_new_size",
    tui_mod_entry is not None and tui_mod_entry.get("size") == EXPECTED_TUI_SIZE,
    tui_mod_entry,
)
# runtime staging counts
result["analyzeRuntimeStaging"] = {
    "totalFiles": ars.get("totalFiles"),
    "totalBytes": ars.get("totalBytes"),
    "whitelistStatus": ars.get("whitelistStatus"),
}
add(
    "runtime_staging_whitelist_exists",
    all(x.get("existsInSource") for x in (ars.get("whitelistStatus") or [])),
    ars.get("whitelistStatus"),
)

# runtime tree
result["runtime_tree_total"] = tree_stats(RT)
# mirror actual dir count
mod_root = RT / "modules"
mirror_dirs = sorted(p.name for p in mod_root.iterdir() if p.is_dir())
result["mirror"] = {"dir_count": len(mirror_dirs), "dirs": mirror_dirs}
add(
    "mirror_dir_count_20",
    len(mirror_dirs) == 20 and mm["moduleCount"] == 20,
    {"dir_count": len(mirror_dirs), "manifest_moduleCount": mm["moduleCount"]},
)

# --- 4. test_context exclusion, staged==expected mirror entries, forbidden scan ---
tc_hits = []
for base in [RT, TUI_DIR]:
    for p in base.rglob("test_context_*"):
        tc_hits.append(str(p.relative_to(base)).replace("\\", "/"))
result["test_context_hits"] = tc_hits
add("test_context_absent_from_runtime", len(tc_hits) == 0, tc_hits)

# before-pack's own assertions (node_assertions.json from node_assert_probe.js)
assertions = None
if (EVID / "node_assertions.json").exists():
    assertions = json.loads((EVID / "node_assertions.json").read_text(encoding="utf-8"))
amm2 = (assertions or {}).get("analyzeModuleMirror", {})
ins2 = (assertions or {}).get("inspectStagedRuntimeModules", {})
result["node_assertions"] = {
    "violations": amm2.get("violations"),
    "forbiddenHits": ins2.get("forbiddenHits"),
    "moduleCount": amm2.get("moduleCount"),
    "totalFiles": amm2.get("totalFiles"),
    "totalBytes": amm2.get("totalBytes"),
}
add(
    "before_pack_node_violations_empty",
    amm2.get("violations") == [] and ins2.get("forbiddenHits") == [],
    {"violations": amm2.get("violations"), "forbiddenHits": ins2.get("forbiddenHits")},
)

# exact staged tree vs before-pack expected mirror entries (set + per-module sizes)
expected_files = set()
expected_bytes_by_mod = {}
if assertions:
    for m in amm2.get("modules", []):
        expected_bytes_by_mod[m["name"]] = m["bytes"]
        for e in m.get("entries", []):
            expected_files.add(f"{m['name']}/{e}")
actual_files = {}
actual_bytes_by_mod = {}
for cur, dirs, files in os.walk(mod_root):
    for f in files:
        fp = pathlib.Path(cur) / f
        rel = str(fp.relative_to(mod_root)).replace("\\", "/")
        actual_files[rel] = fp.stat().st_size
        modname = rel.split("/")[0]
        actual_bytes_by_mod[modname] = actual_bytes_by_mod.get(modname, 0) + fp.stat().st_size
extra_files = sorted(set(actual_files) - expected_files)
missing_files = sorted(expected_files - set(actual_files))
size_mismatch = {
    name: {"actual": actual_bytes_by_mod.get(name), "expected": expected_bytes_by_mod.get(name)}
    for name in expected_bytes_by_mod
    if actual_bytes_by_mod.get(name) != expected_bytes_by_mod.get(name)
}
result["staged_vs_expected_mirror"] = {
    "expected_file_count": len(expected_files),
    "actual_file_count": len(actual_files),
    "extra_files": extra_files[:50],
    "missing_files": missing_files[:50],
    "size_mismatch": size_mismatch,
}
add(
    "staged_tree_equals_before_pack_expected_entries",
    len(expected_files) > 0 and not extra_files and not missing_files and not size_mismatch,
    {
        "expected": len(expected_files),
        "actual": len(actual_files),
        "extra": extra_files[:10],
        "missing": missing_files[:10],
        "size_mismatch": size_mismatch,
    },
)

forbidden = {
    "pycache_dirs": [],
    "pyc_files": [],
    "test_files": [],
    "test_dirs_under_modules": [],
    "test_context_paths": [],
    "data_dir_files_not_whitelisted": [],
    "out_offset": [],
    "test_reports": [],
    "x6_skill": [],
    "node_modules_in_modules": [],
    "db_files": [],
    "tests_dirs_all": [],
}
data_dirs = []
for cur, dirs, files in os.walk(RT):
    for d in list(dirs):
        full = pathlib.Path(cur) / d
        rel = str(full.relative_to(RT)).replace("\\", "/")
        if d == "__pycache__":
            forbidden["pycache_dirs"].append(rel)
        if d in ("tests", "test", "__tests__"):
            forbidden["tests_dirs_all"].append(rel)
        if d == "X6-eureka-packaging-intent":
            forbidden["x6_skill"].append(rel)
        if "out-offset" in d:
            forbidden["out_offset"].append(rel)
        if "test_reports" in d:
            forbidden["test_reports"].append(rel)
        if d == "node_modules" and rel.startswith("modules/"):
            forbidden["node_modules_in_modules"].append(rel)
        if rel.startswith("modules/") and d in ("tests", "test", "__tests__", "evidence", "bench", "oracles", "__pycache__", ".pytest_cache"):
            forbidden["test_dirs_under_modules"].append(rel)
        if rel.startswith("modules/") and d == "data":
            data_dirs.append(rel)
            # module-root data/ = excluded unless a whitelisted file; nested ui/data is included by runtimeModuleFilter by design
            if d == "data" and rel.count("/") == 2:  # modules/<mod>/data
                wl = [w for w in WHITELIST if w.startswith(rel + "/")]
                if not wl:
                    forbidden["data_dir_files_not_whitelisted"].append(rel)
    for f in files:
        full = pathlib.Path(cur) / f
        rel = str(full.relative_to(RT)).replace("\\", "/")
        low = f.lower()
        if low.endswith((".pyc", ".pyo")):
            forbidden["pyc_files"].append(rel)
        if re.search(r"\.db(-wal|-shm)?$", f, re.I):
            forbidden["db_files"].append(rel)
        if "out-offset" in rel:
            forbidden["out_offset"].append(rel)
        if "test_reports" in rel:
            forbidden["test_reports"].append(rel)
        if "X6-eureka-packaging-intent" in rel:
            forbidden["x6_skill"].append(rel)
        if "test_context_" in low or "test_context" in rel.lower():
            forbidden["test_context_paths"].append(rel)
        if rel.startswith("modules/"):
            if re.match(r"^test_.*\.py$", f, re.I) or re.search(r"_test\.py$", f, re.I) or f == "conftest.py":
                forbidden["test_files"].append(rel)
            if re.search(r"\.(test|spec)\.[^.]+$", f, re.I):
                forbidden["test_files"].append(rel)
            if rel in WHITELIST:
                continue
            if rel.count("/") == 3 and rel.split("/")[2] == "data":
                forbidden["data_dir_files_not_whitelisted"].append(rel)

for k in forbidden:
    forbidden[k] = sorted(set(forbidden[k]))
# classify data dirs actually present in staged modules
data_dir_report = {}
for dd in sorted(set(data_dirs)):
    dd_abs = RT / dd
    files_in = sorted(
        str(p.relative_to(RT)).replace("\\", "/") for p in dd_abs.rglob("*") if p.is_file()
    )
    data_dir_report[dd] = files_in

result["data_dirs_in_staged_modules"] = data_dir_report
result["forbidden_scan"] = {
    "counts": {k: len(v) for k, v in forbidden.items()},
    "samples": {k: v[:40] for k, v in forbidden.items()},
    "whitelisted_data_present": {w: (RT / w).exists() for w in WHITELIST},
    "whitelisted_exempt_data": {
        "modules/模块3_控制面闸门/data": "仅白名单 capability_semantics.projection.json",
        "modules/模块13_Homura-s-gun锚点契约/ui/data": "runtimeModuleFilter 按设计包含（非模块根 data/；模块13 属 RUNTIME_MODULES，与源目录同构）",
        "modules/模块14_崔判官系统/cui/f1/snapshots": "仅白名单 cold_start_v2.json（snapshots 段因白名单后代放行）",
    },
}
for k in [
    "pycache_dirs",
    "pyc_files",
    "test_files",
    "test_dirs_under_modules",
    "test_context_paths",
    "data_dir_files_not_whitelisted",
    "out_offset",
    "test_reports",
    "x6_skill",
    "node_modules_in_modules",
    "db_files",
]:
    add(f"forbidden_zero::{k}", len(forbidden[k]) == 0, forbidden[k][:10])
add(
    "forbidden_tests_dirs_python_baseline_4",
    sorted(forbidden["tests_dirs_all"])
    == sorted(
        [
            "python/Lib/site-packages/certifi/tests",
            "python/Lib/site-packages/jsonschema/tests",
            "python/Lib/site-packages/jsonschema_specifications/tests",
            "python/Lib/site-packages/referencing/tests",
        ]
    ),
    forbidden["tests_dirs_all"],
)
add(
    "whitelisted_data_present",
    all(result["forbidden_scan"]["whitelisted_data_present"].values()),
    result["forbidden_scan"]["whitelisted_data_present"],
)

# --- 5. out/main/index.js + dist ---
out_main = CHERRY / "out" / "main" / "index.js"
out_info = fi(out_main)
if out_info.get("exists"):
    b = out_main.read_bytes()
    out_info["markers"] = {
        "model_context_overflow": b"model_context_overflow" in b,
        "last_prompt_tokens": b"last_prompt_tokens" in b,
        "MAX_AUTO_COMPACTION_PER_TURN": b"MAX_AUTO_COMPACTION_PER_TURN" in b,
    }
    out_info["mtime_expected_211108"] = out_info["mtime"] == "2026-12-18 21:11:08"
    out_info["sha_expected_prefix_d4a9c1df"] = out_info["sha256"].startswith("D4A9C1DF")
result["out_main_index_js"] = out_info
add(
    "out_main_index_js_present_and_overflow_marker",
    out_info.get("exists") and out_info.get("markers", {}).get("model_context_overflow"),
    {"mtime": out_info.get("mtime"), "sha256": out_info.get("sha256"), "markers": out_info.get("markers")},
)
add(
    "out_main_index_js_mtime_211108_sha_d4a9c1df",
    out_info.get("mtime_expected_211108") and out_info.get("sha_expected_prefix_d4a9c1df"),
    {"mtime": out_info.get("mtime"), "sha256": out_info.get("sha256")},
)

dist_dir = CHERRY / "dist"
dist_entries = sorted(p.name for p in dist_dir.iterdir()) if dist_dir.exists() else None
setup_hits = []
for base in [dist_dir, CHERRY / "out"]:
    if base.exists():
        for p in base.rglob("*"):
            if p.is_file() and re.search(r"setup.*\.exe$|\.nsis\.|eureka.*setup", p.name, re.I):
                setup_hits.append(str(p))
result["dist"] = {"exists": dist_dir.exists(), "entries": dist_entries, "setup_exe_hits": sorted(set(setup_hits))}
add("dist_empty", dist_entries == [], {"entries": dist_entries})
add("no_setup_exe_in_dist_out", len(setup_hits) == 0, sorted(set(setup_hits)))

# --- 6. package.json version ---
pkg = json.loads((CHERRY / "package.json").read_text(encoding="utf-8"))
result["package_json"] = {"name": pkg.get("name"), "version": pkg.get("version")}
add("package_version_1_0_0_a", pkg.get("version") == "1.0.0-a", pkg.get("version"))

# openapi spec post hash (compare externally)
result["openapi_spec_post"] = fi(CHERRY / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json")

result["checks"] = checks
result["failed_checks"] = [k for k, v in checks.items() if not v["ok"]]
result["all_passed"] = len(result["failed_checks"]) == 0

(EVID / "verify_prepack.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

lines = []
lines.append("=== PREPACK RECHECK VERIFICATION ===")
lines.append(f"generated_at: {result['generated_at']}")
lines.append(f"all_passed: {result['all_passed']} failed_checks: {result['failed_checks']}")
for k, v in checks.items():
    lines.append(f"  [{'PASS' if v['ok'] else 'FAIL'}] {k}")
lines.append("")
lines.append(f"runtime total: {result['runtime_tree_total']['files']} files / {result['runtime_tree_total']['bytes']} bytes")
lines.append(f"session files: {json.dumps(sess, ensure_ascii=False)}")
lines.append(f"execution markers staged: {markers}")
lines.append(f"tui: {json.dumps(tui, ensure_ascii=False)}")
lines.append(f"manifest: generatedAt={manifest_summary['generatedAt']} mtime={manifest_summary['file'].get('mtime')} size={manifest_summary['file'].get('size')}")
lines.append(f"manifest modulesMirror: moduleCount={mm['moduleCount']} totalFiles={mm['totalFiles']} totalBytes={mm['totalBytes']}")
lines.append(f"manifest components.modules: {manifest_summary['components_modules']}")
lines.append(f"manifest tui: {manifest_summary['components_tui']}")
lines.append(f"runner analyzeModuleMirror: modules={amm.get('moduleCount')} files={amm.get('totalFiles')} bytes={amm.get('totalBytes')} violations={amm.get('violations')}")
lines.append(f"forbidden counts: {result['forbidden_scan']['counts']}")
lines.append(f"forbidden samples: {json.dumps(result['forbidden_scan']['samples'], ensure_ascii=False)}")
lines.append(f"test_context_hits: {tc_hits}")
lines.append(f"out_main: {json.dumps(out_info, ensure_ascii=False)}")
lines.append(f"dist: {json.dumps(result['dist'], ensure_ascii=False)}")
lines.append(f"package: {result['package_json']}")
(EVID / "verify_prepack.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("VERIFY_PREPACK_DONE all_passed=" + str(result["all_passed"]))
print("FAILED:", result["failed_checks"])
print("\n".join(lines))
