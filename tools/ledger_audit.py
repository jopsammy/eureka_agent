#!/usr/bin/env python
"""U1 账本历史一次性校验（W1-04，只读）。

做什么：
    1. 对真实账本做 **manifest format/1 全量构建 + 守恒/段哈希校验**（内存态，不落侧车）；
    2. 逐行 JSON + 数据契约（`public/schema/governance_event_log/governance_event_log.schema.json`）校验；
    3. 复算 B7 注记：同一 rationale 的 12 个区间 / 6,486 行；
    4. 输出可复核报告到 `evidence/tasks/f37/w1/audit/report.json`。

不该做什么：
    - **不写账本**（前后 SHA-256 / size 必须一致；不一致即判红）；
    - 不写 manifest 侧车、不改 `public/`、不追加折叠声明。
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

_TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_TOOLS_DIR)
_LEDGER_MODULE_DIR = os.path.join(_PROJECT_ROOT, "modules", "模块1_治理事件日志")
sys.path.insert(0, _LEDGER_MODULE_DIR)

import u1_ledger_manifest as lm  # noqa: E402

DEFAULT_LEDGER = os.path.join(_LEDGER_MODULE_DIR, "data", "events.jsonl")
DEFAULT_SCHEMA = os.path.join(
    _PROJECT_ROOT, "public", "schema", "governance_event_log", "governance_event_log.schema.json"
)
DEFAULT_OUT = os.path.join(_PROJECT_ROOT, "evidence", "tasks", "f37", "w1", "audit", "report.json")

# C-f37-2 基线（spec §五 / tasks W1-04）：可按人类新裁决更新，默认值来自 2026-10-28 基线。
BASELINE = {
    "rows": 10107,
    "annotation_rows": 6486,
    "annotation_intervals": 12,
    "rationale_contains": "B7",
}


def _sha256_file(path: str) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
    return "sha256:" + hasher.hexdigest()


def _atomic_write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _scan_rows(ledger: str, schema: dict):
    """逐行 JSON + schema 校验；返回行记录与错误。"""
    import jsonschema

    rows = []
    errors = []
    empty_lines = 0
    torn_tail = False
    with open(ledger, "rb") as raw:
        raw.seek(0, os.SEEK_END)
        size = raw.tell()
        raw.seek(0)
        line_no = 0
        offset = 0
        while True:
            line = raw.readline()
            if not line:
                break
            line_no += 1
            if not line.endswith(b"\n"):
                torn_tail = True
                break
            offset += len(line)
            stripped = line.strip()
            if not stripped:
                empty_lines += 1
                continue
            try:
                record = json.loads(stripped.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                errors.append({"line": line_no, "error": f"json: {exc}"})
                continue
            try:
                jsonschema.validate(instance=record, schema=schema)
            except jsonschema.ValidationError as exc:
                path = ".".join(str(p) for p in exc.absolute_path) or "<root>"
                errors.append({"line": line_no, "error": f"schema@{path}: {exc.message}"})
                continue
            rows.append((line_no, record))
    return {
        "rows": rows,
        "errors": errors,
        "empty_lines": empty_lines,
        "torn_tail": torn_tail,
        "file_size": size,
        "committed_bytes": offset,
    }


def _annotation_intervals(rows):
    """B7 注记：取出现次数最多的 rationale（同一 rationale），按 ref 聚合区间。"""
    counter = collections.Counter(rec.get("rationale", "") for _ln, rec in rows)
    if not counter:
        return {"rationale": None, "intervals": [], "rows": 0, "criterion": "mode"}
    rationale, count = counter.most_common(1)[0]
    per_ref = collections.OrderedDict()
    for line_no, rec in rows:
        if rec.get("rationale") != rationale:
            continue
        ref = rec.get("checkpoint_ref", "")
        entry = per_ref.setdefault(
            ref, {"ref": ref, "first_line": line_no, "last_line": line_no, "count": 0}
        )
        entry["count"] += 1
        entry["last_line"] = line_no
    intervals = sorted(per_ref.values(), key=lambda item: item["first_line"])
    for item in intervals:
        item["span_lines"] = item["last_line"] - item["first_line"] + 1
        item["contiguous"] = item["span_lines"] == item["count"]
    return {
        "criterion": "rationale == mode(all rationales)",
        "rationale": rationale,
        "rationale_sha256": "sha256:" + hashlib.sha256(rationale.encode("utf-8")).hexdigest(),
        "rows": count,
        "intervals": intervals,
        "interval_count": len(intervals),
        "occurrences_interleaved": not all(item["contiguous"] for item in intervals),
    }


def _red_first(validation, annotation):
    """反事实断言：若守恒/区间判据恒真，则这些「故意断言错」不会抛 AssertionError。"""
    cases = []

    def expect_assertion(name, fn):
        raised = False
        detail = None
        try:
            fn()
        except AssertionError as exc:
            raised = True
            detail = str(exc)
        cases.append(
            {"case": name, "expected": "AssertionError", "raised": raised, "detail": detail}
        )

    def wrong_conservation():
        checks = validation.checks
        assert checks["total_bytes"] == checks["committed_bytes"] - 1, (
            "counterfactual: Σ段长+尾长 == committed_bytes，不应差 1"
        )

    def wrong_intervals():
        assert annotation["interval_count"] != 12, (
            "counterfactual: B7 注记区间数 == 12，断言 !=12 必须失败"
        )

    expect_assertion("conservation_wrong_sum", wrong_conservation)
    expect_assertion("intervals_not_12", wrong_intervals)
    ok = all(item["raised"] for item in cases)
    return {"cases": cases, "ok": ok}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="U1 账本历史只读校验（W1-04）")
    parser.add_argument("--ledger", default=DEFAULT_LEDGER)
    parser.add_argument("--schema", default=DEFAULT_SCHEMA)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--skip-hash-verify", action="store_true")
    args = parser.parse_args(argv)

    ledger = os.path.abspath(args.ledger)
    schema_path = os.path.abspath(args.schema)
    out_path = os.path.abspath(args.out)

    if not os.path.isfile(ledger):
        print(f"[ledger_audit][ERROR] 账本不存在: {ledger}")
        return 2

    sha_before = _sha256_file(ledger)
    size_before = os.path.getsize(ledger)

    with open(schema_path, "r", encoding="utf-8") as f:
        schema = json.load(f)

    manifest = lm.build_manifest(ledger, schema_path_override=schema_path)
    validation = lm.validate_manifest(
        manifest,
        ledger,
        schema_path_override=schema_path,
        verify_hashes=not args.skip_hash_verify,
    )

    scan = _scan_rows(ledger, schema)
    annotation = _annotation_intervals(scan["rows"])

    # 确定性自检：二次构建必须给出同一封段链 / 同一行数。
    manifest_again = lm.build_manifest(ledger, schema_path_override=schema_path)

    sha_after = _sha256_file(ledger)
    size_after = os.path.getsize(ledger)
    ledger_unchanged = sha_before == sha_after and size_before == size_after

    red_first = _red_first(validation, annotation)

    baseline = {
        "expected": {
            "rows": BASELINE["rows"],
            "annotation_rows": BASELINE["annotation_rows"],
            "annotation_intervals": BASELINE["annotation_intervals"],
        },
        "actual": {
            "rows": len(scan["rows"]),
            "annotation_rows": annotation["rows"],
            "annotation_intervals": annotation["interval_count"],
        },
    }
    baseline["match"] = {
        "rows": baseline["actual"]["rows"] == baseline["expected"]["rows"],
        "annotation_rows": baseline["actual"]["annotation_rows"] == baseline["expected"]["annotation_rows"],
        "annotation_intervals": baseline["actual"]["annotation_intervals"] == baseline["expected"]["annotation_intervals"],
    }
    baseline["all_match"] = all(baseline["match"].values())
    baseline["rationale_marker_present"] = bool(
        isinstance(annotation["rationale"], str)
        and BASELINE["rationale_contains"] in annotation["rationale"]
    )

    self_checks = {
        "ledger_exists": True,
        "ledger_size": size_before,
        "rows_read": len(scan["rows"]),
        "rows_gt_zero": len(scan["rows"]) > 0,
        "segments_built": len(manifest["segments"]),
        "segments_gt_zero": len(manifest["segments"]) > 0,
        "schema_loaded": isinstance(schema, dict) and bool(schema.get("properties")),
        "manifest_validation_executed": isinstance(validation.checks, dict)
        and "total_bytes" in validation.checks,
        "rebuild_deterministic": manifest["sealed_head_hash"] == manifest_again["sealed_head_hash"]
        and len(manifest["segments"]) == len(manifest_again["segments"])
        and manifest["committed_bytes"] == manifest_again["committed_bytes"],
        "ledger_unchanged": ledger_unchanged,
        "sha256_before": sha_before,
        "sha256_after": sha_after,
    }

    report = {
        "tool": "tools/ledger_audit.py",
        "tool_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "read_only": True,
        "ledger": {
            "path": ledger,
            "size": size_before,
            "sha256": sha_before,
            "unchanged_by_audit": ledger_unchanged,
        },
        "schema": {
            "path": schema_path,
            "sha256": lm.schema_sha(schema_path),
        },
        "manifest": {
            "format": manifest["format"],
            "generation": manifest["generation"],
            "committed_bytes": manifest["committed_bytes"],
            "sealed_head_hash": manifest["sealed_head_hash"],
            "segments": manifest["segments"],
            "tail": manifest["tail"],
        },
        "manifest_validation": {
            "ok": validation.ok,
            "errors": validation.errors,
            "checks": validation.checks,
        },
        "rows": {
            "total": len(scan["rows"]),
            "empty_lines": scan["empty_lines"],
            "invalid": scan["errors"],
            "invalid_count": len(scan["errors"]),
            "torn_tail": scan["torn_tail"],
            "committed_bytes": scan["committed_bytes"],
        },
        "annotation": annotation,
        "baseline": baseline,
        "red_first": red_first,
        "self_checks": self_checks,
    }

    _atomic_write_json(out_path, report)

    ok = (
        validation.ok
        and not scan["errors"]
        and ledger_unchanged
        and red_first["ok"]
        and self_checks["rebuild_deterministic"]
        and baseline["all_match"]
    )

    print(
        "[ledger_audit] rows={rows} annotations={ann} intervals={iv} "
        "manifest_ok={mok} schema_errors={err} baseline_match={bm} ledger_unchanged={unch} "
        "report={out}".format(
            rows=len(scan["rows"]),
            ann=annotation["rows"],
            iv=annotation["interval_count"],
            mok=validation.ok,
            err=len(scan["errors"]),
            bm=baseline["all_match"],
            unch=ledger_unchanged,
            out=out_path,
        )
    )
    if validation.errors:
        print(f"[ledger_audit][ERROR] manifest: {validation.errors}")
    if scan["errors"]:
        print(f"[ledger_audit][ERROR] rows: {scan['errors'][:5]}")
    if not baseline["all_match"]:
        print(f"[ledger_audit][ERROR] baseline mismatch: {baseline}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
