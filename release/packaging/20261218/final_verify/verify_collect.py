from __future__ import annotations

import datetime as dt
import hashlib
import json
import mmap
import re
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
DIST = CHERRY / "dist"
WIN = DIST / "win-unpacked"
RES = WIN / "resources"
RUNTIME = RES / "runtime"
STAGED_RES = CHERRY / "resources"
STAGED_RUNTIME = STAGED_RES / "runtime"
ATTEMPT3 = ROOT / "test_reports" / "packaging_run_20261218" / "attempt3"
OUT_DIR = ROOT / "test_reports" / "packaging_run_20261218" / "final_verify"

EXPECTED_SETUP_NAME = "Eureka-Agent-1.0.0-a-x64-setup.exe"
EXPECTED_SETUP_SIZE = 806_492_200
EXPECTED_SETUP_MTIME = "2026-12-19T13:34:59"
EXPECTED_SETUP_SHA = "e2035d0accacbcaf3f7391c321c1dc9164d05685abc05704b0703928ed119760"
EXPECTED_PROVIDER_SHA = "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155"
EXPECTED_TUI_SIZE = 2_949_632
EXPECTED_TUI_SHA = "571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb"
EXPECTED_ASAR_SIZE = 224_095_580
EXPECTED_KEEP_SHA_PREFIX = "2281ce56"
EXPECTED_KEEP_SHA_SUFFIX = "a7f373"


def sha256_file(path: Path, chunk_size: int = 4 * 1024 * 1024) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk_size)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def iso_mtime(path: Path) -> str | None:
    if not path.exists():
        return None
    return dt.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%dT%H:%M:%S")


def info(path: Path, hash_it: bool = True) -> dict:
    out = {
        "path": str(path),
        "exists": path.exists(),
    }
    if not path.exists():
        return out
    st = path.stat()
    out.update(
        {
            "is_file": path.is_file(),
            "is_dir": path.is_dir(),
            "size": st.st_size if path.is_file() else None,
            "mtime": iso_mtime(path),
        }
    )
    if hash_it and path.is_file():
        out["sha256"] = sha256_file(path)
    return out


def find_key(obj, target, path=""):
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            here = f"{path}/{k}" if path else k
            if k == target:
                hits.append({"json_path": here, "value": v})
            hits.extend(find_key(v, target, here))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(find_key(v, target, f"{path}[{i}]"))
    return hits


def scan_bytes_count(path: Path, needle: bytes) -> dict:
    if not path.is_file():
        return {"count": 0, "first_offset": None, "found": False}
    count = 0
    first = None
    with path.open("rb") as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            pos = 0
            while True:
                idx = mm.find(needle, pos)
                if idx < 0:
                    break
                if first is None:
                    first = idx
                count += 1
                pos = idx + len(needle)
    return {"count": count, "first_offset": first, "found": count > 0}


def main() -> None:
    ev = {}

    top_entries = []
    if DIST.is_dir():
        for p in sorted(DIST.iterdir(), key=lambda x: x.name.lower()):
            entry = {
                "name": p.name,
                "type": "dir" if p.is_dir() else "file",
            }
            if p.is_file():
                entry["size"] = p.stat().st_size
                entry["mtime"] = iso_mtime(p)
            else:
                entry["mtime"] = iso_mtime(p)
            top_entries.append(entry)
    top_names = [x["name"] for x in top_entries]
    setup = DIST / EXPECTED_SETUP_NAME
    setup_info = info(setup)
    if setup.is_file():
        with setup.open("rb") as f:
            magic = f.read(2).hex().upper()
        setup_info["magic_hex"] = magic
        setup_info["magic_mz"] = magic == "4D5A"
        setup_info["size_gt_700mb"] = setup.stat().st_size > 700 * 1024 * 1024
    ev["dist"] = {
        "top_entries": top_entries,
        "top_names": top_names,
        "top_exact_expected": len(top_names) == 3
        and sorted(top_names)
        == sorted(
            [
                "Eureka-Agent-1.0.0-a-x64-setup.exe",
                "builder-debug.yml",
                "win-unpacked",
            ]
        ),
        "setup": setup_info,
        "setup_expected": {
            "name": EXPECTED_SETUP_NAME,
            "size": EXPECTED_SETUP_SIZE,
            "mtime": EXPECTED_SETUP_MTIME,
            "sha256": EXPECTED_SETUP_SHA,
        },
        "setup_matches_expected": {
            "name": setup.name == EXPECTED_SETUP_NAME if setup.exists() else False,
            "size": setup_info.get("size") == EXPECTED_SETUP_SIZE,
            "mtime": setup_info.get("mtime") == EXPECTED_SETUP_MTIME,
            "sha256": setup_info.get("sha256") == EXPECTED_SETUP_SHA,
            "magic_mz": setup_info.get("magic_mz") is True,
            "size_gt_700mb": setup_info.get("size_gt_700mb") is True,
        },
    }

    log_path = ATTEMPT3 / "pack.log"
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    log_lines = log_text.splitlines()
    warn_lines = [
        {"line": i + 1, "text": l}
        for i, l in enumerate(log_lines)
        if re.search(r"\bwarn(?:ing)?\b", l, re.I)
    ]
    build_target = [
        {"line": i + 1, "text": l}
        for i, l in enumerate(log_lines)
        if re.search(r"building\s+target=nsis", l)
    ]
    error_lines = [
        {"line": i + 1, "text": l}
        for i, l in enumerate(log_lines)
        if re.search(r"\berror\b", l, re.I) or re.search(r"\bfailed\b", l, re.I)
    ]
    rc_lines = [
        {"line": i + 1, "text": l}
        for i, l in enumerate(log_lines)
        if re.match(r"^# rc:\s*0\s*$", l)
    ]
    meta = json.loads((ATTEMPT3 / "pack_meta.json").read_text(encoding="utf-8"))
    preflight_path = ATTEMPT3 / "preflight_before.txt"
    preflight_text = (
        preflight_path.read_text(encoding="utf-8", errors="replace")
        if preflight_path.is_file()
        else ""
    )
    preflight_lines = preflight_text.splitlines()
    pf_summary = []
    for i, l in enumerate(preflight_lines):
        m = re.search(r"PASS=(\d+)\s+WARN=(\d+)\s+FAIL=(\d+)", l)
        if m:
            pf_summary.append(
                {
                    "line": i + 1,
                    "text": l,
                    "PASS": int(m.group(1)),
                    "WARN": int(m.group(2)),
                    "FAIL": int(m.group(3)),
                }
            )
    pf_fail_lines = [
        {"line": i + 1, "text": l}
        for i, l in enumerate(preflight_lines)
        if "[FAIL]" in l or " FAIL " in l
    ]
    pf_relevant = []
    for i, l in enumerate(preflight_lines):
        if (
            "INSTALL_REGISTRY_KEY" in l
            or "provider \u5951\u7ea6\u79cd\u5b50" in l
            or "provider_contract" in l
            or ("git/tmp" in l and ("PASS" in l or "runtime" in l))
        ):
            pf_relevant.append({"line": i + 1, "text": l})
    ev["pack_log"] = {
        "path": str(log_path),
        "bytes": log_path.stat().st_size if log_path.is_file() else None,
        "mtime": iso_mtime(log_path),
        "line_count": len(log_lines),
        "rc_0_line": rc_lines,
        "timed_out_false": any(re.match(r"^# timed_out:\s*False\s*$", l) for l in log_lines),
        "elapsed_end_lines": log_lines[-5:],
        "building_target_nsis": build_target,
        "warning_6000_count": sum(1 for l in log_lines if "warning 6000" in l.lower()),
        "error_colon_count": sum(1 for l in log_lines if "Error:" in l),
        "cross_mark_count": sum(1 for l in log_lines if "\u2a2f" in l or "\u2716" in l),
        "exit_code_1_count": sum(1 for l in log_lines if "Exit code: 1" in l),
        "broad_error_or_failed_count": len(error_lines),
        "broad_error_or_failed_lines": error_lines,
        "warning_lines": warn_lines,
        "renamed_artifact_line": [
            {"line": i + 1, "text": l}
            for i, l in enumerate(log_lines)
            if "rename file" in l and EXPECTED_SETUP_NAME in l
        ],
    }
    ev["pack_meta"] = meta
    ev["preflight_before"] = {
        "path": str(preflight_path),
        "summary": pf_summary,
        "fail_lines": pf_fail_lines,
        "relevant_lines": pf_relevant,
        "rc_0": any(re.match(r"^# rc:\s*0\s*$", l) for l in preflight_lines[:10]),
    }

    nsh_path = CHERRY / "build" / "nsis-installer.nsh"
    nsh_text = nsh_path.read_text(encoding="utf-8", errors="replace") if nsh_path.is_file() else ""
    nsh_lines = nsh_text.splitlines()
    ifndef_line = next(
        (i + 1 for i, l in enumerate(nsh_lines) if "!ifndef INSTALL_REGISTRY_KEY" in l), None
    )
    define_line = next(
        (
            i + 1
            for i, l in enumerate(nsh_lines)
            if '!define INSTALL_REGISTRY_KEY "Software\\${APP_GUID}"' in l
        ),
        None,
    )
    first_use_line = next(
        (
            i + 1
            for i, l in enumerate(nsh_lines)
            if "${INSTALL_REGISTRY_KEY}" in l
        ),
        None,
    )
    js_path = CHERRY / "scripts" / "packaging-preflight.js"
    js_lines = js_path.read_text(encoding="utf-8", errors="replace").splitlines() if js_path.is_file() else []
    js_relevant = []
    for i, l in enumerate(js_lines):
        if (
            "INSTALL_REGISTRY_KEY" in l
            or "PROVIDER_CONTRACT_REL" in l
            or "provider_contract.json" in l
            or "git/tmp" in l
            or "KEEP.txt" in l
        ):
            js_relevant.append({"line": i + 1, "text": l})
    ev["nsis_and_preflight_assertions"] = {
        "nsis_path": str(nsh_path),
        "nsh_ifndef_line": ifndef_line,
        "nsh_define_line": define_line,
        "nsh_first_use_line": first_use_line,
        "nsh_ifndef_present": ifndef_line is not None,
        "nsh_define_present": define_line is not None,
        "nsh_order_ifndef_define_use": (
            ifndef_line is not None
            and define_line is not None
            and first_use_line is not None
            and ifndef_line < define_line < first_use_line
        ),
        "nsis_head_lines_24_31": [
            {"line": i, "text": nsh_lines[i - 1]} for i in range(24, min(32, len(nsh_lines) + 1))
        ],
        "preflight_js_path": str(js_path),
        "preflight_js_relevant_lines": js_relevant,
        "preflight_js_has_ifndef_assertion": any(
            "indexOf('!ifndef INSTALL_REGISTRY_KEY')" in l or 'indexOf("!ifndef INSTALL_REGISTRY_KEY")' in l
            for l in js_lines
        ),
        "preflight_js_has_define_assertion": any(
            "defineToken" in l or "!define INSTALL_REGISTRY_KEY" in l for l in js_lines
        ),
        "preflight_js_has_provider_assertion": any(
            "PROVIDER_CONTRACT_REL" in l for l in js_lines
        )
        and any(
            "assertRuntimeBundle" in l and "provider_contract.json" in l
            for l in js_lines
        ),
        "preflight_js_has_git_tmp_assertion": any("git/tmp" in l for l in js_lines),
    }

    provider_name = "provider_contract.json"
    provider_rel = (
        Path("runtime")
        / "modules"
        / "\u6a21\u5757i_EurekaProkaryon"
        / "contracts"
        / provider_name
    )
    provider_win = RES / provider_rel
    provider_staged = STAGED_RES / provider_rel
    provider_source = (
        ROOT
        / "modules"
        / "\u6a21\u5757i_EurekaProkaryon"
        / "contracts"
        / provider_name
    )
    provider_files = {}
    for label, p in [
        ("source", provider_source),
        ("staged", provider_staged),
        ("win_unpacked", provider_win),
    ]:
        d = info(p)
        context_found = []
        if p.is_file():
            try:
                parsed = json.loads(p.read_text(encoding="utf-8"))
                for hit in find_key(parsed, "deepseek-flash"):
                    snippet = hit["value"]
                    ctx = None
                    if isinstance(snippet, dict) and isinstance(snippet.get("limit"), dict):
                        ctx = snippet["limit"].get("context")
                    context_found.append(
                        {
                            "json_path": hit["json_path"],
                            "limit_context": ctx,
                            "snippet_keys": list(snippet.keys()) if isinstance(snippet, dict) else None,
                        }
                    )
            except Exception as e:  # noqa: BLE001
                context_found.append({"parse_error": repr(e)})
        provider_files[label] = {**d, "deepseek_flash_hits": context_found}
    win_provider_matches = []
    if RES.is_dir():
        for p in RES.rglob(provider_name):
            if p.is_file():
                win_provider_matches.append(
                    {"rel": str(p.relative_to(RES)), **info(p)}
                )
    ev["provider_contract"] = {
        "files": provider_files,
        "win_name_matches": win_provider_matches,
        "win_name_match_count": len(win_provider_matches),
        "expected_sha256": EXPECTED_PROVIDER_SHA,
        "checks": {
            "win_sha_matches": provider_files["win_unpacked"].get("sha256") == EXPECTED_PROVIDER_SHA,
            "source_sha_matches": provider_files["source"].get("sha256") == EXPECTED_PROVIDER_SHA,
            "source_eq_win": provider_files["source"].get("sha256")
            == provider_files["win_unpacked"].get("sha256"),
            "win_context_1000000": any(
                h.get("limit_context") == 1_000_000
                for h in provider_files["win_unpacked"].get("deepseek_flash_hits", [])
            ),
            "source_context_1000000": any(
                h.get("limit_context") == 1_000_000
                for h in provider_files["source"].get("deepseek_flash_hits", [])
            ),
            "unique_in_win_resources": len(win_provider_matches) == 1,
        },
    }

    keep_win = RUNTIME / "git" / "tmp" / "KEEP.txt"
    keep_staged = STAGED_RUNTIME / "git" / "tmp" / "KEEP.txt"
    keep_win_info = info(keep_win)
    keep_staged_info = info(keep_staged)
    for obj, p in [(keep_win_info, keep_win), (keep_staged_info, keep_staged)]:
        if p.is_file():
            raw = p.read_bytes()
            try:
                obj["text"] = raw.decode("utf-8")
            except UnicodeDecodeError:
                obj["text"] = raw.decode("utf-8", errors="replace")
    ev["keep_txt"] = {
        "win_dir_is_dir": (RUNTIME / "git" / "tmp").is_dir(),
        "win": keep_win_info,
        "staged": keep_staged_info,
        "checks": {
            "win_exists": keep_win.is_file(),
            "size_47": keep_win_info.get("size") == 47,
            "win_sha_eq_staged": keep_win_info.get("sha256") == keep_staged_info.get("sha256"),
            "sha_prefix_ok": str(keep_win_info.get("sha256", "")).startswith(
                EXPECTED_KEEP_SHA_PREFIX
            ),
            "sha_suffix_ok": str(keep_win_info.get("sha256", "")).endswith(
                EXPECTED_KEEP_SHA_SUFFIX
            ),
            "content_marker_ok": "MSYS/Git Bash /tmp \u76ee\u5f55\u5360\u4f4d"
            in keep_win_info.get("text", ""),
        },
    }

    git_key_rels = [
        "cmd/git.exe",
        "usr/bin/bash.exe",
        "usr/bin/sh.exe",
        "usr/bin/msys-2.0.dll",
    ]
    git_key = {}
    for rel in git_key_rels:
        d = info(RUNTIME / "git" / rel)
        d["exists"] = d.get("exists", False)
        git_key[rel] = d
    ev["runtime_git_key_files"] = {
        "files": git_key,
        "all_exist": all(x.get("exists") for x in git_key.values()),
        "bash_eq_sh": git_key["usr/bin/bash.exe"].get("sha256")
        == git_key["usr/bin/sh.exe"].get("sha256"),
        "git_dir_entries": sorted(
            [p.name for p in (RUNTIME / "git").iterdir()] if (RUNTIME / "git").is_dir() else []
        ),
        "git_tmp_entries": sorted(
            [p.name for p in (RUNTIME / "git" / "tmp").iterdir()]
            if (RUNTIME / "git" / "tmp").is_dir()
            else []
        ),
    }

    tui_win = RES / "eureka-tui" / "eureka-tui.exe"
    tui_source = (
        ROOT
        / "modules"
        / "\u6a21\u575716_TUI\u7ec8\u7aef\u9762"
        / "target"
        / "release"
        / "eureka-tui.exe"
    )
    tui_staged = STAGED_RES / "eureka-tui" / "eureka-tui.exe"
    tui_win_info = info(tui_win)
    tui_source_info = info(tui_source)
    tui_staged_info = info(tui_staged)
    ev["tui_exe"] = {
        "win": tui_win_info,
        "source": tui_source_info,
        "staged": tui_staged_info,
        "checks": {
            "size_matches": tui_win_info.get("size") == EXPECTED_TUI_SIZE,
            "sha_matches": tui_win_info.get("sha256") == EXPECTED_TUI_SHA,
            "source_eq_win": tui_source_info.get("sha256") == tui_win_info.get("sha256"),
            "staged_eq_win": tui_staged_info.get("sha256") == tui_win_info.get("sha256"),
        },
    }

    asar = RES / "app.asar"
    asar_info = info(asar)
    asar_scan = scan_bytes_count(asar, b"model_context_overflow")
    ev["app_asar"] = {
        **asar_info,
        "expected_size": EXPECTED_ASAR_SIZE,
        "checks": {
            "size_matches": asar_info.get("size") == EXPECTED_ASAR_SIZE,
            "sha_prefix_cef3f21c": str(asar_info.get("sha256", "")).startswith("cef3f21c"),
            "sha_suffix_cd68": str(asar_info.get("sha256", "")).endswith("cd68"),
        },
        "raw_byte_scan": asar_scan,
    }

    session_dir_win = (
        RUNTIME / "modules" / "\u6a21\u5757i_EurekaProkaryon" / "session"
    )
    session_dir_src = ROOT / "modules" / "\u6a21\u5757i_EurekaProkaryon" / "session"
    session_names = ["execution.py", "model_runner.py", "provider_runner_pool.py"]
    session_files = {}
    for name in session_names:
        src = info(session_dir_src / name)
        win = info(session_dir_win / name)
        session_files[name] = {
            "source": src,
            "win_unpacked": win,
            "source_eq_win": src.get("sha256") == win.get("sha256"),
        }
    exec_win = session_dir_win / "execution.py"
    markers = ["last_prompt_tokens", "MAX_AUTO_COMPACTION_PER_TURN", "model_context_overflow"]
    exec_markers = {}
    if exec_win.is_file():
        txt = exec_win.read_text(encoding="utf-8", errors="replace")
        for marker in markers:
            exec_markers[marker] = txt.count(marker)
    ev["session_three_files"] = {
        "files": session_files,
        "execution_marker_counts": exec_markers,
        "all_source_eq_win": all(x["source_eq_win"] for x in session_files.values()),
        "all_markers_present": all(v > 0 for v in exec_markers.values()),
    }

    forbidden = {
        "test_context_files": [],
        "pycache_dirs": [],
        "pyc_files": [],
    }
    win_module_dirs = []
    win_module_total_files = 0
    if RES.is_dir():
        for p in RES.rglob("*"):
            if p.is_dir():
                if p.name == "__pycache__":
                    forbidden["pycache_dirs"].append(str(p.relative_to(RES)))
            elif p.is_file():
                if re.match(r"^test_context_.*\.py$", p.name):
                    forbidden["test_context_files"].append(str(p.relative_to(RES)))
                if p.suffix.lower() in (".pyc", ".pyo"):
                    forbidden["pyc_files"].append(str(p.relative_to(RES)))
    win_modules_root = RUNTIME / "modules"
    staged_modules_root = STAGED_RUNTIME / "modules"
    if win_modules_root.is_dir():
        for d in sorted([p for p in win_modules_root.iterdir() if p.is_dir()]):
            cnt = sum(1 for f in d.rglob("*") if f.is_file())
            win_module_dirs.append({"name": d.name, "files": cnt})
            win_module_total_files += cnt
    missing_from_staged = []
    if staged_modules_root.is_dir():
        staged_rel = sorted(
            str(p.relative_to(staged_modules_root))
            for p in staged_modules_root.rglob("*")
            if p.is_file()
        )
        win_rel = sorted(
            str(p.relative_to(win_modules_root))
            for p in win_modules_root.rglob("*")
            if p.is_file()
        ) if win_modules_root.is_dir() else []
        missing_from_staged = sorted(set(staged_rel) - set(win_rel))
    ev["forbidden_runtime_artifacts"] = {
        **forbidden,
        "checks": {
            "test_context_zero": len(forbidden["test_context_files"]) == 0,
            "pycache_zero": len(forbidden["pycache_dirs"]) == 0,
            "pyc_zero": len(forbidden["pyc_files"]) == 0,
        },
    }
    ev["runtime_module_tree"] = {
        "win_dir_count": len(win_module_dirs),
        "win_file_count": win_module_total_files,
        "win_dirs": win_module_dirs,
        "missing_from_staged_count": len(missing_from_staged),
        "missing_from_staged": missing_from_staged,
        "missing_all_dot_gitkeep": all(x.endswith(".gitkeep") for x in missing_from_staged),
    }

    manifest_path = RUNTIME / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    mm = manifest.get("modulesMirror", {})
    mods = mm.get("modules", []) if isinstance(mm, dict) else []
    ev["runtime_manifest"] = {
        "path": str(manifest_path),
        "exists": manifest_path.is_file(),
        "top_keys": list(manifest.keys()) if isinstance(manifest, dict) else None,
        "generatedAt": manifest.get("generatedAt"),
        "modulesMirror": {
            "mode": mm.get("mode") if isinstance(mm, dict) else None,
            "moduleCount": mm.get("moduleCount") if isinstance(mm, dict) else None,
            "totalFiles": mm.get("totalFiles") if isinstance(mm, dict) else None,
            "totalBytes": mm.get("totalBytes") if isinstance(mm, dict) else None,
            "len_modules": len(mods),
            "sum_files": sum(m.get("files", 0) for m in mods if isinstance(m, dict)),
            "sum_size": sum(m.get("size", 0) for m in mods if isinstance(m, dict)),
        },
        "checks": {
            "moduleCount_20": mm.get("moduleCount") == 20,
            "totalFiles_784": mm.get("totalFiles") == 784,
            "len_modules_20": len(mods) == 20,
            "sum_files_784": sum(m.get("files", 0) for m in mods if isinstance(m, dict))
            == 784,
        },
    }

    out_main = CHERRY / "out" / "main" / "index.js"
    out_main_info = info(out_main)
    openapi = CHERRY / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json"
    openapi_info = info(openapi)
    evidence_path = ATTEMPT3 / "postpack_evidence.json"
    prior = json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.is_file() else {}
    prior_out = prior.get("out_main_index", {})
    prior_openapi = prior.get("openapi_spec", {})
    ev["build_outputs"] = {
        "out_main_index": {
            **out_main_info,
            "prior_attempt3": {
                "size": prior_out.get("size"),
                "mtime": prior_out.get("mtime"),
                "sha256": prior_out.get("sha256"),
            },
            "matches_prior_attempt3": (
                out_main_info.get("size") == prior_out.get("size")
                and out_main_info.get("sha256") == prior_out.get("sha256")
            ),
        },
        "openapi_spec": {
            **openapi_info,
            "prior_attempt3": {
                "size": prior_openapi.get("size"),
                "mtime": prior_openapi.get("mtime"),
                "sha256": prior_openapi.get("sha256"),
                "before_sha256": prior_openapi.get("before_sha256"),
            },
            "unchanged_vs_before": (
                openapi_info.get("sha256") == prior_openapi.get("before_sha256")
                and prior_openapi.get("before_sha256") == prior_openapi.get("sha256")
            ),
            "matches_prior_attempt3": openapi_info.get("sha256")
            == prior_openapi.get("sha256"),
        },
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "evidence.json"
    out_path.write_text(
        json.dumps(ev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"written": str(out_path), "bytes": out_path.stat().st_size}))


if __name__ == "__main__":
    main()
