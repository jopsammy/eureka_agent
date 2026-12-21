import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"D:\eureka_agent\test_reports\release_1_0_0_b\final_verify")
node = shutil.which("node")
cmd = [node, r"node_modules\tsx\dist\cli.mjs", "scripts/generate-openapi-spec.ts", "--check"]
t0 = time.time()
proc = subprocess.run(
    cmd,
    cwd=str(ROOT),
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    timeout=120,
    creationflags=0x08000000,
)
meta = {"cmd": cmd, "cwd": str(ROOT), "rc": proc.returncode, "elapsed_s": round(time.time() - t0, 2)}
(OUT / "openapi_check.stdout.txt").write_text(proc.stdout, encoding="utf-8")
(OUT / "openapi_check.stderr.txt").write_text(proc.stderr, encoding="utf-8")
(OUT / "openapi_check.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(meta, ensure_ascii=True))
print(proc.stdout.encode("ascii", "replace").decode("ascii"))
print(proc.stderr.encode("ascii", "replace").decode("ascii")[:1000])
