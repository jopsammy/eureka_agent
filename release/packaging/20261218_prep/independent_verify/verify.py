import base64
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
OUT = ROOT / "test_reports" / "packaging_prep_20261218" / "independent_verify"
STAGING_EV = ROOT / "test_reports" / "packaging_prep_20261218" / "staging"
TOOL_EV = ROOT / "test_reports" / "packaging_prep_20261218" / "toolchain"
HYG_EV = ROOT / "test_reports" / "packaging_prep_20261218" / "hygiene_fix"
QUAR = ROOT / "test_reports" / "packaging_prep_20261218" / "quarantine"
RUNTIME = CHERRY / "resources" / "runtime"

results = {}


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def sha256_file_lower(p):
    return sha256_file(p).lower()


def find_node():
    cand = Path(r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe")
    if cand.exists():
        return str(cand)
    w = shutil.which("node")
    return w


# ---------------- 1. preflight rerun ----------------
node = find_node()
preflight_js = CHERRY / "scripts" / "packaging-preflight.js"
t0 = time.time()
try:
    proc = subprocess.run(
        [node, str(preflight_js)],
        cwd=str(CHERRY),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=240,
        creationflags=0x08000000,
    )
    out_b = proc.stdout
    err_b = proc.stderr
    rc = proc.returncode
    timed_out = False
except subprocess.TimeoutExpired as e:
    out_b = e.stdout or b""
    err_b = e.stderr or b""
    rc = None
    timed_out = True
elapsed = round(time.time() - t0, 2)
out_txt = out_b.decode("utf-8", errors="replace")
err_txt = err_b.decode("utf-8", errors="replace")
(OUT / "preflight_rerun.txt").write_text(
    f"rc={rc} timed_out={timed_out} elapsed_s={elapsed}\n---STDOUT---\n{out_txt}\n---STDERR---\n{err_txt}\n",
    encoding="utf-8",
)
m = re.search(r"汇总:\s*PASS=(\d+)\s+WARN=(\d+)\s+FAIL=(\d+)", out_txt)
pass_cnt = int(m.group(1)) if m else None
warn_cnt = int(m.group(2)) if m else None
fail_cnt = int(m.group(3)) if m else None
fail_lines = [ln.strip() for ln in out_txt.splitlines() if "[FAIL]" in ln or "[WARN]" in ln]
results["preflight"] = {
    "node": node,
    "rc": rc,
    "timed_out": timed_out,
    "elapsed_s": elapsed,
    "PASS": pass_cnt,
    "WARN": warn_cnt,
    "FAIL": fail_cnt,
    "fail_or_warn_lines": fail_lines[:50],
    "stdout_bytes": len(out_b),
    "stderr_bytes": len(err_b),
    "summary_line_matches_evidence": (pass_cnt == 306 and warn_cnt == 0 and fail_cnt == 0),
}

# ---------------- 2. staging ----------------
st = {}
if RUNTIME.exists():
    total_files = 0
    total_bytes = 0
    per_top = {}
    pycache_dirs = []
    pyc_files = []
    x6_hits = []
    db_files = []
    out_offset_hits = []
    test_reports_hits = []
    tests_dirs = []
    for dirpath, dirnames, filenames in os.walk(RUNTIME):
        dp = Path(dirpath)
        rel_dir = dp.relative_to(RUNTIME).as_posix()
        top = rel_dir.split("/")[0] if rel_dir != "." else "."
        if dp.name == "__pycache__":
            pycache_dirs.append(rel_dir)
        if dp.name == "tests":
            tests_dirs.append(rel_dir)
        for fn in filenames:
            fp = dp / fn
            try:
                sz = fp.stat().st_size
            except OSError:
                sz = 0
            total_files += 1
            total_bytes += sz
            rec = per_top.setdefault(top, {"files": 0, "bytes": 0})
            rec["files"] += 1
            rec["bytes"] += sz
            rel = (rel_dir + "/" + fn) if rel_dir != "." else fn
            if fn.endswith(".pyc"):
                pyc_files.append(rel)
            low = rel.lower()
            if "x6-eureka-packaging-intent" in low:
                x6_hits.append(rel)
            if fn.endswith(".db") or fn.endswith(".db-wal") or fn.endswith(".db-shm") or fn.endswith(".sqlite"):
                db_files.append(rel)
            if "out-offset" in low:
                out_offset_hits.append(rel)
            if "test_reports" in low:
                test_reports_hits.append(rel)
    st["runtime_total"] = {"files": total_files, "bytes": total_bytes}
    st["per_top_level"] = per_top
    st["matches_evidence_total"] = (total_files == 4202 and total_bytes == 1810403960)
    st["forbidden_scan"] = {
        "pycache_dirs": pycache_dirs[:20],
        "pyc_count": len(pyc_files),
        "x6_hits": x6_hits[:20],
        "db_files": db_files[:20],
        "out_offset_hits": out_offset_hits[:20],
        "test_reports_hits": test_reports_hits[:20],
        "tests_dirs": sorted(tests_dirs),
        "counts": {
            "__pycache__": len(pycache_dirs),
            "pyc": len(pyc_files),
            "x6": len(x6_hits),
            "db": len(db_files),
            "out_offset": len(out_offset_hits),
            "test_reports": len(test_reports_hits),
            "tests_dirs": len(tests_dirs),
        },
        "whitelisted_data_present": {
            "modules/模块3_控制面闸门/data/capability_semantics.projection.json": (
                RUNTIME / "modules/模块3_控制面闸门/data/capability_semantics.projection.json"
            ).exists(),
            "modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json": (
                RUNTIME / "modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json"
            ).exists(),
        },
    }

    # bash vs sh
    bash = RUNTIME / "git/usr/bin/bash.exe"
    sh = RUNTIME / "git/usr/bin/sh.exe"
    bash_h = sha256_file(bash) if bash.exists() else None
    sh_h = sha256_file(sh) if sh.exists() else None
    st["bash_sh"] = {
        "bash_exists": bash.exists(),
        "sh_exists": sh.exists(),
        "bash_size": bash.stat().st_size if bash.exists() else None,
        "sh_size": sh.stat().st_size if sh.exists() else None,
        "bash_sha256": bash_h,
        "sh_sha256": sh_h,
        "equal": bool(bash_h and bash_h == sh_h),
        "evidence_hash": "3FDB5DB63B4182AE86A531FDCD26493DC3DF92577C1F09A47BCF7A3F804ACBEF",
        "matches_evidence": bash_h == "3FDB5DB63B4182AE86A531FDCD26493DC3DF92577C1F09A47BCF7A3F804ACBEF",
    }

    # TUI
    tui_staged = CHERRY / "resources/eureka-tui/eureka-tui.exe"
    tui_release = ROOT / "modules/模块16_TUI终端面/target/release/eureka-tui.exe"
    ts_h = sha256_file(tui_staged) if tui_staged.exists() else None
    tr_h = sha256_file(tui_release) if tui_release.exists() else None
    st["tui"] = {
        "staged_exists": tui_staged.exists(),
        "release_exists": tui_release.exists(),
        "staged_size": tui_staged.stat().st_size if tui_staged.exists() else None,
        "release_size": tui_release.stat().st_size if tui_release.exists() else None,
        "staged_sha256": ts_h,
        "release_sha256": tr_h,
        "equal": bool(ts_h and ts_h == tr_h),
        "matches_evidence": ts_h == "009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B",
    }

    # model
    model = RUNTIME / "models/qwen2.5-0.5b-instruct-q3_k_m.gguf"
    model_sha = sha256_file(model) if model.exists() else None
    st["model"] = {
        "exists": model.exists(),
        "size": model.stat().st_size if model.exists() else None,
        "size_ok": model.exists() and model.stat().st_size == 432041824,
        "sha256": model_sha,
        "sha256_matches_manifest": model_sha == "590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0",
    }

    # manifest
    mf = RUNTIME / "manifest.json"
    try:
        mj = json.loads(mf.read_text(encoding="utf-8"))
        modules_dir = RUNTIME / "modules"
        actual_dirs = sorted([d.name for d in modules_dir.iterdir() if d.is_dir()])
        mf_files = 0
        mf_bytes = 0
        for dp, dn, fns in os.walk(modules_dir):
            for fn in fns:
                p = Path(dp) / fn
                mf_files += 1
                mf_bytes += p.stat().st_size
        st["manifest"] = {
            "exists": True,
            "size": mf.stat().st_size,
            "keys": sorted(mj.keys()),
            "schemaVersion": mj.get("schemaVersion"),
            "platform": mj.get("platform"),
            "model": mj.get("model"),
            "backends": mj.get("backends"),
            "llamaCppRelease": mj.get("llamaCppRelease"),
            "modulesMirror": {k: v for k, v in (mj.get("modulesMirror") or {}).items() if k != "moduleNames"},
            "modulesMirror_moduleNames_count": len((mj.get("modulesMirror") or {}).get("moduleNames", [])),
            "component_keys": sorted((mj.get("components") or {}).keys()),
            "tui_component": mj.get("tui_component"),
            "actual_mirror_dirs_count": len(actual_dirs),
            "actual_mirror_dirs": actual_dirs,
            "actual_mirror_files": mf_files,
            "actual_mirror_bytes": mf_bytes,
            "mirror_names_match_dirs": sorted((mj.get("modulesMirror") or {}).get("moduleNames", [])) == actual_dirs,
            "mirror_stats_match": (
                (mj.get("modulesMirror") or {}).get("moduleCount") == len(actual_dirs) == 20
                and (mj.get("modulesMirror") or {}).get("totalFiles") == mf_files == 784
                and (mj.get("modulesMirror") or {}).get("totalBytes") == mf_bytes == 30290138
            ),
        }
    except Exception as e:
        st["manifest"] = {"error": repr(e)}

    # pth
    pth = RUNTIME / "python/python313._pth"
    if pth.exists():
        txt = pth.read_text(encoding="utf-8", errors="replace")
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        has_drive = any(re.match(r"^[A-Za-z]:", ln) for ln in lines) or any("/" == ln[:1] or "\\" == ln[:1] for ln in lines)
        st["python_pth"] = {
            "exists": True,
            "size": pth.stat().st_size,
            "lines": lines,
            "has_drive_absolute": has_drive,
            "has_D_drive": "D:" in txt or "d:" in txt,
            "has_tmp_path": "tmp" in txt.lower(),
            "ok": (not has_drive) and ("D:" not in txt) and ("tmp" not in txt.lower()),
        }
    else:
        st["python_pth"] = {"exists": False}

    # templates agents 5
    ta = RUNTIME / "templates/eureka/agents"
    req = [
        "Geass/prompt.md",
        "Homura/prompt.md",
        "GN-004/prompt.md",
        "lelouch-a.md",
        "schneizel-b.md",
    ]
    st["templates_agents"] = {
        rel: {"exists": (ta / rel).exists(), "size": (ta / rel).stat().st_size if (ta / rel).exists() else None}
        for rel in req
    }
    st["templates_agents_all_5"] = all(v["exists"] and v["size"] > 0 for v in st["templates_agents"].values())

    # python import yaml/pydantic with staged python (PYTHONDONTWRITEBYTECODE=1)
    py = RUNTIME / "python/python.exe"
    try:
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        p = subprocess.run(
            [str(py), "-c", "import sys,yaml,pydantic; print(sys.version); print(yaml.__version__, pydantic.__version__)"],
            cwd=str(RUNTIME),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
            env=env,
            creationflags=0x08000000,
        )
        st["python_imports"] = {
            "rc": p.returncode,
            "stdout": p.stdout.decode("utf-8", errors="replace").strip(),
            "stderr": p.stderr.decode("utf-8", errors="replace").strip(),
            "ok": p.returncode == 0 and "6.0.3" in p.stdout.decode("utf-8", errors="replace"),
        }
    except Exception as e:
        st["python_imports"] = {"error": repr(e)}

    # bash --version
    try:
        p = subprocess.run(
            [str(bash), "--version"],
            cwd=str(RUNTIME),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            creationflags=0x08000000,
        )
        st["bash_version"] = {
            "rc": p.returncode,
            "first_line": p.stdout.decode("utf-8", errors="replace").splitlines()[0] if p.stdout else "",
            "ok": p.returncode == 0 and "GNU bash, version 5.3.20" in p.stdout.decode("utf-8", errors="replace"),
        }
    except Exception as e:
        st["bash_version"] = {"error": repr(e)}

    # module13 ui/data in staged runtime
    m13data = RUNTIME / "modules/模块13_Homura-s-gun锚点契约/ui/data"
    m13 = {"exists": m13data.exists(), "files": [], "count": 0, "bytes": 0}
    if m13data.exists():
        for dp, dn, fns in os.walk(m13data):
            for fn in fns:
                fp = Path(dp) / fn
                m13["files"].append(fp.relative_to(m13data).as_posix())
                m13["count"] += 1
                m13["bytes"] += fp.stat().st_size
        m13["files"].sort()
        m13["key_files_present"] = {
            k: (m13data / k).exists() for k in ["real_snapshot.json", "relations_demo.json", "snapshot.json"]
        }
    st["module13_ui_data_staged"] = m13

    # check module13 counts
    mod13_all = RUNTIME / "modules/模块13_Homura-s-gun锚点契约"
    f13 = 0
    b13 = 0
    if mod13_all.exists():
        for dp, dn, fns in os.walk(mod13_all):
            for fn in fns:
                p = Path(dp) / fn
                f13 += 1
                b13 += p.stat().st_size
    st["module13_staged_stats"] = {"files": f13, "bytes": b13, "matches_evidence_93_1982050": f13 == 93 and b13 == 1982050}

    # staging evidence consistency
    try:
        summary = json.loads((STAGING_EV / "summary.json").read_text(encoding="utf-8"))
        ev_total = summary["runtime"]["total"]
        ev_per_top = summary["runtime"]["per_top_level"]
        st["evidence_vs_reality"] = {
            "summary_total_match": ev_total == {"files": total_files, "bytes": total_bytes},
            "per_top_match": all(
                per_top.get(k, {"files": 0, "bytes": 0}) == v for k, v in ev_per_top.items()
            )
            and set(per_top.keys()) == set(ev_per_top.keys()),
            "summary_bash_vs_sh_equal": summary.get("bash_vs_sh_hash_equal"),
            "summary_tui_hash_equal": (summary.get("eureka_tui") or {}).get("hash_equal"),
            "summary_files": sorted(p.name for p in STAGING_EV.iterdir()),
        }
        verify_txt = (STAGING_EV / "verify_report.txt").read_text(encoding="utf-8", errors="replace")
        st["verify_report_contains"] = {
            "total_line": "runtime total: 4202 files / 1810403960 bytes" in verify_txt,
            "manifest_20": "modulesMirror.moduleCount=20 totalFiles=784 totalBytes=30290138" in verify_txt,
            "forbidden_zero": "counts={'x6_packaging_skill': 0, '__pycache__': 0, 'pyc_files': 0, 'tests_dirs': 4" in verify_txt,
            "tui_hash": "009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B" in verify_txt,
        }
        stdout_log = (STAGING_EV / "before_pack.stdout.log").read_text(encoding="utf-8", errors="replace")
        st["before_pack_stdout_log"] = {
            "exists": True,
            "bytes": (STAGING_EV / "before_pack.stdout.log").stat().st_size,
            "stderr_bytes": (STAGING_EV / "before_pack.stderr.log").stat().st_size
            if (STAGING_EV / "before_pack.stderr.log").exists()
            else None,
            "has_bundle_pass": "runtime bundle 校验通过" in stdout_log,
            "has_total_4202": "4202 files / 1810.4MB" in stdout_log,
            "has_tui_staged": "Staged eureka-tui binary" in stdout_log,
            "has_runner_ok": "RUNNER_OK elapsedMs=19096" in stdout_log,
        }
        nrr = json.loads((STAGING_EV / "node_runner_result.json").read_text(encoding="utf-8"))
        st["node_runner_result"] = {
            "ok": nrr.get("ok"),
            "elapsedMs": nrr.get("elapsedMs"),
            "mirror_moduleCount": ((nrr.get("analyzeModuleMirror") or {}).get("moduleCount")),
            "mirror_totalFiles": ((nrr.get("analyzeModuleMirror") or {}).get("totalFiles")),
            "mirror_totalBytes": ((nrr.get("analyzeModuleMirror") or {}).get("totalBytes")),
            "mirror_violations": (nrr.get("analyzeModuleMirror") or {}).get("violations"),
        }
    except Exception as e:
        st["staging_evidence_error"] = repr(e)

results["staging"] = st

# ---------------- 3. NSIS / toolchain ----------------
tc = {}
nsis_dir = Path(r"C:\Users\jopsa\AppData\Local\electron-builder\Cache\nsis\nsis-3.0.4.1-nsis-3.0.4.1")
nsis_res_dir = Path(r"C:\Users\jopsa\AppData\Local\electron-builder\Cache\nsis\nsis-resources-3.4.1-nsis-resources-3.4.1")
tc["nsis_dirs"] = {
    "nsis_dir": str(nsis_dir),
    "exists": nsis_dir.exists(),
    "resources_dir": str(nsis_res_dir),
    "resources_exists": nsis_res_dir.exists(),
}
for label, d in [("nsis", nsis_dir), ("nsis_resources", nsis_res_dir)]:
    ff = 0
    bb = 0
    if d.exists():
        for dp, dn, fns in os.walk(d):
            for fn in fns:
                ff += 1
                bb += (Path(dp) / fn).stat().st_size
    tc[f"{label}_stats"] = {"files": ff, "bytes": bb}

mk = nsis_dir / "Bin" / "makensis.exe"
if mk.exists():
    try:
        p = subprocess.run(
            [str(mk), "/VERSION"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, creationflags=0x08000000
        )
        tc["makensis"] = {
            "exists": True,
            "rc": p.returncode,
            "stdout": p.stdout.decode("utf-8", errors="replace").strip(),
            "stderr": p.stderr.decode("utf-8", errors="replace").strip(),
            "is_v3_04": p.returncode == 0 and p.stdout.decode().strip().lower() == "v3.04",
        }
    except Exception as e:
        tc["makensis"] = {"exists": True, "error": repr(e)}
else:
    tc["makensis"] = {"exists": False}

# key nsis files
tc["nsis_key_files"] = {
    "Bin/makensis.exe": mk.exists(),
    "Bin/zlib1.dll": (nsis_dir / "Bin/zlib1.dll").exists(),
    "elevate.exe": (nsis_dir / "elevate.exe").exists(),
    "nsis7z_x86_unicode": (nsis_res_dir / "plugins/x86-unicode/nsis7z.dll").exists(),
    "nsis7z_x86_ansi": (nsis_res_dir / "plugins/x86-ansi/nsis7z.dll").exists(),
    "nsis7z_x64_unicode": (nsis_res_dir / "plugins/x64-unicode/nsis7z.dll").exists(),
    "plugins_x86_unicode_dll_count": len(list((nsis_dir / "Plugins/x86-unicode").glob("*.dll")))
    if (nsis_dir / "Plugins/x86-unicode").exists()
    else 0,
}

# app-builder-lib constants
app_builder_nsis_util = (
    CHERRY
    / "node_modules/.pnpm/app-builder-lib@26.8.1_dmg-_0d3d1be713e47174c93fb8852dafbdd3/node_modules/app-builder-lib/out/targets/nsis/nsisUtil.js"
)
checks = []
if app_builder_nsis_util.exists():
    src_txt = app_builder_nsis_util.read_text(encoding="utf-8", errors="replace")
    m_nsis = re.search(r"NSIS_PATH\s*=.*?sha512\s*:\s*\"([^\"]+)\"", src_txt, re.S)
    m_res = re.search(r"NSIS_RESOURCES_PATH\s*=.*?sha512\s*:\s*\"([^\"]+)\"", src_txt, re.S)
    const_nsis = m_nsis.group(1) if m_nsis else None
    const_res = m_res.group(1) if m_res else None
    tc["app_builder_lib_constants"] = {
        "file": str(app_builder_nsis_util),
        "nsis_sha512_b64": const_nsis,
        "resources_sha512_b64": const_res,
    }
else:
    tc["app_builder_lib_constants"] = {"file": str(app_builder_nsis_util), "exists": False}

for name, fname, expected_ev in [
    ("nsis", "nsis-3.0.4.1.7z", "VKMiizYdmNdJOWpRGz4trl4lD++BvYP2irAXpMilheUP0pc93iKlWAoP843Vlraj8YG19CVn0j+dCo/hURz9+Q=="),
    ("nsis-resources", "nsis-resources-3.4.1.7z", "Dqd6g+2buwwvoG1Vyf6BHR1b+25QMmPcwZx40atOT57gH27rkjOei1L0JTldxZu4NFoEmW4kJgZ3DlSWVON3+Q=="),
]:
    f = TOOL_EV / "nsis_downloads_check" / fname
    if f.exists():
        h = hashlib.sha512()
        with open(f, "rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                h.update(chunk)
        actual = base64.b64encode(h.digest()).decode()
        const = tc["app_builder_lib_constants"].get("nsis_sha512_b64" if name == "nsis" else "resources_sha512_b64")
        checks.append(
            {
                "name": name,
                "file": str(f),
                "bytes": f.stat().st_size,
                "actual_sha512_b64": actual,
                "matches_evidence": actual == expected_ev,
                "matches_app_builder_lib_constant": const is not None and actual == const,
            }
        )
    else:
        checks.append({"name": name, "file": str(f), "exists": False})
tc["checksum_checks"] = checks

# electron
pkg = json.loads((CHERRY / "package.json").read_text(encoding="utf-8"))
el_pkg = json.loads((CHERRY / "node_modules/electron/package.json").read_text(encoding="utf-8"))
el_exe = CHERRY / "node_modules/electron/dist/electron.exe"
cache_zip = Path(r"C:\Users\jopsa\AppData\Local\electron\Cache\electron-v41.2.1-win32-x64.zip")
el = {
    "package_json_electron": (pkg.get("devDependencies") or {}).get("electron"),
    "package_json_electron_builder": (pkg.get("devDependencies") or {}).get("electron-builder"),
    "installed_electron_version": el_pkg.get("version"),
    "electron_exe_exists": el_exe.exists(),
    "electron_exe_bytes": el_exe.stat().st_size if el_exe.exists() else None,
    "cache_zip": str(cache_zip),
    "cache_zip_exists": cache_zip.exists(),
    "cache_zip_bytes": cache_zip.stat().st_size if cache_zip.exists() else None,
}
if cache_zip.exists():
    try:
        with zipfile.ZipFile(cache_zip) as z:
            names = z.namelist()
            el["zip_entries"] = len(names)
            el["zip_has_electron_exe"] = "electron.exe" in names
            el["zip_has_version"] = "version" in names
    except Exception as e:
        el["zip_error"] = repr(e)
if el_exe.exists():
    try:
        p = subprocess.run(
            [str(el_exe), "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, creationflags=0x08000000
        )
        el["version_cmd"] = {"rc": p.returncode, "stdout": p.stdout.decode("utf-8", errors="replace").strip()}
    except Exception as e:
        el["version_cmd"] = {"error": repr(e)}
tc["electron"] = el

# toolchain evidence consistency
try:
    tsum = json.loads((TOOL_EV / "summary.json").read_text(encoding="utf-8"))
    tc["evidence_summary_verdicts"] = tsum.get("verdicts")
    tc["evidence_preflight"] = tsum.get("toolchain_preflight")
except Exception as e:
    tc["evidence_summary_error"] = repr(e)

results["toolchain"] = tc

# ---------------- 4. hygiene ----------------
hy = {}
yml_path = CHERRY / "electron-builder.yml"
yml_txt = yml_path.read_text(encoding="utf-8", errors="replace")
excl_lines = [ln.strip() for ln in yml_txt.splitlines() if ln.strip().startswith("- \"!")]
hy["electron_builder_yml"] = {
    "sha256": sha256_file(yml_path),
    "has_tesseract_exclusion": any(
        ("tesseract.js-core" in ln or "tesseract-core-lstm" in ln or "tesseract-core-simd-lstm" in ln) for ln in excl_lines
    ),
    "has_temp_exclusions": {
        "!electron.vite.config.*.mjs": "!electron.vite.config.*.mjs" in yml_txt,
        "!_tmp_*": "!_tmp_*" in yml_txt,
        "!opt_env.json": "!opt_env.json" in yml_txt,
    },
}

# parse yaml via node + yaml package
node_js = r"""
const fs=require('fs');
const YAML=require('yaml');
const p=process.argv[1];
const doc=YAML.parse(fs.readFileSync(p,'utf8'));
const files=doc.files||[];
const tess=files.filter(x=>typeof x==='string'&&(x.includes('tesseract.js-core')||x.includes('tesseract-core-lstm')||x.includes('tesseract-core-simd-lstm')));
console.log(JSON.stringify({ok:true,appId:doc.appId,productName:doc.productName,filesCount:files.length,hasTesseractExclude:tess.length>0,tessExcludes:tess}));
"""
try:
    p = subprocess.run(
        [node, "-e", node_js, str(yml_path)],
        cwd=str(CHERRY),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
        creationflags=0x08000000,
    )
    hy["yaml_parse_node"] = {
        "rc": p.returncode,
        "stdout": p.stdout.decode("utf-8", errors="replace").strip(),
        "stderr": p.stderr.decode("utf-8", errors="replace").strip(),
    }
except Exception as e:
    hy["yaml_parse_node"] = {"error": repr(e)}

# tesseract.js-core pnpm package
tess_dirs = sorted((CHERRY / "node_modules/.pnpm").glob("tesseract.js-core@*/node_modules/tesseract.js-core"))
td = {}
if tess_dirs:
    d = tess_dirs[0]
    core_files = [
        "tesseract-core-simd-lstm.js",
        "tesseract-core-simd-lstm.wasm",
        "tesseract-core-lstm.js",
        "tesseract-core-lstm.wasm",
        "tesseract-core.js",
        "tesseract-core.wasm",
        "index.js",
    ]
    td = {
        "dir": str(d),
        "exists": d.exists(),
        "files": {f: {"exists": (d / f).exists(), "bytes": (d / f).stat().st_size if (d / f).exists() else None} for f in core_files},
        "all_core_present": all((d / f).exists() for f in core_files),
        "version": json.loads((d / "package.json").read_text(encoding="utf-8")).get("version") if (d / "package.json").exists() else None,
    }
else:
    td = {"exists": False, "glob_found": 0}
hy["tesseract_js_core"] = td

# stray files in cherry root
cherry_entries = sorted(os.listdir(CHERRY))
root_stray_names = ["0", "opt_env.json", "_tmp_e51_o2_verify.mts"]
root_stray_check = {n: (CHERRY / n).exists() for n in root_stray_names}
evconfig = [e for e in cherry_entries if e.startswith("electron.vite.config.") and e.endswith(".mjs")]
tmp_files = [e for e in cherry_entries if e.startswith("_tmp_")]
twisted = [e for e in cherry_entries if e.startswith("ersjopsaAppDataLocalTemprun_vitest") or e.startswith("rcmainservicesagentsserviceschannelssessionStreamIpc")]
hy["cherry_root"] = {
    "stray_present": root_stray_check,
    "electron_vite_config_mjs_present": evconfig,
    "tmp_prefix_present": tmp_files,
    "twisted_present": twisted,
    "all_strays_absent": (not any(root_stray_check.values())) and not evconfig and not tmp_files and not twisted,
    "root_entries": cherry_entries,
}

# quarantine stray hashes vs moves.json
moves = json.loads((HYG_EV / "moves.json").read_text(encoding="utf-8"))
q_stray = QUAR / "cherry-root-stray"
q_entries = sorted(os.listdir(q_stray)) if q_stray.exists() else []
q_hashes = {}
for e in q_entries:
    p = q_stray / e
    q_hashes[e] = {"size": p.stat().st_size if p.is_file() else None, "sha256": sha256_file(p) if p.is_file() else None}
move_map = {m["name"]: m for m in moves.get("stray", [])}
stray_cmp = []
for name, mv in move_map.items():
    qh = q_hashes.get(name)
    stray_cmp.append(
        {
            "name": name,
            "in_quarantine": qh is not None,
            "sha256_matches_moves_json": bool(qh and qh["sha256"] == mv["sha256"].upper()),
            "size_matches": bool(qh and qh["size"] == mv["size"]),
        }
    )
hy["quarantine_stray"] = {
    "count": len(q_entries),
    "entries": q_entries,
    "hashes": {k: v["sha256"] for k, v in q_hashes.items()},
    "comparison": stray_cmp,
    "all_match": len(stray_cmp) == 6 and all(x["in_quarantine"] and x["sha256_matches_moves_json"] and x["size_matches"] for x in stray_cmp),
}

# dist
dist_dir = CHERRY / "dist"
dist_entries = sorted(os.listdir(dist_dir)) if dist_dir.exists() else None
q_dist = QUAR / "dist_20261126"
q_dist_entries = sorted(os.listdir(q_dist)) if q_dist.exists() else []
bd = q_dist / "builder-debug.yml"
wu = q_dist / "win-unpacked"
wu_files = 0
wu_bytes = 0
if wu.exists():
    for dp, dn, fns in os.walk(wu):
        for fn in fns:
            p = Path(dp) / fn
            wu_files += 1
            wu_bytes += p.stat().st_size
hy["dist"] = {
    "dist_exists": dist_dir.exists(),
    "dist_entries": dist_entries,
    "dist_empty": dist_entries == [] if dist_entries is not None else True,
    "quarantine_entries": q_dist_entries,
    "builder_debug_size": bd.stat().st_size if bd.exists() else None,
    "builder_debug_sha256": sha256_file(bd) if bd.exists() else None,
    "builder_debug_matches_moves": (bool(bd.exists()) and sha256_file(bd) == moves["dist"]["builder_debug"]["sha256"].upper()),
    "win_unpacked_files": wu_files,
    "win_unpacked_bytes": wu_bytes,
    "win_unpacked_matches_moves": wu_files == moves["dist"]["win_unpacked"]["files"] and wu_bytes == moves["dist"]["win_unpacked"]["bytes"],
}
hy["dist"]["matches_doc"] = (
    hy["dist"]["dist_empty"]
    and hy["dist"]["builder_debug_matches_moves"]
    and hy["dist"]["win_unpacked_matches_moves"]
    and bd.exists()
    and wu.exists()
)

# unexpected installer artifacts in cherry root/dist
hy["installer_artifacts"] = {
    "setup_exe_in_cherry_root": [e for e in cherry_entries if e.lower().endswith(".exe")],
    "setup_in_dist": [],
}

# preflight_after evidence check
try:
    pf_after = (HYG_EV / "preflight_after.txt").read_text(encoding="utf-8", errors="replace")
    hy["preflight_after_evidence"] = {
        "has_306": "汇总: PASS=306 WARN=0 FAIL=0" in pf_after,
        "fail_lines": [ln.strip() for ln in pf_after.splitlines() if "[FAIL]" in ln or "[WARN]" in ln],
    }
except Exception as e:
    hy["preflight_after_evidence"] = {"error": repr(e)}

# module13 ui/data in source (not modified check) and staged
src_m13_data = ROOT / "modules/模块13_Homura-s-gun锚点契约/ui/data"
hy["module13_ui_data_source"] = {"exists": src_m13_data.exists()}

results["hygiene"] = hy

# ---------------- 5. environment / residual ----------------
envc = {}
# ports 23336, 8770
ports = {}
for port in [23336, 8770]:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    try:
        r = s.connect_ex(("127.0.0.1", port))
        ports[str(port)] = "open" if r == 0 else f"closed({r})"
    except Exception as e:
        ports[str(port)] = f"error:{e}"
    finally:
        s.close()
envc["ports"] = ports
try:
    p = subprocess.run(["tasklist"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, creationflags=0x08000000)
    txt = p.stdout.decode("gbk", errors="replace")
    envc["process_counts"] = {
        "electron.exe": len([l for l in txt.splitlines() if l.lower().startswith("electron.exe")]),
        "node.exe": len([l for l in txt.splitlines() if l.lower().startswith("node.exe")]),
    }
except Exception as e:
    envc["process_counts"] = {"error": repr(e)}
envc["signing_env_set"] = {
    k: bool(os.environ.get(k)) for k in ["WIN_SIGN", "CHERRY_CERT", "CSC_LINK", "CSC_KEY_PASSWORD"]
}
results["environment"] = envc

# check staging files referenced in doc
staging_files = sorted(p.name for p in STAGING_EV.iterdir()) if STAGING_EV.exists() else []
results["staging"]["doc_referenced_files"] = {
    "before_pack_run.json_exists": "before_pack_run.json" in staging_files,
    "all_listed": staging_files,
}

(OUT / "verify_result.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("DONE")
print(json.dumps({k: v for k, v in results["preflight"].items()}, ensure_ascii=False, indent=2))
