# -*- coding: utf-8 -*-
"""Red-first (two-run) + instrument self-check for the race probe evidence."""

from __future__ import annotations

import json
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as handle:
        return json.load(handle)


def _assert(condition):
    if not condition:
        raise AssertionError("assertion is false")
    return True


def _raw_frames(path):
    if not os.path.exists(path):
        return []
    data = open(path, "rb").read()
    out = []
    off = 0
    while off < len(data):
        if len(data) - off < 4:
            break
        length = struct.unpack_from("<I", data, off)[0]
        if off + 4 + length + 4 > len(data):
            break
        rec = json.loads(data[off + 4 : off + 4 + length].decode("utf-8"))
        out.append({"seq": rec.get("seq"), "kind": rec.get("kind")})
        off += 4 + length + 4
    return out


def _red_green(name, red_fn, green_fn):
    red_ok = False
    detail = None
    try:
        red_fn()
    except AssertionError as exc:
        red_ok = True
        detail = str(exc) or "AssertionError"
    green_ok = True
    try:
        green_fn()
    except AssertionError as exc:
        green_ok = False
        detail = f"green failed: {exc}"
    return {
        "judgement": name,
        "red_expected_assertion_error": red_ok,
        "green_passed": green_ok,
        "detail": detail,
    }


def main() -> int:
    inp = _load("inprocess.json")
    xp = _load("xproc.json")

    barrier = inp["barrier_proof"]
    loop = inp["race_loop"]

    checks = [
        _red_green(
            "J1 no mutual exclusion between ControlServer.undo and ControlServer.restore",
            red_fn=lambda: _assert(barrier["mutual_exclusion_present"] is True),
            green_fn=lambda: (
                _assert(barrier["mutual_exclusion_present"] is False),
                _assert(barrier["threads_reaching_mutation"] == 2),
            ),
        ),
        _red_green(
            "J2 concurrent undo reports partial while restore reports complete for the same path",
            red_fn=lambda: _assert(set(loop["undo_verdict"]) == {"complete"}),
            green_fn=lambda: (
                _assert(set(loop["undo_verdict"]) == {"partial"}),
                _assert(set(loop["restore_coverage"]) == {"complete"}),
            ),
        ),
        _red_green(
            "J3 concurrent undo+restore (two processes, one data dir) corrupts the journal tail",
            red_fn=lambda: _assert(
                all(r["inspection"].get("fresh_attach") == "ok" for r in xp["runs"])
            ),
            green_fn=lambda: _assert(
                all(
                    r["inspection"].get("fresh_attach") == "failed"
                    and "CUI-E-302" in str(r["inspection"].get("fresh_attach_error"))
                    for r in xp["runs"]
                )
            ),
        ),
    ]

    raw = [_raw_frames(os.path.join(r["data_dir"], "journal.log")) for r in xp["runs"]]
    duplicate_seq = []
    for frames in raw:
        seqs = [f["seq"] for f in frames]
        duplicate_seq.append(len(seqs) != len(set(seqs)))

    self_check = {
        "inprocess_threads_reaching_mutation": barrier["threads_reaching_mutation"],
        "inprocess_runs": loop["iterations"],
        "inprocess_undo_ok": loop["undo_ok"],
        "inprocess_restore_ok": loop["restore_ok"],
        "xproc_runs": len(xp["runs"]),
        "xproc_raw_frame_counts": [len(frames) for frames in raw],
        "xproc_duplicate_seq": duplicate_seq,
        "xproc_journal_files_exist": [
            os.path.exists(os.path.join(r["data_dir"], "journal.log")) for r in xp["runs"]
        ],
        "verdict": "PASS"
        if (
            barrier["threads_reaching_mutation"] == 2
            and loop["iterations"] > 0
            and len(xp["runs"]) == 3
            and all(len(frames) >= 6 for frames in raw)
            and all(duplicate_seq)
        )
        else "FAIL",
    }

    payload = {"red_first": checks, "self_check": self_check, "raw_frames": raw}
    out = os.path.join(HERE, "red_first.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
