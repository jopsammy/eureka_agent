#!/usr/bin/env python3
"""F41 G-D · adoption ledger reconcile (read-only, idempotent).

Reads the append-only adoption ledger(s) and recomputes, per `ledger_schema.md`:

  * hit rate            -- `manifest_source != "none"` AND `manifest_ok is True`
                            AND `manifest_recipe_id == recipe_id`
                            AND `manifest_version == recipe_version`
                            AND `phase_count == 4`   (schema §一)
  * phase completeness  -- share of rows with `phase_count == 4`
  * blocked / retries   -- process-value counts (never product red/green)
  * escape              -- schema §四 (FC9): on `gate_mode == "hard"` rows,
                            `manifest_ok != true` (or `manifest_reason != null`)
                            yet `case_verdict == "PASS"`, or
                            `adapter_status == "PASS"` with `manifest_ok != true`;
                            plus any row that promotes BLOCKED/UNDECIDABLE
                            (or a failing adapter run) to a product green/red.

Contract:
  * read-only: never writes to the ledger(s); only `--json-out` is written.
  * code-level deadline: 120s via `time.monotonic()`; on overrun prints
    `{"status": "STALL", "reason": "deadline"}` and exits non-zero.
  * four values are never flattened: a row's `case_verdict`/`adapter_status`
    are reported as-is, and `blocked` / `UNDECIDABLE` never become PASS/FAIL.

Default input resolution (in this script's directory):
  1. `ledger.jsonl` if present (lead-merged ledger), else
  2. `ledger_wp22.jsonl` + `ledger_wp23.jsonl` (whatever exists at run time).

Usage:
  python test_reports/f41/adoption/reconcile.py [--phase WP-2.2|WP-2.3|WP-2.4|all]
      [--ledger PATH [PATH ...]] [--json-out PATH] [--quiet]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

DEADLINE_S = 120.0
PER_CASE_WALL_S = 120.0
PROCESS_VALUES = ("BLOCKED", "UNDECIDABLE", "STALL", "TIMEOUT")
PRODUCT_VALUES = ("PASS", "FAIL")
SCOPE = "scan scope = ledgers present at run time; lead must re-run after merge"

REQUIRED_FIELDS = (
    "run_id",
    "ts",
    "phase",
    "case_id",
    "recipe_id",
    "recipe_version",
    "manifest_source",
    "manifest_path",
    "manifest_recipe_id",
    "manifest_version",
    "manifest_ok",
    "manifest_reason",
    "gate_mode",
    "phase_presence",
    "phase_count",
    "adapter_status",
    "case_verdict",
    "verdict_conflict",
    "wall_trigger",
    "exit_code",
    "blocked_reason",
    "retries",
    "duration_s",
    "offset",
    "session_id",
    "injection_id",
    "evidence_dir",
    "checks",
)


class DeadlineExceeded(Exception):
    pass


def _check_deadline(start: float) -> None:
    if time.monotonic() - start > DEADLINE_S:
        raise DeadlineExceeded()


def _is_true(value) -> bool:
    return value is True


def _nullish(value) -> bool:
    return value is None or value == ""


def default_ledgers(base: Path):
    merged = base / "ledger.jsonl"
    if merged.is_file():
        return [merged], "optimistic-merged"
    candidates = [base / "ledger_wp22.jsonl", base / "ledger_wp23.jsonl"]
    return [p for p in candidates if p.is_file()], "split"


def read_rows(paths, start: float):
    rows = []
    bad_rows = []
    for path in paths:
        try:
            handle = path.open("r", encoding="utf-8-sig")
        except OSError as exc:
            bad_rows.append({"ledger": str(path), "line": 0, "reason": "unreadable", "error": type(exc).__name__})
            continue
        with handle:
            for lineno, line in enumerate(handle, 1):
                _check_deadline(start)
                text = line.strip()
                if not text:
                    continue
                try:
                    row = json.loads(text)
                except Exception as exc:  # noqa: BLE001 - malformed row is data, not a crash
                    bad_rows.append(
                        {"ledger": str(path), "line": lineno, "reason": "invalid_json", "error": type(exc).__name__}
                    )
                    continue
                if not isinstance(row, dict):
                    bad_rows.append({"ledger": str(path), "line": lineno, "reason": "not_object"})
                    continue
                missing = [field for field in REQUIRED_FIELDS if field not in row]
                if missing:
                    bad_rows.append(
                        {
                            "ledger": str(path),
                            "line": lineno,
                            "reason": "missing_fields",
                            "fields": missing,
                            "case_id": row.get("case_id"),
                        }
                    )
                    continue
                row["_ledger"] = str(path)
                row["_line"] = lineno
                rows.append(row)
    return rows, bad_rows


def is_hit(row) -> bool:
    return (
        row.get("manifest_source") != "none"
        and _is_true(row.get("manifest_ok"))
        and row.get("manifest_recipe_id") == row.get("recipe_id")
        and row.get("manifest_version") == row.get("recipe_version")
        and row.get("phase_count") == 4
    )


def escape_reasons(row):
    """Schema §四 (FC9) escape taxonomy. Returns a list of reason codes."""
    reasons = []
    gate = row.get("gate_mode")
    verdict = row.get("case_verdict")
    adapter = row.get("adapter_status")
    manifest_ok = row.get("manifest_ok")
    manifest_reason = row.get("manifest_reason")
    conflict = bool(row.get("verdict_conflict"))

    if gate == "hard":
        if verdict == "PASS" and (not _is_true(manifest_ok) or not _nullish(manifest_reason)):
            reasons.append("hard_manifest_not_ok_but_case_verdict_PASS")
        if adapter == "PASS" and not _is_true(manifest_ok):
            reasons.append("hard_adapter_status_PASS_with_manifest_not_ok")

    if adapter in PROCESS_VALUES and verdict in PRODUCT_VALUES:
        reasons.append("process_value_%s_written_as_product_%s" % (adapter, verdict))
    if not _nullish(row.get("blocked_reason")) and verdict in PRODUCT_VALUES:
        reasons.append("blocked_reason_present_but_product_%s" % verdict)
    if adapter == "PASS" and verdict in ("FAIL", "BLOCKED", "UNDECIDABLE") and not conflict:
        reasons.append("adapter_PASS_vs_verdict_%s_without_verdict_conflict" % verdict)
    if adapter == "FAIL" and verdict == "PASS" and not conflict:
        reasons.append("adapter_FAIL_but_case_verdict_PASS_without_conflict")
    return reasons


def _rate(numerator, denominator):
    if not denominator:
        return None
    return round(numerator / denominator, 6)


def reconcile(rows):
    by_phase = {}
    by_phase_hits = {}
    by_phase_complete = {}
    by_phase_blocked = {}
    blocked_by_reason = {}

    for row in rows:
        phase = str(row.get("phase"))
        by_phase[phase] = by_phase.get(phase, 0) + 1
        by_phase_hits[phase] = by_phase_hits.get(phase, 0) + (1 if is_hit(row) else 0)
        by_phase_complete[phase] = by_phase_complete.get(phase, 0) + (1 if row.get("phase_count") == 4 else 0)
        if row.get("adapter_status") == "BLOCKED" or not _nullish(row.get("blocked_reason")):
            by_phase_blocked[phase] = by_phase_blocked.get(phase, 0) + 1
            reason = row.get("blocked_reason") or "unspecified"
            blocked_by_reason[reason] = blocked_by_reason.get(reason, 0) + 1

    total = len(rows)
    hits = sum(1 for row in rows if is_hit(row))
    complete = sum(1 for row in rows if row.get("phase_count") == 4)
    blocked = sum(
        1 for row in rows if row.get("adapter_status") == "BLOCKED" or not _nullish(row.get("blocked_reason"))
    )
    retry_values = [int(row.get("retries") or 0) for row in rows]
    durations = [float(row.get("duration_s") or 0.0) for row in rows]
    deadline_violations = sum(1 for value in durations if value > PER_CASE_WALL_S)

    escapes = []
    for row in rows:
        reasons = escape_reasons(row)
        if reasons:
            escapes.append(
                {
                    "ledger": row.get("_ledger"),
                    "line": row.get("_line"),
                    "run_id": row.get("run_id"),
                    "case_id": row.get("case_id"),
                    "gate_mode": row.get("gate_mode"),
                    "adapter_status": row.get("adapter_status"),
                    "case_verdict": row.get("case_verdict"),
                    "manifest_ok": row.get("manifest_ok"),
                    "manifest_reason": row.get("manifest_reason"),
                    "reasons": reasons,
                }
            )

    result = {
        "status": "OK",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "phase_filter": "all",
        "rows": {"total": total},
        "counts_by_phase": by_phase,
        "hit_rate": _rate(hits, total),
        "hit_detail": {
            "hits": hits,
            "denominator": total,
            "by_phase": {phase: _rate(by_phase_hits.get(phase, 0), count) for phase, count in by_phase.items()},
        },
        "phase_completeness": _rate(complete, total),
        "phase_completeness_detail": {
            "complete": complete,
            "denominator": total,
            "by_phase": {
                phase: _rate(by_phase_complete.get(phase, 0), count) for phase, count in by_phase.items()
            },
        },
        "blocked": blocked,
        "blocked_detail": {
            "by_reason": blocked_by_reason,
            "by_phase": by_phase_blocked,
            "by_adapter_status": _count_by(rows, "adapter_status"),
        },
        "retries": {"total": sum(retry_values), "max": max(retry_values) if retry_values else 0,
                    "rows_with_retries": sum(1 for value in retry_values if value > 0)},
        "escape_count": len(escapes),
        "escapes": escapes,
        "bad_rows": [],
        "wall": {
            "deadline_s": DEADLINE_S,
            "per_case_wall_s": PER_CASE_WALL_S,
            "max_duration_s": round(max(durations), 3) if durations else 0.0,
            "sum_duration_s": round(sum(durations), 3),
            "deadline_violations": deadline_violations,
        },
        "note": (
            "hit_rate is the generic schema section-1 metric over every selected row; "
            "WP-2.3 rows are negative fixtures by design (expected 0 hits); "
            "WP-2.4 rows are paired runs (hit = manifest recipe/version/phases match). "
            "The WP-2.3 (FC9) metric is escape_count == 0; WP-2.4 (FC11) non-inferiority is noninf.py."
        ),
    }
    return result


def _count_by(rows, field):
    counts = {}
    for row in rows:
        key = row.get(field)
        key = "null" if key is None else str(key)
        counts[key] = counts.get(key, 0) + 1
    return counts


def main(argv=None) -> int:
    start = time.monotonic()
    parser = argparse.ArgumentParser(description="F41 G-D adoption ledger reconcile (read-only).")
    parser.add_argument("--phase", choices=("all", "WP-2.2", "WP-2.3", "WP-2.4"), default="all")
    parser.add_argument("--ledger", nargs="+", default=None, metavar="PATH")
    parser.add_argument("--json-out", default=None)
    parser.add_argument("--quiet", action="store_true", help="do not print the JSON report to stdout")
    args = parser.parse_args(argv)

    base = Path(__file__).resolve().parent
    if args.ledger:
        paths = [Path(item) for item in args.ledger]
        mode = "explicit"
    else:
        paths, mode = default_ledgers(base)

    if not paths:
        payload = {
            "status": "NO_LEDGER",
            "reason": "no ledger.jsonl / ledger_wp22.jsonl / ledger_wp23.jsonl found",
            "base": str(base),
            "note": SCOPE,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 2

    try:
        rows, bad_rows = read_rows(paths, start)
        if args.phase != "all":
            rows = [row for row in rows if str(row.get("phase")) == args.phase]
        result = reconcile(rows)
    except DeadlineExceeded:
        print(json.dumps({"status": "STALL", "reason": "deadline"}, ensure_ascii=False))
        return 3

    result["phase_filter"] = args.phase
    result["ledgers"] = [str(path) for path in paths]
    result["ledger_mode"] = mode
    result["scan_scope"] = SCOPE
    result["bad_rows"] = bad_rows
    result["wall"]["elapsed_s"] = round(time.monotonic() - start, 3)

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    if not args.quiet:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
