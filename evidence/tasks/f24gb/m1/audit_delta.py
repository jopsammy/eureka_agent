# -*- coding: utf-8 -*-
"""f24-golden-baseline GB-M1 static audit.

Read-only over f24 semantic map + GB-M1 delta; writes only
test_reports/f24gb/m1/counts.json. This is a static audit, not a live test.
Formal execution must go through test_reports/_harness/test_entry_adapter.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, OrderedDict
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
F24_MAP = ROOT / ".trae" / "specs" / "f24-dual-channel-suite" / "ledger" / "semantic_map.md"
DELTA = ROOT / ".trae" / "specs" / "f24-golden-baseline" / "ledger" / "semantic_map.delta.md"
COUNTS = ROOT / "test_reports" / "f24gb" / "m1" / "counts.json"

EXPECTED_F24_SHA256 = "5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A"
EXPECTED_TOTAL = 37
EXPECTED_BY_DOMAIN = OrderedDict([
    ("f39", 8),
    ("ursl", 8),
    ("f28", 4),
    ("f34", 5),
    ("f37", 6),
    ("f38", 6),
])
DOMAIN_PREFIX = OrderedDict([
    ("f39", "S5-F39-"),
    ("ursl", "S5-URSL-"),
    ("f28", "S5-F28-"),
    ("f34", "S5-F34-"),
    ("f37", "S5-F37-"),
    ("f38", "S5-F38-"),
])
EXPECTED_BY_TYPE = {"语义": 31, "坑": 0, "动作": 6}
EXPECTED_BY_STATUS = {"已实现": 27, "待实现": 8, "仅规划": 2}
EXPECTED_BY_CHANNEL = {"A": 2, "B": 0, "A+B": 35}
ALLOWED_STATUS = set(EXPECTED_BY_STATUS)
ALLOWED_TYPE = set(EXPECTED_BY_TYPE)
ALLOWED_CHANNEL = set(EXPECTED_BY_CHANNEL)

FIELDS = [
    "id", "语义", "类型", "来源证据", "消费者", "owner", "状态",
    "通道归属", "判据", "复算命令", "基线值", "追加登记", "未归因",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def now_cn() -> str:
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


def parse_rows(text: str):
    rows = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.startswith("| S5-"):
            continue
        parts = line.split("|")
        if len(parts) != 15 or parts[0].strip() != "" or parts[-1].strip() != "":
            rows.append({"lineno": lineno, "raw": line, "columns": None})
            continue
        vals = [p.strip() for p in parts[1:-1]]
        rows.append({"lineno": lineno, "raw": line, "columns": vals})
    return rows


def audit(one_id: str | None = None):
    issues = []
    checks = OrderedDict()

    if not F24_MAP.is_file():
        issues.append({"code": "f24_missing", "detail": str(F24_MAP)})
        actual_hash = ""
    else:
        actual_hash = sha256_file(F24_MAP)
        if actual_hash != EXPECTED_F24_SHA256:
            issues.append({
                "code": "f24_hash_mismatch",
                "detail": {"actual": actual_hash, "expected": EXPECTED_F24_SHA256},
            })
    checks["f24_hash_match"] = (actual_hash == EXPECTED_F24_SHA256)

    if not DELTA.is_file():
        issues.append({"code": "delta_missing", "detail": str(DELTA)})
        text = ""
    else:
        text = DELTA.read_text(encoding="utf-8")
        if EXPECTED_F24_SHA256 not in text:
            issues.append({"code": "delta_hash_not_registered"})
    checks["delta_hash_registered"] = (EXPECTED_F24_SHA256 in text)

    rows = parse_rows(text)
    by_domain = Counter()
    by_type = Counter()
    by_status = Counter()
    by_channel = Counter()
    ids = []
    unlabeled = []
    parsed = []

    for row in rows:
        vals = row["columns"]
        if vals is None:
            issues.append({"code": "row_column_count", "lineno": row["lineno"]})
            continue
        if len(vals) != len(FIELDS):
            issues.append({"code": "row_field_count", "lineno": row["lineno"], "got": len(vals)})
            continue
        rec = OrderedDict(zip(FIELDS, vals))
        rec["_lineno"] = row["lineno"]
        parsed.append(rec)

        rid = rec["id"]
        ids.append(rid)
        if one_id and rid != one_id:
            continue

        for field in FIELDS:
            if rec[field] == "":
                issues.append({"code": "empty_field", "id": rid, "field": field})
                if field == "未归因":
                    unlabeled.append(rid)
        if rec["类型"] not in ALLOWED_TYPE:
            issues.append({"code": "bad_type", "id": rid, "value": rec["类型"]})
        if rec["状态"] not in ALLOWED_STATUS:
            issues.append({"code": "bad_status", "id": rid, "value": rec["状态"]})
        if rec["通道归属"] not in ALLOWED_CHANNEL:
            issues.append({"code": "bad_channel", "id": rid, "value": rec["通道归属"]})
        if rec["未归因"] != "无":
            issues.append({"code": "unlabeled_open_item", "id": rid, "value": rec["未归因"]})
            unlabeled.append(rid)

        domain = None
        for key, prefix in DOMAIN_PREFIX.items():
            if rid.startswith(prefix):
                domain = key
                break
        if domain is None:
            issues.append({"code": "unknown_id_prefix", "id": rid})
        else:
            by_domain[domain] += 1
        by_type[rec["类型"]] += 1
        by_status[rec["状态"]] += 1
        by_channel[rec["通道归属"]] += 1

    if one_id:
        if one_id not in ids:
            issues.append({"code": "id_not_found", "id": one_id})
        summary = {
            "schema": "f24gb.m1.audit.one/1",
            "generated_at": now_cn(),
            "id": one_id,
            "found": one_id in ids,
            "issues": issues,
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0 if not issues else 1

    dup = sorted(k for k, v in Counter(ids).items() if v > 1)
    if dup:
        issues.append({"code": "duplicate_ids", "ids": dup})

    total = len(parsed)
    if total != EXPECTED_TOTAL:
        issues.append({"code": "entries_total", "got": total, "expected": EXPECTED_TOTAL})
    for key, expected in EXPECTED_BY_DOMAIN.items():
        got = by_domain.get(key, 0)
        if got != expected:
            issues.append({"code": "domain_count", "domain": key, "got": got, "expected": expected})
    for key, expected in EXPECTED_BY_TYPE.items():
        got = by_type.get(key, 0)
        if got != expected:
            issues.append({"code": "type_count", "type": key, "got": got, "expected": expected})
    for key, expected in EXPECTED_BY_STATUS.items():
        got = by_status.get(key, 0)
        if got != expected:
            issues.append({"code": "status_count", "status": key, "got": got, "expected": expected})
    for key, expected in EXPECTED_BY_CHANNEL.items():
        got = by_channel.get(key, 0)
        if got != expected:
            issues.append({"code": "channel_count", "channel": key, "got": got, "expected": expected})

    checks["entries_total"] = (total == EXPECTED_TOTAL)
    checks["by_domain_match"] = all(by_domain.get(k, 0) == v for k, v in EXPECTED_BY_DOMAIN.items())
    checks["by_type_match"] = all(by_type.get(k, 0) == v for k, v in EXPECTED_BY_TYPE.items())
    checks["by_status_match"] = all(by_status.get(k, 0) == v for k, v in EXPECTED_BY_STATUS.items())
    checks["by_channel_match"] = all(by_channel.get(k, 0) == v for k, v in EXPECTED_BY_CHANNEL.items())
    checks["no_duplicate_ids"] = not dup
    checks["no_unlabeled_open_items"] = not unlabeled

    result = OrderedDict([
        ("schema", "f24gb.m1.counts/1"),
        ("generated_at", now_cn()),
        ("f24_main_table", OrderedDict([
            ("path", ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md"),
            ("sha256", actual_hash),
            ("registered_sha256", EXPECTED_F24_SHA256),
            ("match", actual_hash == EXPECTED_F24_SHA256),
        ])),
        ("delta", OrderedDict([
            ("path", ".trae/specs/f24-golden-baseline/ledger/semantic_map.delta.md"),
            ("entries_total", total),
            ("by_domain", OrderedDict((k, by_domain.get(k, 0)) for k in EXPECTED_BY_DOMAIN)),
            ("by_type", OrderedDict((k, by_type.get(k, 0)) for k in EXPECTED_BY_TYPE)),
            ("by_status", OrderedDict((k, by_status.get(k, 0)) for k in EXPECTED_BY_STATUS)),
            ("by_channel", OrderedDict((k, by_channel.get(k, 0)) for k in EXPECTED_BY_CHANNEL)),
        ])),
        ("unlabeled_open_items", sorted(set(unlabeled))),
        ("checks", checks),
        ("issues", issues),
    ])

    COUNTS.parent.mkdir(parents=True, exist_ok=True)
    COUNTS.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not issues else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="GB-M1 static delta audit")
    ap.add_argument("--id", default=None, help="audit a single semantic id")
    args = ap.parse_args()
    return audit(args.id)


if __name__ == "__main__":
    sys.exit(main())
