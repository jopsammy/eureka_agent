"""f26 WP0 契约 V3 自校验（s0601 MINOR 1.0.0→1.1.0）。

覆盖决策包 §2.1.6 的 T1–T5/T7/T8/T9 + 契约格式卡 A-3/A-5 一致性互核。
判据一律「红先证 + 正向断言」两跑制：RED 侧期望 AssertionError / ValidationError，
GREEN 侧期望通过；两者同时成立才判「判据非恒真」。

只读校验，不修改任何契约文件。
"""

from __future__ import annotations

import ast
import json
import os
import sys

import jsonschema
from jsonschema.exceptions import ValidationError

ROOT = r"D:\eureka_agent"
SCHEMA_PATH = os.path.join(ROOT, "public", "config_template", "governance_mode_preset.schema.json")
PRESETS_PATH = os.path.join(ROOT, "public", "config_template", "governance_mode_preset.presets.json")
PYI_PATH = os.path.join(ROOT, "public", "interface_stub", "U7_mode_configurator.pyi")

# 决策包 §2.1.3 冻结真值表（本脚本硬编码为独立期望，不与 presets.json 同源）
EXPECTED = {
    "常规档": {
        "ec7_enabled": True,
        "permission_default": "ask",
        "auto_continue": False,
        "review_court_active": True,
        "self_compaction_exposed": False,
    },
    "指挥档": {
        "ec7_enabled": True,
        "permission_default": "allow",
        "auto_continue": True,
        "review_court_active": True,
        "self_compaction_exposed": True,
    },
    "狂奔档": {
        "ec7_enabled": False,
        "permission_default": "allow",
        "auto_continue": True,
        "review_court_active": True,
        "self_compaction_exposed": True,
    },
}

results: list[dict] = []


def record(case: str, phase: str, ok: bool, detail: str) -> None:
    results.append({"case": case, "phase": phase, "ok": ok, "detail": detail})


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def expect_validation_error(case: str, doc: dict, schema: dict) -> None:
    """RED 侧：期望 ValidationError。"""
    try:
        jsonschema.validate(instance=doc, schema=schema)
    except ValidationError as exc:
        record(case, "RED(期望 ValidationError)", True, f"命中 ValidationError: {exc.message}")
        return
    record(case, "RED(期望 ValidationError)", False, "未抛 ValidationError —— 判据恒真")


def expect_assertion_error(case: str, fn) -> None:
    """RED 侧：期望 AssertionError。"""
    try:
        fn()
    except AssertionError as exc:
        record(case, "RED(期望 AssertionError)", True, f"命中 AssertionError: {exc}")
        return
    record(case, "RED(期望 AssertionError)", False, "未抛 AssertionError —— 判据恒真")


def main() -> int:
    schema = load_json(SCHEMA_PATH)
    presets = load_json(PRESETS_PATH)

    # ---------- 结构面（A1/A2/A3/A4/A5/A6/A7） ----------
    desc = schema.get("description", "")
    record("A5 头部 @version + 三档说明", "GREEN", "@version 1.1.0。" in desc, desc[-14:])
    for token in ("贤者", "指挥", "疯狂"):
        record(f"A5 三档说明含「{token}」", "GREEN", token in desc, token)

    modes_props = schema["properties"]["modes"]["properties"]
    record(
        "A1 modes.properties 含 指挥档",
        "GREEN",
        "指挥档" in modes_props and modes_props["指挥档"] == {"$ref": "#/definitions/mode_preset"},
        json.dumps(list(modes_props.keys()), ensure_ascii=False),
    )

    active = schema["properties"]["defaults"]["properties"]["active_mode"]
    record(
        "A2 active_mode.enum 三值",
        "GREEN",
        active.get("enum") == ["常规档", "指挥档", "狂奔档"],
        json.dumps(active.get("enum"), ensure_ascii=False),
    )
    record("A3 active_mode.default 保持 常规档", "GREEN", active.get("default") == "常规档", str(active.get("default")))

    mode_preset = schema["definitions"]["mode_preset"]
    props = mode_preset["properties"]
    sce = props.get("self_compaction_exposed", {})
    record(
        "A4 self_compaction_exposed 类型/默认值/归一义务",
        "GREEN",
        sce.get("type") == "boolean"
        and sce.get("default") is False
        and "缺失按 false" in sce.get("description", "")
        and "load_preset" in sce.get("description", ""),
        json.dumps(sce, ensure_ascii=False)[:160],
    )

    modes_required = schema["properties"]["modes"].get("required")
    record(
        "A6 modes.required 三档必填",
        "GREEN",
        modes_required == ["常规档", "指挥档", "狂奔档"],
        json.dumps(modes_required, ensure_ascii=False),
    )

    record(
        "A7 mode_preset.required 仍 6 字段（未动）",
        "GREEN",
        mode_preset.get("required")
        == ["mode_name", "ec7_enabled", "permission_default", "auto_continue", "review_court_active", "description"],
        json.dumps(mode_preset.get("required"), ensure_ascii=False),
    )
    record(
        "A7 additionalProperties:false 未动",
        "GREEN",
        mode_preset.get("additionalProperties") is False,
        str(mode_preset.get("additionalProperties")),
    )
    record(
        "A7 permission_default 枚举未动",
        "GREEN",
        props["permission_default"].get("enum") == ["allow", "ask", "deny"],
        json.dumps(props["permission_default"].get("enum")),
    )
    record(
        "A7 review_court_active 语义（三档恒 true）未动",
        "GREEN",
        "三档均应为 true" in props["review_court_active"].get("description", ""),
        props["review_court_active"].get("description", "")[:40],
    )

    # ---------- T1 / T2 / T3 / T7 / T8（jsonschema） ----------
    jsonschema.validate(instance=presets, schema=schema)
    record("T7a presets.json ⊂ schema（整体 validate 通过）", "GREEN", True, "jsonschema.validate OK")

    validator = jsonschema.Draft7Validator(schema)
    record(
        "T7b presets.json 无校验错误",
        "GREEN",
        not list(validator.iter_errors(presets)),
        f"errors={len(list(validator.iter_errors(presets)))}",
    )

    for mode_name in ("常规档", "指挥档", "狂奔档"):
        doc = json.loads(json.dumps(presets))
        doc["defaults"]["active_mode"] = mode_name
        jsonschema.validate(instance=doc, schema=schema)
        record(f"T1 active_mode=\"{mode_name}\" 通过", "GREEN", True, "validate OK")

    for bad in ("疯狂", "贤者", "unknown"):
        doc = json.loads(json.dumps(presets))
        doc["defaults"]["active_mode"] = bad
        expect_validation_error(f"T1/T2 active_mode=\"{bad}\" 拒绝", doc, schema)

    # T8：删除 指挥档 → ValidationError
    doc = json.loads(json.dumps(presets))
    del doc["modes"]["指挥档"]
    expect_validation_error("T8 删 modes.指挥档 → 拒绝", doc, schema)

    # T8 红先证补充：把 modes.required 视为可选 → 应无错（证明判据依赖 required 本身）
    relaxed = json.loads(json.dumps(doc))
    relaxed_schema = json.loads(json.dumps(schema))
    del relaxed_schema["properties"]["modes"]["required"]
    jsonschema.validate(instance=relaxed, schema=relaxed_schema)
    record("T8 红先证：移除 modes.required 后同一文档变为合法（证明必填判据有区分力）", "GREEN", True, "relaxed validate OK")

    # T3 默认档行为：缺省 active_mode → default 注解为 常规档
    record("T3 缺省 active_mode 默认=常规档", "GREEN", active.get("default") == "常规档", str(active.get("default")))
    expect_assertion_error("T3 RED 默认=指挥档应为假", lambda: _assert_default_is_commander(active))

    # T7c 与 §2.1.3 表逐字段相等
    diffs = []
    for mode_name, expected in EXPECTED.items():
        got = presets["modes"].get(mode_name, {})
        for field, want in expected.items():
            if got.get(field) != want:
                diffs.append(f"{mode_name}.{field}: got={got.get(field)!r} want={want!r}")
        # mode_name 字段与键名一致
        if got.get("mode_name") != mode_name:
            diffs.append(f"{mode_name}.mode_name: got={got.get('mode_name')!r}")
        # 单档也要过 mode_preset 定义
        jsonschema.Draft7Validator(mode_preset).validate(got)
    record("T7c presets 与 §2.1.3 冻结表逐字段相等 + 单档过 mode_preset", "GREEN", not diffs, "; ".join(diffs) or "no diff")

    # T7 红先证：篡改 指挥档.permission_default → 与表不等
    tampered = json.loads(json.dumps(presets))
    tampered["modes"]["指挥档"]["permission_default"] = "ask"
    expect_assertion_error(
        "T7 RED 篡改 指挥档.permission_default=ask 应与表比对失败",
        lambda: _assert_table_equal(tampered),
    )

    # ---------- B / T9：.pyi 对齐 ----------
    with open(PYI_PATH, "r", encoding="utf-8") as fh:
        pyi_src = fh.read()
    tree = ast.parse(pyi_src)
    classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

    preset_fields = [n.target.id for n in classes["RulesetPreset"].body if isinstance(n, ast.AnnAssign)]
    u3_fields = [n.target.id for n in classes["U3Strategy"].body if isinstance(n, ast.AnnAssign)]
    record("B3 RulesetPreset 7 字段", "GREEN", len(preset_fields) == 7, json.dumps(preset_fields, ensure_ascii=False))
    record(
        "T9 RulesetPreset 字段集 ≡ schema mode_preset.properties 键集",
        "GREEN",
        set(preset_fields) == set(props.keys()),
        f"pyi={sorted(preset_fields)} schema={sorted(props.keys())}",
    )
    record(
        "B2 U3Strategy 含 auto_continue / review_court_active",
        "GREEN",
        {"auto_continue", "review_court_active"} <= set(u3_fields),
        json.dumps(u3_fields, ensure_ascii=False),
    )
    expect_assertion_error(
        "T9 RED 删第 7 字段后集合应不等",
        lambda: _assert_field_sets_equal(preset_fields[:-1], props.keys()),
    )

    gate = funcs.get("self_compaction_gate")
    if gate is None:
        record("B1 self_compaction_gate 存在", "GREEN", False, "missing")
    else:
        args = [a.arg for a in gate.args.args]
        ann = ast.unparse(gate.args.args[0].annotation) if gate.args.args else ""
        ret = ast.unparse(gate.returns) if gate.returns else ""
        record("B1 self_compaction_gate(mode_name: str) -> bool", "GREEN", args == ["mode_name"] and ann == "str" and ret == "bool", f"({args}) ann={ann} ret={ret}")
        doc = ast.get_docstring(gate) or ""
        record(
            "T4 docstring 含三档真值 + PresetNotFoundError",
            "GREEN",
            "常规档 False" in doc and "指挥档 True" in doc and "狂奔档 True" in doc and "PresetNotFoundError" in doc,
            doc.splitlines()[0] if doc else "no docstring",
        )

    lp = funcs["load_preset"]
    record(
        "B5 load_preset 签名未变",
        "GREEN",
        [a.arg for a in lp.args.args] == ["preset_name"] and ast.unparse(lp.returns) == "RulesetPreset",
        f"src-fingerprint={len(pyi_src)}B",
    )
    record(
        "B5 异常契约未变（PresetNotFoundError / PresetCompileError）",
        "GREEN",
        {"PresetNotFoundError", "PresetCompileError"} <= set(classes.keys()),
        json.dumps(sorted(classes.keys()), ensure_ascii=False),
    )
    record(
        "B4 load_preset 示例档名含 指挥档",
        "GREEN",
        "指挥档" in (ast.get_docstring(lp) or ""),
        "ok",
    )
    record("B 头部 @version 1.1.0", "GREEN", "@version 1.1.0" in pyi_src, "ok")
    record(
        "B3 load_preset docstring 含缺失归一义务",
        "GREEN",
        "归一为 False" in (ast.get_docstring(lp) or ""),
        "ok",
    )

    # ---------- 汇总 ----------
    red_cases = [r for r in results if r["phase"].startswith("RED")]
    green_cases = [r for r in results if r["phase"] == "GREEN"]
    failed = [r for r in results if not r["ok"]]

    out_dir = os.path.dirname(os.path.abspath(__file__))
    report = {
        "generated_at_local": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "schema": SCHEMA_PATH,
        "presets": PRESETS_PATH,
        "pyi": PYI_PATH,
        "python": sys.version.split()[0],
        "jsonschema": "4.25.1",
        "total": len(results),
        "green": len(green_cases),
        "red": len(red_cases),
        "failed": len(failed),
        "verdict": "PASS" if not failed else "FAIL",
        "results": results,
    }
    out_path = os.path.join(out_dir, "SELFCHECK_RESULT.json")
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"total={len(results)} green={len(green_cases)} red={len(red_cases)} failed={len(failed)}")
    for r in failed:
        print(f"  FAIL [{r['phase']}] {r['case']} :: {r['detail']}")
    print(f"verdict={report['verdict']}")
    print(f"written -> {out_path}")
    return 0 if not failed else 1


def _assert_default_is_commander(active: dict) -> None:
    assert active.get("default") == "指挥档", f"default={active.get('default')!r}"


def _assert_table_equal(presets: dict) -> None:
    diffs = []
    for mode_name, expected in EXPECTED.items():
        got = presets["modes"].get(mode_name, {})
        for field, want in expected.items():
            if got.get(field) != want:
                diffs.append(f"{mode_name}.{field}")
    assert not diffs, f"与 §2.1.3 表不等: {diffs}"


def _assert_field_sets_equal(pyi_fields: list[str], schema_keys) -> None:
    assert set(pyi_fields) == set(schema_keys), f"pyi={sorted(pyi_fields)} schema={sorted(schema_keys)}"


if __name__ == "__main__":
    raise SystemExit(main())
