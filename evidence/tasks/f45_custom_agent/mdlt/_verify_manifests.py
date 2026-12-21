#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Static structure self-check for the 7 f45 manifests (P14 base).

This is NOT a recipe execution. It only calls the adapter's pure structural
validator (`validate_mdlt_manifest`) against the LOCAL draft registry
(``mdlt/recipes.yaml``) to prove the manifests are hard-parseable in shape:
recipe_id / version / applies_to / phases{P0..P3} / evidence.

It never starts dev/PTY/CDP, never spawns anything, and never produces PASS.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ADAPTER = REPO / "test_reports" / "_harness" / "test_entry_adapter.py"
RECIPES = HERE / "recipes.yaml"
MANIFEST_DIR = HERE / "manifests"
OUT = HERE / "_manifest_structure_report.json"

RECIPE_IDS = [
    "f45_gui_settings_fields",
    "f45_gui_inputbar_agent",
    "f45_tui_agent_cmd",
    "f45_prompt_assembly_e2e",
    "f45_model_lock_live",
    "f45_tool_restrict_live",
    "f45_task_exposure_live",
]


def _load_adapter():
    import importlib.util

    spec = importlib.util.spec_from_file_location("f45_entry_adapter", ADAPTER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def main():
    adapter = _load_adapter()
    rows = []
    all_ok = True
    for rid in RECIPE_IDS:
        mpath = MANIFEST_DIR / (rid + ".md")
        report = adapter.validate_mdlt_manifest(str(mpath), recipes_path=str(RECIPES))
        ok = bool(report.get("ok"))
        all_ok = all_ok and ok
        rows.append({
            "recipe_id": rid,
            "manifest": str(mpath),
            "exists": report.get("manifest_exists"),
            "parsed": report.get("manifest_parsed"),
            "recipe_hit": report.get("recipe_hit"),
            "version": report.get("recipe_version"),
            "phases": report.get("phases"),
            "evidence_files": report.get("evidence_files"),
            "problems": report.get("problems"),
            "ok": ok,
        })
    summary = {
        "check": "manifest_structure_only",
        "note": "Static parse only; NOT a recipe run; NOT a PASS; no dev/PTY/CDP started.",
        "recipes_path": str(RECIPES),
        "all_ok": all_ok,
        "count": len(rows),
        "rows": rows,
    }
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_ok": all_ok, "count": len(rows),
                      "failed": [r["recipe_id"] for r in rows if not r["ok"]]},
                     ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
