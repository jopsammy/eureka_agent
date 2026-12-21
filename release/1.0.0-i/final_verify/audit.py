# -*- coding: utf-8 -*-
"""Independent read-only verification for Eureka Agent 1.0.0-i.

Only writes audit_evidence.json next to this script.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import sys
from datetime import datetime

ROOT = r"D:\eureka_agent"
CS = os.path.join(ROOT, "cherry-studio-v1.9")
DIST = os.path.join(CS, "dist")
OUT_DIR = os.path.join(ROOT, "test_reports", "release_1_0_0_i", "final_verify")
H_ARCHIVE = os.path.join(ROOT, "test_reports", "release_1_0_0_i", "dist_1.0.0-h_archive", "dist")
SETUP = os.path.join(DIST, "Eureka-Agent-1.0.0-i-x64-setup.exe")
ASAR = os.path.join(DIST, "win-unpacked", "resources", "app.asar")
H_ASAR = os.path.join(H_ARCHIVE, "win-unpacked", "resources", "app.asar")

EXPECTED = {
    "zh-cn": {
        "description": "愿你的事业在这个智能膨胀的时代永远坦途",
        "betaNotice": "该版本为内测版本，没有任何升级功能；后续升级时建议彻底删除后再安装其他版本，避免残留与冲突",
    },
    "zh-tw": {
        "description": "願你的事業在這個智能膨脹的時代永遠坦途",
        "betaNotice": "該版本為內測版本，沒有任何升級功能；後續升級時建議徹底刪除後再安裝其他版本，避免殘留與衝突",
    },
    "en-us": {
        "description": "May your career always go smoothly in this age of ever-expanding intelligence",
        "betaNotice": "This is an internal beta release without any update functionality. When upgrading later, we recommend completely deleting this version before installing another to avoid leftovers and conflicts.",
    },
}

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def file_info(path: str) -> dict:
    st = os.stat(path)
    return {
        "path": path,
        "exists": True,
        "size": st.st_size,
        "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "sha256": sha256_file(path),
    }

def parse_asar(path: str):
    with open(path, "rb") as f:
        a, pickle_size, payload_size, json_len = struct.unpack("<4I", f.read(16))
        header = f.read(json_len)
        root = json.loads(header.decode("utf-8"))
        base = 8 + pickle_size
    return {"a": a, "pickle_size": pickle_size, "payload_size": payload_size,
            "json_len": json_len, "base": base, "root": root, "path": path}

def read_asar_entry(asar: dict, rel: str) -> bytes:
    cur = asar["root"]
    for part in rel.split("/"):
        cur = cur["files"][part]
    assert "offset" in cur, rel
    with open(asar["path"], "rb") as f:
        f.seek(asar["base"] + int(cur["offset"]))
        return f.read(cur["size"])

def walk_asar(node: dict, prefix: str = ""):
    for k, v in node["files"].items():
        p = prefix + k
        if "files" in v:
            yield from walk_asar(v, p + "/")
        else:
            yield p, v

def scan_patterns(strings, pattern):
    rx = re.compile(pattern, re.IGNORECASE)
    return [s for s in strings if rx.search(s)]

def main() -> int:
    ev = {"generated_at": datetime.now().isoformat(timespec="seconds"), "root": ROOT}

    # 1. Setup / dist
    setup = file_info(SETUP)
    with open(SETUP, "rb") as f:
        head = f.read(64 * 1024 * 1024)  # manifest is near the start (PE resources usually within 64MB)
        first2 = head[:2]
        manifest_hits_ascii = [m.start() for m in re.finditer(b"requireAdministrator", head)]
        manifest_hits_level = [m.start() for m in re.finditer(b'level="requireAdministrator"', head)]
    # UTF-16LE check reads the full file in chunks if not found in head
    u16 = "requireAdministrator".encode("utf-16-le")
    u16_hit = u16 in head
    if not u16_hit:
        with open(SETUP, "rb") as f:
            tail = f.read()
            u16_hit = u16 in tail
    setup.update({
        "is_mz": first2 == b"MZ",
        "first2": first2.decode("ascii", "replace"),
        "manifest_ascii_hits_in_first_64mb": len(manifest_hits_ascii),
        "manifest_level_hits_in_first_64mb": len(manifest_hits_level),
        "manifest_utf16le_hit": u16_hit,
        "manifest_ascii_offsets": manifest_hits_ascii[:5],
    })
    ev["setup"] = setup

    dist_top = []
    dist_files = []
    for name in sorted(os.listdir(DIST)):
        p = os.path.join(DIST, name)
        dist_top.append({"name": name, "is_dir": os.path.isdir(p), "size": None if os.path.isdir(p) else os.path.getsize(p)})
    for dirpath, dirnames, filenames in os.walk(DIST):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            rel = os.path.relpath(fp, DIST).replace("\\", "/")
            dist_files.append((rel, os.path.getsize(fp)))
    forbidden_patterns = {
        "old_version_1.0.0_a_to_h": r"1\.0\.0-[a-h](?![A-Za-z0-9])",
        "7z": r"\.7z(?:$|/)",
        "nsis_7z": r"\.nsis\.7z(?:$|/)",
        "uninstaller": r"__uninstaller",
        "pycache": r"__pycache__",
        "pyc": r"\.pyc(?:$|/)",
        "pyo": r"\.pyo(?:$|/)",
        "test_context": r"test_context",
    }
    forbidden = {k: scan_patterns([r for r, _ in dist_files], pat) for k, pat in forbidden_patterns.items()}
    ev["dist"] = {
        "top_level": dist_top,
        "file_count": len(dist_files),
        "total_bytes": sum(sz for _, sz in dist_files),
        "forbidden_hits": forbidden,
        "forbidden_total": sum(len(v) for v in forbidden.values()),
    }

    # 2. Source package / asar
    pkg_path = os.path.join(CS, "package.json")
    with open(pkg_path, "r", encoding="utf-8") as f:
        pkg_text = f.read()
    pkg = json.loads(pkg_text)
    ev["source_package"] = {
        "path": pkg_path, "size": os.path.getsize(pkg_path),
        "mtime": datetime.fromtimestamp(os.stat(pkg_path).st_mtime).isoformat(timespec="seconds"),
        "sha256": sha256_file(pkg_path),
        "version": pkg.get("version"), "name": pkg.get("name"),
        "top_level_keys": len(pkg), "top_level_key_names": list(pkg.keys()),
    }

    asar = parse_asar(ASAR)
    asar_pkg_raw = read_asar_entry(asar, "package.json")
    asar_pkg = json.loads(asar_pkg_raw.decode("utf-8"))
    h_asar = parse_asar(H_ASAR)
    h_pkg_raw = read_asar_entry(h_asar, "package.json")
    h_pkg = json.loads(h_pkg_raw.decode("utf-8"))
    asar_main = read_asar_entry(asar, "out/main/index.js")
    h_main = read_asar_entry(h_asar, "out/main/index.js")
    disk_main_path = os.path.join(CS, "out", "main", "index.js")
    with open(disk_main_path, "rb") as f:
        disk_main = f.read()
    entries = list(walk_asar(asar["root"]))
    entry_paths = [p for p, _ in entries]
    star_counts = {}
    for top in ["node_modules", "out", "resources"]:
        sub = asar["root"]["files"][top]
        star_counts[top] = sum(1 for _ in walk_asar(sub)) if "files" in sub else 1
    ev["asar"] = {
        "path": ASAR,
        "size": os.path.getsize(ASAR),
        "mtime": datetime.fromtimestamp(os.stat(ASAR).st_mtime).isoformat(timespec="seconds"),
        "sha256": sha256_file(ASAR),
        "header": {k: asar[k] for k in ("a", "pickle_size", "payload_size", "json_len", "base")},
        "top_level_keys": list(asar["root"]["files"].keys()),
        "entry_count": len(entries),
        "top_level_entry_counts": star_counts,
        "package_json_version": asar_pkg.get("version"),
        "package_json_sha256": sha256_bytes(asar_pkg_raw),
        "h_package_json_version": h_pkg.get("version"),
        "package_json_equal_except_version": {**asar_pkg, "version": "X"} == {**h_pkg, "version": "X"},
        "h_package_json_diff_keys": sorted([k for k in set(asar_pkg) | set(h_pkg) if asar_pkg.get(k) != h_pkg.get(k)]),
        "out_main_asar_sha256": sha256_bytes(asar_main),
        "out_main_asar_len": len(asar_main),
        "out_main_disk_sha256": sha256_bytes(disk_main),
        "out_main_disk_len": len(disk_main),
        "out_main_asar_equals_disk": asar_main == disk_main,
        "out_main_h_len": len(h_main),
        "out_main_h_sha256": sha256_bytes(h_main),
        "asar_entry_forbidden_hits": {k: scan_patterns(entry_paths, pat) for k, pat in forbidden_patterns.items()},
    }

    # 3. About copy / asar raw scan
    locales = {}
    for loc, exp in EXPECTED.items():
        lp = os.path.join(CS, "src", "renderer", "src", "i18n", "locales", loc + ".json")
        with open(lp, "r", encoding="utf-8") as f:
            j = json.load(f)
        about = j["settings"]["about"]
        locales[loc] = {
            "path": lp,
            "description": about.get("description"),
            "description_exact": about.get("description") == exp["description"],
            "betaNotice": about.get("betaNotice"),
            "betaNotice_exact": about.get("betaNotice") == exp["betaNotice"],
            "about_keys": sorted(about.keys()),
            "extra_about_keys": sorted(set(about.keys()) - {"description", "betaNotice", "debug", "label", "social", "title", "updateError", "updateNotAvailable"}),
        }
    about_tsx_path = os.path.join(CS, "src", "renderer", "src", "pages", "settings", "AboutSettings.tsx")
    about_tsx = open(about_tsx_path, "r", encoding="utf-8").read()
    ev["about_source"] = {
        "locales": locales,
        "AboutSettings": {
            "path": about_tsx_path, "size": os.path.getsize(about_tsx_path),
            "sha256": sha256_file(about_tsx_path),
            "has_description_t": "t('settings.about.description')" in about_tsx,
            "has_version_tag": '<Tag color="cyan"' in about_tsx and "v{version}" in about_tsx,
            "has_beta_notice_attr": 'data-eureka-about-beta-notice="true"' in about_tsx,
            "has_beta_notice_key": "t('settings.about.betaNotice')" in about_tsx,
            "has_beta_style_12px": "font-size: 12px" in about_tsx,
            "has_beta_style_lineheight": "line-height: 1.5" in about_tsx,
            "has_beta_style_wrap": "overflow-wrap: break-word" in about_tsx and "white-space: normal" in about_tsx,
            "has_debug_panel": "settings.about.debug.title" in about_tsx and "settings.about.debug.open" in about_tsx,
        },
    }
    raw_asar = open(ASAR, "rb").read()
    needles = {
        "attr": "data-eureka-about-beta-notice",
        "zh_cn_tagline": EXPECTED["zh-cn"]["description"],
        "zh_cn_beta": EXPECTED["zh-cn"]["betaNotice"],
        "zh_tw_tagline": EXPECTED["zh-tw"]["description"],
        "zh_tw_beta": EXPECTED["zh-tw"]["betaNotice"],
        "en_tagline": EXPECTED["en-us"]["description"],
        "en_beta": EXPECTED["en-us"]["betaNotice"],
    }
    raw_scan = {}
    for k, s in needles.items():
        b = s.encode("utf-8")
        hits = [p for p, e in entries if "offset" in e and b in read_asar_entry(asar, p)]
        raw_scan[k] = {"utf8_raw_count": raw_asar.count(b), "entries": hits}
    ev["about_asar_raw_scan"] = raw_scan

    # 4. Search default free
    src_bt = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
    staged_bt = os.path.join(CS, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
    win_bt = os.path.join(DIST, "win-unpacked", "resources", "runtime", "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")
    eureka_cfg = os.path.join(CS, "src", "renderer", "src", "pages", "settings", "EurekaConfigSettings.tsx")
    cfg_text = open(eureka_cfg, "r", encoding="utf-8").read()
    bt_text = open(src_bt, "r", encoding="utf-8").read()

    def find_line(text, needle):
        for i, line in enumerate(text.splitlines(), 1):
            if needle in line:
                return {"line": i, "text": line.strip()}
        return None

    search_checks = {}
    for name, path in [("source", src_bt), ("staged", staged_bt), ("win_unpacked", win_bt)]:
        search_checks[name] = file_info(path)
        search_checks[name]["has_default_free"] = "DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER" in open(path, "r", encoding="utf-8").read()
        search_checks[name]["has_free_constant"] = 'FREE_SEARCH_PROVIDER = "free"' in open(path, "r", encoding="utf-8").read()
    search_checks["source_staged_win_equal"] = (
        search_checks["source"]["sha256"] == search_checks["staged"]["sha256"] == search_checks["win_unpacked"]["sha256"]
    )
    ev["search_default"] = {
        "source_hashes": search_checks,
        "ui": {
            "path": eureka_cfg,
            "default_search_provider_free": "searchProvider: 'free'" in cfg_text and "DEFAULT_SEARCH_FILES_INPUT" in cfg_text,
            "normalize_deepseek_else_free": "value === 'deepseek' ? 'deepseek' : 'free'" in cfg_text,
            "parse_null_default": "if (doc === null || doc === undefined)" in cfg_text and "return { input: { ...def }, warnings }" in cfg_text,
            "legacy_provider_list": "['auto', 'exa', 'parallel']" in cfg_text,
            "legacy_normalizes_free": 'normalized to free' in cfg_text,
            "read_provider_missing_fallback": "if (value === undefined) return fallback" in cfg_text,
            "load_missing_config_default": "const doc = await readJsonIfExists(searchFilesPathFor(normalizedRoot))" in cfg_text,
        },
        "kernel": {
            "free_constant_line": find_line(bt_text, "FREE_SEARCH_PROVIDER = \"free\""),
            "default_line": find_line(bt_text, "DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER"),
            "load_missing_returns_empty": "return {}" in bt_text and "SEARCH_CONFIG_REL_PATH" in bt_text,
            "resolve_default_line": find_line(bt_text, "raw = _section_search_provider_raw(cfg) or DEFAULT_SEARCH_PROVIDER"),
            "resolve_deepseek_key_gate": 'return None, "deepseek_api_key_missing"' in bt_text,
            "resolve_final_free": "return FREE_SEARCH_PROVIDER, None" in bt_text,
            "normalize_deepseek_else_free": "return FREE_SEARCH_PROVIDER" in bt_text and 'raw == "deepseek"' not in bt_text.split("def _normalize_search_provider", 1)[1].split("def ", 1)[0].replace('value.strip().lower() == "deepseek"', ''),
        },
        "templates": {
            ".eureka/config_template": sorted(os.listdir(os.path.join(ROOT, ".eureka", "config_template"))),
            "public/config_template": sorted(os.listdir(os.path.join(ROOT, "public", "config_template"))),
            "resources/runtime/templates/eureka/config": sorted(os.listdir(os.path.join(CS, "resources", "runtime", "templates", "eureka", "config"))),
            "resources/runtime/config_template_exists": os.path.exists(os.path.join(CS, "resources", "runtime", "config_template")),
            "search_and_files_json_under_cherry_studio": [],
        },
    }
    for dirpath, dirnames, filenames in os.walk(CS):
        if "search_and_files.json" in filenames:
            search_checks["search_and_files_json_under_cherry_studio"] = search_checks.get("search_and_files_json_under_cherry_studio", [])
            ev["search_default"]["templates"]["search_and_files_json_under_cherry_studio"].append(os.path.relpath(os.path.join(dirpath, "search_and_files.json"), CS))
    # only keep top-level resolved path data out of source_hashes
    ev["search_default"]["source_hashes"] = {
        k: (v if isinstance(v, dict) else v) for k, v in search_checks.items()
        if k in ("source", "staged", "win_unpacked", "source_staged_win_equal")
    }

    # 6. old archives
    h_setup = os.path.join(H_ARCHIVE, "Eureka-Agent-1.0.0-h-x64-setup.exe")
    g_setup = os.path.join(ROOT, "test_reports", "release_1_0_0_h", "dist_1.0.0-g_archive", "dist", "Eureka-Agent-1.0.0-g-x64-setup.exe")
    f_setup = os.path.join(ROOT, "test_reports", "release_1_0_0_g", "dist_1.0.0-f_archive", "dist", "Eureka-Agent-1.0.0-f-x64-setup.exe")
    ev["archives"] = {
        "h": file_info(h_setup),
        "g": file_info(g_setup),
        "f": file_info(f_setup),
    }

    # 7. Build attempts / logs / metadata
    bdir = os.path.join(ROOT, "test_reports", "release_1_0_0_i", "build")
    def scan_log(name):
        p = os.path.join(bdir, name)
        text = open(p, "rb").read().decode("utf-8", "replace")
        pats = {
            "exit_code_8": text.count("Exit code: 8") + text.count("Exit code:\r\n8") + text.count("process failed 8"),
            "mx9": text.count("-mx=9"),
            "mx5": text.count("-mx=5"),
            "mx_any": len(re.findall(r"-mx=\d+", text)),
            "cant_allocate_memory": text.count("Can't allocate required memory!"),
            "sevenza": text.count("7za.exe"),
            "building_target_nsis": len(re.findall(r"building\s+target=nsis", text)),
            "signing_signtool": text.count("signing with signtool.exe"),
            "rename_final": "to D:\\eureka_agent\\cherry-studio-v1.9\\dist\\Eureka-Agent-1.0.0-i-x64-setup.exe" in text,
            "memory_allocation_failed": len(re.findall(r"memory allocation of \d+ bytes failed", text)),
            "error_word": len(re.findall(r"\bError\b", text)),
            "exit_code_3221225477": text.count("3221225477"),
            "exit_code_3221226505": text.count("3221226505"),
            "rc_line": [ln.strip() for ln in text.splitlines() if "ELIFECYCLE" in ln or "Command failed" in ln][-5:],
        }
        # 7za failure lines (if any)
        pats["failure_excerpt"] = [ln.strip()[:400] for ln in text.splitlines() if ("7za.exe a " in ln and "-mx=" in ln) or "Can't allocate required memory" in ln or "FAILED" in ln][:8]
        return {"log": p, "bytes": os.path.getsize(p), "patterns": pats}

    metas = {}
    for n in range(1, 6):
        mp = os.path.join(bdir, f"pack_attempt{n}_meta.json")
        metas[f"attempt{n}"] = json.load(open(mp, encoding="utf-8"))
    logs = {f"attempt{n}": scan_log(f"pack_attempt{n}.log") for n in range(1, 6)}
    size_diff = setup["size"] - ev["archives"]["h"]["size"]
    ev["build"] = {
        "metas": metas,
        "logs": logs,
        "size_diff_vs_h_bytes": size_diff,
        "size_diff_pct": round(size_diff / ev["archives"]["h"]["size"] * 100, 6),
        "compression_env_code_present": False,
        "compression_env_code_path": None,
    }
    # locate app-builder-lib archive.js used
    cand = []
    nm = os.path.join(CS, "node_modules", ".pnpm")
    for dirpath, dirnames, filenames in os.walk(nm):
        if os.path.basename(dirpath).endswith("app-builder-lib") or "app-builder-lib@" in dirpath:
            f = os.path.join(dirpath, "out", "targets", "archive.js")
            if os.path.isfile(f):
                cand.append(f)
    for f in cand:
        t = open(f, "r", encoding="utf-8", errors="replace").read()
        if "ELECTRON_BUILDER_COMPRESSION_LEVEL" in t and "compute7zCompressArgs" in t:
            ev["build"]["compression_env_code_present"] = True
            ev["build"]["compression_env_code_path"] = f
            break

    # out reuse / source build provenance
    out_renderer = os.path.join(CS, "out", "renderer")
    rend_files = []
    for dp, dn, fns in os.walk(out_renderer):
        for fn in fns:
            fp = os.path.join(dp, fn)
            rend_files.append((fp, os.path.getmtime(fp), os.path.getsize(fp)))
    latest = max(t for _, t, _ in rend_files) if rend_files else 0
    threshold = datetime(2026, 12, 21, 14, 45).timestamp()
    ev["out_reuse"] = {
        "renderer_file_count": len(rend_files),
        "renderer_bytes": sum(sz for _, _, sz in rend_files),
        "renderer_latest_mtime": datetime.fromtimestamp(latest).isoformat(timespec="seconds") if latest else None,
        "renderer_files_mtime_ge_1445": sum(1 for _, t, _ in rend_files if t >= threshold),
        "renderer_top_level": sorted(os.listdir(out_renderer)),
        "out_main": file_info(disk_main_path),
        "out_preload": file_info(os.path.join(CS, "out", "preload", "index.js")),
        "out_proxy": file_info(os.path.join(CS, "out", "proxy", "index.js")),
        "attempt3_main_meta_sha": json.load(open(os.path.join(bdir, "attempt3_state.json"), encoding="utf-8")).get("out_main_index", {}).get("sha256"),
    }
    # runtime manifest (win vs staged)
    def manifest_info(p):
        with open(p, "r", encoding="utf-8") as f:
            j = json.load(f)
        return {"path": p, "size": os.path.getsize(p), "sha256": sha256_file(p),
                "generatedAt": j.get("generatedAt"), "schemaVersion": j.get("schemaVersion"),
                "platform": j.get("platform"),
                "components": {k: v.get("version") for k, v in j.get("components", {}).items()}}
    win_manifest = os.path.join(DIST, "win-unpacked", "resources", "runtime", "manifest.json")
    staged_manifest = os.path.join(CS, "resources", "runtime", "manifest.json")
    ev["runtime_manifest"] = {
        "win": manifest_info(win_manifest),
        "staged": manifest_info(staged_manifest),
    }
    ev["runtime_manifest"]["win_equals_staged_sha"] = ev["runtime_manifest"]["win"]["sha256"] == ev["runtime_manifest"]["staged"]["sha256"]

    # source mtimes in round (to compare against attempt timeline)
    def mtime(p):
        return datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds")
    source_files = [
        "package.json", "electron-builder.yml", "scripts/before-pack.js",
        "src/renderer/src/pages/settings/AboutSettings.tsx",
        "src/renderer/src/pages/settings/EurekaConfigSettings.tsx",
        "src/renderer/src/i18n/locales/zh-cn.json",
        "src/renderer/src/i18n/locales/zh-tw.json",
        "src/renderer/src/i18n/locales/en-us.json",
        "src/renderer/src/pages/settings/__tests__/AboutSettings.eureka.test.tsx",
        "src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts",
    ]
    ev["source_mtimes"] = {rel: mtime(os.path.join(CS, rel)) for rel in source_files}
    ev["source_mtimes"]["modules/模块i_EurekaProkaryon/session/builtin_tools.py"] = mtime(src_bt)
    ev["source_mtimes"]["modules/模块i_EurekaProkaryon/session/test_web_tools.py"] = mtime(os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", "test_web_tools.py"))

    # 8. docs
    docs = [
        ("about", os.path.join(ROOT, ".trae", "documents", "20261221_模块0_关于我们页定稿文案.md")),
        ("search", os.path.join(ROOT, ".trae", "documents", "20261221_模块i_搜索默认免费定稿核对.md")),
        ("version", os.path.join(ROOT, ".trae", "documents", "20261221_模块0_版本号1.0.0-i.md")),
    ]
    doc_ev = {}
    for k, p in docs:
        t = open(p, "r", encoding="utf-8").read()
        doc_ev[k] = {
            "path": p, "exists": os.path.exists(p), "size": os.path.getsize(p),
            "mtime": mtime(p),
            "has_frontmatter": t.startswith("---") and "\n---" in t[3:],
            "frontmatter_has_timestamp": "timestamp:" in t.split("---", 2)[1],
            "frontmatter_has_issue_id": "issue_id:" in t.split("---", 2)[1],
            "frontmatter_has_status": "status:" in t.split("---", 2)[1],
            "frontmatter_has_related_files": "related_files:" in t.split("---", 2)[1],
            "frontmatter_has_affected_modules": "affected_modules:" in t.split("---", 2)[1],
            "has_ch1": "第一章" in t, "has_ch2": "第二章" in t,
            "has_ch3": "第三章" in t, "has_ch4": "第四章" in t,
            "has_result_section": ("结果" in t) and ("验证" in t),
            "mentions_1_0_0_i": "1.0.0-i" in t,
        }
    ev["documents"] = doc_ev

    out_path = os.path.join(OUT_DIR, "audit_evidence.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "out": out_path,
        "setup_size": setup["size"], "setup_sha256": setup["sha256"], "is_mz": setup["is_mz"],
        "manifest_ascii": setup["manifest_ascii_hits_in_first_64mb"], "manifest_level": setup["manifest_level_hits_in_first_64mb"],
        "dist_top": [d["name"] for d in dist_top], "dist_files": len(dist_files), "dist_bytes": ev["dist"]["total_bytes"],
        "dist_forbidden_total": ev["dist"]["forbidden_total"],
        "asar_version": asar_pkg.get("version"), "pkg_equal_except_version": ev["asar"]["package_json_equal_except_version"],
        "main_equal": ev["asar"]["out_main_asar_equals_disk"],
        "locales_exact": {k: (v["description_exact"], v["betaNotice_exact"]) for k, v in locales.items()},
        "raw_scan": {k: v["utf8_raw_count"] for k, v in raw_scan.items()},
        "raw_scan_entries": {k: v["entries"] for k, v in raw_scan.items()},
        "search_equal": search_checks["source_staged_win_equal"],
        "archives": {k: v["sha256"] for k, v in ev["archives"].items()},
        "size_diff": size_diff, "size_diff_pct": ev["build"]["size_diff_pct"],
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
