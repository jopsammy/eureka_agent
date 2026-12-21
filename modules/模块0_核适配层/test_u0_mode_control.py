# -*- coding: utf-8 -*-
"""F3-A：UI 唯一模式通道的机器令牌 + 最简审计（通道 A）。

覆盖：
    A1 令牌门：无令牌 / 错令牌 → 403（不应用、不写审计）；正确令牌 → 200。
    A2 审计：成功切换写一行；非法模式 0 行；append-only；ts ISO8601。
    A3 GET /api/governance/mode 保持公开只读。
    A4 治理联动：疯狂档 contract 免人类裁决；切回常规档后恢复必须人类裁决。
    A5 审计写失败 → 回滚档位 + 500 映射。

红先证（反事实断言，期望 AssertionError）：
    $env:F3_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_mode_control.py -q -k red_first
"""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_PROJECT_ROOT = os.path.dirname(_PACKAGE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

from 模块0_核适配层 import u0_http_bridge as bridge  # noqa: E402
from 模块0_核适配层 import u0_mode_control as mode_control  # noqa: E402
from 模块0_核适配层 import u0_prompt_segment_sink as segment_sink_mod  # noqa: E402
from 模块0_核适配层.prompt_segments import collect_segments  # noqa: E402
from 模块0_核适配层.prompt_segments import council_discipline as council_mod  # noqa: E402
from 模块0_核适配层.prompt_segments.command_discipline import (  # noqa: E402
    COMMAND_DISCIPLINE_TEXT,
)
from 模块3_控制面闸门 import madoka_orchestrator as mo  # noqa: E402
from 模块3_控制面闸门 import u7_mode_runtime as runtime  # noqa: E402
from 模块7_档位配置器 import u7_mode_configurator as u7  # noqa: E402

_PUBLIC_PRESETS = os.path.join(
    _PROJECT_ROOT, "public", "config_template", "governance_mode_preset.presets.json"
)

_MISSING = object()
_GOOD_TOKEN = "unit-test-token"


class _FakeHandler:
    """最小 handler 替身：只暴露被测端点用到的 IO。"""

    _mode_runtime = staticmethod(bridge._BridgeHandler._mode_runtime)

    def __init__(self, body=None, token=_MISSING):
        self.headers = {}
        if token is not _MISSING and token is not None:
            self.headers["X-Eureka-Mode-Token"] = token
        self._body = dict(body or {})
        self.json_responses = []
        self.success_responses = []

    def _read_json_body(self):
        return dict(self._body)

    def _send_json(self, status, payload, extra_headers=None):
        self.json_responses.append({"status": status, "payload": payload})

    def _send_success(self, result):
        self.success_responses.append(result)


def _apply(handler):
    bridge._BridgeHandler._handle_apply_mode(handler, {})


def _get_mode(handler):
    bridge._BridgeHandler._handle_get_mode(handler, {})


def _get_council(handler):
    bridge._BridgeHandler._handle_get_council_prompt(handler, {})


def _put_council(handler):
    bridge._BridgeHandler._handle_put_council_prompt(handler, {})


def _reset_council(handler):
    bridge._BridgeHandler._handle_reset_council_prompt(handler, {})


def _write_council_presets(tmpdir):
    """构造含第四档的临时 presets（public 未落盘前跑议会档测试用；不改 public）。"""
    with open(_PUBLIC_PRESETS, "r", encoding="utf-8") as handle:
        document = json.load(handle)
    modes = document["modes"]
    if "指挥·议会档" not in modes:
        council = dict(modes["指挥档"])
        council["mode_name"] = "指挥·议会档"
        council["description"] = "议会（测试临时真值）"
        modes["指挥·议会档"] = council
    document["version"] = "1.2.0"
    target = os.path.join(tmpdir, "presets_council.json")
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(document, handle, ensure_ascii=False)
    return target


class ModeControlBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.token_path = os.path.join(self.tmp.name, "bridge_mode_token")
        self.audit_path = os.path.join(self.tmp.name, "mode_switch.jsonl")
        self.mode_state_path = os.path.join(self.tmp.name, "bridge_mode.json")
        self._env = mock.patch.dict(
            os.environ,
            {
                mode_control.TOKEN_PATH_ENV: self.token_path,
                mode_control.AUDIT_PATH_ENV: self.audit_path,
                mode_control.MODE_STATE_ENV: self.mode_state_path,
                mode_control.TOKEN_ENV: _GOOD_TOKEN,
            },
            clear=False,
        )
        self._env.start()
        mode_control.reset_for_test()
        runtime.reset_runtime()
        self._sink = mock.patch.object(
            bridge._segment_sink, "write_active_segment", return_value=""
        )
        self._sink.start()
        self._run_async = mock.patch.object(
            bridge, "_run_async", lambda coro: coro.close()
        )
        self._run_async.start()

    def tearDown(self):
        self._run_async.stop()
        self._sink.stop()
        runtime.reset_runtime()
        mode_control.reset_for_test()
        self._env.stop()
        self.tmp.cleanup()

    def _audit_lines(self):
        if not os.path.exists(self.audit_path):
            return []
        with open(self.audit_path, "r", encoding="utf-8") as handle:
            return [line for line in handle.read().splitlines() if line.strip()]

    def _switch(self, mode):
        handler = _FakeHandler({"mode": mode}, token=_GOOD_TOKEN)
        _apply(handler)
        return handler


class TestTokenGate(ModeControlBase):
    def test_missing_token_is_403_without_apply_or_audit(self):
        handler = _FakeHandler({"mode": "madness"})
        _apply(handler)
        self.assertEqual(handler.json_responses[-1]["status"], 403)
        self.assertEqual(handler.success_responses, [])
        self.assertIsNone(runtime.get_strategy())
        self.assertEqual(self._audit_lines(), [])

    def test_wrong_token_is_403_without_apply_or_audit(self):
        handler = _FakeHandler({"mode": "madness"}, token="wrong-token")
        _apply(handler)
        self.assertEqual(handler.json_responses[-1]["status"], 403)
        self.assertEqual(handler.success_responses, [])
        self.assertIsNone(runtime.get_strategy())
        self.assertEqual(self._audit_lines(), [])

    def test_correct_token_applies_mode(self):
        handler = self._switch("madness")
        self.assertEqual(handler.json_responses, [])
        payload = handler.success_responses[-1]
        self.assertEqual(payload["mode"], "狂奔档")
        self.assertEqual(payload["default_reply"], "allow")
        self.assertFalse(payload["ec7_enabled"])
        self.assertEqual(runtime.get_mode_name(), "狂奔档")

    def test_get_mode_stays_public(self):
        handler = _FakeHandler()
        _get_mode(handler)
        self.assertEqual(handler.json_responses, [])
        payload = handler.success_responses[-1]
        self.assertEqual(payload["mode"], "常规档")
        self.assertIs(payload["active"], False)

    def test_sidecar_exposes_token_path_not_token(self):
        sidecar = os.path.join(self.tmp.name, "bridge_instance.json")
        with mock.patch.dict(
            os.environ, {"EUREKA_BRIDGE_SIDECAR_PATH": sidecar}, clear=False
        ):
            path = bridge.write_bridge_instance_sidecar(12345)
        self.assertEqual(path, sidecar)
        with open(sidecar, "r", encoding="utf-8") as handle:
            raw = handle.read()
        payload = json.loads(raw)
        self.assertEqual(payload["modeControlTokenPath"], self.token_path)
        self.assertNotIn(_GOOD_TOKEN, raw)


class TestCouncilPromptEndpoints(ModeControlBase):
    """2026-12-08：指挥·议会档议会提示词 GET/PUT/reset（令牌门 + active 段联动）。"""

    def setUp(self):
        # 在基类 mock write_active_segment 之前捕获真实写入器（否则 side_effect 自指）。
        self._real_write = segment_sink_mod.write_active_segment
        super().setUp()
        self.council_override = os.path.join(self.tmp.name, "council_override.md")
        self.segment_path = os.path.join(self.tmp.name, "active_council.md")
        self._council_env = mock.patch.dict(
            os.environ,
            {
                council_mod.ENV_COUNCIL_OVERRIDE_PATH: self.council_override,
                u7.ENV_PRESETS_PATH: _write_council_presets(self.tmp.name),
                segment_sink_mod.PROMPT_SEGMENT_PATH_ENV: self.segment_path,
            },
            clear=False,
        )
        self._council_env.start()
        # 基类把 write_active_segment mock 成返回 ""；改回真实写入器以便断言 active.md。
        bridge._segment_sink.write_active_segment.side_effect = self._real_write
        runtime.reset_runtime()

    def tearDown(self):
        self._council_env.stop()
        super().tearDown()

    def _segment_text(self):
        try:
            with open(self.segment_path, "r", encoding="utf-8") as handle:
                return handle.read()
        except FileNotFoundError:
            return ""

    def _override_text(self):
        with open(self.council_override, "r", encoding="utf-8") as handle:
            return handle.read()

    def test_get_stays_public_readonly(self):
        handler = _FakeHandler()
        _get_council(handler)
        self.assertEqual(handler.json_responses, [])
        payload = handler.success_responses[-1]
        self.assertEqual(payload["override"], "")
        self.assertIs(payload["is_default"], True)
        self.assertEqual(payload["effective"], payload["default"])
        self.assertEqual(payload["default"], council_mod.COUNCIL_DISCIPLINE_DEFAULT_TEXT)

    def test_put_missing_token_is_403_without_write(self):
        handler = _FakeHandler({"text": "覆盖"})
        _put_council(handler)
        self.assertEqual(handler.json_responses[-1]["status"], 403)
        self.assertEqual(handler.success_responses, [])
        self.assertFalse(os.path.exists(self.council_override))

    def test_put_wrong_token_is_403_without_write(self):
        handler = _FakeHandler({"text": "覆盖"}, token="wrong-token")
        _put_council(handler)
        self.assertEqual(handler.json_responses[-1]["status"], 403)
        self.assertFalse(os.path.exists(self.council_override))

    def test_put_with_token_writes_override(self):
        handler = _FakeHandler({"text": "覆盖A"}, token=_GOOD_TOKEN)
        _put_council(handler)
        self.assertEqual(handler.json_responses, [])
        payload = handler.success_responses[-1]
        self.assertEqual(payload["override"], "覆盖A")
        self.assertEqual(payload["effective"], "覆盖A")
        self.assertIs(payload["is_default"], False)
        self.assertEqual(self._override_text(), "覆盖A")

    def test_reset_missing_token_is_403_and_keeps_override(self):
        council_mod.write_council_override("保留")
        handler = _FakeHandler()
        _reset_council(handler)
        self.assertEqual(handler.json_responses[-1]["status"], 403)
        self.assertEqual(self._override_text(), "保留")

    def test_reset_with_token_deletes_override(self):
        council_mod.write_council_override("待删")
        handler = _FakeHandler(token=_GOOD_TOKEN)
        _reset_council(handler)
        self.assertEqual(handler.json_responses, [])
        self.assertIs(handler.success_responses[-1]["is_default"], True)
        self.assertFalse(os.path.exists(self.council_override))

    def test_put_rewrites_active_when_council(self):
        self._switch("council")
        self.assertEqual(runtime.get_mode_name(), "指挥·议会档")
        handler = _FakeHandler({"text": "覆盖B"}, token=_GOOD_TOKEN)
        _put_council(handler)
        self.assertEqual(self._segment_text(), "覆盖B")

    def test_reset_rewrites_active_to_default_when_council(self):
        self._switch("council")
        _put_council(_FakeHandler({"text": "覆盖C"}, token=_GOOD_TOKEN))
        _reset_council(_FakeHandler(token=_GOOD_TOKEN))
        self.assertEqual(
            self._segment_text(), council_mod.COUNCIL_DISCIPLINE_DEFAULT_TEXT
        )

    def test_put_does_not_rewrite_active_when_not_council(self):
        self._switch("command")
        self.assertEqual(runtime.get_mode_name(), "指挥档")
        before = self._segment_text()
        self.assertEqual(before, COMMAND_DISCIPLINE_TEXT)
        _put_council(_FakeHandler({"text": "覆盖D"}, token=_GOOD_TOKEN))
        self.assertEqual(self._segment_text(), before)


class TestAudit(ModeControlBase):
    def test_three_switches_write_three_lines(self):
        self._switch("command")
        self._switch("madness")
        self._switch("sage")
        lines = self._audit_lines()
        self.assertEqual(len(lines), 3)
        records = [json.loads(line) for line in lines]
        self.assertEqual([r["to"] for r in records], ["指挥档", "狂奔档", "常规档"])
        self.assertEqual([r["from"] for r in records], ["常规档", "指挥档", "狂奔档"])
        for record in records:
            self.assertEqual(set(record), {"ts", "from", "to", "actor"})
            self.assertEqual(record["actor"], "ui")
            datetime.fromisoformat(record["ts"])

    def test_invalid_mode_writes_zero_lines(self):
        handler = _FakeHandler({"mode": "   "}, token=_GOOD_TOKEN)
        with self.assertRaises(ValueError):
            _apply(handler)
        self.assertEqual(self._audit_lines(), [])

    def test_audit_is_append_only(self):
        mode_control.append_mode_switch_audit("常规档", "指挥档", path=self.audit_path)
        mode_control.append_mode_switch_audit("指挥档", "狂奔档", path=self.audit_path)
        self._switch("sage")
        lines = self._audit_lines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(json.loads(lines[0])["to"], "指挥档")
        self.assertEqual(json.loads(lines[2])["to"], "常规档")


class TestAuditFailureRollback(ModeControlBase):
    def test_audit_write_failure_rolls_back_and_maps_500(self):
        self._switch("sage")
        self.assertEqual(runtime.get_mode_name(), "常规档")
        baseline_lines = len(self._audit_lines())

        with mock.patch.object(
            mode_control, "append_mode_switch_audit", side_effect=OSError("disk full")
        ):
            handler = _FakeHandler({"mode": "madness"}, token=_GOOD_TOKEN)
            with self.assertRaises(RuntimeError):
                _apply(handler)

        self.assertEqual(runtime.get_mode_name(), "常规档")
        self.assertEqual(runtime.get_strategy().default_reply, "ask")
        self.assertEqual(len(self._audit_lines()), baseline_lines)
        self.assertEqual(bridge.error_status(RuntimeError("audit failed")), 500)


class TestGovernanceLinkage(ModeControlBase):
    def test_madness_contract_skips_human_then_sage_restores(self):
        contract = {"submission_type": "contract"}
        self._switch("madness")
        self.assertFalse(
            mo.is_human_review_required(contract, mode_name=runtime.get_mode_name())
        )
        self._switch("sage")
        self.assertEqual(runtime.get_mode_name(), "常规档")
        self.assertTrue(
            mo.is_human_review_required(contract, mode_name=runtime.get_mode_name())
        )


class TestTokenPersistence(ModeControlBase):
    """P0 回归：令牌落盘时序（先 replace 后限权）+ 失败语义（403 不 500）。"""

    def _record_order(self):
        order = []
        real_replace = os.replace

        def fake_replace(src, dst):
            order.append("replace")
            return real_replace(src, dst)

        def fake_restrict(path):
            order.append("restrict")

        patchers = [
            mock.patch.object(mode_control.os, "replace", side_effect=fake_replace),
            mock.patch.object(
                mode_control, "_restrict_permissions", side_effect=fake_restrict
            ),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        return order

    def test_restrict_permissions_runs_after_replace(self):
        order = self._record_order()
        mode_control.reset_for_test()
        token = mode_control.ensure_token(force=True)
        self.assertIn("replace", order)
        self.assertIn("restrict", order)
        self.assertLess(
            order.index("replace"),
            order.index("restrict"),
            "必须先 os.replace(tmp, target) 再收紧 target 权限",
        )
        self.assertEqual(token, _GOOD_TOKEN)

    def test_normal_persist_writes_file_equal_to_memory_token(self):
        mode_control.reset_for_test()
        with mock.patch.object(mode_control, "_restrict_permissions", return_value=None):
            token = mode_control.ensure_token(force=True)
        self.assertTrue(os.path.exists(self.token_path))
        with open(self.token_path, "r", encoding="utf-8") as handle:
            self.assertEqual(handle.read().strip(), token)
        self.assertEqual(token, _GOOD_TOKEN)

    def test_restricted_parent_replace_error_makes_verify_false_not_raise(self):
        mode_control.reset_for_test()
        with mock.patch.object(
            mode_control.os, "replace", side_effect=PermissionError("access denied")
        ), mock.patch.object(mode_control, "_restrict_permissions", return_value=None):
            result = mode_control.verify_token(_GOOD_TOKEN)
        self.assertFalse(result, "落盘失败时 verify_token 必须返回 False（403），不得冒泡 500")
        leftovers = [
            name
            for name in os.listdir(self.tmp.name)
            if name.startswith("bridge_mode_token.tmp")
        ]
        self.assertEqual(leftovers, [], "replace 失败后必须清理 tmp 文件")

    def test_ensure_token_raises_and_does_not_cache_on_persist_failure(self):
        mode_control.reset_for_test()
        with mock.patch.object(
            mode_control.os, "replace", side_effect=PermissionError("access denied")
        ), mock.patch.object(mode_control, "_restrict_permissions", return_value=None):
            with self.assertRaises(OSError):
                mode_control.ensure_token(force=True)
        self.assertIsNone(mode_control._token, "持久化失败不得保留可用内存令牌")
        with mock.patch.object(
            mode_control.os, "replace", side_effect=PermissionError("access denied")
        ), mock.patch.object(mode_control, "_restrict_permissions", return_value=None):
            self.assertFalse(mode_control.verify_token(_GOOD_TOKEN))


class TestModePersistenceRestart(ModeControlBase):
    """C：重启档位持久化 / 回放 / GET / 审计 from 一致。"""

    def test_restart_replays_persisted_mode_and_get_reads_it(self):
        self._switch("command")
        self.assertEqual(runtime.get_mode_name(), "指挥档")
        # 模拟桥重启：运行期状态清空，持久化文件仍在。
        runtime.reset_runtime()
        self.assertIsNone(runtime.get_strategy())

        replayed = bridge.replay_persisted_mode()

        self.assertEqual(replayed, "指挥档")
        self.assertEqual(runtime.get_mode_name(), "指挥档")
        get_handler = _FakeHandler()
        _get_mode(get_handler)
        payload = get_handler.success_responses[-1]
        self.assertEqual(payload["mode"], "指挥档")
        self.assertEqual(payload["tier"], "command")
        self.assertTrue(payload["active"])

    def test_audit_from_uses_persisted_mode_after_restart(self):
        self._switch("command")
        runtime.reset_runtime()
        bridge.replay_persisted_mode()

        self._switch("madness")

        records = [json.loads(line) for line in self._audit_lines()]
        self.assertEqual(records[-1]["from"], "指挥档")
        self.assertEqual(records[-1]["to"], "狂奔档")

    def test_get_without_persisted_state_falls_back_to_default(self):
        handler = _FakeHandler()
        _get_mode(handler)
        payload = handler.success_responses[-1]
        self.assertEqual(payload["mode"], "常规档")
        self.assertEqual(payload["tier"], "sage")
        self.assertFalse(payload["active"])

    def test_persist_failure_rolls_back_and_writes_no_audit(self):
        self._switch("sage")
        baseline = len(self._audit_lines())
        with mock.patch.object(
            mode_control, "persist_mode", side_effect=OSError("state disk full")
        ):
            handler = _FakeHandler({"mode": "madness"}, token=_GOOD_TOKEN)
            with self.assertRaises(RuntimeError):
                _apply(handler)
        self.assertEqual(runtime.get_mode_name(), "常规档")
        self.assertEqual(len(self._audit_lines()), baseline)


class TestApplyTransactionalRollback(ModeControlBase):
    """E：段写 / 持久化 / 审计失败纳入回滚；reload 失败非致命（不回滚）。"""

    def test_segment_write_failure_rolls_back_and_writes_no_audit(self):
        self._switch("sage")
        baseline = len(self._audit_lines())
        with mock.patch.object(
            bridge._segment_sink, "write_active_segment", side_effect=OSError("segment disk full")
        ):
            handler = _FakeHandler({"mode": "madness"}, token=_GOOD_TOKEN)
            with self.assertRaises(RuntimeError):
                _apply(handler)
        self.assertEqual(runtime.get_mode_name(), "常规档")
        self.assertEqual(runtime.get_strategy().default_reply, "ask")
        self.assertEqual(len(self._audit_lines()), baseline)

    def test_reload_failure_does_not_roll_back(self):
        # reload 已移出致命事务：_run_async 抛错仅触发 WARNING，档位生效、审计照写。
        self._switch("sage")
        baseline = len(self._audit_lines())

        def _boom(coro):
            coro.close()  # 先关协程避免 "never awaited" 噪声，再模拟 await 期失败。
            raise RuntimeError("reload failed")

        with mock.patch.object(bridge, "_run_async", side_effect=_boom):
            handler = _FakeHandler({"mode": "madness"}, token=_GOOD_TOKEN)
            _apply(handler)
        self.assertEqual(runtime.get_mode_name(), "狂奔档")
        self.assertEqual(len(self._audit_lines()), baseline + 1)
        self.assertIs(
            handler.success_responses[-1]["prompt_segment_reloaded"], False
        )


class RollbackBase(ModeControlBase):
    """E 基类：把段写入器还原为真实实现（走 EUREKA_PROMPT_SEGMENT_PATH 实例路径），
    以便独立断言「段文件内容回滚」与「bridge_mode.json 内容回滚」。"""

    def setUp(self):
        # 在基类 patch 之前捕获真实写入器。
        self._real_write = segment_sink_mod.write_active_segment
        super().setUp()
        self.segment_path = os.path.join(self.tmp.name, "active.md")
        os.environ[segment_sink_mod.PROMPT_SEGMENT_PATH_ENV] = self.segment_path
        # 基类 mock 返回 ""；改接真实写入器（path=None → env → 实例段文件）。
        bridge._segment_sink.write_active_segment.side_effect = self._real_write

    def _segment_text(self):
        try:
            with open(self.segment_path, "r", encoding="utf-8") as handle:
                return handle.read()
        except FileNotFoundError:
            return ""

    def _persisted_mode(self):
        with open(self.mode_state_path, "r", encoding="utf-8") as handle:
            return json.load(handle).get("mode")

    def _apply_expect_runtime_error(self, mode):
        handler = _FakeHandler({"mode": mode}, token=_GOOD_TOKEN)
        with self.assertRaises(RuntimeError):
            _apply(handler)


class TestRollbackContentIsolation(RollbackBase):
    """E：段文件内容回滚 + bridge_mode.json 内容回滚独立断言；四步逐步隔离。"""

    def _previous_sage(self):
        self._switch("sage")
        self.assertEqual(runtime.get_mode_name(), "常规档")
        # 前置：段文件与持久化确为前档文本/值。
        self.assertEqual(self._segment_text(), collect_segments("常规档"))
        self.assertEqual(self._persisted_mode(), "常规档")
        return len(self._audit_lines())

    def _assert_rolled_back(self, baseline):
        self.assertEqual(runtime.get_mode_name(), "常规档")
        self.assertEqual(runtime.get_strategy().default_reply, "ask")
        self.assertEqual(len(self._audit_lines()), baseline)
        # 独立断言 1：段文件内容回到前档文本。
        self.assertEqual(self._segment_text(), collect_segments("常规档"))
        # 独立断言 2：bridge_mode.json 内容回到前档。
        self.assertEqual(self._persisted_mode(), "常规档")

    def test_segment_step_failure_isolated(self):
        baseline = self._previous_sage()

        def flaky(mode, features=(), path=None):
            if mode == "狂奔档":
                raise OSError("segment disk full")
            return self._real_write(mode, features, path)

        with mock.patch.object(
            bridge._segment_sink, "write_active_segment", side_effect=flaky
        ):
            self._apply_expect_runtime_error("madness")
        self._assert_rolled_back(baseline)

    def test_reload_failure_is_non_fatal(self):
        # reload 已移出致命事务：核能力面差异 / 核不可达时，档位仍生效、审计照写、
        # 仅以 WARNING 暴露 reload 失败（prompt_segment_reloaded=False）。
        baseline = self._previous_sage()
        with mock.patch.object(
            bridge._kernel_cfg,
            "reload_config_light",
            # reload_config_light 是 async def：默认 patch 会造 AsyncMock（异常延到 await 才抛，
            # 而 _run_async 已被 patch 成只 close 协程），故显式用同步 Mock 让其在调用时即抛。
            new_callable=mock.Mock,
            side_effect=RuntimeError("reload down"),
        ), self.assertLogs(bridge.logger, level="WARNING") as captured:
            handler = self._switch("madness")
        self.assertEqual(runtime.get_mode_name(), "狂奔档")
        payload = handler.success_responses[-1]
        self.assertEqual(payload["mode"], "狂奔档")
        self.assertIs(payload["prompt_segment_reloaded"], False)
        self.assertEqual(self._persisted_mode(), "狂奔档")
        self.assertEqual(len(self._audit_lines()), baseline + 1)
        self.assertEqual(self._segment_text(), collect_segments("狂奔档"))
        self.assertTrue(
            any("reload 失败" in line for line in captured.output), captured.output
        )

    def test_success_path_switches_and_persists(self):
        baseline = self._previous_sage()
        handler = self._switch("madness")
        self.assertEqual(runtime.get_mode_name(), "狂奔档")
        payload = handler.success_responses[-1]
        self.assertEqual(payload["mode"], "狂奔档")
        self.assertIs(payload["prompt_segment_reloaded"], True)
        self.assertEqual(self._persisted_mode(), "狂奔档")
        self.assertEqual(len(self._audit_lines()), baseline + 1)

    def test_persist_step_failure_isolated(self):
        baseline = self._previous_sage()
        with mock.patch.object(
            mode_control, "persist_mode", side_effect=OSError("state disk full")
        ):
            self._apply_expect_runtime_error("madness")
        self._assert_rolled_back(baseline)

    def test_audit_step_failure_isolated(self):
        baseline = self._previous_sage()
        with mock.patch.object(
            mode_control, "append_mode_switch_audit", side_effect=OSError("audit disk full")
        ):
            self._apply_expect_runtime_error("madness")
        self._assert_rolled_back(baseline)


class TestTokenRotation(ModeControlBase):
    """D：既有受限目标二次落盘 / 轮换（owner R,W,D 允许 replace）。"""

    def _read_token(self):
        with open(self.token_path, "r", encoding="utf-8") as handle:
            return handle.read().strip()

    def test_rotation_over_existing_restricted_file(self):
        mode_control.reset_for_test()
        first = mode_control.ensure_token(force=True)
        self.assertEqual(first, _GOOD_TOKEN)
        self.assertEqual(self._read_token(), _GOOD_TOKEN)

        with mock.patch.dict(
            os.environ, {mode_control.TOKEN_ENV: "rotated-token-value"}, clear=False
        ):
            second = mode_control.ensure_token(force=True)

        self.assertEqual(second, "rotated-token-value")
        self.assertEqual(self._read_token(), "rotated-token-value")

    def test_legacy_readonly_target_retries_after_relax(self):
        with open(self.token_path, "w", encoding="utf-8") as handle:
            handle.write("legacy-old-token")
        calls = {"replace": 0, "restrict": 0}
        real_replace = os.replace

        def fake_replace(src, dst):
            calls["replace"] += 1
            if calls["replace"] == 1:
                raise PermissionError("legacy target ACL denies delete")
            return real_replace(src, dst)

        def fake_restrict(path):
            calls["restrict"] += 1

        with mock.patch.object(
            mode_control.os, "replace", side_effect=fake_replace
        ), mock.patch.object(mode_control, "_restrict_permissions", side_effect=fake_restrict):
            mode_control.reset_for_test()
            token = mode_control.ensure_token(force=True)

        self.assertEqual(token, _GOOD_TOKEN)
        self.assertGreaterEqual(calls["replace"], 2, "首次 replace 失败后必须放宽并重试")
        self.assertGreaterEqual(calls["restrict"], 1)

    @unittest.skipUnless(os.name == "nt", "Windows ACL 专项")
    def test_windows_acl_grants_read_write_delete(self):
        captured = {}

        def fake_run(args, **kwargs):
            captured["args"] = list(args)
            return mock.Mock(returncode=0)

        with mock.patch.object(mode_control.subprocess, "run", side_effect=fake_run):
            mode_control._restrict_permissions(self.mode_state_path)

        joined = " ".join(str(a) for a in captured.get("args", []))
        self.assertIn("(R,W,D)", joined)
        self.assertIn("/inheritance:r", joined)

    def test_restrict_permission_failure_logs_warning(self):
        with mock.patch.object(
            mode_control.subprocess, "run", side_effect=OSError("icacls denied")
        ), self.assertLogs(mode_control.logger, level="WARNING") as captured:
            mode_control._restrict_permissions(self.mode_state_path)
        self.assertTrue(
            any("ACL restriction failed" in line for line in captured.output),
            captured.output,
        )

    def test_ensure_token_restricts_acl_when_content_unchanged(self):
        # 12A：重启场景令牌内容未变 → 不走 _persist_token，仍须显式收紧 ACL。
        with open(self.token_path, "w", encoding="utf-8") as handle:
            handle.write(_GOOD_TOKEN)
        mode_control.reset_for_test()
        with mock.patch.object(mode_control, "_restrict_permissions") as restrict:
            token = mode_control.ensure_token()
        self.assertEqual(token, _GOOD_TOKEN)
        restrict.assert_called_once_with(self.token_path)

    def test_ensure_token_sweeps_stale_temp_tokens(self):
        stale = self.token_path + ".tmp.26112"
        with open(stale, "w", encoding="utf-8") as handle:
            handle.write("old-token")
        with open(self.token_path, "w", encoding="utf-8") as handle:
            handle.write(_GOOD_TOKEN)
        mode_control.reset_for_test()
        mode_control.ensure_token()
        self.assertFalse(os.path.exists(stale), "陈旧令牌 tmp 必须被启动 sweep 清理")

    def test_sweep_failure_logs_warning(self):
        stale_dir = self.token_path + ".tmp.26113"
        os.makedirs(stale_dir)
        with self.assertLogs(mode_control.logger, level="WARNING") as captured:
            mode_control._sweep_stale_temp_tokens(self.token_path)
        self.assertTrue(
            any("stale token tmp cleanup failed" in line for line in captured.output),
            captured.output,
        )

    def test_sweep_retries_after_restrict_on_permission_error(self):
        # 历史 (R) ACL tmp：首次 unlink 被拒 → 放宽 ACL 后重试一次成功。
        stale = self.token_path + ".tmp.26114"
        with open(stale, "w", encoding="utf-8") as handle:
            handle.write("legacy-token")
        calls = {"n": 0}
        real_unlink = mode_control.Path.unlink

        def flaky_unlink(self_path, *args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 1:
                raise PermissionError(13, "denied", str(self_path))
            return real_unlink(self_path, *args, **kwargs)

        with mock.patch.object(mode_control, "_restrict_permissions") as restrict, \
                mock.patch.object(mode_control.Path, "unlink", flaky_unlink):
            mode_control._sweep_stale_temp_tokens(self.token_path)
        self.assertEqual(calls["n"], 2, "被拒后必须重试一次 unlink")
        restrict.assert_called_once_with(stale)
        self.assertFalse(os.path.exists(stale))


_RED = os.environ.get("F3_RED_FIRST") == "1"
_E_RED = os.environ.get("F3_E_RED_FIRST") == "1"
_P0_RED = os.environ.get("F26_RED_FIRST") == "1"
_RELOAD_RED = os.environ.get("MODE_RELOAD_RED_FIRST") == "1"


@unittest.skipUnless(_RED, "红先证反事实断言：仅 F3_RED_FIRST=1 时运行，期望 AssertionError")
class TestRedFirst(ModeControlBase):
    def test_red_first_missing_token_expects_200(self):
        handler = _FakeHandler({"mode": "madness"})
        _apply(handler)
        self.assertEqual(handler.json_responses[-1]["status"], 200)

    def test_red_first_switch_back_still_auto_dispatch(self):
        contract = {"submission_type": "contract"}
        self._switch("madness")
        self._switch("sage")
        self.assertFalse(
            mo.is_human_review_required(contract, mode_name=runtime.get_mode_name())
        )


@unittest.skipUnless(
    _P0_RED,
    "P0 红先证反事实断言：仅 F26_RED_FIRST=1 时运行，期望 AssertionError",
)
class TestP0RedFirst(ModeControlBase):
    def test_p0_old_order_restrict_before_replace_counterfactual(self):
        # 反事实：断言「旧顺序」= restrict 先于 replace。实际修复后 replace 先，
        # 本断言必然失败，证明「顺序判据」具备区分力（非恒真）。
        order = []
        real_replace = os.replace

        def fake_replace(src, dst):
            order.append("replace")
            return real_replace(src, dst)

        def fake_restrict(path):
            order.append("restrict")

        with mock.patch.object(
            mode_control.os, "replace", side_effect=fake_replace
        ), mock.patch.object(
            mode_control, "_restrict_permissions", side_effect=fake_restrict
        ):
            mode_control.reset_for_test()
            mode_control.ensure_token(force=True)
        self.assertLess(order.index("restrict"), order.index("replace"))


@unittest.skipUnless(
    _E_RED,
    "E 回滚内容红先证：仅 F3_E_RED_FIRST=1 时运行，期望 AssertionError",
)
class TestRollbackContentRedFirst(RollbackBase):
    """反事实：断言「回滚后段/持久化仍为新档」= 真实实现已回前档 → 必红。"""

    def _fail_audit_and_apply_madness(self):
        self._switch("sage")
        with mock.patch.object(
            mode_control, "append_mode_switch_audit", side_effect=OSError("audit down")
        ):
            handler = _FakeHandler({"mode": "madness"}, token=_GOOD_TOKEN)
            with self.assertRaises(RuntimeError):
                _apply(handler)

    def test_segment_content_counterfactual_expects_new_mode(self):
        self._fail_audit_and_apply_madness()
        # 反事实期望：回滚后段文件仍是狂奔档 → 实际已回常规档 → AssertionError。
        self.assertEqual(self._segment_text(), collect_segments("狂奔档"))

    def test_persisted_mode_counterfactual_expects_new_mode(self):
        self._fail_audit_and_apply_madness()
        # 反事实期望：回滚后 persist 仍是狂奔档 → 实际已回常规档 → AssertionError。
        self.assertEqual(self._persisted_mode(), "狂奔档")


@unittest.skipUnless(
    _RELOAD_RED,
    "reload 非致命红先证：仅 MODE_RELOAD_RED_FIRST=1 时运行，期望 AssertionError",
)
class TestReloadNonFatalRedFirst(RollbackBase):
    """反事实：断言「reload 失败 → 回滚到常规档 + 无成功响应」= 修复前旧行为。
    修复后 reload 已移出致命事务，本断言必然 AssertionError，证明判据有区分力（非恒真）。
    运行命令（期望 RED / AssertionError）：
        $env:MODE_RELOAD_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_mode_control.py -q -k counterfactual
    """

    def test_counterfactual_reload_failure_rolls_back(self):
        self._switch("sage")
        with mock.patch.object(
            bridge._kernel_cfg,
            "reload_config_light",
            # reload_config_light 是 async def：默认 patch 会造 AsyncMock（异常延到 await 才抛），
            # 显式用同步 Mock 让其在调用时即抛，贴近「reload 失败」的真实触发点。
            new_callable=mock.Mock,
            side_effect=RuntimeError("reload down"),
        ):
            handler = self._switch("madness")
        # 旧行为期望：reload 失败致命 → 回滚常规档、无成功响应。
        self.assertEqual(runtime.get_mode_name(), "常规档")
        self.assertEqual(handler.success_responses, [])


if __name__ == "__main__":
    unittest.main()
