import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

CH = r"D:\eureka_agent\cherry-studio-v1.9"
BUILD = r"D:\eureka_agent\test_reports\release_1_0_0_b\build"
os.makedirs(BUILD, exist_ok=True)

res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "checks": {}}
ok = True

pkg = json.load(open(os.path.join(CH, "package.json"), encoding="utf-8"))
res["package_version"] = pkg.get("version")
res["checks"]["version_is_1_0_0_b"] = pkg.get("version") == "1.0.0-b"
ok &= res["checks"]["version_is_1_0_0_b"]

erm = os.path.join(CH, "src", "main", "services", "EurekaRuntimeManager.ts")
t = open(erm, encoding="utf-8", errors="replace").read()
markers = ["RESOURCE_GATE_MB", "RESOURCE_WARN_MB", "3072", "6144", "resource_tight", "warning"]
res["eureka_runtime_manager"] = {
    "path": erm,
    "mtime": datetime.datetime.fromtimestamp(os.stat(erm).st_mtime).isoformat(timespec="seconds"),
    "markers": {m: (m in t) for m in markers},
}
res["checks"]["erm_markers_all"] = all(res["eureka_runtime_manager"]["markers"].values())
ok &= res["checks"]["erm_markers_all"]

nsh = os.path.join(CH, "build", "nsis-installer.nsh")
nt = open(nsh, encoding="utf-8", errors="replace").read()
font_guard = re.search(
    r"!ifndef BUILD_UNINSTALLER\s*\r?\n\s*Var EurekaUiFontHero\s*\r?\n\s*Var EurekaUiFontAlertTitle\s*\r?\n\s*Var EurekaUiFontNotice\s*\r?\n\s*Var EurekaUiFontBody\s*\r?\n\s*!endif",
    nt,
)
res["nsis"] = {
    "path": nsh,
    "mtime": datetime.datetime.fromtimestamp(os.stat(nsh).st_mtime).isoformat(timespec="seconds"),
    "has_8gb_text": "系统最小内存建议为 8GB" in nt,
    "font_vars_guarded_by_ifndef_build_uninstaller": bool(font_guard),
}
res["checks"]["nsis_all"] = res["nsis"]["has_8gb_text"] and res["nsis"]["font_vars_guarded_by_ifndef_build_uninstaller"]
ok &= res["checks"]["nsis_all"]

pc = os.path.normpath(os.path.join(CH, "..", "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json"))
d = json.load(open(pc, encoding="utf-8"))
ctx = d.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
sha = hashlib.sha256(open(pc, "rb").read()).hexdigest()
res["provider_contract_source"] = {"path": pc, "context": ctx, "sha256": sha}
res["checks"]["provider_context_1000000"] = ctx == 1000000
res["checks"]["provider_sha_expected"] = sha == "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155"
ok &= res["checks"]["provider_context_1000000"] and res["checks"]["provider_sha_expected"]

node = shutil.which("node") or r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
checks = {}
for rel in ["scripts/before-pack.js", "scripts/packaging-preflight.js"]:
    cp = subprocess.run([node, "--check", rel], cwd=CH, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, creationflags=0x08000000)
    checks[rel] = {"rc": cp.returncode, "stderr": cp.stderr}
    ok &= cp.returncode == 0
res["node_check"] = checks
res["ALL_OK"] = bool(ok)

with open(os.path.join(BUILD, "source_verify_attempt2.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

lines = [f"source verify (attempt2) @ {res['timestamp']}"]
lines.append(f"package.json version = {res['package_version']} ok={res['checks']['version_is_1_0_0_b']}")
lines.append("EurekaRuntimeManager.ts: " + json.dumps(res["eureka_runtime_manager"], ensure_ascii=False))
lines.append("nsis: " + json.dumps(res["nsis"], ensure_ascii=False))
lines.append("provider_contract source: " + json.dumps(res["provider_contract_source"], ensure_ascii=False))
for rel, c in checks.items():
    lines.append(f"node --check {rel}: rc={c['rc']} stderr={c['stderr'].strip()!r}")
lines.append(f"ALL_OK={res['ALL_OK']}")
with open(os.path.join(BUILD, "source_verify_attempt2.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if ok else 1)
