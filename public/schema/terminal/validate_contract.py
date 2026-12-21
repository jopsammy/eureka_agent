#!/usr/bin/env python
"""F701-a TX-1 契约**规范性语义校验器**（草案 · V2 待批）。

定位：JSON Schema（draft-07）不能表达算术/集合/时间顺序。本文件是这些不变量的**唯一规范性执行点**，
不是测试私有代码——下游（TX-2/3、BP、IS、INT）**必须**在接收/投影前调用 `validate_payload`；
不调用 = 只验 schema = 放过 R3 类假完成（见 review/B/recheck3）。

用法：
  python validate_contract.py --kind view --file payload.json
  python validate_contract.py --kind view --file payload.json --schema-dir /path/to/schemas
  EUREKA_TERMINAL_SCHEMA_DIR=... python validate_contract.py ...
  from validate_contract import validate_payload, configure

布局兼容（G-5 / R-4）：
  * **扁平**落盘（`public/schema/terminal/*.json` 与本文件同目录）→ 自动识别；
  * 草案子目录（`contract/schema/*.json`）→ 自动回落到 `./schema`；
  * 也可用 `--schema-dir` / 环境变量显式指定。
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

HERE = pathlib.Path(__file__).resolve().parent
SCHEMA_DIR: pathlib.Path | None = None
ENV_SCHEMA_DIR = "EUREKA_TERMINAL_SCHEMA_DIR"
_SCHEMA_MARKER = "terminal_event.schema.json"

SCHEMA_FILES = {
    "request": "termination_request.schema.json",
    "txn": "terminal_transaction.schema.json",
    "event": "terminal_event.schema.json",
    "view": "terminal_view.schema.json",
    "state": "session_state_view.schema.json",
    "error": "terminal_error.schema.json",
    "codes": "terminal_error_codes.schema.json",
}

TIME_KEYS = {
    "event": ["accepted_at", "terminal_at", "committed_at", "confirmed_at"],
    "view": ["accepted_at", "terminal_at", "confirmed_at"],
    "txn": ["accepted_at", "pending_at", "terminal_at", "committed_at", "confirmed_at"],
}

_schemas: dict[str, dict] = {}
_registry = None


def resolve_schema_dir(explicit: str | os.PathLike | None = None) -> pathlib.Path:
    """解析 schema 目录（扁平 / 子目录两种布局都可用；显式参数优先）。"""
    if explicit:
        return pathlib.Path(explicit).expanduser().resolve()
    env = os.environ.get(ENV_SCHEMA_DIR)
    if env:
        return pathlib.Path(env).expanduser().resolve()
    if (HERE / _SCHEMA_MARKER).is_file():
        return HERE
    if (HERE / "schema" / _SCHEMA_MARKER).is_file():
        return HERE / "schema"
    return HERE


def configure(schema_dir: str | os.PathLike | None = None) -> pathlib.Path:
    """显式配置 schema 目录（清空已加载缓存）。"""
    global SCHEMA_DIR, _registry
    SCHEMA_DIR = resolve_schema_dir(schema_dir)
    _schemas.clear()
    _registry = None
    return SCHEMA_DIR


def current_schema_dir() -> pathlib.Path:
    if SCHEMA_DIR is None:
        configure()
    return SCHEMA_DIR  # type: ignore[return-value]


def _load():
    global _registry
    if _schemas:
        return
    base = current_schema_dir()
    for key, fname in SCHEMA_FILES.items():
        path = base / fname
        if not path.is_file():
            raise FileNotFoundError(
                f"schema not found: {path} (schema_dir={base}); "
                f"use --schema-dir / {ENV_SCHEMA_DIR}"
            )
        _schemas[key] = json.loads(path.read_text(encoding="utf-8"))
    reg = Registry()
    for s in _schemas.values():
        reg = reg.with_resource(s["$id"], Resource.from_contents(s, default_specification=DRAFT7))
    _registry = reg


def _validator(kind: str) -> jsonschema.Draft7Validator:
    _load()
    return jsonschema.Draft7Validator(_schemas[kind], registry=_registry)


def schema_errors(kind: str, doc) -> list[str]:
    return [f"{'/'.join(map(str, e.absolute_path)) or '$'}: {e.message}" for e in _validator(kind).iter_errors(doc)]


def time_order_errors(kind: str, doc: dict) -> list[str]:
    if kind == "state":
        inner = doc.get("terminal") or {}
        if inner.get("status") in (None, "none"):
            return []
        return time_order_errors("view", inner)
    keys = TIME_KEYS.get(kind)
    if not keys:
        return []
    vals = [doc.get(k) for k in keys]
    if any(v is None for v in vals):
        return []
    if vals != sorted(vals):
        return [f"time order violated: {keys} = {vals}"]
    return []


def _view_scope_errors(scope: dict, reason, cascade_complete: bool, confirmed: bool, policy: str) -> list[str]:
    errs = []
    total, c, f, m = scope.get("targets_total"), scope.get("confirmed"), scope.get("failed"), scope.get("missing")
    targets = scope.get("targets")
    if not isinstance(targets, list):
        return ["scope.targets missing"]
    ids = [t.get("id") for t in targets]
    if len(set(ids)) != len(ids):
        errs.append(f"scope.targets ids not unique: {ids}")
    if len(targets) != total:
        errs.append(f"scope.targets len {len(targets)} != targets_total {total}")
    statuses = [t.get("status") for t in targets]
    derived = (statuses.count("confirmed"), statuses.count("failed"), statuses.count("missing"))
    if (c, f, m) != derived:
        errs.append(f"counters {(c, f, m)} != derived {derived}")
    if scope.get("kind") == "node" and total != 1:
        errs.append("node scope must be single-target")
    if reason == "completed" and (c != total or f != 0 or m != 0 or not cascade_complete):
        errs.append("reason=completed requires all targets confirmed and cascade complete")
    if cascade_complete and "pending" in statuses:
        errs.append("cascade.complete=true but pending targets remain")
    if confirmed and "pending" in statuses:
        errs.append("confirmed view but pending targets remain")
    if confirmed and policy == "all_in_scope" and (f or m):
        errs.append("confirmed all_in_scope view but report has failed/missing targets")
    return errs


def semantic_errors(kind: str, doc: dict) -> list[str]:
    errs = time_order_errors(kind, doc)
    if kind == "view":
        errs += _view_scope_errors(doc["scope"], doc.get("reason"), bool(doc["cascade"]["complete"]),
                                   bool(doc.get("confirmed")), doc["cascade"]["policy"])
    elif kind == "state":
        if doc.get("state") == "terminal":
            errs += _view_scope_errors(doc["terminal"]["scope"], doc["terminal"].get("reason"),
                                       bool(doc["terminal"]["cascade"]["complete"]),
                                       bool(doc["terminal"].get("confirmed")),
                                       doc["terminal"]["cascade"]["policy"])
    elif kind == "txn":
        snap = doc["scope_snapshot"]
        kind_, targets = snap["kind"], snap["resolved_targets"]
        if kind_ == "node" and len(targets) != 1:
            errs.append("node scope_snapshot must have exactly 1 resolved target")
        if kind_ == "subtree" and targets[0] != snap["root_id"]:
            errs.append("subtree resolved_targets[0] != root_id")
        if kind_ == "set" and set(targets) != set(snap["ids"]):
            errs.append("set resolved_targets != ids")
        rep = doc.get("cascade_report")
        if rep is None:
            if doc["state"] == "confirmed" and doc["cascade"]["policy"] == "all_in_scope":
                errs.append("all_in_scope confirmed requires cascade_report")
        else:
            allowed = set(targets)
            if set(rep["confirmed"]) - allowed:
                errs.append("cascade_report.confirmed contains non-scope targets")
            if rep["targets_total"] != len(targets):
                errs.append(f"cascade_report.targets_total {rep['targets_total']} != len(resolved_targets) {len(targets)}")
            if len(rep["confirmed"]) + len(rep["failed"]) + len(rep["missing"]) != rep["targets_total"]:
                errs.append("cascade_report counts do not close")
            if doc["state"] == "confirmed" and doc["cascade"]["policy"] == "all_in_scope":
                if rep["failed"] or rep["missing"]:
                    errs.append("all_in_scope confirmed but report has failed/missing")
                if set(rep["confirmed"]) != allowed:
                    errs.append("all_in_scope confirmed but not all targets confirmed")
    return errs


def validate_payload(kind: str, doc) -> list[str]:
    """返回错误列表；空列表 = 契约通过。"""
    if kind not in SCHEMA_FILES:
        return [f"unknown kind {kind}"]
    errs = schema_errors(kind, doc)
    if errs:
        return errs
    return semantic_errors(kind, doc)


NATIVE_CONFIRM_EVIDENCE = {"kernel_terminal", "kernel_terminal_event"}


def native_confirm_evidence_errors(record: dict, source: str) -> list[str]:
    """C-1 锁定（Q3=B）：`idle` / `idle_confirm` 永不构成 **native** confirmed 依据。

    适用对象：f39 `TerminalRecord` 形态的产品终止记录（BP 投影层）。
    - source="kernel"（native）：必须由核 terminal 证据支撑（evidence.kind ∈ NATIVE_CONFIRM_EVIDENCE
      且带 terminal_event_id / terminal_id）；仅有 `idle_confirm`/`cancel_reason` ⇒ `C1_IDLE_CONFIRM_FORBIDDEN`。
    - source="bridge_compat"：允许存在，但**不得**声称 confirmed（`confirmedAt` 必须为 null，
      或显式 `confirmed=false`）⇒ 否则 `C1_COMPAT_CONFIRMED_FORBIDDEN`。
    """
    errs: list[str] = []
    evidence = record.get("evidence") or []
    kinds = {e.get("kind") for e in evidence if isinstance(e, dict)}
    confirmed_at = record.get("confirmedAt")
    if source == "kernel":
        has_native = bool(kinds & NATIVE_CONFIRM_EVIDENCE) and any(
            e.get("terminal_event_id") or e.get("terminal_id")
            for e in evidence
            if isinstance(e, dict) and e.get("kind") in NATIVE_CONFIRM_EVIDENCE
        )
        if confirmed_at and not has_native:
            errs.append(
                "C1_IDLE_CONFIRM_FORBIDDEN: native confirmed requires kernel terminal evidence; "
                f"evidence kinds={sorted(k for k in kinds if k)}"
            )
    elif source == "bridge_compat":
        if confirmed_at or record.get("confirmed") is True:
            errs.append("C1_COMPAT_CONFIRMED_FORBIDDEN: bridge_compat must remain unconfirmed")
    else:
        errs.append(f"C1_UNKNOWN_SOURCE: {source!r}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="F701-a TX terminal contract validator (flat/subdir layout aware)")
    ap.add_argument("--kind", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--schema-dir", default=None,
                    help=f"schema directory (default: {HERE}, {HERE/'schema'}, or ${ENV_SCHEMA_DIR})")
    args = ap.parse_args()
    configure(args.schema_dir)
    doc = json.loads(pathlib.Path(args.file).read_text(encoding="utf-8"))
    errs = validate_payload(args.kind, doc)
    print(json.dumps({"ok": not errs, "errors": errs, "schema_dir": str(current_schema_dir())},
                     ensure_ascii=False, indent=2))
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
