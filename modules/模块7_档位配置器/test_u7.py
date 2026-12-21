"""U7 档位配置器——契约自测（T1–T9）。

覆盖闭合判据:
    T1 三档 load_preset 字段值 == presets.json
    T2 compile_to_u3_strategy 三档编译产物字段值
    T3 self_compaction_gate 三档真值（常规档 False / 指挥档 True / 狂奔档 True）
    T4 缺失 self_compaction_exposed 键 → 归一 False
    T5 未知档位 → PresetNotFoundError（load_preset 与 self_compaction_gate 两处）
    T6 非法 permission_default / 字段缺失 → PresetCompileError
    T7 DISPLAY_TO_PRESET 三映射 + PRESET_TO_DISPLAY 反查自洽
    T8 签名与 public/interface_stub/U7_mode_configurator.pyi 对齐
    T9 真值源唯一性（三档键集 == presets.json；模块内无第二份档位取值字面量）

运行方式:
    python -m pytest modules/模块7_档位配置器/test_u7.py -q
"""

import dataclasses
import inspect
import json
import os
import pathlib
import re
import sys
import tempfile
import unittest

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import u7_mode_configurator as u7  # noqa: E402

_MODULE_DIR = pathlib.Path(__file__).resolve().parent
_PROJECT_ROOT = _MODULE_DIR.parent.parent
_PRESETS_PATH = (
    _PROJECT_ROOT / "public" / "config_template" / "governance_mode_preset.presets.json"
)

_TIERS = ("常规档", "指挥档", "指挥·议会档", "狂奔档")

_PRESET_FIELDS = (
    "mode_name",
    "ec7_enabled",
    "permission_default",
    "auto_continue",
    "review_court_active",
    "description",
    "self_compaction_exposed",
)

_STRATEGY_FIELDS = (
    "decision_rules",
    "default_reply",
    "ec7_enabled",
    "auto_continue",
    "review_court_active",
    "decision_source",
    "human_approval_required",
)


def _true_presets_path():
    override = os.environ.get(u7.ENV_PRESETS_PATH)
    return pathlib.Path(override) if override else _PRESETS_PATH


def _truth_modes():
    return json.loads(_true_presets_path().read_text(encoding="utf-8"))["modes"]


def _modes_with_q1():
    """三档+第四档注入 f26-Q1 冻结取值（模拟契约 patch 后的 presets 实例）。

    public presets 现仍无这两字段（只留给 patch）；本 helper 构造带显式取值的
    真值源，用于验证 load_preset 的读取/编译链路（非缺字段归一分支）。
    """
    q1 = {
        "常规档": ("human_approved", True),
        "指挥档": ("human_approved", True),
        "指挥·议会档": ("human_approved", True),
        "狂奔档": ("preauthorized", False),
    }
    modes = {}
    for tier, entry in _truth_modes().items():
        merged = dict(entry)
        decision_source, human_approval_required = q1[tier]
        merged["decision_source"] = decision_source
        merged["human_approval_required"] = human_approval_required
        modes[tier] = merged
    return modes


class _PresetPathMixin:
    def setUp(self):
        self._saved_env = os.environ.get(u7.ENV_PRESETS_PATH)

    def tearDown(self):
        if self._saved_env is None:
            os.environ.pop(u7.ENV_PRESETS_PATH, None)
        else:
            os.environ[u7.ENV_PRESETS_PATH] = self._saved_env


class TestT1LoadPresetFields(_PresetPathMixin, unittest.TestCase):
    def test_three_tiers_match_truth_source(self):
        modes = _truth_modes()
        for tier in _TIERS:
            with self.subTest(tier=tier):
                preset = u7.load_preset(tier)
                self.assertIsInstance(preset, u7.RulesetPreset)
                for field in _PRESET_FIELDS:
                    self.assertEqual(
                        getattr(preset, field),
                        modes[tier][field],
                        msg=f"{tier}.{field}",
                    )

    def test_dataclass_field_order_matches_stub(self):
        names = tuple(f.name for f in dataclasses.fields(u7.RulesetPreset))
        self.assertEqual(
            names,
            _PRESET_FIELDS + ("decision_source", "human_approval_required"),
        )


class TestT2CompileStrategy(_PresetPathMixin, unittest.TestCase):
    def test_three_tiers_compiled(self):
        expected = {
            "常规档": {
                "default_reply": "ask",
                "ec7_enabled": True,
                "auto_continue": False,
                "review_court_active": True,
            },
            "指挥档": {
                "default_reply": "allow",
                "ec7_enabled": True,
                "auto_continue": True,
                "review_court_active": True,
            },
            "指挥·议会档": {
                "default_reply": "allow",
                "ec7_enabled": True,
                "auto_continue": True,
                "review_court_active": True,
            },
            "狂奔档": {
                "default_reply": "allow",
                "ec7_enabled": False,
                "auto_continue": True,
                "review_court_active": True,
            },
        }
        for tier, want in expected.items():
            with self.subTest(tier=tier):
                strategy = u7.compile_to_u3_strategy(u7.load_preset(tier))
                self.assertIsInstance(strategy, u7.U3Strategy)
                got = {
                    "default_reply": strategy.default_reply,
                    "ec7_enabled": strategy.ec7_enabled,
                    "auto_continue": strategy.auto_continue,
                    "review_court_active": strategy.review_court_active,
                }
                self.assertEqual(got, want)

    def test_decision_rules_reflect_preset(self):
        strategy = u7.compile_to_u3_strategy(u7.load_preset("狂奔档"))
        self.assertIsInstance(strategy.decision_rules, list)
        self.assertIn("permission_default=allow", strategy.decision_rules)
        self.assertIn("ec7_enabled=false", strategy.decision_rules)
        self.assertIn("auto_continue=true", strategy.decision_rules)
        self.assertIn("review_court_active=true", strategy.decision_rules)


class TestT3SelfCompactionGate(_PresetPathMixin, unittest.TestCase):
    def test_three_tiers_gate(self):
        for tier, want in (
            ("常规档", False),
            ("指挥档", True),
            ("指挥·议会档", True),
            ("狂奔档", True),
        ):
            with self.subTest(tier=tier):
                got = u7.self_compaction_gate(tier)
                self.assertIs(got, want)

    def test_gate_same_source_as_preset_field(self):
        for tier in _TIERS:
            with self.subTest(tier=tier):
                self.assertIs(
                    u7.self_compaction_gate(tier),
                    u7.load_preset(tier).self_compaction_exposed,
                )


class TestT4MissingFieldNormalization(_PresetPathMixin, unittest.TestCase):
    def test_missing_self_compaction_exposed_defaults_false(self):
        modes = _truth_modes()
        entry = dict(modes["指挥档"])
        entry.pop("self_compaction_exposed")
        document = {"modes": {tier: dict(modes[tier]) for tier in _TIERS}}
        document["modes"]["指挥档"] = entry

        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "presets.json"
            target.write_text(
                json.dumps(document, ensure_ascii=False), encoding="utf-8"
            )
            os.environ[u7.ENV_PRESETS_PATH] = str(target)

            preset = u7.load_preset("指挥档")
            self.assertIs(preset.self_compaction_exposed, False)
            self.assertIs(u7.self_compaction_gate("指挥档"), False)


class TestT5UnknownPreset(_PresetPathMixin, unittest.TestCase):
    def test_load_preset_unknown_raises(self):
        with self.assertRaises(u7.PresetNotFoundError):
            u7.load_preset("不存在的档位")

    def test_self_compaction_gate_unknown_raises(self):
        with self.assertRaises(u7.PresetNotFoundError):
            u7.self_compaction_gate("不存在的档位")

    def test_missing_truth_source_raises(self):
        os.environ[u7.ENV_PRESETS_PATH] = str(
            pathlib.Path(tempfile.gettempdir()) / "u7_absent_presets_9f3c1d.json"
        )
        with self.assertRaises(u7.PresetNotFoundError):
            u7.load_preset("常规档")

    def test_invalid_json_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "broken.json"
            target.write_text("{not json", encoding="utf-8")
            os.environ[u7.ENV_PRESETS_PATH] = str(target)
            with self.assertRaises(u7.PresetNotFoundError):
                u7.load_preset("常规档")


class TestT6CompileErrors(unittest.TestCase):
    def _preset(self, **overrides):
        base = dict(
            mode_name="常规档",
            ec7_enabled=True,
            permission_default="ask",
            auto_continue=False,
            review_court_active=True,
            description="基线",
            self_compaction_exposed=False,
        )
        base.update(overrides)
        return u7.RulesetPreset(**base)

    def test_illegal_permission_default_raises(self):
        with self.assertRaises(u7.PresetCompileError):
            u7.compile_to_u3_strategy(self._preset(permission_default="block"))

    def test_non_bool_field_raises(self):
        with self.assertRaises(u7.PresetCompileError):
            u7.compile_to_u3_strategy(self._preset(ec7_enabled="true"))

    def test_missing_field_raises(self):
        class _Partial:
            mode_name = "常规档"
            permission_default = "ask"

        with self.assertRaises(u7.PresetCompileError):
            u7.compile_to_u3_strategy(_Partial())


class TestT7DisplayMapping(unittest.TestCase):
    def test_display_to_preset(self):
        self.assertEqual(
            u7.DISPLAY_TO_PRESET,
            {
                "贤者": "常规档",
                "指挥": "指挥档",
                "指挥·议会": "指挥·议会档",
                "疯狂": "狂奔档",
            },
        )

    def test_reverse_view_consistent(self):
        for display, preset in u7.DISPLAY_TO_PRESET.items():
            self.assertEqual(u7.PRESET_TO_DISPLAY[preset], display)
        self.assertEqual(len(u7.PRESET_TO_DISPLAY), len(u7.DISPLAY_TO_PRESET))


class TestT8SignatureAlignment(unittest.TestCase):
    def test_load_preset_signature(self):
        params = inspect.signature(u7.load_preset).parameters
        self.assertEqual(list(params), ["preset_name"])
        self.assertEqual(str(params["preset_name"].annotation), "str")
        self.assertEqual(
            str(inspect.signature(u7.load_preset).return_annotation), "RulesetPreset"
        )

    def test_self_compaction_gate_signature(self):
        signature = inspect.signature(u7.self_compaction_gate)
        self.assertEqual(list(signature.parameters), ["mode_name"])
        self.assertEqual(
            str(signature.parameters["mode_name"].annotation), "str"
        )
        self.assertEqual(str(signature.return_annotation), "bool")

    def test_compile_signature(self):
        signature = inspect.signature(u7.compile_to_u3_strategy)
        self.assertEqual(list(signature.parameters), ["preset"])
        self.assertEqual(
            str(signature.parameters["preset"].annotation), "RulesetPreset"
        )
        self.assertEqual(str(signature.return_annotation), "U3Strategy")

    def test_strategy_field_order(self):
        names = tuple(f.name for f in dataclasses.fields(u7.U3Strategy))
        self.assertEqual(names, _STRATEGY_FIELDS)


class TestT9TruthSourceUniqueness(unittest.TestCase):
    def test_tier_keys_equal_truth_source(self):
        modes = _truth_modes()
        self.assertEqual(set(modes), set(_TIERS))
        for tier in _TIERS:
            self.assertEqual(u7.load_preset(tier).mode_name, tier)

    def test_module_has_no_second_tier_literal_table(self):
        source = pathlib.Path(u7.__file__).read_text(encoding="utf-8")
        forbidden_keys = (
            "mode_name",
            "ec7_enabled",
            "permission_default",
            "auto_continue",
            "review_court_active",
            "self_compaction_exposed",
        )
        for key in forbidden_keys:
            pattern = re.compile(r"""["']%s["']\s*:""" % re.escape(key))
            self.assertIsNone(
                pattern.search(source),
                msg=f"模块实现出现档位取值字面量键: {key}",
            )

    def test_mapping_only_in_module7(self):
        source = pathlib.Path(u7.__file__).read_text(encoding="utf-8")
        for display, preset in u7.DISPLAY_TO_PRESET.items():
            self.assertIn(f'"{display}": "{preset}"', source)


class TestT10Q1Semantics(_PresetPathMixin, unittest.TestCase):
    """f26-Q1 四表面语义分离：U7 编译面语义（A1/A2/C1 静态部分）。"""

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        target = pathlib.Path(self._tmp.name) / "presets_q1.json"
        target.write_text(
            json.dumps({"modes": _modes_with_q1()}, ensure_ascii=False),
            encoding="utf-8",
        )
        os.environ[u7.ENV_PRESETS_PATH] = str(target)

    def test_command_tier_is_human_approved(self):
        preset = u7.load_preset("指挥档")
        self.assertEqual(preset.decision_source, "human_approved")
        self.assertIs(preset.human_approval_required, True)

    def test_madness_tier_preauthorized_but_governance_active(self):
        preset = u7.load_preset("狂奔档")
        self.assertEqual(preset.decision_source, "preauthorized")
        self.assertIs(preset.human_approval_required, False)
        self.assertIs(preset.review_court_active, True)

    def test_sage_tier_is_human_approved(self):
        preset = u7.load_preset("常规档")
        self.assertEqual(preset.decision_source, "human_approved")
        self.assertIs(preset.human_approval_required, True)

    def test_compiled_strategy_carries_q1_fields_and_rules(self):
        strategy = u7.compile_to_u3_strategy(u7.load_preset("狂奔档"))
        self.assertEqual(strategy.decision_source, "preauthorized")
        self.assertIs(strategy.human_approval_required, False)
        self.assertIn("decision_source=preauthorized", strategy.decision_rules)
        self.assertIn("human_approval_required=false", strategy.decision_rules)
        rules = strategy.decision_rules
        self.assertLess(
            rules.index("review_court_active=true"),
            rules.index("decision_source=preauthorized"),
        )
        self.assertLess(
            rules.index("decision_source=preauthorized"),
            rules.index("human_approval_required=false"),
        )

    def test_accessor_matches_preset_field(self):
        self.assertIs(u7.is_human_approval_required("指挥档"), True)
        self.assertIs(u7.is_human_approval_required("狂奔档"), False)
        for tier in _TIERS:
            with self.subTest(tier=tier):
                self.assertIs(
                    u7.is_human_approval_required(tier),
                    u7.load_preset(tier).human_approval_required,
                )

    def test_accessor_unknown_tier_raises(self):
        with self.assertRaises(u7.PresetNotFoundError):
            u7.is_human_approval_required("不存在的档位")


class TestT11Q1Normalization(_PresetPathMixin, unittest.TestCase):
    """缺字段归一 + 非法取值 → PresetCompileError（A3 静态部分）。"""

    def _use_modes(self, modes):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        target = pathlib.Path(tmp.name) / "presets.json"
        target.write_text(
            json.dumps({"modes": modes}, ensure_ascii=False), encoding="utf-8"
        )
        os.environ[u7.ENV_PRESETS_PATH] = str(target)

    def _copied_modes(self):
        return {tier: dict(entry) for tier, entry in _truth_modes().items()}

    def test_missing_both_fields_defaults_human_approved_true(self):
        modes = self._copied_modes()
        modes["指挥档"].pop("decision_source", None)
        modes["指挥档"].pop("human_approval_required", None)
        self._use_modes(modes)
        preset = u7.load_preset("指挥档")
        self.assertEqual(preset.decision_source, "human_approved")
        self.assertIs(preset.human_approval_required, True)
        self.assertIs(u7.is_human_approval_required("指挥档"), True)

    def test_bogus_decision_source_raises_compile_error(self):
        modes = self._copied_modes()
        modes["指挥档"]["decision_source"] = "bogus"
        self._use_modes(modes)
        with self.assertRaises(u7.PresetCompileError):
            u7.load_preset("指挥档")

    def test_non_bool_human_approval_required_raises_compile_error(self):
        modes = self._copied_modes()
        modes["指挥档"]["human_approval_required"] = "yes"
        self._use_modes(modes)
        with self.assertRaises(u7.PresetCompileError):
            u7.load_preset("指挥档")

    def test_compile_rejects_bogus_decision_source(self):
        preset = u7.RulesetPreset(
            mode_name="常规档",
            ec7_enabled=True,
            permission_default="ask",
            auto_continue=False,
            review_court_active=True,
            description="基线",
            decision_source="bogus",
        )
        with self.assertRaises(u7.PresetCompileError):
            u7.compile_to_u3_strategy(preset)

    def test_compile_rejects_non_bool_human_approval_required(self):
        preset = u7.RulesetPreset(
            mode_name="常规档",
            ec7_enabled=True,
            permission_default="ask",
            auto_continue=False,
            review_court_active=True,
            description="基线",
            human_approval_required="yes",
        )
        with self.assertRaises(u7.PresetCompileError):
            u7.compile_to_u3_strategy(preset)


class TestT12CouncilTier(_PresetPathMixin, unittest.TestCase):
    """2026-12-08：第四档「指挥·议会档」——字段与指挥档等值 + 映射/访问器。"""

    def test_council_preset_equals_command_except_name_and_description(self):
        council = u7.load_preset("指挥·议会档")
        command = u7.load_preset("指挥档")
        c = dataclasses.asdict(council)
        k = dataclasses.asdict(command)
        c.pop("mode_name")
        c.pop("description")
        k.pop("mode_name")
        k.pop("description")
        self.assertEqual(c, k)

    def test_council_tier_mapping(self):
        self.assertEqual(u7.TIER_TO_PRESET["council"], "指挥·议会档")
        self.assertEqual(u7.PRESET_TO_TIER["指挥·议会档"], "council")
        self.assertEqual(u7.PRESET_TO_DISPLAY["指挥·议会档"], "指挥·议会")

    def test_council_human_approval_required_true(self):
        self.assertIs(u7.is_human_approval_required("指挥·议会档"), True)

    def test_council_self_compaction_gate_true(self):
        self.assertIs(u7.self_compaction_gate("指挥·议会档"), True)


@pytest.mark.skipif(
    os.environ.get("F26_RED_FIRST") != "1",
    reason="红先证反事实用例：仅 F26_RED_FIRST=1 时运行，GREEN 侧必须 skip",
)
def test_red_first_madness_claims_human_approval():
    """反事实：在 Q1 冻结语义（狂奔档 preauthorized/False）下断言其需人类批准。

    真实语义 human_approval_required 为 False，故本用例在 RED 跑应 AssertionError。
    GREEN 跑由 skipif 排除。使用注入 temp 真值源以复现 patch 后的三档取值。
    """
    saved = os.environ.get(u7.ENV_PRESETS_PATH)
    tmp = tempfile.TemporaryDirectory()
    try:
        target = pathlib.Path(tmp.name) / "presets_q1.json"
        target.write_text(
            json.dumps({"modes": _modes_with_q1()}, ensure_ascii=False),
            encoding="utf-8",
        )
        os.environ[u7.ENV_PRESETS_PATH] = str(target)
        preset = u7.load_preset("狂奔档")
        assert preset.human_approval_required is True
    finally:
        if saved is None:
            os.environ.pop(u7.ENV_PRESETS_PATH, None)
        else:
            os.environ[u7.ENV_PRESETS_PATH] = saved
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
