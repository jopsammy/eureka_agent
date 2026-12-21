import hashlib
import json
import os
import shutil
import subprocess
import time

node = shutil.which("node") or shutil.which("node.exe")
cwd = r"D:\eureka_agent\cherry-studio-v1.9"
out_dir = r"D:\eureka_agent\test_reports\packaging_prep_20261218\gui_timeout_stale_fix"
out_file = os.path.join(cwd, "out", "main", "index.js")
log_path = os.path.join(out_dir, "electron_vite_build.txt")
pre_post_path = os.path.join(out_dir, "out_main_index_hash.json")
backup_path = os.path.join(out_dir, "out_main_index.pre.bak")


def stat_file(path):
    st = os.stat(path)
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    with open(path, "rb") as fh:
        data = fh.read()
    return {
        "path": path,
        "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
        "mtime_epoch": st.st_mtime,
        "size": st.st_size,
        "sha256": h.hexdigest(),
        "contains_model_context_overflow": b"model_context_overflow" in data,
    }


pre = stat_file(out_file)
shutil.copy2(out_file, backup_path)

env = os.environ.copy()
env.pop("EUREKA_SPECTRUM_OFFSET", None)

args = [node, "node_modules/electron-vite/bin/electron-vite.js", "build"]
t0 = time.time()
rc = None
timed_out = False
try:
    proc = subprocess.run(
        args,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=290,
        creationflags=0x08000000,
    )
    rc = proc.returncode
    text = proc.stdout + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else "")
except subprocess.TimeoutExpired as exc:
    rc = "TIMEOUT"
    timed_out = True
    text = f"TIMEOUT after 290s\n{exc.stdout or ''}\n{exc.stderr or ''}"
elapsed = round(time.time() - t0, 2)

with open(log_path, "w", encoding="utf-8") as fh:
    fh.write(
        f"CMD: {' '.join(args)}\nCWD: {cwd}\n"
        f"EUREKA_SPECTRUM_OFFSET (cleared): {env.get('EUREKA_SPECTRUM_OFFSET')!r}\n"
        f"RC: {rc}\nELAPSED: {elapsed}s\nTIMED_OUT: {timed_out}\n\n{text}\n"
    )

post = stat_file(out_file)
summary = {"pre": pre, "post": post, "rc": rc, "elapsed": elapsed, "timed_out": timed_out}
with open(pre_post_path, "w", encoding="utf-8") as fh:
    json.dump(summary, fh, ensure_ascii=False, indent=2)

print("RC:", rc, "ELAPSED:", elapsed, "TIMED_OUT:", timed_out)
print("PRE:", json.dumps(pre, ensure_ascii=False))
print("POST:", json.dumps(post, ensure_ascii=False))
print("LOG:", log_path, "SUMMARY:", pre_post_path)
print("BACKUP:", backup_path)
