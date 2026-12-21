import hashlib
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

OUT = Path(r"D:\eureka_agent\test_reports\packaging_prep_20261218\toolchain")
CACHE = Path(os.environ["LOCALAPPDATA"]) / "electron-builder" / "Cache"
NSIS = CACHE / "nsis" / "nsis-3.0.4.1-nsis-3.0.4.1"
NSIS_RES = CACHE / "nsis" / "nsis-resources-3.4.1-nsis-resources-3.4.1"
ELECTRON_CACHE = Path(os.environ["LOCALAPPDATA"]) / "electron" / "Cache"
CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")


def dir_stats(d: Path):
    files = 0
    total = 0
    for p in d.rglob("*"):
        if p.is_file():
            files += 1
            total += p.stat().st_size
    return {"files": files, "bytes": total, "mb": round(total / (1024 * 1024), 2)}


def run(argv, cwd=None, timeout=60):
    t0 = time.time()
    try:
        p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return {"argv": argv, "rc": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip(), "elapsed_s": round(time.time() - t0, 2)}
    except subprocess.TimeoutExpired as e:
        return {"argv": argv, "rc": "TIMEOUT", "stdout": str(e.stdout or ""), "stderr": str(e.stderr or ""), "elapsed_s": round(time.time() - t0, 2)}
    except Exception as e:
        return {"argv": argv, "rc": "ERROR", "error": f"{type(e).__name__}: {e}", "elapsed_s": round(time.time() - t0, 2)}


res = {}

# 1. makensis version via cache binary (app-builder-lib uses <nsis>/Bin/makensis.exe on win32)
makensis_bin = NSIS / "Bin" / "makensis.exe"
res["makensis_version"] = run([str(makensis_bin), "/VERSION"], cwd=str(CHERRY), timeout=30)
res["makensis_root_version_optional"] = run([str(NSIS / "makensis.exe"), "/VERSION"], cwd=str(CHERRY), timeout=30)

key_paths = {
    "nsis_dir": str(NSIS),
    "nsis_resources_dir": str(NSIS_RES),
    "nsis_dir_exists": NSIS.is_dir(),
    "nsis_resources_dir_exists": NSIS_RES.is_dir(),
    "makensis_bin": str(makensis_bin),
    "makensis_bin_exists": makensis_bin.is_file(),
    "elevate_exe_exists": (NSIS / "elevate.exe").is_file(),
    "zlib1_dll_exists": (NSIS / "Bin" / "zlib1.dll").is_file(),
    "nsis_plugins_x86_unicode_count": len(list((NSIS / "Plugins" / "x86-unicode").glob("*.dll"))),
    "nsis_plugins_x86_ansi_count": len(list((NSIS / "Plugins" / "x86-ansi").glob("*.dll"))),
    "res_plugins_x86_unicode_exists": (NSIS_RES / "plugins" / "x86-unicode").is_dir(),
    "res_plugins_x86_ansi_exists": (NSIS_RES / "plugins" / "x86-ansi").is_dir(),
    "res_plugins_x64_unicode_exists": (NSIS_RES / "plugins" / "x64-unicode").is_dir(),
    "res_plugins_x64_ansi_exists": (NSIS_RES / "plugins" / "x64-ansi").is_dir(),
    "nsis7z_x86_unicode": str(NSIS_RES / "plugins" / "x86-unicode" / "nsis7z.dll"),
    "nsis7z_x86_unicode_exists": (NSIS_RES / "plugins" / "x86-unicode" / "nsis7z.dll").is_file(),
    "nsis7z_x86_unicode_bytes": (NSIS_RES / "plugins" / "x86-unicode" / "nsis7z.dll").stat().st_size if (NSIS_RES / "plugins" / "x86-unicode" / "nsis7z.dll").is_file() else None,
    "nsis7z_x86_ansi_exists": (NSIS_RES / "plugins" / "x86-ansi" / "nsis7z.dll").is_file(),
    "nsis7z_x64_unicode_exists": (NSIS_RES / "plugins" / "x64-unicode" / "nsis7z.dll").is_file(),
    "complete_markers_in_nsis": [str(p) for p in (CACHE / "nsis").rglob("*.complete")],
}
res["nsis_key_paths"] = key_paths
res["nsis_dir_stats"] = dir_stats(NSIS)
res["nsis_resources_dir_stats"] = dir_stats(NSIS_RES)
res["nsis_total_stats"] = dir_stats(CACHE / "nsis")

# 2. electron consistency
electron_exe = CHERRY / "node_modules" / "electron" / "dist" / "electron.exe"
electron_zip = ELECTRON_CACHE / "electron-v41.2.1-win32-x64.zip"
epkg = json.loads((CHERRY / "node_modules" / "electron" / "package.json").read_text(encoding="utf-8"))
ebuilder_pkg = json.loads((CHERRY / "package.json").read_text(encoding="utf-8"))
res["electron"] = {
    "package_json_electron_devDependency": ebuilder_pkg.get("devDependencies", {}).get("electron"),
    "package_json_electron_builder_devDependency": ebuilder_pkg.get("devDependencies", {}).get("electron-builder"),
    "installed_electron_package_version": epkg.get("version"),
    "electron_exe": str(electron_exe),
    "electron_exe_exists": electron_exe.is_file(),
    "electron_exe_bytes": electron_exe.stat().st_size if electron_exe.is_file() else None,
    "electron_exe_version_cmd": run([str(electron_exe), "--version"], cwd=str(CHERRY), timeout=30),
    "electron_cache_zip": str(electron_zip),
    "electron_cache_zip_exists": electron_zip.is_file(),
    "electron_cache_zip_bytes": electron_zip.stat().st_size if electron_zip.is_file() else None,
    "electron_cache_zip_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(electron_zip.stat().st_mtime)) if electron_zip.is_file() else None,
}
if electron_zip.is_file():
    try:
        with zipfile.ZipFile(electron_zip) as z:
            names = z.namelist()
            res["electron"]["zip_entries"] = len(names)
            res["electron"]["zip_has_electron_exe"] = "electron.exe" in names
            res["electron"]["zip_has_version_file"] = "version" in names
    except Exception as e:
        res["electron"]["zip_error"] = f"{type(e).__name__}: {e}"

# 3. winCodeSign
wcs = CACHE / "winCodeSign"
wcs_main = wcs / "winCodeSign-2.6.0"
res["winCodeSign"] = {
    "base": str(wcs),
    "legacy_dir": str(wcs_main),
    "legacy_dir_exists": wcs_main.is_dir(),
    "rcedit_x64_exists": (wcs_main / "rcedit-x64.exe").is_file(),
    "rcedit_x64_bytes": (wcs_main / "rcedit-x64.exe").stat().st_size if (wcs_main / "rcedit-x64.exe").is_file() else None,
    "rcedit_ia32_exists": (wcs_main / "rcedit-ia32.exe").is_file(),
    "signtool_x64_exists": (wcs_main / "windows-10" / "x64" / "signtool.exe").is_file(),
    "signtool_ia32_exists": (wcs_main / "windows-10" / "ia32" / "signtool.exe").is_file(),
    "signtool_x64_bytes": (wcs_main / "windows-10" / "x64" / "signtool.exe").stat().st_size if (wcs_main / "windows-10" / "x64" / "signtool.exe").is_file() else None,
    "numeric_subdirs": len([p for p in wcs.iterdir() if p.is_dir() and p.name.isdigit()]),
    "numeric_7z_files": len(list(wcs.glob("*.7z"))),
    "base_stats": dir_stats(wcs),
    "complete_markers": [str(p) for p in wcs.rglob("*.complete")],
}

# 4. static checks: native modules, dist
native = {}
for rel in [
    r"node_modules\selection-hook\build\Release\selection-hook.node",
    r"node_modules\@homebridge\node-pty-prebuilt-multiarch\build\Release\pty.node",
]:
    p = CHERRY / rel
    if p.is_file():
        st = p.stat()
        native[rel] = {"exists": True, "bytes": st.st_size, "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))}
    else:
        native[rel] = {"exists": False}
res["native_modules"] = native

dist = CHERRY / "dist"
dist_info = {"exists": dist.is_dir(), "root_entries": []}
if dist.is_dir():
    for p in sorted(dist.iterdir()):
        st = p.stat()
        dist_info["root_entries"].append({"name": p.name, "dir": p.is_dir(), "bytes": st.st_size, "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))})
    dist_info["setup_exe_count"] = len(list(dist.glob("*-setup*.exe")))
    wu = dist / "win-unpacked"
    if wu.is_dir():
        dist_info["win_unpacked_stats"] = dir_stats(wu)
res["dist"] = dist_info

# 5. environment / signing vars
res["env"] = {
    "WIN_SIGN": bool(os.environ.get("WIN_SIGN")),
    "CHERRY_CERT": bool(os.environ.get("CHERRY_CERT")),
    "CSC_LINK": bool(os.environ.get("CSC_LINK")),
    "CSC_KEY_PASSWORD": bool(os.environ.get("CSC_KEY_PASSWORD")),
    "makensis_on_path": shutil.which("makensis"),
    "7z_on_path": shutil.which("7z"),
    "7za_on_path": shutil.which("7za"),
}

(OUT / "verify_cache_result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=2))
