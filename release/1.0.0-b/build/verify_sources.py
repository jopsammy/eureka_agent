import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_b"
BUILD = os.path.join(REL, "build")
os.makedirs(BUILD, exist_ok=True)

res = {"timestamp": datetime.datetime.now().isoformat(timespec="seconds"), "checks": {}}
ok = True

# package version
pkg_p = os.path.join(CH, "package.json")
pkg = json.load(open(pkg_p, encoding="utf-8"))
res["package_version"] = pkg.get("version")
res["checks"]["version_is_1_0_0_b"] = pkg.get("version") == "1.0.0-b"
ok &= res["checks"]["version_is_1_0_0_b"]

# EurekaRuntimeManager.ts
erm = os.path.join(CH, "src", "main", "services", "EurekaRuntimeManager.ts")
t = open(erm, encoding="utf-8", errors="replace").read()
erm_markers = ["RESOURCE_GATE_MB", "RESOURCE_WARN_MB", "3072", "6144", "resource_tight", "warning"]
res["eureka_runtime_manager"] = {
    "path": erm,
    "mtime": datetime.datetime.fromtimestamp(os.stat(erm).st_mtime).isoformat(timespec="seconds"),
    "markers": {m: (m in t) for m in erm_markers},
}
res["checks"]["erm_markers_all"] = all(res["eureka_runtime_manager"]["markers"].values())
ok &= res["checks"]["erm_markers_all"]

# nsis 8GB text
nsh = os.path.join(CH, "build", "nsis-installer.nsh")
nt = open(nsh, encoding="utf-8", errors="replace").read()
res["nsis"] = {
    "path": nsh,
    "mtime": datetime.datetime.fromtimestamp(os.stat(nsh).st_mtime).isoformat(timespec="seconds"),
    "has_8gb_text": "系统最小内存建议为 8GB" in nt,
    "has_8gb_highlight_comment": "8GB 内存提醒高亮框" in nt,
}
res["checks"]["nsis_8gb_text"] = res["nsis"]["has_8gb_text"]
ok &= res["checks"]["nsis_8gb_text"]

# provider contract source
pc = os.path.normpath(os.path.join(CH, "..", "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json"))
d = json.load(open(pc, encoding="utf-8"))
ctx = d.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
res["provider_contract_source"] = {
    "path": pc,
    "context": ctx,
    "sha256": hashlib.sha256(open(pc, "rb").read()).hexdigest(),
    "mtime": datetime.datetime.fromtimestamp(os.stat(pc).st_mtime).isoformat(timespec="seconds"),
}
res["checks"]["provider_context_1000000"] = ctx == 1000000
ok &= res["checks"]["provider_context_1000000"]

# node --check
node = shutil.which("node") or r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
checks = {}
for rel in ["scripts/before-pack.js", "scripts/packaging-preflight.js"]:
    cp = subprocess.run(
        [node, "--check", rel],
        cwd=CH,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        creationflags=0x08000000,
    )
    checks[rel] = {"rc": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr}
    ok &= cp.returncode == 0
res["node_check"] = checks
res["node"] = node
res["ALL_OK"] = bool(ok)

with open(os.path.join(BUILD, "source_verify.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

lines = [f"source verify @ {res['timestamp']}"]
lines.append(f"package.json version = {res['package_version']} (ok={res['checks']['version_is_1_0_0_b']})")
lines.append("EurekaRuntimeManager.ts: " + json.dumps(res["eureka_runtime_manager"], ensure_ascii=False))
lines.append("nsis: " + json.dumps(res["nsis"], ensure_ascii=False))
lines.append("provider_contract source: " + json.dumps(res["provider_contract_source"], ensure_ascii=False))
for rel, c in checks.items():
    lines.append(f"node --check {rel}: rc={c['rc']} stderr={c['stderr'].strip()!r}")
lines.append(f"ALL_OK={res['ALL_OK']}")
with open(os.path.join(BUILD, "source_verify.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if ok else 1)
