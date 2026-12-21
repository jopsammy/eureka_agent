#!/usr/bin/env python3
"""W17 s0601 1C run_start_seq 红/绿校验器（只读 schema，不写 public）。

用法:
  python validate_run_start_seq.py --schema-dir public/schema/terminal --expect pre
  python validate_run_start_seq.py --schema-dir public/schema/terminal --expect post

语义:
  pre  = patch 前：带 run_start_seq 的合法载荷应被 additionalProperties:false 拒绝
  post = patch 后：0/5/null 合法；缺失合法；-1/"3"/3.5 拒绝；$ref 指向 1.1.0
"""
import argparse
import copy
import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator, RefResolver


HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"


def load_json(path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def is_valid(instance, schema, store):
    resolver = RefResolver(base_uri=schema.get("$id", ""), referrer=schema, store=store)
    validator = Draft7Validator(schema, resolver=resolver)
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
    return (not errors), [e.message for e in errors[:4]]


def drop_run_start_seq(obj, top=True):
    obj = copy.deepcopy(obj)
    obj.pop("run_start_seq", None)
    if top and isinstance(obj.get("terminal"), dict):
        obj["terminal"].pop("run_start_seq", None)
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema-dir", default="public/schema/terminal")
    ap.add_argument("--expect", choices=["pre", "post"], required=True)
    args = ap.parse_args()

    schema_dir = Path(args.schema_dir)
    view_schema = load_json(schema_dir / "terminal_view.schema.json")
    state_schema = load_json(schema_dir / "session_state_view.schema.json")
    store = {view_schema["$id"]: view_schema}

    tv = load_json(FIX / "valid_terminal_view.json")
    sv = load_json(FIX / "valid_state_view.json")
    inv_neg = load_json(FIX / "invalid_terminal_run_start_seq_negative.json")
    inv_str = load_json(FIX / "invalid_terminal_run_start_seq_string.json")
    inv_float = load_json(FIX / "invalid_terminal_run_start_seq_float.json")

    tv_null = copy.deepcopy(tv)
    tv_null["run_start_seq"] = None
    tv_missing = drop_run_start_seq(tv)

    sv_null = copy.deepcopy(sv)
    sv_null["run_start_seq"] = None
    sv_null["terminal"]["run_start_seq"] = None
    sv_missing = drop_run_start_seq(sv)

    sv_neg = copy.deepcopy(sv)
    sv_neg["run_start_seq"] = -1
    sv_neg["terminal"]["run_start_seq"] = -1

    # pre: field is unknown -> valid payload is REJECTED; post: accepted.
    expected_with_field = (args.expect == "post")
    cases = [
        ("terminal_valid_run_start_seq", tv, view_schema, expected_with_field),
        ("terminal_valid_run_start_seq_null", tv_null, view_schema, expected_with_field),
        ("terminal_missing_run_start_seq", tv_missing, view_schema, True),
        ("terminal_invalid_negative", inv_neg, view_schema, False),
        ("terminal_invalid_string", inv_str, view_schema, False),
        ("terminal_invalid_float", inv_float, view_schema, False),
        ("state_valid_run_start_seq", sv, state_schema, expected_with_field),
        ("state_valid_run_start_seq_null", sv_null, state_schema, expected_with_field),
        ("state_missing_run_start_seq", sv_missing, state_schema, True),
        ("state_invalid_negative", sv_neg, state_schema, False),
    ]

    failures = []
    results = []
    for name, instance, schema, expected in cases:
        actual, errors = is_valid(instance, schema, store)
        ok = actual == expected
        results.append(
            {
                "case": name,
                "expected_valid": expected,
                "actual_valid": actual,
                "ok": ok,
                "errors": errors,
            }
        )
        if not ok:
            failures.append(name)

    view_id = view_schema.get("$id", "")
    state_id = state_schema.get("$id", "")
    ref = (
        state_schema.get("definitions", {})
        .get("terminal_view", {})
        .get("$ref", "")
    )
    version_ok = (
        view_id.endswith(":1.1.0")
        and state_id.endswith(":1.1.0")
        and ref.endswith(":1.1.0")
        if args.expect == "post"
        else view_id.endswith(":1.0.0")
        and state_id.endswith(":1.0.0")
        and ref.endswith(":1.0.0")
    )
    if not version_ok:
        failures.append("version_ref")

    out = {
        "expect": args.expect,
        "schema_dir": str(schema_dir),
        "view_id": view_id,
        "state_id": state_id,
        "terminal_view_ref": ref,
        "version_ref_ok": version_ok,
        "cases": results,
        "failures": failures,
        "verdict": "PASS" if not failures else "FAIL",
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
