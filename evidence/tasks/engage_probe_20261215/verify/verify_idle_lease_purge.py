# -*- coding: utf-8 -*-
"""Independent V-B: verify real Prokaryon behavior for idle probe create + interrupt + DELETE and lease TTL."""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = r"D:\eureka_agent"
SESSION_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")
AEP_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "aep")
for p in (SESSION_DIR, AEP_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


def make_rt(lease_ttl_ms=150):
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool, lease_ttl_ms=lease_ttl_ms)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "10",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "100",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "verify-idle-lease",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=config)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return event_port, controller, server, thread


def request(port, method, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read()
            return int(resp.status), json.loads(raw.decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), json.loads(raw.decode("utf-8") or "{}")


def main():
    event_port, controller, server, thread = make_rt(lease_ttl_ms=150)
    try:
        port = int(server.server_address[1])
        sid = "ses_probe0123456789abcdef"
        status, created = request(port, "POST", "/session", {
            "session_id": sid,
            "agent": "eureka",
            "model": {"provider": "deepseek", "model_id": "deepseek-flash"},
        })
        print("CREATE", status, "id_match", created.get("session_id") == sid, "state", created.get("state"))
        assert status == 201 and created.get("session_id") == sid

        lease = controller.lease(sid)
        print("LEASE_INITIAL", lease.state if lease else None,
              "expires_at_ms", lease.expires_at_ms if lease else None)

        status, aborted = request(port, "POST", f"/session/{sid}/abort", {})
        print("ABORT_IDLE", status, "noop", aborted.get("noop"), "state_at_accept", aborted.get("state_at_accept"))
        status, body = request(port, "DELETE", f"/session/{sid}")
        print("DELETE_IMMEDIATE", status, "code", (body.get("error") or {}).get("code"))

        time.sleep(0.5)  # > lease_ttl_ms=150
        lease2 = controller.lease(sid)
        now_ms = int(time.time() * 1000)
        print("LEASE_AFTER_TTL", lease2.state if lease2 else None,
              "expires_at_ms", lease2.expires_at_ms if lease2 else None,
              "now_ms", now_ms,
              "expired", bool(lease2 and lease2.expires_at_ms <= now_ms))
        status, st = request(port, "GET", f"/session/{sid}")
        print("STATE_AFTER_TTL", status, st.get("state"), st.get("last_status_reason"))
        status, body = request(port, "DELETE", f"/session/{sid}")
        print("DELETE_AFTER_TTL", status, "code", (body.get("error") or {}).get("code"))
        time.sleep(0.2)
        status, body = request(port, "DELETE", f"/session/{sid}")
        print("DELETE_AFTER_EXTRA_WAIT", status, "code", (body.get("error") or {}).get("code"))

        # Also confirm the prompt -> interrupt -> delete happy path still works.
        sid2 = "ses_probe0123456789abcdee"
        status, created2 = request(port, "POST", "/session", {
            "session_id": sid2, "agent": "eureka",
            "model": {"provider": "deepseek", "model_id": "deepseek-flash"},
        })
        assert status == 201, created2
        status, prompt_body = request(port, "POST", f"/session/{sid2}/prompt", {
            "text": "hi", "delivery": "steer",
        })
        print("PROMPT", status)
        assert status in (200, 202), prompt_body
        status, aborted2 = request(port, "POST", f"/session/{sid2}/abort", {})
        print("ABORT_BUSY", status, "state_at_accept", aborted2.get("state_at_accept"))
        status, body = request(port, "DELETE", f"/session/{sid2}")
        print("DELETE_BUSY_AFTER_ABORT", status, "purged", sid2 in (body.get("purged") or []))
    finally:
        try:
            event_port.close()
        except Exception:
            pass
        try:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        except Exception:
            pass


if __name__ == "__main__":
    main()
