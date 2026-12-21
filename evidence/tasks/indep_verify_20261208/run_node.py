import subprocess, sys, os, time
cwd = sys.argv[1]; log = sys.argv[2]; timeout = float(sys.argv[3]); node_args = sys.argv[4:]
node = os.environ.get("NODE_EXE", r"C:\Program Files\nodejs\node.exe")
vitest = os.path.join(cwd, "node_modules", "vitest", "vitest.mjs")
cmd = [node, vitest] + node_args
env = dict(os.environ); env["CI"] = "1"
t0 = time.time()
try:
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    try:
        out_b, _ = p.communicate(timeout=timeout)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        p.kill(); out_b, _ = p.communicate(); rc = 124
except Exception as e:
    out_b = ("LAUNCH ERROR: %r" % (e,)).encode("utf-8", "replace"); rc = 125
out = out_b.decode("utf-8", "replace")
open(log, "w", encoding="utf-8").write(out)
print("RC=%d elapsed=%.1fs log=%s" % (rc, time.time() - t0, log))
print(out[-3000:])
