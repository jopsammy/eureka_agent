import hashlib
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
DIST = CHERRY / "dist"
EVIDENCE = ROOT / "test_reports" / "release_1_0_0_b"
BUILD = EVIDENCE / "build"
OUT = EVIDENCE / "final_verify"
OUT.mkdir(parents=True, exist_ok=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def scan_tokens(path: Path, token_map: dict) -> dict:
    encoded = {tok: {enc: tok.encode(enc) for enc in encs} for tok, encs in token_map.items()}
    maxlen = max(len(b) for per in encoded.values() for b in per.values())
    found = {tok: {enc: False for enc in encs} for tok, encs in token_map.items()}
    tail = b""
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            buf = tail + chunk
            for k, per in encoded.items():
                for enc, needle in per.items():
                    if not found[k][enc] and needle in buf:
                        found[k][enc] = True
            tail = buf[-(maxlen - 1):] if maxlen > 1 else b""
    return found


def file_info(path: Path) -> dict:
    st = path.stat()
    return {
        "path": str(path),
        "exists": True,
        "size": st.st_size,
        "mtime_epoch": st.st_mtime,
        "mtime_iso_seconds": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "mtime_iso_micro": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="microseconds"),
    }


def walk_stats(directory: Path) -> dict:
    files = 0
    bytes_total = 0
    for dirpath, dirnames, filenames in os.walk(directory):
        for name in filenames:
            p = Path(dirpath) / name
            try:
                st = p.stat()
            except OSError:
                continue
            files += 1
            bytes_total += st.st_size
    return {"files": files, "bytes": bytes_total}


report = {}

# ---------- 1. Resource gate source facts ----------
rt = (CHERRY / "src/main/services/EurekaRuntimeManager.ts").read_text(encoding="utf-8")
report["resource_gate_source"] = {
    "gate_const_3072": "export const RESOURCE_GATE_MB = 3072" in rt,
    "warn_const_6144": "export const RESOURCE_WARN_MB = 6144" in rt,
    "warn_lt_gate": "if (avail < this.resourceGateMb)" in rt,
    "null_nan_fail_closed": "avail === null || !Number.isFinite(avail)" in rt,
    "warn_lt_warn": "if (avail < this.resourceWarnMb)" in rt,
    "warning_code": "code: 'resource_tight'" in rt,
    "warning_message_parts": all(s in rt for s in ["系统内存偏紧", "可继续启动", "规模化推进可能受限", "availableMemoryMb", "warnBelowMb", "blockBelowMb"]),
    "snapshot_keeps_warning": "if (op.handle.warning) handle.warning = { ...op.handle.warning }" in rt,
    "retry_new_operation": "op.handle.state === 'failed' || op.handle.state === 'blocked'" in rt and "this.ops.delete(key)" in rt,
    "apply_warning_deletes_when_clear": "if (op.handle.warning) delete op.handle.warning" in rt,
}

# ---------- 2. Tests evidence files ----------
tests = {}
for prefix in ["test_main_EurekaRuntimeManager", "test_renderer_resource_warning"]:
    so = (OUT / f"{prefix}.stdout.txt").read_text(encoding="utf-8", errors="replace")
    meta = json.loads((OUT / f"{prefix}.meta.json").read_text(encoding="utf-8"))
    tests[prefix] = {"rc": meta["rc"], "elapsed_s": meta["elapsed_s"], "stdout_tail": so.splitlines()[-12:]}
report["tests"] = tests

# ---------- 3. Installer page / preflight ----------
nsh = (CHERRY / "build/nsis-installer.nsh").read_text(encoding="utf-8")
nsh_flat = nsh.replace("$\\r$\\n", "")
main_text = "我们想做世界上最好用的Agent。愿您的事业在这个智能膨胀的时代永远坦途"
reminder_text = "本次为内测运行安装包，没有任何更新能力。内测后建议彻底卸载旧版本后，再按新版本安装。"
mem_text = "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。"
notice_texts = [
    "1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；不关闭相关工程功能不会对交付质量有所下降，但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。",
    "2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；",
    "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，最佳实践建议思考链长度使用‘默认’。包括GPT系列",
]
welcome_idx = nsh.index("!macro customWelcomePage")
welcome_end = nsh.index("!macroend", welcome_idx)
welcome_body = nsh[welcome_idx:welcome_end]
page_welcome = welcome_body.index("Page custom EurekaWelcomePageCreate")
page_notice = welcome_body.index("Page custom EurekaNoticePageCreate")
guard_idx = nsh.index("!ifndef BUILD_UNINSTALLER", nsh.index("!include nsDialogs.nsh"))
font_vars = ["EurekaUiFontHero", "EurekaUiFontAlertTitle", "EurekaUiFontNotice", "EurekaUiFontBody"]
var_lines = {}
guard_ok = True
for v in font_vars:
    line = f"Var {v}"
    idx = nsh.find(line)
    var_lines[v] = idx
    if idx < 0:
        guard_ok = False
        continue
    # find preceding !ifndef BUILD_UNINSTALLER and next !endif
    before = nsh.rfind("!ifndef BUILD_UNINSTALLER", 0, idx)
    after = nsh.find("!endif", idx)
    between = nsh[before:after] if before >= 0 and after > idx else ""
    if not (before >= 0 and after > idx and f"Var {v}" in between):
        guard_ok = False
report["installer_source"] = {
    "page_order_welcome_then_notice": page_welcome >= 0 and page_notice > page_welcome,
    "main_text_verbatim": main_text in nsh_flat,
    "reminder_text_verbatim": reminder_text in nsh_flat,
    "memory_8gb_text_verbatim": mem_text in nsh_flat,
    "three_notice_texts_verbatim": [t in nsh_flat for t in notice_texts],
    "font_vars_inside_build_uninstaller_guard": guard_ok,
    "var_lines": var_lines,
}
preflight = (CHERRY / "scripts/packaging-preflight.js").read_text(encoding="utf-8")
report["preflight_script_assertions"] = {
    "has_memory_text": "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。" in preflight,
    "has_welcome_layout_assertions": "欢迎页左右留白与分层结构" in preflight,
    "has_font_creation_assertions": "CreateFont $EurekaUiFontBody" in preflight,
    "has_clean_dist_assertions": all(
        s in preflight
        for s in [
            "旧 dist/win-unpacked 已归档（不存在）",
            "旧 dist/builder-debug.yml 已归档（不存在）",
        ]
    ),
}
pf_text = (BUILD / "preflight_before_attempt2.txt").read_text(encoding="utf-8", errors="replace")
report["preflight_before_attempt2"] = {
    "pass": len(re.findall(r"\[PASS\]", pf_text)),
    "warn": len(re.findall(r"\[WARN\]", pf_text)),
    "fail": len(re.findall(r"\[FAIL\]", pf_text)),
    "has_320_0_0": "PASS=320 WARN=0 FAIL=0" in pf_text,
}

# ---------- 4. Final package / hashes ----------
setup = DIST / "Eureka-Agent-1.0.0-b-x64-setup.exe"
top = sorted([p.name + ("/" if p.is_dir() else "") for p in DIST.iterdir()])
report["dist_top"] = top
report["dist_top_exact"] = sorted(["Eureka-Agent-1.0.0-b-x64-setup.exe", "builder-debug.yml", "win-unpacked/"]) == top
report["dist_residue"] = {
    "any_1_0_0_a_top": [n for n in top if "1.0.0-a" in n or "1_0_0_a" in n],
    "any_nsis_7z": [n for n in top if n.endswith(".7z")],
    "any_uninstaller_exe": [n for n in top if "__uninstaller" in n],
    "any_space_setup": [n for n in top if n.startswith("Eureka Agent-")],
}
info = file_info(setup)
info["sha256"] = sha256(setup)
with setup.open("rb") as f:
    magic = f.read(2)
info["pe_mz"] = magic == b"MZ"
info["magic_hex"] = magic.hex()
ps_cmd = (
    "$v=(Get-Item -LiteralPath '" + str(setup) + "').VersionInfo; "
    "[pscustomobject]@{FileVersion=$v.FileVersion;ProductVersion=$v.ProductVersion;ProductName=$v.ProductName;CompanyName=$v.CompanyName;FileDescription=$v.FileDescription} | ConvertTo-Json -Compress"
)
try:
    pw = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_cmd],
        capture_output=True,
        timeout=30,
        creationflags=0x08000000,
    )
    info["version_info_raw"] = pw.stdout.decode("utf-8", "replace").strip()
    try:
        info["version_info"] = json.loads(info["version_info_raw"])
    except Exception:
        info["version_info"] = None
    info["version_info_rc"] = pw.returncode
except Exception as exc:
    info["version_info_error"] = str(exc)
report["setup"] = info

unpacked = DIST / "win-unpacked"
report["win_unpacked_stats"] = walk_stats(unpacked)
report["win_unpacked_matches_expected"] = report["win_unpacked_stats"] == {"files": 2308, "bytes": 2420546668}

# app.asar / out/main
asar = unpacked / "resources" / "app.asar"
asar_tokens = scan_tokens(
    asar,
    {
        "resource_tight": ["utf-8"],
        "model_context_overflow": ["utf-8"],
        "系统内存偏紧": ["utf-8", "utf-16-le"],
        "EUREKA_SPAWN_UNSUPPORTED_PACKAGED": ["utf-8"],
    },
)
report["app_asar"] = {
    **file_info(asar),
    "sha256": sha256(asar),
    "tokens": asar_tokens,
}
out_main = CHERRY / "out" / "main" / "index.js"
out_tokens = scan_tokens(
    out_main,
    {
        "resource_tight": ["utf-8"],
        "model_context_overflow": ["utf-8"],
        "系统内存偏紧": ["utf-8", "utf-16-le"],
    },
)
report["out_main_index"] = {**file_info(out_main), "sha256": sha256(out_main), "tokens": out_tokens}

# provider contract source + win
src_pc = ROOT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
win_pc = unpacked / "resources" / "runtime" / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
pc_report = {}
for label, path in [("source", src_pc), ("win_unpacked", win_pc)]:
    d = json.loads(path.read_text(encoding="utf-8"))
    ctx = d.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
    pc_report[label] = {**file_info(path), "sha256": sha256(path), "deepseek_flash_context": ctx}
all_pc = []
for dirpath, dirnames, filenames in os.walk(unpacked / "resources"):
    for name in filenames:
        if name == "provider_contract.json":
            all_pc.append(str((Path(dirpath) / name).relative_to(unpacked)))
pc_report["win_unpacked_provider_contract_paths"] = all_pc
report["provider_contract"] = pc_report

# TUI
tui = unpacked / "resources" / "eureka-tui" / "eureka-tui.exe"
report["tui_exe"] = {**file_info(tui), "sha256": sha256(tui)}

# git/tmp/KEEP.txt
keep_candidates = list((unpacked / "resources").rglob("KEEP.txt"))
keep = [p for p in keep_candidates if p.parent.name == "tmp" and p.parent.parent.name == "git"]
report["keep_txt"] = {
    "paths": [str(p.relative_to(unpacked)) for p in keep],
    "items": [
        {
            **file_info(p),
            "sha256": sha256(p),
            "content": p.read_text(encoding="utf-8", errors="replace"),
            "parent_is_git_tmp": p.parent == unpacked / "resources" / "runtime" / "git" / "tmp",
        }
        for p in keep
    ],
}

# manifest
manifest = unpacked / "resources" / "runtime" / "manifest.json"
md = json.loads(manifest.read_text(encoding="utf-8"))
mm = md.get("modulesMirror", {})
report["manifest"] = {
    **file_info(manifest),
    "sha256": sha256(manifest),
    "generatedAt": md.get("generatedAt"),
    "moduleCount": mm.get("moduleCount"),
    "totalFiles": mm.get("totalFiles"),
    "totalBytes": mm.get("totalBytes"),
    "modules_len": len(mm.get("modules", [])),
}

# pollution scan in win-unpacked
test_ctx = []
pycache_dirs = []
pyc_files = []
for dirpath, dirnames, filenames in os.walk(unpacked):
    rel = str(Path(dirpath).relative_to(unpacked))
    for dn in dirnames:
        if dn == "__pycache__":
            pycache_dirs.append(str(Path(rel) / dn))
    for fn in filenames:
        if fn.startswith("test_context_") and fn.endswith(".py"):
            test_ctx.append(str(Path(rel) / fn))
        if fn.endswith((".pyc", ".pyo")):
            pyc_files.append(str(Path(rel) / fn))
report["pollution_scan_win_unpacked"] = {
    "test_context_py": test_ctx,
    "pycache_dirs": pycache_dirs,
    "pyc_pyo_files": pyc_files,
    "all_zero": len(test_ctx) == 0 and len(pycache_dirs) == 0 and len(pyc_files) == 0,
}

# openapi spec
openapi = CHERRY / "src/main/apiServer/generated/openapi-spec.json"
report["openapi_spec"] = {**file_info(openapi), "sha256": sha256(openapi)}

# pack log / meta
log_text = (BUILD / "pack_attempt2.log").read_text(encoding="utf-8", errors="replace")
log_lines = log_text.splitlines()
patterns = {
    "warning 6000": "warning 6000",
    "warning 6001": "warning 6001",
    "Error": "Error",
    "ERR_ELECTRON": "ERR_ELECTRON",
    "ELIFECYCLE": "ELIFECYCLE",
    "Exit code": "Exit code",
    "failedTask": "failedTask",
    "⨯": "⨯",
}
hits = {k: sum(1 for l in log_lines if v.lower() in l.lower()) for k, v in patterns.items()}
report["pack_log_scan"] = {
    "lines": len(log_lines),
    "hits": hits,
    "zero_error_markers": all(v == 0 for v in hits.values()),
    "building_target_nsis": [l for l in log_lines if "target=nsis" in l],
    "signing_uninstaller": [l for l in log_lines if "__uninstaller.exe" in l],
    "signing_setup": [l for l in log_lines if "setup.exe" in l and "signing" in l.lower()],
    "artifact_completed": [l for l in log_lines if "artifact build completed" in l],
    "rename_file": [l for l in log_lines if "rename file" in l],
}
meta_path = BUILD / "pack_attempt2_meta.json"
report["pack_meta_attempt2"] = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else None

# archives
a_dir = EVIDENCE / "dist_1.0.0-a_archive"
f_dir = EVIDENCE / "dist_failed_attempt1_fontvars"
a_setup = a_dir / "Eureka-Agent-1.0.0-a-x64-setup.exe"
report["archives"] = {
    "archive_1_0_0_a_exists": a_dir.is_dir(),
    "archive_1_0_0_a_top": sorted([p.name + ("/" if p.is_dir() else "") for p in a_dir.iterdir()]) if a_dir.is_dir() else [],
    "archive_1_0_0_a_setup_exists": a_setup.exists(),
    "archive_1_0_0_a_setup": {**file_info(a_setup), "sha256": sha256(a_setup)} if a_setup.exists() else None,
    "failed_attempt1_archive_exists": f_dir.is_dir(),
    "failed_attempt1_archive_top": sorted([p.name + ("/" if p.is_dir() else "") for p in f_dir.iterdir()]) if f_dir.is_dir() else [],
}

# package version
pkg = json.loads((CHERRY / "package.json").read_text(encoding="utf-8"))
report["package_version"] = pkg.get("version")

(OUT / "evidence.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
