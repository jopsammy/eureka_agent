# -*- coding: utf-8 -*-
"""f29 WP5 通道 A：eureka 运行时设置解析器（`u0_eureka_settings.py`）。

对应变更档：`.trae/documents/20261102_模块0_f29_WP5WP2通道B与f25余项.md`。
被测契约：`.eureka/config/settings.schema.json` 1.0.0 + 24 格矩阵的期望语义。

mock 边界：全部在 `tempfile` 临时根上构造最小夹具（`.eureka/*`、`.trae/*`、
`.opencode/*`），不读写真实工程配置、不触核/桥。

运行：
    python test_u0_eureka_settings.py
    python test_u0_eureka_settings.py --evidence ..\\..\\test_reports\\f29\\w2\\wp5_settings_channelA_green.json
    set F29_WP5_RED_FIRST=1 && python test_u0_eureka_settings.py --evidence ...red.json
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

from 模块0_核适配层.u0_eureka_settings import (  # noqa: E402
    DEFAULT_SETTINGS,
    ENV_MASK_MODE,
    ENV_MASK_SOURCES_READONLY,
    PAIRS,
    SettingsInvalid,
    apply_env_markers,
    build_manifest,
    load_effective,
    resolve,
    resolve_layers,
    validate_settings,
)

RED_FIRST = os.environ.get("F29_WP5_RED_FIRST") == "1"
DUAL_RED_FIRST = os.environ.get("F29_WP4_DUAL_RED_FIRST") == "1"
FALLBACK_RED_FIRST = os.environ.get("F29_WP4_FALLBACK_RED_FIRST") == "1"
DUAL_MARKERS = {ENV_MASK_MODE: "dual_projection", ENV_MASK_SOURCES_READONLY: "1"}

_CASE_NOTES = {
    "test_priority_project_over_global": "优先级：项目级存在即整体采用（不逐键混合）",
    "test_priority_global_over_default": "优先级：无项目级 -> 全局级",
    "test_priority_default_fallback": "优先级：两层皆无 -> 内置默认",
    "test_schema_rejects_mask_without_migration": "跨字段：mask/dual 要求 migration=migrated",
    "test_schema_rejects_migrated_empty_pairs": "跨字段：migrated 要求 migrated_pairs 非空",
    "test_mask_excludes_sources_from_context": "加载清单：mask -> 源配置不进上下文但可读",
    "test_dual_projection_marks_projection": "加载清单：dual_projection -> 源作为只读投影、不计入上下文",
    "test_compat_includes_sources": "加载清单：compat -> 两套都加载",
    "test_token_mask_lower_than_compat": "上下文 token：mask 低于 compat（同夹具）",
    "test_initialized_false_skips_eureka_pairs": "eureka.initialized=false -> 不加载对标物",
    "test_invalid_layer_falls_back_with_errors": "非法层不参与生效且错误可见",
    "test_missing_sources_listed": "缺失配置面进入 missing（不伪造加载）",
}


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _settings_doc(scope, migration_mode, mask_mode, *, initialized=True, pairs=None):
    return {
        "schema_version": "1.0.0",
        "scope": scope,
        "eureka": {"initialized": initialized},
        "migration": {
            "mode": migration_mode,
            "sources": ["trae", "opencode"],
            "migrated_pairs": list(pairs if pairs is not None else (PAIRS if migration_mode == "migrated" else [])),
        },
        "mask": {"mode": mask_mode, "targets": ["trae", "opencode"]},
        "anchor_hotload": {"mode": "off", "anchors": []},
        "naming": {"auto": True, "prompt_ref": "config/naming-prompt.md"},
    }


class SettingsResolverTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="f29-wp5-")
        self.global_root = os.path.join(self.root, "_global")
        self.project = os.path.join(self.root, "proj")
        os.makedirs(self.project, exist_ok=True)
        # 最小夹具：eureka 六对标物 + 源两套
        for pair in PAIRS:
            _write(os.path.join(self.project, ".eureka", pair, "note.md"), f"eureka {pair}\n" * 3)
            _write(os.path.join(self.project, ".trae", pair, "note.md"), f"trae {pair}\n" * 5)
            _write(os.path.join(self.project, ".opencode", pair, "note.md"), f"opencode {pair}\n" * 7)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    # ---- priority ----
    def test_priority_project_over_global(self):
        project = _settings_doc("project", "compat", "compat")
        global_doc = _settings_doc("global", "migrated", "mask")
        source, settings = resolve_layers(project, global_doc, DEFAULT_SETTINGS)
        self.assertEqual(source, "project")
        self.assertEqual(settings, project)  # 整文件，不混合
        self.assertNotEqual(settings["mask"], global_doc["mask"])

    def test_priority_global_over_default(self):
        global_doc = _settings_doc("global", "compat", "compat")
        source, settings = resolve_layers(None, global_doc, DEFAULT_SETTINGS)
        self.assertEqual(source, "global")
        self.assertEqual(settings, global_doc)

    def test_priority_default_fallback(self):
        source, settings = resolve_layers(None, None, DEFAULT_SETTINGS)
        self.assertEqual(source, "default")
        self.assertEqual(settings["migration"]["mode"], "compat")

    # ---- schema ----
    def test_schema_rejects_mask_without_migration(self):
        doc = _settings_doc("project", "compat", "mask")
        self.assertTrue(validate_settings(doc))
        doc_ok = _settings_doc("project", "migrated", "mask")
        self.assertEqual(validate_settings(doc_ok), [])

    def test_schema_rejects_migrated_empty_pairs(self):
        doc = _settings_doc("project", "migrated", "mask", pairs=[])
        self.assertTrue(validate_settings(doc))

    # ---- manifest ----
    def test_mask_excludes_sources_from_context(self):
        settings = _settings_doc("project", "migrated", "mask")
        manifest = build_manifest(settings, self.project)
        source_loads = [i for i in manifest["loads"] if i["kind"] == "source"]
        self.assertEqual(len(source_loads), len(PAIRS) * 2)
        self.assertTrue(all(i["masked"] and not i["included"] for i in source_loads))
        self.assertTrue(all(i["readable"] for i in source_loads))
        self.assertFalse(any(".trae" in p or ".opencode" in p for p in manifest["context_paths"]))
        self.assertTrue(all(".eureka" in p for p in manifest["context_paths"]))

    def test_dual_projection_marks_projection(self):
        settings = _settings_doc("project", "migrated", "dual_projection")
        manifest = build_manifest(settings, self.project)
        source_loads = [i for i in manifest["loads"] if i["kind"] == "source"]
        self.assertTrue(all(i["projection"] and not i["included"] for i in source_loads))
        self.assertEqual(manifest["projection_paths"], [i["path"] for i in source_loads])

    def test_compat_includes_sources(self):
        settings = _settings_doc("project", "compat", "compat")
        manifest = build_manifest(settings, self.project)
        source_loads = [i for i in manifest["loads"] if i["kind"] == "source"]
        self.assertTrue(all(i["included"] for i in source_loads))
        self.assertTrue(any(".trae" in p for p in manifest["context_paths"]))
        self.assertTrue(any(".opencode" in p for p in manifest["context_paths"]))

    def test_token_mask_lower_than_compat(self):
        mask_manifest = build_manifest(_settings_doc("project", "migrated", "mask"), self.project)
        compat_manifest = build_manifest(_settings_doc("project", "compat", "compat"), self.project)
        self.assertGreater(mask_manifest["token_estimate"], 0)
        self.assertGreater(compat_manifest["token_estimate"], mask_manifest["token_estimate"])
        self.assertGreater(compat_manifest["file_count"], mask_manifest["file_count"])

    def test_initialized_false_skips_eureka_pairs(self):
        settings = _settings_doc("project", "compat", "compat", initialized=False)
        manifest = build_manifest(settings, self.project)
        self.assertEqual([i for i in manifest["loads"] if i["kind"] == "eureka"], [])
        self.assertFalse(any(".eureka" in p for p in manifest["context_paths"]))

    # ---- layer error handling ----
    def test_invalid_layer_falls_back_with_errors(self):
        bad = _settings_doc("project", "compat", "mask")  # invalid combo
        _write(os.path.join(self.project, ".eureka", "config", "settings.json"), json.dumps(bad))
        result = load_effective(self.project, self.global_root)
        self.assertEqual(result["source"], "default")
        self.assertTrue(any("mask.mode" in e or "migrated" in e for e in result["errors"]))

    def test_missing_sources_listed(self):
        shutil.rmtree(os.path.join(self.project, ".opencode"))
        manifest = build_manifest(_settings_doc("project", "compat", "compat"), self.project)
        self.assertFalse(any(".opencode" in i["path"] for i in manifest["loads"]))
        self.assertTrue(any(".opencode" in p for p in manifest["missing"]))

    # ---- end-to-end (filesystem) ----
    def test_resolve_reads_project_layer_from_disk(self):
        doc = _settings_doc("project", "migrated", "mask")
        _write(os.path.join(self.project, ".eureka", "config", "settings.json"), json.dumps(doc))
        result = resolve(self.project, self.global_root)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["source"], "project")
        self.assertEqual(result["manifest"]["mask_mode"], "mask")


_RED_COUNTERFACTUALS = {
    "test_mask_excludes_sources_from_context": lambda manifest: any(
        ".trae" in p for p in manifest["context_paths"]
    ),
    "test_dual_projection_marks_projection": lambda manifest: bool(
        [i for i in manifest["loads"] if i["kind"] == "source" and i["included"]]
    ),
    "test_token_mask_lower_than_compat": lambda manifest: manifest["token_estimate"] == 0,
}


class RedFirstTest(unittest.TestCase):
    """RED 反事实：证明上述判据不是恒真（用错误期望构造，必须抛 AssertionError）。"""

    def test_red_counterfactual_mask_context_contains_source(self):
        from 模块0_核适配层.u0_eureka_settings import build_manifest as bm
        root = tempfile.mkdtemp(prefix="f29-wp5-red-")
        try:
            for pair in PAIRS:
                _write(os.path.join(root, ".eureka", pair, "a.md"), "e")
                _write(os.path.join(root, ".trae", pair, "a.md"), "t")
            manifest = bm(_settings_doc("project", "migrated", "mask"), root)
            with self.assertRaises(AssertionError):
                assert any(".trae" in p for p in manifest["context_paths"]), "counterfactual"
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_red_counterfactual_token_nonzero(self):
        root = tempfile.mkdtemp(prefix="f29-wp5-red-")
        try:
            for pair in PAIRS:
                _write(os.path.join(root, ".eureka", pair, "a.md"), "e" * 100)
            manifest = build_manifest(_settings_doc("project", "migrated", "mask"), root)
            with self.assertRaises(AssertionError):
                assert manifest["token_estimate"] == 0, "counterfactual"
        finally:
            shutil.rmtree(root, ignore_errors=True)


class EnvMarkersTest(unittest.TestCase):
    """f29 WP4 / FC4 消费侧：`apply_env_markers` 三态 + marker 一致性。"""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="f29-wp4-dual-")
        self.project = os.path.join(self.root, "proj")
        os.makedirs(self.project, exist_ok=True)
        for pair in PAIRS:
            _write(os.path.join(self.project, ".eureka", pair, "note.md"), f"eureka {pair}\n" * 3)
            _write(os.path.join(self.project, ".trae", pair, "note.md"), f"trae {pair}\n" * 5)
            _write(os.path.join(self.project, ".opencode", pair, "note.md"), f"opencode {pair}\n" * 7)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def _source_loads(self, manifest):
        return [i for i in manifest["loads"] if i["kind"] == "source"]

    def test_dual_markers_readonly_projection(self):
        settings = _settings_doc("project", "migrated", "dual_projection")
        manifest = apply_env_markers(build_manifest(settings, self.project), dict(DUAL_MARKERS))
        source_loads = self._source_loads(manifest)
        self.assertEqual(len(source_loads), len(PAIRS) * 2)
        self.assertTrue(all(i["read_only"] for i in source_loads))
        self.assertTrue(all(i["projection"] for i in source_loads))
        self.assertTrue(all(not i["included"] and not i["masked"] for i in source_loads))
        self.assertFalse(any(".trae" in p or ".opencode" in p for p in manifest["context_paths"]))
        self.assertGreater(manifest["projection_char_count"], 0)
        self.assertGreater(manifest["projection_token_estimate"], 0)
        self.assertEqual(manifest["projection_mode"], "read_only")
        self.assertFalse(manifest["env_mismatch"])
        self.assertEqual(manifest["sources_readonly"], settings["mask"]["targets"])

    def test_dual_projection_token_below_compat(self):
        dual = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.project),
            dict(DUAL_MARKERS),
        )
        compat = build_manifest(_settings_doc("project", "compat", "compat"), self.project)
        self.assertLess(dual["projection_token_estimate"], compat["token_estimate"])
        self.assertGreater(dual["token_estimate"], 0)

    def test_mask_without_markers_unchanged(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "mask"), self.project), {}
        )
        source_loads = self._source_loads(manifest)
        self.assertTrue(all(i["masked"] and not i["included"] for i in source_loads))
        self.assertTrue(all(not i.get("projection") for i in source_loads))
        self.assertTrue(all(not i.get("read_only") for i in source_loads))
        self.assertNotIn("env_mismatch", manifest)

    def test_compat_without_markers_unchanged(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "compat", "compat"), self.project), {}
        )
        source_loads = self._source_loads(manifest)
        self.assertTrue(all(i["included"] for i in source_loads))
        self.assertTrue(all(not i.get("read_only") for i in source_loads))
        self.assertNotIn("env_mismatch", manifest)

    def test_env_dual_settings_compat_fail_closed(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "compat", "compat"), self.project),
            dict(DUAL_MARKERS),
        )
        source_loads = self._source_loads(manifest)
        self.assertTrue(all(i["masked"] and not i["included"] and not i["projection"] for i in source_loads))
        self.assertTrue(manifest["env_mismatch"])
        self.assertEqual(manifest["projection_mode"], "mismatch_fail_closed")
        self.assertEqual(manifest["projection_char_count"], 0)

    def test_env_dual_settings_mask_fail_closed(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "mask"), self.project),
            dict(DUAL_MARKERS),
        )
        source_loads = self._source_loads(manifest)
        self.assertTrue(all(i["masked"] and not i["included"] for i in source_loads))
        self.assertTrue(manifest["env_mismatch"])

    def test_settings_dual_without_markers_derives_projection(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.project), {}
        )
        source_loads = self._source_loads(manifest)
        self.assertTrue(all(i["read_only"] and i["projection"] for i in source_loads))
        self.assertTrue(all(not i["included"] and not i["masked"] for i in source_loads))
        self.assertFalse(manifest["env_mismatch"])
        self.assertEqual(manifest["projection_mode"], "read_only")
        self.assertGreater(manifest["projection_token_estimate"], 0)
        self.assertEqual(manifest["markers"]["source"], "settings")

    def test_resolve_reads_env_markers(self):
        doc = _settings_doc("project", "migrated", "dual_projection")
        _write(os.path.join(self.project, ".eureka", "config", "settings.json"), json.dumps(doc))
        result = resolve(self.project, os.path.join(self.root, "_global"), env=dict(DUAL_MARKERS))
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["markers"][ENV_MASK_MODE], "dual_projection")
        self.assertEqual(result["markers"][ENV_MASK_SOURCES_READONLY], "1")
        self.assertEqual(result["markers"]["source"], "env")
        self.assertEqual(result["manifest"]["projection_mode"], "read_only")
        self.assertGreater(result["manifest"]["projection_token_estimate"], 0)


class MarkerFallbackTest(unittest.TestCase):
    """D-WP4-1：eureka 侧无 marker 时，由 settings 推导三态（不 fail-closed）。"""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="f29-wp4-fallback-")
        self.project = self.root
        for pair in PAIRS:
            _write(os.path.join(self.project, ".eureka", pair, "note.md"), f"eureka {pair}\n" * 3)
            _write(os.path.join(self.project, ".trae", pair, "note.md"), f"trae {pair}\n" * 5)
            _write(os.path.join(self.project, ".opencode", pair, "note.md"), f"opencode {pair}\n" * 7)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def _source_loads(self, manifest):
        return [i for i in manifest["loads"] if i["kind"] == "source"]

    def test_fallback_dual_projection_readonly(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.project), {}
        )
        source_loads = self._source_loads(manifest)
        self.assertEqual(len(source_loads), len(PAIRS) * 2)
        self.assertTrue(all(i["read_only"] and i["projection"] for i in source_loads))
        self.assertTrue(all(not i["included"] and not i["masked"] for i in source_loads))
        self.assertFalse(any(".trae" in p or ".opencode" in p for p in manifest["context_paths"]))
        self.assertGreater(manifest["projection_token_estimate"], 0)
        self.assertEqual(manifest["projection_mode"], "read_only")
        self.assertFalse(manifest["env_mismatch"])
        self.assertEqual(manifest["markers"]["source"], "settings")

    def test_fallback_mask_masked(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "mask"), self.project), {}
        )
        source_loads = self._source_loads(manifest)
        self.assertTrue(all(i["masked"] and not i["included"] for i in source_loads))
        self.assertTrue(all(not i.get("projection") and not i.get("read_only") for i in source_loads))
        self.assertNotIn("env_mismatch", manifest)
        self.assertEqual(manifest["markers"]["source"], "settings")

    def test_fallback_compat_included(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "compat", "compat"), self.project), {}
        )
        source_loads = self._source_loads(manifest)
        self.assertTrue(all(i["included"] for i in source_loads))
        self.assertTrue(all(not i.get("read_only") for i in source_loads))
        self.assertNotIn("env_mismatch", manifest)
        self.assertEqual(manifest["markers"]["source"], "settings")

    def test_fallback_env_marker_wins_and_labels_env(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.project),
            dict(DUAL_MARKERS),
        )
        self.assertEqual(manifest["markers"]["source"], "env")
        self.assertEqual(manifest["projection_mode"], "read_only")

    def test_resolve_without_markers_derives_from_settings(self):
        doc = _settings_doc("project", "migrated", "dual_projection")
        _write(os.path.join(self.project, ".eureka", "config", "settings.json"), json.dumps(doc))
        result = resolve(self.project, os.path.join(self.root, "_global"), env={})
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["markers"]["source"], "settings")
        self.assertEqual(result["manifest"]["projection_mode"], "read_only")
        self.assertFalse(result["manifest"]["env_mismatch"])
        self.assertGreater(result["manifest"]["projection_token_estimate"], 0)


class MarkerFallbackRedFirstTest(unittest.TestCase):
    """RED 反事实：证明 D-WP4-1 判据有区分力（错误期望必须抛 AssertionError）。"""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="f29-wp4-fallback-red-")
        for pair in PAIRS:
            _write(os.path.join(self.root, ".eureka", pair, "a.md"), "e" * 40)
            _write(os.path.join(self.root, ".trae", pair, "a.md"), "t" * 80)
            _write(os.path.join(self.root, ".opencode", pair, "a.md"), "o" * 120)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_red_fallback_dual_is_fail_closed(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.root), {}
        )
        with self.assertRaises(AssertionError):
            assert manifest["projection_mode"] == "mismatch_fail_closed", "counterfactual"

    def test_red_fallback_dual_source_included(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.root), {}
        )
        with self.assertRaises(AssertionError):
            assert any(i["included"] for i in manifest["loads"] if i["kind"] == "source"), "counterfactual"

    def test_red_fallback_mask_not_masked(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "mask"), self.root), {}
        )
        with self.assertRaises(AssertionError):
            assert not any(i["masked"] for i in manifest["loads"] if i["kind"] == "source"), "counterfactual"

    def test_red_fallback_compat_not_included(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "compat", "compat"), self.root), {}
        )
        with self.assertRaises(AssertionError):
            assert not any(i["included"] for i in manifest["loads"] if i["kind"] == "source"), "counterfactual"

    def test_red_fallback_marker_source_env(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.root), {}
        )
        with self.assertRaises(AssertionError):
            assert manifest["markers"]["source"] == "env", "counterfactual"


class EnvMarkersRedFirstTest(unittest.TestCase):
    """RED 反事实：证明 WP4 消费侧判据有区分力（错误期望必须抛 AssertionError）。"""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="f29-wp4-dual-red-")
        for pair in PAIRS:
            _write(os.path.join(self.root, ".eureka", pair, "a.md"), "e" * 40)
            _write(os.path.join(self.root, ".trae", pair, "a.md"), "t" * 80)
            _write(os.path.join(self.root, ".opencode", pair, "a.md"), "o" * 120)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_red_dual_source_included(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.root),
            dict(DUAL_MARKERS),
        )
        with self.assertRaises(AssertionError):
            assert any(i["included"] for i in manifest["loads"] if i["kind"] == "source"), "counterfactual"

    def test_red_dual_projection_token_not_less_than_compat(self):
        dual = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "dual_projection"), self.root),
            dict(DUAL_MARKERS),
        )
        compat = build_manifest(_settings_doc("project", "compat", "compat"), self.root)
        with self.assertRaises(AssertionError):
            assert dual["projection_token_estimate"] >= compat["token_estimate"], "counterfactual"

    def test_red_mask_has_projection(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "migrated", "mask"), self.root), {}
        )
        with self.assertRaises(AssertionError):
            assert any(i.get("projection") for i in manifest["loads"] if i["kind"] == "source"), "counterfactual"

    def test_red_mismatch_not_fail_closed(self):
        manifest = apply_env_markers(
            build_manifest(_settings_doc("project", "compat", "compat"), self.root), dict(DUAL_MARKERS)
        )
        with self.assertRaises(AssertionError):
            assert not manifest.get("env_mismatch"), "counterfactual"


def _run_with_evidence(path, suite_name="settings"):
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    if suite_name == "env":
        if DUAL_RED_FIRST:
            suite.addTests(loader.loadTestsFromTestCase(EnvMarkersRedFirstTest))
            wp, criterion, mode, cls = "WP4", "FC4", "red", "EnvMarkersRedFirstTest"
        else:
            suite.addTests(loader.loadTestsFromTestCase(EnvMarkersTest))
            wp, criterion, mode, cls = "WP4", "FC4", "green", "EnvMarkersTest"
    elif suite_name == "fallback":
        if FALLBACK_RED_FIRST:
            suite.addTests(loader.loadTestsFromTestCase(MarkerFallbackRedFirstTest))
            wp, criterion, mode, cls = "WP4", "FC4", "red", "MarkerFallbackRedFirstTest"
        else:
            suite.addTests(loader.loadTestsFromTestCase(MarkerFallbackTest))
            wp, criterion, mode, cls = "WP4", "FC4", "green", "MarkerFallbackTest"
    else:
        if RED_FIRST:
            suite.addTests(loader.loadTestsFromTestCase(RedFirstTest))
            wp, criterion, mode, cls = "WP5", "FC5", "red", "RedFirstTest"
        else:
            suite.addTests(loader.loadTestsFromTestCase(SettingsResolverTest))
            wp, criterion, mode, cls = "WP5", "FC5", "green", "SettingsResolverTest"
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    payload = {
        "wp": wp,
        "criterion": criterion,
        "channel": "A",
        "mode": mode,
        "suite": cls,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "ok": result.wasSuccessful(),
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence")
    parser.add_argument("--suite", choices=("settings", "env", "fallback"), default="settings")
    args = parser.parse_args()
    if args.evidence:
        sys.exit(_run_with_evidence(args.evidence, args.suite))
    unittest.main(verbosity=2)
