import json
import os
import re
import shutil
import subprocess
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NSH = os.path.join(CHERRY, "build", "nsis-installer.nsh")
OUT_DIR = r"D:\eureka_agent\test_reports\packaging_run_20261218\nsis_fix"
os.makedirs(OUT_DIR, exist_ok=True)

report = {"steps": {}}

# 1. NSIS 文件只读校验
raw = open(NSH, "rb").read()
text = raw.decode("utf-8")
no_bom = not raw.startswith(b"\xef\xbb\xbf")
ifndef_idx = text.find("!ifndef INSTALL_REGISTRY_KEY")
define_token = '!define INSTALL_REGISTRY_KEY "Software\\${APP_GUID}"'
define_idx = text.find(define_token)
use_idxs = [m.start() for m in re.finditer(r"\$\{INSTALL_REGISTRY_KEY\}", text)]
line_of = lambda idx: text.count("\n", 0, idx) + 1 if idx >= 0 else -1
report["steps"]["nsis_static"] = {
    "path": NSH,
    "bytes": len(raw),
    "utf8_decode": True,
    "no_bom": no_bom,
    "ifndef_idx": ifndef_idx,
    "ifndef_line": line_of(ifndef_idx),
    "define_idx": define_idx,
    "define_line": line_of(define_idx),
    "use_count": len(use_idxs),
    "use_lines": [line_of(i) for i in use_idxs],
    "define_before_first_use": define_idx >= 0 and len(use_idxs) > 0 and define_idx < min(use_idxs),
    "ifndef_before_define": ifndef_idx >= 0 and define_idx > ifndef_idx,
    "app_guid_value": "Software\\${APP_GUID}",
    "app_guid_from_cmdline": "NsisTarget.js:160 defines.APP_GUID=guid (passed via -DAPP_GUID=... before script parse)",
}

# 2. node --check
node = shutil.which("node") or r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
env = os.environ.copy()
for k in ["EUREKA_SPECTRUM_OFFSET", "EUREKA_SKIP_RUNTIME_STAGE", "EUREKA_INSTANCE_TAG"]:
    env.pop(k, None)

t0 = time.time()
cp = subprocess.run(
    [node, "--check", "scripts/packaging-preflight.js"],
    cwd=CHERRY,
    env=env,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    timeout=120,
    creationflags=0x08000000,
)
report["steps"]["node_check"] = {
    "rc": cp.returncode,
    "elapsed_s": round(time.time() - t0, 2),
    "stdout": cp.stdout,
    "stderr": cp.stderr,
}

# 3. preflight run
t0 = time.time()
cp2 = subprocess.run(
    [node, "scripts/packaging-preflight.js"],
    cwd=CHERRY,
    env=env,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    timeout=120,
    creationflags=0x08000000,
)
elapsed = time.time() - t0
combined = cp2.stdout + ("\n--- STDERR ---\n" + cp2.stderr if cp2.stderr else "")
preflight_out = os.path.join(OUT_DIR, "preflight_after_nsis_fix.txt")
with open(preflight_out, "w", encoding="utf-8") as f:
    f.write(
        f"# preflight run: nsis_fix\n# command: node scripts/packaging-preflight.js\n# cwd: {CHERRY}\n# rc: {cp2.returncode}\n# elapsed: {elapsed:.2f}s\n# node: {node}\n\n"
        + combined
    )
m = re.search(r"PASS=(\d+)\s+WARN=(\d+)\s+FAIL=(\d+)", combined)
report["steps"]["preflight"] = {
    "rc": cp2.returncode,
    "elapsed_s": round(elapsed, 2),
    "output_path": preflight_out,
    "summary": {"PASS": int(m.group(1)), "WARN": int(m.group(2)), "FAIL": int(m.group(3))} if m else None,
}

# 4. 最小 makensis 语法测试（含/不含兜底定义的对照）
makensis = r"C:\Users\jopsa\AppData\Local\electron-builder\Cache\nsis\nsis-3.0.4.1-nsis-3.0.4.1\Bin\makensis.exe"
report["steps"]["makensis_min"] = {"makensis": makensis, "exists": os.path.exists(makensis)}
if os.path.exists(makensis):
    base_script = """Unicode true
!include LogicLib.nsh
{fallback}
Name "nsis-fix-probe"
OutFile "{outfile}"
RequestExecutionLevel user
Section
  ReadRegStr $R0 HKLM "${{INSTALL_REGISTRY_KEY}}" InstallLocation
SectionEnd
"""
    fallback = (
        '!ifndef INSTALL_REGISTRY_KEY\r\n'
        '  !define INSTALL_REGISTRY_KEY "Software\\${APP_GUID}"\r\n'
        '!endif'
    )
    results = {}
    for label, fb in [("with_fallback", fallback), ("without_fallback", "")]:
        nsi = os.path.join(OUT_DIR, f"minimal_{label}.nsi")
        exe = os.path.join(OUT_DIR, f"minimal_{label}.exe")
        with open(nsi, "w", encoding="utf-8", newline="") as f:
            f.write(base_script.format(fallback=fb, outfile=exe.replace("\\", "\\\\")))
        t0 = time.time()
        r = subprocess.run(
            [makensis, "-INPUTCHARSET", "UTF8", "-WX", "-DAPP_GUID=00000000-0000-0000-0000-000000000000", nsi],
            cwd=os.path.dirname(makensis),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            creationflags=0x08000000,
        )
        results[label] = {
            "nsi": nsi,
            "rc": r.returncode,
            "elapsed_s": round(time.time() - t0, 2),
            "stdout_tail": "\n".join(r.stdout.splitlines()[-25:]),
            "stderr": r.stderr,
            "exe_exists": os.path.exists(exe),
        }
    report["steps"]["makensis_min"]["results"] = results

out_json = os.path.join(OUT_DIR, "verify_nsis_fix.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print(json.dumps(report, ensure_ascii=False, indent=2))
