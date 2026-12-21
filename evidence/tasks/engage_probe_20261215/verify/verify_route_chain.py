# -*- coding: utf-8 -*-
"""Independent V-B route-chain verification (read-only static checks + temp Prokaryon HTTP integration)."""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = r"D:\eureka_agent"
SESSION_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")
if SESSION_DIR not in sys.path:
    sys.path.insert(0, SESSION_DIR)

from test_execution import _make_runtime, _request  # noqa: E402
from ids import new_message_id, new_session_id  # noqa: E402

MODEL = {"provider": "deepseek", "model_id": "deepseek-flash"}


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def static_checks():
    bridge = read(r"modules\模块0_核适配层\u0_http_bridge.py")
    cap = read(r"modules\模块0_核适配层\u0_session_capability_bridge.py")
    adapter = read(r"modules\模块0_核适配层\u0_kernel_adapter.py")
    http_api = read(r"modules\模块i_EurekaProkaryon\session\http_api.py")
    checks = {
        "bridge_route_delete_api_session": bool(
            re.search(r're\.compile\(r"\^/api/session/\(\?P<sid>\[\^/\]\+\)\$"\),\s*"DELETE",\s*"_handle_session_delete"', bridge)
        ),
        "bridge_route_interrupt_api_session": bool(
            re.search(r're\.compile\(r"\^/api/session/\(\?P<sid>\[\^/\]\+\)/interrupt\$"\),\s*"POST",\s*"_handle_interrupt_session"', bridge)
        ),
        "capability_session_delete_route": bool(
            re.search(r'"session\.delete":\s*\{\s*"method":\s*"DELETE",\s*"path":\s*"/session/\{session_id\}"', cap)
        ),
        "adapter_interrupt_abort_endpoint": 'f"/session/{session_id}/abort"' in adapter,
        "kernel_abort_alias_route": '_RE_ABORT = re.compile(r"^/session/([^/]+)/abort$")' in http_api,
        "kernel_interrupt_route": '_RE_INTERRUPT = re.compile(r"^/session/([^/]+)/interrupt$")' in http_api,
        "kernel_delete_purge_route": 'purge = getattr(app.service, "purge_session", None)' in http_api,
        "kernel_prompt_async_route": '_RE_PROMPT_ASYNC = re.compile(r"^/session/([^/]+)/prompt_async$")' in http_api,
    }
    for k, v in checks.items():
        print(f"STATIC {k}={v}")
    if not all(checks.values()):
        raise AssertionError(f"static route checks failed: {[k for k, v in checks.items() if not v]}")


def kernel_route_checks():
    rt = _make_runtime(steps=500, step_ms=10, heartbeat_ms=100)
    try:
        for interrupt_path in ("abort", "interrupt"):
            sid = new_session_id()
            status, created = _request(rt, "POST", "/session", {
                "agent": "eureka",
                "model": dict(MODEL),
            })
            print(f"[{interrupt_path}] create status={status} has_id={'id' in created} has_session_id={'session_id' in created}")
            assert status == 201, (status, created)
            actual_sid = created.get("id") or created.get("session_id")
            assert isinstance(actual_sid, str) and actual_sid.startswith("ses_"), created
            sid = actual_sid

            status, prompt_body = _request(rt, "POST", f"/session/{sid}/prompt_async", {
                "parts": [{"type": "text", "text": "eureka runtime first-prompt handshake"}]
            })
            print(f"[{interrupt_path}] prompt_async status={status} body={prompt_body}")
            assert status == 204, (status, prompt_body)

            status, busy_body = _request(rt, "DELETE", f"/session/{sid}")
            print(f"[{interrupt_path}] delete-while-busy status={status} code={(busy_body.get('error') or {}).get('code')}")
            assert status == 409, (status, busy_body)
            assert (busy_body.get("error") or {}).get("code") == "EUREKA_PURGE_BUSY", busy_body

            status, intr_body = _request(rt, "POST", f"/session/{sid}/{interrupt_path}", {})
            print(f"[{interrupt_path}] interrupt status={status} body_keys={sorted(intr_body.keys())}")
            assert status in (200, 202), (status, intr_body)

            status, del_body = _request(rt, "DELETE", f"/session/{sid}")
            print(f"[{interrupt_path}] delete-after-interrupt status={status} already_absent={del_body.get('already_absent')} purged_contains={sid in (del_body.get('purged') or [])}")
            assert status == 200, (status, del_body)
            assert sid in (del_body.get("purged") or []), del_body

            status, get_body = _request(rt, "GET", f"/session/{sid}")
            print(f"[{interrupt_path}] get-after-delete status={status}")
            assert status == 404, (status, get_body)

            status, del2 = _request(rt, "DELETE", f"/session/{sid}")
            print(f"[{interrupt_path}] delete-idempotent status={status} already_absent={del2.get('already_absent')}")
            assert status == 200 and del2.get("already_absent") is True, (status, del2)
    finally:
        try:
            rt.app.stop()
        except Exception as exc:
            print("teardown app.stop error:", exc)
        try:
            rt.server.shutdown()
            rt.server.server_close()
            rt.thread.join(timeout=5)
        except Exception as exc:
            print("teardown server error:", exc)


if __name__ == "__main__":
    static_checks()
    kernel_route_checks()
    print("ROUTE_CHAIN_VERDICT=PASS")
