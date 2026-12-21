# -*- coding: utf-8 -*-
"""Run one command with cleaned env (EUREKA_*/XDG_*/PYTHONPATH/PYTHONHOME/PYTHONSTARTUP removed from subprocess env only)
plus one-shot extra env overrides passed as KEY=VALUE args after meta_path. No window, timeout, capture log, write meta."""
import datetime
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CLEAN_PREFIXES = ("EUREKA_", "XDG_")
CLEAN_EXACT = ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP")


def clean_env():
    env = os.environ.copy()
    removed = []
    for k in list(env.keys()):
        if k.startswith(CLEAN_PREFIXES) or k in CLEAN_EXACT:
            env.pop(k, None)
            removed.append(k)
    return env, removed


def main():
    cmd = sys.argv[1]
    cwd = sys.argv[2]
    log_path = sys.argv[3]
    timeout = float(sys.argv[4])
    meta_path = sys.argv[5]
    overrides = {}
    for kv in sys.argv[6:]:
        if "=" not in kv:
            raise SystemExit("bad extra env (expect KEY=VALUE): " + kv)
        k, v = kv.split("=", 1)
        overrides[k] = v
    create_no_window = 0x08000000 if os.name == "nt" else 0
    env, removed = clean_env()
    prior_values = {k: env.get(k) for k in overrides}
    env.update(overrides)
    t0 = time.time()
    with open(log_path, "wb") as f:
        p = subprocess.Popen(
            cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, shell=True, creationflags=create_no_window,
        )
        try:
            rc = p.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            p.kill()
            rc = p.wait()
            timed_out = True
    elapsed = time.time() - t0
    meta = {
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "command": cmd,
        "cwd": cwd,
        "log": log_path,
        "timeout_s": timeout,
        "create_no_window": bool(create_no_window),
        "env_removed_from_subprocess": removed,
        "extra_env_overrides_subprocess_only": overrides,
        "extra_env_prior_values_in_parent": prior_values,
        "rc": rc,
        "timed_out": timed_out,
        "elapsed_s": round(elapsed, 2),
    }
    if os.path.exists(log_path):
        raw = open(log_path, "rb").read()
        meta["log_bytes"] = len(raw)
        meta["log_lines"] = len(raw.decode("utf-8", errors="replace").splitlines())
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("META=" + json.dumps(meta, ensure_ascii=False))
    sys.exit(0 if rc == 0 and not timed_out else 1)


if __name__ == "__main__":
    main()
