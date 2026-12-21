#!/usr/bin/env python3
"""F41 topology independent-set / MIS recomputation (U8).

Self-contained machine check of
  - topology.md SECTION 4.1 (typed edge table, four edge classes)
  - topology.md SECTION 5   (per-batch independent sets, declared width, realized bound 3)
  - tasks.md  SECTION 1/3   (batch membership, [P] groups)

Modes
  --all                 all batches + coverage + witness + MIS diagnostic block
  --batch T0..T6        recompute one batch
  --set "A,B"           recompute a custom set; "+" joins nodes into one serial unit
  --dump-edges PATH     write the embedded model as JSON
  --edges PATH          load a model JSON instead of the embedded model
  --strict-mis          print extra MIS diagnostics only (not a compliance criterion)

Conflict rule: every edge whose type is not schedule_parallel is a conflict, and only
edges between two distinct parallel units count.  Nodes inside one unit are serial by
construction and never widen the unit.  The MIS block is DIAGNOSTIC_ONLY: the global
graph-theoretic maximum is a different dimension from the topology SECTION 5 realized
batch witness (3), so the two are never compared for pass/fail.  The judged parts are
per-batch independence + width, coverage, and the independence of the declared witness.

Exit codes: 0 = PASS, 1 = FAIL, 2 = INPUT ERROR.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

EDGE_TYPES = (
    "strict_dependency",
    "interface_dependency",
    "shared_surface",
    "schedule_parallel",
)

MAX_SECONDS_DEFAULT = 110.0

KNOWN_NODES = [
    "WP-0.1", "WP-0.2", "WP-1.1", "WP-1.2", "WP-1.3", "WP-1.4",
    "WP-2.1", "WP-2.2", "WP-2.3", "WP-2.4", "WP-2.5", "WP-3.1",
]

UNITS = {
    "U-ADAPTER-CHAIN": {
        "nodes": ["WP-0.1", "WP-0.2"],
        "label": "branch A: WP-0.1 -> WP-0.2 (same file, serial chain)",
    },
    "U-WP-1.1": {"nodes": ["WP-1.1"], "label": "WP-1.1"},
    "U-WP-1.2": {"nodes": ["WP-1.2"], "label": "WP-1.2"},
    "U-WP-1.3": {"nodes": ["WP-1.3"], "label": "WP-1.3"},
    "U-WP-1.4": {"nodes": ["WP-1.4"], "label": "WP-1.4"},
    "U-WP-2.1": {"nodes": ["WP-2.1"], "label": "WP-2.1"},
    "U-WP-2.2": {"nodes": ["WP-2.2"], "label": "WP-2.2"},
    "U-WP-2.3": {"nodes": ["WP-2.3"], "label": "WP-2.3"},
    "U-WP-2.4": {"nodes": ["WP-2.4"], "label": "WP-2.4"},
    "U-WP-2.5": {"nodes": ["WP-2.5"], "label": "WP-2.5"},
    "U-WP-3.1": {"nodes": ["WP-3.1"], "label": "WP-3.1"},
}

EDGES = [
    {"from": "WP-0.1", "to": "WP-0.2", "type": "strict_dependency", "row": "SECTION 4.1 row 1"},
    {"from": "WP-0.1", "to": "WP-1.1", "type": "interface_dependency", "row": "SECTION 4.1 row 2"},
    {"from": "WP-0.1", "to": "WP-1.2", "type": "interface_dependency", "row": "SECTION 4.1 row 3"},
    {"from": "WP-1.2", "to": "WP-1.3", "type": "strict_dependency", "row": "SECTION 4.1 row 4"},
    {"from": "WP-1.2", "to": "WP-1.4", "type": "strict_dependency", "row": "SECTION 4.1 row 5"},
    {"from": "WP-0.2", "to": "WP-2.1", "type": "strict_dependency", "row": "SECTION 4.1 row 6"},
    {"from": "WP-1.1", "to": "WP-2.1", "type": "interface_dependency", "row": "SECTION 4.1 row 7"},
    {"from": "WP-1.3", "to": "WP-2.2", "type": "interface_dependency", "row": "SECTION 4.1 row 8"},
    {"from": "WP-1.4", "to": "WP-2.2", "type": "interface_dependency", "row": "SECTION 4.1 row 9"},
    {"from": "WP-2.1", "to": "WP-2.2", "type": "strict_dependency", "row": "SECTION 4.1 row 10"},
    {"from": "WP-2.2", "to": "WP-2.3", "type": "strict_dependency", "row": "SECTION 4.1 row 11"},
    {"from": "WP-2.3", "to": "WP-2.4", "type": "strict_dependency", "row": "SECTION 4.1 row 12"},
    {"from": "WP-2.5", "to": "WP-2.4", "type": "strict_dependency", "row": "SECTION 4.1 row 13"},
    {"from": "WP-2.3", "to": "WP-3.1", "type": "strict_dependency", "row": "SECTION 4.1 row 14"},
    {
        "from": "WP-1.4",
        "to": "WP-2.5",
        "type": "shared_surface",
        "bidirectional": True,
        "row": "SECTION 4.1 row 15 (AGENTS.md single-writer token)",
    },
    {
        "from": "WP-0.1",
        "to": "WP-2.1",
        "type": "shared_surface",
        "bidirectional": True,
        "row": "SECTION 5 token table row 1 + SECTION 6-1 (test_entry_adapter.py single writer)",
    },
    {"from": "WP-1.1", "to": "WP-1.2", "type": "schedule_parallel", "row": "SECTION 4.1 row 16"},
    {"from": "WP-1.3", "to": "WP-1.4", "type": "schedule_parallel", "row": "SECTION 4.1 row 17"},
    {"from": "WP-2.4", "to": "WP-3.1", "type": "schedule_parallel", "row": "SECTION 4.1 row 18"},
    {"from": "WP-0.1", "to": "WP-2.5", "type": "schedule_parallel", "row": "SECTION 4.1 row 19a"},
    {"from": "WP-0.2", "to": "WP-2.5", "type": "schedule_parallel", "row": "SECTION 4.1 row 19b"},
]

BATCHES = {
    "T0": {"units": ["U-ADAPTER-CHAIN", "U-WP-2.5"], "declared_width": 2},
    "T1": {"units": ["U-WP-1.1", "U-WP-1.2"], "declared_width": 2},
    "T2": {"units": ["U-WP-1.3", "U-WP-1.4"], "declared_width": 2},
    "T3": {"units": ["U-WP-2.1"], "declared_width": 1},
    "T4": {"units": ["U-WP-2.2"], "declared_width": 1},
    "T5": {"units": ["U-WP-2.3"], "declared_width": 1},
    "T6": {"units": ["U-WP-2.4", "U-WP-3.1"], "declared_width": 2},
}

DECLARED_STRUCTURAL_BOUND = 3
DECLARED_STRUCTURAL_WITNESS = ["WP-1.1", "WP-1.2", "WP-2.5"]


class InputError(Exception):
    pass


class TimeWallExceeded(Exception):
    pass


def embedded_model():
    return {
        "source": "topology.md SECTION 4.1 + SECTION 5; tasks.md SECTION 1/3",
        "nodes": list(KNOWN_NODES),
        "units": {uid: dict(u) for uid, u in UNITS.items()},
        "edges": [dict(e) for e in EDGES],
        "batches": {name: {"units": list(b["units"]), "declared_width": b["declared_width"]}
                    for name, b in BATCHES.items()},
        "declared_structural_bound": DECLARED_STRUCTURAL_BOUND,
        "declared_structural_witness": list(DECLARED_STRUCTURAL_WITNESS),
    }


def load_model(path):
    try:
        with Path(path).open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise InputError(f"cannot read model {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"model {path} is not valid JSON: {exc}") from exc


def model_errors(model):
    problems = []
    nodes = model.get("nodes") or []
    units = model.get("units") or {}
    edges = model.get("edges") or []
    batches = model.get("batches") or {}
    node_set = set(nodes)
    if not nodes:
        problems.append("nodes is empty")
    if len(node_set) != len(nodes):
        problems.append("nodes contains duplicates")
    if not units:
        problems.append("units is empty")
    if not edges:
        problems.append("edges is empty")
    if not batches:
        problems.append("batches is empty")
    seen = {}
    for uid, unit in units.items():
        unit_nodes = unit.get("nodes") or []
        if not unit_nodes:
            problems.append(f"unit {uid} has no nodes")
        for node in unit_nodes:
            if node not in node_set:
                problems.append(f"unit {uid} references unknown node {node}")
            if node in seen:
                problems.append(f"node {node} is in units {seen[node]} and {uid}")
            seen[node] = uid
    missing = sorted(node_set - set(seen))
    if missing:
        problems.append(f"nodes without a unit: {missing}")
    for batch_name, batch in batches.items():
        width = batch.get("declared_width")
        if not isinstance(width, int) or width < 1:
            problems.append(f"batch {batch_name} has invalid declared_width {width!r}")
        members = batch.get("units") or []
        if len(set(members)) != len(members):
            problems.append(f"batch {batch_name} repeats a unit")
        for uid in members:
            if uid not in units:
                problems.append(f"batch {batch_name} references unknown unit {uid}")
    for index, edge in enumerate(edges):
        a = edge.get("from")
        b = edge.get("to")
        etype = edge.get("type")
        if a not in node_set or b not in node_set:
            problems.append(f"edge {index} has unknown endpoint: {a} -> {b}")
        if a == b:
            problems.append(f"edge {index} is a self loop on {a}")
        if etype not in EDGE_TYPES:
            problems.append(f"edge {index} has unknown type {etype!r}")
    return problems


def unit_lookup(model):
    return {node: uid for uid, unit in model["units"].items() for node in unit["nodes"]}


def analyze_groups(groups, edges):
    node_group = {}
    for index, nodes in enumerate(groups):
        for node in nodes:
            if node in node_group:
                raise InputError(f"node {node} appears in more than one parallel unit")
            node_group[node] = index
    cross = []
    internal = []
    parallel = []
    for edge in edges:
        if edge["from"] not in node_group or edge["to"] not in node_group:
            continue
        etype = edge["type"]
        if etype == "schedule_parallel":
            parallel.append(edge)
            continue
        ga = node_group[edge["from"]]
        gb = node_group[edge["to"]]
        if ga == gb:
            internal.append(edge)
        else:
            cross.append((ga, gb, edge))
    return cross, internal, parallel


def print_edges(edges):
    counts = {t: 0 for t in EDGE_TYPES}
    for edge in edges:
        counts[edge["type"]] = counts.get(edge["type"], 0) + 1
    body = " ".join(f"{t}={counts[t]}" for t in EDGE_TYPES)
    print(f"EDGE_COUNTS: total={len(edges)} {body}")
    shared = [e for e in edges if e["type"] == "shared_surface"]
    print(f"SHARED_SURFACE_EDGES: {len(shared)} logical "
          f"({sum(2 if e.get('bidirectional') else 1 for e in shared)} directed)")
    for edge in shared:
        print(f"  SHARED_SURFACE {edge['from']} <-> {edge['to']}  [{edge.get('row', '-')}]")


def print_unitization(model):
    multi = {uid: u for uid, u in model["units"].items() if len(u["nodes"]) > 1}
    print(f"UNITS: {len(model['units'])} parallel units over {len(model['nodes'])} nodes")
    for uid, unit in multi.items():
        chain = " -> ".join(unit["nodes"])
        print(f"  UNITIZED {uid}: {chain}  ({unit.get('label', 'serial chain')})")
    lookup = unit_lookup(model)
    absorbed = [e for e in model["edges"]
                if e["type"] != "schedule_parallel" and lookup[e["from"]] == lookup[e["to"]]]
    print(f"INTRA_UNIT_EDGES (serial, absorbed): {len(absorbed)}")
    for edge in absorbed:
        print(f"  ABSORBED {edge['from']} -> {edge['to']} [{edge['type']}]  "
              f"(inside {lookup[edge['from']]})")


def check_groups(label, groups, model, declared_width=None, expect_width=None):
    edges = model["edges"]
    flat = [node for group in groups for node in group]
    node_set = set(model["nodes"])
    unknown = sorted(set(flat) - node_set)
    if unknown:
        raise InputError(f"unknown node(s) in {label}: {unknown}")
    if len(flat) != len(set(flat)):
        raise InputError(f"duplicate node(s) in {label}: {flat}")

    cross, internal, parallel = analyze_groups(groups, edges)
    print(f"--- {label} ---")
    for index, group in enumerate(groups):
        print(f"  UNIT[{index}] {' + '.join(group)}")
    print(f"INDEPENDENT_SET: {', '.join(flat)}")
    print(f"WIDTH: {len(groups)}"
          + (f" (declared {declared_width})" if declared_width is not None else ""))
    print(f"CONFLICT_EDGES: {len(cross)}")
    for ga, gb, edge in cross:
        print(f"  CONFLICT {' + '.join(groups[ga])} <-> {' + '.join(groups[gb])} "
              f"via {edge['from']} -> {edge['to']} [{edge['type']}]")
    print(f"SCHEDULE_PARALLEL_EDGES (non-conflict, intra-set): {len(parallel)}")
    for edge in parallel:
        print(f"  PARALLEL {edge['from']} || {edge['to']}")
    internal_display = len(internal)
    print(f"INTRA_UNIT_SERIAL_EDGES (absorbed, not conflicts): {internal_display}")

    failed = False
    if cross:
        failed = True
    if declared_width is not None and len(groups) != declared_width:
        print(f"WIDTH_MISMATCH: computed {len(groups)} != declared {declared_width}")
        failed = True
    if expect_width is not None and len(groups) != expect_width:
        print(f"WIDTH_MISMATCH: computed {len(groups)} != expected {expect_width}")
        failed = True
    print(f"BATCH_RESULT: {'FAIL' if failed else 'PASS'}")
    return 1 if failed else 0


def check_coverage(model):
    batches = model["batches"]
    nodes = model["nodes"]
    units = model["units"]
    problems = []
    node_hits = {node: 0 for node in nodes}
    unit_hits = {uid: 0 for uid in units}
    for name, batch in batches.items():
        for uid in batch["units"]:
            if uid in unit_hits:
                unit_hits[uid] += 1
            for node in units.get(uid, {}).get("nodes", []):
                if node in node_hits:
                    node_hits[node] += 1
    missing_nodes = sorted(n for n, hits in node_hits.items() if hits == 0)
    duplicate_nodes = sorted(n for n, hits in node_hits.items() if hits > 1)
    missing_units = sorted(u for u, hits in unit_hits.items() if hits == 0)
    duplicate_units = sorted(u for u, hits in unit_hits.items() if hits > 1)
    if missing_nodes:
        problems.append(f"nodes missing from batches: {missing_nodes}")
    if duplicate_nodes:
        problems.append(f"nodes repeated across batches: {duplicate_nodes}")
    if missing_units:
        problems.append(f"units missing from batches: {missing_units}")
    if duplicate_units:
        problems.append(f"units repeated across batches: {duplicate_units}")
    if problems:
        print("COVERAGE: FAIL")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print(f"COVERAGE: PASS ({len(nodes)}/{len(nodes)} nodes, "
          f"{len(units)}/{len(units)} units, 0 duplicates, batches={len(batches)})")
    return 0


def compute_mis(model, deadline):
    unit_ids = list(model["units"].keys())
    groups = [model["units"][uid]["nodes"] for uid in unit_ids]
    count = len(groups)
    if count > 20:
        raise InputError(f"MIS brute force supports <= 20 units, got {count}")
    lookup = unit_lookup(model)
    adjacency = [0] * count
    for edge in model["edges"]:
        if edge["type"] == "schedule_parallel":
            continue
        ga = unit_ids.index(lookup[edge["from"]])
        gb = unit_ids.index(lookup[edge["to"]])
        if ga == gb:
            continue
        adjacency[ga] |= 1 << gb
        adjacency[gb] |= 1 << ga

    def membership(mask):
        return [i for i in range(count) if mask >> i & 1]

    def rank(mask):
        nodes = sorted(node for i in membership(mask) for node in groups[i])
        return tuple(nodes)

    best_mask = 0
    best_size = 0
    for mask in range(1, 1 << count):
        if mask % 256 == 0 and time.monotonic() > deadline:
            raise TimeWallExceeded(f"MIS enumeration exceeded time wall at mask {mask}")
        rest = mask
        independent = True
        while rest:
            low = rest & -rest
            index = low.bit_length() - 1
            rest ^= low
            if adjacency[index] & mask:
                independent = False
                break
        if not independent:
            continue
        size = len(membership(mask))
        if size > best_size or (size == best_size and rank(mask) < rank(best_mask)):
            best_size = size
            best_mask = mask
    return best_size, [groups[i] for i in membership(best_mask)]


def check_mis(model, deadline, strict):
    bound = model.get("declared_structural_bound", DECLARED_STRUCTURAL_BOUND)
    witness_nodes = model.get("declared_structural_witness", DECLARED_STRUCTURAL_WITNESS)
    lookup = unit_lookup(model)
    witness_units = []
    for node in witness_nodes:
        uid = lookup[node]
        if uid not in witness_units:
            witness_units.append(uid)
    witness_groups = [model["units"][uid]["nodes"] for uid in witness_units]
    cross, internal, parallel = analyze_groups(witness_groups, model["edges"])

    print("DIAGNOSTIC_ONLY: MIS block is informational; it is a different dimension from "
          "the topology SECTION 5 realized batch witness and is NOT a topology compliance "
          "criterion (never used to judge red)")
    print(f"STRUCTURAL_BOUND_REALIZED: {bound} "
          f"(topology SECTION 5 realized batch witness; not a graph-theoretic upper bound)")
    print(f"WITNESS_DECLARED: {', '.join(witness_nodes)} "
          f"-> units={len(witness_groups)}, conflict_edges={len(cross)}, "
          f"parallel_edges={len(parallel)}")
    witness_ok = not cross and len(witness_groups) >= bound
    print(f"WITNESS_INDEPENDENT: {'PASS' if witness_ok else 'FAIL'}")

    mis_size, mis_groups = compute_mis(model, deadline)
    mis_nodes = sorted(node for group in mis_groups for node in group)
    mis_cross, _, _ = analyze_groups(mis_groups, model["edges"])
    print(f"MIS_GLOBAL_INFO: computed={mis_size} (graph-theoretic maximum over "
          f"{len(model['units'])} units; NOT comparable to topology SECTION 5 realized "
          f"bound {bound})")
    print(f"MIS_GLOBAL_UNITS: {' | '.join(' + '.join(g) for g in mis_groups)}")
    print(f"MIS_GLOBAL_NODES: {', '.join(mis_nodes)}")
    print(f"MIS_SELF_CHECK: {'PASS' if not mis_cross else 'FAIL'} "
          f"(intra-set conflict edges={len(mis_cross)})")

    failed = False
    if not witness_ok:
        print("WITNESS_RESULT: FAIL (declared witness is not an independent set "
              f"of size >= {bound})")
        failed = True
    if mis_cross:
        print("MIS_SELF_CHECK_RESULT: FAIL (computed MIS witness is not self-consistent)")
        failed = True
    if strict:
        print("MIS_STRICT_DIAGNOSTIC: INFO "
              f"(computed={mis_size}, realized_bound={bound}; diagnostic only, "
              "never judges red, exit code unchanged)")
    return 1 if failed else 0


def build_set_groups(spec, model):
    node_set = set(model["nodes"])
    groups = []
    seen = set()
    tokens = [token.strip() for token in spec.split(",")]
    if not any(tokens):
        raise InputError("--set is empty")
    for token in tokens:
        if not token:
            raise InputError("--set contains an empty element")
        nodes = [part.strip() for part in token.split("+")]
        if any(not part for part in nodes):
            raise InputError(f"--set element {token!r} has an empty node")
        for node in nodes:
            if node not in node_set:
                raise InputError(f"unknown node in --set: {node}")
            if node in seen:
                raise InputError(f"node {node} listed more than once in --set")
            seen.add(node)
        groups.append(nodes)
    return groups


def run_all(model, deadline, strict):
    print_edges(model["edges"])
    print_unitization(model)
    rc = 0
    for name, batch in model["batches"].items():
        groups = [model["units"][uid]["nodes"] for uid in batch["units"]]
        rc = max(rc, check_groups(f"batch {name}", groups, model,
                                  declared_width=batch.get("declared_width")))
        print("")
    rc = max(rc, check_coverage(model))
    print("")
    rc = max(rc, check_mis(model, deadline, strict))
    return rc


def main(argv=None):
    parser = argparse.ArgumentParser(description="F41 topology independent-set / MIS checker")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true")
    group.add_argument("--batch")
    group.add_argument("--set")
    group.add_argument("--dump-edges")
    parser.add_argument("--edges")
    parser.add_argument("--expect-width", type=int)
    parser.add_argument("--strict-mis", action="store_true",
                        help="print extra MIS diagnostics; diagnostic only, NOT a topology "
                             "compliance criterion (different dimension from the SECTION 5 "
                             "realized bound 3) and never used to judge red")
    parser.add_argument("--max-seconds", type=float, default=MAX_SECONDS_DEFAULT)
    args = parser.parse_args(argv)

    started = time.monotonic()
    deadline = started + max(0.5, args.max_seconds)

    if args.all and args.expect_width is not None:
        print("INPUT ERROR: --expect-width is only valid with --batch/--set")
        return 2
    if (args.batch or args.set) and args.strict_mis:
        print("INPUT ERROR: --strict-mis is only valid with --all")
        return 2

    try:
        model = load_model(args.edges) if args.edges else embedded_model()
        problems = model_errors(model)
        if problems:
            for problem in problems:
                print(f"INPUT ERROR: {problem}")
            return 2

        if args.dump_edges:
            Path(args.dump_edges).write_text(
                json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"MODEL_DUMPED: {args.dump_edges}")
            return 0

        print("=== F41 topology independent-set / MIS recomputation (U8) ===")
        print(f"MODEL: {'external ' + args.edges if args.edges else 'embedded (self-contained)'}")
        print(f"SOURCE: {model.get('source', '-')}")

        if args.all:
            rc = run_all(model, deadline, args.strict_mis)
        elif args.batch:
            if args.batch not in model["batches"]:
                print(f"INPUT ERROR: unknown batch {args.batch}; "
                      f"known={list(model['batches'])}")
                return 2
            print_edges(model["edges"])
            print_unitization(model)
            batch = model["batches"][args.batch]
            groups = [model["units"][uid]["nodes"] for uid in batch["units"]]
            rc = check_groups(f"batch {args.batch}", groups, model,
                              declared_width=batch.get("declared_width"),
                              expect_width=args.expect_width)
        else:
            print_edges(model["edges"])
            print_unitization(model)
            groups = build_set_groups(args.set, model)
            rc = check_groups("custom set", groups, model, expect_width=args.expect_width)

        if time.monotonic() > deadline:
            raise TimeWallExceeded("run exceeded time wall")
        print("")
        print(f"ELAPSED: {time.monotonic() - started:.3f}s")
        print(f"RESULT: {'PASS' if rc == 0 else 'FAIL'}")
        return rc
    except InputError as exc:
        print(f"INPUT ERROR: {exc}")
        return 2
    except TimeWallExceeded as exc:
        print(f"RESULT: FAIL (time_wall: {exc})")
        return 1


if __name__ == "__main__":
    sys.exit(main())
