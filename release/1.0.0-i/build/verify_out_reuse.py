# -*- coding: utf-8 -*-
"""Read-only verification that existing out/ + resources/runtime + dist/archives are reusable for attempt5 electron-builder-only run."""
import datetime
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "cherry-studio-v1.9")
REL = os.path.join(REPO, "test_reports", "release_1_0_0_i")
BUILD = os.path.join(REL, "build")

TAGLINE = "愿你的事业在这个智能膨胀的时代永远坦途"
BETA = "该版本为内测版本，没有任何升级功能；后续升级时建议彻底删除后再安装其他版本，避免残留与冲突"
NEEDLES = {
    "data-eureka-about-beta-notice": "data-eureka-about-beta-notice",
    "zh_cn_tagline": TAGLINE,
    "zh_cn_beta_notice": BETA,
    "zh_tw_tagline": "願你的事業在這個智能膨脹的時代永遠坦途",
    "zh_tw_beta_notice": "該版本為內測版本，沒有任何升級功能；後續升級時建議徹底刪除後再安裝其他版本，避免殘留與衝突",
    "en_tagline": "May your career always go smoothly in this age of ever-expanding intelligence",
    "en_beta_notice": "This is an internal beta release without any update functionality. When upgrading later, we recommend completely deleting this version before installing another to avoid leftovers and conflicts.",
    "betaNotice_key": "betaNotice",
}
MAIN_REQUIRED = [
    "EUREKA_SPAWN_UNSUPPORTED_PACKAGED", "PACKAGED_SELF_ITERATION", "self-iteration", "23336",
    "EUREKA_SELF_ITERATION", "EUREKA_ISOLATION", "auxiliary", "target-diagnostics.json",
    "app-error-digest.json", "EUREKA_PROKARYON_PORT", "instances", "instance_launch.log",
    "PACKAGED_AUX_CWD_SUBDIR",
]


def sha256(p):
    if not os.path.isfile(p):
        return None
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def file_info(p):
    if not os.path.isfile(p):
        return {"path": p, "status": "MISSING"}
    st = os.stat(p)
    return {
        "path": p, "status": "EXISTS", "size": st.st_size,
        "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "mtime_ts": st.st_mtime, "sha256": sha256(p),
    }


def scan_tree_for_needles(root, needles):
    hits = {k: [] for k in needles}
    files_scanned = 0
    bytes_scanned = 0
    if not os.path.isdir(root):
        return hits, files_scanned, bytes_scanned
    for dp, dn, fn in os.walk(root):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                if os.path.getsize(fp) > 200 * 1024 * 1024:
                    continue
                raw = open(fp, "rb").read()
            except OSError:
                continue
            files_scanned += 1
            bytes_scanned += len(raw)
            for k, n in needles.items():
                if n.encode("utf-8") in raw:
                    hits[k].append(os.path.relpath(fp, root))
    return hits, files_scanned, bytes_scanned


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "purpose": "attempt5 reuse existing out (no electron-vite build)"}

# ---- out tree / renderer ----
out_dir = os.path.join(CH, "out")
res["out_top"] = sorted(os.listdir(out_dir)) if os.path.isdir(out_dir) else None
rend_dir = os.path.join(out_dir, "renderer")
rend_files = []
rend_latest = 0
rend_after_1445 = []
cutoff = datetime.datetime(2026, 12, 21, 14, 45, 0).timestamp()
if os.path.isdir(rend_dir):
    for dp, dn, fn in os.walk(rend_dir):
        for f in fn:
            fp = os.path.join(dp, f)
            st = os.stat(fp)
            rend_files.append((os.path.relpath(fp, rend_dir), st.st_size, st.st_mtime))
            rend_latest = max(rend_latest, st.st_mtime)
            if st.st_mtime >= cutoff:
                rend_after_1445.append({"rel": os.path.relpath(fp, rend_dir), "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")})
hits, scanned, nbytes = scan_tree_for_needles(os.path.join(rend_dir, "assets") if os.path.isdir(os.path.join(rend_dir, "assets")) else rend_dir, NEEDLES)
res["out_renderer"] = {
    "exists": os.path.isdir(rend_dir),
    "top": sorted(os.listdir(rend_dir)) if os.path.isdir(rend_dir) else None,
    "files": len(rend_files),
    "bytes": sum(x[1] for x in rend_files),
    "latest_mtime": datetime.datetime.fromtimestamp(rend_latest).isoformat(timespec="seconds") if rend_latest else None,
    "latest_mtime_ts": rend_latest,
    "files_mtime_at_or_after_1445": len(rend_after_1445),
    "files_after_1445_sample": rend_after_1445[:10],
    "files_matching_attempt3_expected_3055": len(rend_files) == 3055,
    "needle_hits": {k: v[:5] for k, v in hits.items()},
    "needle_hit_counts": {k: len(v) for k, v in hits.items()},
    "needles_scanned_files": scanned,
    "needles_scanned_bytes": nbytes,
}
res["out_renderer_all_needles_found"] = all(len(hits[k]) > 0 for k in NEEDLES)

# ---- main / preload / proxy ----
main_raw = open(os.path.join(out_dir, "main", "index.js"), "rb").read() if os.path.isfile(os.path.join(out_dir, "main", "index.js")) else b""
res["out_main_index"] = file_info(os.path.join(out_dir, "main", "index.js"))
res["out_main_required_markers"] = {k: (k.encode("utf-8") in main_raw) for k in MAIN_REQUIRED}
res["out_main_all_required_markers_hit"] = all(res["out_main_required_markers"].values())
res["out_preload_index"] = file_info(os.path.join(out_dir, "preload", "index.js"))
res["out_proxy_index"] = file_info(os.path.join(out_dir, "proxy", "index.js"))
res["out_other_built"] = bool(res["out_preload_index"]["status"] == "EXISTS" and res["out_proxy_index"]["status"] == "EXISTS")

# ---- package.json version ----
pkg = json.load(open(os.path.join(CH, "package.json"), encoding="utf-8"))
res["package_version"] = pkg.get("version")
res["package_version_is_i"] = pkg.get("version") == "1.0.0-i"

# ---- resources/runtime ----
man_p = os.path.join(CH, "resources", "runtime", "manifest.json")
man_info = file_info(man_p)
man = json.load(open(man_p, encoding="utf-8")) if os.path.isfile(man_p) else {}
res["runtime_manifest"] = {
    **man_info,
    "generatedAt": man.get("generatedAt"),
    "components_1_0_0_i": sorted(k for k, v in (man.get("components") or {}).items() if (v or {}).get("version") == "1.0.0-i"),
    "components_1_0_0_i_match_four": sorted(k for k, v in (man.get("components") or {}).items() if (v or {}).get("version") == "1.0.0-i") == ["bridge_guardian", "modules", "public", "templates"],
}
bt_src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
bt_staged = os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
res["builtin_tools_source"] = file_info(bt_src)
res["builtin_tools_staged"] = file_info(bt_staged)
res["builtin_tools_equal_a0061e"] = (
    res["builtin_tools_source"].get("sha256") == "a0061eb9f1f391db02a19efa6b74e19db297fff0d12535b1a5723cecf49cac2f"
    and res["builtin_tools_staged"].get("sha256") == "a0061eb9f1f391db02a19efa6b74e19db297fff0d12535b1a5723cecf49cac2f"
)
res["builtin_tools_has_free_default"] = (
    b"DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER" in open(bt_src, "rb").read()
) if os.path.isfile(bt_src) else False

# ---- dist / archives ----
dist_p = os.path.join(CH, "dist")
res["dist_exists"] = os.path.isdir(dist_p)
res["dist_listing"] = sorted(os.listdir(dist_p)) if os.path.isdir(dist_p) else None
res["dist_empty"] = os.path.isdir(dist_p) and len(os.listdir(dist_p)) == 0
h_arch = os.path.join(REL, "dist_1.0.0-h_archive", "dist", "Eureka-Agent-1.0.0-h-x64-setup.exe")
res["h_archive_setup_sha256"] = sha256(h_arch)
res["h_archive_intact"] = res["h_archive_setup_sha256"] == "d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2"
res["existing_attempt4_log_present"] = os.path.isfile(os.path.join(BUILD, "pack_attempt4.log"))
res["existing_attempt3_archive_present"] = os.path.isdir(os.path.join(REL, "dist_failed_attempt3_7za_memory", "dist"))

# ---- gate ----
checks = {
    "out_renderer_3055_files": res["out_renderer"]["files_matching_attempt3_expected_3055"],
    "out_renderer_latest_mtime_is_1442": res["out_renderer"]["latest_mtime"] == "2026-12-21T14:42:56",
    "out_renderer_no_files_after_1445": res["out_renderer"]["files_mtime_at_or_after_1445"] == 0,
    "out_renderer_all_about_needles_found": res["out_renderer_all_needles_found"],
    "out_main_exists_current": res["out_main_index"]["status"] == "EXISTS" and res["out_main_index"].get("mtime") in ("2026-12-21T14:48:56", "2026-12-21T14:42:49"),
    "out_main_all_required_markers_hit": res["out_main_all_required_markers_hit"],
    "out_preload_proxy_exist": res["out_other_built"],
    "package_version_is_1_0_0_i": res["package_version_is_i"],
    "runtime_manifest_components_four_i": res["runtime_manifest"]["components_1_0_0_i_match_four"],
    "builtin_tools_source_staged_equal_a0061e": res["builtin_tools_equal_a0061e"],
    "builtin_tools_has_free_default": res["builtin_tools_has_free_default"],
    "dist_empty": res["dist_empty"],
    "h_archive_intact": res["h_archive_intact"],
}
res["checks"] = checks
res["all_ok"] = all(checks.values())
with open(os.path.join(BUILD, "out_reuse_check.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps({
    "all_ok": res["all_ok"],
    "checks": checks,
    "out_renderer": {k: res["out_renderer"][k] for k in ["files", "bytes", "top", "latest_mtime", "files_mtime_at_or_after_1445", "files_matching_attempt3_expected_3055", "needle_hit_counts"]},
    "out_main_index": {k: res["out_main_index"].get(k) for k in ["status", "size", "mtime", "sha256"]},
    "out_preload": {k: res["out_preload_index"].get(k) for k in ["status", "size", "mtime"]},
    "out_proxy": {k: res["out_proxy_index"].get(k) for k in ["status", "size", "mtime"]},
    "runtime_manifest": {k: res["runtime_manifest"].get(k) for k in ["status", "sha256", "generatedAt", "components_1_0_0_i"]},
    "dist_listing": res["dist_listing"],
}, ensure_ascii=False, indent=2))
sys.exit(0 if res["all_ok"] else 1)
