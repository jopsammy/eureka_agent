#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f42 7G-1 ledger point-repair: drop the superseded recovery_required line.

Scope (hard): only delete ONE line; no other mutation, no reorder, no marker.
Time wall: Deadline(60s) + hard watchdog(run_with_wall) -> exit 124.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.abspath(os.path.join(HERE, "..", "_harness"))
sys.path.insert(0, HARNESS)
import deadline  # noqa: E402

ROOT = r"D:\eureka_agent"
LEDGER = os.path.join(ROOT, "modules", "模块3_控制面闸门", "data", "submission_events.jsonl")
BAK_PRE = LEDGER + ".bak_20261127_pre_repair"
BAK_POST = LEDGER + ".bak_20261127_post_repair"
SUBMISSION_ID = "gn004-prokaryon-lease-heartbeat-20261127-01"
TARGET_DELETE_INDEX0 = 4278   # line 4279
EXPECT_TOTAL_AFTER = 4333


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fail(msg, code=2):
    print("REPAIR_RESULT=FAIL")
    print("FAIL_REASON=%s" % msg)
    sys.exit(code)


def main(d: "deadline.Deadline"):
    print("pid=%d" % os.getpid())
    d.check()

    # ---- read raw bytes + integrity preconditions -------------------------
    with open(LEDGER, "rb") as f:
        raw = f.read()
    if b"\r\n" in raw:
        fail("ledger contains CRLF; refuses to touch (line-ending assumption broken)")
    parts = raw.split(b"\n")
    trailing_nl = parts[-1] == b""
    if trailing_nl:
        parts = parts[:-1]
    total = len(parts)
    print("pre_total_lines=%d trailing_nl=%s size=%d" % (total, trailing_nl, len(raw)))
    if total != 4334:
        fail("pre_total_lines=%d != expected 4334" % total)
    d.check()

    # ---- verify target line (L4279) --------------------------------------
    target = json.loads(parts[TARGET_DELETE_INDEX0].decode("utf-8"))
    ok_target = (
        target.get("submission_id") == SUBMISSION_ID
        and target.get("sequence") == 6
        and target.get("event_type") == "recovery_required"
        and target.get("expected_version") == 5
    )
    print("target_line=%s" % json.dumps(target, ensure_ascii=False))
    if not ok_target:
        fail("line 4279 is not the expected recovery_required seq=6 event")
    d.check()

    # ---- verify successor line (L4303) -----------------------------------
    successor = json.loads(parts[TARGET_DELETE_INDEX0 + 24].decode("utf-8"))
    ok_succ = (
        successor.get("submission_id") == SUBMISSION_ID
        and successor.get("sequence") == 6
        and successor.get("event_type") == "execution_succeeded"
        and successor.get("expected_version") == 5
    )
    print("successor_line_4303=%s" % json.dumps(
        {k: successor.get(k) for k in ("submission_id", "sequence", "event_type", "expected_version")},
        ensure_ascii=False))
    if not ok_succ:
        fail("line 4303 is not the expected execution_succeeded seq=6 successor")
    d.check()

    # ---- 1) full backup (pre) --------------------------------------------
    if os.path.exists(BAK_PRE):
        fail("pre backup already exists, refusing to overwrite: %s" % BAK_PRE)
    with open(BAK_PRE, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    pre_sha = sha256_of(BAK_PRE)
    print("backup_pre=%s size=%d sha256=%s" % (BAK_PRE, os.path.getsize(BAK_PRE), pre_sha))
    d.check()

    # ---- 2) point repair: remove exactly one line ------------------------
    kept = parts[:TARGET_DELETE_INDEX0] + parts[TARGET_DELETE_INDEX0 + 1:]
    if len(kept) != EXPECT_TOTAL_AFTER:
        fail("post-slice line count %d != %d" % (len(kept), EXPECT_TOTAL_AFTER))
    out = b"\n".join(kept) + (b"\n" if trailing_nl else b"")
    tmp = LEDGER + ".tmp_repair_20261127"
    with open(tmp, "wb") as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, LEDGER)   # atomic on same volume (Windows: replace)
    d.check()

    with open(LEDGER, "rb") as f:
        new_raw = f.read()
    new_lines = new_raw.split(b"\n")
    if new_lines[-1] == b"":
        new_lines = new_lines[:-1]
    print("post_total_lines=%d" % len(new_lines))
    if len(new_lines) != EXPECT_TOTAL_AFTER:
        fail("post_total_lines=%d != %d" % (len(new_lines), EXPECT_TOTAL_AFTER))
    # Confirm deleted content absent and all other lines intact
    if parts[TARGET_DELETE_INDEX0] in new_raw.split(b"\n"):
        fail("target line still present after repair")
    if new_lines[:TARGET_DELETE_INDEX0] != parts[:TARGET_DELETE_INDEX0]:
        fail("lines before deletion point changed")
    if new_lines[TARGET_DELETE_INDEX0:] != parts[TARGET_DELETE_INDEX0 + 1:]:
        fail("lines after deletion point changed")
    print("other_lines_intact=True")
    d.check()

    # ---- backup repaired version ----------------------------------------
    if os.path.exists(BAK_POST):
        fail("post backup already exists: %s" % BAK_POST)
    with open(BAK_POST, "wb") as f:
        f.write(new_raw)
        f.flush()
        os.fsync(f.fileno())
    post_sha = sha256_of(BAK_POST)
    print("backup_post=%s size=%d sha256=%s" % (BAK_POST, os.path.getsize(BAK_POST), post_sha))
    d.check()

    # ---- 3) load self-check ---------------------------------------------
    module_dir = os.path.join(ROOT, "modules", "模块3_控制面闸门")
    if module_dir not in sys.path:
        sys.path.insert(0, module_dir)
    import submission_store  # noqa: E402
    store = submission_store.SubmissionStore(events_path=LEDGER)  # ctor -> _load()
    snap = store.snapshot(SUBMISSION_ID)
    print("load_ok=True")
    print("submission_status=%s version=%s" % (snap.get("status"), snap.get("version")))
    if snap.get("status") != "execution_succeeded":
        fail("final status %r != execution_succeeded" % snap.get("status"))
    d.check()

    print("REPAIR_RESULT=PASS")
    print("SUMMARY=%s" % json.dumps(d.summary(), ensure_ascii=False))


if __name__ == "__main__":
    d = deadline.Deadline(60.0, label="ledger-repair", iterations_cap=10000)
    try:
        deadline.run_with_wall(lambda: main(d), 60.0, hard_exit=True, exit_code=124,
                               label="ledger-repair-hardwall")
    except SystemExit:
        raise
    except Exception:
        print("REPAIR_RESULT=FAIL")
        traceback.print_exc()
        sys.exit(3)
    finally:
        print("wall_ms=%.1f iterations=%d" % (d.wall_ms(), d.iterations))
