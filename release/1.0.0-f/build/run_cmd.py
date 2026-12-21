import os
import subprocess
import sys
import time

def clean_env(extra=None):
    env = os.environ.copy()
    for k in list(env.keys()):
        if k.startswith("EUREKA_") or k in ("PYTHONPATH", "PYTHONHOME"):
            env.pop(k, None)
    if extra:
        env.update(extra)
    return env

def main():
    cmd = sys.argv[1]
    cwd = sys.argv[2]
    log_path = sys.argv[3]
    timeout = float(sys.argv[4]) if len(sys.argv) > 4 else 120.0
    create_no_window = 0x08000000 if os.name == "nt" else 0
    t0 = time.time()
    with open(log_path, "wb") as f:
        p = subprocess.Popen(cmd, cwd=cwd, env=clean_env(), stdout=f,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             shell=True, creationflags=create_no_window)
        try:
            rc = p.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            p.kill()
            rc = p.wait()
            timed_out = True
    elapsed = time.time() - t0
    print("RC=%s ELAPSED=%.2f TIMED_OUT=%s LOG=%s" % (rc, elapsed, timed_out, log_path))
    sys.exit(0 if rc == 0 and not timed_out else 1)

if __name__ == "__main__":
    main()
