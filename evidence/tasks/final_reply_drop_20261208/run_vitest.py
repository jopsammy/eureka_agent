import subprocess, sys, os, time
# Usage: python run_vitest.py <logname> --project <p> <file...>
logname = sys.argv[1]
args = sys.argv[2:]
node = "node.exe"
vitest = os.path.join(os.getcwd(), "node_modules", "vitest", "vitest.mjs")
cmd = [node, vitest, "run", *args]
t0 = time.time()
CRE = 0x08000000
r = subprocess.run(cmd, capture_output=True, timeout=290, creationflags=CRE)
out = (r.stdout or b'') + (r.stderr or b'')
s = out.decode('utf-8', 'replace')
open(logname, 'w', encoding='utf-8').write(s)
print(s[-4000:])
print("RC=%s ELAPSED=%.1fs" % (r.returncode, time.time() - t0))
sys.exit(r.returncode)
