import subprocess
import time

BIN = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
OUT = r"D:\eureka_agent\test_reports\f19_live\e9r3b_trivial_debug.log"

argv = [
    BIN, "run", "--pure", "--auto", "--print-logs", "--log-level", "DEBUG",
    "--dir", r"D:\eureka_agent", "--format", "json", "Reply with exactly: PING_OK",
]
t0 = time.time()
r = subprocess.run(argv, cwd=r"D:\eureka_agent", capture_output=True, timeout=300)
with open(OUT, "w", encoding="utf-8", errors="replace") as fh:
    fh.write("elapsed=%s rc=%s\n" % (round(time.time() - t0, 1), r.returncode))
    fh.write("=== STDOUT ===\n")
    fh.write(r.stdout.decode("utf-8", errors="replace"))
    fh.write("\n=== STDERR ===\n")
    fh.write(r.stderr.decode("utf-8", errors="replace"))
print("saved", OUT)
