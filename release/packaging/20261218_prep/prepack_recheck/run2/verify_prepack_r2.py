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
SRC_PC = ROOT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
DST_PC = RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
SRC_TUI = ROOT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"
SRC_TS = CHERRY / "src" / "main" / "services" / "agents" / "services" / "EurekaAgentService.ts"
OUT_MAIN = CHERRY / "out" / "main" / "index.js"
EVID = ROOT / "test_reports" / "packaging_prep_20261218" / "prepack_recheck" / "run2"
EXPECTED_PC_SHA = "DEE9A6307EF940379308CF6B52613A83A97CE20B758347138D5EB8AC39740155"
EXPECTED_TUI_SHA = "571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB"
EXPECTED_TUI_SIZE = 2949632
EXPECTED_OUT_SHA = "F021840166622483707019D8326BD93688F87E5C89890B6F74480A46EE6943AC"
EXPECTED_OUT_SIZE = 27258618
EXPECTED_OUT_MTIME = "2026-12-18 21:35:33"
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


def flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            out.update(flatten(v, key))
    elif isinstance(obj, list):
        out[prefix] = obj
    else:
        out[prefix] = obj
    return out


result = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}
checks = {}


def add(name, ok, detail=None):
    checks[name] = {"ok": bool(ok), "detail": detail}
    return bool(ok)


pre = json.loads((EVID / "pre_refresh_snapshot_r2.json").read_text(encoding="utf-8"))

# --- 0. provider_contract.json (deepseek-flash limit.context = 1000000) ---
pc_src = fi(SRC_PC)
pc_dst = fi(DST_PC)
pc_json = json.loads(DST_PC.read_text(encoding="utf-8-sig"))
pc_src_json = json.loads(SRC_PC.read_text(encoding="utf-8-sig"))
pc_old_json = pre["provider_contract"].get("staged_json_before")
limit = pc_json["providers"]["deepseek"]["models"]["deepseek-flash"]["limit"]["context"]
src_limit = pc_src_json["providers"]["deepseek"]["models"]["deepseek-flash"]["limit"]["context"]

old_flat = flatten(pc_old_json) if pc_old_json else {}
new_flat = flatten(pc_json)
diff_paths = sorted(set(old_flat) | set(new_flat))
changes = []
for k in diff_paths:
    if old_flat.get(k) != new_flat.get(k):
        changes.append({"path": k, "before": old_flat.get(k), "after": new_flat.get(k)})

result["provider_contract"] = {
    "source": pc_src,
    "staged": pc_dst,
    "expected_sha": EXPECTED_PC_SHA,
    "limit_context_source": src_limit,
    "limit_context_staged": limit,
    "changes_vs_previous_staged": changes,
}
add(
    "provider_contract_source_sha_matches_expected",
    pc_src.get("sha256") == EXPECTED_PC_SHA,
    {"actual": pc_src.get("sha256"), "expected": EXPECTED_PC_SHA, "size": pc_src.get("size"), "mtime": pc_src.get("mtime")},
)
add(
    "provider_contract_staged_equals_source",
    pc_dst.get("sha256") == pc_src.get("sha256"),
    {"source": pc_src.get("sha256"), "staged": pc_dst.get("sha256"), "size": pc_dst.get("size"), "mtime": pc_dst.get("mtime")},
)
add(
    "provider_contract_limit_context_1000000",
    limit == 1000000 and src_limit == 1000000,
    {"source": src_limit, "staged": limit},
)
add(
    "provider_contract_only_limit_context_changed",
    len(changes) == 1
    and changes[0]["path"] == "providers.deepseek.models.deepseek-flash.limit.context"
    and changes[0]["after"] == 1000000,
    changes,
)

# --- 1. session files source == staged + markers ---
sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    s = fi(SRC_MOD / name)
    d = fi(DST_MOD / name)
    sess[name] = {"source": s, "staged": d}
    add(
        f"session_hash_equal::{name}",
        s.get("sha256") == d.get("sha256"),
        {"source": s.get("sha256"), "staged": d.get("sha256"), "source_mtime": s.get("mtime"), "staged_mtime": d.get("mtime")},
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
    "tui_mirror_matches_expected",
    tui["staged_mirror"].get("sha256") == EXPECTED_TUI_SHA,
    {"sha256": tui["staged_mirror"].get("sha256"), "size": tui["staged_mirror"].get("size")},
)

# --- 3. manifest ---
manifest_path = RT / "manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
runner = json.loads((EVID / "node_runner_result_r2.json").read_text(encoding="utf-8"))
amm = runner.get("analyzeModuleMirror", {})
ars = runner.get("analyzeRuntimeStaging", {})
manifest_summary = {
    "file": fi(manifest_path),
    "generatedAt": manifest.get("generatedAt"),
    "schemaVersion": manifest.get("schemaVersion"),
    "platform": manifest.get("platform"),
    "components_tui": (manifest.get("components") or {}).get("tui"),
    "components_modules": {
        k: ((manifest.get("components") or {}).get("modules") or {}).get(k)
        for k in ["sha256", "size", "fileCount", "version"]
    },
    "components_templates": {
        k: ((manifest.get("components") or {}).get("templates") or {}).get(k)
        for k in ["sha256", "size", "fileCount", "version"]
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
pre_gen = pre["manifest"].get("generatedAt")
add(
    "manifest_generated_at_fresh_after_previous",
    bool(manifest_summary["generatedAt"]) and manifest_summary["generatedAt"] != pre_gen,
    {"previous": pre_gen, "current": manifest_summary["generatedAt"], "mtime": manifest_summary["file"].get("mtime")},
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
tui_mod_entry = next((m for m in mm["modules"] if m["name"] == "模块16_TUI终端面"), None)
add(
    "manifest_tui_mirror_entry_new_size",
    tui_mod_entry is not None and tui_mod_entry.get("size") == EXPECTED_TUI_SIZE,
    tui_mod_entry,
)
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
result["runtime_tree_total"] = tree_stats(RT)
mod_root = RT / "modules"
mirror_dirs = sorted(p.name for p in mod_root.iterdir() if p.is_dir())
result["mirror"] = {"dir_count": len(mirror_dirs), "dirs": mirror_dirs}
add(
    "mirror_dir_count_20",
    len(mirror_dirs) == 20 and mm["moduleCount"] == 20,
    {"dir_count": len(mirror_dirs), "manifest_moduleCount": mm["moduleCount"]},
)

# --- 4. test_context exclusion, staged==expected entries, forbidden scan ---
tc_hits = []
for base in [RT, TUI_DIR]:
    for p in base.rglob("test_context_*"):
        tc_hits.append(str(p.relative_to(base)).replace("\\", "/"))
result["test_context_hits"] = tc_hits
add("test_context_absent_from_runtime", len(tc_hits) == 0, tc_hits)

assertions = json.loads((EVID / "node_assertions_r2.json").read_text(encoding="utf-8"))
amm2 = assertions.get("analyzeModuleMirror", {})
ins2 = assertions.get("inspectStagedRuntimeModules", {})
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

expected_files = set()
expected_bytes_by_mod = {}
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
            if rel.count("/") == 2:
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
        if "test_context" in rel.lower():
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
data_dir_report = {}
for dd in sorted(set(data_dirs)):
    dd_abs = RT / dd
    data_dir_report[dd] = sorted(
        str(p.relative_to(RT)).replace("\\", "/") for p in dd_abs.rglob("*") if p.is_file()
    )
result["data_dirs_in_staged_modules"] = data_dir_report
result["forbidden_scan"] = {
    "counts": {k: len(v) for k, v in forbidden.items()},
    "samples": {k: v[:40] for k, v in forbidden.items()},
    "whitelisted_data_present": {w: (RT / w).exists() for w in WHITELIST},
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

# --- 5. out/main/index.js (new hash/mtime/size) + EurekaAgentService.ts mtime ordering ---
out_info = fi(OUT_MAIN)
if out_info.get("exists"):
    b = OUT_MAIN.read_bytes()
    out_info["markers"] = {
        "model_context_overflow": b"model_context_overflow" in b,
        "last_prompt_tokens": b"last_prompt_tokens" in b,
        "MAX_AUTO_COMPACTION_PER_TURN": b"MAX_AUTO_COMPACTION_PER_TURN" in b,
    }
result["out_main_index_js"] = out_info
add(
    "out_main_index_js_new_sha_matches_expected",
    out_info.get("sha256") == EXPECTED_OUT_SHA,
    {"actual": out_info.get("sha256"), "expected": EXPECTED_OUT_SHA},
)
add(
    "out_main_index_js_new_size_mtime_matches",
    out_info.get("size") == EXPECTED_OUT_SIZE and out_info.get("mtime") == EXPECTED_OUT_MTIME,
    {"size": out_info.get("size"), "expected_size": EXPECTED_OUT_SIZE, "mtime": out_info.get("mtime"), "expected_mtime": EXPECTED_OUT_MTIME},
)
add(
    "out_main_index_js_contains_model_context_overflow",
    out_info.get("markers", {}).get("model_context_overflow") is True,
    out_info.get("markers"),
)

ts_info = fi(SRC_TS)
if ts_info.get("exists"):
    ts_text = SRC_TS.read_text(encoding="utf-8", errors="replace")
    ts_info["markers"] = {
        "terminalErrorCodeOfState": "terminalErrorCodeOfState" in ts_text,
        "terminalReasonOfState": "terminalReasonOfState" in ts_text,
    }
result["eureka_agent_service_ts"] = ts_info
add(
    "eureka_agent_service_parse_markers_present",
    ts_info.get("markers", {}).get("terminalErrorCodeOfState") and ts_info.get("markers", {}).get("terminalReasonOfState"),
    ts_info.get("markers"),
)
add(
    "eureka_agent_service_ts_mtime_before_out_main",
    ts_info.get("exists") and out_info.get("exists") and ts_info.get("mtime_ns", 0) < out_info.get("mtime_ns", 0),
    {"ts_mtime": ts_info.get("mtime"), "out_mtime": out_info.get("mtime")},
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
result["openapi_spec_post"] = fi(CHERRY / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json")

result["checks"] = checks
result["failed_checks"] = [k for k, v in checks.items() if not v["ok"]]
result["all_passed"] = len(result["failed_checks"]) == 0

(EVID / "verify_prepack_r2.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)

lines = []
lines.append("=== PREPACK RECHECK VERIFICATION (RUN 2) ===")
lines.append(f"generated_at: {result['generated_at']}")
lines.append(f"all_passed: {result['all_passed']} failed_checks: {result['failed_checks']} checks={len(checks)}")
for k, v in checks.items():
    lines.append(f"  [{'PASS' if v['ok'] else 'FAIL'}] {k}")
lines.append("")
lines.append(f"runtime total: {result['runtime_tree_total']['files']} files / {result['runtime_tree_total']['bytes']} bytes")
lines.append(f"provider_contract: source={pc_src} staged={pc_dst} limit_context={limit} changes={json.dumps(changes, ensure_ascii=False)}")
lines.append(f"session files: {json.dumps(sess, ensure_ascii=False)}")
lines.append(f"execution markers staged: {markers}")
lines.append(f"tui: {json.dumps(tui, ensure_ascii=False)}")
lines.append(
    f"manifest: generatedAt={manifest_summary['generatedAt']} mtime={manifest_summary['file'].get('mtime')} size={manifest_summary['file'].get('size')}"
)
lines.append(f"manifest modulesMirror: moduleCount={mm['moduleCount']} totalFiles={mm['totalFiles']} totalBytes={mm['totalBytes']}")
lines.append(f"manifest components.modules: {manifest_summary['components_modules']}")
lines.append(f"manifest tui: {manifest_summary['components_tui']}")
lines.append(
    f"runner analyzeModuleMirror: modules={amm.get('moduleCount')} files={amm.get('totalFiles')} bytes={amm.get('totalBytes')} violations={amm.get('violations')}"
)
lines.append(f"forbidden counts: {result['forbidden_scan']['counts']}")
lines.append(f"forbidden samples: {json.dumps(result['forbidden_scan']['samples'], ensure_ascii=False)}")
lines.append(f"test_context_hits: {tc_hits}")
lines.append(f"out_main: {json.dumps(out_info, ensure_ascii=False)}")
lines.append(f"eureka_agent_service_ts: {json.dumps(ts_info, ensure_ascii=False)}")
lines.append(f"dist: {json.dumps(result['dist'], ensure_ascii=False)}")
lines.append(f"package: {result['package_json']}")
(EVID / "verify_prepack_r2.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("VERIFY_PREPACK_R2_DONE all_passed=" + str(result["all_passed"]) + " checks=" + str(len(checks)))
print("FAILED:", result["failed_checks"])
print("\n".join(lines))
