# -*- coding: utf-8 -*-
"""node playwright 版本矩阵探针（CJS，经 python subprocess 调 node.exe）。

用法：python run_node_probe.py <pw_dir> <tag> [endpoint] [timeout_ms]
  pw_dir: playwright 包目录（含 index.js）
  tag: 结果文件标签
产物：pw_node_<tag>.result.json + stdout 打印
"""
import json
import os
import subprocess
import sys
import time

NODE_CANDIDATES = [
    r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe",
    r"C:\Program Files\nodejs\node.exe",
    "node.exe",
]
NODE = next((c for c in NODE_CANDIDATES if os.path.exists(c)), "node.exe")


def main():
    pw_dir = sys.argv[1]
    tag = sys.argv[2]
    endpoint = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:9333"
    timeout_ms = sys.argv[4] if len(sys.argv) > 4 else "20000"

    here = os.path.dirname(os.path.abspath(__file__))
    script = os.path.join(here, "pw_node_probe.cjs")
    env = os.environ.copy()
    env["NODE_PATH"] = os.path.dirname(pw_dir)  # parent of playwright dir = node_modules
    t0 = time.monotonic()
    try:
        p = subprocess.run([NODE, script, pw_dir, endpoint, timeout_ms],
                           capture_output=True, text=True, encoding="utf-8",
                           env=env, timeout=90)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, out, err = -999, (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT(90s outer guard)"
    elapsed = round(time.monotonic() - t0, 2)
    summary = {"tag": tag, "pw_dir": pw_dir, "endpoint": endpoint,
               "timeout_ms": timeout_ms, "exit_code": rc, "elapsed_s": elapsed,
               "stdout": out, "stderr_tail": err[-3000:] if err else ""}
    out_path = os.path.join(here, f"pw_node_{tag}.result.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"===== {tag} (exit={rc}, {elapsed}s) =====")
    print(out[:4000])
    if err:
        print("--- stderr tail ---")
        print(err[-1200:])
    print(f"result -> {out_path}")


main()
