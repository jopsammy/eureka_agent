"""F44-A / A1：CPU 后端真实冒烟（有界 + 按自身 pid 精确清理）。

验证：staged CPU llama-server 能用 staged Q3_K_M 启动 → /health 200 → /v1/chat/completions 可用。
只启动自身子进程并按 pid 终止；不按进程名杀；总时长 < 5min。
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

REPO = r"D:\eureka_agent"
RUNTIME = os.path.join(REPO, "cherry-studio-v1.9", "resources", "runtime")
EXE = os.path.join(RUNTIME, "llama", "cpu", "llama-server.exe")
MODEL = os.path.join(RUNTIME, "models", "qwen2.5-0.5b-instruct-q3_k_m.gguf")
LOG_DIR = os.path.join(REPO, "test_reports", "f44", "a", "logs")
LOG = os.path.join(LOG_DIR, "live_cpu_smoke.log")
MODEL_ID = "qwen2.5-0.5b-instruct-q3_k_m"

DEADLINE = time.monotonic() + 240  # hard cap 4 min


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def get(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    if not os.path.exists(EXE):
        log(f"FAIL exe missing: {EXE}")
        return 2
    if not os.path.exists(MODEL):
        log(f"FAIL model missing: {MODEL}")
        return 2

    port = free_port()
    args = [
        EXE, "-m", MODEL, "-c", "2048", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
        "--host", "127.0.0.1", "--port", str(port), "-ngl", "0", "-t", "4",
    ]
    out = open(os.path.join(LOG_DIR, "live_cpu_smoke_stderr.log"), "ab")
    proc = None
    try:
        log(f"spawn pid pending, port={port}")
        proc = subprocess.Popen(args, stdout=out, stderr=out, creationflags=0x08000000)
        log(f"spawned pid={proc.pid}")
    except Exception as exc:  # noqa: BLE001
        log(f"FAIL spawn: {exc}")
        out.close()
        return 2

    ok = False
    try:
        while time.monotonic() < DEADLINE:
            try:
                status, _ = get(f"http://127.0.0.1:{port}/health", timeout=3)
                if status == 200:
                    ok = True
                    log("health 200")
                    break
            except Exception:  # noqa: BLE001
                pass
            if proc.poll() is not None:
                log(f"FAIL process exited early rc={proc.returncode}")
                break
            time.sleep(0.5)
        if not ok:
            log("FAIL health not ready within deadline")
            return 1

        body = json.dumps({
            "model": MODEL_ID,
            "messages": [{"role": "user", "content": "Reply with the single word: ok"}],
            "max_tokens": 8,
            "temperature": 0,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=90) as r:
            status = r.status
            resp = r.read()
        log(f"chat status={status} body={resp[:300].decode('utf-8', 'replace')}")
        parsed = json.loads(resp.decode("utf-8"))
        content = parsed["choices"][0]["message"]["content"]
        log(f"PASS content={content!r}")
        return 0
    finally:
        if proc is not None and proc.poll() is None:
            log(f"terminating own pid={proc.pid}")
            proc.terminate()
            for _ in range(40):
                if proc.poll() is not None:
                    break
                time.sleep(0.25)
            if proc.poll() is None:
                log("kill (still alive)")
                proc.kill()
                proc.wait(timeout=10)
            log(f"cleaned pid={proc.pid} rc={proc.returncode}")
        out.close()


if __name__ == "__main__":
    sys.exit(main())
