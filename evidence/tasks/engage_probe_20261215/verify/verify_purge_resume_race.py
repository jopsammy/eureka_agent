# -*- coding: utf-8 -*-
"""Independent V-B: probe whether purge() clears purging window against resume_interrupted_session."""
import json
import os
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = r"D:\eureka_agent"
SESSION_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")
AEP_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "aep")
for p in (SESSION_DIR, AEP_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_execution import _make_runtime, _request  # noqa: E402


def main():
    rt = _make_runtime(steps=5, step_ms=2, heartbeat_ms=100)
    try:
        sid = "ses_probe0123456789abcdef"
        status, created = _request(rt, "POST", "/session", {
            "session_id": sid, "agent": "eureka",
            "model": {"provider": "p", "model_id": "m"},
        })
        assert status == 201, created
        sess = rt.service._get(sid)
        with sess.lock:
            rt.service._terminate_locked(sess, "interrupted", resumable=True)
        print("SEED_STATE", sess.state, "resumable", sess.interrupted_resumable,
              "events", [r["type"] for r in rt.event_port.events_for(sid)])
        assert sess.state == "terminal" and sess.interrupted_resumable is True

        entered = threading.Event()
        release = threading.Event()
        original = rt.event_port.purge_session

        def slow_purge(*, session_id):
            result = original(session_id=session_id)
            if session_id == sid:
                entered.set()
                assert release.wait(timeout=10)
            return result

        rt.event_port.purge_session = slow_purge
        result = {}

        def _do_delete():
            result["delete"] = _request(rt, "DELETE", f"/session/{sid}")

        th = threading.Thread(target=_do_delete, daemon=True)
        th.start()
        try:
            assert entered.wait(timeout=5), "purge did not reach slow point"
            # While purge is mid-flight (purging=True; events/lease already removed by original purge
            # but _sessions entry not yet popped), try resume_interrupted_session.
            resume_out = rt.service.resume_interrupted_session(sid)
            print("RESUME_DURING_PURGE", json.dumps(resume_out, ensure_ascii=False, default=str))
            print("SESS_PURGING_DURING_CALL", getattr(sess, "purging", None),
                  "state", sess.state, "events", [r["type"] for r in rt.event_port.events_for(sid)])
        finally:
            release.set()
            th.join(timeout=10)
        print("DELETE_RESULT", result.get("delete"))
        print("MEM_SESSION_EXISTS", rt.service.exists(sid))
        print("EVENTS_FINAL", [r["type"] for r in rt.event_port.events_for(sid)])
        print("LEASE_FINAL", rt.controller.lease(sid))
        print("SESSION_STATE_FINAL", sess.state, "worker_alive", bool(sess.worker and sess.worker.is_alive()))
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
