#!/usr/bin/env python3
"""f39 graph checker.

Checks:
  --batch NAME       independent set for one batch
  --set A,B          independent set for a custom set
  --all              all batches + strict order + node coverage
  --check-order      strict-order partial order + node coverage

Exit code: 0 = PASS, 1 = FAIL, 2 = input error.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_edges(path):
    with Path(path).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def known_nodes(data):
    return set(data["nodes"]) | set(data.get("external_nodes", []))


def check_set(name, members, data):
    known = known_nodes(data)
    s = set(members)
    unknown = sorted(s - known)
    if unknown:
        print(f"INPUT ERROR: unknown nodes in {name}: {unknown}")
        return 2
    conflicts = [(a, b) for a, b in data["conflict_edges"] if a in s and b in s]
    iface = [(a, b) for a, b in data.get("interface_dependencies", []) if a in s and b in s]
    print(f"BATCH {name}: {sorted(s)}")
    print(f"CONFLICT_EDGES: {len(conflicts)}")
    for a, b in conflicts:
        print(f"  CONFLICT {a} <-> {b}")
    print(f"INTERFACE_DEPENDENCIES (non-conflict, shape frozen at W0): {len(iface)}")
    for a, b in iface:
        print(f"  IFACE {a} -> {b}")
    if conflicts:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


def check_coverage(data):
    nodes = set(data["nodes"])
    external = set(data.get("external_nodes", []))
    batch_nodes = set()
    for members in data["batches"].values():
        batch_nodes.update(members)
    problems = []
    if nodes - batch_nodes:
        problems.append(f"nodes not in any batch: {sorted(nodes - batch_nodes)}")
    if batch_nodes - nodes:
        problems.append(f"batch nodes not declared: {sorted(batch_nodes - nodes)}")
    overlap = nodes & external
    if overlap:
        problems.append(f"nodes also external: {sorted(overlap)}")
    for edge in data["conflict_edges"] + data.get("strict_order", []):
        for n in edge:
            if n not in nodes | external:
                problems.append(f"edge endpoint not declared: {n}")
    if problems:
        print("COVERAGE: FAIL")
        for p in problems:
            print("  " + p)
        return 1
    print("COVERAGE: PASS")
    return 0


def check_order(data):
    rc = check_coverage(data)
    if rc != 0:
        return rc
    batch_index = {}
    for idx, members in enumerate(data["batches"].values()):
        for n in members:
            if n not in batch_index:
                batch_index[n] = idx
    bad = []
    for a, b in data.get("strict_order", []):
        ia = batch_index.get(a)
        ib = batch_index.get(b)
        if ia is None or ib is None:
            bad.append((a, b, "missing batch index"))
        elif ia >= ib:
            bad.append((a, b, f"batch {ia} !< {ib}"))
    print(f"STRICT_ORDER: {len(data.get('strict_order', []))} edges")
    for a, b, reason in bad:
        print(f"  ORDER FAIL {a} -> {b}: {reason}")
    if bad:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch")
    parser.add_argument("--set")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--check-order", action="store_true")
    parser.add_argument("--edges", default=str(HERE / "edges.json"))
    args = parser.parse_args()

    data = load_edges(args.edges)
    if args.all:
        rc = 0
        for name, members in data["batches"].items():
            rc = max(rc, check_set(name, members, data))
            print("-")
        rc = max(rc, check_order(data))
        return rc
    if args.check_order:
        return check_order(data)
    if args.batch:
        if args.batch not in data["batches"]:
            print(f"INPUT ERROR: unknown batch {args.batch}")
            return 2
        return check_set(args.batch, data["batches"][args.batch], data)
    if args.set:
        members = [x.strip() for x in args.set.split(",") if x.strip()]
        return check_set("custom", members, data)
    print("INPUT ERROR: choose --batch/--set/--all/--check-order")
    return 2


if __name__ == "__main__":
    sys.exit(main())
