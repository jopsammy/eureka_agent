"""真实 provider 可用性探测（DeepSeek；**只读 auth.json，不复制密钥**）。

做法：把 `~/.local/share/opencode/auth.json` 里 deepseek 的 key **只读进内存**，
通过子进程环境变量 `DEEPSEEK_API_KEY` 注入（opencode 对 models.dev 目录中的 provider 支持 env 取 key）；
**不写任何 auth.json 副本**、不落盘密钥。

输出（stdout 单行 JSON）：{"ok":bool,"provider":"deepseek","model":...,"latency_ms":...,"reply_len":...,"error":...}
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OPENCODE_EXE = os.path.join(
    os.environ.get("APPDATA", ""), "npm", "node_global", "node_modules", "opencode-ai", "bin", "opencode.exe"
)
NOWIN = 0x08000000 if os.name == "nt" else 0
AUTH = os.path.expanduser("~/.local/share/opencode/auth.json")


def http(method, url, body=None, timeout=60.0, headers=None):
    data = None
    hdrs = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode()
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return {"status": r.status, "body": json.loads(raw.decode() or "{}")}
            except Exception:
                return {"status": r.status, "body": {"_raw": raw[:300].decode("utf-8", "replace")}}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            b = json.loads(raw.decode() or "{}")
        except Exception:
            b = {"_raw": raw[:300].decode("utf-8", "replace")}
        return {"status": e.code, "body": b}
    except Exception as e:  # noqa: BLE001
        return {"status": -1, "body": {"error": f"{type(e).__name__}: {e}"}}


def wait_port(port, timeout_s=25.0):
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.4):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def read_key():
    with open(AUTH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    entry = data.get("deepseek") or {}
    key = entry.get("key") or ""
    return key if entry.get("type") == "api" else ""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=4098)
    ap.add_argument("--model", default="deepseek/deepseek-chat")
    ap.add_argument("--timeout", type=float, default=60.0)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args(argv)

    key = read_key()
    result = {"ok": False, "provider": "deepseek", "model": args.model, "key_present": bool(key),
              "key_len": len(key), "auth_read_only": True}
    if not key:
        result["error"] = "auth.json 无 deepseek api key"
        print(json.dumps(result, ensure_ascii=False))
        return 2

    root = tempfile.mkdtemp(prefix="f701_real_probe_")
    for sub in ("data", "config", "state", "cache", "work"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    # 复制公开的 models.dev 目录缓存（非密钥；避免隔离 cache 下 catalog 拉取失败导致 provider 不可解析）
    src_catalog = os.path.expanduser("~/.cache/opencode/models.json")
    if os.path.exists(src_catalog):
        os.makedirs(os.path.join(root, "cache", "opencode"), exist_ok=True)
        shutil.copyfile(src_catalog, os.path.join(root, "cache", "opencode", "models.json"))
        result["catalog_seeded"] = True
    cfg_dir = os.path.join(root, "config", "opencode")
    os.makedirs(cfg_dir, exist_ok=True)
    with open(os.path.join(cfg_dir, "opencode.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "$schema": "https://opencode.ai/config.json",
            "model": args.model,
            "permission": {"bash": "deny", "edit": "deny", "write": "deny", "webfetch": "deny", "task": "deny"},
        }, fh, ensure_ascii=False, indent=2)

    env = dict(os.environ)
    env.update({
        "XDG_DATA_HOME": os.path.join(root, "data"),
        "XDG_CONFIG_HOME": os.path.join(root, "config"),
        "XDG_STATE_HOME": os.path.join(root, "state"),
        "XDG_CACHE_HOME": os.path.join(root, "cache"),
        "DEEPSEEK_API_KEY": key,          # 内存→子进程 env；不落盘
        "OPENCODE_DISABLE_PROJECT_CONFIG": "true",
    })
    out = open(os.path.join(root, "oc.out.log"), "w", encoding="utf-8")
    err = open(os.path.join(root, "oc.err.log"), "w", encoding="utf-8")
    proc = subprocess.Popen(
        [OPENCODE_EXE, "serve", "--port", str(args.port), "--hostname", "127.0.0.1", "--pure"],
        env=env, cwd=os.path.join(root, "work"), stdout=out, stderr=err, creationflags=NOWIN,
    )
    try:
        if not wait_port(args.port, 25):
            result["error"] = "opencode_not_ready"
            result["stderr_tail"] = open(os.path.join(root, "oc.err.log"), encoding="utf-8", errors="replace").read()[-800:]
            return 1
        base = f"http://127.0.0.1:{args.port}"
        created = http("POST", base + "/session", {})
        sid = (created.get("body") or {}).get("id")
        if not sid:
            result["error"] = f"create_failed status={created['status']} body={str(created['body'])[:200]}"
            return 1
        t0 = time.monotonic()
        pr = http("POST", base + f"/session/{sid}/prompt_async", {
            "messageID": "msg_" + os.urandom(8).hex(),
            "parts": [{"type": "text", "text": "Reply with exactly: F701-REAL-OK"}],
        })
        result["prompt_status"] = pr["status"]
        reply_text = ""
        status_log = []
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            st = http("GET", base + "/session/status")
            if len(status_log) < 40:
                status_log.append({"t_ms": int((time.monotonic() - t0) * 1000), "status": st.get("body")})
            msgs = http("GET", base + f"/session/{sid}/message")
            body = msgs.get("body")
            if isinstance(body, list):
                for m in body:
                    info = m.get("info") or m
                    if info.get("role") == "assistant":
                        for p in m.get("parts") or []:
                            if p.get("type") == "text":
                                reply_text += p.get("text") or ""
                if reply_text:
                    break
            time.sleep(0.4)
        result["status_log"] = status_log[-6:]
        result["latency_ms"] = int((time.monotonic() - t0) * 1000)
        result["reply_len"] = len(reply_text)
        result["reply_head"] = reply_text[:60]
        result["ok"] = bool(reply_text)
        if not result["ok"]:
            result["stderr_tail"] = open(os.path.join(root, "oc.err.log"), encoding="utf-8", errors="replace").read()[-1200:]
            msgs = http("GET", base + f"/session/{sid}/message")
            result["messages_raw"] = str(msgs.get("body"))[:1200]
        return 0 if result["ok"] else 1
    finally:
        try:
            proc.terminate(); proc.wait(timeout=8)
        except Exception:  # noqa: BLE001
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass
        result["cleaned"] = proc.poll() is not None
        if args.keep:
            result["root"] = root
        else:
            shutil.rmtree(root, ignore_errors=True)
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
