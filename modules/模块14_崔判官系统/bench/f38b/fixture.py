#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic ``rd-trace-1.0.0`` fixture generator (std-lib only).

Purpose: give the bench skeleton a small, deterministic, schema-conformant trace
so the **instrument self-check** can prove "the observation actually happened"
(rows loaded > 0, every arm dispatched, records carry all §4 fields, INV-P3
two-run equality).  This fixture is **not** a product workload and proves
nothing about coverage or strategy quality.

W4 discriminating fixture (2026-11-24)
-------------------------------------
The W3 fixture put exactly one successful reversible write at step 1 of *every*
window, so S0's per-window ``window_close`` was always counted and the
window-existence coverage metric saturated at 1.0 (no headroom; S0 == oracle).
The W4 fixture adds **discriminating power** required by ``GROUP_CONTRACT §4.1``
(J-faithful distance) without touching any threshold:

  * two sessions, **four** windows each (8 windows / 32 steps, ``seq`` global);
  * **per-window success phase** — the single successful reversible write may sit
    at step 1/2/3, and some windows have **no** successful write at all
    (all writes governance-denied) ⇒ S0's ``window_close`` is NOT counted there;
  * internal-phase coverage — faults can land on step 1/2/3 inside a window, not
    only on window boundaries.

The layout is deterministic and frozen in :data:`FIXTURE_LAYOUT`.  ``seq`` stays
globally monotonic and each ``(session_id, window_index)`` is unique so the
``inject_seq`` fault-point lookups stay unambiguous.
"""

from __future__ import annotations

import json
import os
from typing import Any

SCHEMA_VERSION = "rd-trace-1.0.0"
SOURCE = "replay-private"
CONSENT_REF = None  # replay-private => null (anti-disguise)
MODEL = "deepseek:deepseek-flash"

# ---------------------------------------------------------------------------
# W4 discriminating fixture layout (frozen, deterministic).
#
# Each entry = (session_id, window_index, success_phase):
#   success_phase in {1, 2, 3} -> the ONLY successful reversible write sits at
#       that step of the window (the other pre-close steps are denied writes);
#   success_phase is None      -> NO successful write in the window (all
#       writes denied) => S0's ``window_close`` is NOT counted for it.
#
# Steps per window = 3 write-steps + 1 bash close marker (4).  ``seq`` is global
# and monotonic: session A -> seq 1..16, session B -> seq 17..32.
# ---------------------------------------------------------------------------
WINDOW_LAYOUT = (
    ("sid_fixtureA", 1, 2),     # A w1: success at step 2
    ("sid_fixtureA", 2, None),  # A w2: no successful write (all denied)
    ("sid_fixtureA", 3, 1),     # A w3: success at step 1
    ("sid_fixtureA", 4, 3),     # A w4: success at step 3
    ("sid_fixtureB", 1, 2),     # B w1: success at step 2 (first window of B)
    ("sid_fixtureB", 2, None),  # B w2: no successful write (all denied)
    ("sid_fixtureB", 3, 1),     # B w3: success at step 1
    ("sid_fixtureB", 4, 3),     # B w4: success at step 3
)

STEPS_PER_WINDOW = 4  # 3 write-steps + 1 bash close marker


def _mk_record(
    *,
    seq: int,
    session_id: str,
    window_index: int,
    window_id: str,
    tool_kind: str,
    reversible: Any,
    bytes_logical: int,
    path_scope: Any,
    close_reason: Any,
    prev_seq: int,
    cur_seq: int,
) -> dict[str, Any]:
    tool_name = {
        "write": "write",
        "read": "read",
        "bash": "bash",
    }.get(tool_kind, "other")
    return {
        "schema_version": SCHEMA_VERSION,
        "ts": 1_700_000_000_000 + seq,
        "source": SOURCE,
        "consent_ref": CONSENT_REF,
        "session": {
            "session_id": session_id,
            "agent": "eureka",
            "model": MODEL,
            "parent_session_id": None,
            "started_at": 1_700_000_000_000,
        },
        "request": {
            "request_id": "req_%s_%d" % (session_id, window_index),
            "window_index": window_index,
            "prompt_hash": "sha256:fixture",
        },
        "window": {
            "window_id": window_id,
            "opened_at": 1_700_000_000_000,
            "closed_at": 1_700_000_000_000 + seq,
            "prev_seq": prev_seq,
            "cur_seq": cur_seq,
            "close_reason": close_reason,
        },
        "step": {
            "seq": seq,
            "phase": "post_exec",
            "step_id": "st_%s_%d" % (session_id, seq),
            "tool_call_id": "call_%s_%d" % (session_id, seq),
            "tool_name": tool_name,
        },
        "tool": {
            "kind": tool_kind,
            "path_scope": path_scope,
            "reversible": reversible,
            "bytes_written": bytes_logical if reversible is True else 0,
        },
        "write": {
            "bytes_logical": bytes_logical,
            "paths": [path_scope] if path_scope else [],
            "covers_public": False,
        },
        "bash": {"seen": tool_kind == "bash", "command_hash": None, "safe_unknown": False},
        "out_of_band": {"attribution": "unknown", "oob": False},
        "checkpoint": {
            "checkpoint_id": None,
            "coverage": "skipped",
            "emitted": False,
            "reason": "tool_event",
            "trigger_id": None,
        },
        "timepoint": {"name": "none", "record_timepoint_called": False},
        "cost": {
            "cas_unique_bytes": 0,
            "checkpoint_bytes": 0,
            "journal_bytes": 0,
            "latency_ms": 0,
        },
        "features": {},
    }


def build_fixture_records() -> list[dict[str, Any]]:
    """Build the deterministic W4 discriminating fixture trace records (ordered).

    For every window in :data:`WINDOW_LAYOUT` we emit ``STEPS_PER_WINDOW`` steps:
    three write-steps (exactly one successful when ``success_phase`` is set,
    else all denied) followed by one ``bash`` step carrying the close marker.
    """
    records: list[dict[str, Any]] = []
    seq = 0
    for session_id, window_index, success_phase in WINDOW_LAYOUT:
        window_id = "w%d" % window_index
        window_start = seq
        for step_phase in (1, 2, 3):
            seq += 1
            is_success = success_phase == step_phase
            records.append(
                _mk_record(
                    seq=seq, session_id=session_id, window_index=window_index,
                    window_id=window_id, tool_kind="write",
                    reversible=True if is_success else False,
                    bytes_logical=32 if is_success else 0,
                    path_scope=(
                        "fixture/%s_w%d_p%d.txt"
                        % (session_id, window_index, step_phase)
                        if is_success
                        else "sandbox/denied.txt"
                    ),
                    close_reason=None, prev_seq=window_start, cur_seq=seq,
                )
            )
        # Step 4: bash step carries the window close marker (session.idle).
        seq += 1
        records.append(
            _mk_record(
                seq=seq, session_id=session_id, window_index=window_index,
                window_id=window_id, tool_kind="bash", reversible=None,
                bytes_logical=0, path_scope=None,
                close_reason="session.idle", prev_seq=window_start, cur_seq=seq,
            )
        )
    return records


def write_fixture(path: str) -> int:
    """Write the fixture JSONL to ``path``; return the number of rows written."""
    records = build_fixture_records()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return len(records)


if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else "fixture_trace.jsonl"
    n = write_fixture(target)
    print("wrote %d fixture rows to %s" % (n, target))
