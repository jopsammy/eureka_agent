# -*- coding: utf-8 -*-
"""f39 W0 schema draft validation (no writes to public/).

Checks:
  1. Draft-07 meta validation for 4 draft schemas.
  2. Legal fixtures accepted / illegal fixtures rejected.
  3. Red-first: mutate a draft rule and prove the corresponding illegal fixture
     flips to accepted (the rule is not vacuous), then restore.

Outputs:
  validate_schemas.json
  validate_schemas.log
  red_first/GREEN.log
  red_first/RED_expected.log
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator, RefResolver

HERE = Path(__file__).resolve().parent
DRAFT = Path(r"d:\eureka_agent\.trae\specs\f39-unified-termination\w0")
CLUSTER = DRAFT / "subagent_cluster_actions.draft.schema.json"
ROOT = DRAFT / "root_terminal_record.draft.schema.json"
STATE = DRAFT / "subagent_state.draft.schema.json"
TREE = DRAFT / "subagent_tree.draft.schema.json"

FIX = HERE / "fixtures"
GREEN: list[str] = []
RED: list[str] = []
RESULTS: list[dict] = []


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def store_for(*paths: Path):
    store = {}
    for p in paths:
        schema = load(p)
        store[p.as_uri()] = schema
        store[p.name] = schema
        store["https://eureka.agent/public/schema/subagent/" + p.name] = schema
        if schema.get("$id"):
            store[schema["$id"]] = schema
    return store


def validator(schema, base_uri: str, store: dict, referrer=None):
    return Draft7Validator(schema, resolver=RefResolver(base_uri=base_uri, referrer=referrer or schema, store=store))


def errors_of(schema, doc, base_uri: str = "", store: dict | None = None, referrer=None):
    v = validator(schema, base_uri, store or {}, referrer)
    return list(v.iter_errors(doc))


def add(name: str, ok: bool, detail: str = ""):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": detail})
    tag = "GREEN" if ok else "FAIL "
    GREEN.append(f"{tag} | {name}" + (f" | {detail}" if detail else ""))


def main() -> int:
    cluster = load(CLUSTER)
    root = load(ROOT)
    state = load(STATE)
    tree = load(TREE)
    store = store_for(CLUSTER, ROOT, STATE, TREE)

    # 1. meta
    for label, schema in [("cluster", cluster), ("root", root), ("state", state), ("tree", tree)]:
        try:
            Draft7Validator.check_schema(schema)
            add(f"Draft-07 meta: {label}", True)
        except Exception as exc:  # noqa: BLE001
            add(f"Draft-07 meta: {label}", False, str(exc))

    # 2. fixtures
    cluster_ref = {"$ref": CLUSTER.as_uri() + "#/definitions/TerminalRecord"}
    cases = [
        ("cluster", "valid_human_with_target_and_cascade.json", True),
        ("cluster", "valid_activity_idle_target_descendant_running.json", True),
        ("cluster", "valid_target_only_running.json", True),
        ("cluster", "valid_all_kernel_only.json", True),
        ("cluster", "invalid_top_cause_cascade.json", False),
        ("cluster", "invalid_run_cascade_failed.json", False),
        ("cluster", "invalid_all_empty.json", False),
        ("cluster", "invalid_missing_turn_source.json", False),
        ("cluster", "invalid_extra_property.json", False),
        ("cluster", "invalid_run_id_empty.json", False),
        ("root", "valid_guard_root.json", True),
        ("root", "valid_human_root.json", True),
        ("root", "valid_guard_all_silent.json", True),
        ("root", "invalid_actor_subagent.json", False),
        ("root", "invalid_guard_cancelled.json", False),
        ("root", "invalid_human_arbitrated.json", False),
        ("root", "invalid_cause_cascade.json", False),
        ("root", "invalid_parent_nonnull.json", False),
        ("root", "invalid_missing_turn_source.json", False),
        ("root", "invalid_extra_property.json", False),
        ("state", "valid_projection.json", True),
        ("state", "invalid_waiting_in_states.json", False),
        ("state", "invalid_run_incarnation_missing_run_id.json", False),
        ("state", "invalid_node_activity_value.json", False),
        ("tree", "valid_tree.json", True),
        ("tree", "invalid_visibility.json", False),
    ]
    for group, name, expect_ok in cases:
        doc = load(FIX / group / name)
        if group == "cluster":
            errs = errors_of(cluster_ref, doc, CLUSTER.as_uri(), store, referrer=cluster)
        elif group == "root":
            errs = errors_of(root, doc, ROOT.as_uri(), store, referrer=root)
        elif group == "state":
            errs = errors_of(state, doc, STATE.as_uri(), store, referrer=state)
        else:
            errs = errors_of(tree, doc, TREE.as_uri(), store, referrer=tree)
        ok = (len(errs) == 0) == expect_ok
        detail = "" if ok else f"expected {'valid' if expect_ok else 'invalid'}; got {len(errs)} errors"
        if errs and not expect_ok:
            detail = errs[0].message[:160]
        add(f"fixture {group}/{name} -> {'valid' if expect_ok else 'invalid'}", ok, detail)

    # 3. red-first mutations (counterfactual: illegal fixture must flip to valid)
    red_cases = []

    # 3a single-rule: cascade rule then.state.const cancelled -> failed
    mutant = json.loads(json.dumps(cluster))
    for br in mutant["definitions"]["AffectedRun"]["allOf"]:
        if "cascade" in json.dumps(br.get("if", {})):
            br["then"]["properties"]["state"]["const"] = "failed"
    mutant_ref = {"$ref": CLUSTER.as_uri() + "#/definitions/TerminalRecord"}
    errs = errors_of(mutant_ref, load(FIX / "cluster" / "invalid_run_cascade_failed.json"), CLUSTER.as_uri(),
                     store_for(CLUSTER, ROOT), referrer=mutant)
    red_cases.append(("RED single-rule (cascade then.state cancelled->failed) => illegal fixture becomes valid",
                      len(errs) == 0, f"errors={len(errs)}"))

    # 3b single-rule: anyOf first branch affectedRuns.minItems 1 -> 0
    mutant = json.loads(json.dumps(cluster))
    for br in mutant["definitions"]["TerminalRecord"]["allOf"]:
        if isinstance(br, dict) and "anyOf" in br:
            br["anyOf"][0]["properties"]["affectedRuns"]["minItems"] = 0
    errs = errors_of(mutant_ref, load(FIX / "cluster" / "invalid_all_empty.json"), CLUSTER.as_uri(),
                     store_for(CLUSTER, ROOT), referrer=mutant)
    red_cases.append(("RED single-rule (affectedRuns.minItems 1->0 in anyOf) => illegal empty fixture becomes valid",
                      len(errs) == 0, f"errors={len(errs)}"))

    # 3c compound guard: root cause=cascade is rejected by (a) RootTerminalCause enum and
    # (b) actor=guard then.cause enum. Disable both guards for the single semantic rule.
    mutant = json.loads(json.dumps(root))
    mutant["definitions"]["RootTerminalCause"]["enum"].append("cascade")
    for br in mutant["allOf"]:
        if br.get("if", {}).get("properties", {}).get("actor", {}).get("const") == "guard":
            then_cause = br.get("then", {}).get("properties", {}).get("cause", {})
            if "enum" in then_cause:
                then_cause["enum"].append("cascade")
    errs = errors_of(mutant, load(FIX / "root" / "invalid_cause_cascade.json"), ROOT.as_uri(),
                     store_for(CLUSTER, ROOT), referrer=mutant)
    red_cases.append(("RED single semantic rule (top-level cascade forbidden; two schema guards disabled) => illegal cause becomes valid",
                      len(errs) == 0, f"errors={len(errs)}"))

    # 3d single-rule: SubagentState enum add waiting_children (fixture has 9 states)
    mutant = json.loads(json.dumps(state))
    mutant["definitions"]["SubagentState"]["enum"].append("waiting_children")
    errs = errors_of(mutant, load(FIX / "state" / "invalid_waiting_in_states.json"), STATE.as_uri(),
                     store_for(STATE))
    red_cases.append(("RED single-rule (SubagentState enum add waiting_children) => illegal waiting fixture becomes valid",
                      len(errs) == 0, f"errors={len(errs)}"))

    for name, flipped, detail in red_cases:
        RED.append(f"RED   | {name} | {detail} | flipped_to_valid={flipped}")
        RESULTS.append({"name": name, "ok": flipped, "detail": detail})

    all_ok = all(r["ok"] for r in RESULTS)
    out = {
        "generated_at": "2026-11-06",
        "scope": "f39 W0 schema draft validation (no public/ writes)",
        "all_ok": all_ok,
        "checks_total": len(RESULTS),
        "checks_failed": sum(1 for r in RESULTS if not r["ok"]),
        "results": RESULTS,
    }
    (HERE / "validate_schemas.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "red_first" / "GREEN.log").write_text("\n".join(GREEN) + "\n", encoding="utf-8")
    (HERE / "red_first" / "RED_expected.log").write_text(
        "\n".join(RED) + "\n\n# RED means: counterfactual assertion FAILED as expected (mutated schema flips the illegal fixture to valid).\n",
        encoding="utf-8",
    )
    log = "\n".join(GREEN) + "\n\n" + "\n".join(RED) + \
          f"\n\nTOTAL {len(RESULTS)} | FAILED {out['checks_failed']} | ALL_OK={all_ok}\n"
    (HERE / "validate_schemas.log").write_text(log, encoding="utf-8")
    print(log)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
