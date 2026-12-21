import subprocess
import sys

BIN = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
OUT = r"C:\Users\jopsa\AppData\Local\Temp\opencode\e9r3b_help_out.txt"

args = sys.argv[1:] or ["--help"]
r = subprocess.run([BIN] + args, cwd=r"D:\eureka_agent", capture_output=True, timeout=120)
with open(OUT, "w", encoding="utf-8", errors="replace") as fh:
    fh.write("rc=%s\n" % r.returncode)
    fh.write("=== STDOUT ===\n")
    fh.write(r.stdout.decode("utf-8", errors="replace"))
    fh.write("\n=== STDERR ===\n")
    fh.write(r.stderr.decode("utf-8", errors="replace"))
print("saved", OUT)
