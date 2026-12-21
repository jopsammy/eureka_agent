# -*- coding: utf-8 -*-
"""f39 W0 invariant checks: state machine and tree structure must not drift.

Read-only: compares W0 drafts against current public schemas.

Invariants:
  I1 subagent_state: transitions from/to/failureKind/evidence identical.
  I2 subagent_state: states/baseStates/terminalStates/failureKinds identical.
  I3 subagent_state: derivedProjections expr const + states identical
     (isRunning still excludes waiting_children).
  I4 subagent_tree: structure identical after stripping doc-only keys
     (no occurrence node / no id-key change).
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
W0 = Path(r"d:\eureka_agent\.trae\specs\f39-unified-termination\w0")
PUB = Path(r"d:\eureka_agent\public\schema\subagent")

DOC_KEYS = {"description", "$comment", "title", "note", "$id", "$schema"}


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def strip_doc(obj):
    if isinstance(obj, dict):
        return {k: strip_doc(v) for k, v in obj.items() if k not in DOC_KEYS}
    if isinstance(obj, list):
        return [strip_doc(v) for v in obj]
    return obj


def main() -> int:
    pub_state = load(PUB / "subagent_state.schema.json")
    draft_state = load(W0 / "subagent_state.draft.schema.json")
    pub_tree = load(PUB / "subagent_tree.schema.json")
    draft_tree = load(W0 / "subagent_tree.draft.schema.json")

    results = []

    def add(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": detail})

    def norm_transitions(state_schema):
        return [
            (
                tuple(t["from"]),
                tuple(t["to"]),
                tuple(t.get("failureKind", [])),
                tuple(t.get("evidence", [])),
            )
            for t in state_schema["properties"]["transitions"]["default"]
        ]

    add("state transitions (from/to/failureKind/evidence) identical",
        norm_transitions(pub_state) == norm_transitions(draft_state),
        f"public={len(norm_transitions(pub_state))} draft={len(norm_transitions(draft_state))}")
    add("state value sets (states/baseStates/terminalStates/failureKinds) identical",
        all(pub_state["properties"][k]["default"] == draft_state["properties"][k]["default"]
            for k in ["states", "baseStates", "terminalStates", "failureKinds"]))
    projection_ok = True
    detail = []
    for k in ["isRunning", "isTerminal", "isBlocked"]:
        p = pub_state["definitions"]["DerivedProjections"]["properties"][k]["properties"]
        d = draft_state["definitions"]["DerivedProjections"]["properties"][k]["properties"]
        ok = p["expr"]["const"] == d["expr"]["const"] and p["states"]["default"] == d["states"]["default"]
        if not ok:
            projection_ok = False
            detail.append(k)
    add("derivedProjections expr/states identical (isRunning excludes waiting_children)",
        projection_ok, ",".join(detail))
    add("subagent_tree structure identical (doc keys stripped; no occurrence/id-key change)",
        strip_doc(pub_tree) == strip_doc(draft_tree))

    ok_all = all(r["ok"] for r in results)
    out = {
        "generated_at": "2026-11-06",
        "scope": "f39 W0 invariants (state machine / tree structure)",
        "all_ok": ok_all,
        "checks_total": len(results),
        "checks_failed": sum(1 for r in results if not r["ok"]),
        "results": results,
    }
    (HERE / "invariants.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [("OK  " if r["ok"] else "FAIL") + " | " + r["name"] +
             ((" | " + r["detail"]) if r["detail"] else "") for r in results]
    lines.append(f"\nTOTAL {len(results)} | FAILED {out['checks_failed']} | ALL_OK={ok_all}")
    (HERE / "invariants.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
