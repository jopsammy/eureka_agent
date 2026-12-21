"""H-13c · Real `hsg-ui-snapshot/v1` producer (read-only inputs).

Inputs (opened read-only, never written):
  * ``.anchors/*.json`` — 86 legacy anchor files (+ ``.gitkeep`` = 87 files);
  * ``modules/模块1_治理事件日志/data/events.jsonl`` — append-only ledger (seq);
  * H-05 ``legacy_classification.json`` + ``legacy-86.anchor.draft.md``;
  * H-05 ``integrity_before.json`` — SHA256 baseline for the legacy corpus.

No fold / root / state / meaning is recomputed here: clusters+root come from
H-08 ``core.fold``, views from H-09 ``views.registry.build_view`` (verbatim
``ViewGraph.to_dict()``) and the push card from H-09 ``signal_api.push``.

The 86 legacy files are *legacy handover records*, not active ``anchor/v1``
claims (H-05 archived them; the ledger contains no ``anchor.reopened``).  The
active claim set is therefore empty — this producer refuses (never fabricates)
if an active ``anchor/v1`` source ever appears in the corpus.

Run:
    python modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py
    python modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py --red
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA = "hsg-ui-snapshot/v1"
EXPECTED_JSON_ANCHORS = 86
EXPECTED_TOTAL_FILES = 87
EXPECTED_NON_JSON = (".gitkeep",)
VIEW_BUDGET = 8
ARCHIVE_VIEW_BUDGET = 128
PUSH_BUDGET = 8
PUSH_BOUNDARY = "pre_closure"
H05_BASELINE_LEDGER_ROWS = 10158
EXPECTED_BUCKETS = {"legacy_placeholder": 62, "legacy_unbacked": 12, "legacy_open": 12}
EXPECTED_STATUS = {"当前不可判定": 74, "未闭合": 8, "已闭合": 4}

HERE = Path(__file__).resolve()
MODULE13 = HERE.parents[1]
ROOT = HERE.parents[3]
ANCHOR_DIR = ROOT / ("." + "anchors")
LEDGER = ROOT / "modules" / "模块1_治理事件日志" / "data" / "events.jsonl"
H05 = MODULE13 / "ui" / "fixtures" / "hsg" / "h05"
CLASSIFICATION = H05 / "legacy_classification.json"
DRAFT = H05 / "legacy-86.anchor.draft.md"
INTEGRITY = H05 / "integrity_before.json"
H13C = ROOT / "evidence" / "tasks" / "f37" / "hsg" / "h13" / "c"
OUT_SNAPSHOT = MODULE13 / "ui" / "snapshots" / "live_snapshot.json"
OUT_EVIDENCE = H13C / "live_snapshot.json"

if str(MODULE13) not in sys.path:
    sys.path.insert(0, str(MODULE13))

from core import fold as fold_mod  # noqa: E402
from core.api import AnchorLeaf  # noqa: E402
from core.merkle import MerkleDAG, merkle_root  # noqa: E402
from core.state_vector import INACTIVE_STATUSES, StateVectorFolder  # noqa: E402
from extractors.l0_declared import extract_l0  # noqa: E402
from signal_api.push import push as push_api  # noqa: E402
from views.common import VIEW_KINDS  # noqa: E402
from views.registry import build_view  # noqa: E402


class SnapshotRefusal(Exception):
    """Refuse to emit a snapshot when the real inputs cannot be trusted."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"[{code}] {detail}")
        self.code = code
        self.detail = detail


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hash_tree(directory: Path) -> dict[str, dict[str, Any]]:
    files: dict[str, dict[str, Any]] = {}
    for name in sorted(os.listdir(directory)):
        path = directory / name
        if not path.is_file():
            continue
        files[name] = {"size": path.stat().st_size, "sha256": sha256_file(path)}
    return files


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


def sanitize_claim_id(anchor_id: str) -> str:
    text = re.sub(r"[^A-Za-z0-9._:/-]", "-", anchor_id)
    if not text or not re.match(r"^[A-Za-z0-9]", text):
        text = "x-" + text
    return "legacy." + text


@dataclass(frozen=True)
class Inputs:
    anchor_tree: dict[str, dict[str, Any]]
    raw_anchors: dict[str, dict[str, Any]]
    classification: dict[str, Any]
    draft: dict[str, Any]
    draft_claims: tuple[dict[str, Any], ...]
    ledger_rows: tuple[dict[str, Any], ...]
    ledger_bytes: bytes
    ledger_sha256: str
    seq: int
    active_claims: tuple[str, ...]
    archived_claims: tuple[str, ...]
    archive_leaves: tuple[AnchorLeaf, ...]
    archive_claims: tuple[dict[str, Any], ...]

    @property
    def counts(self) -> dict[str, int]:
        return {
            "active": len(self.active_claims),
            "archived": len(self.archived_claims),
            "total": len(self.active_claims) + len(self.archived_claims),
        }

    @property
    def source(self) -> str:
        return "archive" if not self.active_claims else "live"


def load_anchors(anchor_dir: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    tree = hash_tree(anchor_dir)
    raw: dict[str, dict[str, Any]] = {}
    for name in sorted(tree):
        if not name.endswith(".json"):
            continue
        try:
            with open(anchor_dir / name, "r", encoding="utf-8-sig") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise SnapshotRefusal("ANCHOR_JSON_INVALID", f"{name}: {exc}") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("id"), str):
            raise SnapshotRefusal("ANCHOR_JSON_INVALID", f"{name}: missing string id")
        raw[name] = payload
    return tree, raw


def scan_active_claims(raw: dict[str, dict[str, Any]]) -> list[str]:
    active: list[str] = []
    for name, payload in raw.items():
        if payload.get("schema") == "anchor/v1":
            status = str(payload.get("status", ""))
            if status not in INACTIVE_STATUSES:
                active.append(f"{name}:{payload.get('id')}")
    return active


def load_classification(path: Path) -> dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise SnapshotRefusal("CLASSIFICATION_UNREADABLE", f"{path.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise SnapshotRefusal("CLASSIFICATION_INVALID", "classification is not an object")
    rows = data.get("rows")
    total = data.get("total_anchors")
    if not isinstance(rows, list) or not isinstance(total, int):
        raise SnapshotRefusal("CLASSIFICATION_INVALID", "rows/total_anchors missing")
    buckets = data.get("buckets") or {}
    if total != EXPECTED_JSON_ANCHORS or len(rows) != EXPECTED_JSON_ANCHORS:
        raise SnapshotRefusal(
            "CLASSIFICATION_COUNT_MISMATCH",
            f"total_anchors={total} rows={len(rows)} expected={EXPECTED_JSON_ANCHORS}",
        )
    if not isinstance(buckets, dict) or sum(int(v) for v in buckets.values()) != total:
        raise SnapshotRefusal("CLASSIFICATION_COUNT_MISMATCH", f"bucket sum != {total}")
    if {str(key): int(value) for key, value in buckets.items()} != EXPECTED_BUCKETS:
        raise SnapshotRefusal("ARCHIVE_BUCKET_MISMATCH", json.dumps(buckets, ensure_ascii=False))
    status_counts = data.get("status_counts")
    if not isinstance(status_counts, dict) or sum(int(v) for v in status_counts.values()) != total:
        raise SnapshotRefusal("CLASSIFICATION_COUNT_MISMATCH", "status_counts sum != total")
    if {str(key): int(value) for key, value in status_counts.items()} != EXPECTED_STATUS:
        raise SnapshotRefusal(
            "ARCHIVE_STATUS_MISMATCH", json.dumps(status_counts, ensure_ascii=False)
        )
    return data


def cross_check_anchors(
    raw: dict[str, dict[str, Any]],
    classification: dict[str, Any],
    integrity: dict[str, Any],
) -> None:
    if len(raw) != EXPECTED_JSON_ANCHORS:
        raise SnapshotRefusal(
            "ANCHOR_COUNT_MISMATCH", f"json anchors={len(raw)} expected={EXPECTED_JSON_ANCHORS}"
        )
    baseline = {
        entry["path"].split("/", 1)[1]: entry
        for entry in integrity.get("anchor_files", [])
        if isinstance(entry, dict) and isinstance(entry.get("path"), str)
    }
    if len(baseline) != EXPECTED_TOTAL_FILES:
        raise SnapshotRefusal(
            "INTEGRITY_BASELINE_INVALID",
            f"baseline files={len(baseline)} expected={EXPECTED_TOTAL_FILES}",
        )
    rows = {row["file"]: row for row in classification["rows"]}
    if set(rows) != set(raw):
        raise SnapshotRefusal(
            "ANCHOR_SET_MISMATCH",
            f"file set differs: only_raw={sorted(set(raw) - set(rows))[:3]} "
            f"only_classification={sorted(set(rows) - set(raw))[:3]}",
        )
    for name, payload in raw.items():
        row = rows[name]
        if payload.get("id") != row.get("id"):
            raise SnapshotRefusal(
                "ANCHOR_ID_MISMATCH", f"{name}: id {payload.get('id')!r} != {row.get('id')!r}"
            )
        if payload.get("status") != row.get("status"):
            raise SnapshotRefusal(
                "ANCHOR_STATUS_MISMATCH",
                f"{name}: status {payload.get('status')!r} != {row.get('status')!r}",
            )
        entry = baseline.get(name)
        if entry is None:
            raise SnapshotRefusal("INTEGRITY_BASELINE_MISSING", name)
    return None


def cross_check_hashes(tree: dict[str, dict[str, Any]], integrity: dict[str, Any]) -> None:
    baseline = {
        entry["path"].split("/", 1)[1]: entry
        for entry in integrity.get("anchor_files", [])
        if isinstance(entry, dict) and isinstance(entry.get("path"), str)
    }
    if set(tree) != set(baseline):
        raise SnapshotRefusal(
            "ANCHOR_SET_MISMATCH",
            f"tree/baseline differ: {sorted(set(tree) ^ set(baseline))[:3]}",
        )
    drifted = [
        name for name, info in tree.items() if info["sha256"] != baseline[name]["sha256"]
    ]
    if drifted:
        raise SnapshotRefusal("ANCHOR_HASH_DRIFT", f"{drifted[:3]} ({len(drifted)} files)")
    if not set(EXPECTED_NON_JSON).issubset(set(tree)):
        raise SnapshotRefusal("ANCHOR_LAYOUT_MISMATCH", f"missing {EXPECTED_NON_JSON}")


def load_draft(path: Path, raw: dict[str, dict[str, Any]], tree: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], tuple[dict[str, Any], ...]]:
    try:
        result = extract_l0(path)
    except Exception as exc:  # noqa: BLE001 - any extractor failure is a refusal
        raise SnapshotRefusal("DRAFT_UNREADABLE", str(exc)) from exc
    claims = tuple(record.claim_fields for record in result.records)
    if result.blocks_found != 1:
        raise SnapshotRefusal("DRAFT_BLOCK_MISMATCH", f"blocks={result.blocks_found}")
    if len(claims) != EXPECTED_JSON_ANCHORS:
        raise SnapshotRefusal(
            "DRAFT_CLAIM_COUNT_MISMATCH",
            f"claims={len(claims)} expected={EXPECTED_JSON_ANCHORS}",
        )
    by_ref: dict[str, dict[str, Any]] = {}
    for claim in claims:
        if claim.get("status") != "archived":
            raise SnapshotRefusal("DRAFT_NOT_ARCHIVED", str(claim.get("id")))
        authority = claim.get("authority") or {}
        if authority.get("kind") != "none":
            raise SnapshotRefusal("DRAFT_AUTHORITY_NOT_NONE", str(claim.get("id")))
        evidence = claim.get("evidence") or []
        if len(evidence) != 1 or evidence[0].get("kind") != "file":
            raise SnapshotRefusal("DRAFT_EVIDENCE_INVALID", str(claim.get("id")))
        ref = evidence[0].get("ref")
        if not isinstance(ref, str) or not ref.startswith(".anchors/"):
            raise SnapshotRefusal("DRAFT_EVIDENCE_INVALID", f"{claim.get('id')}: {ref!r}")
        name = ref.split("/", 1)[1]
        if name not in raw:
            raise SnapshotRefusal("DRAFT_EVIDENCE_MISSING", f"{claim.get('id')}: {name}")
        if evidence[0].get("hash") != "sha256:" + tree[name]["sha256"]:
            raise SnapshotRefusal("DRAFT_EVIDENCE_HASH_MISMATCH", f"{claim.get('id')}: {name}")
        if claim.get("asserted_status") != raw[name].get("status"):
            raise SnapshotRefusal("DRAFT_STATUS_MISMATCH", f"{claim.get('id')}: {name}")
        if claim.get("id") != sanitize_claim_id(raw[name]["id"]):
            raise SnapshotRefusal("DRAFT_ID_MISMATCH", f"{claim.get('id')} vs {name}")
        by_ref[ref] = claim
    if set(by_ref) != {".anchors/" + name for name in raw}:
        raise SnapshotRefusal("DRAFT_EVIDENCE_SET_MISMATCH", "draft refs != anchor files")
    scope = result.scope
    if not isinstance(scope, str) or not scope.strip():
        raise SnapshotRefusal("ARCHIVE_SCOPE_MISSING", "draft document scope is required")
    anchor_ids: set[str] = set()
    for claim in claims:
        if claim.get("claim_type") not in fold_mod.CLAIM_TYPES:
            raise SnapshotRefusal(
                "ARCHIVE_CLAIM_TYPE_INVALID", f"{claim.get('id')}: {claim.get('claim_type')!r}"
            )
        generation = claim.get("generation")
        if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
            raise SnapshotRefusal("ARCHIVE_GENERATION_INVALID", str(claim.get("id")))
        subject = claim.get("subject") or {}
        anchor_id = subject.get("id")
        if not isinstance(anchor_id, str) or not anchor_id.strip():
            raise SnapshotRefusal("ARCHIVE_ANCHOR_ID_MISSING", str(claim.get("id")))
        if anchor_id in anchor_ids:
            raise SnapshotRefusal("ARCHIVE_ANCHOR_DUPLICATE", anchor_id)
        anchor_ids.add(anchor_id)
    payload = {"blocks_found": result.blocks_found, "claims": len(claims), "scope": scope}
    return payload, claims


def load_ledger(path: Path) -> tuple[tuple[dict[str, Any], ...], bytes, str]:
    try:
        payload = path.read_bytes()
    except OSError as exc:
        raise SnapshotRefusal("LEDGER_UNREADABLE", f"{path}: {exc}") from exc
    rows: list[dict[str, Any]] = []
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SnapshotRefusal("LEDGER_INVALID", f"not utf-8: {exc}") from exc
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SnapshotRefusal("LEDGER_INVALID_JSON", f"line {number}: {exc}") from exc
        if not isinstance(row, dict):
            raise SnapshotRefusal("LEDGER_INVALID_JSON", f"line {number}: not an object")
        rows.append(row)
    if not rows:
        raise SnapshotRefusal("LEDGER_EMPTY", str(path))
    return tuple(rows), payload, sha256_bytes(payload)


def load_inputs(
    anchor_dir: Path = ANCHOR_DIR,
    ledger_path: Path = LEDGER,
    classification_path: Path = CLASSIFICATION,
    draft_path: Path = DRAFT,
    integrity_path: Path = INTEGRITY,
) -> Inputs:
    tree, raw = load_anchors(anchor_dir)
    active = scan_active_claims(raw)
    if active:
        raise SnapshotRefusal(
            "ACTIVE_CLAIM_UNSUPPORTED",
            f"active anchor/v1 claim present, refusing to fabricate projection: {active[:3]}",
        )
    try:
        with open(integrity_path, "r", encoding="utf-8") as handle:
            integrity = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise SnapshotRefusal("INTEGRITY_BASELINE_INVALID", str(exc)) from exc
    classification = load_classification(classification_path)
    cross_check_anchors(raw, classification, integrity)
    cross_check_hashes(tree, integrity)
    draft, claims = load_draft(draft_path, raw, tree)
    ledger_rows, ledger_bytes, ledger_sha = load_ledger(ledger_path)
    scope = str(draft["scope"])
    bucket_by_file = {row["file"]: row["bucket"] for row in classification["rows"]}
    archive_claims: list[dict[str, Any]] = []
    archive_leaves: list[AnchorLeaf] = []
    for claim in sorted(claims, key=lambda item: str(item["id"])):
        evidence = claim["evidence"][0]
        ref = str(evidence["ref"])
        file = ref.split("/", 1)[1]
        digest = str(evidence["hash"])
        if digest != "sha256:" + tree[file]["sha256"]:
            raise SnapshotRefusal("ARCHIVE_EVIDENCE_HASH_MISMATCH", f"{claim['id']}: {file}")
        asserted_at = claim.get("asserted_at")
        if not isinstance(asserted_at, str) or not asserted_at.strip():
            raise SnapshotRefusal("ARCHIVE_ASSERTED_AT_MISSING", str(claim["id"]))
        subject = claim.get("subject") or {}
        anchor_id = str(subject.get("id"))
        bucket = str(bucket_by_file[file])
        archive_claims.append(
            {
                "id": str(claim["id"]),
                "anchor_id": anchor_id,
                "generation": int(claim["generation"]),
                "scope": scope,
                "claim_type": str(claim["claim_type"]),
                "status": "archived",
                "content_hash": digest,
                "asserted_status": str(claim["asserted_status"]),
                "bucket": bucket,
                "source_file": file,
                "evidence_ref": ref,
                "evidence_hash": digest,
            }
        )
        archive_leaves.append(
            AnchorLeaf(
                anchor_id=anchor_id,
                generation=int(claim["generation"]),
                scope=scope,
                subject_kind=str(subject.get("kind") or "artifact"),
                subject_id=anchor_id,
                claim_type=str(claim["claim_type"]),
                asserted_status=str(claim["asserted_status"]),
                status="archived",
                content_hash=digest,
                body_hash=str(claim["body_hash"]),
                provenance=str(claim.get("provenance") or "structured"),
                asserted_at=asserted_at,
                claim={
                    "id": str(claim["id"]),
                    "bucket": bucket,
                    "source_file": file,
                },
                evidence=({"kind": "file", "ref": ref, "hash": digest},),
                authority=dict(claim.get("authority") or {}),
                valid_until=dict(claim.get("valid_until") or {}),
            )
        )
    archived = tuple(str(claim["id"]) for claim in claims)
    return Inputs(
        anchor_tree=tree,
        raw_anchors=raw,
        classification=classification,
        draft=draft,
        draft_claims=claims,
        ledger_rows=ledger_rows,
        ledger_bytes=ledger_bytes,
        ledger_sha256=ledger_sha,
        seq=len(ledger_rows),
        active_claims=(),
        archived_claims=archived,
        archive_leaves=tuple(archive_leaves),
        archive_claims=tuple(archive_claims),
    )


def compute_archive_root(leaves: tuple[AnchorLeaf, ...]) -> tuple[str, dict[str, Any]]:
    ordered = sorted(leaves, key=fold_mod.identity_of)
    dag = MerkleDAG()
    for leaf in ordered:
        dag.add_leaf(leaf)
    root = dag.root()
    if root != merkle_root(ordered):
        raise SnapshotRefusal("ARCHIVE_ROOT_DIVERGED", "MerkleDAG vs merkle_root")
    if not ordered:
        raise SnapshotRefusal("ARCHIVE_EMPTY", "no archived leaves to project")
    return root, {
        "kind": "archive-root",
        "source": "core.merkle.MerkleDAG",
        "leaf_payload": ["content_hash", "generation", "scope", "status"],
        "ordering": "anchor_id,generation",
        "size": len(ordered),
        "root": root,
    }


def build_archive(inputs: Inputs, order: Any) -> dict[str, Any]:
    fmt = fold_mod.load_cluster_format()
    folder = StateVectorFolder()
    buckets_by_claim = {claim["id"]: claim["bucket"] for claim in inputs.archive_claims}
    grouped = fold_mod.group_leaves(list(inputs.archive_leaves), fmt)
    clusters: list[Any] = []
    cluster_blocks: list[dict[str, Any]] = []
    for key in sorted(grouped):
        scope, claim_type, members = grouped[key]
        state = folder.from_leaves(members)
        statuses = Counter(str(leaf.asserted_status) for leaf in members)
        buckets = Counter(buckets_by_claim[str(leaf.claim["id"])] for leaf in members)
        cluster_blocks.append(
            {
                "key": key,
                "scope": scope,
                "claim_type": claim_type,
                "members": len(members),
                "status_counts": dict(sorted(statuses.items())),
                "bucket_counts": dict(sorted(buckets.items())),
            }
        )
        clusters.append(
            fold_mod.Cluster(
                key=key,
                scope=scope,
                claim_type=claim_type,
                members=len(members),
                state=state,
                critical=False,
                critical_reasons=(),
                scope_known=fold_mod.scope_known(scope),
                authority_ok=False,
                authority_kinds=("none",),
                quarantined=0,
                status_counts=tuple(sorted(statuses.items())),
            )
        )
    root, proof = compute_archive_root(inputs.archive_leaves)
    constellation = fold_mod.Constellation(
        clusters=tuple(clusters),
        state=folder.from_leaves(inputs.archive_leaves),
        leaf_count=len(inputs.archive_leaves),
        excluded=0,
        inactive=len(inputs.archive_leaves),
        duplicates=0,
        epoch=0,
        seq=inputs.seq,
        root=root,
        proof_ref=proof,
        format=fmt,
    )
    views: dict[str, Any] = {}
    for kind in VIEW_KINDS:
        graph = build_view(
            kind,
            inputs.archive_leaves,
            constellation,
            scope=None,
            scope_known=None,
            depth=2,
            budget=ARCHIVE_VIEW_BUDGET,
            hot_keys=frozenset(),
            expired_claims=frozenset(),
            rollback_epochs=(),
            order=order,
        )
        views[kind] = graph.to_dict()
    return {
        "mode": "archive",
        "total": len(inputs.archive_leaves),
        "root": root,
        "buckets": dict(inputs.classification["buckets"]),
        "status_counts": dict(inputs.classification["status_counts"]),
        "clusters": cluster_blocks,
        "claims": [dict(claim) for claim in inputs.archive_claims],
        "views": views,
        "root_proof": proof,
    }


def build_payload(inputs: Inputs, generated_at: str | None = None) -> dict[str, Any]:
    at = generated_at or now_iso()
    active = tuple(inputs.active_claims)
    constellation = fold_mod.fold_constellation(
        active, include_root=True, seq=inputs.seq
    )
    order = fold_mod.scope_order(fold_mod.DEFAULT_REGISTRY)
    views: dict[str, Any] = {}
    for kind in VIEW_KINDS:
        graph = build_view(
            kind,
            active,
            constellation,
            scope=None,
            scope_known=None,
            depth=2,
            budget=VIEW_BUDGET,
            hot_keys=frozenset(),
            expired_claims=frozenset(),
            rollback_epochs=(),
            order=order,
        )
        views[kind] = graph.to_dict()
    pushed = push_api(
        PUSH_BOUNDARY,
        constellation=constellation,
        budget=PUSH_BUDGET,
        at=at,
    )
    counts = inputs.counts
    archive = build_archive(inputs, order) if not inputs.active_claims else None
    payload = {
        "schema": SCHEMA,
        "source": inputs.source,
        "generated_at": at,
        "seq": inputs.seq,
        "counts": counts,
        "status_note": f"无活跃锚点 / 归档 {counts['archived']}",
        "views": views,
        "push": pushed.to_dict(),
        "constellation": constellation.to_dict(),
        "archive": archive,
        "provenance": {
            "producer": "modules/模块13_Homura-s-gun锚点契约/ui/live_snapshot.py",
            "inputs": {
                "anchors": {
                    "dir": "." + "anchors",
                    "files_total": len(inputs.anchor_tree),
                    "json_anchors": len(inputs.raw_anchors),
                    "non_json": [name for name in inputs.anchor_tree if not name.endswith(".json")],
                    "legacy_buckets": inputs.classification.get("buckets"),
                },
                "ledger": {
                    "path": "modules/模块1_治理事件日志/data/events.jsonl",
                    "rows": len(inputs.ledger_rows),
                    "bytes": len(inputs.ledger_bytes),
                    "sha256": inputs.ledger_sha256,
                    "seq_basis": "events.jsonl 有效 JSON 行数（append-only 行水位）",
                    "h05_baseline_rows": H05_BASELINE_LEDGER_ROWS,
                    "rows_delta_vs_h05": len(inputs.ledger_rows) - H05_BASELINE_LEDGER_ROWS,
                },
                "legacy_classification": {
                    "path": "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h05/legacy_classification.json",
                    "total_anchors": inputs.classification.get("total_anchors"),
                    "status_counts": inputs.classification.get("status_counts"),
                },
                "legacy_archive_draft": {
                    "path": "modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h05/legacy-86.anchor.draft.md",
                    **inputs.draft,
                },
            },
            "active_rule": "active = anchor/v1 活跃 claim；86 legacy 均为 archived，账本无 anchor.reopened => 0",
            "source_rule": "counts.active == 0 -> archive；> 0 -> live",
            "root_source": "core.fold（H-07a MerkleDAG，本生产者不重算）",
            "views_source": "views.registry.build_view -> ViewGraph.to_dict()",
            "push_source": "signal_api.push.push",
            "archive_source": "只读 archive projection：H-08 group_leaves 分组 + H-07a StateVectorFolder/MerkleDAG + H-09 build_view",
            "archive_leaf_mapping": {
                "status": "archived",
                "authority": "none",
                "content_hash": "源 .anchors/<file> 字节 SHA256（H-05 evidence_hash，经只读复核）",
                "scope": "H-05 草案文档级 scope（不造 scope）",
                "active_semantics": "不进入 active fold；archive.clusters/views 为独立只读投影",
            },
        },
    }
    validate_payload(payload, inputs)
    return payload


def validate_archive(archive: dict[str, Any], inputs: Inputs) -> None:
    if archive.get("mode") != "archive":
        raise SnapshotRefusal("ARCHIVE_MODE_INVALID", str(archive.get("mode")))
    leaves = inputs.archive_leaves
    if int(archive.get("total", -1)) != len(leaves) or len(leaves) != EXPECTED_JSON_ANCHORS:
        raise SnapshotRefusal("ARCHIVE_TOTAL_MISMATCH", str(archive.get("total")))
    if {str(k): int(v) for k, v in (archive.get("buckets") or {}).items()} != EXPECTED_BUCKETS:
        raise SnapshotRefusal("ARCHIVE_BUCKET_MISMATCH", json.dumps(archive.get("buckets"), ensure_ascii=False))
    if {str(k): int(v) for k, v in (archive.get("status_counts") or {}).items()} != EXPECTED_STATUS:
        raise SnapshotRefusal("ARCHIVE_STATUS_MISMATCH", json.dumps(archive.get("status_counts"), ensure_ascii=False))
    claims = archive.get("claims")
    if not isinstance(claims, list) or len(claims) != len(leaves):
        raise SnapshotRefusal("ARCHIVE_CLAIMS_MISMATCH", str(len(claims or ())))
    if len({claim.get("id") for claim in claims}) != len(leaves):
        raise SnapshotRefusal("ARCHIVE_CLAIM_ID_DUPLICATE", "claim ids not unique")
    if len({claim.get("anchor_id") for claim in claims}) != len(leaves):
        raise SnapshotRefusal("ARCHIVE_ANCHOR_ID_DUPLICATE", "anchor ids not unique")
    for claim in claims:
        if claim.get("status") != "archived":
            raise SnapshotRefusal("ARCHIVE_STATUS_NOT_ARCHIVED", str(claim.get("id")))
        if claim.get("bucket") not in EXPECTED_BUCKETS:
            raise SnapshotRefusal("ARCHIVE_BUCKET_UNKNOWN", str(claim.get("bucket")))
        ref = claim.get("evidence_ref")
        if not isinstance(ref, str) or not ref.startswith(".anchors/"):
            raise SnapshotRefusal("ARCHIVE_EVIDENCE_REF_INVALID", str(ref))
        file = ref.split("/", 1)[1]
        if file not in inputs.anchor_tree:
            raise SnapshotRefusal("ARCHIVE_EVIDENCE_MISSING", file)
        if claim.get("evidence_hash") != "sha256:" + inputs.anchor_tree[file]["sha256"]:
            raise SnapshotRefusal("ARCHIVE_EVIDENCE_HASH_MISMATCH", file)
    clusters = archive.get("clusters")
    if not isinstance(clusters, list) or not clusters:
        raise SnapshotRefusal("ARCHIVE_CLUSTERS_EMPTY", "archive clusters missing")
    grouped = fold_mod.group_leaves(list(leaves), fold_mod.load_cluster_format())
    if {block.get("key") for block in clusters} != set(grouped):
        raise SnapshotRefusal("ARCHIVE_CLUSTER_SET_MISMATCH", "clusters != real scope::claim_type")
    if sum(int(block.get("members", 0)) for block in clusters) != len(leaves):
        raise SnapshotRefusal("ARCHIVE_CLUSTER_MEMBERS_MISMATCH", "cluster members != 86")
    expected_root = compute_archive_root(leaves)[0]
    if archive.get("root") != expected_root:
        raise SnapshotRefusal("ARCHIVE_ROOT_MISMATCH", str(archive.get("root")))
    if archive.get("root") == merkle_root(()):
        raise SnapshotRefusal("ARCHIVE_ROOT_IS_ACTIVE_ROOT", "archive root equals empty active root")
    views = archive.get("views")
    if not isinstance(views, dict) or tuple(views) != tuple(VIEW_KINDS):
        raise SnapshotRefusal("ARCHIVE_VIEWS_MISMATCH", str(list(views or ())))
    for kind, view in views.items():
        if view.get("view") != kind:
            raise SnapshotRefusal("ARCHIVE_VIEW_KIND_MISMATCH", kind)
        if view.get("root") != archive["root"]:
            raise SnapshotRefusal("ARCHIVE_VIEW_ROOT_MISMATCH", kind)
        counts = view.get("counts_by_kind") or {}
        if int(counts.get("anchor", 0)) != len(leaves):
            raise SnapshotRefusal(
                "ARCHIVE_VIEW_ANCHOR_COVERAGE", f"{kind}: {counts.get('anchor')}"
            )
        if not view.get("nodes") or not view.get("edges"):
            raise SnapshotRefusal("ARCHIVE_VIEW_EMPTY", kind)
        for node in view.get("nodes") or []:
            labels = node.get("labels") or []
            if node.get("kind") in ("anchor", "cluster") and "active" in labels:
                raise SnapshotRefusal("ARCHIVE_VIEW_ACTIVE_LABEL", f"{kind}:{node.get('id')}")
        if kind == "constellation":
            if int(counts.get("cluster", 0)) < 1:
                raise SnapshotRefusal("ARCHIVE_CONSTELLATION_NO_CLUSTER", str(counts))
            if len(view.get("nodes") or []) < len(leaves) + 1:
                raise SnapshotRefusal("ARCHIVE_CONSTELLATION_UNDERCOVERED", str(view.get("node_count")))
    serialized = json.dumps(archive, ensure_ascii=False)
    if '"supported": true' in serialized or "SUPPORTED" in serialized:
        raise SnapshotRefusal("ARCHIVE_SUPPORTED_FORBIDDEN", "archive must never claim SUPPORTED")


def validate_payload(payload: dict[str, Any], inputs: Inputs) -> None:
    if payload.get("schema") != SCHEMA:
        raise SnapshotRefusal("SNAPSHOT_SCHEMA_INVALID", str(payload.get("schema")))
    counts = payload.get("counts") or {}
    if counts.get("active") != len(inputs.active_claims):
        raise SnapshotRefusal("SNAPSHOT_COUNT_MISMATCH", "active")
    if counts.get("archived") != len(inputs.archived_claims):
        raise SnapshotRefusal("SNAPSHOT_COUNT_MISMATCH", "archived")
    if counts.get("total") != counts.get("active", -1) + counts.get("archived", -1):
        raise SnapshotRefusal("SNAPSHOT_COUNT_MISMATCH", "total")
    if payload.get("seq") != len(inputs.ledger_rows):
        raise SnapshotRefusal("SNAPSHOT_SEQ_MISMATCH", str(payload.get("seq")))
    expected_source = "archive" if not inputs.active_claims else "live"
    if payload.get("source") != expected_source:
        raise SnapshotRefusal("SNAPSHOT_SOURCE_MISMATCH", str(payload.get("source")))
    views = payload.get("views")
    if not isinstance(views, dict) or tuple(views) != tuple(VIEW_KINDS):
        raise SnapshotRefusal("SNAPSHOT_VIEWS_MISMATCH", str(list(views or ())))
    constellation = payload.get("constellation") or {}
    root = constellation.get("root")
    if root != merkle_root(()):
        raise SnapshotRefusal("SNAPSHOT_ROOT_NOT_H07", str(root))
    if root != fold_mod.fold_constellation((), include_root=True).root:
        raise SnapshotRefusal("SNAPSHOT_ROOT_NOT_H08", str(root))
    for kind, view in views.items():
        if view.get("view") != kind:
            raise SnapshotRefusal("SNAPSHOT_VIEW_KIND_MISMATCH", kind)
        if view.get("root") != root:
            raise SnapshotRefusal("SNAPSHOT_VIEW_ROOT_MISMATCH", kind)
        if view.get("nodes") or view.get("edges") or view.get("omitted"):
            raise SnapshotRefusal("SNAPSHOT_VIEW_FABRICATED", kind)
    pushed = payload.get("push") or {}
    if pushed.get("root") != root:
        raise SnapshotRefusal("SNAPSHOT_PUSH_ROOT_MISMATCH", str(pushed.get("root")))
    if pushed.get("ok") is not True or pushed.get("items"):
        raise SnapshotRefusal("SNAPSHOT_PUSH_NOT_EMPTY", json.dumps(pushed, ensure_ascii=False)[:200])
    if not inputs.active_claims:
        archive = payload.get("archive")
        if not isinstance(archive, dict):
            raise SnapshotRefusal("SNAPSHOT_ARCHIVE_MISSING", "counts.active=0 requires archive block")
        validate_archive(archive, inputs)
    elif payload.get("archive") is not None:
        raise SnapshotRefusal("SNAPSHOT_ARCHIVE_UNEXPECTED", "archive block with active claims")
    note = str(payload.get("status_note", ""))
    if "无活跃锚点" not in note or f"归档 {counts['archived']}" not in note:
        raise SnapshotRefusal("SNAPSHOT_STATUS_NOTE_MISSING", note)


def dumps(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def run_green(write: bool = True, generated_at: str | None = None) -> dict[str, Any]:
    before = hash_tree(ANCHOR_DIR)
    ledger_before = sha256_file(LEDGER)
    inputs = load_inputs()
    payload = build_payload(inputs, generated_at=generated_at)
    after = hash_tree(ANCHOR_DIR)
    ledger_after = sha256_file(LEDGER)
    if before != after or ledger_before != ledger_after:
        raise SnapshotRefusal(
            "READ_ONLY_VIOLATION", "input tree/ledger changed during the read-only build"
        )
    if write:
        OUT_SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
        H13C.mkdir(parents=True, exist_ok=True)
        text = dumps(payload)
        OUT_SNAPSHOT.write_text(text, encoding="utf-8", newline="\n")
        OUT_EVIDENCE.write_text(text, encoding="utf-8", newline="\n")
        write_json(H13C / "integrity_before.json", integrity_payload(before, ledger_before))
        write_json(H13C / "integrity_after.json", integrity_payload(after, ledger_after))
        write_json(
            H13C / "integrity_check.json",
            {
                "anchors_unchanged": before == after,
                "ledger_unchanged": ledger_before == ledger_after,
                "anchor_files": len(before),
                "anchor_tree_sha256": tree_digest(before),
                "ledger_sha256": ledger_after,
                "h05_anchor_baseline_match": h05_baseline_match(before),
            },
        )
        write_json(H13C / "selfcheck.json", selfcheck(payload, inputs, before, after, ledger_before, ledger_after))
    return {
        "payload": payload,
        "inputs": inputs,
        "before": before,
        "after": after,
        "ledger_before": ledger_before,
        "ledger_after": ledger_after,
    }


def integrity_payload(tree: dict[str, dict[str, Any]], ledger_sha: str) -> dict[str, Any]:
    return {
        "taken_at": now_iso(),
        "anchor_dir_file_count": len(tree),
        "anchor_files": [
            {"path": "." + "anchors/" + name, **info} for name, info in sorted(tree.items())
        ],
        "ledger": {
            "path": "modules/模块1_治理事件日志/data/events.jsonl",
            "sha256": ledger_sha,
        },
    }


def tree_digest(tree: dict[str, dict[str, Any]]) -> str:
    material = "".join(f"{name}:{info['sha256']}\n" for name, info in sorted(tree.items()))
    return sha256_bytes(material.encode("utf-8"))


def h05_baseline_match(tree: dict[str, dict[str, Any]]) -> bool:
    try:
        with open(INTEGRITY, "r", encoding="utf-8") as handle:
            baseline = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return False
    rows = {
        entry["path"].split("/", 1)[1]: entry["sha256"]
        for entry in baseline.get("anchor_files", [])
        if isinstance(entry, dict) and isinstance(entry.get("path"), str)
    }
    return rows == {name: info["sha256"] for name, info in tree.items()}


def selfcheck(
    payload: dict[str, Any],
    inputs: Inputs,
    before: dict[str, dict[str, Any]],
    after: dict[str, dict[str, Any]],
    ledger_before: str,
    ledger_after: str,
) -> dict[str, Any]:
    archive = payload.get("archive") or {}
    archive_views = archive.get("views") or {}
    observations = {
        "anchor_files_read": len(before),
        "anchor_json_read": len(inputs.raw_anchors),
        "anchor_ids_unique": len({row["id"] for row in inputs.raw_anchors.values()}),
        "anchor_statuses_seen": sorted({str(row["status"]) for row in inputs.raw_anchors.values()}),
        "ledger_bytes_read": len(inputs.ledger_bytes),
        "ledger_rows_seen": len(inputs.ledger_rows),
        "classification_rows_seen": len(inputs.classification["rows"]),
        "draft_blocks_seen": inputs.draft["blocks_found"],
        "draft_claims_seen": inputs.draft["claims"],
        "archived_claims_seen": len(inputs.archived_claims),
        "active_claims_seen": len(inputs.active_claims),
        "views_seen": list(payload["views"].keys()),
        "view_node_counts": {
            kind: view["node_count"] for kind, view in payload["views"].items()
        },
        "root_seen": payload["constellation"]["root"],
        "push_ok": payload["push"]["ok"],
        "push_lines": payload["push"]["lines"],
        "hashes_unchanged": before == after and ledger_before == ledger_after,
        "h05_anchor_baseline_match": h05_baseline_match(before),
        "output_fields_present": sorted(
            field
            for field in ("schema", "source", "generated_at", "seq", "counts", "views", "push", "archive")
            if field in payload
        ),
        "archive_total": archive.get("total"),
        "archive_root": archive.get("root"),
        "archive_buckets": archive.get("buckets"),
        "archive_status_counts": archive.get("status_counts"),
        "archive_claims": len(archive.get("claims") or ()),
        "archive_clusters": [
            {"key": block["key"], "members": block["members"]}
            for block in archive.get("clusters") or ()
        ],
        "archive_views": {
            kind: {
                "nodes": view.get("node_count"),
                "edges": view.get("edge_count"),
                "anchors": (view.get("counts_by_kind") or {}).get("anchor"),
                "root": view.get("root"),
            }
            for kind, view in archive_views.items()
        },
        "archive_labels": sorted(
            {
                label
                for view in archive_views.values()
                for node in view.get("nodes") or ()
                if node.get("kind") in ("anchor", "cluster")
                for label in (node.get("labels") or [])
            }
        ),
    }
    archive_serialized = json.dumps(archive, ensure_ascii=False)
    boolean_checks = {
        "anchors_87": observations["anchor_files_read"] == EXPECTED_TOTAL_FILES,
        "json_86": observations["anchor_json_read"] == EXPECTED_JSON_ANCHORS,
        "ids_unique_86": observations["anchor_ids_unique"] == EXPECTED_JSON_ANCHORS,
        "ledger_nonempty": observations["ledger_rows_seen"] > 0,
        "classification_86": observations["classification_rows_seen"] == EXPECTED_JSON_ANCHORS,
        "draft_86": observations["draft_claims_seen"] == EXPECTED_JSON_ANCHORS,
        "archived_86": observations["archived_claims_seen"] == EXPECTED_JSON_ANCHORS,
        "active_0": observations["active_claims_seen"] == 0,
        "views_five": observations["views_seen"] == list(VIEW_KINDS),
        "views_empty": all(count == 0 for count in observations["view_node_counts"].values()),
        "push_ok_empty": observations["push_ok"] is True,
        "hashes_unchanged": observations["hashes_unchanged"] is True,
        "all_fields_present": len(observations["output_fields_present"]) == 8,
        "archive_total_86": observations["archive_total"] == EXPECTED_JSON_ANCHORS,
        "archive_claims_86": observations["archive_claims"] == EXPECTED_JSON_ANCHORS,
        "archive_buckets_ok": observations["archive_buckets"] == EXPECTED_BUCKETS,
        "archive_status_ok": observations["archive_status_counts"] == EXPECTED_STATUS,
        "archive_clusters_cover_86": sum(
            block["members"] for block in observations["archive_clusters"]
        )
        == EXPECTED_JSON_ANCHORS,
        "archive_views_five": tuple(observations["archive_views"]) == tuple(VIEW_KINDS),
        "archive_views_nonempty": all(
            item["nodes"] and item["edges"] and item["anchors"] == EXPECTED_JSON_ANCHORS
            for item in observations["archive_views"].values()
        ),
        "archive_root_not_empty": observations["archive_root"] != merkle_root(()),
        "archive_no_active_label": "active" not in observations["archive_labels"],
        "archive_no_supported": '"supported": true' not in archive_serialized
        and "SUPPORTED" not in archive_serialized,
    }
    return {
        "ok": all(boolean_checks.values()),
        "checks": boolean_checks,
        "observations": observations,
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _copy_anchor_dir(destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    for name in os.listdir(ANCHOR_DIR):
        source = ANCHOR_DIR / name
        if source.is_file():
            shutil.copy2(source, destination / name)


def _write_mutated_draft(destination: Path, mutate: Any) -> None:
    text = DRAFT.read_text(encoding="utf-8")
    match = re.search(r"```anchor\n(.*?)\n```", text, re.S)
    if match is None:
        raise SnapshotRefusal("DRAFT_UNREADABLE", "cannot locate anchor fence for red case")
    block = json.loads(match.group(1))
    mutate(block)
    replacement = "```anchor\n" + json.dumps(block, ensure_ascii=False, indent=1) + "\n```"
    destination.write_text(
        text[: match.start()] + replacement + text[match.end():],
        encoding="utf-8",
        newline="\n",
    )


def _expect_refusal(code: str, **kwargs: Any) -> dict[str, Any]:
    try:
        load_inputs(**kwargs)
    except SnapshotRefusal as exc:
        return {
            "expected": code,
            "observed": exc.code,
            "refused": True,
            "distinguishes": exc.code == code,
            "detail": exc.detail[:300],
        }
    return {
        "expected": code,
        "observed": None,
        "refused": False,
        "distinguishes": False,
        "detail": "no refusal (generator accepted tampered input)",
    }


def run_red() -> dict[str, Any]:
    temp = H13C / "red_tmp"
    if temp.exists():
        shutil.rmtree(temp)
    temp.mkdir(parents=True)
    cases: list[dict[str, Any]] = []

    missing_dir = temp / "missing"
    _copy_anchor_dir(missing_dir)
    removed = sorted(name for name in os.listdir(missing_dir) if name.endswith(".json"))[0]
    (missing_dir / removed).unlink()
    cases.append(
        {"case": "missing_anchor_file", **_expect_refusal("ANCHOR_COUNT_MISMATCH", anchor_dir=missing_dir)}
    )

    mutated_dir = temp / "mutated"
    _copy_anchor_dir(mutated_dir)
    target = sorted(name for name in os.listdir(mutated_dir) if name.endswith(".json"))[0]
    with open(mutated_dir / target, "rb") as handle:
        original = handle.read()
    with open(mutated_dir / target, "wb") as handle:
        handle.write(original + b"\n ")
    cases.append(
        {"case": "mutated_anchor_file", **_expect_refusal("ANCHOR_HASH_DRIFT", anchor_dir=mutated_dir)}
    )

    active_dir = temp / "active"
    _copy_anchor_dir(active_dir)
    write_json(
        active_dir / "_red_active_claim.json",
        {"schema": "anchor/v1", "id": "red:active", "status": "active"},
    )
    cases.append(
        {
            "case": "active_claim_injected",
            **_expect_refusal("ACTIVE_CLAIM_UNSUPPORTED", anchor_dir=active_dir),
        }
    )

    classification_bad = temp / "classification_count.json"
    with open(CLASSIFICATION, "r", encoding="utf-8") as handle:
        classification = json.load(handle)
    classification["total_anchors"] = EXPECTED_JSON_ANCHORS - 1
    write_json(classification_bad, classification)
    cases.append(
        {
            "case": "classification_count_mismatch",
            **_expect_refusal("CLASSIFICATION_COUNT_MISMATCH", classification_path=classification_bad),
        }
    )

    draft_bad = temp / "legacy-86.anchor.draft.md"
    draft_text = DRAFT.read_text(encoding="utf-8")
    match = re.search(r"```anchor\n(.*?)\n```", draft_text, re.S)
    if match is None:
        raise SnapshotRefusal("DRAFT_UNREADABLE", "cannot locate anchor fence for red case")
    block = json.loads(match.group(1))
    block["claims"].pop()
    replacement = "```anchor\n" + json.dumps(block, ensure_ascii=False, indent=1) + "\n```"
    draft_bad.write_text(
        draft_text[: match.start()] + replacement + draft_text[match.end():],
        encoding="utf-8",
        newline="\n",
    )
    cases.append(
        {"case": "draft_claim_missing", **_expect_refusal("DRAFT_CLAIM_COUNT_MISMATCH", draft_path=draft_bad)}
    )

    draft_hash_bad = temp / "legacy-86.anchor.draft.hash.md"
    block = json.loads(match.group(1))
    block["claims"][0]["evidence"][0]["hash"] = "sha256:" + "0" * 64
    replacement = "```anchor\n" + json.dumps(block, ensure_ascii=False, indent=1) + "\n```"
    draft_hash_bad.write_text(
        draft_text[: match.start()] + replacement + draft_text[match.end():],
        encoding="utf-8",
        newline="\n",
    )
    cases.append(
        {
            "case": "draft_evidence_hash_mutated",
            **_expect_refusal("DRAFT_EVIDENCE_HASH_MISMATCH", draft_path=draft_hash_bad),
        }
    )

    cases.append(
        {
            "case": "ledger_missing",
            **_expect_refusal("LEDGER_UNREADABLE", ledger_path=temp / "no-such-ledger.jsonl"),
        }
    )

    bad_json_ledger = temp / "bad-ledger.jsonl"
    bad_json_ledger.write_text("{not json}\n", encoding="utf-8", newline="\n")
    cases.append(
        {
            "case": "ledger_bad_json",
            **_expect_refusal("LEDGER_INVALID_JSON", ledger_path=bad_json_ledger),
        }
    )

    classification_bucket = temp / "classification_bucket.json"
    with open(CLASSIFICATION, "r", encoding="utf-8") as handle:
        bucket_data = json.load(handle)
    bucket_data["buckets"]["legacy_placeholder"] = 63
    bucket_data["buckets"]["legacy_unbacked"] = 11
    write_json(classification_bucket, bucket_data)
    cases.append(
        {
            "case": "classification_bucket_mismatch",
            **_expect_refusal("ARCHIVE_BUCKET_MISMATCH", classification_path=classification_bucket),
        }
    )

    classification_status = temp / "classification_status.json"
    with open(CLASSIFICATION, "r", encoding="utf-8") as handle:
        status_data = json.load(handle)
    status_data["status_counts"]["当前不可判定"] = 75
    status_data["status_counts"]["未闭合"] = 7
    write_json(classification_status, status_data)
    cases.append(
        {
            "case": "classification_status_mismatch",
            **_expect_refusal("ARCHIVE_STATUS_MISMATCH", classification_path=classification_status),
        }
    )

    draft_active = temp / "legacy-86.anchor.active.md"
    _write_mutated_draft(
        draft_active, lambda block: block["claims"][0].__setitem__("status", "active")
    )
    cases.append(
        {
            "case": "draft_claim_active",
            **_expect_refusal("DRAFT_NOT_ARCHIVED", draft_path=draft_active),
        }
    )

    draft_no_scope = temp / "legacy-86.anchor.noscope.md"
    _write_mutated_draft(draft_no_scope, lambda block: block.__setitem__("scope", None))
    cases.append(
        {
            "case": "draft_scope_missing",
            **_expect_refusal("ARCHIVE_SCOPE_MISSING", draft_path=draft_no_scope),
        }
    )

    draft_claim_type = temp / "legacy-86.anchor.ctype.md"
    _write_mutated_draft(
        draft_claim_type,
        lambda block: block["claims"][0].__setitem__("claim_type", "closure-bogus"),
    )
    cases.append(
        {
            "case": "draft_claim_type_invalid",
            **_expect_refusal("ARCHIVE_CLAIM_TYPE_INVALID", draft_path=draft_claim_type),
        }
    )

    fixed_at = "2026-10-30T00:00:00+08:00"
    green_first = run_green(write=False, generated_at=fixed_at)
    green_second = run_green(write=False, generated_at=fixed_at)
    a = json.loads(dumps(green_first["payload"]))
    b = json.loads(dumps(green_second["payload"]))
    a.pop("generated_at")
    b.pop("generated_at")
    green = {
        "two_runs": 2,
        "same_except_generated_at": a == b,
        "counts": green_first["payload"]["counts"],
        "seq": green_first["payload"]["seq"],
        "source": green_first["payload"]["source"],
        "root": green_first["payload"]["constellation"]["root"],
        "views": list(green_first["payload"]["views"].keys()),
    }
    result = {
        "red_cases": len(cases),
        "all_refused": all(case["refused"] for case in cases),
        "all_codes_match": all(case["distinguishes"] for case in cases),
        "cases": cases,
        "green": green,
        "verdict": "RED_CONFIRMED"
        if all(case["refused"] and case["distinguishes"] for case in cases)
        and green["same_except_generated_at"]
        else "RED_INCOMPLETE",
    }
    write_json(H13C / "red_first.json", result)
    shutil.rmtree(temp, ignore_errors=True)
    return result


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="H-13c live snapshot producer (read-only inputs)")
    parser.add_argument("--red", action="store_true", help="run red-first battery against tampered copies")
    parser.add_argument("--no-write", action="store_true", help="build without writing outputs")
    args = parser.parse_args(argv)

    if args.red:
        result = run_red()
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0 if result["verdict"] == "RED_CONFIRMED" else 1

    result = run_green(write=not args.no_write)
    payload = result["payload"]
    print(
        json.dumps(
            {
                "status": "OK",
                "schema": payload["schema"],
                "source": payload["source"],
                "seq": payload["seq"],
                "counts": payload["counts"],
                "root": payload["constellation"]["root"],
                "views": {kind: view["node_count"] for kind, view in payload["views"].items()},
                "archive": None
                if payload.get("archive") is None
                else {
                    "total": payload["archive"]["total"],
                    "root": payload["archive"]["root"],
                    "claims": len(payload["archive"]["claims"]),
                    "clusters": len(payload["archive"]["clusters"]),
                    "views": {
                        kind: {
                            "nodes": view["node_count"],
                            "edges": view["edge_count"],
                            "anchors": (view.get("counts_by_kind") or {}).get("anchor"),
                        }
                        for kind, view in payload["archive"]["views"].items()
                    },
                },
                "push_ok": payload["push"]["ok"],
                "anchor_hashes_unchanged": result["before"] == result["after"],
                "ledger_sha256_unchanged": result["ledger_before"] == result["ledger_after"],
                "wrote": [] if args.no_write else [str(OUT_SNAPSHOT), str(OUT_EVIDENCE)],
            },
            ensure_ascii=False,
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
