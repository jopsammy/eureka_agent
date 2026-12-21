import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
src = open(r"D:\eureka_agent\test_reports\f17_r1\f17_r1_run_arm.py", encoding="utf-8").read()
lines = src.splitlines()
for name in ["OBS_ARM_JS", "SNAP_JS"]:
    for i, l in enumerate(lines):
        if l.startswith(name + " ") or l.startswith(name + "="):
            print("===", name, "at line", i + 1)
            j = i
            depth_done = False
            while j < len(lines) and j < i + 50:
                print(lines[j][:158])
                j += 1
                if j > i + 2 and (lines[j-1].rstrip().endswith('"""')):
                    break
            print()
            break
