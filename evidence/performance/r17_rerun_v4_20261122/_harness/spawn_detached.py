# -*- coding: utf-8 -*-
"""Detached launcher for long R17 runs (no window, own stdout/stderr files).

Usage:
  python spawn_detached.py --stdout <path> --stderr <path> --pidfile <path> \
      [--env KEY=VALUE ...] -- <command> [args...]

Spawns with DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP so the parent shell does
not wait on it; the child inherits this process env (plus --env overrides).
"""
import json
import os
import subprocess
import sys
import time

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


def main(argv):
    out = {"stdout": None, "stderr": None, "pidfile": None, "env": {}, "cmd": None}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            i += 1
            break
        if a in ("--stdout", "--stderr", "--pidfile") and i + 1 < len(argv):
            out[a.lstrip("-")] = argv[i + 1]
            i += 2
            continue
        if a == "--env" and i + 1 < len(argv):
            kv = argv[i + 1]
            if "=" in kv:
                k, v = kv.split("=", 1)
                out["env"][k] = v
            i += 2
            continue
        i += 1
    cmd = argv[i:]
    if not cmd:
        raise SystemExit("no command given")
    env = dict(os.environ)
    env.update(out["env"])

    for key in ("stdout", "stderr"):
        if out.get(key):
            os.makedirs(os.path.dirname(os.path.abspath(out[key])), exist_ok=True)
    so = open(out["stdout"], "ab") if out.get("stdout") else subprocess.DEVNULL
    se = open(out["stderr"], "ab") if out.get("stderr") else subprocess.DEVNULL
    try:
        proc = subprocess.Popen(
            cmd, env=env, stdin=subprocess.DEVNULL, stdout=so, stderr=se,
            creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
            close_fds=True)
    finally:
        for fh in (so, se):
            if hasattr(fh, "close"):
                fh.close()
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "pid": proc.pid, "cmd": cmd,
           "stdout": out.get("stdout"), "stderr": out.get("stderr"),
           "env_keys": sorted(out["env"].keys())}
    if out.get("pidfile"):
        with open(out["pidfile"], "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
