import subprocess, sys, json, time, os

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
PKG = r"D:\eureka_agent\cherry-studio-v1.9\node_modules\@homebridge\node-pty-prebuilt-multiarch"
PREBUILD_INSTALL = r"D:\eureka_agent\cherry-studio-v1.9\node_modules\.pnpm\node_modules\prebuild-install\bin.js"
CREATE_NO_WINDOW = 0x08000000
OUT = r"D:\eureka_agent\test_reports\f42-tui-terminal-window\run-20261201-native\prebuild_install.json"


def run(cmd, cwd, timeout):
    t0 = time.time()
    try:
        p = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
        )
        return {
            "cmd": cmd, "rc": p.returncode,
            "stdout_tail": (p.stdout or "")[-6000:],
            "stderr_tail": (p.stderr or "")[-6000:],
            "elapsed_s": round(time.time() - t0, 2),
        }
    except subprocess.TimeoutExpired as e:
        return {
            "cmd": cmd, "rc": "TIMEOUT",
            "stdout_tail": (e.stdout or "")[-6000:] if isinstance(e.stdout, str) else "",
            "stderr_tail": (e.stderr or "")[-6000:] if isinstance(e.stderr, str) else "",
            "elapsed_s": round(time.time() - t0, 2),
        }


results = []
results.append({"step": "check-prebuild", **run([NODE, "scripts/check-prebuild.js"], PKG, 60)})
if results[-1]["rc"] != 0:
    results.append({"step": "prebuild-install", **run([NODE, PREBUILD_INSTALL, "--verbose"], PKG, 120)})

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

for r in results:
    print(f"[{r['step']}] rc={r['rc']} elapsed={r['elapsed_s']}s")
    if r["stdout_tail"]:
        print("  stdout:", r["stdout_tail"][-1500:].replace("\n", " | "))
    if r["stderr_tail"]:
        print("  stderr:", r["stderr_tail"][-1500:].replace("\n", " | "))
