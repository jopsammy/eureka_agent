import json
import os
import pathlib
import subprocess

OUTDIR = pathlib.Path(r"D:\eureka_agent\test_reports\runtime_pth_fix_1_0_0_c")
RT = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\resources\runtime")
PY = str(RT / "python" / "python.exe")
tmp = OUTDIR / "cwd_probe"
tmp.mkdir(exist_ok=True)
env = dict(os.environ)
env.pop("PYTHONPATH", None)
env.pop("PYTHONHOME", None)
env["PYTHONIOENCODING"] = "utf-8"
code = "import sys; sys.path.insert(0, %r); import bridge_guardian; print(bridge_guardian.__file__)" % str(RT)
r = subprocess.run([PY, "-c", code], cwd=str(tmp), env=env, capture_output=True, timeout=30, creationflags=0x08000000)
rec = {
    "cmd": [PY, "-c", code],
    "cwd": str(tmp),
    "rc": r.returncode,
    "stdout": r.stdout.decode("utf-8", errors="replace"),
    "stderr": r.stderr.decode("utf-8", errors="replace")[:2000],
}
(OUTDIR / "bridge_guardian_import_after_staging.json").write_text(
    json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(rec, ensure_ascii=False, indent=2))
