# -*- coding: utf-8 -*-
"""URSL P3.2 DR drill — instrument self-check (observation actually happened).

The drill's red/green only means something if the observations ran.  This
script proves, against a live temporary mirror, that the harness really:

* wrote a journal / checkpoints.jsonl / 32-byte ROOT / CAS objects,
* observed journal frames and a per-checkpoint reverse delta,
* observed a real restore side effect,
* injected and then observed a torn journal tail.

It also checks that the four scenario evidence dicts carry non-empty
observation payloads.  Any failure => ``UNDECIDABLE`` (never product red/green).
"""

from __future__ import annotations

import json
import os
import shutil
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
_MODULES_ROOT = os.path.join(_REPO_ROOT, "modules")
_MODULE14_ROOT = os.path.join(_MODULES_ROOT, "模块14_崔判官系统")
for _path in (_HERE, _MODULE14_ROOT, _MODULES_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import drill  # noqa: E402

DEFAULT_EVIDENCE_DIR = _HERE
EVIDENCE_DIR = os.environ.get("URSL_P3_2_EVIDENCE_DIR") or DEFAULT_EVIDENCE_DIR


def _write_json(name: str, payload) -> str:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    path = os.path.join(EVIDENCE_DIR, name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
        handle.write("\n")
    return path


def _live_observations() -> dict:
    root, worktree, data_dir, runtime = drill._mirror("selfcheck")
    observed: dict[str, object] = {}
    try:
        old = b"live-v1\n"
        new = b"live-v2\n"
        drill._write_file(worktree, "live/x.txt", old)
        drill._ingest(runtime, 1, "live/x.txt", old, op="add")
        cp1 = runtime.checkpoint(trigger_id="sc-cp1", coverage="complete")
        drill._write_file(worktree, "live/x.txt", new)
        drill._ingest(runtime, 2, "live/x.txt", new, op="change", before=old)
        cp2 = runtime.checkpoint(trigger_id="sc-cp2", coverage="complete")

        journal = os.path.join(data_dir, "journal.log")
        checkpoints = os.path.join(data_dir, "checkpoints.jsonl")
        root_file = os.path.join(data_dir, "ROOT")
        objects = os.path.join(data_dir, "objects")
        object_files = 0
        for dirpath, _dirnames, filenames in os.walk(objects):
            object_files += len(filenames)
        observed["mirror_files"] = {
            "journal_exists": os.path.exists(journal),
            "journal_bytes": os.path.getsize(journal) if os.path.exists(journal) else 0,
            "checkpoints_exists": os.path.exists(checkpoints),
            "checkpoints_bytes": os.path.getsize(checkpoints)
            if os.path.exists(checkpoints)
            else 0,
            "root_exists": os.path.exists(root_file),
            "root_bytes": os.path.getsize(root_file) if os.path.exists(root_file) else 0,
            "cas_object_files": object_files,
        }
        observed["journal_records"] = len(runtime.journal.records)
        observed["journal_hash_chain_ok"] = drill._journal_chain_ok(runtime)
        observed["reverse_delta_head"] = bool(
            runtime.reverse_deltas_for(cp2.root, cp2.seq)
        )
        observed["reverse_delta_cumulative"] = bool(
            runtime.reverse_deltas_at_target(cp1.root, cp1.seq)[0]
        )
        observed["cancel_probe_clean"] = runtime.cancel_requested() is False

        control = drill.create_control(runtime)
        before_md5 = drill._md5_file(os.path.join(worktree, "live", "x.txt"))
        receipt = control.restore(
            drill._restore_intent(runtime, cp1, "selfcheck-restore")
        )
        after_md5 = drill._md5_file(os.path.join(worktree, "live", "x.txt"))
        observed["restore"] = {
            "applied": list(receipt.get("applied") or ()),
            "coverage": receipt.get("coverage"),
            "before_md5": before_md5,
            "after_md5": after_md5,
            "side_effect_observed": bool(receipt.get("applied"))
            and before_md5 != after_md5,
        }
        observed["capability"] = drill._capability_evidence(runtime)
        observed["ledger"] = drill._ledger(runtime)
    finally:
        runtime.close()

    # Torn-tail injection is observed on a reopened mirror.
    try:
        torn_bytes = drill._append_torn_journal(data_dir)
        reopened = drill._reopen(worktree, data_dir, "selfcheck")
        try:
            recovery = reopened.journal.recovery
            observed["torn_injection"] = {
                "appended_bytes": torn_bytes,
                "torn": bool(recovery.torn),
                "code": recovery.code,
                "truncated_bytes": int(recovery.truncated_bytes),
            }
        finally:
            reopened.close()
    finally:
        shutil.rmtree(root, ignore_errors=True)

    return observed


def _scenario_observations(summary: dict) -> dict:
    scenarios = summary.get("scenarios") or {}
    a = (scenarios.get("A_bad_model") or {}).get("details") or {}
    b = (scenarios.get("B_crash_power_loss") or {}).get("details") or {}
    c = (scenarios.get("C_torn_journal_tail") or {}).get("details") or {}
    d = (scenarios.get("D_branch_fork_quarantine") or {}).get("details") or {}
    d_checks = (scenarios.get("D_branch_fork_quarantine") or {}).get("checks") or {}
    return {
        "A": {
            "target_md5": a.get("target_md5"),
            "baseline_md5": a.get("baseline_good_md5"),
            "affected_nonempty": bool(a.get("affected")),
            "applied_nonempty": bool(a.get("applied")),
            "capability_present": bool((a.get("capability") or {}).get("present")),
            "journal_records": (a.get("ledger") or {}).get("journal_records"),
            "root_len": (a.get("ledger") or {}).get("root_len"),
        },
        "B": {
            "journal_torn": (b.get("journal_recovery") or {}).get("torn"),
            "truncated_bytes": (b.get("journal_recovery") or {}).get("truncated_bytes"),
            "appended_bytes": b.get("torn_journal_appended_bytes"),
            "previous_root_len": (b.get("root_corruption") or {}).get(
                "previous_root_len"
            ),
        },
        "C": {
            "appended_checkpoint_bytes": c.get("torn_checkpoint_appended_bytes"),
            "registry_seqs": c.get("registry_seqs"),
            "appended_journal_bytes": c.get("torn_journal_appended_bytes"),
        },
        "D": {
            "quarantine_marker": d.get("quarantine_marker"),
            "redo_retained_sha256": d.get("redo_retained_sha256"),
            "rogue_branch_node_preserved": d_checks.get("rogue_branch_node_preserved"),
        },
    }


def main() -> int:
    live = _live_observations()
    summary = drill.run_all(write=False)
    scen = _scenario_observations(summary)

    mirror = live.get("mirror_files") or {}
    checks = {
        "journal_file_nonempty": bool(mirror.get("journal_exists"))
        and int(mirror.get("journal_bytes") or 0) > 0,
        "checkpoints_file_nonempty": bool(mirror.get("checkpoints_exists"))
        and int(mirror.get("checkpoints_bytes") or 0) > 0,
        "root_exactly_32_bytes": int(mirror.get("root_bytes") or 0) == 32,
        "cas_objects_written": int(mirror.get("cas_object_files") or 0) > 0,
        "journal_frames_observed": int(live.get("journal_records") or 0) > 0,
        "journal_hash_chain_ok": bool(live.get("journal_hash_chain_ok")),
        "reverse_delta_head_observed": bool(live.get("reverse_delta_head")),
        "reverse_delta_cumulative_observed": bool(
            live.get("reverse_delta_cumulative")
        ),
        "cancel_probe_clean": bool(live.get("cancel_probe_clean")),
        "restore_side_effect_observed": bool(
            (live.get("restore") or {}).get("side_effect_observed")
        ),
        "capability_frame_observed": bool(
            (live.get("capability") or {}).get("present")
        ),
        "torn_tail_observed": bool((live.get("torn_injection") or {}).get("torn"))
        and int((live.get("torn_injection") or {}).get("truncated_bytes") or 0) > 0,
        "scenario_A_observed": bool(scen["A"]["target_md5"])
        and bool(scen["A"]["baseline_md5"])
        and bool(scen["A"]["affected_nonempty"])
        and bool(scen["A"]["applied_nonempty"])
        and bool(scen["A"]["capability_present"])
        and int(scen["A"]["journal_records"] or 0) > 0
        and int(scen["A"]["root_len"] or 0) == 32,
        "scenario_B_observed": bool(scen["B"]["journal_torn"])
        and int(scen["B"]["truncated_bytes"] or 0) > 0
        and int(scen["B"]["appended_bytes"] or 0) > 0
        and int(scen["B"]["previous_root_len"] or 0) == 32,
        "scenario_C_observed": int(scen["C"]["appended_checkpoint_bytes"] or 0) > 0
        and int(scen["C"]["appended_journal_bytes"] or 0) > 0
        and bool(scen["C"]["registry_seqs"]),
        "scenario_D_observed": bool(scen["D"]["quarantine_marker"])
        and bool(scen["D"]["redo_retained_sha256"])
        and bool(scen["D"]["rogue_branch_node_preserved"]),
    }
    ok = all(checks.values())
    payload = {
        "task": "URSL P3.2 DR drill self-check",
        "generated_at": drill._now_iso(),
        "observation_types": ["ledger", "injection", "static"],
        "ok": ok,
        "verdict": "OBSERVED" if ok else "UNDECIDABLE",
        "checks": checks,
        "live": live,
        "scenario_observations": scen,
        "scenario_verdicts": summary.get("verdicts"),
    }
    _write_json("self_check.json", payload)
    print(
        json.dumps(
            {
                "ok": ok,
                "verdict": payload["verdict"],
                "checks": len(checks),
                "failed": [name for name, value in checks.items() if not value],
            },
            ensure_ascii=False,
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
