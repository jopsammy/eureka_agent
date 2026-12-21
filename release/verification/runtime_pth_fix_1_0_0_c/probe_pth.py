import json
import os
import pathlib
import subprocess
import sys

OUTDIR = pathlib.Path(r"D:\eureka_agent\test_reports\runtime_pth_fix_1_0_0_c")
RT = r"D:\eureka_agent\cherry-studio-v1.9\resources\runtime"
PY = RT + r"\python\python.exe"

tmp = OUTDIR / "cwd_probe"
tmp.mkdir(parents=True, exist_ok=True)

env = dict(os.environ)
env.pop("PYTHONPATH", None)
env.pop("PYTHONHOME", None)
env["PYTHONIOENCODING"] = "utf-8"

cmds = [
    ("a_sys_path_findspec", [PY, "-c", "import sys,importlib.util; print(sys.path); print(importlib.util.find_spec('模块0_核适配层'))"]),
    ("b_kernel_status", [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--status"]),
]

all_ok = True
for name, cmd in cmds:
    r = subprocess.run(cmd, cwd=str(tmp), env=env, capture_output=True, timeout=60, creationflags=0x08000000)
    so = r.stdout.decode("utf-8", errors="replace")
    se = r.stderr.decode("utf-8", errors="replace")
    rec = {"name": name, "cmd": cmd, "cwd": str(tmp), "rc": r.returncode, "stdout": so, "stderr": se}
    (OUTDIR / (name + ".json")).write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print("===", name, "rc=", r.returncode)
    print(so[:1500])
    if se:
        print("STDERR:", se[:1500])
    if name == "a_sys_path_findspec":
        if "ModuleSpec" not in so:
            all_ok = False
    elif r.returncode != 0:
        all_ok = False

# b_bridge_help 结论（2026-12-19 实测）：u0_http_bridge 无 argparse / sys.argv 解析，
# `--help` 被忽略并直接进入 run_bridge()，实测 60s 未返回（TimeoutExpired），已由
# subprocess.run 精确终止自身子进程；不作为 rc=0 通过记录。
bridge_src = pathlib.Path(RT) / "modules" / "模块0_核适配层" / "u0_http_bridge.py"
text = bridge_src.read_text(encoding="utf-8")
finding = {
    "name": "b_bridge_help",
    "command_attempted": [PY, "-m", "模块0_核适配层.u0_http_bridge", "--help"],
    "observed": "timeout 60s (bridge ignored --help and entered run_bridge)",
    "evidence": {
        "argparse_occurrences": text.count("argparse"),
        "sys_argv_occurrences": text.count("sys.argv"),
        "double_dash_help_occurrences": text.count("--help"),
        "main_body_tail": text[text.rfind("def main"):][:420],
    },
    "verdict": "NOT_SUPPORTED_BY_PRODUCT (out of allowed write scope to add argparse)",
}
(OUTDIR / "b_bridge_help_finding.json").write_text(json.dumps(finding, ensure_ascii=False, indent=2), encoding="utf-8")

sys.exit(0 if all_ok else 1)
