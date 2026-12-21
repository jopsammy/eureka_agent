import subprocess, time, json

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
SCRIPT = r"D:\eureka_agent\test_reports\f42-tui-terminal-window\run-20261201-native\validate_pty.js"
OUT = r"D:\eureka_agent\test_reports\f42-tui-terminal-window\run-20261201-native\validate_pty_result.json"
CREATE_NO_WINDOW = 0x08000000

t0 = time.time()
try:
    p = subprocess.run(
        [NODE, SCRIPT], cwd=CHERRY, capture_output=True, text=True,
        timeout=30, creationflags=CREATE_NO_WINDOW,
    )
    rc, out, err = p.returncode, p.stdout, p.stderr
except subprocess.TimeoutExpired as e:
    rc = "TIMEOUT"
    out = e.stdout if isinstance(e.stdout, str) else ""
    err = e.stderr if isinstance(e.stderr, str) else ""

result = {"rc": rc, "elapsed_s": round(time.time() - t0, 2), "stdout": out, "stderr": err}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
print("rc=", rc, "elapsed=", result["elapsed_s"])
print(out)
if err:
    print("STDERR:", err)
