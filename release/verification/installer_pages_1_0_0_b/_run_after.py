import subprocess, pathlib
root = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9")
out = pathlib.Path(r"D:\eureka_agent\test_reports\installer_pages_1_0_0_b")
def run(args, name):
    p = subprocess.run(["node.exe"] + args, cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace")
    (out / name).write_text(p.stdout + ("\n[stderr]\n" + p.stderr if p.stderr else "") + f"\n[rc={p.returncode}]\n", encoding="utf-8")
    print(name, "rc=", p.returncode)
    return p
run(["--check", "scripts/packaging-preflight.js"], "after_node_check.txt")
p = run(["scripts/packaging-preflight.js"], "after_preflight.txt")
for l in p.stdout.splitlines():
    if "内存" in l or "留白" in l or "字体" in l or "换行" in l or "9pt" in l or "汇总" in l or "[FAIL]" in l:
        print(l)
