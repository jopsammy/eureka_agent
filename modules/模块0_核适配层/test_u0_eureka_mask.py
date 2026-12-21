# -*- coding: utf-8 -*-
"""f29 WP4 通道 A：eureka mask 计划层（`u0_eureka_mask.py`）。

对应变更档：`.trae/documents/20261102_模块0_f29_WP4_mask.md`。
被测契约：`.eureka/config/settings.schema.json` 1.0.0 的 `mask` 段 + WP5 24 格期望表。

mock 边界：全部在 `tempfile` 临时根上构造最小夹具（`.eureka/*`、`.trae/*`、
`.opencode/*`），不读写真实工程配置、不触核/桥、不设置进程 env。

运行：
    python test_u0_eureka_mask.py
    python test_u0_eureka_mask.py --evidence ..\\..\\test_reports\\f29\\w2\\wp4_channelA_green.json
    set F29_WP4_RED_FIRST=1 && python test_u0_eureka_mask.py --evidence ...red.json
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

from 模块0_核适配层.u0_eureka_mask import (  # noqa: E402
    ENFORCEMENT_CONFIG_ONLY,
    ENFORCEMENT_LAUNCH_ENV,
    MASK_MODES,
    build_mask_plan,
    resolve_mask,
)
from 模块0_核适配层.u0_eureka_settings import PAIRS, SettingsInvalid  # noqa: E402

RED_FIRST = os.environ.get("F29_WP4_RED_FIRST") == "1"


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _settings_doc(scope, migration_mode, mask_mode, *, initialized=True, pairs=None, targets=None):
    return {
        "schema_version": "1.0.0",
        "scope": scope,
        "eureka": {"initialized": initialized},
        "migration": {
            "mode": migration_mode,
            "sources": ["trae", "opencode"],
            "migrated_pairs": list(
                pairs if pairs is not None else (PAIRS if migration_mode == "migrated" else [])
            ),
        },
        "mask": {"mode": mask_mode, "targets": list(targets or ["trae", "opencode"])},
        "anchor_hotload": {"mode": "off", "anchors": []},
        "naming": {"auto": True, "prompt_ref": "config/naming-prompt.md"},
    }


class MaskPlanTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="f29-wp4-")
        self.global_root = os.path.join(self.root, "_global")
        self.project = os.path.join(self.root, "proj")
        os.makedirs(self.project, exist_ok=True)
        for pair in PAIRS:
            _write(os.path.join(self.project, ".eureka", pair, "note.md"), f"eureka {pair}\n" * 3)
            _write(os.path.join(self.project, ".trae", pair, "note.md"), f"trae {pair}\n" * 5)
            _write(os.path.join(self.project, ".opencode", pair, "note.md"), f"opencode {pair}\n" * 7)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    # ---- three modes ----
    def test_mask_plan_excludes_sources_from_context(self):
        plan = build_mask_plan(self.project, settings=_settings_doc("project", "migrated", "mask"))
        source_loads = [i for i in plan["loads"] if i["kind"] == "source"]
        self.assertEqual(len(source_loads), len(PAIRS) * 2)
        self.assertTrue(all(i["masked"] and not i["included"] and not i["projection"] for i in source_loads))
        self.assertTrue(all(i["readable"] for i in source_loads))
        self.assertFalse(any(".trae" in p or ".opencode" in p for p in plan["context_paths"]))
        self.assertTrue(all(".eureka" in p for p in plan["context_paths"]))
        self.assertEqual(plan["masked_paths"], [i["path"] for i in source_loads])

    def test_dual_projection_plan_marks_projection(self):
        plan = build_mask_plan(
            self.project, settings=_settings_doc("project", "migrated", "dual_projection")
        )
        source_loads = [i for i in plan["loads"] if i["kind"] == "source"]
        self.assertTrue(all(i["projection"] and not i["included"] and not i["masked"] for i in source_loads))
        self.assertEqual(plan["projection_paths"], [i["path"] for i in source_loads])
        self.assertFalse(any(".trae" in p or ".opencode" in p for p in plan["context_paths"]))

    def test_compat_plan_includes_sources(self):
        plan = build_mask_plan(self.project, settings=_settings_doc("project", "compat", "compat"))
        source_loads = [i for i in plan["loads"] if i["kind"] == "source"]
        self.assertTrue(all(i["included"] for i in source_loads))
        self.assertEqual(plan["masked_paths"], [])
        self.assertEqual(plan["projection_paths"], [])
        self.assertTrue(any(".trae" in p for p in plan["context_paths"]))
        self.assertTrue(any(".opencode" in p for p in plan["context_paths"]))

    def test_token_mask_and_dual_lower_than_compat(self):
        compat = build_mask_plan(self.project, settings=_settings_doc("project", "compat", "compat"))
        mask = build_mask_plan(self.project, settings=_settings_doc("project", "migrated", "mask"))
        dual = build_mask_plan(
            self.project, settings=_settings_doc("project", "migrated", "dual_projection")
        )
        self.assertGreater(compat["token_estimate"], 0)
        self.assertLess(mask["token_estimate"], compat["token_estimate"])
        self.assertLess(dual["token_estimate"], compat["token_estimate"])
        self.assertGreater(compat["file_count"], mask["file_count"], "mask must drop files")

    # ---- cross-field rejection ----
    def test_cross_field_rejects_mask_without_migrated(self):
        with self.assertRaises(SettingsInvalid):
            build_mask_plan(self.project, settings=_settings_doc("project", "compat", "mask"))

    def test_cross_field_rejects_dual_without_migrated(self):
        with self.assertRaises(SettingsInvalid):
            build_mask_plan(self.project, settings=_settings_doc("project", "compat", "dual_projection"))

    # ---- enforcement ----
    def test_mask_enforcement_requires_launch_env(self):
        for mode in ("mask", "dual_projection"):
            plan = build_mask_plan(self.project, settings=_settings_doc("project", "migrated", mode))
            self.assertEqual(plan["enforcement"], ENFORCEMENT_LAUNCH_ENV)
            self.assertEqual(plan["kernel_env"].get("OPENCODE_DISABLE_PROJECT_CONFIG"), "1")
            self.assertFalse(plan["enforcement_applied"], "offline plan must not claim applied")
            self.assertTrue(plan["fail_closed"])

    def test_compat_enforcement_is_config_only(self):
        plan = build_mask_plan(self.project, settings=_settings_doc("project", "compat", "compat"))
        self.assertEqual(plan["enforcement"], ENFORCEMENT_CONFIG_ONLY)
        self.assertEqual(plan["kernel_env"], {})
        self.assertFalse(plan["enforcement_applied"])
        self.assertFalse(plan["fail_closed"])

    def test_dual_projection_markers_are_eureka_side_and_warned(self):
        plan = build_mask_plan(
            self.project, settings=_settings_doc("project", "migrated", "dual_projection")
        )
        self.assertEqual(plan["kernel_env"].get("EUREKA_MASK_MODE"), "dual_projection")
        self.assertTrue(any("eureka-side markers only" in w for w in plan["warnings"]))

    # ---- honesty warnings ----
    def test_warnings_declare_trae_and_agents_scope(self):
        plan = build_mask_plan(self.project, settings=_settings_doc("project", "migrated", "mask"))
        joined = " ".join(plan["warnings"])
        self.assertIn(".trae is not a kernel-loaded surface", joined)
        self.assertIn("AGENTS.md", joined)
        self.assertIn("requires launch-side env injection", joined)

    # ---- fail-closed ----
    def test_invalid_file_settings_fail_closed_not_compat(self):
        bad = _settings_doc("project", "compat", "mask")
        _write(os.path.join(self.project, ".eureka", "config", "settings.json"), json.dumps(bad))
        with self.assertRaises(SettingsInvalid):
            build_mask_plan(self.project, global_root=self.global_root)

    def test_default_settings_is_compat(self):
        resolved = resolve_mask(self.project, global_root=self.global_root)
        self.assertEqual(resolved["source"], "default")
        self.assertEqual(resolved["mode"], "compat")
        self.assertFalse(resolved["fail_closed"])

    # ---- surface ----
    def test_mask_modes_surface(self):
        self.assertEqual(MASK_MODES, ("mask", "dual_projection", "compat"))


_RED_FIRST_SUITE = "MaskPlanRedFirstTest"


class MaskPlanRedFirstTest(unittest.TestCase):
    """RED 反事实：证明上述判据不是恒真（用错误期望构造，必须抛 AssertionError）。"""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="f29-wp4-red-")
        self.project = os.path.join(self.root, "proj")
        os.makedirs(self.project, exist_ok=True)
        for pair in PAIRS:
            _write(os.path.join(self.project, ".eureka", pair, "a.md"), "e" * 20)
            _write(os.path.join(self.project, ".trae", pair, "a.md"), "t" * 20)
            _write(os.path.join(self.project, ".opencode", pair, "a.md"), "o" * 20)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_red_mask_context_contains_source(self):
        plan = build_mask_plan(self.project, settings=_settings_doc("project", "migrated", "mask"))
        with self.assertRaises(AssertionError):
            assert any(".opencode" in p for p in plan["context_paths"]), "counterfactual"

    def test_red_compat_sources_masked(self):
        plan = build_mask_plan(self.project, settings=_settings_doc("project", "compat", "compat"))
        source_loads = [i for i in plan["loads"] if i["kind"] == "source"]
        with self.assertRaises(AssertionError):
            assert all(i["masked"] for i in source_loads), "counterfactual"

    def test_red_enforcement_claims_applied(self):
        plan = build_mask_plan(self.project, settings=_settings_doc("project", "migrated", "mask"))
        with self.assertRaises(AssertionError):
            assert plan["enforcement_applied"] is True, "counterfactual"

    def test_red_cross_field_invalid_combo_silently_accepted(self):
        with self.assertRaises(AssertionError):
            try:
                build_mask_plan(self.project, settings=_settings_doc("project", "compat", "mask"))
            except SettingsInvalid:
                raise AssertionError("counterfactual: rejection observed, judgment can be red")


def _run_with_evidence(path):
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    if RED_FIRST:
        suite.addTests(loader.loadTestsFromTestCase(MaskPlanRedFirstTest))
    else:
        suite.addTests(loader.loadTestsFromTestCase(MaskPlanTest))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    payload = {
        "wp": "WP4",
        "criterion": "FC4",
        "channel": "A",
        "mode": "red" if RED_FIRST else "green",
        "suite": _RED_FIRST_SUITE if RED_FIRST else "MaskPlanTest",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "ok": result.wasSuccessful(),
        "honesty_boundary": "plan-only; real masking requires launch-side env injection",
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence")
    args = parser.parse_args()
    if args.evidence:
        sys.exit(_run_with_evidence(args.evidence))
    unittest.main(verbosity=2)
