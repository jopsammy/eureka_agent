import json
import os
import subprocess
import sys
import time

BIN = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
DIR = r"D:\eureka_agent"
OUTDIR = r"D:\eureka_agent\test_reports\f19_live"

label = sys.argv[1]
job_path = sys.argv[2]
with open(job_path, encoding="utf-8") as fh:
    prompt = fh.read().strip()
prompt = prompt.replace("\r", " ").replace("\n", " ")

stdout_path = os.path.join(OUTDIR, "e9r3b_explore_%s.stdout.jsonl" % label)
stderr_path = os.path.join(OUTDIR, "e9r3b_explore_%s.stderr.log" % label)
pid_path = os.path.join(OUTDIR, "e9r3b_explore_%s.pid" % label)
meta_path = os.path.join(OUTDIR, "e9r3b_explore_%s.meta.json" % label)

argv = [BIN, "run", "--pure", "--auto", "--dir", DIR, "--format", "json", prompt]
t0 = time.time()
with open(stdout_path, "wb") as out, open(stderr_path, "wb") as err:
    proc = subprocess.Popen(argv, cwd=DIR, stdout=out, stderr=err)
    with open(pid_path, "w") as pf:
        pf.write(str(proc.pid))
    status = "exited"
    try:
        rc = proc.wait(timeout=420)
    except subprocess.TimeoutExpired:
        rc = None
        status = "timeout-left-running"
elapsed = round(time.time() - t0, 2)

meta = {
    "label": label,
    "pid": proc.pid,
    "status": status,
    "rc": rc,
    "elapsed_s": elapsed,
    "job": job_path,
    "stdout": stdout_path,
    "stderr": stderr_path,
    "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
}
with open(meta_path, "w", encoding="utf-8") as fh:
    fh.write(json.dumps(meta, ensure_ascii=False, indent=2))
print(json.dumps(meta, ensure_ascii=False))
