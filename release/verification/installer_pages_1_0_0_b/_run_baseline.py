import subprocess, pathlib, sys
root = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9")
out = pathlib.Path(r"D:\eureka_agent\test_reports\installer_pages_1_0_0_b")
def run(args, name):
    p = subprocess.run(["node.exe"] + args, cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace")
    (out / name).write_text(p.stdout + ("\n[stderr]\n" + p.stderr if p.stderr else ""), encoding="utf-8")
    print(name, "rc=", p.returncode)
    return p
p = run(["--check", "scripts/packaging-preflight.js"], "baseline_node_check.txt")
p = run(["scripts/packaging-preflight.js"], "baseline_preflight.txt")
lines = p.stdout.splitlines()
for l in lines[-6:]: print(l)
