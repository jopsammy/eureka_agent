"""f29 WP2 / FC2 · 通道 A 汇总器（离线）。

判定项：
1. migration.schema.json 正反例（合法样例双通过 / 非法反例双拒绝）；
2. EurekaMigrationDialog 纯函数 + 源码边界（node/tsx 子进程，绿/红两跑）；
3. 迁移源 `.trae/**` 与 `.opencode/**` 指纹不变（只读源）。

用法（cwd 任意）：
    python wp2_channelA_harness.py
    python wp2_channelA_harness.py --red
"""

import argparse
import copy
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

REPO = r"D:\eureka_agent"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
TSX = os.path.join(REPO, "cherry-studio-v1.9", "node_modules", "tsx", "dist", "cli.mjs")
TEST = os.path.join(REPO, "test_reports", "f29", "w1", "wp2_dialog_channelA.test.ts")
EVID = os.path.join(REPO, "test_reports", "f29", "w1")
SCHEMA = os.path.join(REPO, ".eureka", "config", "migration.schema.json")
EXAMPLE = os.path.join(REPO, ".eureka", "config", "migration.example.json")
COMPONENT = os.path.join(
    REPO, "cherry-studio-v1.9", "src", "renderer", "src", "components", "Eureka", "EurekaMigrationDialog.tsx"
)

import jsonschema  # noqa: E402

PAIRS = ["rules", "skills", "agents", "specs", "config", "documents"]


def read_text(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def tree_fingerprint(root):
    digest = hashlib.sha256()
    files = 0
    total = 0
    entries = []
    for base, dirs, names in os.walk(root):
        dirs.sort()
        for name in sorted(names):
            full = os.path.join(base, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            entries.append((rel, full))
    for rel, full in sorted(entries):
        data = open(full, "rb").read()
        files += 1
        total += len(data)
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(data).digest())
    return {"file_count": files, "total_bytes": total, "tree_sha256": digest.hexdigest()}


def mutate(base, **changes):
    doc = copy.deepcopy(base)
    for path, value in changes.items():
        node = doc
        parts = path.split(".")
        for part in parts[:-1]:
            node = node[part]
        if value is _DELETE:
            node.pop(parts[-1], None)
        else:
            node[parts[-1]] = value
    return doc


class _Delete:
    pass


_DELETE = _Delete()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--red", action="store_true")
    args = parser.parse_args()
    red = args.red

    rows = []

    def evaluate(name, cond):
        expected = not red
        try:
            assert cond == expected, f"{name}: cond={cond} expected={expected}"
            rows.append({"name": name, "assertion_error": False})
        except AssertionError as exc:
            rows.append({"name": name, "assertion_error": True, "message": str(exc)})

    schema = json.loads(read_text(SCHEMA))
    example = json.loads(read_text(EXAMPLE))
    validator = jsonschema.Draft7Validator(schema)

    def valid(doc):
        return not list(validator.iter_errors(doc))

    evaluate("obs.schema-loaded", isinstance(schema, dict) and bool(schema.get("properties")))
    evaluate("obs.example-loaded", isinstance(example, dict) and bool(example.get("pairs")))
    evaluate("schema.draft-07", schema.get("$schema") == "http://json-schema.org/draft-07/schema#")
    evaluate("schema.pair-enum", schema["definitions"]["pair"]["enum"] == PAIRS)
    evaluate("schema.sources-enum", schema["properties"]["sources"]["items"]["enum"] == ["trae", "opencode"])
    evaluate("schema.mode-selection-only", schema["properties"]["mode"]["enum"] == ["pending"])
    evaluate("schema.source-policy-readonly", schema["properties"]["source_policy"]["const"] == "readonly")
    evaluate("schema.pairs-min-one", schema["properties"]["pairs"]["minItems"] == 1)
    evaluate("schema.pairs-unique", schema["properties"]["pairs"]["uniqueItems"] is True)
    evaluate("schema.additional-properties-false", schema["additionalProperties"] is False)

    evaluate("valid.example", valid(example))
    evaluate(
        "valid.subset",
        valid(
            {
                "schema_version": "1.0.0",
                "mode": "pending",
                "sources": ["trae"],
                "pairs": ["config"],
                "source_policy": "readonly",
            }
        ),
    )
    evaluate("valid.all-six-covered", example["pairs"] == PAIRS and example["sources"] == ["trae", "opencode"])

    invalid_cases = {
        "invalid.missing-schema-version": mutate(example, schema_version=_DELETE),
        "invalid.bad-schema-version": mutate(example, schema_version="2.0.0"),
        "invalid.mode-executed": mutate(example, mode="executed"),
        "invalid.pairs-empty": mutate(example, pairs=[]),
        "invalid.pairs-unknown": mutate(example, pairs=["hooks"]),
        "invalid.pairs-duplicate": mutate(example, pairs=["rules", "rules"]),
        "invalid.sources-unknown": mutate(example, sources=["vscode"]),
        "invalid.sources-empty": mutate(example, sources=[]),
        "invalid.source-policy-writable": mutate(example, source_policy="writable"),
        "invalid.extra-key": mutate(example, **{"executed_at": "2026-11-02T00:00:00Z"}),
    }
    for name, doc in invalid_cases.items():
        evaluate(name, not valid(doc))

    component_text = read_text(COMPONENT)
    evaluate("component.present", len(component_text) > 2000)
    evaluate("component.six-pairs-text", all(key in component_text for key in PAIRS))
    evaluate("component.readonly-policy-text", "source_policy: 'readonly'" in component_text)

    before = {"trae": tree_fingerprint(os.path.join(REPO, ".trae")), "opencode": tree_fingerprint(os.path.join(REPO, ".opencode"))}

    env = dict(os.environ)
    env["F29_REPO_ROOT"] = REPO
    run_modes = {}
    for mode in ("green", "red"):
        out = os.path.join(EVID, f"wp2_dialog_test_{mode}.json")
        env["F29_WP2_OUT"] = out
        env.pop("F29_WP2_RED_FIRST", None)
        if mode == "red":
            env["F29_WP2_RED_FIRST"] = "1"
        proc = subprocess.run(
            [NODE, TSX, TEST], cwd=os.path.join(REPO, "cherry-studio-v1.9"), env=env,
            capture_output=True, text=True, timeout=180,
        )
        payload = json.loads(read_text(out)) if os.path.exists(out) else {}
        run_modes[mode] = {
            "returncode": proc.returncode,
            "total": payload.get("total"),
            "passed": payload.get("passed"),
            "threw": payload.get("threw"),
            "ok": payload.get("ok"),
        }
        if proc.returncode != 0:
            run_modes[mode]["stderr_tail"] = proc.stderr[-800:]

    evaluate("dialog.green-rc0", run_modes["green"]["returncode"] == 0)
    evaluate("dialog.green-all-pass", run_modes["green"]["passed"] == run_modes["green"]["total"])
    evaluate("dialog.red-rc0", run_modes["red"]["returncode"] == 0)
    evaluate("dialog.red-all-counterfactual", run_modes["red"]["threw"] == run_modes["red"]["total"])
    evaluate("dialog.same-check-count", run_modes["green"]["total"] == run_modes["red"]["total"])

    after = {"trae": tree_fingerprint(os.path.join(REPO, ".trae")), "opencode": tree_fingerprint(os.path.join(REPO, ".opencode"))}
    evaluate("source.trae-unchanged", before["trae"] == after["trae"])
    evaluate("source.opencode-unchanged", before["opencode"] == after["opencode"])

    total = len(rows)
    assertion_errors = sum(1 for row in rows if row["assertion_error"])
    ok = assertion_errors == (total if red else 0)
    payload = {
        "wp": "WP2",
        "criterion": "FC2",
        "channel": "A",
        "mode": "red" if red else "green",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "executor": "f29 WP2+WP5 离线执行者（GL-S5-W1-PLAN 委派）",
        "scope": "离线：schema 正反例 + 对话组件纯函数/源码边界 + 源指纹不变；未启动 dev、未触核/桥、未执行真实迁移",
        "subject": {
            "schema": ".eureka/config/migration.schema.json",
            "example": ".eureka/config/migration.example.json",
            "component": "cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaMigrationDialog.tsx",
            "component_sha256": hashlib.sha256(component_text.encode("utf-8")).hexdigest(),
            "schema_sha256": hashlib.sha256(read_text(SCHEMA).encode("utf-8")).hexdigest(),
            "example_sha256": hashlib.sha256(read_text(EXAMPLE).encode("utf-8")).hexdigest(),
        },
        "dialog_runs": run_modes,
        "source_fingerprints": {"before": before, "after": after},
        "total_checks": total,
        "assertion_errors": assertion_errors,
        "ok": ok,
        "checks": rows,
    }
    out_path = os.path.join(EVID, "wp2_channelA_red.json" if red else "wp2_channelA.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"mode": payload["mode"], "total": total, "assertion_errors": assertion_errors, "ok": ok}, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
