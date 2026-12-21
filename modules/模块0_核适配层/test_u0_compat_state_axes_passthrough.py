# -*- coding: utf-8 -*-
"""W1a 桥适配叶：compat `/state` 四轴字段透传红先证测试。

被测：`modules/模块0_核适配层/u0_kernel_adapter.py` 的 `_tx_state_from_compat`。

契约（add-only、按输入透传、不臆造缺失键）：
  - 输入 kernel compat body 含 `lifecycle` / `liveness` / `suspend_kind` /
    `terminal_resumable` / `run_id` / `resumable` / `run_start_seq` 时，
    输出 view 保留这些字段（同值）；
  - 输入缺失这些键时，输出 view 不得新增它们；
  - `state=="terminal"` 时 body 的 `lifecycle`（如 `interrupted`）同样透传；
  - `stale` 保持 False（不伪造时间新鲜度）；
  - 非白名单未知键仍被 `_tx_validate_state_view` 拒绝（不改变既有校验语义）。

独立运行（必须经 F40 唯一入口）：
  python test_reports/_harness/test_entry_adapter.py \
    --script modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py \
    --case-id W1A-COMPAT-AXES-01 --evidence-dir <unique-dir> \
    --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30
"""
from __future__ import annotations

import asyncio
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

_MODULE_ROOT = Path(__file__).resolve().parent
_PACKAGE_ROOT = _MODULE_ROOT.parent
if str(_PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_ROOT))

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_w1a_axes_0000000000000001"
EVT_ID = "evt_w1a_axes_000000000001"
TERM_ID = "term_w1a_axes_000000001"
TXN_ID = "txn_w1a_axes_0000000001"
T0 = "2026-11-16T10:00:00.000Z"
T1 = "2026-11-16T10:00:00.010Z"
T2 = "2026-11-16T10:00:00.020Z"
T3 = "2026-11-16T10:00:00.030Z"
DIGEST = "sha256:" + "a" * 16
AXES = ("lifecycle", "liveness", "suspend_kind", "terminal_resumable", "run_id")


def _compat_body(state: str = "idle", **over) -> dict:
    body = {
        "session_id": SID,
        "state": state,
        "version": 3,
        "seq": 2,
        "fencing_token": 7,
        "executor_shard_id": "shard_1",
        "executor_pid": 4242,
        "active_message_id": None,
        "terminal_reason": "interrupted" if state == "terminal" else None,
        "terminal_event_id": EVT_ID if state == "terminal" else None,
        "updated_at_ms": 1760000000000,
        "title": None,
        "parentID": None,
    }
    body.update(over)
    return body


def _raw_terminal_event(seq: int = 2) -> dict:
    data = {
        "session_id": SID,
        "reason": "interrupted",
        "terminal_seq": seq,
        "terminal_id": TERM_ID,
        "fencing_token": 7,
        "interrupt_id": "int_w1a_axes_0000001",
        "final_message_id": None,
        "failed_shard_id": None,
        "error_code": None,
        "error_details": None,
        "transaction_id": TXN_ID,
        "idempotency_key": "req_w1a_axes_00000001",
        "cause": "user_cancel",
        "forced": False,
        "scope_kind": "node",
        "scope_digest": DIGEST,
        "cascade_policy": "none",
        "cascade_ordering": "independent",
        "accepted_at": T0,
        "terminal_at": T1,
        "committed_at": T2,
        "confirmed_at": T3,
        "lease_id": "lease_w1a_axes_0001",
        "executor_shard_id": "shard_1",
    }
    return {
        "event_id": EVT_ID,
        "aggregate_id": SID,
        "seq": seq,
        "type": "session.terminal",
        "data": data,
        "durable": True,
        "causation_id": "int_w1a_axes_0000001",
        "correlation_id": "req_w1a_axes_00000001",
        "fencing_token": 7,
        "schema_version": 1,
        "appended_at_ms": 1760000000000 + seq,
    }


def _project(body: dict) -> dict:
    return asyncio.run(kernel._tx_state_from_compat(SID, body))


def _valid_axes(**over) -> dict:
    axes = {
        "lifecycle": "running",
        "liveness": "active",
        "suspend_kind": None,
        "transport": "normal",
        "terminal_resumable": None,
        "transport_health": {
            "channel_id": "bridge_to_kernel",
            "state": "normal",
            "reason": None,
            "channels": {"bridge_to_kernel": "normal"},
        },
        "observer": {"health": "healthy", "fault_domain": "session", "source": "test"},
        "coverage": {"status": "complete", "observed": ["turn"], "expected": None, "reason": None},
        "progress": {"epoch": 1, "age_ms": 10, "observed_at_ms": 100},
        "isolation": "attached",
        "generation": 3,
        "last_action": {"action": "run", "actor": "test", "reason": None, "generation": 3},
        "reason_code": None,
        "terminal": None,
    }
    axes.update(over)
    return axes


class CompatStateAxesPassthroughTests(unittest.TestCase):
    def _assert_axes(self, view: dict, expected: dict) -> None:
        for key, value in expected.items():
            self.assertIn(key, view, f"view 丢失透传键: {key}")
            self.assertEqual(value, view[key], f"{key} 透传值不符")
        self.assertIs(False, view["stale"], "stale 必须保持 False")

    def test_idle_axes_passthrough(self) -> None:
        axes = {
            "lifecycle": "starting",
            "liveness": "active",
            "suspend_kind": "task",
            "terminal_resumable": None,
            "run_id": "rs3",
            "resumable": False,
            "run_start_seq": 3,
        }
        view = _project(_compat_body("idle", seq=-1, **axes))
        self.assertEqual("idle", view["state"])
        self.assertIs(False, view["active"])
        self._assert_axes(view, axes)

    def test_busy_axes_passthrough(self) -> None:
        axes = {
            "lifecycle": "running",
            "liveness": "suspended",
            "suspend_kind": "question",
            "terminal_resumable": None,
            "run_id": "rs5",
            "resumable": False,
        }
        view = _project(_compat_body("busy", **axes))
        self.assertEqual("running", view["state"])
        self.assertIs(True, view["active"])
        self._assert_axes(view, axes)

    def test_terminal_interrupted_axes_passthrough(self) -> None:
        axes = {
            "lifecycle": "interrupted",
            "liveness": "active",
            "suspend_kind": None,
            "terminal_resumable": True,
            "run_id": "rs7",
            "resumable": True,
        }
        body = _compat_body("terminal", **axes)

        async def _fake_find(session_id: str, seq):
            return _raw_terminal_event(seq=2)

        with mock.patch.object(kernel, "_tx_find_terminal_event", _fake_find):
            view = _project(body)
        self.assertEqual("terminal", view["state"])
        self.assertIs(True, view["terminal_confirmed"])
        self.assertEqual("interrupted", view["terminal"]["reason"])
        self._assert_axes(view, axes)

    def test_missing_axes_not_fabricated(self) -> None:
        view = _project(_compat_body("idle", seq=-1))
        for key in AXES + ("resumable", "run_start_seq", "axes"):
            self.assertNotIn(key, view, f"缺失输入时不得臆造键: {key}")
        self.assertIs(False, view["stale"])

    def test_compat_axes_passthrough_valid_canonical(self) -> None:
        axes = _valid_axes(
            lifecycle="running",
            liveness="suspended",
            suspend_kind="question",
            terminal_resumable=None,
            generation=7,
        )
        view = _project(_compat_body("busy", axes=axes))
        self.assertEqual(axes, view["axes"])
        self.assertEqual([], kernel._tx_validate_state_view(view))
        self.assertIn("create_provider", kernel.__dict__)
        self.assertTrue(callable(kernel.get_anyforger_provider))
        provider = kernel.get_anyforger_provider()
        self.assertIsNotNone(provider, "模块17 provider 应由适配入口装配")
        self.assertTrue(hasattr(provider, "axes_payload"))

    def test_axes_cross_invariants_and_unknown_rejected(self) -> None:
        base_view = _project(_compat_body("idle", seq=-1))
        bad_cases = [
            ("running_without_liveness", {"lifecycle": "running", "liveness": None}),
            ("non_running_with_liveness", {"lifecycle": "completed", "liveness": "active"}),
            ("suspended_without_kind", {"lifecycle": "running", "liveness": "suspended", "suspend_kind": None}),
            ("non_suspended_with_kind", {"lifecycle": "running", "liveness": "active", "suspend_kind": "task"}),
            ("completed_resumable", {"lifecycle": "completed", "liveness": None, "terminal_resumable": True}),
            ("unknown_key", {"unexpected": 1}),
            ("missing_key", {"isolation": "__DELETE__"}),
            ("bad_transport", {"transport": "down"}),
            ("bad_observer", {"observer": {"health": "ok", "fault_domain": "session", "source": "x"}}),
            ("bad_generation", {"generation": 0}),
            ("bad_last_action", {"last_action": {"action": "kill", "actor": None, "reason": None, "generation": 1}}),
        ]
        for name, over in bad_cases:
            axes = _valid_axes()
            for key, value in over.items():
                if value == "__DELETE__":
                    axes.pop(key, None)
                else:
                    axes[key] = value
            view = dict(base_view)
            view["axes"] = axes
            errors = kernel._tx_validate_state_view(view)
            self.assertTrue(errors, f"{name} 必须被拒（axes={axes!r}）")

        # 合法三态边界：interrupted + true/false/null 均可，其它 lifecycle 必须 null。
        for value in (True, False, None):
            axes = _valid_axes(lifecycle="interrupted", liveness=None, terminal_resumable=value)
            view = dict(base_view)
            view["axes"] = axes
            self.assertEqual([], kernel._tx_validate_state_view(view), f"interrupted resumable={value!r}")
        with self.assertRaises(kernel.TerminationError):
            _project(_compat_body("idle", seq=-1, axes=_valid_axes(lifecycle="completed", terminal_resumable=True)))

    def test_unknown_keys_do_not_leak_and_view_validation_stays_strict(self) -> None:
        view = _project(_compat_body("idle", seq=-1, unexpected_extra=1))
        self.assertNotIn("unexpected_extra", view)
        corrupted = dict(view)
        corrupted["unexpected_extra"] = 1
        errors = kernel._tx_validate_state_view(corrupted)
        self.assertTrue(any("未知键" in item for item in errors), errors)

    def test_run_start_seq_still_passthrough(self) -> None:
        view = _project(_compat_body("idle", seq=-1, run_start_seq=7))
        self.assertEqual(7, view["run_start_seq"])
        for key in AXES + ("resumable",):
            self.assertNotIn(key, view)

    def test_optional_axes_valid_values_and_null_accepted(self) -> None:
        base = _project(_compat_body("idle", seq=-1))
        self.assertEqual([], kernel._tx_validate_state_view(dict(base)))

        valid_values = {
            "lifecycle": ("starting", "running", "completed", "failed", "interrupted", None),
            "liveness": ("active", "suspended", "stalled", None),
            "suspend_kind": ("task", "question", "io", "phase", None),
            "terminal_resumable": (True, False, None),
            "run_id": ("rs0", "rs3", "rs123", None),
            "resumable": (True, False, None),
        }
        for key, values in valid_values.items():
            for value in values:
                view = dict(base)
                view[key] = value
                errors = kernel._tx_validate_state_view(view)
                self.assertEqual([], errors, f"合法 {key}={value!r} 不应被拒: {errors}")

        all_valid = dict(base)
        all_valid.update({
            "lifecycle": "running",
            "liveness": "suspended",
            "suspend_kind": "question",
            "terminal_resumable": None,
            "run_id": "rs12",
            "resumable": True,
        })
        self.assertEqual([], kernel._tx_validate_state_view(all_valid))

    def test_optional_axes_invalid_values_rejected(self) -> None:
        base = _project(_compat_body("idle", seq=-1))
        cases = [
            ("lifecycle", "bogus"),
            ("lifecycle", 123),
            ("liveness", 1),
            ("liveness", "paused"),
            ("suspend_kind", "SU-01"),
            ("suspend_kind", 0),
            ("terminal_resumable", "true"),
            ("terminal_resumable", 1),
            ("run_id", "r3"),
            ("run_id", "rs"),
            ("run_id", 3),
            ("resumable", 0),
            ("resumable", "yes"),
        ]
        for key, value in cases:
            view = dict(base)
            view[key] = value
            errors = kernel._tx_validate_state_view(view)
            self.assertTrue(errors, f"非法 {key}={value!r} 必须被拒")

    def test_optional_axes_invalid_rejected_by_compat_projection(self) -> None:
        with self.assertRaises(kernel.TerminationError):
            _project(_compat_body("idle", seq=-1, lifecycle="bogus"))
        with self.assertRaises(kernel.TerminationError):
            _project(_compat_body("idle", seq=-1, run_id="r3"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
