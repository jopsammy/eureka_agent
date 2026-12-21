import hashlib
import json
import os
import pathlib
import re
import subprocess
import time

EVID = pathlib.Path(r"D:\eureka_agent\test_reports\packaging_prep_20261218\staging")
ROOT = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9")
RT = ROOT / "resources" / "runtime"
TUI_DIR = ROOT / "resources" / "eureka-tui"
SRC_TUI = pathlib.Path(r"D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest().upper()


def tree_stats(p):
    files = 0
    bytes_ = 0
    for cur, dirs, fs in os.walk(p):
        for f in fs:
            fp = os.path.join(cur, f)
            try:
                st = os.lstat(fp)
                if os.path.islink(fp):
                    continue
                files += 1
                bytes_ += st.st_size
            except OSError:
                pass
    return {"files": files, "bytes": bytes_}


def file_info(p, with_hash=False):
    p = pathlib.Path(p)
    if not p.exists():
        return {"exists": False, "path": str(p)}
    st = p.stat()
    info = {
        "exists": True,
        "path": str(p),
        "size": st.st_size,
        "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
    }
    if with_hash:
        info["sha256"] = sha256_file(p)
    return info


def run_cmd(args, timeout=30):
    started = time.time()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
        return {
            "command": args,
            "rc": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "elapsed_s": round(time.time() - started, 2),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": args,
            "rc": None,
            "stdout": str(exc.stdout or ""),
            "stderr": str(exc.stderr or ""),
            "elapsed_s": round(time.time() - started, 2),
            "timed_out": True,
        }


result = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}

# 1. top-level + sizes
top = sorted(p.name for p in RT.iterdir())
per_top = {}
for entry in sorted(RT.iterdir()):
    if entry.is_dir():
        per_top[entry.name] = tree_stats(entry)
    else:
        per_top[entry.name] = {"files": 1, "bytes": entry.stat().st_size}
result["runtime"] = {
    "top_level": top,
    "total": tree_stats(RT),
    "per_top_level": per_top,
}

# 2. manifest
manifest_path = RT / "manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
result["manifest"] = {
    "path": str(manifest_path),
    "size": manifest_path.stat().st_size,
    "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(manifest_path.stat().st_mtime)),
    "schemaVersion": manifest.get("schemaVersion"),
    "platform": manifest.get("platform"),
    "keys": sorted(manifest.keys()),
    "model": manifest.get("model"),
    "backends": manifest.get("backends"),
    "llamaCppRelease": manifest.get("llamaCppRelease"),
    "modulesMirror": {
        "present": "modulesMirror" in manifest,
        "moduleCount": (manifest.get("modulesMirror") or {}).get("moduleCount"),
        "totalFiles": (manifest.get("modulesMirror") or {}).get("totalFiles"),
        "totalBytes": (manifest.get("modulesMirror") or {}).get("totalBytes"),
        "mode": (manifest.get("modulesMirror") or {}).get("mode"),
        "moduleNames": [m.get("name") for m in (manifest.get("modulesMirror") or {}).get("modules", [])],
    },
    "components": {
        k: {
            "version": (v or {}).get("version"),
            "sha256": (v or {}).get("sha256"),
            "size": (v or {}).get("size"),
            "fileCount": (v or {}).get("fileCount"),
            "paths": (v or {}).get("paths"),
            "mainBinary": (v or {}).get("mainBinary"),
        }
        for k, v in (manifest.get("components") or {}).items()
    },
    "tui_component": (manifest.get("components") or {}).get("tui"),
}

# 3. mirror count
mod_root = RT / "modules"
mirror_dirs = sorted(p.name for p in mod_root.iterdir() if p.is_dir()) if mod_root.exists() else []
result["mirror"] = {
    "dir_count": len(mirror_dirs),
    "dirs": mirror_dirs,
    "runner_result": json.loads((EVID / "node_runner_result.json").read_text(encoding="utf-8"))
    if (EVID / "node_runner_result.json").exists()
    else None,
}

# 4. key files
key_checks = {
    "python_exe": file_info(RT / "python" / "python.exe"),
    "u0_http_bridge": file_info(RT / "modules" / "模块0_核适配层" / "u0_http_bridge.py"),
    "prokaryon_init": file_info(RT / "modules" / "模块i_EurekaProkaryon" / "__init__.py"),
    "prokaryon_provider_contract": file_info(
        RT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
    ),
    "public_schema_dir": {
        "exists": (RT / "public" / "schema").is_dir(),
        "stats": tree_stats(RT / "public" / "schema") if (RT / "public" / "schema").exists() else None,
    },
    "node_exe": file_info(RT / "node" / "node.exe"),
    "git_exe": file_info(RT / "git" / "cmd" / "git.exe"),
    "bash_exe": file_info(RT / "git" / "usr" / "bin" / "bash.exe", with_hash=True),
    "sh_exe": file_info(RT / "git" / "usr" / "bin" / "sh.exe", with_hash=True),
    "msys_dll": file_info(RT / "git" / "usr" / "bin" / "msys-2.0.dll", with_hash=True),
    "git_tmp_dir": {"exists": (RT / "git" / "tmp").is_dir()},
    "vc_redist": file_info(RT / "bin" / "vc_redist.x64.exe"),
    "llama_cpu_server": file_info(RT / "llama" / "cpu" / "llama-server.exe"),
    "llama_cuda_server": file_info(RT / "llama" / "cuda" / "llama-server.exe"),
    "llama_vulkan_server": file_info(RT / "llama" / "vulkan" / "llama-server.exe"),
    "model_gguf": file_info(RT / "models" / "qwen2.5-0.5b-instruct-q3_k_m.gguf"),
}
result["key_files"] = key_checks
result["bash_vs_sh_hash_equal"] = (
    key_checks["bash_exe"].get("sha256") == key_checks["sh_exe"].get("sha256")
    if key_checks["bash_exe"].get("exists") and key_checks["sh_exe"].get("exists")
    else None
)

# _pth files
pth_dir = RT / "python"
pth_files = sorted(pth_dir.glob("*._pth")) if pth_dir.exists() else []
pth_info = []
for p in pth_files:
    text = p.read_text(encoding="utf-8", errors="replace")
    lines = [l.rstrip("\r") for l in text.splitlines()]
    pth_info.append(
        {
            "file": p.name,
            "size": p.stat().st_size,
            "lines": lines,
            "has_drive_absolute": any(re.match(r"^[A-Za-z]:[\\/]", l.strip()) for l in lines),
            "has_D_drive": any(("D:" in l or "d:" in l) for l in lines),
            "has_tmp_path": any(("eureka_agent" in l.lower() or "test_reports" in l.lower()) for l in lines),
        }
    )
result["python_pth"] = pth_info

# templates
tpl = RT / "templates" / "eureka"
tpl_files = {
    "rules_dir": (tpl / "rules").is_dir(),
    "skills_dir": (tpl / "skills").is_dir(),
    "agents_dir": (tpl / "agents").is_dir(),
    "specs_dir": (tpl / "specs").is_dir(),
    "config_dir": (tpl / "config").is_dir(),
    "documents_dir": (tpl / "documents").is_dir(),
}
agent_candidates = []
for name in ["Geass/prompt.md", "Homura/prompt.md", "GN-004/prompt.md", "lelouch-a.md", "schneizel-b.md"]:
    p = tpl / "agents" / name
    agent_candidates.append(
        {"rel": f"templates/eureka/agents/{name}", "exists": p.exists(), "size": p.stat().st_size if p.exists() else None}
    )
result["templates"] = {
    "dirs": tpl_files,
    "stats": tree_stats(tpl) if tpl.exists() else None,
    "agents_listing": sorted(
        str(p.relative_to(tpl / "agents")).replace("\\", "/")
        for p in (tpl / "agents").rglob("*")
        if p.is_file()
    )
    if (tpl / "agents").exists()
    else [],
    "required_agents": agent_candidates,
}

# 5. TUI hash
tui_staged = TUI_DIR / "eureka-tui.exe"
result["eureka_tui"] = {
    "staged": file_info(tui_staged, with_hash=True),
    "release_src": file_info(SRC_TUI, with_hash=True),
}
result["eureka_tui"]["hash_equal"] = (
    result["eureka_tui"]["staged"].get("sha256")
    == result["eureka_tui"]["release_src"].get("sha256")
    if result["eureka_tui"]["staged"].get("exists") and result["eureka_tui"]["release_src"].get("exists")
    else None
)
result["eureka_tui"]["size_equal"] = (
    result["eureka_tui"]["staged"].get("size") == result["eureka_tui"]["release_src"].get("size")
)

# 6. minimal run checks
result["runtime_checks"] = {
    "bash_version": run_cmd([str(RT / "git" / "usr" / "bin" / "bash.exe"), "--version"]),
    "python_imports": run_cmd(
        [
            str(RT / "python" / "python.exe"),
            "-c",
            "import sys,yaml,pydantic; print(sys.version); print(yaml.__version__, pydantic.__version__)",
        ]
    ),
    "node_version": run_cmd([str(RT / "node" / "node.exe"), "--version"]),
}

# 7. forbidden scan (read-only report)
scan_roots = [RT]
forbidden = {
    "x6_packaging_skill": [],
    "__pycache__": [],
    "pyc_files": [],
    "tests_dirs": [],
    "db_files": [],
    "out_offset": [],
    "test_reports": [],
}
for base in scan_roots:
    for cur, dirs, files in os.walk(base):
        for d in list(dirs):
            full = pathlib.Path(cur) / d
            rel = str(full.relative_to(base)).replace("\\", "/")
            if d == "X6-eureka-packaging-intent" or "X6-eureka-packaging-intent" in d:
                forbidden["x6_packaging_skill"].append(rel)
            if d == "__pycache__":
                forbidden["__pycache__"].append(rel)
            if d == "tests":
                forbidden["tests_dirs"].append(rel)
            if "out-offset" in d:
                forbidden["out_offset"].append(rel)
            if "test_reports" in d:
                forbidden["test_reports"].append(rel)
        for f in files:
            full = pathlib.Path(cur) / f
            rel = str(full.relative_to(base)).replace("\\", "/")
            if f.lower().endswith(".pyc"):
                forbidden["pyc_files"].append(rel)
            if re.search(r"\.db(-wal|-shm)?$", f, re.I):
                forbidden["db_files"].append(rel)
            if "out-offset" in f:
                forbidden["out_offset"].append(rel)
            if "test_reports" in f:
                forbidden["test_reports"].append(rel)
            if "X6-eureka-packaging-intent" in rel:
                forbidden["x6_packaging_skill"].append(rel)

result["forbidden_scan"] = {
    "counts": {k: len(v) for k, v in forbidden.items()},
    "samples": {k: v[:30] for k, v in forbidden.items()},
}
# whitelisted data files presence
result["forbidden_scan"]["whitelisted_data_present"] = {
    "modules/模块3_控制面闸门/data/capability_semantics.projection.json": (
        RT / "modules" / "模块3_控制面闸门" / "data" / "capability_semantics.projection.json"
    ).exists(),
    "modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json": (
        RT / "modules" / "模块14_崔判官系统" / "cui" / "f1" / "snapshots" / "cold_start_v2.json"
    ).exists(),
}

# disk/mem after
try:
    import ctypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    result["post_avail_mb"] = round(m.ullAvailPhys / 1024 / 1024, 1)
except Exception as e:
    result["post_avail_mb_error"] = str(e)
import shutil

result["post_disk_free_bytes"] = {d: shutil.disk_usage(d).free for d in ["C:\\", "D:\\"]}

(EVID / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

# readable report
lines = []
lines.append("=== STAGING VERIFICATION SUMMARY ===")
lines.append(f"generated_at: {result['generated_at']}")
lines.append(f"runtime top-level: {result['runtime']['top_level']}")
lines.append(
    f"runtime total: {result['runtime']['total']['files']} files / {result['runtime']['total']['bytes']} bytes "
    f"({result['runtime']['total']['bytes']/1e6:.2f} MB)"
)
for k, v in result["runtime"]["per_top_level"].items():
    lines.append(f"  - {k}: {v['files']} files / {v['bytes']} bytes ({v['bytes']/1e6:.2f} MB)")
lines.append("")
lines.append("manifest:")
lines.append(f"  keys={result['manifest']['keys']}")
lines.append(f"  schemaVersion={result['manifest']['schemaVersion']} platform={result['manifest']['platform']}")
lines.append(f"  model={result['manifest']['model']}")
lines.append(f"  backends={result['manifest']['backends']}")
lines.append(f"  llamaCppRelease={result['manifest']['llamaCppRelease']}")
lines.append(f"  modulesMirror.moduleCount={result['manifest']['modulesMirror']['moduleCount']} totalFiles={result['manifest']['modulesMirror']['totalFiles']} totalBytes={result['manifest']['modulesMirror']['totalBytes']}")
lines.append(f"  components={list(result['manifest']['components'].keys())}")
lines.append(f"  tui_component={result['manifest']['tui_component']}")
lines.append("")
lines.append(f"mirror dir count: {result['mirror']['dir_count']}")
if result["mirror"]["runner_result"]:
    amm = result["mirror"]["runner_result"].get("analyzeModuleMirror", {})
    lines.append(
        f"  analyzeModuleMirror: modules={amm.get('moduleCount')} files={amm.get('totalFiles')} bytes={amm.get('totalBytes')} violations={amm.get('violations')}"
    )
    for m in amm.get("modules", []):
        lines.append(f"    - {m['name']}: {m['files']} files / {m['bytes']} bytes / form={m['form']} error={m['error']}")
lines.append("")
lines.append("key files:")
for k, v in key_checks.items():
    if "size" in v:
        extra = f" sha256={v.get('sha256')}" if "sha256" in v else ""
        lines.append(f"  - {k}: exists={v.get('exists')} size={v.get('size')} mtime={v.get('mtime')}{extra}")
    else:
        lines.append(f"  - {k}: {v}")
lines.append(f"  bash_vs_sh_hash_equal={result['bash_vs_sh_hash_equal']}")
lines.append("")
lines.append("python _pth:")
for p in pth_info:
    lines.append(
        f"  - {p['file']}: size={p['size']} has_drive_absolute={p['has_drive_absolute']} has_D_drive={p['has_D_drive']} has_tmp_path={p['has_tmp_path']} lines={p['lines']}"
    )
lines.append("")
lines.append("templates:")
lines.append(f"  dirs={result['templates']['dirs']}")
lines.append(f"  stats={result['templates']['stats']}")
lines.append(f"  required_agents={result['templates']['required_agents']}")
lines.append(f"  agents_listing={result['templates']['agents_listing']}")
lines.append("")
lines.append("eureka-tui:")
lines.append(f"  staged={result['eureka_tui']['staged']}")
lines.append(f"  release_src={result['eureka_tui']['release_src']}")
lines.append(f"  hash_equal={result['eureka_tui']['hash_equal']} size_equal={result['eureka_tui']['size_equal']}")
lines.append("")
lines.append("runtime checks:")
for k, v in result["runtime_checks"].items():
    lines.append(f"  - {k}: rc={v['rc']} timed_out={v['timed_out']} elapsed_s={v['elapsed_s']} stdout={v['stdout']!r} stderr={v['stderr']!r}")
lines.append("")
lines.append("forbidden scan:")
lines.append(f"  counts={result['forbidden_scan']['counts']}")
lines.append(f"  samples={json.dumps(result['forbidden_scan']['samples'], ensure_ascii=False)}")
lines.append(f"  whitelisted_data_present={result['forbidden_scan']['whitelisted_data_present']}")
lines.append("")
lines.append(f"post_avail_mb={result.get('post_avail_mb')} post_disk_free_bytes={result['post_disk_free_bytes']}")

(EVID / "verify_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("VERIFY_DONE")
print("\n".join(lines))
