# -*- coding: utf-8 -*-
"""Engineering infrastructure counts.

Counts (each with explicit path evidence):
  modules, task-spec dirs (4-anchor), four-anchor files, change docs,
  anchor files, contract files, rules, skills, governance agents,
  harness entries, MDLT recipes/manifests.

Usage: python scan_infra.py [--json out.json]
"""
import os
import sys
import json
import glob
import argparse

import rubric as R

B = R.PROJECT_ROOT
FOUR = ["spec.md", "topology.md", "tasks.md", "checklist.md"]


def count_files(path, pattern="**/*", recursive=True):
    p = os.path.join(B, *path.split("/"))
    if not os.path.isdir(p):
        return 0
    if recursive:
        # prune __pycache__/dist/etc so compiled caches (.pyc) never inflate counts
        return sum(len(fs) for _, fs in R.walk(p))
    return len([f for f in os.listdir(p) if os.path.isfile(os.path.join(p, f))])


def spec_dirs(base):
    p = os.path.join(B, *base.split("/"))
    out = {"total_dirs": 0, "with_anchor": 0, "full_four": 0, "names": []}
    if not os.path.isdir(p):
        return out
    for m in sorted(os.listdir(p)):
        mp = os.path.join(p, m)
        if not os.path.isdir(mp):
            continue
        out["total_dirs"] += 1
        have = [f for f in FOUR if os.path.isfile(os.path.join(mp, f))]
        if have:
            out["with_anchor"] += 1
        if len(have) == 4:
            out["full_four"] += 1
        out["names"].append({"name": m, "anchors": len(have)})
    return out


def count_anchor_files(base):
    p = os.path.join(B, *base.split("/"))
    if not os.path.isdir(p):
        return 0
    n = 0
    for _, fs in R.walk(p):
        n += len(fs)
    return n


def count_md(path):
    p = os.path.join(B, *path.split("/"))
    if not os.path.isdir(p):
        return 0
    return len([f for f in os.listdir(p)
                if os.path.isfile(os.path.join(p, f)) and f.lower().endswith(".md")])


def count_skill_dirs(base):
    p = os.path.join(B, *base.split("/"))
    if not os.path.isdir(p):
        return 0
    return len([m for m in os.listdir(p)
                if os.path.isfile(os.path.join(p, m, "SKILL.md"))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(os.path.dirname(__file__), "..", "data_infra.json"))
    args = ap.parse_args()

    trae_specs = spec_dirs(".trae/specs")
    eureka_specs = spec_dirs(".eureka/specs")

    # four-anchor file totals across both spec trees
    four_total = 0
    for base in (".trae/specs", ".eureka/specs"):
        fp = os.path.join(B, *base.split("/"))
        if not os.path.isdir(fp):
            continue
        for m in os.listdir(fp):
            mp = os.path.join(fp, m)
            if os.path.isdir(mp):
                four_total += sum(1 for f in FOUR if os.path.isfile(os.path.join(mp, f)))

    res = {
        "generated_at": "2026-12-05",
        "modules": {
            "count": len([m for m in os.listdir(os.path.join(B, "modules"))
                          if os.path.isdir(os.path.join(B, "modules", m)) and not m.startswith(".")]),
            "names": sorted([m for m in os.listdir(os.path.join(B, "modules"))
                             if os.path.isdir(os.path.join(B, "modules", m)) and not m.startswith(".")]),
        },
        "task_specs": {
            "trae_specs": {k: v for k, v in trae_specs.items() if k != "names"},
            "eureka_specs": {k: v for k, v in eureka_specs.items() if k != "names"},
            "task_dirs_total": trae_specs["total_dirs"] + eureka_specs["total_dirs"],
            "with_anchor_total": trae_specs["with_anchor"] + eureka_specs["with_anchor"],
            "full_four_total": trae_specs["full_four"] + eureka_specs["full_four"],
            "four_anchor_files_total": four_total,
        },
        "change_docs": {
            "trae_documents_files": count_files(".trae/documents"),
            "trae_documents_md_toponly": count_md(".trae/documents"),
            "trae_documents_md_recursive": sum(
                1 for _r, _d, _fs in os.walk(os.path.join(B, ".trae/documents"))
                for _f in _fs if _f.lower().endswith(".md")),
            "eureka_documents_files": count_files(".eureka/documents"),
        },
        "anchors": {
            "root_anchors_files": count_anchor_files(".anchors"),
            "eureka_anchors_files": count_anchor_files(".eureka/.anchors"),
            "total": count_anchor_files(".anchors") + count_anchor_files(".eureka/.anchors"),
        },
        "contracts": {
            "schema_files": count_files("public/schema"),
            "interface_stub_files": count_files("public/interface_stub"),
            "config_template_files": count_files("public/config_template"),
            "public_all_files": count_files("public"),
        },
        "rules": {
            "opencode_rules_md": count_md(".opencode/rules"),
            "eureka_rules_md": count_md(".eureka/rules"),
        },
        "skills": {
            "opencode_skills": count_skill_dirs(".opencode/skills"),
            "eureka_skills": count_skill_dirs(".eureka/skills"),
        },
        "agents": {
            "opencode_agents_entries": len([f for f in os.listdir(os.path.join(B, ".opencode/agents")) if os.path.isfile(os.path.join(B, ".opencode/agents", f))]) if os.path.isdir(os.path.join(B, ".opencode/agents")) else 0,
            "eureka_agents_entries": len([f for f in os.listdir(os.path.join(B, ".eureka/agents")) if os.path.isfile(os.path.join(B, ".eureka/agents", f))]) if os.path.isdir(os.path.join(B, ".eureka/agents")) else 0,
        },
        "harness": {
            "harness_files": count_files("test_reports/_harness"),
            "harness_py": len(glob.glob(os.path.join(B, "test_reports/_harness", "**", "*.py"), recursive=True)),
        },
        "mdlt": {
            "mdlt_root_files": count_files("mdlt"),
            "recipes_yaml": os.path.isfile(os.path.join(B, ".opencode/skills/mdlt-machinery/references/recipes.yaml")),
            "manifest_md": len(glob.glob(os.path.join(B, ".opencode/skills/mdlt-machinery/references/manifests", "*.md"))),
        },
    }

    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)

    print("=" * 62)
    print("ENGINEERING INFRASTRUCTURE")
    print("=" * 62)
    print(f"  modules                       : {res['modules']['count']}")
    print(f"  task spec dirs (trae+eureka)  : {res['task_specs']['task_dirs_total']} "
          f"(with_anchor={res['task_specs']['with_anchor_total']}, full_four={res['task_specs']['full_four_total']})")
    print(f"  four-anchor files total       : {res['task_specs']['four_anchor_files_total']}")
    print(f"  change docs (.trae/documents) : {res['change_docs']['trae_documents_files']} files "
          f"(top-level md={res['change_docs']['trae_documents_md_toponly']})")
    print(f"  change docs (.eureka/doc)     : {res['change_docs']['eureka_documents_files']}")
    print(f"  anchors (root+eureka)         : {res['anchors']['root_anchors_files']} + "
          f"{res['anchors']['eureka_anchors_files']} = {res['anchors']['total']}")
    c = res["contracts"]
    print(f"  contracts (schema/stub/cfg)   : {c['schema_files']}/{c['interface_stub_files']}/{c['config_template_files']} "
          f"(public total {c['public_all_files']})")
    print(f"  rules (opencode/eureka)       : {res['rules']['opencode_rules_md']}/{res['rules']['eureka_rules_md']}")
    print(f"  skills (opencode/eureka)      : {res['skills']['opencode_skills']}/{res['skills']['eureka_skills']}")
    print(f"  agents (opencode/eureka)      : {res['agents']['opencode_agents_entries']}/{res['agents']['eureka_agents_entries']}")
    print(f"  harness (files/py)            : {res['harness']['harness_files']}/{res['harness']['harness_py']}")
    print(f"  mdlt (root files/manifests)   : {res['mdlt']['mdlt_root_files']}/{res['mdlt']['manifest_md']} "
          f"(recipes.yaml={res['mdlt']['recipes_yaml']})")
    print("JSON ->", args.json)


if __name__ == "__main__":
    main()
