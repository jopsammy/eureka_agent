#!/usr/bin/env python
"""Probe: can the bundled llama-server emit OpenAI structured tool_calls?
Tests with default args (f44 buildLocalServerArgs equivalent, no --jinja) and with --jinja.
Random port, own-PID cleanup, no-window. Writes JSON to f44/d2/probe_toolcall.json.
"""
import json, os, socket, subprocess, time, urllib.request, sys

BASE = r"D:\eureka_agent\cherry-studio-v1.9\resources\runtime"
LLAMA = os.path.join(BASE, "llama")
MODEL = os.path.join(BASE, "models", "qwen2.5-0.5b-instruct-q3_k_m.gguf")
OUT = r"D:\eureka_agent\test_reports\f44\d2"
NO_WIN = 0x08000000
os.makedirs(OUT, exist_ok=True)

TOOLS = [{
    "type": "function",
    "function": {
        "name": "read",
        "description": "Read a file from disk and return its first lines.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "file path"}},
            "required": ["path"],
        },
    },
}]


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def http_get(url, t=2.0):
    try:
        with urllib.request.urlopen(url, timeout=t) as r: return r.status
    except Exception: return None


def post(url, payload, t=90):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=t) as r:
        return r.status, json.loads(r.read().decode())


def run(backend, extra, label):
    exe = os.path.join(LLAMA, backend, "llama-server.exe")
    port = free_port()
    args = [exe, "-m", MODEL, "-c", "2048", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
            "--host", "127.0.0.1", "--port", str(port)] + extra
    log = os.path.join(OUT, f"probe_toolcall_{label}.log")
    proc = None
    res = {"label": label, "backend": backend, "extra": extra, "port": port}
    try:
        with open(log, "w", encoding="utf-8") as lf:
            proc = subprocess.Popen(args, cwd=os.path.dirname(exe), stdout=lf,
                                    stderr=subprocess.STDOUT, creationflags=NO_WIN)
        res["pid"] = proc.pid
        ok = False
        deadline = time.time() + 90
        while time.time() < deadline:
            if http_get(f"http://127.0.0.1:{port}/health") == 200:
                ok = True; break
            if proc.poll() is not None: break
            time.sleep(0.5)
        res["health_ok"] = ok
        if ok:
            prompt = ("You have a tool named 'read'. You MUST call it now to read the file "
                      "D:/eureka_agent/STARTUP.md. Do not answer in prose; call the read tool.")
            try:
                st, j = post(f"http://127.0.0.1:{port}/v1/chat/completions", {
                    "model": "qwen2.5-0.5b-instruct-q3_k_m",
                    "messages": [{"role": "user", "content": prompt}],
                    "tools": TOOLS, "tool_choice": "auto",
                    "max_tokens": 200, "temperature": 0,
                })
                res["chat_status"] = st
                msg = j.get("choices", [{}])[0].get("message", {})
                res["finish_reason"] = j.get("choices", [{}])[0].get("finish_reason")
                res["has_tool_calls"] = bool(msg.get("tool_calls"))
                res["tool_calls"] = msg.get("tool_calls")
                res["content_head"] = (msg.get("content") or "")[:300]
            except Exception as e:
                res["chat_error"] = str(e)
        res["status"] = "PASS" if res.get("has_tool_calls") else "NO_TOOLCALL"
    finally:
        if proc and proc.poll() is None:
            try: proc.terminate()
            except Exception: pass
            for _ in range(40):
                if proc.poll() is not None: break
                time.sleep(0.1)
            if proc.poll() is None:
                try: proc.kill()
                except Exception: pass
        if proc:
            try: proc.wait(timeout=5)
            except Exception: pass
        res["pid_alive_after_cleanup"] = bool(proc and proc.poll() is None)
    return res


def main():
    results = {}
    # 1) f44 default args (no --jinja): cpu backend, -ngl 0 -t 4
    results["no_jinja"] = run("cpu", ["-ngl", "0", "-t", "4"], "no_jinja")
    # 2) with --jinja
    results["jinja"] = run("cpu", ["-ngl", "0", "-t", "4", "--jinja"], "jinja")
    with open(os.path.join(OUT, "probe_toolcall.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: {"status": v.get("status"), "has_tool_calls": v.get("has_tool_calls"),
                          "finish_reason": v.get("finish_reason"),
                          "content_head": (v.get("content_head") or "")[:80]} for k, v in results.items()},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
