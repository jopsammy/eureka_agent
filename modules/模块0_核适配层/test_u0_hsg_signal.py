# -*- coding: utf-8 -*-
"""f37 C-HSG-16 S5 · module0 HSG four-boundary wiring tests.

Run: ``python -m pytest test_u0_hsg_signal.py`` from the module directory.

Coverage:
1. session_start once per root session; child/governance/subagent skipped;
2. session_resume on first prompt of a process-external session;
3. non-OK cards injected into the current prompt, OK cards are not;
4. GN-004 / anchor(已闭合) -> pre_closure; contract -> pre_high_risk;
5. destructive permission request -> pre_high_risk; read -> none;
6. fail-closed on provider errors (prompt unchanged, error recorded);
7. real ``signal_api.push`` integration across all four boundaries;
8. bridge route + handler registration.
"""

from __future__ import annotations

import os
import sys
import unittest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_hsg_signal as hsg  # noqa: E402


class _Card:
    def __init__(self, boundary: str, *, ok: bool) -> None:
        self.boundary = boundary
        self.ok = ok
        self._dict = {
            "boundary": boundary,
            "at": "2026-11-04T00:00:00+08:00",
            "ok": ok,
            "status": "nominal" if ok else "attention",
            "lines": ["OK"] if ok else [f"[warn] f37/b7::closure | action: 补齐 f37/b7::closure"],
            "items": [] if ok else [{"key": "f37/b7::closure", "meaning": "未闭合", "action": "补齐"}],
            "total_clusters": 0 if ok else 1,
            "total_leaves": 0 if ok else 1,
            "remaining": 0,
            "root": "sha256:root",
            "line_count": 1,
            "meaning": "no attention cluster" if ok else "there is an unclosed anchor",
            "action": "continue" if ok else "补齐 f37/b7::closure",
        }

    def to_dict(self):
        return dict(self._dict)


def _push_factory(*, non_ok: bool):
    calls = []

    def _push(boundary, leaves, *, at=None, **_kwargs):
        calls.append((boundary, tuple(leaves)))
        return _Card(boundary, ok=not (non_ok and leaves))

    _push.calls = calls
    return _push


class HsgSignalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.events = []
        self.calls = _push_factory(non_ok=True)
        self.leaves = ()
        hsg.configure(
            reset=True,
            enabled=True,
            push_fn=self.calls,
            publisher=lambda sid, evt: self.events.append((sid, evt)),
            leaf_provider=lambda: self.leaves,
        )

    def tearDown(self) -> None:
        hsg.reset_state()
        hsg.configure(push_fn=None, publisher=None, leaf_provider=None)

    def test_session_start_once_and_published(self) -> None:
        card = hsg.note_session_created("ses_root")
        self.assertTrue(card["ok"])
        self.assertIsNone(hsg.note_session_created("ses_root"))
        self.assertEqual([c[0] for c in self.calls.calls], ["session_start"])
        self.assertEqual(len(hsg.log_entries()), 1)
        self.assertEqual(self.events[0][1]["type"], "hsg_signal.pushed")
        self.assertEqual(self.events[0][1]["data"]["boundary"], "session_start")

    def test_child_and_governance_sessions_skipped(self) -> None:
        self.assertIsNone(hsg.note_session_created("ses_child", parent_id="ses_parent"))
        self.assertIsNone(hsg.note_session_created("ses_homura", agent="Homura"))
        self.assertIsNone(hsg.note_session_created("ses_task", title="x (@general subagent)"))
        self.assertEqual(self.calls.calls, [])

    def test_session_resume_on_first_prompt_only(self) -> None:
        self.leaves = ("leaf-1",)
        text, injected = hsg.prepare_prompt("ses_external", "hello")
        self.assertEqual([c[0] for c in self.calls.calls], ["session_resume"])
        self.assertEqual(len(injected), 1)
        self.assertTrue(text.startswith("[HSG 信号卡"))
        self.assertIn("hello", text)
        text2, injected2 = hsg.prepare_prompt("ses_external", "again")
        self.assertEqual(text2, "again")
        self.assertEqual(injected2, [])
        self.assertEqual([c[0] for c in self.calls.calls], ["session_resume"])

    def test_session_start_card_injected_on_first_prompt(self) -> None:
        self.leaves = ("leaf-1",)
        hsg.note_session_created("ses_new")
        text, injected = hsg.prepare_prompt("ses_new", "task")
        self.assertEqual(len(injected), 1)
        self.assertEqual(injected[0]["boundary"], "session_start")
        self.assertIn("f37/b7::closure", text)
        self.assertEqual([c[0] for c in self.calls.calls], ["session_start"])

    def test_ok_card_not_injected(self) -> None:
        hsg.note_session_created("ses_ok")
        text, injected = hsg.prepare_prompt("ses_ok", "plain")
        self.assertEqual(text, "plain")
        self.assertEqual(injected, [])
        self.assertEqual([c[0] for c in self.calls.calls], ["session_start"])

    def test_governance_boundary_mapping(self) -> None:
        self.assertEqual(hsg.on_governance_submit({"submission_type": "GN-004"}, "s")["boundary"], "pre_closure")
        self.assertEqual(
            hsg.on_governance_submit(
                {"submission_type": "anchor", "anchor": {"handover_status": "已闭合"}}, "s"
            )["boundary"],
            "pre_closure",
        )
        self.assertIsNone(
            hsg.on_governance_submit(
                {"submission_type": "anchor", "anchor": {"handover_status": "未闭合"}}, "s"
            )
        )
        self.assertEqual(hsg.on_governance_submit({"submission_type": "contract"}, "s")["boundary"], "pre_high_risk")
        self.assertEqual([c[0] for c in self.calls.calls], ["pre_closure", "pre_closure", "pre_high_risk"])

    def test_session_created_event(self) -> None:
        card = hsg.observe_kernel_event(
            {
                "type": "session.created",
                "data": {"info": {"id": "ses_evt", "agent": "eureka", "title": "root"}},
            }
        )
        self.assertEqual(card["boundary"], "session_start")
        self.assertIsNone(
            hsg.observe_kernel_event(
                {
                    "type": "session.created",
                    "data": {
                        "info": {
                            "id": "ses_child_evt",
                            "agent": "eureka",
                            "parentID": "ses_parent",
                        }
                    },
                }
            )
        )

    def test_permission_high_risk(self) -> None:
        event = {
            "type": "permission.v2.asked",
            "sessionID": "ses_root",
            "data": {"action": "write", "resources": ["public/x"]},
        }
        card = hsg.observe_kernel_event(event)
        self.assertEqual(card["boundary"], "pre_high_risk")
        self.assertIsNone(
            hsg.observe_kernel_event(
                {"type": "permission.v2.asked", "sessionID": "ses_root", "data": {"action": "read"}}
            )
        )

    def test_fail_closed_provider_error(self) -> None:
        def _boom(*_args, **_kwargs):
            raise RuntimeError("provider down")

        hsg.configure(push_fn=_boom)
        card = hsg.push_boundary("session_start", "ses_x")
        self.assertFalse(card["ok"])
        self.assertEqual(card["error_type"], "RuntimeError")
        text, injected = hsg.prepare_prompt("ses_y", "unchanged")
        self.assertEqual(text, "unchanged")
        self.assertEqual(injected, [])
        self.assertTrue(hsg.errors())

    def test_real_signal_api_integration(self) -> None:
        hsg.configure(reset=True, enabled=True, push_fn=None, leaf_provider=lambda: ())
        for boundary in hsg.BOUNDARIES:
            card = hsg.push_boundary(boundary, "ses_real")
            self.assertTrue(card["ok"], card)
            self.assertTrue(card["meaning"])
            self.assertTrue(card["action"])
            self.assertEqual(card["boundary"], boundary)
            self.assertEqual(card["line_count"], 1)

    def test_bridge_routes_registered(self) -> None:
        import 模块0_核适配层.u0_http_bridge as bridge

        routes = {pattern.pattern for pattern, _method, _handler in bridge._BridgeHandler._ROUTES}
        self.assertIn(r"^/api/hsg/signal/latest$", routes)
        self.assertIn(r"^/api/hsg/signal/log$", routes)
        self.assertTrue(hasattr(bridge._BridgeHandler, "_handle_hsg_signal_latest"))
        self.assertTrue(hasattr(bridge._BridgeHandler, "_handle_hsg_signal_log"))


class TestHsgBridgeIntegration(unittest.TestCase):
    """Real bridge + mock kernel: session_start reaches the HSG log endpoint."""

    @classmethod
    def setUpClass(cls) -> None:
        import test_u0_http_bridge as bridge_test

        cls._base = bridge_test._BridgeTestCase
        cls._base.setUpClass()
        cls.client = cls._base.client
        cls.bridge_url = cls._base.bridge_url

    @classmethod
    def tearDownClass(cls) -> None:
        cls._base.tearDownClass()

    def test_create_session_emits_session_start(self) -> None:
        hsg.configure(
            reset=True,
            enabled=True,
            push_fn=None,
            publisher=None,
            leaf_provider=lambda: (),
        )
        resp = self.client.post(f"{self.bridge_url}/api/session", json={"agent": "eureka"})
        self.assertEqual(resp.status_code, 200)
        log = self.client.get(f"{self.bridge_url}/api/hsg/signal/log")
        self.assertEqual(log.status_code, 200)
        entries = log.json()["data"]["entries"]
        self.assertTrue(any(e["boundary"] == "session_start" for e in entries), entries)
        latest = self.client.get(
            f"{self.bridge_url}/api/hsg/signal/latest",
            params={"session_id": "ses_mock"},
        )
        self.assertEqual(latest.status_code, 200)
        self.assertEqual(latest.json()["data"]["card"]["boundary"], "session_start")


if __name__ == "__main__":
    unittest.main(verbosity=2)
