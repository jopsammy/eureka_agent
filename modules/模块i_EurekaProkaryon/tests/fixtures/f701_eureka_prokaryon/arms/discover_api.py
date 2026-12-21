"""F701 基线臂环境 + API 发现（empirical；不改 opencode/；无密钥；隔离 XDG）。

用法：
  python discover_api.py [--port 4097] [--keep] [--out <json>]

做什么：
  1) 建隔离 XDG 根（data/config/state/cache）+ 只含 fake provider 的 opencode.json（**无任何真实密钥**）
  2) 起本地 deterministic fake provider（fake_openai_server.py）
  3) 起 `opencode serve --pure`（隔离 XDG；cwd = 隔离根）
  4) 逐端点实测：create / prompt_async / status / abort / event(SSE) / message
  5) 输出发现 JSON（含每个端点的实际状态码与响应片段），按 PID 精确清理

纪律：只按自己记录的 PID 停止；不按进程名；不触碰共享核 4096 / 桥 8770 / Cherry 23333。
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
FAKE = os.path.join(HERE, "fake_openai_server.py")
OPENCODE_EXE = os.path.join(
    os.environ.get("APPDATA", ""), "npm", "node_global", "node_modules", "opencode-ai", "bin", "opencode.exe"
)
NOWIN = 0x08000000 if os.name == "nt" else 0


def http(method: str, url: str, body=None, timeout: float = 10.0, headers=None):
    data = None
    hdrs = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            try:
                parsed = json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                parsed = {"_raw": raw[:400].decode("utf-8", "replace")}
            return {"status": resp.status, "body": parsed}
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            parsed = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            parsed = {"_raw": raw[:400].decode("utf-8", "replace")}
        return {"status": exc.code, "body": parsed}
    except Exception as exc:  # noqa: BLE001
        return {"status": -1, "error": f"{type(exc).__name__}: {exc}"}


def wait_port(port: int, timeout_s: float = 25.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.4):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=4097)
    ap.add_argument("--keep", action="store_true", help="不清理（调试用；默认清理）")
    ap.add_argument("--out", default="")
    ap.add_argument("--chunk-delay-ms", type=int, default=60)
    ap.add_argument("--chunks", type=int, default=15)
    args = ap.parse_args(argv)

    root = tempfile.mkdtemp(prefix="f701_e0_base_")
    for sub in ("data", "config", "state", "cache", "work"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    cfg_dir = os.path.join(root, "config", "opencode")
    os.makedirs(cfg_dir, exist_ok=True)
    findings: dict = {"root": root, "port": args.port, "steps": []}
    fake_proc = None
    oc_proc = None

    def record(name, payload):
        findings["steps"].append({"name": name, **payload})
        print(json.dumps({"step": name, **payload}, ensure_ascii=False), flush=True)

    try:
        env_fake = dict(os.environ)
        env_fake.update({
            "FAKE_PORT": "0",
            "FAKE_CHUNKS": str(args.chunks),
            "FAKE_CHUNK_DELAY_MS": str(args.chunk_delay_ms),
        })
        fake_proc = subprocess.Popen(
            [sys.executable, FAKE, ], env=env_fake, cwd=root,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=NOWIN, text=True,
        )
        line = fake_proc.stdout.readline().strip()
        fake_info = json.loads(line)
        findings["fake"] = fake_info
        record("fake_provider_up", {"port": fake_info["port"], "pid": fake_info["pid"]})

        cfg = {
            "$schema": "https://opencode.ai/config.json",
            "model": "f701-fake/fake-1",
            "provider": {
                "f701-fake": {
                    "npm": "@ai-sdk/openai-compatible",
                    "name": "F701 Fake",
                    "options": {"baseURL": fake_info["base_url"], "apiKey": "f701-local-no-secret"},
                    "models": {"fake-1": {"name": "fake-1"}},
                }
            },
            "permission": {"bash": "deny", "edit": "deny", "write": "deny", "webfetch": "deny", "task": "deny"},
        }
        with open(os.path.join(cfg_dir, "opencode.json"), "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)

        env_oc = dict(os.environ)
        env_oc.update({
            "XDG_DATA_HOME": os.path.join(root, "data"),
            "XDG_CONFIG_HOME": os.path.join(root, "config"),
            "XDG_STATE_HOME": os.path.join(root, "state"),
            "XDG_CACHE_HOME": os.path.join(root, "cache"),
        })
        out_log = open(os.path.join(root, "opencode.out.log"), "w", encoding="utf-8")
        err_log = open(os.path.join(root, "opencode.err.log"), "w", encoding="utf-8")
        oc_proc = subprocess.Popen(
            [OPENCODE_EXE, "serve", "--port", str(args.port), "--hostname", "127.0.0.1", "--pure"],
            env=env_oc, cwd=os.path.join(root, "work"),
            stdout=out_log, stderr=err_log, creationflags=NOWIN,
        )
        findings["opencode_pid"] = oc_proc.pid
        up = wait_port(args.port, 25.0)
        record("opencode_up", {"pid": oc_proc.pid, "port": args.port, "ready": up})
        if not up:
            findings["ok"] = False
            findings["reason"] = "opencode_not_ready"
            return 1

        base = f"http://127.0.0.1:{args.port}"
        record("health", http("GET", base + "/session"))

        created = http("POST", base + "/session", {})
        record("create", created)
        sid = None
        body = created.get("body") or {}
        if isinstance(body, dict):
            sid = body.get("id") or (body.get("session") or {}).get("id") if isinstance(body.get("session"), dict) else body.get("id")
        if not sid:
            findings["ok"] = False
            findings["reason"] = "create_no_id"
            findings["create_body"] = body
            return 1
        findings["session_id"] = sid
        record("status_before", http("GET", base + "/session/status"))

        prompt_payload = {
            "messageID": "msg_" + os.urandom(8).hex(),
            "parts": [{"type": "text", "text": "F701 probe: reply briefly."}],
        }
        async_res = http("POST", base + f"/session/{sid}/prompt_async", prompt_payload)
        record("prompt_async", async_res)

        t0 = time.monotonic()
        saw_busy = False
        statuses = []
        while time.monotonic() - t0 < 8.0:
            st = http("GET", base + "/session/status")
            statuses.append({"t_ms": int((time.monotonic() - t0) * 1000), "body": st.get("body")})
            txt = json.dumps(st.get("body") or {})
            if '"busy"' in txt or '"retry"' in txt:
                saw_busy = True
                break
            time.sleep(0.05)
        record("status_poll", {"saw_busy": saw_busy, "samples": len(statuses), "last": statuses[-1] if statuses else None})

        abort_res = http("POST", base + f"/session/{sid}/abort", {})
        record("abort", abort_res)

        t1 = time.monotonic()
        idle_at = None
        while time.monotonic() - t1 < 6.0:
            st = http("GET", base + "/session/status")
            txt = json.dumps(st.get("body") or {})
            if '"busy"' not in txt and '"retry"' not in txt:
                idle_at = int((time.monotonic() - t1) * 1000)
                break
            time.sleep(0.02)
        record("idle_after_abort", {"idle_at_ms": idle_at})

        msgs = http("GET", base + f"/session/{sid}/message")
        n = len((msgs.get("body") or []) if isinstance(msgs.get("body"), list) else [])
        record("messages", {"status": msgs.get("status"), "count": n})

        db_path = os.path.join(root, "data", "opencode", "opencode.db")
        findings["db_path"] = db_path
        findings["db_exists"] = os.path.exists(db_path)
        if findings["db_exists"]:
            import sqlite3
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            try:
                tables = [r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                )]
                findings["tables"] = tables
                if "event" in tables:
                    cols = [r[1] for r in conn.execute("PRAGMA table_info(event)")]
                    findings["event_columns"] = cols
                    row = conn.execute("SELECT count(*) FROM event").fetchone()
                    findings["event_count"] = int(row[0])
                    agg = conn.execute(
                        "SELECT aggregate_id, count(*) c FROM event GROUP BY aggregate_id ORDER BY c DESC LIMIT 5"
                    ).fetchall()
                    findings["event_top_aggregates"] = [{"aggregate_id": a, "count": int(c)} for a, c in agg]
            finally:
                conn.close()

        findings["ok"] = True
        return 0
    finally:
        # 精确清理：只按自己记录的 PID
        for proc in (oc_proc, fake_proc):
            if proc is not None:
                try:
                    proc.terminate()
                    proc.wait(timeout=8)
                except Exception:  # noqa: BLE001
                    try:
                        proc.kill()
                    except Exception:  # noqa: BLE001
                        pass
        findings["cleaned"] = {
            "opencode_alive": bool(oc_proc and oc_proc.poll() is None),
            "fake_alive": bool(fake_proc and fake_proc.poll() is None),
        }
        if not args.keep:
            shutil.rmtree(root, ignore_errors=True)
            findings["root_removed"] = True
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                json.dump(findings, fh, ensure_ascii=False, indent=2)
            print(json.dumps({"findings_out": args.out}, ensure_ascii=False))
        if findings.get("ok"):
            print(json.dumps({
                "OK": True,
                "session_id": findings.get("session_id"),
                "event_count": findings.get("event_count"),
                "event_columns": findings.get("event_columns"),
                "db_path": findings.get("db_path"),
            }, ensure_ascii=False))
        else:
            print(json.dumps({"OK": False, "reason": findings.get("reason")}, ensure_ascii=False))
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
