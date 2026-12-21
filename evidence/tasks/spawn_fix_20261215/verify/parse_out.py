import glob
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ANSI = re.compile(r"\x1b\[[0-9;]*m")
files = sys.argv[1:] or sorted(glob.glob(r"D:\eureka_agent\test_reports\spawn_fix_20261215\verify\*_out.txt"))
for f in files:
    raw = open(f, encoding="utf-8", errors="replace").read()
    t = ANSI.sub("", raw)
    print("====", f)
    for line in t.splitlines():
        s = line.strip()
        if re.match(r"^(Tests\s+|Test Files\s+|ELAPSED_S:|TIMED_OUT:|RC:|FAIL\s+|×|AssertionError|Error:)", s) or "expected" in s.lower() and "to be" in s.lower():
            print(s[:220])
