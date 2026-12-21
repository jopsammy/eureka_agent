import json
import pathlib
import subprocess
import time

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
EVID = pathlib.Path(r"D:\eureka_agent\test_reports\packaging_prep_20261218\prepack_recheck\run2")
RUNNER = str(EVID / "run_before_pack_r2.js")

started = time.time()
timed_out = False
try:
    proc = subprocess.run(
        [NODE, RUNNER],
        cwd=CHERRY,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=280,
    )
    rc = proc.returncode
    stdout = proc.stdout
    stderr = proc.stderr
except subprocess.TimeoutExpired as exc:
    timed_out = True
    rc = None
    stdout = exc.stdout or ""
    stderr = exc.stderr or ""
    if isinstance(stdout, bytes):
        stdout = stdout.decode("utf-8", "replace")
    if isinstance(stderr, bytes):
        stderr = stderr.decode("utf-8", "replace")

elapsed = round(time.time() - started, 2)
(EVID / "before_pack_r2.stdout.log").write_text(stdout, encoding="utf-8")
(EVID / "before_pack_r2.stderr.log").write_text(stderr, encoding="utf-8")
summary = {
    "command": [NODE, RUNNER],
    "cwd": CHERRY,
    "rc": rc,
    "timed_out": timed_out,
    "elapsed_seconds": elapsed,
    "stdout_bytes": len(stdout.encode("utf-8")),
    "stderr_bytes": len(stderr.encode("utf-8")),
    "stdout_tail": stdout[-2000:],
    "stderr_tail": stderr[-2000:],
}
(EVID / "before_pack_run_r2.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(
    json.dumps(
        {
            "rc": rc,
            "timed_out": timed_out,
            "elapsed_seconds": elapsed,
            "stdout_bytes": summary["stdout_bytes"],
            "stderr_bytes": summary["stderr_bytes"],
            "stdout_tail": summary["stdout_tail"][-1200:],
            "stderr_tail": summary["stderr_tail"],
        },
        ensure_ascii=False,
        indent=2,
    )
)
