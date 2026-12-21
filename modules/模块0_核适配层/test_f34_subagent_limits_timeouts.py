# -*- coding: utf-8 -*-
"""f34 G-5 · guard 从 ``subagent_limits.timeouts`` 读取 graceMs / confirmMs。

运行：
    ``python -m pytest modules/模块0_核适配层/test_f34_subagent_limits_timeouts.py -q``

判据：
1. 契约默认：graceMs=30000 / confirmMs=5000；
2. 自定义契约值生效；
3. 缺失字段按契约 defaults / 内置默认补齐；
4. 非法值（负数 / 非整数 / bool）与契约文件缺失 = fail-loud（禁止静默兜底）；
5. CLI 显式覆盖优先；``--window-ms`` 等既有窗口语义不变；
6. 红先证：非法值不得被静默替换为默认。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

import f34_hang_guard as guard_mod  # noqa: E402

RED = os.environ.get("F34_G5_RED") == "1"


def _write_limits(tmp: str, payload) -> str:
    path = os.path.join(tmp, "subagent_limits.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    return path


def _schema(timeouts=None, defaults_timeouts=None):
    payload = {
        "properties": {
            "timeouts": {"properties": timeouts or {}},
            "defaults": {"properties": {"timeouts": {"properties": defaults_timeouts or {}}}},
        }
    }
    return payload


class TestContractDefaults(unittest.TestCase):
    def test_default_path_returns_contract_defaults(self):
        values = guard_mod.load_subagent_timeout_defaults()
        self.assertEqual(values["graceMs"], 30000)
        self.assertEqual(values["confirmMs"], 5000)

    def test_custom_values_are_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_limits(
                tmp,
                _schema(timeouts={"graceMs": {"default": 1234}, "confirmMs": {"default": 5678}}),
            )
            values = guard_mod.load_subagent_timeout_defaults(path)
            self.assertEqual(values, {"graceMs": 1234, "confirmMs": 5678})

    def test_missing_field_falls_back_to_defaults_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_limits(
                tmp,
                {
                    "properties": {
                        "timeouts": {"properties": {"graceMs": {"default": 777}}},
                        "defaults": {
                            "properties": {
                                "timeouts": {
                                    "properties": {
                                        "graceMs": {"default": 1111},
                                        "confirmMs": {"default": 2222},
                                    }
                                }
                            }
                        },
                    }
                },
            )
            values = guard_mod.load_subagent_timeout_defaults(path)
            self.assertEqual(values["graceMs"], 777)
            self.assertEqual(values["confirmMs"], 2222)

    def test_missing_both_falls_back_to_builtin_contract_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_limits(tmp, _schema())
            values = guard_mod.load_subagent_timeout_defaults(path)
            self.assertEqual(values["graceMs"], guard_mod.DEFAULT_GRACE_MS)
            self.assertEqual(values["confirmMs"], guard_mod.DEFAULT_CONFIRM_MS)


class TestFailLoud(unittest.TestCase):
    def _assert_invalid(self, value):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_limits(
                tmp, _schema(timeouts={"graceMs": {"default": value}})
            )
            with self.assertRaises(guard_mod.HangGuardError):
                guard_mod.load_subagent_timeout_defaults(path)

    def test_negative_rejected(self):
        self._assert_invalid(-1)

    def test_string_rejected(self):
        self._assert_invalid("30000")

    def test_bool_rejected(self):
        self._assert_invalid(True)

    def test_missing_contract_file_rejected(self):
        missing = os.path.join(tempfile.gettempdir(), "missing-subagent-limits.json")
        with self.assertRaises(guard_mod.HangGuardError):
            guard_mod.load_subagent_timeout_defaults(missing)


class TestConfigIntegration(unittest.TestCase):
    def test_config_from_args_uses_contract_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_limits(
                tmp,
                _schema(timeouts={"graceMs": {"default": 4321}, "confirmMs": {"default": 8765}}),
            )
            args = guard_mod._build_parser().parse_args(["--subagent-limits", path])
            config = guard_mod.config_from_args(args)
            self.assertEqual(config.grace_ms, 4321)
            self.assertEqual(config.confirm_ms, 8765)
            self.assertEqual(config.window_ms, guard_mod.DEFAULT_WINDOW_MS)

    def test_cli_explicit_override_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_limits(
                tmp,
                _schema(timeouts={"graceMs": {"default": 4321}, "confirmMs": {"default": 8765}}),
            )
            args = guard_mod._build_parser().parse_args(
                ["--subagent-limits", path, "--grace-ms", "99", "--confirm-ms", "98"]
            )
            config = guard_mod.config_from_args(args)
            self.assertEqual(config.grace_ms, 99)
            self.assertEqual(config.confirm_ms, 98)

    def test_cli_invalid_override_rejected(self):
        args = guard_mod._build_parser().parse_args(["--grace-ms", "-5"])
        with self.assertRaises(guard_mod.HangGuardError):
            guard_mod.config_from_args(args)

    def test_existing_window_semantics_unchanged(self):
        args = guard_mod._build_parser().parse_args(["--window-ms", "123456"])
        config = guard_mod.config_from_args(args)
        self.assertEqual(config.window_ms, 123456)
        self.assertEqual(config.grace_ms, 30000)
        self.assertEqual(config.confirm_ms, 5000)


class TestRedFirst(unittest.TestCase):
    def test_red_first_invalid_is_not_silently_defaulted(self):
        if not RED:
            self.skipTest("仅红先证跑")
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_limits(
                tmp, _schema(timeouts={"graceMs": {"default": -1}})
            )
            # 反事实断言：非法值若被静默替换成默认，说明 fail-loud 无区分力。
            self.assertEqual(
                guard_mod.load_subagent_timeout_defaults(path)["graceMs"],
                guard_mod.DEFAULT_GRACE_MS,
            )


if __name__ == "__main__":
    unittest.main()
