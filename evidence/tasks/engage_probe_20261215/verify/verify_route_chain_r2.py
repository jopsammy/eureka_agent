# -*- coding: utf-8 -*-
"""Independent V-B round-2: real Prokaryon HTTP checks for client session_id create + bridge-shape prompt + concurrent same id."""
import concurrent.futures
import json
import os
import re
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

from test_execution import _make_runtime, _request  # noqa: E402

MODEL = {"provider": "deepseek", "model_id": "deepseek-flash"}


def static_checks():
    probe_re = re.compile(r"^ses_probe[a-z0-9]{15,27}$")
    kernel_re = re.compile(r"^ses_[a-z0-9]{20,32}$")
    sample = "ses_probe" + "0123456789abcdef"
    print("PROBE_REGEX_MATCHES_SAMPLE", bool(probe_re.match(sample)))
    print("KERNEL_REGEX_MATCHES_SAMPLE", bool(kernel_re.match(sample)))
    assert probe_re.match(sample) and kernel_re.match(sample)
    # Show that generated suffix length 18 satisfies both.
    assert probe_re.match("ses_probe" + "a" * 18) and kernel_re.match("ses_probe" + "a" * 18)

    adapter = open(os.path.join(ROOT, "modules", "模块0_核适配层", "u0_kernel_adapter.py"), encoding="utf-8").read()
    bridge = open(os.path.join(ROOT, "modules", "模块0_核适配层", "u0_http_bridge.py"), encoding="utf-8").read()
    print("BRIDGE_CREATE_READS_ID_FIELD", 'session_id = body.get("id")' in bridge)
    print("ADAPTER_CREATE_FORWARDS_ID_IN_PAYLOAD", 'payload["session_id"]' in adapter or "payload['session_id']" in adapter)
    # Adapter documents new API CreateInput has no id; our read confirms it does not add session_id to payload.
    assert 'payload["session_id"]' not in adapter and "payload['session_id']" not in adapter


def http(port, method, path, body=None):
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
    static_checks()
    rt = _make_runtime(steps=200, step_ms=5, heartbeat_ms=100)
    try:
        port = int(rt.port)
        sid = "ses_probe0123456789abcdef"
        status, created = http(port, "POST", "/session", {
            "session_id": sid, "agent": "eureka", "model": dict(MODEL),
        })
        print("CREATE_WITH_CLIENT_ID", status, "session_id", created.get("session_id"),
              "id", created.get("id"), "state", created.get("state"))
        assert status == 201 and created.get("session_id") == sid and created.get("id") == sid

        status, got = http(port, "GET", f"/session/{sid}")
        print("GET_CREATED", status, "session_id", got.get("session_id"))
        assert status == 200 and got.get("session_id") == sid

        # Bridge send_prompt shape when no model/variant: POST /session/:id/prompt_async {parts:[{type:text,text}]}
        status, prompt_body = http(port, "POST", f"/session/{sid}/prompt_async", {
            "parts": [{"type": "text", "text": "eureka runtime first-prompt handshake"}],
        })
        print("BRIDGE_SHAPE_PROMPT", status, "body", prompt_body)
        assert status == 204, (status, prompt_body)

        status, abort_body = http(port, "POST", f"/session/{sid}/abort", {})
        print("ABORT_AFTER_PROMPT", status, "state_at_accept", abort_body.get("state_at_accept"))
        assert status in (200, 202), (status, abort_body)

        status, del_body = http(port, "DELETE", f"/session/{sid}")
        print("DELETE_AFTER_PROMPT_ABORT", status, "purged_contains", sid in (del_body.get("purged") or []))
        assert status == 200 and sid in (del_body.get("purged") or [])

        # Concurrent create with same client id + same model: one 201, other 200 (or both serialize to same session).
        sid_conc = "ses_probe0123456789abcdea"
        barrier = threading.Barrier(2, timeout=5)

        def _create_same(_i):
            barrier.wait()
            return http(port, "POST", "/session", {
                "session_id": sid_conc, "agent": "eureka", "model": dict(MODEL),
            })

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            results = list(ex.map(_create_same, [0, 1]))
        print("CONCURRENT_SAME_ID", [(s, b.get("session_id"), b.get("error", {}).get("code") if isinstance(b.get("error"), dict) else None) for s, b in results])
        assert sorted(s for s, _ in results) in ([200, 201], [201, 201])
        assert all((b.get("session_id") == sid_conc) for s, b in results if s in (200, 201))

        # Same id with different model -> 409 conflict.
        status, conflict = http(port, "POST", "/session", {
            "session_id": sid_conc, "agent": "eureka",
            "model": {"provider": "other", "model_id": "other-model"},
        })
        print("SAME_ID_DIFFERENT_MODEL", status, "body", conflict)
        assert status == 409
        assert conflict.get("code") == "EUREKA_SESSION_CONFLICT" or (conflict.get("error") or {}).get("code") == "EUREKA_SESSION_CONFLICT"

        # Session list confirms one row for the concurrent id.
        status, listed = http(port, "GET", "/session?limit=50")
        rows = [r for r in (listed.get("sessions") or []) if r.get("session_id") == sid_conc]
        print("CONCURRENT_ID_SESSION_ROWS", len(rows), "state", rows[0].get("state") if rows else None)
        assert len(rows) == 1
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
