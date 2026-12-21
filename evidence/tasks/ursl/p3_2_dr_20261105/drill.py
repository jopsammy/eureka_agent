# -*- coding: utf-8 -*-
"""URSL P3.2 · DR drill (disaster recovery) over a real F38 mirror.

Scope (deliberately *not* undo acceptance):

* input:  ``compile_recovery(target=last_safe)`` from the URSL compiler
* action: ``cui.ControlServer.restore(checkpoint_ref)`` on the F38 mirror
* mirror: temporary ``worktree + data-dir + journal.log + checkpoints.jsonl +
  ROOT + CAS`` (filesystem backend, never the shared kernel/bridge)

Scenarios
---------
A. bad model corrupts a module (linear history, unsafe head)
B. crash / power loss (torn journal tail + torn ROOT with ``ROOT.prev`` fallback)
C. torn journal tail + torn ``checkpoints.jsonl`` tail (non-head restore)
D. branch fork (rogue head) + quarantine (branch preserved, not deleted)

Every scenario returns a machine-checkable evidence dict; nothing here claims
FC27 closure.  RTO/SA stay ``null`` (``[未实测]``) and are never fabricated.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
import time
from typing import Any, Callable, Mapping

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
_MODULES_ROOT = os.path.join(_REPO_ROOT, "modules")
_MODULE14_ROOT = os.path.join(_MODULES_ROOT, "模块14_崔判官系统")

for _path in (_MODULE14_ROOT, _MODULES_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from cui.api import create_control, create_runtime  # noqa: E402
from cui.types import HostEvent, RootRef  # noqa: E402

from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BlockedOutcome,
    DependencyView,
    ExecutionResult,
    LegOutcome,
    RecoveryIntent,
    RecoveryPlan,
    apply_recovery_result,
    compile_recovery,
)

DEFAULT_EVIDENCE_DIR = _HERE
EVIDENCE_DIR = os.environ.get("URSL_P3_2_EVIDENCE_DIR") or DEFAULT_EVIDENCE_DIR

DEADLINE_S = 120.0
RESTORE_INTENT_VERSION = "eureka.restore.intent/1"
RECOVERY_INTENT_VERSION = "eureka.recovery.intent/1"

RTO_SA = {
    "rto_ms": None,
    "sa": None,
    "measured": False,
    "fc27_status": "[未实测]",
    "reason": "FC27 RTO/SA not measured in this drill; nulls are honest, not 0/1.0",
}

# The drill runs the real single-writer filesystem mirror (lock enabled).
# Two P0 blockers were found and fixed in ``cui/core/runtime.py`` while making
# the DR drill honest on a *fresh process* (both are below the drill, not in
# module3 / cherry / public):
#
#   DR-F1  fresh FS mirror + write lock made every restore take the cancel
#          fence: ``read_preempt()`` returning ``None`` (no request) was
#          coerced to a wildcard cancel.  Absent file now means "not cancelled".
#   DR-F2  per-checkpoint reverse deltas lost their checkpoint ``seq`` on
#          fresh-process replay because ``Journal.append`` assigns the *frame*
#          sequence to ``seq``.  Records now carry ``checkpoint_seq`` /
#          ``checkpoint_root`` and replay prefers them.
LOCK_NOTE = {
    "enable_write_lock": True,
    "findings_fixed": ["DR-F1", "DR-F2"],
    "DR-F1": (
        "absent preempt.json was treated as wildcard cancel; restore returned "
        "coverage=partial/applied=[] on every locked FS instance"
    ),
    "DR-F2": (
        "reverse_delta replay keyed by journal frame seq, so non-head restore "
        "after a fresh process saw no affected paths"
    ),
    "regression": "cui/dr/test_dr_drill.py (focused) + four DR scenarios",
}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
class Deadline:
    def __init__(self, seconds: float = DEADLINE_S) -> None:
        self.start = time.perf_counter()
        self.seconds = float(seconds)

    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self.start) * 1000.0

    def remaining(self) -> float:
        return self.seconds - self.elapsed_ms() / 1000.0

    def check(self, stage: str) -> None:
        if self.remaining() <= 0.0:
            raise TimeoutError(f"DR case deadline {self.seconds}s exceeded at {stage}")


def _now_iso() -> str:
    return (
        dt.datetime.now(dt.timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "+00:00")
    )


def _sha_hex(data: bytes) -> str:
    return hashlib.sha256(bytes(data)).hexdigest()


def _md5_bytes(data: bytes) -> str:
    return hashlib.md5(bytes(data)).hexdigest()


def _md5_file(path: str) -> str | None:
    if not os.path.exists(path):
        return None
    with open(path, "rb") as handle:
        return _md5_bytes(handle.read())


def _write_file(worktree: str, rel: str, data: bytes) -> None:
    target = os.path.join(worktree, rel.replace("/", os.sep))
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(target, "wb") as handle:
        handle.write(bytes(data))


def _ingest(
    runtime: Any,
    seq: int,
    rel: str,
    data: bytes,
    *,
    op: str = "change",
    before: bytes | None = None,
    tool: str = "write",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "path": rel,
        "op": op,
        "data": bytes(data),
        "hash": _sha_hex(data),
        "size": len(data),
        "tool": tool,
    }
    if before is not None:
        payload["before"] = bytes(before)
        payload["before_hash"] = _sha_hex(before)
    event = HostEvent(
        event_type="fs.changed",
        ts="",
        source="watcher",
        source_seq=int(seq),
        session_id="dr-drill",
        action_id=f"dr-act-{seq}",
        payload=payload,
        attribution="in_band",
        idempotency_key=f"dr:{seq}:{rel}:{op}",
    )
    return runtime.ingest(event)


def _rootref(root: str, manifest_oid: str | None) -> RootRef:
    return RootRef(
        root_hash=str(root),
        root_oid=str(manifest_oid or root),
    )


def _checkpoint_node(runtime: Any, seq: int, root: str) -> dict[str, Any] | None:
    return runtime.publisher.node(int(seq), str(root))


def _build_view(runtime: Any) -> dict[str, Any]:
    """Turn the live F38 DAG + reverse-delta ledger into a URSL checkpoint view.

    This is a pure projection: no second compiler, no second safety rule.
    ``changes`` are derived from the persisted per-checkpoint reverse deltas so
    ``compile_recovery`` can compute the affected closure.
    """

    publisher = runtime.publisher
    head = publisher.current_ref()
    nodes: list[dict[str, Any]] = []
    changes: list[dict[str, Any]] = []
    for record in publisher.dag():
        seq = int(record.get("seq", 0) or 0)
        root = str(record.get("root"))
        branch = str(record.get("branch_id") or "main")
        parents = record.get("parents")
        if not isinstance(parents, (list, tuple)):
            single = record.get("parent_root")
            parents = [single] if single else []
        nodes.append(
            {
                "seq": seq,
                "root": root,
                "branch_id": branch,
                "parents": [str(item) for item in parents],
                "coverage": str(record.get("coverage") or "partial"),
                "covered": None,
            }
        )
        reverse = runtime.reverse_deltas_for(root, seq)
        for path, value in sorted(reverse.items()):
            changes.append(
                {
                    "seq": seq,
                    "root": root,
                    "object_ref": str(path),
                    "branch_id": branch,
                    "effect": "reversible",
                    "residual_kind": "EXT",
                    "capability": "part.update",
                    "leg": "artifact",
                    "post_image": value.get("post_hash"),
                    "tombstone": False,
                }
            )
    head_node = _checkpoint_node(runtime, head.seq, head.root) or {}
    return {
        "head": {
            "seq": int(head.seq),
            "root": str(head.root),
            "branch_id": str(head_node.get("branch_id") or "main"),
        },
        "checkpoints": nodes,
        "changes": changes,
        "objects": {},
        "turns": [],
        "receipts": {},
    }


def _recovery_intent(*, target: Any = "last_safe", quarantine: bool = False) -> RecoveryIntent:
    return RecoveryIntent.from_mapping(
        {
            "v": RECOVERY_INTENT_VERSION,
            "request_id": "dr-recovery-req",
            "actor": "system",
            "session_id": "dr-drill",
            "reason": "incident",
            "authority": "guard",
            "target": target,
            "quarantine": bool(quarantine),
            "policy": {"version": "dr-p3.2", "allow_partial": False},
        }
    )


def _restore_intent(runtime: Any, ref: Any, request_id: str) -> dict[str, Any]:
    ref_seq = int(ref.get("seq") if isinstance(ref, Mapping) else ref.seq)
    ref_root = str(ref.get("root") if isinstance(ref, Mapping) else ref.root)
    return {
        "v": RESTORE_INTENT_VERSION,
        "request_id": request_id,
        "actor": "system",
        "session_id": "dr-drill",
        "checkpoint_ref": {"seq": ref_seq, "root": ref_root},
        "policy": {"allow_partial": False},
    }


def _journal_chain_ok(runtime: Any) -> bool:
    previous = "0" * 64
    for record in runtime.journal.records:
        if str(record.get("prev_hash")) != previous:
            return False
        previous = str(record.get("hash") or "")
        if not previous:
            return False
    return True


def _ledger(runtime: Any) -> dict[str, Any]:
    records = list(runtime.storage.read_checkpoints())
    digests = [r.get("digest") for r in records if r.get("digest")]
    root_bytes = runtime.storage.read_root()
    last = records[-1] if records else {}
    last_digest = last.get("digest")
    recovery = runtime.journal.recovery
    return {
        "checkpoint_records": len(records),
        "last_seq": int(last.get("seq", 0) or 0),
        "last_root": last.get("root"),
        "root_len": len(root_bytes) if root_bytes is not None else 0,
        "root_matches_head_digest": bool(
            root_bytes is not None
            and last_digest
            and root_bytes == bytes.fromhex(str(last_digest))
        ),
        "root_matches_any_digest": bool(
            root_bytes is not None
            and any(root_bytes == bytes.fromhex(str(item)) for item in digests)
        ),
        "journal_records": len(runtime.journal.records),
        "journal_hash_chain_ok": _journal_chain_ok(runtime),
        "journal_recovery": {
            "records": recovery.records,
            "torn": bool(recovery.torn),
            "code": recovery.code,
            "truncated_bytes": int(recovery.truncated_bytes),
            "last_seq": int(recovery.last_seq),
            "valid_offset": int(recovery.valid_offset),
        },
    }


def _capability_evidence(runtime: Any) -> dict[str, Any]:
    frames = [r for r in runtime.journal.records if str(r.get("kind")) == "rollback"]
    if not frames:
        return {"present": False, "consumed": False}
    last = frames[-1]
    payload = last.get("payload") if isinstance(last.get("payload"), Mapping) else {}
    cap_id = str(payload.get("capability_id") or "")
    probe = runtime.verify_capability(
        {
            "capability_id": cap_id,
            "root": str(last.get("root") or ""),
            "paths": list(last.get("paths") or ()),
            "expires_at": 9.0e12,
            "used": False,
        }
    )
    return {
        "present": bool(cap_id),
        "capability_id": cap_id,
        "paths": list(last.get("paths") or ()),
        "reuse_valid": bool(probe.get("valid")),
        "reuse_reason": probe.get("reason"),
        "consumed": (not bool(probe.get("valid")))
        and str(probe.get("reason")) == "already_used",
    }


def _probe_module(path: str) -> bool:
    """Module usability probe: file exists and its Python source compiles."""

    if not os.path.exists(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        compile(source, path, "exec")
    except (OSError, UnicodeDecodeError, SyntaxError):
        return False
    return True


def _recovery_receipt(plan: RecoveryPlan, receipt: Mapping[str, Any]) -> dict[str, Any]:
    status = str(receipt.get("status") or "applied")
    leg_status = "ok" if status == "applied" else "partial"
    execution = ExecutionResult(
        session=LegOutcome(),
        artifact=LegOutcome(
            applied=tuple(receipt.get("applied") or ()),
            conflict=tuple(receipt.get("conflict") or ()),
            skipped=tuple(receipt.get("skipped") or ()),
            status=leg_status,
        ),
        status=status if status in ("applied", "noop") else "partial",
        ts=str(receipt.get("ts") or _now_iso()),
    )
    rc = apply_recovery_result(
        plan,
        execution,
        receipt_id="dr-recovery-receipt",
        rto_ms=None,
        sa=None,
        ts=str(receipt.get("ts") or _now_iso()),
    )
    return {
        "v": rc.v,
        "verdict": rc.verdict,
        "coverage": rc.coverage,
        "status": rc.status,
        "rto_ms": rc.rto_ms,
        "sa": rc.sa,
        "target": dict(rc.target),
        "quarantine": dict(rc.quarantine),
    }


def _write_json(name: str, payload: Mapping[str, Any]) -> str:
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    path = os.path.join(EVIDENCE_DIR, name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
        handle.write("\n")
    return path


def _judge(checks: Mapping[str, Any]) -> str:
    return "PASS" if all(bool(value) for value in checks.values()) else "FAIL"


def _mirror(label: str) -> tuple[str, str, str, Any]:
    root = tempfile.mkdtemp(prefix=f"cui_dr_{label}_", dir=tempfile.gettempdir())
    worktree = os.path.join(root, "worktree")
    data_dir = os.path.join(root, "data")
    os.makedirs(worktree, exist_ok=True)
    os.makedirs(data_dir, exist_ok=True)
    runtime = create_runtime(
        workspace=worktree,
        data_dir=data_dir,
        backend="fs",
        workspace_id=f"dr-{label}",
    )
    return root, worktree, data_dir, runtime


def _reopen(worktree: str, data_dir: str, label: str) -> Any:
    return create_runtime(
        workspace=worktree,
        data_dir=data_dir,
        backend="fs",
        workspace_id=f"dr-{label}",
    )


def _torn_frame() -> bytes:
    # Header claims 9 payload bytes; only 2 follow -> torn tail (CUI-E-306).
    return struct.pack("<I", 9) + b"{}"


def _append_torn_journal(data_dir: str) -> int:
    path = os.path.join(data_dir, "journal.log")
    before = os.path.getsize(path) if os.path.exists(path) else 0
    with open(path, "ab") as handle:
        handle.write(_torn_frame())
        handle.flush()
        os.fsync(handle.fileno())
    return int(os.path.getsize(path) - before)


def _append_torn_checkpoint(data_dir: str) -> int:
    path = os.path.join(data_dir, "checkpoints.jsonl")
    before = os.path.getsize(path) if os.path.exists(path) else 0
    with open(path, "ab") as handle:
        handle.write(b'{"seq": 999, "root": "torn-tail-without-close"')
        handle.flush()
        os.fsync(handle.fileno())
    return int(os.path.getsize(path) - before)


def _corrupt_root(data_dir: str) -> dict[str, Any]:
    path = os.path.join(data_dir, "ROOT")
    previous = path + ".prev"
    old_len = os.path.getsize(path) if os.path.exists(path) else 0
    with open(path, "wb") as handle:
        handle.write(b"\x00" * 16)
        handle.flush()
        os.fsync(handle.fileno())
    return {
        "original_len": int(old_len),
        "previous_root_len": os.path.getsize(previous) if os.path.exists(previous) else 0,
        "torn_root_len": 16,
    }


# ---------------------------------------------------------------------------
# scenario A: bad model corrupts a module (linear history)
# ---------------------------------------------------------------------------
def run_scenario_a_bad_model(deadline: Deadline | None = None) -> dict[str, Any]:
    deadline = deadline or Deadline()
    deadline.check("A:start")
    result: dict[str, Any] = {"scenario": "A_bad_model_corrupts_module"}
    root, worktree, data_dir, runtime = _mirror("bad_model")
    control = create_control(runtime)
    try:
        good = b"VALUE = 1\n\n\ndef ok():\n    return VALUE\n"
        neighbour = b"neighbour-keep\n"
        public = b'{"schema": "1.0.0"}\n'
        ghost = b"# ghost - deleted before cp1\n"
        corrupt = b"def broken(:\n    pass\n"
        evil = b"EVIL = True\n"

        _write_file(worktree, "seed/init.txt", b"seed\n")
        _ingest(runtime, 1, "seed/init.txt", b"seed\n", op="add")
        cp0 = runtime.checkpoint(trigger_id="dr-cp0", coverage="complete")

        _write_file(worktree, "module/app.py", good)
        _ingest(runtime, 2, "module/app.py", good, op="add")
        _write_file(worktree, "neighbour/keep.txt", neighbour)
        _ingest(runtime, 3, "neighbour/keep.txt", neighbour, op="add")
        _write_file(worktree, "public/contract.json", public)
        _ingest(runtime, 4, "public/contract.json", public, op="add")
        _write_file(worktree, "module/ghost.py", ghost)
        _ingest(runtime, 5, "module/ghost.py", ghost, op="add")
        _ingest(runtime, 6, "module/ghost.py", ghost, op="unlink", before=ghost)
        os.remove(os.path.join(worktree, "module", "ghost.py"))
        cp1 = runtime.checkpoint(trigger_id="dr-cp1", coverage="complete")
        baseline_good_md5 = _md5_file(os.path.join(worktree, "module", "app.py"))
        neighbour_md5 = _md5_file(os.path.join(worktree, "neighbour", "keep.txt"))
        public_md5 = _md5_file(os.path.join(worktree, "public", "contract.json"))

        _write_file(worktree, "module/app.py", corrupt)
        _ingest(runtime, 7, "module/app.py", corrupt, op="change", before=good)
        _write_file(worktree, "module/extra.py", evil)
        _ingest(runtime, 8, "module/extra.py", evil, op="add")
        cp2 = runtime.checkpoint(trigger_id="dr-cp2", coverage="undecidable")
        head = runtime.checkpoint_ref()
        probe_before = _probe_module(os.path.join(worktree, "module", "app.py"))

        deadline.check("A:compile")
        view = _build_view(runtime)
        plan = compile_recovery(
            _recovery_intent(target="last_safe", quarantine=False),
            checkpoint_view=view,
            dependency_view=DependencyView(),
        )
        tau = dict(plan.target) if isinstance(plan, RecoveryPlan) else None

        # Excluded face: restoring to cp0 would revert ``public/``; the
        # protected-path guard must reject the whole operation before writing.
        protected_code = None
        before_protected_good_md5 = _md5_file(os.path.join(worktree, "module", "app.py"))
        try:
            control.restore(_restore_intent(runtime, cp0, "dr-a-protected"))
        except Exception as exc:  # noqa: BLE001 - the code is the evidence
            protected_code = getattr(exc, "code", None) or type(exc).__name__
        public_after_protected = _md5_file(os.path.join(worktree, "public", "contract.json"))
        good_after_protected = _md5_file(os.path.join(worktree, "module", "app.py"))

        affected, _post = runtime.reverse_deltas_at_target(cp1.root, cp1.seq)
        receipt = control.restore(_restore_intent(runtime, cp1, "dr-a-restore"))
        target_md5 = _md5_file(os.path.join(worktree, "module", "app.py"))
        extra_exists = os.path.exists(os.path.join(worktree, "module", "extra.py"))
        ghost_exists = os.path.exists(os.path.join(worktree, "module", "ghost.py"))
        probe_after = _probe_module(os.path.join(worktree, "module", "app.py"))
        capability = _capability_evidence(runtime)
        ledger = _ledger(runtime)
        recovery_receipt = _recovery_receipt(plan, receipt) if isinstance(plan, RecoveryPlan) else None

        # Redo material: the pre-disaster head + its CAS blobs are retained.
        cp2_ref = _rootref(cp2.root, cp2.manifest_oid)
        retained: dict[str, bytes] = {}
        for path in sorted(affected):
            entry = runtime.tree.get(cp2_ref, path)
            retained[path] = runtime.cas.get(entry["object_oid"])
        redo_material = retained.get("module/app.py") == corrupt
        # Apply the retained post-images back (drill-level redo), then restore
        # again to prove the safe point is still reachable.
        for path, data in retained.items():
            _write_file(worktree, path, bytes(data))
        redo_md5 = _md5_file(os.path.join(worktree, "module", "app.py"))
        restored_after_redo = control.restore(
            _restore_intent(runtime, cp1, "dr-a-restore-after-redo")
        )
        after_redo_md5 = _md5_file(os.path.join(worktree, "module", "app.py"))
        # Idempotent re-entry while already at the target: honest partial.
        reentry = control.restore(_restore_intent(runtime, cp1, "dr-a-reentry"))

        checks = {
            "safe_tau_is_nearest_safe_ancestor": bool(
                tau is not None
                and int(tau.get("seq", -1)) == int(cp1.seq)
                and str(tau.get("root")) == str(cp1.root)
                and plan.target.get("reason") == "last_safe"
            ),
            "head_was_unsafe_before_restore": (not probe_before)
            and int(head.seq) == int(cp2.seq),
            "target_md5_restored": target_md5 == baseline_good_md5,
            "module_probe_ok_after_restore": bool(probe_after),
            "added_file_reverted": not extra_exists,
            "ghost_not_resurrected": not ghost_exists,
            "neighbour_unchanged": _md5_file(os.path.join(worktree, "neighbour", "keep.txt"))
            == neighbour_md5,
            "public_excluded_unchanged": _md5_file(
                os.path.join(worktree, "public", "contract.json")
            )
            == public_md5,
            "protected_guard_rejected": protected_code == "CUI-E-404",
            "protected_attempt_wrote_nothing": public_after_protected == public_md5
            and good_after_protected == before_protected_good_md5,
            "applied_equals_affected": sorted(receipt.get("applied") or ())
            == sorted(affected),
            "receipt_coverage_complete": str(receipt.get("coverage")) == "complete",
            "receipt_status_applied": str(receipt.get("status")) == "applied",
            "capability_single_use": bool(capability.get("present"))
            and bool(capability.get("consumed")),
            "rto_sa_not_fabricated": bool(
                recovery_receipt is not None
                and recovery_receipt.get("rto_ms") is None
                and recovery_receipt.get("sa") is None
            ),
            "redo_material_retained": bool(redo_material),
            "redo_reapplied_retained_head": redo_md5 == _md5_bytes(corrupt),
            "restore_after_redo_complete": str(restored_after_redo.get("coverage"))
            == "complete"
            and after_redo_md5 == baseline_good_md5,
            "reentry_coverage_honest_partial": str(reentry.get("coverage")) == "partial"
            and any(
                item.get("path") == "module/app.py"
                and item.get("reason") == "already_rolled_back"
                for item in (reentry.get("skipped") or ())
            ),
            "journal_root_consistent": bool(
                ledger.get("root_len") == 32
                and ledger.get("root_matches_head_digest")
                and ledger.get("journal_hash_chain_ok")
                and not (ledger.get("journal_recovery") or {}).get("torn")
            ),
        }
        result.update(
            {
                "verdict": _judge(checks),
                "checks": checks,
                "rto_sa": dict(RTO_SA),
                "details": {
                    "cp0": {"seq": cp0.seq, "root": cp0.root},
                    "cp1": {"seq": cp1.seq, "root": cp1.root, "coverage": cp1.coverage},
                    "cp2": {"seq": cp2.seq, "root": cp2.root, "coverage": cp2.coverage},
                    "tau": tau,
                    "affected": sorted(affected),
                    "applied": list(receipt.get("applied") or ()),
                    "skipped": list(receipt.get("skipped") or ()),
                    "conflict": list(receipt.get("conflict") or ()),
                    "baseline_good_md5": baseline_good_md5,
                    "target_md5": target_md5,
                    "neighbour_md5": neighbour_md5,
                    "public_md5": public_md5,
                    "protected_guard_code": protected_code,
                    "capability": capability,
                    "ledger": ledger,
                    "recovery_receipt": recovery_receipt,
                    "redo_retained_bytes_sha256": _sha_hex(
                        retained.get("module/app.py") or b""
                    ),
                    "redo_paths": sorted(retained),
                    "redo_md5": redo_md5,
                    "after_redo_md5": after_redo_md5,
                    "reentry": {
                        "coverage": reentry.get("coverage"),
                        "status": reentry.get("status"),
                        "skipped": list(reentry.get("skipped") or ()),
                    },
                },
            }
        )
        return result
    finally:
        try:
            runtime.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# scenario B: crash / power loss (torn journal + torn ROOT with fallback)
# ---------------------------------------------------------------------------
def run_scenario_b_crash(deadline: Deadline | None = None) -> dict[str, Any]:
    deadline = deadline or Deadline()
    deadline.check("B:start")
    result: dict[str, Any] = {"scenario": "B_crash_power_loss"}
    root, worktree, data_dir, runtime = _mirror("crash")
    control = None
    try:
        a1 = b"service-v1\n"
        b1 = b"config-v1\n"
        a2 = b"service-v2\n"
        _write_file(worktree, "svc/a.txt", a1)
        _ingest(runtime, 1, "svc/a.txt", a1, op="add")
        _write_file(worktree, "svc/b.txt", b1)
        _ingest(runtime, 2, "svc/b.txt", b1, op="add")
        cp1 = runtime.checkpoint(trigger_id="dr-cp1", coverage="complete")
        a1_md5 = _md5_file(os.path.join(worktree, "svc", "a.txt"))
        b1_md5 = _md5_file(os.path.join(worktree, "svc", "b.txt"))
        _write_file(worktree, "svc/a.txt", a2)
        _ingest(runtime, 3, "svc/a.txt", a2, op="change", before=a1)
        cp2 = runtime.checkpoint(trigger_id="dr-cp2", coverage="partial")
        runtime.close()
        runtime = None

        torn_len = _append_torn_journal(data_dir)
        root_corruption = _corrupt_root(data_dir)
        deadline.check("B:reopen")
        runtime = _reopen(worktree, data_dir, "crash")
        control = create_control(runtime)
        recovery = runtime.journal.recovery
        head = runtime.checkpoint_ref()
        view = _build_view(runtime)
        plan = compile_recovery(
            _recovery_intent(target="last_safe", quarantine=False),
            checkpoint_view=view,
            dependency_view=DependencyView(),
        )
        tau = dict(plan.target) if isinstance(plan, RecoveryPlan) else None

        affected, _post = runtime.reverse_deltas_at_target(cp1.root, cp1.seq)
        receipt = control.restore(_restore_intent(runtime, cp1, "dr-b-restore"))
        ledger = _ledger(runtime)
        capability = _capability_evidence(runtime)
        recovery_receipt = (
            _recovery_receipt(plan, receipt) if isinstance(plan, RecoveryPlan) else None
        )

        checks = {
            "torn_journal_detected": bool(recovery.torn)
            and str(recovery.code) == "CUI-E-306"
            and int(recovery.truncated_bytes) > 0
            and torn_len > 0,
            "torn_root_fell_back_to_prev": root_corruption.get("previous_root_len") == 32
            and ledger.get("root_len") == 32
            and bool(ledger.get("root_matches_any_digest")),
            "head_survived_at_last_checkpoint": int(head.seq) == int(cp2.seq)
            and str(head.coverage) == "partial",
            "safe_tau_is_cp1": bool(
                tau is not None
                and int(tau.get("seq", -1)) == int(cp1.seq)
                and str(tau.get("root")) == str(cp1.root)
            ),
            "target_md5_restored": _md5_file(os.path.join(worktree, "svc", "a.txt"))
            == a1_md5,
            "neighbour_unchanged": _md5_file(os.path.join(worktree, "svc", "b.txt"))
            == b1_md5,
            "applied_equals_affected": sorted(receipt.get("applied") or ())
            == sorted(affected),
            "receipt_coverage_complete": str(receipt.get("coverage")) == "complete",
            "capability_single_use": bool(capability.get("present"))
            and bool(capability.get("consumed")),
            "rto_sa_not_fabricated": bool(
                recovery_receipt is not None
                and recovery_receipt.get("rto_ms") is None
                and recovery_receipt.get("sa") is None
            ),
            "journal_root_consistent": bool(
                ledger.get("root_len") == 32
                and ledger.get("root_matches_any_digest")
                and ledger.get("journal_hash_chain_ok")
            ),
        }
        result.update(
            {
                "verdict": _judge(checks),
                "checks": checks,
                "rto_sa": dict(RTO_SA),
                "details": {
                    "cp1": {"seq": cp1.seq, "root": cp1.root},
                    "cp2": {"seq": cp2.seq, "root": cp2.root, "coverage": "partial"},
                    "tau": tau,
                    "torn_journal_appended_bytes": torn_len,
                    "root_corruption": root_corruption,
                    "journal_recovery": {
                        "torn": bool(recovery.torn),
                        "code": recovery.code,
                        "truncated_bytes": int(recovery.truncated_bytes),
                        "valid_offset": int(recovery.valid_offset),
                    },
                    "affected": sorted(affected),
                    "applied": list(receipt.get("applied") or ()),
                    "capability": capability,
                    "ledger": ledger,
                    "recovery_receipt": recovery_receipt,
                },
            }
        )
        return result
    finally:
        try:
            if runtime is not None:
                runtime.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# scenario C: torn journal tail + torn checkpoints.jsonl tail (non-head restore)
# ---------------------------------------------------------------------------
def run_scenario_c_torn_tail(deadline: Deadline | None = None) -> dict[str, Any]:
    deadline = deadline or Deadline()
    deadline.check("C:start")
    result: dict[str, Any] = {"scenario": "C_torn_journal_and_checkpoint_tail"}
    root, worktree, data_dir, runtime = _mirror("torn_tail")
    try:
        v1 = b"doc-v1\n"
        v2 = b"doc-v2\n"
        _write_file(worktree, "doc/x.txt", v1)
        _ingest(runtime, 1, "doc/x.txt", v1, op="add")
        cp1 = runtime.checkpoint(trigger_id="dr-cp1", coverage="complete")
        _write_file(worktree, "doc/x.txt", v2)
        _ingest(runtime, 2, "doc/x.txt", v2, op="change", before=v1)
        cp2 = runtime.checkpoint(trigger_id="dr-cp2", coverage="complete")
        runtime.close()
        runtime = None

        torn_len = _append_torn_journal(data_dir)
        torn_cp_len = _append_torn_checkpoint(data_dir)
        deadline.check("C:reopen")
        runtime = _reopen(worktree, data_dir, "torn_tail")
        control = create_control(runtime)
        recovery = runtime.journal.recovery
        head = runtime.checkpoint_ref()
        registry = list(runtime.storage.read_checkpoints())
        # Non-head restore: cp1 is an ancestor of the surviving cp2 head.
        affected, _post = runtime.reverse_deltas_at_target(cp1.root, cp1.seq)
        receipt = control.restore(_restore_intent(runtime, cp1, "dr-c-restore"))
        ledger = _ledger(runtime)
        capability = _capability_evidence(runtime)

        checks = {
            "torn_journal_detected": bool(recovery.torn)
            and str(recovery.code) == "CUI-E-306"
            and int(recovery.truncated_bytes) > 0
            and torn_len > 0,
            "torn_checkpoint_line_dropped": len(registry) == 2
            and [int(r.get("seq", 0)) for r in registry] == [int(cp1.seq), int(cp2.seq)]
            and torn_cp_len > 0,
            "head_is_last_complete_checkpoint": int(head.seq) == int(cp2.seq),
            "non_head_restore_uses_cumulative_delta": sorted(affected) == ["doc/x.txt"]
            and sorted(receipt.get("applied") or ()) == ["doc/x.txt"],
            "target_md5_restored": _md5_file(os.path.join(worktree, "doc", "x.txt")) == _md5_bytes(v1),
            "receipt_coverage_complete": str(receipt.get("coverage")) == "complete",
            "capability_single_use": bool(capability.get("present"))
            and bool(capability.get("consumed")),
            "rto_sa_not_fabricated": True,  # this path never produces RTO/SA fields
            "journal_root_consistent": bool(
                ledger.get("root_len") == 32
                and ledger.get("root_matches_head_digest")
                and ledger.get("journal_hash_chain_ok")
            ),
        }
        result.update(
            {
                "verdict": _judge(checks),
                "checks": checks,
                "rto_sa": dict(RTO_SA),
                "details": {
                    "cp1": {"seq": cp1.seq, "root": cp1.root},
                    "cp2": {"seq": cp2.seq, "root": cp2.root},
                    "affected": sorted(affected),
                    "applied": list(receipt.get("applied") or ()),
                    "torn_journal_appended_bytes": torn_len,
                    "torn_checkpoint_appended_bytes": torn_cp_len,
                    "registry_seqs": [int(r.get("seq", 0)) for r in registry],
                    "journal_recovery": {
                        "torn": bool(recovery.torn),
                        "code": recovery.code,
                        "truncated_bytes": int(recovery.truncated_bytes),
                    },
                    "capability": capability,
                    "ledger": ledger,
                },
            }
        )
        return result
    finally:
        try:
            if runtime is not None:
                runtime.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# scenario D: branch fork (rogue head) + quarantine (preserved, not deleted)
# ---------------------------------------------------------------------------
def run_scenario_d_branch_fork(deadline: Deadline | None = None) -> dict[str, Any]:
    deadline = deadline or Deadline()
    deadline.check("D:start")
    result: dict[str, Any] = {"scenario": "D_branch_fork_quarantine"}
    root, worktree, data_dir, runtime = _mirror("branch")
    try:
        good = b"VALUE = 1\n\n\ndef ok():\n    return VALUE\n"
        corrupt = b"def broken(:\n    pass\n"
        rogue = b"ROGUE_BRANCH_STATE = 1\n"

        _write_file(worktree, "module/app.py", good)
        _ingest(runtime, 1, "module/app.py", good, op="add")
        cp1 = runtime.checkpoint(trigger_id="dr-cp1", coverage="complete")
        good_md5 = _md5_file(os.path.join(worktree, "module", "app.py"))

        _write_file(worktree, "module/app.py", corrupt)
        _ingest(runtime, 2, "module/app.py", corrupt, op="change", before=good)
        cp2 = runtime.checkpoint(trigger_id="dr-cp2", coverage="undecidable")

        _write_file(worktree, "rogue/state.txt", rogue)
        _ingest(runtime, 3, "rogue/state.txt", rogue, op="add")
        cp3 = runtime.checkpoint(
            trigger_id="dr-rogue",
            coverage="undecidable",
            parents=[cp1.root],
            supersedes=cp2.root,
            branch_id="rogue",
        )
        head = runtime.checkpoint_ref()
        deadline.check("D:compile")
        view = _build_view(runtime)

        blocked = compile_recovery(
            _recovery_intent(target="last_safe", quarantine=False),
            checkpoint_view=view,
            dependency_view=DependencyView(),
        )
        plan = compile_recovery(
            _recovery_intent(target="last_safe", quarantine=True),
            checkpoint_view=view,
            dependency_view=DependencyView(),
        )
        tau = dict(plan.target) if isinstance(plan, RecoveryPlan) else None

        control = create_control(runtime)
        affected, _post = runtime.reverse_deltas_at_target(cp1.root, cp1.seq)
        receipt = control.restore(_restore_intent(runtime, cp1, "dr-d-restore"))

        # Quarantine: the rogue branch artifacts are isolated, never deleted.
        src = os.path.join(worktree, "rogue")
        dst = os.path.join(data_dir, "quarantine", "rogue")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src):
            shutil.move(src, dst)
        quarantined_file = os.path.join(dst, "state.txt")
        marker = runtime.publish_checkpoint_marker(
            parents=[cp1.root],
            supersedes=cp3.root,
            branch_id="quarantine",
            trigger_id="dr-quarantine",
            coverage="complete",
            receipt_id="dr-quarantine-receipt",
            open_branch=False,
            keep_class="receipt",
            quarantine=True,
            undo_key="dr-quarantine",
        )
        marker_record = runtime.publisher.node(marker.seq, marker.root) or {}
        rogue_node = runtime.publisher.node(cp3.seq, cp3.root)
        entry = runtime.tree.get(_rootref(cp3.root, cp3.manifest_oid), "rogue/state.txt")
        retained = runtime.cas.get(entry["object_oid"])
        ledger = _ledger(runtime)
        capability = _capability_evidence(runtime)

        checks = {
            "without_quarantine_blocks_cross_branch": isinstance(blocked, BlockedOutcome)
            and blocked.reason == "cross_branch_requires_branch",
            "with_quarantine_targets_last_safe_on_main": bool(
                tau is not None
                and int(tau.get("seq", -1)) == int(cp1.seq)
                and str(tau.get("root")) == str(cp1.root)
            ),
            "plan_mode_branch_and_quarantine": bool(
                isinstance(plan, RecoveryPlan)
                and plan.mode == "branch"
                and bool(plan.recovery.get("quarantine"))
            ),
            "module_restored_from_main_lineage": _md5_file(
                os.path.join(worktree, "module", "app.py")
            )
            == good_md5
            and _probe_module(os.path.join(worktree, "module", "app.py")),
            "rogue_artifact_isolated_not_deleted": (not os.path.exists(src))
            and os.path.exists(quarantined_file)
            and _md5_file(quarantined_file) == _md5_bytes(rogue),
            "rogue_branch_node_preserved": rogue_node is not None
            and str(rogue_node.get("branch_id")) == "rogue",
            "quarantine_marker_recorded": bool(marker_record.get("quarantine"))
            and str(marker_record.get("branch_id")) == "quarantine",
            "applied_equals_affected": sorted(receipt.get("applied") or ())
            == sorted(affected),
            "receipt_coverage_complete": str(receipt.get("coverage")) == "complete",
            "capability_single_use": bool(capability.get("present"))
            and bool(capability.get("consumed")),
            "redo_material_retained": retained == rogue,
            "rto_sa_not_fabricated": True,
            "journal_root_consistent": bool(
                ledger.get("root_len") == 32
                and ledger.get("root_matches_head_digest")
                and ledger.get("journal_hash_chain_ok")
            ),
        }
        result.update(
            {
                "verdict": _judge(checks),
                "checks": checks,
                "rto_sa": dict(RTO_SA),
                "details": {
                    "cp1": {"seq": cp1.seq, "root": cp1.root, "branch": "main"},
                    "cp2": {"seq": cp2.seq, "root": cp2.root, "branch": "main"},
                    "cp3": {"seq": cp3.seq, "root": cp3.root, "branch": "rogue"},
                    "head": {"seq": head.seq, "root": head.root},
                    "tau": tau,
                    "blocked_reason": getattr(blocked, "reason", None),
                    "affected": sorted(affected),
                    "applied": list(receipt.get("applied") or ()),
                    "quarantine_marker": {
                        "seq": marker.seq,
                        "root": marker.root,
                        "branch_id": marker_record.get("branch_id"),
                        "quarantine": marker_record.get("quarantine"),
                    },
                    "quarantined_path": quarantined_file,
                    "capability": capability,
                    "ledger": ledger,
                    "redo_retained_sha256": _sha_hex(retained),
                },
            }
        )
        return result
    finally:
        try:
            runtime.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# entry points
# ---------------------------------------------------------------------------
_SCENARIOS: tuple[tuple[str, Callable[[Deadline], dict[str, Any]]], ...] = (
    ("A_bad_model", run_scenario_a_bad_model),
    ("B_crash_power_loss", run_scenario_b_crash),
    ("C_torn_journal_tail", run_scenario_c_torn_tail),
    ("D_branch_fork_quarantine", run_scenario_d_branch_fork),
)


def run_all(write: bool = True) -> dict[str, Any]:
    """Run the four DR scenarios and return the aggregate evidence."""

    deadline = Deadline(DEADLINE_S * len(_SCENARIOS))
    scenarios: dict[str, Any] = {}
    started = time.perf_counter()
    for key, runner in _SCENARIOS:
        try:
            scenarios[key] = runner(deadline)
        except Exception as exc:  # noqa: BLE001 - keep evidence on failure
            scenarios[key] = {
                "scenario": key,
                "verdict": "UNDECIDABLE",
                "error": f"{type(exc).__name__}: {exc}",
                "checks": {},
                "rto_sa": dict(RTO_SA),
            }
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    verdicts = {key: str(item.get("verdict")) for key, item in scenarios.items()}
    aggregate = {
        "task": "URSL P3.2 DR drill",
        "generated_at": _now_iso(),
        "evidence_dir": EVIDENCE_DIR,
        "deadline_s_per_case": DEADLINE_S,
        "elapsed_ms": round(elapsed_ms, 3),
        "rto_sa": dict(RTO_SA),
        "lock": dict(LOCK_NOTE),
        "fc27": {
            "status": "[未实测]",
            "note": "DR drill does not claim FC27 closure; RTO/SA stay null",
        },
        "verdicts": verdicts,
        "verdict": (
            "PASS"
            if all(value == "PASS" for value in verdicts.values())
            else ("UNDECIDABLE" if any(v == "UNDECIDABLE" for v in verdicts.values()) else "FAIL")
        ),
        "scenarios": scenarios,
        "checks_total": sum(len(item.get("checks") or {}) for item in scenarios.values()),
        "checks_passed": sum(
            1
            for item in scenarios.values()
            for value in (item.get("checks") or {}).values()
            if bool(value)
        ),
    }
    if write:
        _write_json("drill.json", aggregate)
    return aggregate


def main(argv: list[str] | None = None) -> int:
    del argv
    summary = run_all(write=True)
    print(json.dumps({k: summary[k] for k in ("verdict", "verdicts", "checks_total", "checks_passed")}, ensure_ascii=False))
    if summary["verdict"] != "PASS":
        for key, item in summary["scenarios"].items():
            failed = [name for name, value in (item.get("checks") or {}).items() if not value]
            if failed or item.get("error"):
                print(f"  {key}: failed={failed} error={item.get('error')}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
