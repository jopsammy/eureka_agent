"""TX-7：模块i 侧消费者契约（旧 abort/busy 不破、受理不改状态、无自定义终止、fail-closed）。

覆盖：
- ``POST /session/{id}/terminate`` 受理（durable 控制面）**不写** ``session.terminal``、
  不改 ``SessionMeta.state``（accepted ≠ terminal）；
- ``SessionMeta.frame()`` 旧键保留 + TX-4A additive 键（旧消费者可忽略）；
- ``_replay_messages`` 的 ``after_seq`` 排他（无重复）；
- 未知错误 fail-closed（``EUREKA_NOT_READY``；未知 ``ExecutionError`` 码构造即拒）；
- 静态审计：session 层（http_api/router）没有 ``store.terminal`` 写口（桥/UI 不自定义终止）。

F40 唯一入口：``--script .../test_tx7_consumer_contract.py --script-arg --out --script-arg <dir>``。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
import router as router_module  # noqa: E402
from http_api import _error_body  # noqa: E402
from router import RouterService, SessionMeta  # noqa: E402
from 模块i_EurekaProkaryon.session.errors import ExecutionError  # noqa: E402

SID = "ses_" + "d" * 23 + "1"
REQ_ID = "req_tx7_route_0001"
T0 = "2026-11-16T10:00:00.000Z"
NODE_SCOPE = {"kind": "node"}
NODE_CASCADE = {
    "policy": "none",
    "ordering": "independent",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}
# 代码级硬墙（低于 F40 case 120s）：到点即 os._exit，不依赖外层适配器。
HARD_DEADLINE_S = 110.0


_WATCHDOG_STATE: dict = {"armed": False, "daemon": None, "interval_s": None, "triggered": False}


def _arm_watchdog(seconds: float = HARD_DEADLINE_S) -> threading.Timer:
    def _abort() -> None:
        _WATCHDOG_STATE["triggered"] = True
        heartbeat("watchdog_timeout", {"deadline_s": seconds})
        try:
            sys.stderr.write(f"WATCHDOG hard deadline {seconds}s exceeded; aborting\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass
        os._exit(97)

    timer = threading.Timer(seconds, _abort)
    timer.daemon = True
    timer.start()
    _WATCHDOG_STATE.update({
        "armed": timer.is_alive(),
        "daemon": timer.daemon,
        "interval_s": timer.interval,
        "triggered": False,
    })
    return timer


def heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    payload = {"step": step}
    if extra:
        payload.update(extra)
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
    except OSError:
        pass


class StubPort:
    def __init__(self, rows: list[dict] | None = None) -> None:
        self.rows = list(rows or [])
        self.fetch_calls = 0
        self.append_calls = 0

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        self.fetch_calls += 1
        rows = [row for row in self.rows if session_id is None or row["aggregate_id"] == session_id]
        if after_event_id is not None:
            anchor = next((row for row in rows if row["event_id"] == after_event_id), None)
            if anchor is None:
                raise ExecutionError("EUREKA_BAD_REQUEST", "Last-Event-ID 不存在于该聚合")
            after_seq = int(anchor["seq"])
        rows = [row for row in rows if int(row["seq"]) > int(after_seq)]
        rows.sort(key=lambda row: int(row["seq"]))
        return rows[: int(limit)]

    def append(self, *_args, **_kwargs):
        self.append_calls += 1
        raise AssertionError("session 层不得直接 append 真相面事件")


def _body() -> dict:
    return {
        "schema_version": "1.0.0",
        "request_id": REQ_ID,
        "session_id": SID,
        "scope": dict(NODE_SCOPE),
        "cascade": dict(NODE_CASCADE),
        "reason": "user_cancel",
        "requested_at": T0,
        "requester": {"kind": "user", "actor_id": "u1"},
    }


def _message_row(seq: int, text: str) -> dict:
    return {
        "event_id": f"evt_tx7_msg_{seq:08d}",
        "aggregate_id": SID,
        "seq": seq,
        "type": "message.user",
        "data": {"message_id": f"msg_tx7_{seq:08d}", "text": text},
        "durable": True,
        "appended_at_ms": 1760000000000 + seq,
    }


def _route_facts(root: str) -> dict:
    db_path = os.path.join(root, "control.db")
    port = StubPort([_message_row(0, "a"), _message_row(2, "b")])
    router = RouterService(
        pool=None,
        port=port,
        config=SimpleNamespace(instance_id="tx7", instance_offset=0, port=0),
        controller=None,
    )
    router._terminal_txn_path = db_path
    meta = SessionMeta(
        session_id=SID,
        agent="eureka",
        model={"provider": "p", "model_id": "m"},
        created_at_ms=0,
        shard_id="shard_1",
    )
    router._meta[SID] = meta
    try:
        state_before = meta.state
        status, payload = router.terminate(SID, _body())
        frame = meta.frame()
        return {
            "status": status,
            "code": payload.get("code"),
            "state_before": state_before,
            "state_after": meta.state,
            "txn_id": meta.terminal_txn_id,
            "accepted_at": meta.terminal_accepted_at,
            "port_append_calls": port.append_calls,
            "port_event_count": len(port.rows),
            "terminal_events": [
                row for row in port.rows
                if row.get("type") == "session.terminal" and row.get("aggregate_id") == SID
            ],
            "frame": frame,
            "frame_keys": sorted(frame),
            "messages_after_0": router._replay_messages(SID, 0, 50),
            "messages_all": router._replay_messages(SID, -1, 50),
        }
    finally:
        store = router._terminal_txn
        if store is not None:
            store.close()


def _error_facts() -> dict:
    known = _error_body(ExecutionError("EUREKA_SESSION_NOT_FOUND", "missing", SID))
    unknown_generic = _error_body(RuntimeError("boom"))
    unknown_code_rejected = False
    try:
        ExecutionError("EUREKA_NOT_A_CODE", "x")
    except ValueError:
        unknown_code_rejected = True
    return {
        "known": known,
        "unknown_generic": unknown_generic,
        "unknown_code_rejected": unknown_code_rejected,
    }


def _static_facts() -> dict:
    http_src = Path(_HERE, "http_api.py").read_text(encoding="utf-8")
    router_src = Path(_HERE, "router.py").read_text(encoding="utf-8")
    return {
        "http_has_terminal_write": ("store.terminal(" in http_src) or ("EventStore.terminal" in http_src),
        "router_has_terminal_write": ("store.terminal(" in router_src)
        or ("EventStore.terminal" in router_src),
        "http_has_terminal_event_literal": ('"type": "session.terminal"' in http_src),
        "router_has_terminal_event_literal": ('"type": "session.terminal"' in router_src),
    }


def _build_facts() -> dict:
    root = tempfile.mkdtemp(prefix="f701_tx7_")
    try:
        return {
            "route": _route_facts(root),
            "errors": _error_facts(),
            "static": _static_facts(),
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --------------------------------------------------------------------------- RED / GREEN


def _red_terminate_creates_terminal(f: dict) -> None:
    assert f["route"]["port_append_calls"] >= 1


def _red_accept_changes_state(f: dict) -> None:
    assert f["route"]["state_after"] == "terminal"


def _red_old_key_missing(f: dict) -> None:
    assert "session_id" not in f["route"]["frame_keys"]


def _red_additive_key_missing(f: dict) -> None:
    assert "terminal_transaction_id" not in f["route"]["frame_keys"]


def _red_messages_inclusive(f: dict) -> None:
    seqs = [int(node["seq"]) for node in f["route"]["messages_after_0"]["messages"]]
    assert 0 in seqs


def _red_unknown_error_is_success(f: dict) -> None:
    assert f["errors"]["unknown_generic"]["code"] == "TX_ACCEPTED"


def _red_static_terminal_write(f: dict) -> None:
    assert f["static"]["http_has_terminal_write"] is True


RED = {
    "terminate_creates_terminal": _red_terminate_creates_terminal,
    "accept_changes_state": _red_accept_changes_state,
    "old_key_missing": _red_old_key_missing,
    "additive_key_missing": _red_additive_key_missing,
    "messages_inclusive": _red_messages_inclusive,
    "unknown_error_is_success": _red_unknown_error_is_success,
    "static_terminal_write": _red_static_terminal_write,
}


def _green_accept_is_not_terminal(f: dict) -> None:
    r = f["route"]
    assert r["status"] == 202
    assert r["code"] == "TX_ACCEPTED"
    assert r["state_before"] == r["state_after"] == "idle"
    assert r["txn_id"] and r["accepted_at"]
    assert r["port_append_calls"] == 0
    assert r["port_event_count"] == 2
    assert r["terminal_events"] == []


def _green_frame_old_plus_additive(f: dict) -> None:
    keys = set(f["route"]["frame_keys"])
    old = {"session_id", "state", "version", "seq", "fencing_token",
           "executor_shard_id", "terminal_reason", "terminal_event_id"}
    assert old <= keys
    assert {"terminal_transaction_id", "terminal_accepted_at"} <= keys
    assert f["route"]["frame"]["state"] in ("idle", "busy", "terminal")


def _green_messages_after_seq_exclusive(f: dict) -> None:
    after0 = [int(node["seq"]) for node in f["route"]["messages_after_0"]["messages"]]
    all_seqs = [int(node["seq"]) for node in f["route"]["messages_all"]["messages"]]
    assert after0 == [2]
    assert all_seqs == [0, 2]


def _green_unknown_error_fail_closed(f: dict) -> None:
    e = f["errors"]
    assert e["known"]["code"] == "EUREKA_SESSION_NOT_FOUND"
    assert e["unknown_generic"]["code"] == "EUREKA_NOT_READY"
    assert e["unknown_code_rejected"] is True


def _green_no_custom_terminal_write(f: dict) -> None:
    s = f["static"]
    assert s["http_has_terminal_write"] is False
    assert s["router_has_terminal_write"] is False
    # 只允许读取/比较事件类型，不允许以字面量伪造事件帧
    assert s["http_has_terminal_event_literal"] is False
    assert s["router_has_terminal_event_literal"] is False


GREEN = {
    "accept_is_not_terminal": _green_accept_is_not_terminal,
    "frame_old_plus_additive": _green_frame_old_plus_additive,
    "messages_after_seq_exclusive": _green_messages_after_seq_exclusive,
    "unknown_error_fail_closed": _green_unknown_error_fail_closed,
    "no_custom_terminal_write": _green_no_custom_terminal_write,
}


# --------------------------------------------------------------------------- evidence


def _sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _write(out: Path, facts: dict, rows: list[dict], red_hits: int, green_pass: int,
           wall: float) -> None:
    (out / "assertions.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "case": "TX-7 module i consumer contract (old semantics / no custom terminal)",
                "instrument_self_check": {
                    "route_observed": facts["route"]["status"] == 202
                    and facts["route"]["port_append_calls"] == 0,
                    "messages_observed": len(facts["route"]["messages_all"]["messages"]) == 2,
                    "static_sources_scanned": 2,
                    "observation_occurred": (
                        facts["route"]["status"] == 202
                        and facts["route"]["txn_id"] is not None
                        and len(facts["route"]["messages_all"]["messages"]) == 2
                    ),
                },
                "code_wall": {
                    "hard_deadline_s": HARD_DEADLINE_S,
                    "backend": "threading.Timer + os._exit",
                    "armed": _WATCHDOG_STATE["armed"],
                    "daemon": _WATCHDOG_STATE["daemon"],
                    "interval_s": _WATCHDOG_STATE["interval_s"],
                    "triggered": _WATCHDOG_STATE["triggered"],
                },
                "fc_tx_7_2": {
                    "status": "UNDECIDABLE",
                    "reason": (
                        "IS rendering layer is outside this leaf's write surface; no live / "
                        "channel B in TX leaf. This module-i consumer-contract test proves "
                        "accept-is-not-terminal + old semantics, NOT IS display gating."
                    ),
                    "not_substituted_by": [
                        "test_tx7_consumer_contract.py (module i consumer contract)",
                        "test_u0_terminal_consumer_contract.py (adapter/schema contract)",
                    ],
                    "required_evidence": (
                        "IS only renders terminal when confirmed+verified; pending/failed/stale "
                        "must not be shown as terminal — needs IS renderer live or dedicated IS case."
                    ),
                },
                "facts": facts,
                "assertions": rows,
                "counts": {"red_hit": red_hits, "red_total": len(RED),
                           "green_pass": green_pass, "green_total": len(GREEN)},
                "wall_actual_s": round(wall, 3),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    rg = {
        "red": {"expected": "AssertionError on all", "hit": red_hits, "total": len(RED),
                "passed": red_hits == len(RED)},
        "green": {"expected": "pass on all", "passed_count": green_pass, "total": len(GREEN),
                  "passed": green_pass == len(GREEN)},
        "non_tautological": red_hits == len(RED) and green_pass == len(GREEN),
        "verdict": "PASS" if (red_hits == len(RED) and green_pass == len(GREEN)) else "FAIL",
    }
    (out / "red_green.json").write_text(
        json.dumps(rg, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "fixture.json").write_text(
        json.dumps(
            {
                "inputs": {
                    "session/http_api.py": _sha(Path(_HERE) / "http_api.py"),
                    "session/router.py": _sha(Path(_HERE) / "router.py"),
                    "test_tx7_consumer_contract.py": _sha(Path(__file__)),
                },
                "env": {"python": sys.version.split()[0], "mode": "in-process stub port"},
                "fixture": {"session_id": SID, "request_id": REQ_ID,
                            "frame_keys": facts["route"]["frame_keys"]},
                "note": "不改 BP/IS 产品码；只加测试/夹具；不依赖核/dev/桥。",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (out / "tx7_modulei_result.json").write_text(
        json.dumps({"schema_version": "1.0.0", "verdict": rg["verdict"],
                    "red": f"{red_hits}/{len(RED)}", "green": f"{green_pass}/{len(GREEN)}",
                    "wall_actual_s": round(wall, 3)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def run(out: Path | None = None) -> int:
    if out is None:
        ap = argparse.ArgumentParser()
        ap.add_argument("--out", required=True)
        out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    watchdog = _arm_watchdog()
    try:
        heartbeat("start")
        facts = _build_facts()
        heartbeat("collected")

        rows: list[dict] = []
        red_hits = 0
        for name, fn in RED.items():
            try:
                fn(facts)
            except AssertionError as exc:
                rows.append({"id": f"R-{name}", "phase": "RED", "expected": "AssertionError",
                             "actual": "AssertionError", "passed": True, "note": str(exc)})
                red_hits += 1
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
            else:
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": "no exception (恒真判据)"})

        green_pass = 0
        for name, fn in GREEN.items():
            try:
                fn(facts)
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"})
            else:
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": True})
                green_pass += 1

        wall = time.monotonic() - start
        _write(out, facts, rows, red_hits, green_pass, wall)
        heartbeat("done", {"red": red_hits, "green": green_pass})
        ok = red_hits == len(RED) and green_pass == len(GREEN)
        print(json.dumps({"case": "TX-7-modulei", "red": f"{red_hits}/{len(RED)}",
                          "green": f"{green_pass}/{len(GREEN)}", "wall_s": round(wall, 3)},
                         ensure_ascii=False))
        return 0 if ok else 1
    finally:
        watchdog.cancel()


def test_tx7_modulei_consumer_contract(tmp_path):
    assert run(out=Path(tmp_path)) == 0


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
