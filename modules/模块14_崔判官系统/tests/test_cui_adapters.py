"""WP9 dual-adapter tests (opencode + eurekaagent).

Local temp JSON/JSONL only: no network, no spawn, no kernel/bridge, no writes
outside the temp directory.  Every judgement carries a red-first pair: the
counterfactual expectation must raise ``AssertionError`` before the real
expectation is accepted.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from typing import Any, Callable

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.constants import CONTROL_VERSION, SIGNALS_VERSION  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.types import HostEvent, SettingsView  # noqa: E402

from cui.adapters.opencode import (  # noqa: E402
    OpenCodeEventSource,
    OpenCodeHost,
    OpenCodeSettings,
    create_host as create_opencode_host,
    create_settings as create_opencode_settings,
    create_source as create_opencode_source,
)
from cui.adapters.eurekaagent import (  # noqa: E402
    EurekaAgentEventSource,
    EurekaAgentHost,
    EurekaGovernance,
    EurekaSettings,
    P5_RETENTION,
    create_governance,
    create_host as create_eureka_host,
    create_settings as create_eureka_settings,
    create_source as create_eureka_source,
)


def _event(event_type: str = "fs.changed", **payload: Any) -> HostEvent:
    return HostEvent(event_type=event_type, payload=payload)


class _RedGreenMixin:
    def red_green(self, red: Callable[[], Any], green: Callable[[], Any]) -> None:
        with self.assertRaises(AssertionError):
            red()
        green()


# ---------------------------------------------------------------------------
# opencode adapters
# ---------------------------------------------------------------------------
class TestOpenCodeEvents(unittest.TestCase, _RedGreenMixin):
    def setUp(self) -> None:
        self.lines = [
            '{"type":"tool.called","seq":1,"sessionID":"s1","tool":"edit",'
            '"callID":"c1","ts":"2026-11-04T00:00:00Z"}',
            '{"type":"tool.settled","seq":2,"sessionID":"s1","tool":"edit",'
            '"callID":"c1","ts":"2026-11-04T00:00:01Z"}',
            '{"type":"fs.changed","seq":3,"path":"src/a.py","kind":"change",'
            '"ts":"2026-11-04T00:00:02Z"}',
            '{"type":"step-start","seq":4,"ts":"2026-11-04T00:00:03Z"}',
            '{"type":"some.new.event","seq":5,"ts":"2026-11-04T00:00:04Z"}',
        ]
        self.source = OpenCodeEventSource(
            lines=self.lines, workspace_id="ws1", project_id="p1"
        )

    def test_event_mapping_and_partial(self) -> None:
        events = list(self.source.replay(from_seq=0))
        self.assertEqual(len(events), 5)
        self.assertEqual(
            [event.event_type for event in events],
            [
                "action.started",
                "action.settled",
                "fs.changed",
                "checkpoint.safe_point",
                "some.new.event",
            ],
        )
        self.assertEqual(events[0].coverage, "complete")
        self.assertEqual(events[2].source, "watcher")
        self.assertEqual(events[4].coverage, "partial")
        self.assertEqual(events[4].completeness, 0.5)
        self.assertEqual(self.source.status()["partial"], 1)

    def test_unknown_event_must_not_be_complete(self) -> None:
        def red() -> None:
            assert self.source.status()["partial"] == 0, "counterfactual: unknown must be complete"

        def green() -> None:
            assert list(self.source.replay(from_seq=5))[0].coverage == "partial"

        self.red_green(red, green)

    def test_replay_range_and_cursor(self) -> None:
        selected = list(self.source.replay(from_seq=2, to_seq=4))
        self.assertEqual([event.source_seq for event in selected], [2, 3, 4])
        cursor = self.source.open(after=None)
        self.assertEqual(cursor["source"], "opencode")
        self.assertEqual(cursor["last_source_seq"], 0)
        with self.assertRaises(CuiError) as ctx:
            list(self.source.replay(from_seq=0, deadline_ms=0))
        self.assertEqual(ctx.exception.code, "CUI-E-504")

    def test_sse_frames(self) -> None:
        text = (
            "event: tool.called\n"
            "id: 7\n"
            'data: {"tool":"bash","sessionID":"s9","ts":"2026-11-04T01:00:00Z"}\n'
            "\n"
            "event: fs.changed\n"
            'data: {"path":"src/b.py"}\n'
            "\n"
        )
        source = OpenCodeEventSource(text=text, workspace_id="ws1")
        events = list(source.replay(from_seq=0))
        self.assertEqual([event.event_type for event in events], ["action.started", "fs.changed"])
        self.assertEqual(events[0].source_seq, 7)

    def test_factory(self) -> None:
        source = create_opencode_source(lines=self.lines)
        self.assertIsInstance(source, OpenCodeEventSource)


class TestOpenCodeHost(unittest.TestCase, _RedGreenMixin):
    def setUp(self) -> None:
        self.root = os.path.abspath(os.path.join(os.getcwd(), "worktree"))
        self.host = OpenCodeHost(
            workspace_root=self.root,
            workspace_id="ws-oc",
            session_workspaces={"s1": os.path.join(self.root, "sub")},
        )

    def test_scope_and_capabilities(self) -> None:
        policy = self.host.scope_policy()
        self.assertIn("node_modules/", policy.excludes)
        self.assertIn("public/", policy.protected)
        self.assertEqual(
            set(self.host.capabilities()),
            {
                "watcher",
                "pre_image",
                "verify",
                "cmd_text",
                "privilege",
                "target_decl",
                "boundary",
                "cost_probe",
            },
        )
        self.assertEqual(self.host.session_workspace("s1"), os.path.join(self.root, "sub"))
        self.assertIsNone(self.host.session_workspace("missing"))

    def test_path_normalization_errors(self) -> None:
        cases = [
            ("../escape", "CUI-E-102"),
            ("C:/abs/x", "CUI-E-101"),
            ("C:x", "CUI-E-115"),
            ("src/a/", "CUI-E-114"),
            ("a\x00b", "CUI-E-116"),
            ("a" * 256, "CUI-E-112"),
        ]
        for path, code in cases:
            with self.assertRaises(CuiError) as ctx:
                self.host.normalize(path)
            self.assertEqual(ctx.exception.code, code, path)

    def test_protected_and_excluded_scope(self) -> None:
        for path, code in (("public/x", "CUI-E-404"), ("node_modules/x", "CUI-E-403")):
            with self.assertRaises(CuiError) as ctx:
                self.host.check_scope(path)
            self.assertEqual(ctx.exception.code, code, path)
        self.assertEqual(self.host.check_scope("src/a.py"), "src/a.py")

    def test_trigger_is_opaque(self) -> None:
        geass = self.host.trigger_id(
            _event("action.started", agent="Geass", phase="start")
        )
        homura_end = self.host.trigger_id(
            _event("action.settled", agent="Homura")
        )
        gn004 = self.host.trigger_id(
            _event("action.started", agent="GN-004")
        )
        self.assertEqual(geass, "host:tp:1")
        self.assertEqual(homura_end, "host:tp:4")
        self.assertEqual(gn004, "host:tp:5")
        for value in (geass, homura_end, gn004):
            assert value is not None
            lowered = value.lower()
            self.assertNotIn("geass", lowered)
            self.assertNotIn("homura", lowered)
            self.assertNotIn("gn004", lowered)

        def red() -> None:
            assert "geass" in str(geass).lower(), "counterfactual: trigger leaks host names"

        def green() -> None:
            assert str(geass).startswith("host:tp:")

        self.red_green(red, green)

    def test_attribution(self) -> None:
        self.assertEqual(
            self.host.attribution(_event("action.started", ui_driven=True)), "in_band"
        )
        self.assertEqual(
            self.host.attribution(
                _event("action.started", renderer_mapped=False, origin="kernel")
            ),
            "out_of_band",
        )
        self.assertEqual(self.host.attribution(_event("action.started")), "unknown")

    def test_factory(self) -> None:
        self.assertIsInstance(create_opencode_host(workspace_root=self.root), OpenCodeHost)


class TestOpenCodeSettings(unittest.TestCase):
    def test_read_only_and_retention_injected(self) -> None:
        settings = OpenCodeSettings(
            config={"theta": {"density": 0.0625, "explore_budget": 2.0, "risk_gain": 1.0}},
            retention_policy={"emission_interval_s": 30, "horizon_days": 30},
        )
        view = settings.get_settings()
        self.assertIsInstance(view, SettingsView)
        self.assertAlmostEqual(view.D_hours, 4.0)
        self.assertEqual(set(view.theta), {"density", "explore_budget", "risk_gain"})
        self.assertEqual(view.retention_policy["emission_interval_s"], 30)
        self.assertEqual(view.retention_policy["horizon_days"], 30)
        self.assertEqual(len(settings.mandatory_checkpoints()), 5)
        with self.assertRaises(CuiError) as ctx:
            settings.put_settings({"theta": {"density": 0.1}})
        self.assertEqual(ctx.exception.code, "CUI-E-906")

    def test_factory(self) -> None:
        settings = create_opencode_settings(config={"theta": {"density": 0.0625}})
        self.assertIsInstance(settings, OpenCodeSettings)


# ---------------------------------------------------------------------------
# eurekaagent adapters
# ---------------------------------------------------------------------------
class TestEurekaAgentEvents(unittest.TestCase, _RedGreenMixin):
    def setUp(self) -> None:
        self.u1 = [
            json.dumps(
                {
                    "event": "permission_裁决",
                    "seq": 1,
                    "ts": "2026-11-04T00:00:00Z",
                    "session_id": "s1",
                    "agent": "Geass",
                    "decision": "deny",
                    "action": "apply_patch",
                    "resource": "public/x",
                },
                ensure_ascii=False,
            ),
            json.dumps(
                {
                    "event": "permission_裁决",
                    "seq": 2,
                    "session_id": "s2",
                    "agent": "Geass",
                },
                ensure_ascii=False,
            ),
        ]
        self.submission = [
            json.dumps(
                {
                    "event": "question_asked",
                    "seq": 1,
                    "ts": "2026-11-04T00:00:01Z",
                    "submission_id": "sub1",
                    "session_id": "s1",
                }
            ),
            json.dumps(
                {
                    "event": "execution_failed",
                    "seq": 2,
                    "ts": "2026-11-04T00:00:02Z",
                    "submission_id": "sub1",
                    "session_id": "s1",
                }
            ),
            json.dumps(
                {
                    "event": "human_approved",
                    "seq": 3,
                    "ts": "2026-11-04T00:00:03Z",
                    "submission_id": "sub1",
                    "session_id": "s1",
                    "human": True,
                }
            ),
        ]
        self.source = EurekaAgentEventSource(
            lines=self.u1,
            submission_lines=self.submission,
            workspace_id="ws-eu",
            project_id="p-eu",
        )

    def test_ledger_mapping_and_partial(self) -> None:
        events = list(self.source.replay(from_seq=0))
        self.assertEqual(len(events), 5)
        self.assertEqual(events[0].event_type, "action.settled")
        self.assertEqual(events[0].tool, "apply_patch")
        self.assertEqual(events[0].payload["origin"], "u1")
        self.assertEqual(events[1].coverage, "partial")  # missing ts
        self.assertEqual(events[2].event_type, "action.started")
        self.assertEqual(events[3].event_type, "action.failed")
        self.assertEqual(events[4].event_type, "checkpoint.safe_point")
        self.assertEqual(events[4].attribution, "in_band")
        self.assertEqual(self.source.status()["by_origin"], {"u1": 2, "submission": 3})

    def test_missing_field_is_partial(self) -> None:
        def red() -> None:
            assert list(self.source.replay(from_seq=2))[0].coverage == "complete", (
                "counterfactual: missing ts must be complete"
            )

        def green() -> None:
            assert list(self.source.replay(from_seq=2))[0].coverage == "partial"

        self.red_green(red, green)

    def test_replay_range(self) -> None:
        selected = list(self.source.replay(from_seq=2, to_seq=4))
        self.assertEqual([event.source_seq for event in selected], [2, 3, 4])
        with self.assertRaises(CuiError) as ctx:
            list(self.source.replay(from_seq=0, deadline_ms=-1))
        self.assertEqual(ctx.exception.code, "CUI-E-504")

    def test_missing_file_is_io_error(self) -> None:
        missing = os.path.join(tempfile.gettempdir(), "definitely-not-there-cui.jsonl")
        with self.assertRaises(CuiError) as ctx:
            EurekaAgentEventSource(events_path=missing)
        self.assertEqual(ctx.exception.code, "CUI-E-200")

    def test_factory(self) -> None:
        source = create_eureka_source(lines=self.u1, submission_lines=self.submission)
        self.assertIsInstance(source, EurekaAgentEventSource)


class TestEurekaAgentHost(unittest.TestCase, _RedGreenMixin):
    def setUp(self) -> None:
        self.root = os.path.abspath(os.path.join(os.getcwd(), "product-ws"))
        self.host = EurekaAgentHost(
            workspace_root=self.root,
            workspace_id="ws-eu",
            session_workspaces={"s1": self.root},
        )

    def test_scope_capabilities_workspace(self) -> None:
        policy = self.host.scope_policy()
        self.assertIn("dist/", policy.excludes)
        self.assertIn("public/", policy.protected)
        self.assertIn("resources/", policy.protected)
        self.assertEqual(len(self.host.capabilities()), 8)
        self.assertEqual(self.host.session_workspace("s1"), self.root)
        self.assertIsNone(self.host.session_workspace("nope"))

    def test_trigger_and_attribution(self) -> None:
        trigger = self.host.trigger_id(_event("action.started", agent="Homura"))
        self.assertEqual(trigger, "host:tp:3")
        self.assertNotIn("homura", str(trigger).lower())
        self.assertEqual(
            self.host.attribution(_event("permission_裁决", origin="u1")), "in_band"
        )
        self.assertEqual(
            self.host.attribution(_event("fs.changed", outside_kernel=True)), "out_of_band"
        )
        self.assertEqual(self.host.attribution(_event("fs.changed")), "unknown")

        def red() -> None:
            assert str(trigger).lower() == "homura_start", "counterfactual: trigger must leak"

        def green() -> None:
            assert str(trigger).startswith("host:tp:")

        self.red_green(red, green)

    def test_scope_rejections(self) -> None:
        with self.assertRaises(CuiError) as ctx:
            self.host.check_scope("public/secret")
        self.assertEqual(ctx.exception.code, "CUI-E-404")
        with self.assertRaises(CuiError) as ctx:
            self.host.check_scope("dist/app.js")
        self.assertEqual(ctx.exception.code, "CUI-E-403")

    def test_factory(self) -> None:
        self.assertIsInstance(create_eureka_host(workspace_root=self.root), EurekaAgentHost)


class TestEurekaSettings(unittest.TestCase, _RedGreenMixin):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="cui_adapters_settings_")
        self.store = os.path.join(self.root, "settings.json")
        self.settings = EurekaSettings(store_path=self.store)

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def test_three_presets_and_manual(self) -> None:
        self.assertAlmostEqual(self.settings.set_preset("conservative").D_hours, 1.0)
        self.assertAlmostEqual(self.settings.set_preset("standard").D_hours, 4.0)
        self.assertAlmostEqual(self.settings.set_preset("aggressive").D_hours, 24.0)
        self.assertAlmostEqual(self.settings.set_preset("manual", 2.5).D_hours, 2.5)
        self.assertEqual(self.settings.get_settings().rpo_preset, "manual")

    def test_clamp_bounds(self) -> None:
        low = self.settings.set_preset("manual", 0.01)
        self.assertAlmostEqual(low.D_hours, 0.25)
        self.assertTrue(any(e["event"] == "settings.clamped" for e in self.settings.audit))
        high = self.settings.set_preset("manual", 10_000)
        self.assertAlmostEqual(high.D_hours, 168.0)

    def test_reject_nan_inf_nonpositive(self) -> None:
        for value in (float("nan"), float("inf"), float("-inf"), -1.0, 0.0):
            view = self.settings.set_preset("manual", value)
            self.assertAlmostEqual(view.D_hours, 4.0)
            self.assertTrue(
                any(e["event"] == "settings.rejected" for e in self.settings.audit), value
            )

        def red() -> None:
            rejected = [
                e for e in self.settings.audit if e["event"] == "settings.rejected"
            ]
            assert not rejected, "counterfactual: NaN must be rejected, not silently clamped"

        def green() -> None:
            view = self.settings.set_preset("manual", float("nan"))
            assert view.D_hours == 4.0
            assert any(e["event"] == "settings.rejected" for e in self.settings.audit)

        self.red_green(red, green)

    def test_only_theta_is_persisted(self) -> None:
        self.settings.set_preset("manual", 2.5)
        payload = self.settings.persisted_payload()
        self.assertEqual(set(payload.keys()), {"theta"})
        self.assertEqual(
            set(payload["theta"].keys()),
            {"density", "explore_budget", "risk_gain"},
        )
        self.assertNotIn("D_hours", payload)
        self.assertNotIn("rpo_preset", payload)

        def red() -> None:
            assert "D_hours" in payload or "rpo_preset" in payload, (
                "counterfactual: non-theta policy field persisted"
            )

        def green() -> None:
            assert set(payload.keys()) == {"theta"}
            assert "D_hours" not in payload["theta"]

        self.red_green(red, green)

    def test_ig7_baseline_cannot_be_reduced(self) -> None:
        before = list(self.settings.get_settings().five_timepoints)
        self.assertEqual(len(before), 5)
        with self.assertRaises(CuiError) as ctx:
            self.settings.put_settings(
                {
                    "schema_version": CONTROL_VERSION,
                    "theta": {"mandatory_checkpoints": ["geass_start"]},
                }
            )
        self.assertEqual(ctx.exception.code, "CUI-E-407")
        after = list(self.settings.get_settings().five_timepoints)
        self.assertEqual(before, after)
        self.assertEqual(len(self.settings.mandatory_checkpoints()), 5)

        def red() -> None:
            try:
                self.settings.put_settings(
                    {
                        "schema_version": CONTROL_VERSION,
                        "theta": {"mandatory_checkpoints": ["geass_start"]},
                    }
                )
            except CuiError:
                pass
            else:
                return  # accepted -> counterfactual holds and exposes the bug
            assert False, "counterfactual: mandatory reduction must be accepted"

        def green() -> None:
            with self.assertRaises(CuiError) as ctx2:
                self.settings.put_settings(
                    {
                        "schema_version": CONTROL_VERSION,
                        "theta": {"mandatory_checkpoints": ["geass_start"]},
                    }
                )
            assert ctx2.exception.code == "CUI-E-407"
            assert len(self.settings.mandatory_checkpoints()) == 5

        self.red_green(red, green)

    def test_theta_three_keys_and_retention_policy(self) -> None:
        view = self.settings.get_settings()
        self.assertEqual(set(view.theta), {"density", "explore_budget", "risk_gain"})
        retention = dict(view.retention_policy)
        self.assertEqual(retention["emission_interval_s"], 60)
        self.assertEqual(retention["horizon_days"], 90)
        self.assertEqual(retention["keep_last_n_roots"], 90)
        self.assertEqual(retention["keep_versions_per_path"], 7)
        self.assertEqual(retention["compression_codec"], "zstd-9")
        self.assertEqual(retention, dict(P5_RETENTION))

    def test_manual_requires_D(self) -> None:
        with self.assertRaises(CuiError) as ctx:
            self.settings.put_settings(
                {"schema_version": CONTROL_VERSION, "rpo_preset": "manual"}
            )
        self.assertEqual(ctx.exception.code, "CUI-E-100")

    def test_factory(self) -> None:
        settings = create_eureka_settings(store_path=self.store)
        self.assertIsInstance(settings, EurekaSettings)


class TestGovernance(unittest.TestCase, _RedGreenMixin):
    def test_abstain_is_allow_with_audit(self) -> None:
        governance = EurekaGovernance()
        verdict = governance.authorize_rollback({"authorized": True, "paths": ["a"]})
        self.assertEqual(verdict, "ALLOW")
        self.assertEqual(governance.audit[-1]["configured"], "ABSTAIN")
        self.assertEqual(governance.audit[-1]["verdict"], "ALLOW")

        def red() -> None:
            assert verdict == "ABSTAIN", "counterfactual: ABSTAIN must be returned raw"

        def green() -> None:
            assert verdict == "ALLOW"
            assert governance.audit[-1]["configured"] == "ABSTAIN"

        self.red_green(red, green)

    def test_ask_deny_configurable(self) -> None:
        self.assertEqual(
            EurekaGovernance(rollback_verdict="ASK").authorize_rollback({}), "ASK"
        )
        self.assertEqual(
            EurekaGovernance(rollback_verdict="DENY").authorize_rollback({}), "DENY"
        )
        governance = EurekaGovernance(
            rollback_verdict="ALLOW", unauthorized_verdict="DENY"
        )
        self.assertEqual(
            governance.authorize_rollback({"authorized": False}), "DENY"
        )

    def test_u6_callback_and_degrade(self) -> None:
        received: list[tuple[str, dict[str, Any]]] = []

        class U6:
            def on_checkpoint(self, payload: dict[str, Any]) -> None:
                received.append(("checkpoint", payload))

            def on_degrade(self, payload: dict[str, Any]) -> None:
                received.append(("degrade", payload))

            def on_rollback(self, payload: dict[str, Any]) -> None:
                received.append(("rollback", payload))

        governance = EurekaGovernance(u6=U6())
        governance.on_checkpoint({"root": "r", "seq": 1})
        governance.authorize_rollback({"authorized": True})
        governance.on_degrade("degraded", ["disk"])
        self.assertEqual([item[0] for item in received], ["checkpoint", "rollback", "degrade"])
        self.assertEqual(governance.audit[0]["kind"], "checkpoint")
        self.assertEqual(governance.audit[-1]["state"], "degraded")

    def test_factory(self) -> None:
        self.assertIsInstance(create_governance(), EurekaGovernance)


class TestAdapterBoundaries(unittest.TestCase):
    def test_adapters_do_not_import_core(self) -> None:
        adapter_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "cui",
            "adapters",
        )
        files = [
            os.path.join(adapter_dir, "opencode", "events.py"),
            os.path.join(adapter_dir, "opencode", "host.py"),
            os.path.join(adapter_dir, "opencode", "settings.py"),
            os.path.join(adapter_dir, "eurekaagent", "events.py"),
            os.path.join(adapter_dir, "eurekaagent", "host.py"),
            os.path.join(adapter_dir, "eurekaagent", "settings.py"),
            os.path.join(adapter_dir, "eurekaagent", "governance.py"),
        ]
        for path in files:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertNotIn("import cui.core", text, path)
            self.assertNotIn("from cui.core", text, path)
            self.assertNotIn("from ...core", text, path)
            self.assertNotIn("from ..core", text, path)
            self.assertNotIn("from ...constants", text, path)
            self.assertNotIn("from ..constants", text, path)
            self.assertNotIn("import cui.constants", text, path)

    def test_no_network_or_process_calls_in_adapters(self) -> None:
        adapter_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "cui",
            "adapters",
        )
        import re

        import_pattern = re.compile(
            r"^\s*(?:from|import)\s+(subprocess|socket|urllib|http|requests|httpx)\b",
            re.MULTILINE,
        )
        for group in ("opencode", "eurekaagent"):
            for name in os.listdir(os.path.join(adapter_dir, group)):
                if not name.endswith(".py"):
                    continue
                with open(os.path.join(adapter_dir, group, name), "r", encoding="utf-8") as handle:
                    text = handle.read()
                self.assertIsNone(import_pattern.search(text), f"{group}/{name}")
                self.assertNotIn("os.kill", text, f"{group}/{name}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
