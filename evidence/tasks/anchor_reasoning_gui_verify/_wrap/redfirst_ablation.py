# -*- coding: utf-8 -*-
"""Red-first ablation harness (independent verification, batch: new-kernel->GUI display).

For each seam touched by this batch we run the SAME green assertion twice:
  - GREEN: against the real product code -> must (a) not raise.
  - RED:   after ablating the new behaviour back to the pre-fix form -> must raise.
Non-tautological == green passed AND red raised. If both hold for every seam, the
assertions genuinely discriminate the fix from its absence (exit 0). Otherwise exit 1.

This is red-first evidence only; the authoritative GREEN evidence is the test files
run through test_entry_adapter. Does not modify product code (ablation is in-process,
restored immediately).
"""
import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_MODULES = os.path.join(_ROOT, "modules")
for _p in (_ROOT, _MODULES):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_redfirst"


def _single_reasoning():
    return {"id": "e1", "type": "part.reasoning", "aggregate_id": SID, "seq": 1,
            "appended_at_ms": 1000,
            "data": {"sessionID": SID, "message_id": "m1", "part_id": "p1",
                     "seq": 1, "text": "hello"}}


def _assistant_event():
    return {"id": "a1", "type": "message.assistant", "data": {
        "sessionID": SID, "message_id": "m1", "role": "assistant",
        "created_at_ms": 1700000000123, "text": "hi",
        "usage": {"prompt_tokens": 11, "completion_tokens": 3,
                  "total_tokens": 14, "reasoning_tokens": 5},
        "tool_calls": []}}


def _tool_call(ms=1000):
    return {"id": "c1", "type": "tool.call", "appended_at_ms": ms,
            "data": {"sessionID": SID, "message_id": "m1", "tool_call_id": "call_1",
                     "name": "write", "arguments": json.dumps({"path": "a.md"})}}


def _tool_result(call_id="call_1", ok=True, ms=2000):
    return {"id": "r1", "type": "tool.result", "appended_at_ms": ms,
            "data": {"sessionID": SID, "message_id": "m1", "tool_call_id": call_id,
                     "name": "write", "ok": ok, "content": {"bytes": 1},
                     "error_code": None}}


# ---- green assertions (must pass on real code) ------------------------------
def green_reasoning():
    frames = bridge._DurableReasoningMapper().map(_single_reasoning())
    types = [f["type"] for f in frames]
    assert types == ["session.next.reasoning.started",
                     "session.next.reasoning.delta",
                     "session.next.reasoning.ended"], types
    assert frames[1]["data"]["delta"] == "hello"


def green_step_ended():
    out = kernel._map_v1_event(_assistant_event())
    assert len(out) == 1, out
    d = out[0]["data"]
    assert out[0]["type"] == "session.next.step.ended", out[0]["type"]
    assert d["tokens"]["input"] == 11 and d["tokens"]["output"] == 3, d.get("tokens")
    assert d["tokens"]["reasoning"] == 5, d.get("tokens")
    assert d["time"]["completed"] == 1700000000123, d.get("time")


def green_tool_frame():
    m = bridge._DurableToolMapper()
    m.map(_tool_call())
    frames = m.map(_tool_result())
    assert len(frames) == 1, frames
    data = frames[0]["data"]
    assert frames[0]["type"] == "session.next.tool.success", frames[0]["type"]
    assert data.get("input") == {"path": "a.md"}, data.get("input")
    assert data.get("time") == {"end": 2000}, data.get("time")


def green_history_tokens():
    item = {"message_id": "h1", "role": "assistant", "seq": 3,
            "created_at_ms": 1700000000456, "content": None,
            "data": {"usage": {"prompt_tokens": 11, "completion_tokens": 3,
                               "total_tokens": 14, "reasoning_tokens": 5}},
            "parts": []}
    proj = kernel._project_message(kernel._normalize_prokaryon_message(item))
    assert proj["tokens"] == {"input": 11, "output": 3, "reasoning": 5}, proj.get("tokens")


SEAMS = [
    ("reasoning_frames",
     green_reasoning,
     lambda: _delattr(bridge, "_DurableReasoningMapper")),
    ("step_ended_tokens",
     green_step_ended,
     lambda: _patch_identity(kernel, "_map_v1_event")),
    ("tool_frame_input_time",
     green_tool_frame,
     lambda: _delattr(bridge, "_DurableToolMapper")),
    ("history_tokens",
     green_history_tokens,
     lambda: _patch_drop_tokens(kernel, "_project_message")),
]

_SAVED = []


def _delattr(mod, name):
    _SAVED.append((mod, name, getattr(mod, name, None), hasattr(mod, name)))
    if hasattr(mod, name):
        delattr(mod, name)


def _patch_identity(mod, name):
    real = getattr(mod, name)
    _SAVED.append((mod, name, real, True))
    setattr(mod, name, lambda ev: [ev])  # pre-fix: no message.assistant branch


def _patch_drop_tokens(mod, name):
    real = getattr(mod, name)

    def _ab(proj):
        p = dict(real(proj)) if isinstance(real(proj), dict) else real(proj)
        if isinstance(p, dict):
            p.pop("tokens", None)
        return p

    _SAVED.append((mod, name, real, True))
    setattr(mod, name, _ab)


def _restore():
    for mod, name, val, existed in reversed(_SAVED):
        if existed:
            setattr(mod, name, val)
        elif hasattr(mod, name):
            delattr(mod, name)
    _SAVED.clear()


def _run(fn):
    try:
        fn()
        return True, ""
    except Exception as exc:  # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, exc)


def main():
    report = {"seams": [], "all_non_tautological": True}
    for label, green, ablate in SEAMS:
        g_ok, g_err = _run(green)
        if not g_ok:
            report["seams"].append({"seam": label, "green": False, "note": "green failed", "detail": g_err})
            report["all_non_tautological"] = False
            continue
        ablate()
        r_raises, r_err = _run(green)
        _restore()
        non_taut = (g_ok and not r_raises)
        report["seams"].append({"seam": label, "green": g_ok,
                                "red_raised": not r_raises, "red_detail": r_err,
                                "non_tautological": non_taut})
        if not non_taut:
            report["all_non_tautological"] = False
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_non_tautological"] else 1


if __name__ == "__main__":
    sys.exit(main())
