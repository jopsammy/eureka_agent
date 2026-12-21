import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys

REPO = r"D:\eureka_agent"
CH = r"D:\eureka_agent\cherry-studio-v1.9"
BUILD = r"D:\eureka_agent\test_reports\release_1_0_0_c\build"
os.makedirs(BUILD, exist_ok=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ftext(path):
    return open(path, encoding="utf-8", errors="replace").read()


res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "checks": {}}
ok = True

pkg = json.load(open(os.path.join(CH, "package.json"), encoding="utf-8"))
res["package_version"] = pkg.get("version")
res["checks"]["version_is_1_0_0_c"] = pkg.get("version") == "1.0.0-c"
ok &= res["checks"]["version_is_1_0_0_c"]

# before-pack
bp_p = os.path.join(CH, "scripts", "before-pack.js")
bp = ftext(bp_p)
res["before_pack"] = {
    "path": bp_p,
    "contains_rel_modules": "..\\\\modules" in bp,
    "contains_bridge_guardian": "bridge_guardian.py" in bp,
    "contains_stageRuntimeRootDeps": "stageRuntimeRootDeps" in bp,
    "contains_normalizePythonPth": "normalizePythonPth" in bp,
}
res["checks"]["before_pack_all"] = all(res["before_pack"][k] for k in ["contains_rel_modules", "contains_bridge_guardian", "contains_stageRuntimeRootDeps", "contains_normalizePythonPth"])
ok &= res["checks"]["before_pack_all"]

# pth staged
pth = os.path.join(CH, "resources", "runtime", "python", "python313._pth")
pth_txt = ftext(pth) if os.path.exists(pth) else ""
res["staged_pth"] = {"path": pth, "text": pth_txt, "has_rel_modules": "..\\modules" in pth_txt.replace("/", "\\"), "has_drive_abs": any(line.strip()[:1].isalpha() and line.strip()[1:2] == ":" for line in pth_txt.splitlines() if line.strip())}
res["checks"]["staged_pth_ok"] = res["staged_pth"]["has_rel_modules"] and not res["staged_pth"]["has_drive_abs"]
ok &= res["checks"]["staged_pth_ok"]

# bridge_guardian source vs staged
bg_src = os.path.join(REPO, "bridge_guardian.py")
bg_staged = os.path.join(CH, "resources", "runtime", "bridge_guardian.py")
res["bridge_guardian"] = {
    "source": {"path": bg_src, "exists": os.path.exists(bg_src), "size": os.path.getsize(bg_src) if os.path.exists(bg_src) else None, "sha256": sha256(bg_src) if os.path.exists(bg_src) else None},
    "staged": {"path": bg_staged, "exists": os.path.exists(bg_staged), "size": os.path.getsize(bg_staged) if os.path.exists(bg_staged) else None, "sha256": sha256(bg_staged) if os.path.exists(bg_staged) else None},
}
res["bridge_guardian"]["same_sha"] = res["bridge_guardian"]["source"]["sha256"] == res["bridge_guardian"]["staged"]["sha256"] and res["bridge_guardian"]["source"]["sha256"] is not None
res["checks"]["bridge_guardian_ok"] = res["bridge_guardian"]["same_sha"]
ok &= res["checks"]["bridge_guardian_ok"]

# aep/pool.py
pool = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "aep", "pool.py")
pool_t = ftext(pool) if os.path.exists(pool) else ""
res["aep_pool"] = {
    "path": pool,
    "mtime": datetime.datetime.fromtimestamp(os.stat(pool).st_mtime).isoformat(timespec="seconds") if os.path.exists(pool) else None,
    "sha256": sha256(pool) if os.path.exists(pool) else None,
    "has_new_entry": "模块i_EurekaProkaryon.aep.shard_worker" in pool_t,
    "has_old_bare_cmd": '"-m", "aep.shard_worker"' in pool_t,
    "worker_cmd_lines": [l.strip() for l in pool_t.splitlines() if "模块i_EurekaProkaryon.aep.shard_worker" in l or "aep.shard_worker" in l][:10],
}
res["checks"]["aep_pool_ok"] = res["aep_pool"]["has_new_entry"] and not res["aep_pool"]["has_old_bare_cmd"]
ok &= res["checks"]["aep_pool_ok"]

# diagnostics source markers
diag = os.path.join(CH, "src", "main", "services", "EurekaDiagnostics.ts")
dt = ftext(diag) if os.path.exists(diag) else ""
res["eureka_diagnostics_src"] = {
    "path": diag,
    "exists": os.path.exists(diag),
    "mtime": datetime.datetime.fromtimestamp(os.stat(diag).st_mtime).isoformat(timespec="seconds") if os.path.exists(diag) else None,
    "has_eureka_diagnostics_export": "eureka-diagnostics:export" in dt,
    "has_Eureka_Diagnostics": "Eureka-Diagnostics" in dt,
    "has_EurekaDiagnostics": "EurekaDiagnostics" in dt,
}
res["checks"]["diagnostics_src_ok"] = res["eureka_diagnostics_src"]["has_eureka_diagnostics_export"] and res["eureka_diagnostics_src"]["has_Eureka_Diagnostics"]
ok &= res["checks"]["diagnostics_src_ok"]

# renderer locale strings (source scan) for 导出诊断包
locale_hits = []
src_root = os.path.join(CH, "src")
if os.path.isdir(src_root):
    for dp, dn, fn in os.walk(src_root):
        for f in fn:
            if f.endswith((".json", ".ts", ".tsx", ".yml", ".yaml")):
                fp = os.path.join(dp, f)
                try:
                    t = open(fp, encoding="utf-8", errors="replace").read()
                except OSError:
                    continue
                if "导出诊断包" in t:
                    locale_hits.append(os.path.relpath(fp, CH))
res["renderer_locale_source_hits"] = sorted(locale_hits)[:20]

# nsis
nsh = os.path.join(CH, "build", "nsis-installer.nsh")
nt = ftext(nsh)
res["nsis"] = {
    "path": nsh,
    "mtime": datetime.datetime.fromtimestamp(os.stat(nsh).st_mtime).isoformat(timespec="seconds"),
    "has_8gb_text": "系统最小内存建议为 8GB" in nt,
    "has_2nd_visual_markers": all(k in nt for k in ["白底", "钢蓝"]),
    "has_white_bg": '"FFFFFF"' in nt,
    "has_steel_blue": '"3F6E8C"' in nt,
}
import re
res["nsis"]["font_vars_guarded"] = bool(re.search(r"!ifndef BUILD_UNINSTALLER\s*\r?\n\s*Var EurekaUiFontHero\s*\r?\n\s*Var EurekaUiFontAlertTitle\s*\r?\n\s*Var EurekaUiFontNotice\s*\r?\n\s*Var EurekaUiFontBody\s*\r?\n\s*!endif", nt))
res["checks"]["nsis_ok"] = res["nsis"]["has_8gb_text"] and res["nsis"]["font_vars_guarded"] and res["nsis"]["has_2nd_visual_markers"]
ok &= res["checks"]["nsis_ok"]

# provider source
pc = os.path.normpath(os.path.join(CH, "..", "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json"))
dd = json.load(open(pc, encoding="utf-8"))
ctx = dd.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
res["provider_contract_source"] = {"path": pc, "context": ctx, "sha256": sha256(pc)}
res["checks"]["provider_source_ok"] = ctx == 1000000 and res["provider_contract_source"]["sha256"] == "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155"
ok &= res["checks"]["provider_source_ok"]

# openapi
op = os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json")
res["openapi_spec"] = {"path": op, "sha256": sha256(op), "unchanged": sha256(op) == "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"}
res["checks"]["openapi_unchanged"] = res["openapi_spec"]["unchanged"]
ok &= res["checks"]["openapi_unchanged"]

# node --check
node = shutil.which("node") or r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
checks = {}
for rel in ["scripts/before-pack.js", "scripts/packaging-preflight.js"]:
    cp = subprocess.run([node, "--check", rel], cwd=CH, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, creationflags=0x08000000)
    checks[rel] = {"rc": cp.returncode, "stderr": cp.stderr}
    ok &= cp.returncode == 0
res["node_check"] = checks
res["ALL_OK"] = bool(ok)

with open(os.path.join(BUILD, "source_verify.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

lines = [
    f"source verify (1.0.0-c) @ {res['timestamp']}",
    f"package.json version = {res['package_version']} ok={res['checks']['version_is_1_0_0_c']}",
    "before-pack: " + json.dumps(res["before_pack"], ensure_ascii=False),
    "staged pth: " + json.dumps(res["staged_pth"], ensure_ascii=False),
    "bridge_guardian: " + json.dumps(res["bridge_guardian"], ensure_ascii=False),
    "aep pool: " + json.dumps(res["aep_pool"], ensure_ascii=False),
    "diagnostics src: " + json.dumps(res["eureka_diagnostics_src"], ensure_ascii=False),
    "renderer locale src hits (导出诊断包): " + json.dumps(res["renderer_locale_source_hits"], ensure_ascii=False),
    "nsis: " + json.dumps(res["nsis"], ensure_ascii=False),
    "provider source: " + json.dumps(res["provider_contract_source"], ensure_ascii=False),
    "openapi: " + json.dumps(res["openapi_spec"], ensure_ascii=False),
]
for rel, c in checks.items():
    lines.append(f"node --check {rel}: rc={c['rc']} stderr={c['stderr'].strip()!r}")
lines.append(f"ALL_OK={res['ALL_OK']}")
with open(os.path.join(BUILD, "source_verify.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if ok else 1)
