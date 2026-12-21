"""W4 independent capture of the *real* bridge rewind receipt (post W2 fix).

Executes `_BridgeHandler._handle_session_rewind` with only the kernel leg mocked
(fetch-last-user / kernel rewind / artifact leg), so the receipt body is produced
by the real production code at u0_http_bridge.py:8395-8462. Also exercises the
real `_handle_rewind_kernel_error` 400 branch (:8547-8553).

Output: channel_a/bridge_receipts_w2fix.json  (consumed by receipt_shape.w4.test.ts)
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
PKG_ROOT = os.path.join(REPO, "modules")
if PKG_ROOT not in sys.path:
    sys.path.insert(0, PKG_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

SID = "ses_w4fix0123456789abcdef"


def _handler(artifact_leg: dict, body: dict | None = None):
    h = object.__new__(bridge._BridgeHandler)
    captured = {"status": None, "payload": None}

    h._read_json_body = lambda: (body if body is not None else {"before_message_id": "msg_w4_1"})
    h._send_json = lambda status, payload: captured.update(status=status, payload=payload)
    h._rewind_artifact_leg = lambda sid, request_id, is_last_user: artifact_leg
    return h, captured


def _capture_receipt(artifact_leg: dict) -> dict:
    async def fake_last(session_id):
        return "msg_w4_1"

    async def fake_kernel(session_id, before_message_id):
        return {"ok": True, "session_id": session_id, "before_seq": 5,
                "removed_events": 8, "new_head_seq": 4}

    orig_last = bridge._rewind_fetch_last_user_message_id
    orig_kernel = bridge._rewind_call_kernel
    bridge._rewind_fetch_last_user_message_id = fake_last
    bridge._rewind_call_kernel = fake_kernel
    try:
        h, captured = _handler(artifact_leg)
        h._handle_session_rewind({"sid": SID})
    finally:
        bridge._rewind_fetch_last_user_message_id = orig_last
        bridge._rewind_call_kernel = orig_kernel
    return {"status": captured["status"], "payload": captured["payload"]}


def _capture_400() -> dict:
    h, captured = _handler(bridge._rewind_artifact_skipped("unused"))
    exc = RuntimeError(
        'kernel HTTP 400: {"error":{"code":"EUREKA_BAD_REQUEST","message":"bad rewind target"}}'
    )
    h._handle_rewind_kernel_error(exc, SID, "rewind-w4-400")
    return {"status": captured["status"], "payload": captured["payload"]}


def main() -> int:
    out = {
        "_meta": {
            "source": "modules/模块0_核适配层/u0_http_bridge.py (post W2 fix)",
            "captured_by": "W4 independent (real handler, kernel leg mocked)",
            "session_id": SID,
        },
        "skipped": _capture_receipt(bridge._rewind_artifact_skipped("artifact_leg_unresolved")),
        "blocked": _capture_receipt(bridge._rewind_artifact_blocked("no_safe_checkpoint")),
        "ok": _capture_receipt(
            {"applied": ["artifact:restored"], "conflict": [], "skipped": [], "status": "ok"}
        ),
        "kernel_400": _capture_400(),
    }
    path = os.path.join(HERE, "bridge_receipts_w2fix.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: (v.get("status"), (v.get("payload") or {}).get("verdict")
                          if isinstance(v.get("payload"), dict) else None)
                      for k, v in out.items() if k != "_meta"}, ensure_ascii=False))
    print(f"WROTE {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
