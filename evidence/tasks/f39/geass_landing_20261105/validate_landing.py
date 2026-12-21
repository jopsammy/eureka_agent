# -*- coding: utf-8 -*-
"""Geass f39/f34/f28 landing validation (2026-11-06).

Checks:
  1. JSON parse + Draft-07 meta for all landed schemas.
  2. f39 W0 fixtures against landed public schemas (valid/invalid).
  3. Structural comparison landed vs W0 draft: only title/description/$comment and
     `$ref` `.draft.schema.json` -> `.schema.json` may differ.
  4. f28 fixtures against landed capability schema (+ consumer cross-field guards).
  5. f34 subagent_limits 1.1.0 additive checks.
  6. Per-file SHA256 post snapshot.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from jsonschema import Draft7Validator, RefResolver

ROOT = Path(r"d:\eureka_agent")
PUB = ROOT / "public"
SUB = PUB / "schema" / "subagent"
W0 = ROOT / ".trae" / "specs" / "f39-unified-termination" / "w0"
F28 = ROOT / "test_reports" / "f28" / "i4_contract_20261104"
F39_FIX = ROOT / "test_reports" / "f39" / "w0" / "fixtures"
HERE = ROOT / "test_reports" / "f39" / "geass_landing_20261105"

RESULTS: list[dict] = []


def add(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append({"name": name, "ok": bool(ok), "detail": detail})


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def strip_doc(obj):
    """Remove documentation-only keys and normalize draft ref filenames."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in ("title", "description", "$comment"):
                continue
            out[k] = strip_doc(v)
        return out
    if isinstance(obj, list):
        return [strip_doc(x) for x in obj]
    if isinstance(obj, str):
        return obj.replace(".draft.schema.json", ".schema.json")
    return obj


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


def make_validator(schema, base_uri: str, store: dict, referrer=None):
    return Draft7Validator(
        schema,
        resolver=RefResolver(base_uri=base_uri, referrer=referrer or schema, store=store),
    )


def main() -> int:
    cluster_p = SUB / "subagent_cluster_actions.schema.json"
    root_p = SUB / "root_terminal_record.schema.json"
    state_p = SUB / "subagent_state.schema.json"
    tree_p = SUB / "subagent_tree.schema.json"
    cap_p = PUB / "schema" / "capability" / "capability_semantics.schema.json"
    limits_p = PUB / "config_template" / "subagent_limits.schema.json"

    cluster = load(cluster_p)
    root = load(root_p)
    state = load(state_p)
    tree = load(tree_p)
    cap = load(cap_p)
    limits = load(limits_p)
    store = store_for(cluster_p, root_p, state_p, tree_p)

    # 1. meta
    for label, schema in [
        ("cluster_2.0.0", cluster), ("root_2.0.0", root), ("state_1.2.0", state),
        ("tree_1.0.0", tree), ("capability_semantics_1.0.0", cap), ("subagent_limits_1.1.0", limits),
    ]:
        try:
            Draft7Validator.check_schema(schema)
            add(f"Draft-07 meta: {label}", True)
        except Exception as exc:  # noqa: BLE001
            add(f"Draft-07 meta: {label}", False, str(exc))

    # 2. f39 fixtures
    cluster_ref = {"$ref": cluster_p.as_uri() + "#/definitions/TerminalRecord"}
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
        doc = load(F39_FIX / group / name)
        if group == "cluster":
            errs = list(make_validator(cluster_ref, cluster_p.as_uri(), store, referrer=cluster).iter_errors(doc))
        elif group == "root":
            errs = list(make_validator(root, root_p.as_uri(), store, referrer=root).iter_errors(doc))
        elif group == "state":
            errs = list(make_validator(state, state_p.as_uri(), store, referrer=state).iter_errors(doc))
        else:
            errs = list(make_validator(tree, tree_p.as_uri(), store, referrer=tree).iter_errors(doc))
        ok = (len(errs) == 0) == expect_ok
        detail = "" if ok else f"expected {'valid' if expect_ok else 'invalid'}; got {len(errs)} errors"
        if errs and not expect_ok:
            detail = errs[0].message[:160]
        add(f"f39 fixture {group}/{name} -> {'valid' if expect_ok else 'invalid'}", ok, detail)

    # 3. structural diff vs drafts (docs / ref filename only)
    pairs = [
        ("cluster", W0 / "subagent_cluster_actions.draft.schema.json", cluster),
        ("root", W0 / "root_terminal_record.draft.schema.json", root),
        ("state", W0 / "subagent_state.draft.schema.json", state),
        ("tree", W0 / "subagent_tree.draft.schema.json", tree),
    ]
    for label, draft_p, landed in pairs:
        draft = load(draft_p)
        same = strip_doc(draft) == strip_doc(landed)
        add(f"semantic diff vs W0 draft: {label} (docs/ref-name only)", same,
            "" if same else "structural difference beyond title/description/$comment/$ref filename")
    add("subagent_tree structural diff = 0", strip_doc(load(W0 / "subagent_tree.draft.schema.json")) == strip_doc(tree))

    # 3a0. oneOf discrimination for ClusterTerminateResult.record
    result_schema = {"$ref": cluster_p.as_uri() + "#/definitions/ClusterTerminateResult"}
    base_result = {"ok": True, "state": "cancelled", "scope": "subtree"}
    root_fixture = load(F39_FIX / "root" / "valid_human_root.json")
    child_fixture = load(F39_FIX / "cluster" / "valid_human_with_target_and_cascade.json")
    for label, rec, expect_ok in [
        ("root record", root_fixture, True),
        ("child record", child_fixture, True),
        ("record omitted", None, True),
        ("record empty object", {}, False),
    ]:
        doc = copy.deepcopy(base_result)
        if rec is not None:
            doc["record"] = rec
        errs = list(make_validator(result_schema, cluster_p.as_uri(), store, referrer=cluster).iter_errors(doc))
        add(f"oneOf ClusterTerminateResult.record: {label}", (len(errs) == 0) == expect_ok,
            "" if (len(errs) == 0) == expect_ok else f"errors={len(errs)}")

    # 3a1. tree structure unchanged vs old public baseline
    tree_base = load(HERE / "rollback_bundle" / "pre" / "subagent_tree.schema.json")
    add("subagent_tree structure unchanged vs old public baseline (doc-only)",
        strip_doc(tree_base) == strip_doc(tree))

    # 3a. red-first: disable one rule at a time; the matching illegal fixture must flip to valid.
    red_cases = []

    mutant = copy.deepcopy(cluster)
    for br in mutant["definitions"]["AffectedRun"]["allOf"]:
        if "cascade" in json.dumps(br.get("if", {})):
            br["then"]["properties"]["state"]["const"] = "failed"
    errs = list(make_validator(
        {"$ref": cluster_p.as_uri() + "#/definitions/TerminalRecord"},
        cluster_p.as_uri(), store_for(cluster_p, root_p), referrer=mutant,
    ).iter_errors(load(F39_FIX / "cluster" / "invalid_run_cascade_failed.json")))
    red_cases.append(("RED f39 cascade state const cancelled->failed flips fixture to valid", len(errs) == 0))

    mutant = copy.deepcopy(cluster)
    for br in mutant["definitions"]["TerminalRecord"]["allOf"]:
        if isinstance(br, dict) and "anyOf" in br:
            br["anyOf"][0]["properties"]["affectedRuns"]["minItems"] = 0
    errs = list(make_validator(
        {"$ref": cluster_p.as_uri() + "#/definitions/TerminalRecord"},
        cluster_p.as_uri(), store_for(cluster_p, root_p), referrer=mutant,
    ).iter_errors(load(F39_FIX / "cluster" / "invalid_all_empty.json")))
    red_cases.append(("RED f39 affectedRuns.minItems 1->0 flips empty fixture to valid", len(errs) == 0))

    mutant = copy.deepcopy(root)
    mutant["definitions"]["RootTerminalCause"]["enum"].append("cascade")
    for br in mutant["allOf"]:
        if br.get("if", {}).get("properties", {}).get("actor", {}).get("const") == "guard":
            tc = br.get("then", {}).get("properties", {}).get("cause", {})
            if "enum" in tc:
                tc["enum"].append("cascade")
    errs = list(make_validator(mutant, root_p.as_uri(), store_for(cluster_p, root_p), referrer=mutant)
                .iter_errors(load(F39_FIX / "root" / "invalid_cause_cascade.json")))
    red_cases.append(("RED f39 root cascade guards disabled flips fixture to valid", len(errs) == 0))

    mutant = copy.deepcopy(state)
    mutant["definitions"]["SubagentState"]["enum"].append("waiting_children")
    errs = list(make_validator(mutant, state_p.as_uri(), store_for(state_p), referrer=mutant)
                .iter_errors(load(F39_FIX / "state" / "invalid_waiting_in_states.json")))
    red_cases.append(("RED f39 state enum add waiting_children flips fixture to valid", len(errs) == 0))

    mutant = copy.deepcopy(cap)
    mutant["additionalProperties"] = True
    add("RED f28 root additionalProperties true flips extra-field fixture",
        len(list(Draft7Validator(mutant).iter_errors(load(F28 / "fixtures" / "invalid_04_root_extra_field.json")))) == 0)

    mutant = copy.deepcopy(cap)
    del mutant["definitions"]["CapabilitySemantic"]["required"]
    add("RED f28 item required removed flips missing-eurekaSemantic fixture",
        len(list(Draft7Validator(mutant).iter_errors(load(F28 / "fixtures" / "invalid_03_item_missing_eureka_semantic.json")))) == 0)

    mutant = copy.deepcopy(cap)
    mutant["properties"]["capabilities"]["minItems"] = 1
    add("RED f28 minItems 12->1 flips eleven-capabilities fixture",
        len(list(Draft7Validator(mutant).iter_errors(load(F28 / "fixtures" / "invalid_08_eleven_capabilities.json")))) == 0)

    for name, flipped in red_cases:
        add(name, flipped, "flipped_to_valid=%s" % flipped)

    # 3b. state machine invariants unchanged vs public 1.1.0 baseline (W0 evidence re-check)
    inv = load(ROOT / "test_reports" / "f39" / "w0" / "invariants.json")
    add("W0 invariants.json all_ok", bool(inv.get("all_ok")), json.dumps(inv.get("checks_failed", "n/a")))

    # 4. f28 fixtures
    index = load(F28 / "fixtures" / "index.json")
    cap_v = Draft7Validator(cap)
    for entry in index:
        doc = load(F28 / entry["file"])
        errs = list(cap_v.iter_errors(doc))
        expect = entry["expect"]
        if expect == "pass":
            ok = len(errs) == 0
        elif expect == "reject":
            ok = len(errs) > 0
            if ok and entry.get("expect_pointer"):
                import re
                expected = entry["expect_pointer"]

                def err_pointer(e):
                    parts = list(e.absolute_path)
                    if e.validator == "required":
                        m = re.search(r"'([^']+)' is a required property", e.message)
                        if m:
                            parts = parts + [m.group(1)]
                    elif e.validator == "additionalProperties":
                        m = re.search(r"\('([^']+)' was unexpected\)", e.message)
                        if m:
                            parts = parts + [m.group(1)]
                    return "/" + "/".join(str(x) for x in parts)

                ok = any(err_pointer(e) == expected for e in errs)
        else:  # consumer_reject: schema accepts, consumer guard rejects
            guard_ok = True
            caps = doc.get("capabilities", [])
            if entry.get("expect_pointer") == "/count":
                guard_ok = doc.get("count") != len(caps)
            elif entry.get("expect_pointer", "").endswith("/capability"):
                ids = [c.get("capability") for c in caps]
                guard_ok = len(ids) != len(set(ids))
            ok = (len(errs) == 0) and guard_ok
        add(f"f28 fixture {Path(entry['file']).name} expect={expect}", ok,
            "" if ok else f"schema_errors={len(errs)}")

    # 5. f34 subagent_limits
    t = limits["properties"]["timeouts"]["properties"]
    d = limits["properties"]["defaults"]["properties"]["timeouts"]["properties"]
    add("f34 graceMs default 30000 (both sections)", t["graceMs"]["default"] == 30000 and d["graceMs"]["default"] == 30000)
    add("f34 confirmMs default 5000 (both sections)", t["confirmMs"]["default"] == 5000 and d["confirmMs"]["default"] == 5000)
    add("f34 timeouts.required unchanged (no new required)",
        limits["properties"]["timeouts"]["required"] == ["spawnMs", "blockedMs", "settleMs"])
    add("f34 defaults.timeouts.required unchanged",
        limits["properties"]["defaults"]["properties"]["timeouts"]["required"] == ["spawnMs", "blockedMs", "settleMs"])
    add("f34 @version 1.1.0 in description", "@version 1.1.0" in limits["description"])

    old_payload = {
        "maxDepth": 0, "maxGovernanceDepth": 0, "maxParallelPerBatch": 2, "maxParallelGlobal": 3,
        "timeouts": {"spawnMs": 30000, "blockedMs": 300000, "settleMs": 10000},
        "defaults": {
            "maxDepth": 0, "maxGovernanceDepth": 0, "maxParallelPerBatch": 2, "maxParallelGlobal": 3,
            "timeouts": {"spawnMs": 30000, "blockedMs": 300000, "settleMs": 10000},
            "fillRule": "缺失字段以 defaults 段同名值自动补齐；非法值（负数/非整数）或超限一律 fail-loud，禁止静默截断/裁剪/兜底。",
        },
    }
    v = Draft7Validator(limits)
    add("f34 old 1.0.0 payload still valid", len(list(v.iter_errors(old_payload))) == 0)
    new_payload = copy.deepcopy(old_payload)
    new_payload["timeouts"]["graceMs"] = 30000
    new_payload["timeouts"]["confirmMs"] = 5000
    new_payload["defaults"]["timeouts"]["graceMs"] = 30000
    new_payload["defaults"]["timeouts"]["confirmMs"] = 5000
    add("f34 new payload valid", len(list(v.iter_errors(new_payload))) == 0)
    bad = copy.deepcopy(new_payload)
    bad["timeouts"]["graceMs"] = -1
    add("f34 negative graceMs rejected", len(list(v.iter_errors(bad))) > 0)
    bad = copy.deepcopy(new_payload)
    bad["timeouts"]["confirmMs"] = 1.5
    add("f34 non-integer confirmMs rejected", len(list(v.iter_errors(bad))) > 0)

    # 6. SHA256 snapshot
    files = {
        "public/schema/capability/capability_semantics.schema.json": cap_p,
        "public/schema/capability/CHANGELOG.md": PUB / "schema" / "capability" / "CHANGELOG.md",
        "public/config_template/subagent_limits.schema.json": limits_p,
        "public/schema/subagent/subagent_cluster_actions.schema.json": cluster_p,
        "public/schema/subagent/root_terminal_record.schema.json": root_p,
        "public/schema/subagent/subagent_state.schema.json": state_p,
        "public/schema/subagent/subagent_tree.schema.json": tree_p,
        "public/schema/subagent/CHANGELOG.md": SUB / "CHANGELOG.md",
        "public/schema/CHANGELOG.md": PUB / "schema" / "CHANGELOG.md",
    }
    post = {rel: {"sha256": sha256(p), "bytes": p.stat().st_size} for rel, p in files.items()}

    all_ok = all(r["ok"] for r in RESULTS)
    out = {
        "generated_at": "2026-11-06",
        "scope": "Geass f39 V1 + f34 G-5 + f28 I4 landing validation",
        "all_ok": all_ok,
        "checks_total": len(RESULTS),
        "checks_failed": sum(1 for r in RESULTS if not r["ok"]),
        "results": RESULTS,
        "post_snapshot": post,
    }
    HERE.mkdir(parents=True, exist_ok=True)
    (HERE / "validation.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    (HERE / "post_snapshot.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"{'PASS' if r['ok'] else 'FAIL'} | {r['name']}" + (f" | {r['detail']}" if r["detail"] else "") for r in RESULTS]
    lines.append(f"\nTOTAL {len(RESULTS)} | FAILED {out['checks_failed']} | ALL_OK={all_ok}\n")
    (HERE / "validation.log").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
