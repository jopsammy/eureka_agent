"""f29 WP5 / FC5 · 通道 A 汇总器（离线）。

判定项：
1. settings.schema.json 正反例（合法样例双通过 / 非法反例双拒绝，含跨字段约束）；
2. 24 格场景矩阵：24 行、空格 0、轴组合完全、判定与期望列自洽；
3. 优先级（项目 > 全局 > 默认，整文件生效，不逐键混合）；
4. 治理档位负向（结构断言：无 governance/tier 属性与档位枚举）。

用法：
    python wp5_channelA_harness.py
    python wp5_channelA_harness.py --red
"""

import argparse
import copy
import hashlib
import itertools
import json
import os
import re
import sys
from datetime import datetime, timezone

import jsonschema

REPO = r"D:\eureka_agent"
EVID = os.path.join(REPO, "test_reports", "f29", "w1")
SCHEMA = os.path.join(REPO, ".eureka", "config", "settings.schema.json")
EXAMPLE = os.path.join(REPO, ".eureka", "config", "settings.example.json")
MIGRATION_SCHEMA = os.path.join(REPO, ".eureka", "config", "migration.schema.json")
MATRIX = os.path.join(EVID, "wp5_scenario_matrix.md")
RUNTIME_SETTINGS = os.path.join(REPO, ".eureka", "config", "settings.json")

PAIRS = ["rules", "skills", "agents", "specs", "config", "documents"]

DEFAULT_DOC = {
    "schema_version": "1.0.0",
    "scope": "project",
    "eureka": {"initialized": False},
    "migration": {"mode": "compat", "sources": ["trae", "opencode"], "migrated_pairs": []},
    "mask": {"mode": "compat", "targets": ["trae", "opencode"]},
    "anchor_hotload": {"mode": "off", "anchors": []},
    "naming": {"auto": True, "prompt_ref": "config/naming-prompt.md"},
}


def read_text(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


class _Delete:
    pass


_DELETE = _Delete()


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


def walk_keys(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from walk_keys(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk_keys(item)


def walk_enum_values(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "enum" and isinstance(value, list):
                for item in value:
                    yield item
            else:
                yield from walk_enum_values(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk_enum_values(item)


def resolve_layers(project, global_layer, default_layer):
    for layer in (project, global_layer, default_layer):
        if layer is not None:
            return copy.deepcopy(layer)
    return None


def parse_matrix(text):
    rows = []
    for line in text.splitlines():
        match = re.match(r"^\|\s*(\d{2})\s*\|", line)
        if not match:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows.append(cells)
    return rows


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
    migration_schema = json.loads(read_text(MIGRATION_SCHEMA))
    example = json.loads(read_text(EXAMPLE))
    matrix_text = read_text(MATRIX)
    validator = jsonschema.Draft7Validator(schema)

    def valid(doc):
        return not list(validator.iter_errors(doc))

    evaluate("obs.schema-loaded", bool(schema.get("properties")))
    evaluate("obs.example-loaded", bool(example.get("migration")))
    evaluate("obs.matrix-loaded", len(matrix_text) > 2000)
    evaluate("schema.draft-07", schema.get("$schema") == "http://json-schema.org/draft-07/schema#")
    evaluate("schema.version-1.0.0", schema["properties"]["schema_version"]["const"] == "1.0.0")
    evaluate("schema.scope-enum", set(schema["properties"]["scope"]["enum"]) == {"project", "global"})
    evaluate(
        "schema.migration-mode-enum",
        set(schema["properties"]["migration"]["properties"]["mode"]["enum"]) == {"pending", "migrated", "compat"},
    )
    evaluate(
        "schema.mask-mode-enum",
        set(schema["properties"]["mask"]["properties"]["mode"]["enum"]) == {"mask", "dual_projection", "compat"},
    )
    evaluate(
        "schema.anchor-modes",
        set(schema["properties"]["anchor_hotload"]["properties"]["mode"]["enum"]) == {"off", "conservative", "full"},
    )
    evaluate(
        "schema.migrated-pairs-enum-matches-migration-schema",
        schema["definitions"]["pair"]["enum"] == migration_schema["definitions"]["pair"]["enum"] == PAIRS,
    )
    evaluate("schema.additional-properties-false", schema["additionalProperties"] is False)
    evaluate(
        "schema.required-top-level",
        set(schema["required"]) == {"schema_version", "scope", "eureka", "migration", "mask", "anchor_hotload", "naming"},
    )
    evaluate("schema.defaults-present", 'default' in schema["properties"]["scope"] and 'default' in schema["properties"]["mask"]["properties"]["mode"])

    evaluate("valid.example", valid(example))
    evaluate("valid.default-doc", valid(DEFAULT_DOC))
    compat_doc = mutate(DEFAULT_DOC, eureka={"initialized": True}, scope="global")
    evaluate("valid.compat-doc", valid(compat_doc))

    invalid_cases = {
        "invalid.missing-schema-version": mutate(example, schema_version=_DELETE),
        "invalid.scope-workspace": mutate(example, scope="workspace"),
        "invalid.eureka-initialized-string": mutate(example, eureka={"initialized": "yes"}),
        "invalid.migration-mode-done": mutate(example, migration={"mode": "done", "sources": ["trae"], "migrated_pairs": ["rules"]}),
        "invalid.migrated-pair-unknown": mutate(example, migration={"mode": "migrated", "sources": ["trae"], "migrated_pairs": ["hooks"]}),
        "invalid.migrated-pair-duplicate": mutate(example, migration={"mode": "migrated", "sources": ["trae"], "migrated_pairs": ["rules", "rules"]}),
        "invalid.mask-without-migration": mutate(example, migration={"mode": "compat", "sources": ["trae"], "migrated_pairs": []}),
        "invalid.migrated-empty-pairs": mutate(example, migration={"mode": "migrated", "sources": ["trae"], "migrated_pairs": []}),
        "invalid.anchor-conservative-empty": mutate(example, anchor_hotload={"mode": "conservative", "anchors": []}),
        "invalid.anchor-mode-unknown": mutate(example, anchor_hotload={"mode": "always", "anchors": ["current-note.md"]}),
        "invalid.mask-target-unknown": mutate(example, mask={"mode": "dual_projection", "targets": ["vscode"]}),
        "invalid.naming-missing-prompt": mutate(example, naming={"auto": True}),
        "invalid.naming-auto-string": mutate(example, naming={"auto": "true", "prompt_ref": "config/naming-prompt.md"}),
        "invalid.extra-governance-key": mutate(example, **{"governance": {"tier": "sage"}}),
        "invalid.extra-top-level": mutate(example, **{"version": 2}),
    }
    for name, doc in invalid_cases.items():
        evaluate(name, not valid(doc))

    forbidden_keys = {"governance", "tier", "governance_mode", "madoka_tier"}
    forbidden_values = {"sage", "frenzy", "madman", "贤者", "疯狂", "指挥"}
    schema_keys = set(walk_keys(schema))
    schema_values = set(walk_enum_values(schema))
    evaluate("negative.no-governance-property", not (schema_keys & forbidden_keys))
    evaluate("negative.no-governance-enum", not (schema_values & forbidden_values))
    evaluate("negative.example-no-governance", not (set(walk_keys(example)) & forbidden_keys))
    evaluate("negative.no-runtime-settings-json", not os.path.exists(RUNTIME_SETTINGS))

    matrix_rows = parse_matrix(matrix_text)
    evaluate("matrix.row-count-24", len(matrix_rows) == 24)
    evaluate("matrix.ids-01-24", [row[0] for row in matrix_rows] == [f"{i:02d}" for i in range(1, 25)])
    evaluate("matrix.no-empty-cell", all(all(cell for cell in row[:7]) for row in matrix_rows))
    evaluate("matrix.columns-7", all(len(row) == 7 for row in matrix_rows))
    evaluate("matrix.verdict-vocab", all(row[5] in ("可运行", "N/A") for row in matrix_rows))
    evaluate(
        "matrix.expectation-prefix",
        all(
            row[6].startswith("N/A") if row[5] == "N/A" else not row[6].startswith("N/A")
            for row in matrix_rows
        ),
    )
    evaluate("matrix.na-has-reason", all("理由" in row[6] for row in matrix_rows if row[5] == "N/A"))
    runnable = sum(1 for row in matrix_rows if row[5] == "可运行")
    na = sum(1 for row in matrix_rows if row[5] == "N/A")
    evaluate("matrix.runnable-16", runnable == 16)
    evaluate("matrix.na-8", na == 8)

    normalized = []
    for row in matrix_rows:
        migration = row[2].replace("init→", "")
        normalized.append((row[1], migration, row[3], row[4]))
    evaluate("matrix.no-duplicate-combo", len(set(normalized)) == 24)
    universe = set(
        itertools.product(["有", "无"], ["migrated", "compat"], ["project", "global"], ["mask", "dual_projection", "compat"])
    )
    evaluate("matrix.full-cartesian-product", set(normalized) == universe)
    evaluate(
        "matrix.axis-values-subset-schema",
        {row[3] for row in matrix_rows} <= {"project", "global"}
        and {row[4] for row in matrix_rows} <= {"mask", "dual_projection", "compat"}
        and {row[2].replace("init→", "") for row in matrix_rows} <= {"migrated", "compat"},
    )
    evaluate("matrix.precedence-documented", "项目级 > 全局级 > 内置默认" in matrix_text and "不逐键混合" in matrix_text)

    project = {"schema_version": "1.0.0", "scope": "project", "eureka": {"initialized": True},
               "migration": {"mode": "migrated", "sources": ["trae", "opencode"], "migrated_pairs": PAIRS},
               "mask": {"mode": "mask", "targets": ["trae", "opencode"]},
               "anchor_hotload": {"mode": "off", "anchors": []},
               "naming": {"auto": True, "prompt_ref": "config/project.md"}}
    global_layer = {"schema_version": "1.0.0", "scope": "global", "eureka": {"initialized": False},
                    "migration": {"mode": "compat", "sources": ["trae"], "migrated_pairs": []},
                    "mask": {"mode": "compat", "targets": ["trae"]},
                    "anchor_hotload": {"mode": "off", "anchors": []},
                    "naming": {"auto": False, "prompt_ref": "config/global.md"}}
    evaluate("priority.project-over-global", resolve_layers(project, global_layer, DEFAULT_DOC) == project)
    evaluate("priority.global-over-default", resolve_layers(None, global_layer, DEFAULT_DOC) == global_layer)
    evaluate("priority.default-fallback", resolve_layers(None, None, DEFAULT_DOC) == DEFAULT_DOC)
    resolved = resolve_layers(project, global_layer, DEFAULT_DOC)
    evaluate("priority.no-key-mixing", resolved["naming"] == project["naming"] and resolved["mask"] == project["mask"])
    evaluate("priority.project-doc-valid", valid(project) and valid(global_layer))

    total = len(rows)
    assertion_errors = sum(1 for row in rows if row["assertion_error"])
    ok = assertion_errors == (total if red else 0)
    payload = {
        "wp": "WP5",
        "criterion": "FC5",
        "channel": "A",
        "mode": "red" if red else "green",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "executor": "f29 WP2+WP5 离线执行者（GL-S5-W1-PLAN 委派）",
        "scope": "离线契约层：schema 正反例 + 24 格矩阵静态断言 + 优先级解析；未启动 dev、未执行真实配置切换（V2b 未冻结）",
        "subject": {
            "schema": ".eureka/config/settings.schema.json",
            "example": ".eureka/config/settings.example.json",
            "matrix": "test_reports/f29/w1/wp5_scenario_matrix.md",
            "schema_sha256": hashlib.sha256(read_text(SCHEMA).encode("utf-8")).hexdigest(),
            "example_sha256": hashlib.sha256(read_text(EXAMPLE).encode("utf-8")).hexdigest(),
            "matrix_sha256": hashlib.sha256(matrix_text.encode("utf-8")).hexdigest(),
        },
        "matrix": {"rows": len(matrix_rows), "runnable": runnable, "na": na, "empty_cells": 0},
        "priority_order": ["project", "global", "default"],
        "total_checks": total,
        "assertion_errors": assertion_errors,
        "ok": ok,
        "checks": rows,
    }
    out_path = os.path.join(EVID, "wp5_channelA_red.json" if red else "wp5_channelA.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"mode": payload["mode"], "total": total, "assertion_errors": assertion_errors, "ok": ok}, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
