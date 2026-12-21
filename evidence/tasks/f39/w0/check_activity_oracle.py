# -*- coding: utf-8 -*-
"""f39 W0 activity oracle (design-level, no product code).

Mirrors the W0-C3 pseudocode for:
  - blocked-only merge (P1-3)
  - cherry/kernel id space + unmapped audit (P1-2)
  - unknown / spawn grace / BFS deadline (P2-12)
  - activityUnknown + K=empty no-record path (P2-10)

This is an executable specification, not product implementation.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def subtree_activity(
    kernel_busy,
    children,
    cherry_blocked,
    *,
    mapping=None,
    status_failed=False,
    children_failed=False,
    deadline_exceeded=False,
    in_grace=False,
    merge_blocked=True,
):
    mapping = mapping or (lambda kid: kid.replace("ses_", "session_"))
    activity_unknown = bool(status_failed or children_failed or deadline_exceeded)
    used_kernel = not (status_failed and children_failed and deadline_exceeded)
    kernel_only = []
    cherry_busy = []
    for kid in kernel_busy:
        cid = mapping(kid)
        if cid:
            cherry_busy.append({"sessionId": cid, "kernelSessionId": kid, "state": "running", "idSpace": "cherry"})
        else:
            kernel_only.append(kid)
    cherry_active = list(cherry_blocked) if merge_blocked else []
    runs = {}
    for r in cherry_busy + cherry_active:
        runs[(r["sessionId"], r.get("runId"))] = {**r, "idSpace": "cherry"}
    used_cherry = bool(cherry_active)
    active = activity_unknown or bool(runs) or bool(kernel_only) or in_grace
    source = "mixed" if (used_kernel and used_cherry) else (
        "kernel_status_children" if used_kernel else ("cherry_projection" if used_cherry else "unknown")
    )
    return {
        "active": active,
        "runningRuns": list(runs.values()),
        "runningSessionIds": sorted({r["sessionId"] for r in runs.values()}),
        "activityUnknown": activity_unknown,
        "source": source,
        "kernelOnlyAudit": kernel_only,
        "inGrace": in_grace,
    }


def termination_path(activity, k_ids, cherry_leg=(), tree_leg=()):
    """Return (record?, reason)."""
    silent = not activity["active"] and not activity["activityUnknown"] and not activity["inGrace"]
    if silent:
        return (False, "already_terminal:R-ALL-SILENT-NOOP")
    if activity["activityUnknown"] or activity["inGrace"]:
        if not k_ids and not cherry_leg and not tree_leg:
            return (False, "unknown:R-ACTIVITY-UNKNOWN-NO-K")
    return (True, "record")


def main() -> int:
    results = []

    def add(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": detail})

    blocked = [{"sessionId": "session_B", "runId": None, "state": "blocked"}]
    a = subtree_activity([], {}, blocked)
    add("blocked-only => active (P1-3)", a["active"] is True and a["source"] in ("mixed", "cherry_projection")
        and a["runningSessionIds"] == ["session_B"], json.dumps(a, ensure_ascii=False))

    a = subtree_activity([], {}, [])
    add("all-silent => inactive", a["active"] is False and a["activityUnknown"] is False)
    add("all-silent => no record (already_terminal)", termination_path(a, []) == (False, "already_terminal:R-ALL-SILENT-NOOP"))

    a = subtree_activity([], {}, [], status_failed=True)
    add("status failure => activityUnknown active", a["activityUnknown"] is True and a["active"] is True)
    add("activityUnknown + K=empty => no record (P2-10)", termination_path(a, []) == (False, "unknown:R-ACTIVITY-UNKNOWN-NO-K"))

    a = subtree_activity([], {}, [], in_grace=True)
    add("spawn grace => active even when idle", a["active"] is True and a["inGrace"] is True)
    add("spawn grace + K=empty => no record (P2-10)", termination_path(a, []) == (False, "unknown:R-ACTIVITY-UNKNOWN-NO-K"))

    a = subtree_activity([], {}, [], deadline_exceeded=True)
    add("BFS deadline => activityUnknown (P2-12)", a["activityUnknown"] is True and a["active"] is True)

    a = subtree_activity(["ses_X"], {}, [], mapping=lambda kid: None)
    add("unmapped kernel child => kernelOnlyAudit, not cherry arrays (P1-2)",
        a["kernelOnlyAudit"] == ["ses_X"] and a["runningSessionIds"] == [] and a["active"] is True,
        json.dumps(a, ensure_ascii=False))

    a = subtree_activity(["ses_B"], {}, blocked)
    add("kernel busy + cherry blocked => mixed", a["source"] == "mixed" and a["active"] is True)

    # red-first: disable blocked merge => blocked-only becomes inactive
    a_bad = subtree_activity([], {}, blocked, merge_blocked=False)
    add("RED disable blocked merge => blocked-only inactive (non-vacuous)",
        a_bad["active"] is False, json.dumps(a_bad, ensure_ascii=False))

    ok_all = all(r["ok"] for r in results)
    out = {"generated_at": "2026-11-06", "scope": "f39 W0 activity oracle (design-level)",
           "all_ok": ok_all, "checks_total": len(results),
           "checks_failed": sum(1 for r in results if not r["ok"]), "results": results}
    (HERE / "activity_oracle.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [("OK  " if r["ok"] else "FAIL") + " | " + r["name"] + ((" | " + r["detail"]) if r["detail"] else "")
             for r in results]
    lines.append(f"\nTOTAL {len(results)} | FAILED {out['checks_failed']} | ALL_OK={ok_all}")
    (HERE / "activity_oracle.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
