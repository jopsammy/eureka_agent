# E9R3 O3: RED-side run under temp XDG_CONFIG_HOME (pre-R3 config copy); global config untouched.
import json
import os
import subprocess
import time

BIN = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
DIR = r"D:\eureka_agent"
OUTDIR = r"D:\eureka_agent\test_reports\f19_live"
TMPCFG = os.path.join(OUTDIR, "e9r3_o3_tmpcfg")

job_path = os.path.join(OUTDIR, "e9r3_o3_red_job.md")
with open(job_path, encoding="utf-8") as fh:
    prompt = fh.read().strip()
prompt = prompt.replace("\r", " ").replace("\n", " ")

stdout_path = os.path.join(OUTDIR, "e9r3_o3_red.stdout.jsonl")
stderr_path = os.path.join(OUTDIR, "e9r3_o3_red.stderr.log")
pid_path = os.path.join(OUTDIR, "e9r3_o3_red.pid")
meta_path = os.path.join(OUTDIR, "e9r3_o3_red.meta.json")

env = dict(os.environ)
env["XDG_CONFIG_HOME"] = TMPCFG

argv = [BIN, "run", "--pure", "--auto", "--dir", DIR, "--format", "json", prompt]
t0 = time.time()
with open(stdout_path, "wb") as out, open(stderr_path, "wb") as err:
    proc = subprocess.Popen(argv, cwd=DIR, env=env, stdout=out, stderr=err)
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
    "label": "e9r3_o3_red",
    "pid": proc.pid,
    "status": status,
    "rc": rc,
    "elapsed_s": elapsed,
    "job": job_path,
    "stdout": stdout_path,
    "stderr": stderr_path,
    "xdg_config_home": TMPCFG,
    "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
}
with open(meta_path, "w", encoding="utf-8") as fh:
    fh.write(json.dumps(meta, ensure_ascii=False, indent=2))
print(json.dumps(meta, ensure_ascii=False))
