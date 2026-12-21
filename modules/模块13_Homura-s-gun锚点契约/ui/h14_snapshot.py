#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Product-side real-practice snapshot producer (G-5).

Builds a `hsg-ui-snapshot/v1` from a directory of `anchor/v1` markdown documents
(default: the H-14 corpus) so the bundled @eureka/hsg-ui can render real
practice anchors without any cherry host change.

Design notes
------------
* Self-contained: stdlib only, no import from test_reports/** at import time.
* Paths are parameters; nothing is hardcoded to the product runtime.
* The output is a *staging artifact* until the host wiring handoff (G-1/G-2)
  is implemented by the integration leaf.
* Contract mirror: `assert_snapshot()` mirrors
  `ui/react/src/snapshot.ts::assertSnapshot` (L156-210). It is a proxy, not a
  substitute for a browser render.

Usage
-----
    python h14_snapshot.py --selfcheck
    python h14_snapshot.py --red
    python h14_snapshot.py --documents-dir <dir> --out <file>
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DEFAULT_DOCS = REPO / "modules" / "模块13_Homura-s-gun锚点契约" / "ui" / "fixtures" / "hsg" / "h14" / "documents"
DEFAULT_OUT = REPO / "evidence" / "tasks" / "f37" / "hsg" / "ui" / "snapshots" / "h14_live_snapshot.json"

SCOPE = "f37/homura-s-gun"
VIEWS = ("constellation", "task", "evidence", "time", "responsibility")
BLOCK = re.compile(r"```anchor\r?\n(.*?)\r?\n```", re.S)
TZ = timezone(timedelta(hours=8))
SCHEMA = "hsg-ui-snapshot/v1"


class SnapshotContractError(AssertionError):
    """Mirror of ui/react/src/snapshot.ts::SnapshotContractError."""


def now() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# parsing
# --------------------------------------------------------------------------
def load_claims(doc_dir: Path) -> list[dict]:
    if not doc_dir.is_dir():
        raise SystemExit(f"documents dir not found: {doc_dir}")
    rows = []
    for path in sorted(doc_dir.glob("*.md")):
        match = BLOCK.search(path.read_text(encoding="utf-8"))
        if not match:
            raise SystemExit(f"no ```anchor block in {path.name}")
        obj = json.loads(match.group(1))
        claims = obj.get("claims") or []
        if len(claims) != 1:
            raise SystemExit(f"{path.name}: expected 1 claim, got {len(claims)}")
        if obj.get("schema") != "anchor/v1":
            raise SystemExit(f"{path.name}: schema != anchor/v1")
        rows.append({"claim": claims[0], "doc": path.name, "scope": obj.get("scope")})
    if not rows:
        raise SystemExit(f"no documents in {doc_dir}")
    return rows


# --------------------------------------------------------------------------
# projection
# --------------------------------------------------------------------------
def _node(nid: str, kind: str, label: str, **extra) -> dict:
    node = {"id": nid, "kind": kind, "label": label}
    node.update({k: v for k, v in extra.items() if v is not None})
    return node


def _edge(source: str, target: str, kind: str) -> dict:
    return {"source": source, "target": target, "kind": kind}


def _graph(kind: str, nodes: list[dict], edges: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for node in nodes:
        counts[node["kind"]] = counts.get(node["kind"], 0) + 1
    return {
        "view": kind,
        "scope": SCOPE,
        "scope_known": True,
        "depth": 2,
        "nodes": nodes,
        "edges": edges,
        "root": None,
        "omitted": 0,
        "note": "全部对象已展开（H-14 真实 task 锚点语料）",
        "node_count": len(nodes),
        "edge_count": len(edges),
        "counts_by_kind": counts,
    }


def cluster_key(claim: dict) -> str:
    return f"{SCOPE}::{claim['claim_type']}"


def build_views(rows: list[dict]) -> dict:
    clusters = sorted({cluster_key(r["claim"]) for r in rows})
    anchors = [r["claim"]["id"] for r in rows]
    views = {}

    nodes = [_node(c, "cluster", c.split("::")[1],
                   attributes={"members": sum(1 for r in rows if cluster_key(r["claim"]) == c)})
             for c in clusters]
    nodes += [_node(a, "anchor", a.split(".")[-1], state={"status": r["claim"]["status"]})
              for a, r in zip(anchors, rows)]
    edges = [_edge(cluster_key(r["claim"]), r["claim"]["id"], "part_of") for r in rows]
    views["constellation"] = _graph("constellation", nodes, edges)

    nodes = [_node(SCOPE, "scope", SCOPE)]
    nodes += [_node(c, "cluster", c.split("::")[1]) for c in clusters]
    nodes += [_node(a, "anchor", a.split(".")[-1]) for a in anchors]
    edges = [_edge(SCOPE, c, "applies_to") for c in clusters]
    edges += [_edge(cluster_key(r["claim"]), r["claim"]["id"], "part_of") for r in rows]
    views["task"] = _graph("task", nodes, edges)

    nodes = [_node(a, "anchor", a.split(".")[-1]) for a in anchors]
    edges = []
    seen: dict[str, str] = {}
    for r in rows:
        for ev in r["claim"]["evidence"]:
            ref = ev["ref"]
            eid = "ev:" + sha256(ref)[7:19]
            if ref not in seen:
                seen[ref] = eid
                nodes.append(_node(eid, "evidence", ref,
                                   attributes={"hash": ev["hash"], "evidence_kind": ev["kind"]}))
            edges.append(_edge(r["claim"]["id"], eid, "evidenced_by"))
    views["evidence"] = _graph("evidence", nodes, edges)

    months: dict[str, list[str]] = {}
    for r in rows:
        months.setdefault(r["claim"]["asserted_at"][:7], []).append(r["claim"]["id"])
    nodes = [_node(f"month:{m}", "time_bucket", m) for m in sorted(months)]
    nodes += [_node(a, "anchor", a.split(".")[-1]) for a in anchors]
    edges = [_edge(f"month:{r['claim']['asserted_at'][:7]}", r["claim"]["id"], "part_of") for r in rows]
    views["time"] = _graph("time", nodes, edges)

    owners = sorted({r["claim"]["authority"]["actor"] for r in rows})
    nodes = [_node(f"authority:{o}", "owner", o) for o in owners]
    nodes += [_node(a, "anchor", a.split(".")[-1], owner=r["claim"]["authority"]["actor"])
              for a, r in zip(anchors, rows)]
    edges = [_edge(f"authority:{r['claim']['authority']['actor']}", r["claim"]["id"], "owned_by")
             for r in rows]
    views["responsibility"] = _graph("responsibility", nodes, edges)
    return views


def build_snapshot(rows: list[dict]) -> dict:
    views = build_views(rows)
    root = sha256("".join(f"{r['claim']['id']}\t{r['claim']['body_hash']}\n"
                          for r in sorted(rows, key=lambda x: x["claim"]["id"])))
    for view in views.values():
        view["root"] = root
    closure = sum(1 for r in rows if r["claim"]["claim_type"] == "closure")
    evidence = len(rows) - closure
    return {
        "schema": SCHEMA,
        "source": "live",
        "generated_at": now(),
        "seq": 0,
        "counts": {"active": len(rows), "archived": 0, "total": len(rows)},
        "views": views,
        "push": {
            "boundary": "session_start",
            "at": now(),
            "ok": True,
            "status": "ok",
            "lines": [f"OK · 活跃锚点 {len(rows)}（closure {closure} / evidence {evidence}）"],
            "items": [],
            "remaining": 0,
            "root": root,
            "meaning": f"当前活跃锚点集共 {len(rows)} 条，无冲突/无未决阻断。",
            "action": "无需额外动作；如需审查真实语料，打开 H-14 文档或五视图。",
            "line_count": 1,
            "total_clusters": len({cluster_key(r["claim"]) for r in rows}),
            "total_leaves": len(rows),
        },
        "provenance": {
            "producer": "modules/模块13_Homura-s-Gun锚点契约/ui/h14_snapshot.py",
            "corpus": "anchor/v1 documents (real task anchors)",
            "documents": len(rows),
            "note": "real-practice corpus; not legacy; additive field outside HsgUiSnapshot TS type",
        },
    }


# --------------------------------------------------------------------------
# contract mirror (ui/react/src/snapshot.ts::assertSnapshot L156-210)
# --------------------------------------------------------------------------
def assert_snapshot(value) -> None:
    if not isinstance(value, dict):
        raise SnapshotContractError("snapshot must be an object")
    if value.get("schema") != SCHEMA:
        raise SnapshotContractError(f"snapshot.schema must be {SCHEMA!r}")
    if value.get("source") not in ("live", "archive"):
        raise SnapshotContractError("snapshot.source must be 'live' or 'archive'")
    if not isinstance(value.get("generated_at"), str) or not value["generated_at"]:
        raise SnapshotContractError("snapshot.generated_at must be a non-empty ISO-8601 string")
    if not isinstance(value.get("seq"), (int, float)) or isinstance(value.get("seq"), bool):
        raise SnapshotContractError("snapshot.seq must be a number")
    counts = value.get("counts")
    if not isinstance(counts, dict):
        raise SnapshotContractError("snapshot.counts must be an object")
    for field in ("active", "archived", "total"):
        number = counts.get(field)
        if not isinstance(number, (int, float)) or isinstance(number, bool) or number < 0:
            raise SnapshotContractError(f"snapshot.counts.{field} must be a non-negative number")
    if counts["active"] + counts["archived"] != counts["total"]:
        raise SnapshotContractError("snapshot.counts must satisfy active + archived = total")
    views = value.get("views")
    if not isinstance(views, dict):
        raise SnapshotContractError("snapshot.views must be an object")
    for kind in VIEWS:
        if not isinstance(views.get(kind), dict):
            raise SnapshotContractError(f"snapshot.views.{kind} is missing")
    push = value.get("push")
    if not isinstance(push, dict):
        raise SnapshotContractError("snapshot.push must be an object")
    if not isinstance(push.get("ok"), bool) or not isinstance(push.get("status"), str):
        raise SnapshotContractError("snapshot.push.ok/status are required")
    if counts["active"] == 0 and not isinstance(value.get("archive"), dict):
        raise SnapshotContractError("snapshot.archive is required when counts.active = 0")


# --------------------------------------------------------------------------
# checks
# --------------------------------------------------------------------------
def selfcheck(snapshot: dict, rows: list[dict]) -> dict:
    checks = []

    def add(name: str, ok: bool, **extra) -> None:
        checks.append({"case": name, "ok": bool(ok), **extra})

    try:
        assert_snapshot(snapshot)
        add("mirror_assertSnapshot", True)
    except SnapshotContractError as exc:
        add("mirror_assertSnapshot", False, error=str(exc))

    for kind in VIEWS:
        graph = snapshot["views"][kind]
        shape = isinstance(graph.get("nodes"), list) and isinstance(graph.get("edges"), list)
        counted = graph.get("node_count") == len(graph["nodes"]) and graph.get("edge_count") == len(graph["edges"])
        add(f"view_{kind}", shape and counted, nodes=len(graph["nodes"]), edges=len(graph["edges"]))

    add("counts_active_eq_documents", snapshot["counts"]["active"] == len(rows), active=snapshot["counts"]["active"])
    add("claim_ids_unique", len({r["claim"]["id"] for r in rows}) == len(rows))
    add("no_legacy_ids", not any(n["id"].startswith("legacy.")
                                 for g in snapshot["views"].values() for n in g["nodes"]))
    ok = all(c["ok"] for c in checks)
    return {"checks": checks, "ok": ok}


def red_first(snapshot: dict) -> dict:
    cases = {}

    mutated = copy.deepcopy(snapshot)
    mutated["counts"] = {"active": 0, "archived": 0, "total": 0}
    mutated.pop("archive", None)
    try:
        assert_snapshot(mutated)
        cases["RED_active0_without_archive"] = False
    except SnapshotContractError:
        cases["RED_active0_without_archive"] = True

    mutated = copy.deepcopy(snapshot)
    mutated["views"].pop("responsibility", None)
    try:
        assert_snapshot(mutated)
        cases["RED_missing_view"] = False
    except SnapshotContractError:
        cases["RED_missing_view"] = True

    mutated = copy.deepcopy(snapshot)
    mutated["counts"]["total"] += 1
    try:
        assert_snapshot(mutated)
        cases["RED_counts_sum"] = False
    except SnapshotContractError:
        cases["RED_counts_sum"] = True

    mutated = copy.deepcopy(snapshot)
    mutated["push"]["ok"] = "yes"
    try:
        assert_snapshot(mutated)
        cases["RED_push_ok_type"] = False
    except SnapshotContractError:
        cases["RED_push_ok_type"] = True

    ok = all(cases.values())
    return {"cases": cases, "red_nonvacuous": ok}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="G-5 real-practice hsg-ui-snapshot producer")
    parser.add_argument("--documents-dir", default=str(DEFAULT_DOCS))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--selfcheck", action="store_true", help="build + mirror checks + red battery, no write")
    parser.add_argument("--red", action="store_true", help="red battery only")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    rows = load_claims(Path(args.documents_dir))
    snapshot = build_snapshot(rows)

    if args.red or args.selfcheck:
        mirror = selfcheck(snapshot, rows)
        red = red_first(snapshot)
        payload = {
            "producer": "ui/h14_snapshot.py",
            "documents": len(rows),
            "counts": snapshot["counts"],
            "views": {k: {"nodes": v["node_count"], "edges": v["edge_count"]} for k, v in snapshot["views"].items()},
            "selfcheck_ok": mirror["ok"],
            "red": red,
            "verdict": "PASS" if mirror["ok"] and red["red_nonvacuous"] else "FAIL",
        }
        if not args.quiet:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if payload["verdict"] == "PASS" else 1

    assert_snapshot(snapshot)
    if args.no_write:
        if not args.quiet:
            print(json.dumps({"counts": snapshot["counts"], "wrote": []}, ensure_ascii=False, indent=2))
        return 0
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")
    if not args.quiet:
        print(json.dumps({
            "status": "OK",
            "schema": snapshot["schema"],
            "counts": snapshot["counts"],
            "views": {k: {"nodes": v["node_count"], "edges": v["edge_count"]} for k, v in snapshot["views"].items()},
            "wrote": [str(out)],
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
