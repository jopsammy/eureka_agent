# -*- coding: utf-8 -*-
import os, subprocess, shutil, time

log_dir = r"D:\eureka_agent\test_reports\incident_20261217_oom\fix"
os.makedirs(log_dir, exist_ok=True)
log_path = os.path.join(log_dir, "build_out.log")
cwd = r"D:\eureka_agent\cherry-studio-v1.9"
env = dict(os.environ)
env.pop("NODE_OPTIONS", None)
env["EUREKA_SPECTRUM_OFFSET"] = env.get("EUREKA_SPECTRUM_OFFSET", "0")
pnpm = shutil.which("pnpm.cmd") or shutil.which("pnpm") or "pnpm.cmd"
cmd = [pnpm, "exec", "electron-vite", "build"]
t0 = time.time()
with open(log_path, "w", encoding="utf-8", errors="replace") as f:
    f.write(">>> " + " ".join(cmd) + "\n")
    f.flush()
    proc = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT,
                          creationflags=0x08000000)
    f.write(f"\nEXIT_CODE = {proc.returncode} elapsed={time.time()-t0:.2f}s\n")
print("rc=", proc.returncode, "elapsed=", round(time.time()-t0, 2))
lines = open(log_path, encoding="utf-8", errors="replace").read().splitlines()
print("\n".join(lines[-12:]))
