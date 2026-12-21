#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""TX-7：接口 / 消费者契约（pyi/schema 投影一致、错误码映射、兼容不破、confirmed 不伪造）。

被测（只读 + 纯函数，不依赖真实核 / dev / 桥）：
- ``u0_kernel_adapter`` 的 ``_tx_terminal_event_from_raw`` / ``_tx_terminal_view_from_event`` /
  ``_tx_validate_terminal_view`` / ``_tx_error_from_response`` / ``_map_v1_event``；
- ``public/interface_stub/U0_kernel_adapter.pyi``（2.1.0）与 ``public/schema/terminal/*.json``（只读）。

F40 唯一入口：``--script .../test_u0_terminal_consumer_contract.py --script-arg --out --script-arg <dir>``。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

# 不写 public/**：本测试只 json.load（不 import public 下的 .py）。
sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[2]
TERMINAL_SCHEMA_DIR = REPO / "public" / "schema" / "terminal"
PYI = REPO / "public" / "interface_stub" / "U0_kernel_adapter.pyi"
if str(REPO / "modules") not in sys.path:
    sys.path.insert(0, str(REPO / "modules"))

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_" + "c" * 23 + "1"
EVT_ID = "evt_tx7_0000000000000001"
TERM_ID = "term_tx7_0000000000001"
TXN_ID = "txn_tx7_0000000001"
REQ_ID = "req_tx7_0000000001"
T0 = "2026-11-16T10:00:00.000Z"
T1 = "2026-11-16T10:00:00.010Z"
T2 = "2026-11-16T10:00:00.020Z"
T3 = "2026-11-16T10:00:00.030Z"
DIGEST = "sha256:" + "b" * 16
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


def _load(name: str) -> dict:
    with open(TERMINAL_SCHEMA_DIR / name, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _terminal_data(**overrides) -> dict:
    data = {
        "transaction_id": TXN_ID,
        "terminal_id": TERM_ID,
        "idempotency_key": REQ_ID,
        "reason": "interrupted",
        "cause": "user_cancel",
        "error_code": None,
        "forced": False,
        "scope_kind": "node",
        "scope_digest": DIGEST,
        "cascade_policy": "none",
        "cascade_ordering": "independent",
        "accepted_at": T0,
        "terminal_at": T1,
        "committed_at": T2,
        "confirmed_at": T3,
        "lease_id": "lease_tx7_0001",
        "executor_shard_id": "shard-1",
        "causation_id": None,
        "correlation_id": REQ_ID,
        "payload": None,
        "resolved_targets": [SID],
    }
    data.update(overrides)
    return data


def _raw_terminal(**overrides) -> dict:
    raw = {
        "schema_version": 1,
        "event_id": EVT_ID,
        "aggregate_id": SID,
        "seq": 7,
        "type": "session.terminal",
        "durable": True,
        "fencing_token": 1,
        "data": _terminal_data(),
    }
    raw.update(overrides)
    return raw


def _pending_confirmed_view() -> dict:
    view = kernel._tx_empty_terminal_view(SID)
    view.update(
        {
            "status": "pending",
            "transaction_id": TXN_ID,
            "accepted_at": T0,
            "confirmed": True,
            "confirmed_at": T3,
            "integrity": "verified",
        }
    )
    return view


def _failed_without_code_view() -> dict:
    view = kernel._tx_empty_terminal_view(SID)
    view.update({"status": "failed", "transaction_id": TXN_ID, "confirmed": False})
    return view


def _bridge_compat_confirmed_view() -> dict:
    view = dict(kernel._tx_terminal_view_from_event(SID, _raw_terminal()))
    view["source"] = "bridge_compat"
    return view


def _build_facts() -> dict:
    view_schema = _load("terminal_view.schema.json")
    event_schema = _load("terminal_event.schema.json")
    state_schema = _load("session_state_view.schema.json")
    catalog = _load("terminal_error_codes.json")
    codes = {entry["code"]: entry for entry in catalog["codes"]}

    pyi_text = PYI.read_text(encoding="utf-8")
    event = kernel._tx_terminal_event_from_raw(SID, _raw_terminal())
    view = kernel._tx_terminal_view_from_event(SID, _raw_terminal())
    empty = kernel._tx_empty_terminal_view(SID)

    error_rows = []
    for code, entry in sorted(codes.items()):
        mapped = kernel._tx_error_from_response(int(entry["http"]), {"code": code})
        error_rows.append(
            {
                "code": code,
                "got": mapped.code,
                "expected_retryable": bool(entry["retryable"]),
                "got_retryable": bool(mapped.retryable),
                "ok": mapped.code == code and bool(mapped.retryable) == bool(entry["retryable"]),
            }
        )
    unknown = kernel._tx_error_from_response(500, {"code": "EUREKA_NOT_A_CATALOG_CODE"})
    seq_gap = kernel._tx_error_from_response(409, {"code": "EUREKA_SEQ_GAP"})

    compat_data = _terminal_data()
    compat_data["sessionID"] = SID
    normalized = {
        "id": EVT_ID,
        "type": "session.terminal",
        "seq": 7,
        "fencing_token": 1,
        "data": compat_data,
    }
    kernel._terminal_compat_reset()
    compat = kernel._map_v1_event(dict(normalized))
    incomplete = {
        "id": "evt_tx7_incomplete_0001",
        "type": "session.terminal",
        "seq": 8,
        "fencing_token": 1,
        "data": {"sessionID": SID, "reason": "interrupted"},
    }
    kernel._terminal_compat_reset()
    compat_incomplete = kernel._map_v1_event(dict(incomplete))
    kernel._terminal_compat_reset()
    legacy_idle = kernel._map_v1_event(
        {"id": "evt_tx7_idle_0001", "type": "session.idle", "data": {"sessionID": SID}}
    )
    kernel._terminal_compat_reset()

    terminal_frame = compat[0] if compat else {}
    frame_terminal = (terminal_frame.get("data") or {}).get("terminal") or {}
    internal_fields = {"payload_hash", "attempts", "scope_snapshot", "request_id",
                       "cascade_json", "scope_json"}

    return {
        "schemas": {
            "view_props": sorted(view_schema["properties"]),
            "event_props": sorted(event_schema["properties"]),
            "state_props": sorted(state_schema["properties"]),
            "view_required": sorted(view_schema["required"]),
            "event_required": sorted(event_schema["required"]),
            "catalog_codes": sorted(codes),
        },
        "pyi": {
            "version": "@version 2.1.0" in pyi_text,
            "request_termination": "async def request_termination(" in pyi_text,
            "fetch_session_state": "async def fetch_session_state(" in pyi_text,
            "fetch_terminal": "async def fetch_terminal(" in pyi_text,
            "replay_session_events": "async def replay_session_events(" in pyi_text,
        },
        "event": event,
        "view": view,
        "empty": empty,
        "errors": {
            "rows": error_rows,
            "unknown_code": {"code": unknown.code, "retryable": unknown.retryable},
            "seq_gap_code": seq_gap.code,
            "adapter_retryable": sorted(kernel._TERMINAL_RETRYABLE_CODES),
        },
        "validators": {
            "pending_confirmed_errors": kernel._tx_validate_terminal_view(_pending_confirmed_view()),
            "failed_without_code_errors": kernel._tx_validate_terminal_view(
                _failed_without_code_view()
            ),
            "bridge_compat_confirmed_errors": kernel._tx_validate_terminal_view(
                _bridge_compat_confirmed_view()
            ),
            "canonical_errors": kernel._tx_validate_terminal_view(view),
            "empty_errors": kernel._tx_validate_terminal_view(empty),
        },
        "compat": {
            "frame_count": len(compat),
            "frame_type": terminal_frame.get("type"),
            "frame_terminal_confirmed": frame_terminal.get("confirmed"),
            "frame_terminal_status": frame_terminal.get("status"),
            "internal_leak": sorted(set(frame_terminal) & internal_fields),
            "incomplete_frame_count": len(compat_incomplete),
            "incomplete_types": [item.get("type") for item in compat_incomplete],
            "legacy_idle_types": [item.get("type") for item in legacy_idle],
        },
        "keys": {
            "view_adapter": sorted(kernel._TERMINAL_VIEW_KEYS),
            "event_adapter": sorted(kernel._TERMINAL_EVENT_KEYS),
            "state_adapter": sorted(kernel._TERMINAL_STATE_VIEW_KEYS),
            # C3-FIX（2026-11-26）：`run_start_seq` 属 public schema 的 optional 键，adapter 侧登记在
            # `_TERMINAL_*_VIEW_OPTIONAL_KEYS`（unknown 检测已 union）。一致性比对按「已知键面 =
            # required ∪ optional」对 schema properties；样本 payload 可缺 optional，故
            # `*_adapter`（required）用于 payload 形状断言，`*_adapter_known` 用于 schema 一致性。
            "view_adapter_known": sorted(set(kernel._TERMINAL_VIEW_KEYS)
                                         | set(kernel._TERMINAL_VIEW_OPTIONAL_KEYS)),
            "state_adapter_known": sorted(set(kernel._TERMINAL_STATE_VIEW_KEYS)
                                          | set(kernel._TERMINAL_STATE_VIEW_OPTIONAL_KEYS)),
            "aliases": sorted(set(kernel._TERMINAL_CODE_ALIASES.values())),
        },
    }


# --------------------------------------------------------------------------- RED / GREEN


def _red_view_schema_has_private_key(f: dict) -> None:
    assert "terminal_txn_id" in f["schemas"]["view_props"]


def _red_retryable_wrong(f: dict) -> None:
    assert next(row for row in f["errors"]["rows"] if row["code"] == "TX_ACCEPTED")[
        "expected_retryable"
    ] is True


def _red_pending_confirmed_accepted(f: dict) -> None:
    assert f["validators"]["pending_confirmed_errors"] == []


def _red_failed_without_code_accepted(f: dict) -> None:
    assert f["validators"]["failed_without_code_errors"] == []


def _red_bridge_compat_confirmed_accepted(f: dict) -> None:
    assert f["validators"]["bridge_compat_confirmed_errors"] == []


def _red_missing_fields_fabricates(f: dict) -> None:
    assert f["compat"]["incomplete_types"] == ["session.idle"]


def _red_error_alias_miss(f: dict) -> None:
    assert f["errors"]["seq_gap_code"] == "TX_UNAVAILABLE"


RED = {
    "view_schema_has_private_key": _red_view_schema_has_private_key,
    "retryable_wrong": _red_retryable_wrong,
    "pending_confirmed_accepted": _red_pending_confirmed_accepted,
    "failed_without_code_accepted": _red_failed_without_code_accepted,
    "bridge_compat_confirmed_accepted": _red_bridge_compat_confirmed_accepted,
    "missing_fields_fabricates": _red_missing_fields_fabricates,
    "error_alias_miss": _red_error_alias_miss,
}


def _green_schema_projection_consistent(f: dict) -> None:
    assert f["keys"]["view_adapter_known"] == f["schemas"]["view_props"]
    assert f["keys"]["event_adapter"] == f["schemas"]["event_props"]
    assert f["keys"]["state_adapter_known"] == f["schemas"]["state_props"]
    available = set(f["schemas"]["catalog_codes"])
    assert set(f["keys"]["aliases"]) <= available
    assert f["pyi"] == {
        "version": True,
        "request_termination": True,
        "fetch_session_state": True,
        "fetch_terminal": True,
        "replay_session_events": True,
    }


def _green_event_view_contract(f: dict) -> None:
    event = f["event"]
    view = f["view"]
    assert set(event) == set(f["keys"]["event_adapter"])
    assert set(view) == set(f["keys"]["view_adapter"])
    assert set(event) >= set(f["schemas"]["event_required"])
    assert set(view) >= set(f["schemas"]["view_required"])
    assert view["status"] == "confirmed"
    assert view["integrity"] == "verified"
    assert view["confirmed"] is True
    assert view["source"] == "kernel"
    assert view["stale"] is False
    assert view["terminal_event_id"] == event["event_id"]
    assert view["seq"] == event["seq"]
    assert f["validators"]["canonical_errors"] == []
    assert f["validators"]["empty_errors"] == []
    assert f["empty"]["status"] == "none" and f["empty"]["confirmed"] is False


def _green_error_catalog_mapping(f: dict) -> None:
    assert all(row["ok"] for row in f["errors"]["rows"]), [
        row for row in f["errors"]["rows"] if not row["ok"]
    ]
    assert len(f["errors"]["rows"]) == len(f["schemas"]["catalog_codes"])
    assert f["errors"]["unknown_code"] == {"code": "TX_UNAVAILABLE", "retryable": True}
    assert f["errors"]["seq_gap_code"] == "TX_REPLAY_GAP"
    expected_retryable = sorted(
        row["code"] for row in f["errors"]["rows"] if row["expected_retryable"]
    )
    assert f["errors"]["adapter_retryable"] == expected_retryable


def _green_isdont_fabricate_confirmed(f: dict) -> None:
    assert f["validators"]["pending_confirmed_errors"], "pending+confirmed 必须被拒"
    assert f["validators"]["failed_without_code_errors"], "failed 无 error_code 必须被拒"
    assert f["validators"]["bridge_compat_confirmed_errors"], "bridge_compat confirmed 必须被拒"


def _green_compat_single_source(f: dict) -> None:
    c = f["compat"]
    assert c["frame_count"] == 1
    assert c["frame_type"] == "session.idle"
    assert c["frame_terminal_confirmed"] is True
    assert c["frame_terminal_status"] == "confirmed"
    assert c["internal_leak"] == []
    # 缺 V2 字段：fail-closed 透传原事件，不伪造 idle/terminal
    assert c["incomplete_frame_count"] == 1
    assert c["incomplete_types"] == ["session.terminal"]
    # 旧 session.idle（无 terminal 载荷）语义不变
    assert c["legacy_idle_types"] == ["session.status"]


GREEN = {
    "schema_projection_consistent": _green_schema_projection_consistent,
    "event_view_contract": _green_event_view_contract,
    "error_catalog_mapping": _green_error_catalog_mapping,
    "is_dont_fabricate_confirmed": _green_isdont_fabricate_confirmed,
    "compat_single_source": _green_compat_single_source,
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
                "case": "TX-7 interface/consumer contract (pyi/schema/error/compat)",
                "instrument_self_check": {
                    "public_schema_loaded": len(facts["schemas"]["catalog_codes"]) > 0,
                    "pyi_loaded": facts["pyi"]["version"],
                    "error_round_trips": len(facts["errors"]["rows"]),
                    "compat_frame_observed": facts["compat"]["frame_count"],
                    "observation_occurred": (
                        facts["compat"]["frame_count"] == 1
                        and facts["view"]["status"] == "confirmed"
                        and len(facts["errors"]["rows"]) > 0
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
                        "channel B in TX leaf. This adapter/schema test proves TX-7.1 "
                        "(BP projection + confirmed not fabricated), NOT IS display gating."
                    ),
                    "not_substituted_by": [
                        "test_u0_terminal_consumer_contract.py (adapter/schema contract)",
                        "test_tx7_consumer_contract.py (module i consumer contract)",
                    ],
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
                    "u0_kernel_adapter.py": _sha(REPO / "modules" / "模块0_核适配层"
                                                 / "u0_kernel_adapter.py"),
                    "U0_kernel_adapter.pyi": _sha(PYI),
                    "terminal_view.schema.json": _sha(
                        TERMINAL_SCHEMA_DIR / "terminal_view.schema.json"
                    ),
                    "terminal_event.schema.json": _sha(
                        TERMINAL_SCHEMA_DIR / "terminal_event.schema.json"
                    ),
                    "session_state_view.schema.json": _sha(
                        TERMINAL_SCHEMA_DIR / "session_state_view.schema.json"
                    ),
                    "terminal_error_codes.json": _sha(
                        TERMINAL_SCHEMA_DIR / "terminal_error_codes.json"
                    ),
                },
                "env": {"python": sys.version.split()[0], "mode": "pure functions + read-only public"},
                "note": "不 import public 下的 .py；不写 public；不依赖核/dev/桥。",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (out / "tx7_result.json").write_text(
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
        print(json.dumps({"case": "TX-7", "red": f"{red_hits}/{len(RED)}",
                          "green": f"{green_pass}/{len(GREEN)}", "wall_s": round(wall, 3)},
                         ensure_ascii=False))
        return 0 if ok else 1
    finally:
        watchdog.cancel()


def test_tx7_consumer_contract(tmp_path):
    assert run(out=Path(tmp_path)) == 0


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
