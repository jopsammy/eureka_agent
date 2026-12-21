# -*- coding: utf-8 -*-
"""D-WP2-9 红先证：迁移对账 `files.extra_attributed` 机读判据（确定性，不联网/不起 dev）。

被测对象 = wp2_real_migration.v3_alignment（真实判据，非副本）。

用例：
  RED-A  未选择/源侧无对应的额外文件（specs topology.md+checklist.md / config settings.json）
         且未登记 -> V3 必须红（反事实：断言 extra_all_attributed 为真 -> AssertionError）
  GREEN-A 同输入 + 机读 extra_attributed（path+reason+authorization）-> V3 绿
  RED-B  已登记但 authorization 为空 / none -> 未授权补写 -> 红
  RED-C  未选中的 pair 出现新增文件（basename 与源同名）-> 红
  GREEN-B 选中 pair 的额外件已登记且授权 -> 绿
  RED-D  两条不同路径的同名额外件只用 basename 登记 -> 不得掩盖 -> 红

输出证据：wp2_extra_attributed_red.json / wp2_extra_attributed_green.json
"""

import importlib.util
import io
import json
import os
import shutil
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(BASE, "wp2_real_migration.py")


def load_module():
    spec = importlib.util.spec_from_file_location("wp2_real_migration", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_fixtures(root):
    def w(rel, text="x"):
        full = os.path.join(root, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with io.open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    for source in ("trae", "opencode"):
        w(".%s/specs/%s-spec/spec.md" % (source, source))
        w(".%s/specs/%s-spec/tasks.md" % (source, source))
        w(".%s/config/%s-settings.json" % (source, source))
        w(".%s/skills/%s-skill/SKILL.md" % (source, source))
        w(".%s/skills/%s-skill/references/notes.md" % (source, source))
    return {"trae": os.path.join(root, ".trae"), "opencode": os.path.join(root, ".opencode")}


def base_per_pair():
    return {
        "rules": {"added_files": []},
        "skills": {"added_files": ["skills/trae-skill/SKILL.md",
                                   "skills/trae-skill/references/notes.md"]},
        "agents": {"added_files": []},
        "specs": {"added_files": ["specs/trae-spec/spec.md",
                                  "specs/trae-spec/tasks.md",
                                  "specs/trae-spec/topology.md",
                                  "specs/trae-spec/checklist.md"]},
        "config": {"added_files": ["config/settings.json"]},
        "documents": {"added_files": []},
    }


def rows_with(extras=None, auth="explicit-selection:2026-11-03 WP2 case-2"):
    extras = extras or {}
    rows = []
    for pair in ("rules", "skills", "agents", "specs", "config", "documents"):
        row = {"pair": pair, "status": "已迁移"}
        if pair in extras:
            row["extra_attributed"] = [
                {"path": p, "reason": "源侧无对应件，被显式选择补写",
                 "authorization": auth} for p in extras[pair]
            ]
        rows.append(row)
    return rows


def case(mod, name, selection, per_pair, rows, expect_green, note, fixtures_root):
    fixtures = mod.fixture_sources(fixtures_root)
    v3 = mod.v3_alignment(per_pair, rows, selection, fixtures, {"table": rows})
    rec = {"id": name, "expected_green": expect_green, "note": note,
           "got_extra_all_attributed": v3["extra_all_attributed"],
           "unregistered": v3["unregistered"], "unauthorized": v3["unauthorized"],
           "unselected_writes": v3["unselected_writes"]}
    if expect_green:
        rec["green_pass"] = v3["extra_all_attributed"] is True
    else:
        try:
            assert v3["extra_all_attributed"] is True, \
                "counterfactual must not be green (expected V3 red)"
            rec["red"] = "FAIL_NO_ASSERTION"
        except AssertionError:
            rec["red"] = "AssertionError"
    return rec


def main():
    mod = load_module()
    tmp = tempfile.mkdtemp(prefix="wp2_extra_attr_")
    try:
        root = os.path.join(tmp, "root")
        os.makedirs(root)
        build_fixtures(root)

        all_pairs = list(mod.PAIRS)
        green_cases = [
            case(mod, "GREEN-A", all_pairs, base_per_pair(),
                 rows_with({"specs": ["specs/trae-spec/topology.md",
                                      "specs/trae-spec/checklist.md"],
                            "config": ["config/settings.json"]}), True,
                 "机读 extra_attributed 覆盖全部额外件且带 authorization", root),
            case(mod, "GREEN-B", ["skills"], {
                "rules": {"added_files": []},
                "skills": {"added_files": ["skills/trae-skill/SKILL.md",
                                           "skills/trae-skill/references/notes.md",
                                           "skills/trae-skill/references/extra.md"]},
                "agents": {"added_files": []},
                "specs": {"added_files": []},
                "config": {"added_files": []},
                "documents": {"added_files": []},
            }, rows_with({"skills": ["skills/trae-skill/references/extra.md"]}), True,
                 "选中 pair 的额外件已登记授权", root),
        ]

        pp = base_per_pair()
        red_cases = [
            case(mod, "RED-A", all_pairs, pp, rows_with({}), False,
                 "未登记额外件（case-2 事故形态）", root),
            case(mod, "RED-B", all_pairs, pp,
                 rows_with({"specs": ["specs/trae-spec/topology.md",
                                      "specs/trae-spec/checklist.md"],
                            "config": ["config/settings.json"]}, auth="none"), False,
                 "登记存在但 authorization=none", root),
            case(mod, "RED-C", ["skills"], {
                "rules": {"added_files": []},
                "skills": {"added_files": ["skills/trae-skill/SKILL.md"]},
                "agents": {"added_files": []},
                "specs": {"added_files": []},
                "config": {"added_files": ["config/trae-settings.json"]},
                "documents": {"added_files": []},
            }, rows_with({}), False,
                 "未选中 pair 新增（basename 与源同名）仍须登记", root),
            case(mod, "RED-D", all_pairs, {
                "rules": {"added_files": []},
                "skills": {"added_files": []},
                "agents": {"added_files": []},
                "specs": {"added_files": ["specs/trae-spec/topology.md",
                                          "specs/opencode-spec/topology.md"]},
                "config": {"added_files": []},
                "documents": {"added_files": []},
            }, rows_with({"specs": ["topology.md"]}), False,
                 "basename 登记不得掩盖两个不同路径", root),
        ]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    green_ok = all(c.get("green_pass") is True for c in green_cases)
    red_ok = all(c.get("red") == "AssertionError" for c in red_cases)
    green_report = {
        "generated_at": mod.now_iso(),
        "kind": "extra-attributed-green",
        "criterion": "v3_alignment(extra_attributed machine-readable + authorization)",
        "all_pass": green_ok,
        "records": green_cases,
        "verdict": "PASS" if green_ok else "FAIL",
    }
    red_report = {
        "generated_at": mod.now_iso(),
        "kind": "extra-attributed-red",
        "criterion": "v3_alignment(extra_attributed machine-readable + authorization)",
        "all_assertion_error": red_ok,
        "records": red_cases,
        "verdict": "PASS" if red_ok else "FAIL",
    }
    mod.write_json("wp2_extra_attributed_green.json", green_report)
    mod.write_json("wp2_extra_attributed_red.json", red_report)
    out = {"green": green_report["verdict"], "red": red_report["verdict"],
           "green_cases": len(green_cases), "red_cases": len(red_cases)}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if (green_ok and red_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
