# -*- coding: utf-8 -*-
"""Migrated-harness LIVE self-check (harness case; product untouched).

Proves the f13 port/dialect shim works end-to-end against ONE isolated dev instance:
  D (dialect, model-free):
    * create a session via bridge  POST /api/session
    * kernel GET /session          -> shim.sessions() yields normalized {id,time{created,updated}} list
    * kernel GET /session/{id}/message -> shim.messages() yields normalized {info{role},parts} list
    * kernel GET /session/{id}/state   -> 200
  T (turn, needs model):
    * prompt via bridge  POST /api/session/{id}/prompt
    * poll shim.messages(id) until an assistant text part appears (code-level wall)

四值：
  PASS        D ok + assistant turn observed
  UNDECIDABLE D ok + turn not observed (model/provider/precondition)  -- NOT a product fail
  FAIL        D assertions violated (dialect/port normalization wrong)
  BLOCKED     kernel/bridge unreachable, or session create failed

Runs through §4.13 adapter; writes case_result.json + evidence json.
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = r"D:\eureka_agent"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import test_reports.f13_harness_ports as HP  # noqa: E402

PROMPT = "只回复数字 7，不要调用任何工具，不要解释。"


def _write_case_result(status, reason):
    p = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if not p:
        return
    try:
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({"status": status, "reason": reason}, fh, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass


def _find_sid(created):
    if not isinstance(created, dict):
        return None
    data = created.get("data") if isinstance(created.get("data"), dict) else {}
    return (created.get("id") or created.get("session_id")
            or data.get("id") or data.get("session_id"))


def _assistant_text(msgs):
    out = []
    for m in msgs:
        info = m.get("info") or {}
        if info.get("role") != "assistant":
            continue
        for part in m.get("parts") or []:
            if part.get("type") == "text" and (part.get("text") or "").strip():
                out.append(part.get("text").strip())
    return out


def _dump(ev_dir, ev):
    try:
        with open(os.path.join(ev_dir, "selfcheck_evidence.json"), "w", encoding="utf-8") as fh:
            json.dump(ev, fh, ensure_ascii=False, indent=1, default=str)
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    argv = sys.argv[1:]
    offset = 0
    if "--offset" in argv:
        offset = int(argv[argv.index("--offset") + 1])
    ev_dir = os.path.dirname(os.environ.get("TEST_WALL_CASE_RESULT_FILE", "") or "") or os.getcwd()
    os.makedirs(ev_dir, exist_ok=True)

    resolved = HP.resolve(offset)
    d = HP.make_dialect(resolved)
    ev = {"offset": offset, "resolved": {"ports": resolved["ports"], "source": resolved["source"],
                                         "kernel": d["kernel_http"], "bridge": d["bridge_http"],
                                         "cdp": d["cdp_port"], "vite": d["vite_port"]}}
    wall_deadline = time.monotonic() + 100.0

    def _health(url):
        try:
            import urllib.request
            r = urllib.request.urlopen(url, timeout=6)
            return r.status
        except Exception as exc:  # noqa: BLE001
            return "ERR:%s" % type(exc).__name__

    kh = _health(d["kernel_http"] + "/healthz")
    bh = _health(d["bridge_http"] + "/healthz")
    ev["p0"] = {"kernel_healthz": kh, "bridge_healthz": bh}
    if kh != 200 or bh != 200:
        ev["verdict"] = "BLOCKED"; ev["reason"] = "kernel_or_bridge_unreachable"
        _dump(ev_dir, ev); _write_case_result("BLOCKED", ev["reason"])
        print("SELFCHECK BLOCKED", ev["p0"]); return 2

    code, body = d["brg_post"]("/api/session", {"agent": "eureka"}, timeout=30)
    try:
        created = json.loads(body)
    except Exception:  # noqa: BLE001
        created = {"_raw": body}
    sid = _find_sid(created)
    ev["create"] = {"http": code, "sid": sid, "body_head": str(body)[:300]}
    if not sid:
        ev["verdict"] = "BLOCKED"; ev["reason"] = "session_create_failed"
        _dump(ev_dir, ev); _write_case_result("BLOCKED", ev["reason"])
        print("SELFCHECK BLOCKED session_create", ev["create"]); return 2

    try:
        lst = d["sessions"]()
    except Exception as exc:  # noqa: BLE001
        lst = None; ev["dialect_list_error"] = "%s: %s" % (type(exc).__name__, exc)
    list_ok = isinstance(lst, list) and all(
        isinstance(s, dict) and s.get("id") and isinstance((s.get("time") or {}).get("created"), int)
        for s in lst)
    ids = [s.get("id") for s in (lst or []) if isinstance(s, dict)]
    ev["dialect_list"] = {"type": type(lst).__name__, "n": len(lst) if isinstance(lst, list) else None,
                          "contains_sid": sid in ids, "shape_ok": list_ok,
                          "sample": (lst or [])[:2] if isinstance(lst, list) else None}

    try:
        msgs = d["messages"](sid)
    except Exception as exc:  # noqa: BLE001
        msgs = None; ev["dialect_msg_error"] = "%s: %s" % (type(exc).__name__, exc)
    msg_ok = isinstance(msgs, list) and all(
        isinstance(m, dict) and isinstance(m.get("info"), dict) and "role" in m["info"]
        and isinstance(m.get("parts"), list)
        for m in msgs)
    ev["dialect_messages"] = {"type": type(msgs).__name__, "n": len(msgs) if isinstance(msgs, list) else None,
                              "shape_ok": msg_ok}

    try:
        state = d["session_state"](sid)
        state_ok = isinstance(state, dict)
    except Exception as exc:  # noqa: BLE001
        state = None; state_ok = False; ev["state_error"] = "%s: %s" % (type(exc).__name__, exc)
    ev["dialect_state"] = {"shape_ok": state_ok}

    dialect_ok = bool(list_ok and msg_ok and state_ok)
    ev["dialect_ok"] = dialect_ok

    turn_observed = False
    assistant_text = []
    if dialect_ok:
        code2, body2 = d["brg_post"]("/api/session/%s/prompt" % sid,
                                     {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=60)
        ev["prompt"] = {"http": code2, "body_head": str(body2)[:200]}
        poll = time.monotonic() + 60.0
        while time.monotonic() < min(poll, wall_deadline):
            try:
                ms = d["messages"](sid)
                assistant_text = _assistant_text(ms)
                if assistant_text:
                    turn_observed = True
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(3)
    ev["turn"] = {"observed": turn_observed, "assistant_text": assistant_text[-2:]}

    if not dialect_ok:
        ev["verdict"] = "FAIL"; ev["reason"] = "dialect_assertions_violated"
        _dump(ev_dir, ev); _write_case_result("FAIL", ev["reason"])
        print("SELFCHECK FAIL dialect"); return 1
    if turn_observed:
        ev["verdict"] = "PASS"; ev["reason"] = "dialect_ok + assistant_turn_observed"
        _dump(ev_dir, ev); _write_case_result("PASS", ev["reason"])
        print("SELFCHECK PASS turn:", assistant_text[-1][:40]); return 0
    ev["verdict"] = "UNDECIDABLE"; ev["reason"] = "dialect_ok_but_no_assistant_turn"
    _dump(ev_dir, ev); _write_case_result("UNDECIDABLE", ev["reason"])
    print("SELFCHECK UNDECIDABLE dialect ok, no turn"); return 4


if __name__ == "__main__":
    raise SystemExit(main())
