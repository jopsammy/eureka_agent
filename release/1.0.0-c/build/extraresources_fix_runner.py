import json
import os
import re
import subprocess
import sys
from datetime import datetime

ROOT = r"D:\eureka_agent\cherry-studio-v1.9"
OUT_DIR = r"D:\eureka_agent\test_reports\release_1_0_0_c\build"
NO_WINDOW = 0x08000000


def run_node(args, timeout=180):
    proc = subprocess.run(
        ["node"] + args,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=NO_WINDOW,
    )
    return proc.returncode, proc.stdout, proc.stderr


result = {
    "timestamp": datetime.now().isoformat(timespec="seconds"),
    "workdir": ROOT,
    "node_check": {},
    "preflight": {},
}

for script in ["scripts/packaging-preflight.js", "scripts/before-pack.js"]:
    rc, out, err = run_node(["--check", script], timeout=60)
    result["node_check"][script] = {"rc": rc, "stdout": out.strip(), "stderr": err.strip()}

preflight_rc, preflight_out, preflight_err = run_node(["scripts/packaging-preflight.js"], timeout=180)
full_text = preflight_out + ("\n[STDERR]\n" + preflight_err if preflight_err else "")
txt_path = os.path.join(OUT_DIR, "extraresources_fix.preflight_after.txt")
with open(txt_path, "w", encoding="utf-8") as f:
    f.write(full_text)

summary_match = re.search(r"汇总:\s*PASS=(\d+)\s*WARN=(\d+)\s*FAIL=(\d+)", preflight_out)
new_keywords = ["bridge_guardian.py 映射", "RUNTIME_ROOT_DEP_FILES 与 extraResources"]
new_assertions = [line.strip() for line in preflight_out.splitlines() if any(k in line for k in new_keywords)]
fail_lines = [line.strip() for line in preflight_out.splitlines() if "[FAIL]" in line]

result["preflight"] = {
    "rc": preflight_rc,
    "summary": (
        {"PASS": int(summary_match.group(1)), "WARN": int(summary_match.group(2)), "FAIL": int(summary_match.group(3))}
        if summary_match
        else None
    ),
    "new_assertions": new_assertions,
    "new_pass_count": sum(1 for line in new_assertions if line.startswith("[PASS]")),
    "fail_lines": fail_lines,
    "stderr": preflight_err.strip()[:2000],
    "output_file": txt_path.replace("\\", "/"),
}

json_path = os.path.join(OUT_DIR, "extraresources_fix.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(json.dumps(result, ensure_ascii=False, indent=2))
sys.exit(0)
