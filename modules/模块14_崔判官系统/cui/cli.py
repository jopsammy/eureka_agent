"""CUI command line (composition root).

Commands map one-to-one onto the deterministic human/LLM surface described in
13 §2: ``status`` / ``show`` / ``checkpoint`` / ``rollback --dry-run|--apply`` /
``verify`` / ``export-git`` / ``root-to-git``.  The CLI never kills or restarts
the shared kernel/bridge and only writes inside ``--data-dir`` (plus the
workspace on an explicit ``rollback --apply``).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from typing import Any, Mapping, Sequence

from .api import CuiRuntime, create_control, create_runtime
from .errors import CuiError

logger = logging.getLogger(__name__)

CLOSURE_PROVIDER_ENV = "EUREKA_CUI_CLOSURE_PROVIDER"
_DISABLED_VALUES = ("0", "false", "off", "no")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cui",
        description="CUI unified base: timeline, checkpoints, rollback and verification.",
    )
    parser.add_argument("--data-dir", default=None, help="CUI data directory")
    parser.add_argument("--workspace", default=os.getcwd(), help="worktree root (default: cwd)")
    parser.add_argument(
        "--backend",
        default="fs",
        choices=("fs", "sqlite", "memory"),
        help="storage backend (default: fs)",
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="show runtime status")

    show = sub.add_parser("show", help="show a checkpoint root")
    show.add_argument("root", help="checkpoint root hash (64 hex)")

    checkpoint = sub.add_parser("checkpoint", help="publish a checkpoint")
    checkpoint.add_argument("--trigger", default="manual")
    checkpoint.add_argument("--coverage", default=None)
    checkpoint.add_argument("--session-id", default=None)

    rollback = sub.add_parser("rollback", help="guarded rollback")
    mode = rollback.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", dest="apply", action="store_false", help="plan only (default)")
    mode.add_argument("--apply", dest="apply", action="store_true", help="apply the rollback")
    rollback.set_defaults(apply=False)
    rollback.add_argument("--paths", nargs="*", default=None)
    rollback.add_argument(
        "--expected",
        nargs="*",
        default=None,
        help="expected post image as path=oid or path=absent",
    )

    verify = sub.add_parser("verify", help="verify the worktree against the last checkpoint")
    verify.add_argument("paths", nargs="*", default=None)

    export_git = sub.add_parser("export-git", help="export the checkpoint to an isolated git tree")
    export_git.add_argument("--root", default=None)
    export_git.add_argument("--output", default=None)

    root_to_git = sub.add_parser("root-to-git", help="map a CUI root to a git tree")
    root_to_git.add_argument("root")

    # URSL P0: F38 executes compiled plans only; semantic compilation is P2a.
    undo = sub.add_parser("undo", help="execute a compiled UndoPlan")
    undo.add_argument("--plan", required=True, help="JSON execution request or bare plan")
    undo.add_argument(
        "--priority",
        choices=("normal", "preempt"),
        default=None,
        help="normal blocks during recovery; preempt takes over (default: plan.priority or normal)",
    )
    undo.add_argument("--receipt-id", default=None)

    recovery = sub.add_parser("recovery", help="execute a compiled RecoveryPlan")
    recovery.add_argument("--plan", required=True, help="JSON execution request or bare plan")
    recovery.add_argument("--receipt-id", default=None)

    return parser


def _emit(payload: Mapping[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str))
        return
    for key, value in payload.items():
        if isinstance(value, (dict, list, tuple)):
            rendered = json.dumps(value, ensure_ascii=False, default=str)
            print(f"{key}: {rendered}")
        else:
            print(f"{key}: {value}")


def _exit_code(exc: CuiError) -> int:
    if exc.status == 404:
        return 4
    if exc.status == 409:
        return 5
    if 400 <= exc.status < 500:
        return 2
    if exc.status >= 500:
        return 3
    return 1


def _build_runtime(args: argparse.Namespace) -> CuiRuntime:
    bundle = create_runtime(
        workspace=args.workspace,
        data_dir=args.data_dir,
        backend=args.backend,
    )
    # W1-C5 composition root: attach the D2-backed closure provider.  Default
    # on; ``EUREKA_CUI_CLOSURE_PROVIDER=0`` keeps the previous (no_policy)
    # behaviour.  A failure here only warns — the CLI must still start.
    raw = str(os.environ.get(CLOSURE_PROVIDER_ENV, "1") or "").strip().lower()
    enabled = raw not in _DISABLED_VALUES
    status: dict[str, Any] = {
        "enabled": enabled,
        "attached": False,
        "reason": "disabled" if not enabled else "",
    }
    if enabled:
        try:
            from .closure_provider import attach_d2_closure_provider

            attached = attach_d2_closure_provider(bundle.runtime)
            status["attached"] = bool(attached)
            status["reason"] = "attached" if attached else "runtime_has_no_closure_hook"
        except Exception as exc:  # noqa: BLE001 - never block the CLI
            status["reason"] = "error"
            status["error"] = f"{type(exc).__name__}: {exc}"[:400]
            logger.warning("cui: D2 closure provider not attached: %s", exc)
    try:
        bundle.closure_provider_status = status
    except Exception:  # noqa: BLE001 - observability is best-effort
        logger.debug("cui: cannot record closure_provider_status on runtime bundle")
    return bundle


def _expected_map(values: Sequence[str] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for item in values or ():
        if "=" not in item:
            raise CuiError("CUI-E-100", "expected must be path=oid", field="expected")
        path, value = item.split("=", 1)
        out[path.replace("\\", "/")] = value
    return out


def _load_plan_request(
    path: str,
    *,
    profile: str,
    receipt_id: str | None = None,
) -> dict[str, Any]:
    try:
        with open(os.path.abspath(path), "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise CuiError("CUI-E-100", f"cannot read plan: {exc}", field="plan") from exc
    if not isinstance(payload, Mapping):
        raise CuiError("CUI-E-100", "plan file must contain an object", field="plan")
    if "plan" in payload and isinstance(payload["plan"], Mapping):
        request = dict(payload)
        request.setdefault("v", "cui.undo.request/1")
        request["profile"] = profile
        if receipt_id:
            request["receipt_id"] = receipt_id
        return request
    request: dict[str, Any] = {
        "v": "cui.undo.request/1",
        "profile": profile,
        "plan": dict(payload),
        "receipt_id": receipt_id,
    }
    # A bare plan file may still carry P2a-owned keys next to the plan body;
    # lift them into the execution envelope so idempotency/priority are not lost.
    for key in (
        "request_intent_key",
        "undo_key",
        "capability_key",
        "priority",
        "cognitive",
        "undecidable",
    ):
        if payload.get(key) is not None:
            request[key] = payload[key]
    return request


def _resolve_root(bundle: CuiRuntime, root: str) -> str:
    reader = getattr(bundle.storage, "read_checkpoints", None)
    records = list(reader()) if callable(reader) else []
    for record in records:
        if root in (record.get("root"), record.get("manifest_oid")):
            return str(record.get("manifest_oid") or record.get("root"))
    raise CuiError("CUI-E-304", "checkpoint root not found", field="root")


def _dispatch(args: argparse.Namespace) -> dict[str, Any]:
    if args.command in ("export-git", "root-to-git"):
        bundle = _build_runtime(args)
        try:
            try:
                from .adapters.git import create_git_adapter
            except Exception as exc:
                raise CuiError(
                    "CUI-E-914",
                    "git export adapter is unavailable",
                    field="git",
                    details={"command": args.command},
                ) from exc
            if not bundle.data_dir:
                raise CuiError("CUI-E-914", "git export requires a data directory", field="data_dir")
            root = getattr(args, "root", None) or bundle.checkpoint_ref().root
            adapter = create_git_adapter(
                cas=bundle.cas,
                tree=bundle.tree,
                data_dir=bundle.data_dir,
                clock=bundle.clock,
                journal=bundle.runtime.journal,
            )
            scope = {"paths": ()}
            if args.command == "export-git":
                result = adapter.export(root, scope, "sha1")
            else:
                result = adapter.root_to_git(root, scope, "sha1")
            rendered = result.to_dict() if hasattr(result, "to_dict") else result
            return {"ok": True, "root": root, "result": rendered}
        finally:
            try:
                bundle.close()
            except CuiError:
                pass

    bundle = _build_runtime(args)
    try:
        if args.command == "status":
            payload = dict(bundle.status())
            payload["backend"] = bundle.backend
            payload["timeline_source"] = bundle.timeline.source
            return payload
        if args.command == "show":
            manifest = _resolve_root(bundle, args.root)
            entries = bundle.tree.entries(manifest)
            return {
                "ok": True,
                "root": args.root,
                "manifest_oid": manifest,
                "entry_count": len(entries),
                "entries": {str(key): value for key, value in sorted(entries.items())},
            }
        if args.command == "checkpoint":
            if args.session_id:
                bundle.runtime._last_session_id = args.session_id
            ref = bundle.checkpoint(trigger_id=args.trigger, coverage=args.coverage)
            payload = dict(ref.full())
            payload["status"] = "published"
            payload["backend"] = bundle.backend
            return payload
        if args.command == "rollback":
            reverse = getattr(bundle.runtime, "_reverse_deltas", {})
            paths = list(args.paths) if args.paths else sorted(reverse)
            expected = _expected_map(args.expected)
            if not paths:
                return {
                    "ok": True,
                    "dry_run": not args.apply,
                    "paths": [],
                    "reason": "no_reverse_deltas_in_this_process",
                }
            capability = bundle.issue_capability({"paths": paths, "ttl_ms": 60000})
            verdict = bundle.verify_capability(capability)
            if not args.apply:
                return {
                    "ok": True,
                    "dry_run": True,
                    "paths": paths,
                    "capability_id": capability.capability_id,
                    "verification": verdict,
                }
            result = bundle.rollback(capability, paths, expected or None)
            result["dry_run"] = False
            result["ok"] = not result.get("conflict")
            return result
        if args.command == "verify":
            result = bundle.verify(args.paths or None)
            result["ok"] = bool(result.get("ok"))
            return result
        if args.command in ("undo", "recovery"):
            request = _load_plan_request(
                args.plan,
                profile="recovery" if args.command == "recovery" else "undo",
                receipt_id=args.receipt_id,
            )
            control = create_control(bundle)
            if args.command == "recovery":
                result = control.recovery(request)
            else:
                result = control.undo(request, priority=args.priority)
            result = dict(result)
            result["ok"] = result.get("status") not in ("blocked", "failed")
            return result
    finally:
        try:
            bundle.close()
        except CuiError:
            pass
    raise CuiError("CUI-E-100", f"unknown command: {args.command}", field="command")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        payload = _dispatch(args)
        _emit(payload, args.json)
        return 0 if payload.get("ok", True) else 1
    except CuiError as exc:
        _emit({"ok": False, "error": exc.to_dict()}, args.json)
        return _exit_code(exc)
    except Exception as exc:  # defensive: never leak a bare exception to the user
        wrapped = CuiError("CUI-E-200", f"unexpected runtime error: {exc}")
        _emit({"ok": False, "error": wrapped.to_dict()}, args.json)
        return _exit_code(wrapped)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
