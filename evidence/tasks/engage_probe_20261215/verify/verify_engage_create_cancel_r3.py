# -*- coding: utf-8 -*-
"""Independent V-B round-3: real temp kernel cleanup for create-timeout/cancel-like idle sessions after D fix."""
import json
import os
import sys
import threading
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

from test_execution import _make_runtime  # noqa: E402


def req(port, method, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    r = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            raw = resp.read()
            return int(resp.status), json.loads(raw.decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), json.loads(raw.decode("utf-8") or "{}")


def main():
    rt = _make_runtime(steps=50, step_ms=5, heartbeat_ms=100)
    try:
        port = int(rt.port)
        model = {"provider": "deepseek", "model_id": "deepseek-flash"}
        for case, body_id in [
            ("client_id_create_cancel_cleanup", "ses_probe0123456789abcdef"),
            ("auto_id_create_cancel_cleanup", None),
        ]:
            body = {"agent": "eureka", "model": dict(model)}
            if body_id:
                body["session_id"] = body_id
            status, created = req(port, "POST", "/session", body)
            sid = created.get("session_id")
            print(case, "CREATE", status, "sid", sid)
            assert status == 201 and isinstance(sid, str)
            # Bridge interrupt route -> adapter POST /session/:id/abort (idle = noop).
            status, aborted = req(port, "POST", f"/session/{sid}/abort", {})
            print(case, "ABORT_IDLE", status, "noop", aborted.get("noop"))
            assert status == 200 and (aborted.get("noop") is True or aborted.get("success") is True), aborted
            status, deleted = req(port, "DELETE", f"/session/{sid}")
            print(case, "DELETE", status, "purged", sid in (deleted.get("purged") or []))
            assert status == 200 and sid in (deleted.get("purged") or []), deleted
            status, state = req(port, "GET", f"/session/{sid}")
            events = rt.event_port.events_for(sid)
            lease = rt.controller.lease(sid)
            status_list, listed = req(port, "GET", "/session?limit=200")
            in_list = sid in {r.get("session_id") for r in (listed.get("sessions") or [])}
            print(case, "FINAL", "get", status, "events", len(events), "lease", lease,
                  "in_list", in_list)
            assert status == 404 and events == [] and lease is None and in_list is False
            # Recreate same id after delete (no tombstone/orphan prevent reuse) - probe generates fresh ids but verify cleanliness.
            status, recreated = req(port, "POST", "/session", {**body, "session_id": sid})
            print(case, "RECREATE_SAME_ID", status)
            assert status == 201
            status, _ = req(port, "DELETE", f"/session/{sid}")
            assert status == 200

        # Busy running session remains protected (409) and can be deleted after interrupt.
        sid = "ses_probe0123456789abcdee"
        status, created = req(port, "POST", "/session", {
            "session_id": sid, "agent": "eureka", "model": dict(model),
        })
        assert status == 201
        status, _ = req(port, "POST", f"/session/{sid}/prompt", {"text": "hi", "delivery": "steer"})
        print("busy_guard PROMPT", status)
        assert status == 202
        status, body = req(port, "DELETE", f"/session/{sid}")
        print("busy_guard DELETE_WHILE_BUSY", status, "code", (body.get("error") or {}).get("code"))
        assert status == 409 and (body.get("error") or {}).get("code") == "EUREKA_PURGE_BUSY"
        status, _ = req(port, "POST", f"/session/{sid}/abort", {})
        assert status in (200, 202)
        status, deleted = req(port, "DELETE", f"/session/{sid}")
        print("busy_guard DELETE_AFTER_ABORT", status, "purged", sid in (deleted.get("purged") or []))
        assert status == 200 and sid in (deleted.get("purged") or [])
        print("ENGAGE_CREATE_CANCEL_CLEANUP_VERDICT=PASS")
    finally:
        try:
            rt.app.stop()
        except Exception:
            pass
        try:
            rt.server.shutdown()
            rt.server.server_close()
            rt.thread.join(timeout=5)
        except Exception:
            pass


if __name__ == "__main__":
    main()
