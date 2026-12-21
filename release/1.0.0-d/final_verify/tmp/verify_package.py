import hashlib, json, os, re, struct, sys, time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
FV = ROOT / "test_reports" / "release_1_0_0_d" / "final_verify"
DIST = ROOT / "cherry-studio-v1.9" / "dist"
WIN = DIST / "win-unpacked"
RUNTIME = WIN / "resources" / "runtime"
MOD0 = RUNTIME / "modules" / "模块0_核适配层"
SRC0 = ROOT / "modules" / "模块0_核适配层"
SETUP = DIST / "Eureka-Agent-1.0.0-d-x64-setup.exe"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def file_entry(p):
    st = os.stat(p)
    return {"path": str(p), "size": st.st_size, "mtime": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(st.st_mtime)), "sha256": sha256(p)}

out = {}

# 1. dist / setup
top = sorted([x.name for x in DIST.iterdir()], key=lambda s: s.lower())
out["dist_top"] = top
dist_files = [p for p in DIST.rglob("*") if p.is_file()]
out["dist_file_count"] = len(dist_files)
out["dist_total_bytes"] = sum(p.stat().st_size for p in dist_files)
out["setup"] = file_entry(SETUP)
with open(SETUP, "rb") as f:
    head = f.read(2)
out["setup_mz"] = head == b"MZ"
# raw manifest scan
needles = [b"requireAdministrator", b'level="requireAdministrator"', b"asInvoker"]
counts = {}
with open(SETUP, "rb") as f:
    data = f.read()
for n in needles:
    counts[n.decode()] = data.count(n)
out["setup_raw_manifest_counts"] = counts
# UTF-16LE check
out["setup_raw_utf16_requireAdministrator"] = data.count("requireAdministrator".encode("utf-16le")) > 0
# 8GB raw text check
for s in ["系统最小内存建议为 8GB", "8GB"]:
    out[f"setup_raw_{s}"] = data.count(s.encode("utf-8"))
out["setup_raw_8GB_utf16le"] = data.count("8GB".encode("utf-16le"))
del data

# archive c
arch = ROOT / "test_reports" / "release_1_0_0_d" / "dist_1.0.0-c_archive"
csetup = arch / "Eureka-Agent-1.0.0-c-x64-setup.exe"
out["archive_c_setup"] = file_entry(csetup)
out["archive_c_top"] = sorted([x.name for x in arch.iterdir()], key=lambda s: s.lower()) if arch.exists() else None
out["archive_c_file_count"] = sum(1 for p in arch.rglob("*") if p.is_file()) if arch.exists() else None
out["package_json_version"] = json.loads((ROOT / "cherry-studio-v1.9" / "package.json").read_text(encoding="utf-8"))["version"]

# 2. six fixed files
names = ["kernel_guardian.py", "u0_kernel_standalone.py", "f34_hang_guard.py",
         "f34_hang_guard_standalone.py", "f34_eureka_guard_standalone.py", "u0_aux_guardian.py"]
mods = {}
for n in names:
    w = MOD0 / n
    s = SRC0 / n
    we = file_entry(w)
    se = file_entry(s)
    mods[n] = {"win": we, "src": se, "match": we["sha256"] == se["sha256"] and we["size"] == se["size"]}
out["modules6"] = mods

# text checks
kg = (MOD0 / "kernel_guardian.py").read_text(encoding="utf-8", errors="replace")
uk = (MOD0 / "u0_kernel_standalone.py").read_text(encoding="utf-8", errors="replace")
f34 = (MOD0 / "f34_hang_guard.py").read_text(encoding="utf-8", errors="replace")
f34s = (MOD0 / "f34_hang_guard_standalone.py").read_text(encoding="utf-8", errors="replace")
f34e = (MOD0 / "f34_eureka_guard_standalone.py").read_text(encoding="utf-8", errors="replace")
aux = (MOD0 / "u0_aux_guardian.py").read_text(encoding="utf-8", errors="replace")
checks = {
    "kg_MIN_AVAIL_MB_3072": bool(re.search(r"^MIN_AVAIL_MB\s*=\s*3072\b", kg, re.M)),
    "kg_MIN_SPAWN_AVAIL_MB_3072": bool(re.search(r"^MIN_SPAWN_AVAIL_MB\s*=\s*3072\b", kg, re.M)),
    "kg_RESOURCE_WARN_MB_6144": bool(re.search(r"^RESOURCE_WARN_MB\s*=\s*6144\b", kg, re.M)),
    "kg_RESOURCE_POLICY_VERSION_2": bool(re.search(r"^RESOURCE_POLICY_VERSION\s*=\s*2\b", kg, re.M)),
    "uk_replace_stale_policy": "--replace-stale-policy" in uk,
    "uk_legacy_guard_stop_failed": "legacy_guard_stop_failed" in uk,
    "f34_DEFAULT_MIN_AVAIL_MB_3072": bool(re.search(r"^DEFAULT_MIN_AVAIL_MB\s*=\s*3072\b", f34, re.M)),
    "f34_no_6144_default": bool(re.search(r"^(DEFAULT_)?MIN_AVAIL_MB\s*=\s*6144\b", f34, re.M)) is False,
    "f34s_uses_DEFAULT_MIN_AVAIL_MB": "DEFAULT_MIN_AVAIL_MB" in f34s,
    "f34s_no_6144_default": bool(re.search(r"^(DEFAULT_)?MIN_AVAIL_MB\s*=\s*6144\b", f34s, re.M)) is False,
    "f34e_no_6144_default": bool(re.search(r"^(DEFAULT_)?MIN_AVAIL_MB\s*=\s*6144\b", f34e, re.M)) is False,
    "aux_MIN_AVAIL_MB_3072": bool(re.search(r"^MIN_AVAIL_MB\s*=\s*3072\b", aux, re.M)),
    "aux_no_6144_default": bool(re.search(r"^(DEFAULT_)?MIN_AVAIL_MB\s*=\s*6144\b", aux, re.M)) is False,
}
# constants in source lines for reporting
def const_lines(text, pat):
    return [ln.strip() for ln in text.splitlines() if re.search(pat, ln)]
checks["_lines_kg"] = const_lines(kg, r"MIN_AVAIL_MB|MIN_SPAWN_AVAIL_MB|RESOURCE_WARN_MB|RESOURCE_POLICY_VERSION")[:20]
checks["_lines_f34"] = const_lines(f34, r"MIN_AVAIL_MB\s*=|DEFAULT_MIN_AVAIL_MB")[:10]
checks["_lines_f34s"] = const_lines(f34s, r"MIN_AVAIL_MB|DEFAULT_MIN_AVAIL_MB")[:10]
checks["_lines_f34e"] = const_lines(f34e, r"MIN_AVAIL_MB|DEFAULT_MIN_AVAIL_MB")[:10]
checks["_lines_aux"] = const_lines(aux, r"MIN_AVAIL_MB|DEFAULT_MIN_AVAIL_MB")[:10]
checks["_lines_uk"] = const_lines(uk, r"replace-stale-policy|legacy_guard_stop_failed")[:10]
out["text_checks"] = checks

# python313._pth
pth = RUNTIME / "python" / "python313._pth"
out["pth"] = {"content": pth.read_text(encoding="utf-8"), "sha256": sha256(pth)}

# manifest
manp = RUNTIME / "manifest.json"
man = json.loads(manp.read_text(encoding="utf-8"))
bg = RUNTIME / "bridge_guardian.py"
bgsha = sha256(bg)
comp_bg = man.get("components", {}).get("bridge_guardian", {})
out["manifest"] = {
    "sha256": sha256(manp), "size": manp.stat().st_size,
    "schemaVersion": man.get("schemaVersion"), "generatedAt": man.get("generatedAt"),
    "components_keys": sorted(man.get("components", {}).keys()),
    "components": {k: {"version": v.get("version"), "sha256": v.get("sha256"), "size": v.get("size"), "paths": v.get("paths")} for k, v in man.get("components", {}).items()},
    "modulesMirror": {"modules": len(man.get("modulesMirror", {}).get("modules", [])), "files": man.get("modulesMirror", {}).get("fileCount"), "bytes": man.get("modulesMirror", {}).get("totalBytes")},
    "bridge_guardian_actual": {"size": bg.stat().st_size, "sha256": bgsha},
    "bridge_guardian_sha_match": str(comp_bg.get("sha256", "")).lower() == bgsha.lower(),
    "bridge_guardian_size_match": comp_bg.get("size") == bg.stat().st_size,
}

# app.asar
asarp = WIN / "resources" / "app.asar"
asar = asarp.read_bytes()
asar_needles = ["--replace-stale-policy", "eureka-diagnostics:export", "导出诊断包", "预热未完成", "resource_tight", "model_context_overflow", "Eureka-Diagnostics", "EurekaDiagnostics", "EUREKA_SPAWN_UNSUPPORTED_PACKAGED"]
asar_hits = {}
for n in asar_needles:
    asar_hits[n] = bytes(n, "utf-8") in asar
# parse asar header for package.json
asar_header_size = struct.unpack("<I", asar[4:8])[0]
json_len = struct.unpack("<I", asar[12:16])[0]
header = json.loads(asar[16:16+json_len].decode("utf-8"))
pkg_info = None
if "package.json" in header.get("files", {}):
    e = header["files"]["package.json"]
    off = 8 + asar_header_size + int(e.get("offset", 0))
    pkg = json.loads(asar[off:off+e["size"]].decode("utf-8"))
    pkg_info = {"name": pkg.get("name"), "version": pkg.get("version")}
out["app_asar"] = {"size": asarp.stat().st_size, "sha256": sha256(asarp), "hits": asar_hits, "package_json": pkg_info}
del asar

# provider seed
seeds = list(RUNTIME.rglob("provider_contract.json"))
seed_info = []
for sp in seeds:
    sd = json.loads(sp.read_text(encoding="utf-8"))
    ctx = None
    try:
        ctx = sd["providers"]["deepseek"]["models"]["deepseek-flash"]["limit"]["context"]
    except Exception:
        ctx = "NOT_FOUND"
    seed_info.append({"path": str(sp), "size": sp.stat().st_size, "sha256": sha256(sp), "deepseek_flash_context": ctx})
out["provider_seed"] = seed_info

# TUI
tui_candidates = list(WIN.rglob("eureka-tui.exe"))
out["tui"] = [file_entry(p) for p in tui_candidates]

# KEEP
keeps = [p for p in RUNTIME.rglob("KEEP.txt")]
out["keep"] = [file_entry(p) for p in keeps]

# openapi
oa = ROOT / "cherry-studio-v1.9" / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json"
out["openapi"] = file_entry(oa) if oa.exists() else None

# pollution scan
tc = [str(p) for p in RUNTIME.rglob("test_context_*.py")]
pc = [str(p) for p in RUNTIME.rglob("__pycache__")]
pyc = [str(p) for p in RUNTIME.rglob("*.pyc")] + [str(p) for p in RUNTIME.rglob("*.pyo")]
out["pollution"] = {"test_context_py": tc, "pycache_dirs": pc, "pyc_pyo": pyc}
# win-unpacked snapshot
win_files = sorted(str(p.relative_to(WIN)) for p in WIN.rglob("*") if p.is_file())
out["win_unpacked"] = {"file_count": len(win_files), "total_bytes": sum((WIN / p).stat().st_size for p in win_files),
                       "runtime_file_count": sum(1 for p in win_files if p.startswith("resources\\runtime\\") or p.startswith("resources/runtime/"))}

# builder-debug
bd = DIST / "builder-debug.yml"
out["builder_debug"] = file_entry(bd) if bd.exists() else None

(FV / "final_scans.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: out[k] for k in ["dist_top", "setup", "setup_mz", "setup_raw_manifest_counts", "package_json_version", "pth", "app_asar", "provider_seed", "tui", "keep", "openapi", "pollution", "win_unpacked"]}, ensure_ascii=False, indent=2))
print("TEXT_CHECKS", json.dumps(out["text_checks"], ensure_ascii=False, indent=2))
print("MOD6_MATCH", {k: v["match"] for k, v in mods.items()})
print("MANIFEST", json.dumps(out["manifest"], ensure_ascii=False, indent=2))
print("ARCH_C", json.dumps({k: out[k] for k in ["archive_c_setup", "archive_c_top", "archive_c_file_count"]}, ensure_ascii=False, indent=2))
