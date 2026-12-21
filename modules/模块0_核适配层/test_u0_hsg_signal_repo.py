# -*- coding: utf-8 -*-
"""W1-B 2026-12-15 · HSG repo-scoped header / signal card injection tests.

Run from module dir: ``python -m pytest test_u0_hsg_signal_repo.py -q``.
No network / no visible window / no live service; workspaces are built in
``tmp_path``.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_hsg_signal as hsg  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

_FAKE_HASH = "sha256:" + ("a" * 64)


def _header_doc(claim_id: str, *, scope: str = "s5", claim_type: str = "closure",
                asserted_status: str = "未闭合", authority_kind: str = "none",
                valid_until: bool = False) -> str:
    claim = {
        "id": claim_id,
        "subject": {"kind": "document", "id": f"{claim_id}.doc"},
        "claim_type": claim_type,
        "asserted_status": asserted_status,
        "asserted_by": {"kind": "agent", "actor": "Homura"},
        "asserted_at": "2026-12-15T00:00:00+08:00",
        "generation": 1,
        "status": "declared",
        "body_hash": _FAKE_HASH,
        "evidence": [{"kind": "file", "ref": "spec.md", "hash": _FAKE_HASH}],
        "authority": {
            "kind": authority_kind,
            "actor": "human" if authority_kind == "human" else "none",
            "decided_at": "2026-12-15T00:00:00+08:00",
        },
        "provenance": "declared",
    }
    if valid_until:
        claim["valid_until"] = {"dependency": _FAKE_HASH}
    header = {"schema": "anchor-header/v1", "scope": scope, "claims": [claim]}
    return "# repo anchor doc\n```anchor-header\n" + json.dumps(header, ensure_ascii=False) + "\n```\n\nbody text\n"


_SCOPES_YAML = """\
version: scope/v1
registry_id: eureka-scope-registry
owner: Homura
scopes:
  - scope: "media-modules"
    project: "media-modules"
    line: null
    phase: null
    environment: null
    owner: Homura
    status: active
    parent: null
    description: "local repo scope"
    allowed_path_prefixes:
      - ".eureka/.anchors/specs/media-modules/"
    aliases: []
    supersedes: []
"""


def _healthy_repo(root: Path) -> Path:
    """5 fixed docs, claim_type=evidence, authority=human, valid_until present."""
    names = ("checklist", "note", "spec", "tasks", "topology")
    docs = {
        f".eureka/.anchors/specs/media-modules/{name}.md": _header_doc(
            f"media-modules.doc.{name}",
            scope="media-modules",
            claim_type="evidence",
            authority_kind="human",
            valid_until=True,
        )
        for name in names
    }
    _make_repo(root, docs)
    (root / ".eureka" / ".anchors" / "scopes.yaml").write_text(
        _SCOPES_YAML, encoding="utf-8"
    )
    return root


def _make_repo(root: Path, docs: dict[str, str]) -> Path:
    anchors = root / ".eureka" / ".anchors"
    anchors.mkdir(parents=True, exist_ok=True)
    for rel, content in docs.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


class HsgRepoInjectionTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        hsg.configure(
            reset=True,
            enabled=True,
            push_fn=None,
            publisher=None,
            leaf_provider=lambda: (),
        )

    def tearDown(self) -> None:
        hsg.reset_state()
        hsg.configure(push_fn=None, publisher=None, leaf_provider=None)
        self._tmp.cleanup()

    def test_repo_first_prompt_injects_header_and_card_then_dedups(self) -> None:
        _make_repo(
            self.repo,
            {
                ".eureka/.anchors/specs/T1_anchor/spec.md": _header_doc(
                    "T1.anchor.spec", scope="s5", claim_type="closure"
                )
            },
        )
        sid = "ses_repo_first"
        text, injected = hsg.prepare_prompt(sid, "hello", repo_root=str(self.repo))

        self.assertIn(hsg.HEADER_OPEN, text)
        self.assertIn("s5 | T1.anchor.spec |", text)
        self.assertIn(".eureka/.anchors/specs/T1_anchor/spec.md", text)
        self.assertIn("[HSG 信号卡", text)
        self.assertTrue(injected, "repo 非 OK 锚点应注入信号卡")
        self.assertFalse(injected[0]["ok"])
        self.assertEqual(injected[0]["boundary"], "session_resume")
        self.assertEqual(hsg._STATE["session_repo"].get(sid), str(self.repo.resolve()))

        text2, injected2 = hsg.prepare_prompt(sid, "again", repo_root=str(self.repo))
        self.assertEqual(text2, "again")
        self.assertEqual(injected2, [])

    def test_repo_created_session_repushes_session_start_with_repo_leaves(self) -> None:
        _make_repo(
            self.repo,
            {
                ".eureka/.anchors/specs/T1_anchor/spec.md": _header_doc(
                    "T1.anchor.start", scope="s5", claim_type="closure"
                )
            },
        )
        sid = "ses_repo_created"
        self.assertIsNotNone(hsg.note_session_created(sid))
        text, injected = hsg.prepare_prompt(sid, "task", repo_root=str(self.repo))
        self.assertIn(hsg.HEADER_OPEN, text)
        self.assertTrue(injected)
        self.assertEqual(injected[0]["boundary"], "session_start")
        self.assertFalse(injected[0]["ok"])
        # header/keys are recorded for the session
        self.assertIn(hsg.HEADER_OPEN, text)
        text2, injected2 = hsg.prepare_prompt(sid, "second", repo_root=str(self.repo))
        self.assertEqual(text2, "second")
        self.assertEqual(injected2, [])

    def test_push_boundary_uses_recorded_repo_leaves(self) -> None:
        _make_repo(
            self.repo,
            {
                ".eureka/.anchors/specs/T1_anchor/spec.md": _header_doc(
                    "T1.anchor.card", scope="s5", claim_type="closure"
                )
            },
        )
        sid = "ses_repo_card"
        hsg.prepare_prompt(sid, "hello", repo_root=str(self.repo))
        card = hsg.push_boundary("pre_closure", sid)
        self.assertFalse(card["ok"])
        self.assertEqual(card["status"], "attention")
        self.assertGreater(card["total_leaves"], 0)
        self.assertTrue(any("s5::closure" in str(item.get("key")) for item in card["items"]))

    def test_repo_ok_anchor_injects_header_only_no_card(self) -> None:
        _make_repo(
            self.repo,
            {
                ".eureka/.anchors/specs/T2_ok/spec.md": _header_doc(
                    "T2.ok.spec",
                    scope="s5",
                    claim_type="custom",
                    asserted_status="已闭合",
                    authority_kind="human",
                )
            },
        )
        sid = "ses_repo_ok"
        text, injected = hsg.prepare_prompt(sid, "plain", repo_root=str(self.repo))
        self.assertIn(hsg.HEADER_OPEN, text)
        self.assertIn("s5 | T2.ok.spec |", text)
        self.assertNotIn("[HSG 信号卡", text)
        self.assertEqual(injected, [])

    def test_empty_repo_does_not_inject_or_crash(self) -> None:
        (self.repo / ".eureka" / ".anchors").mkdir(parents=True, exist_ok=True)
        sid = "ses_repo_empty"
        text, injected = hsg.prepare_prompt(sid, "nothing", repo_root=str(self.repo))
        self.assertEqual(text, "nothing")
        self.assertEqual(injected, [])

    def test_repo_without_anchors_dir_does_not_crash(self) -> None:
        sid = "ses_repo_bare"
        text, injected = hsg.prepare_prompt(sid, "bare", repo_root=str(self.repo))
        self.assertEqual(text, "bare")
        self.assertEqual(injected, [])

    def test_anchor_drafts_skipped_and_app_root_is_legacy(self) -> None:
        _make_repo(
            self.repo,
            {
                ".eureka/.anchors/.anchor-drafts/draft.md": _header_doc(
                    "T3.draft", scope="s5", claim_type="closure"
                )
            },
        )
        text, injected = hsg.prepare_prompt(
            "ses_repo_draft", "skip", repo_root=str(self.repo)
        )
        self.assertEqual(text, "skip")
        self.assertEqual(injected, [])
        self.assertIsNone(hsg._normalize_repo_root(hsg._PROJECT_ROOT))

    def test_governance_submit_card_reflects_repo_leaves(self) -> None:
        _make_repo(
            self.repo,
            {
                ".eureka/.anchors/specs/T4_gov/spec.md": _header_doc(
                    "T4.gov.spec", scope="s5", claim_type="closure"
                )
            },
        )
        sid = "ses_repo_gov"
        hsg.prepare_prompt(sid, "hello", repo_root=str(self.repo))
        card = hsg.on_governance_submit({"submission_type": "GN-004"}, sid)
        self.assertFalse(card["ok"])
        self.assertGreater(card["total_leaves"], 0)
        self.assertTrue(any("s5::closure" in str(item.get("key")) for item in card["items"]))

    def test_healthy_registered_repo_card_is_ok_and_fields_preserved(self) -> None:
        _healthy_repo(self.repo)
        sid = "ses_healthy"
        text, injected = hsg.prepare_prompt(sid, "hello", repo_root=str(self.repo))
        self.assertIn(hsg.HEADER_OPEN, text)
        self.assertNotIn("[HSG 信号卡", text, "OK 卡按设计不注入")
        self.assertEqual(injected, [])

        leaves = hsg._repo_leaves(self.repo)
        self.assertEqual(len(leaves), 5)
        for leaf in leaves:
            self.assertEqual(leaf.claim_type, "evidence")
            self.assertEqual(leaf.authority.get("kind"), "human")
            self.assertTrue(leaf.evidence)
            self.assertTrue(leaf.valid_until)
            self.assertEqual(leaf.subject_kind, "document")
            self.assertEqual(leaf.subject_id, f"{leaf.anchor_id}.doc")
            self.assertEqual(leaf.claim.get("id"), leaf.anchor_id)
        self.assertEqual(
            hsg._repo_registry_path(self.repo),
            str(self.repo / ".eureka" / ".anchors" / "scopes.yaml"),
        )

        card = hsg.push_boundary("session_start", sid)
        self.assertTrue(card["ok"], card)
        self.assertEqual(card["status"], "nominal")
        self.assertEqual(card["total_leaves"], 5)
        self.assertEqual(card["items"], [])

        text2, injected2 = hsg.prepare_prompt(sid, "again", repo_root=str(self.repo))
        self.assertEqual(text2, "again")
        self.assertEqual(injected2, [])

    def test_non_ok_repo_card_condition_is_real_not_scope_unregistered(self) -> None:
        _healthy_repo(self.repo)
        _make_repo(
            self.repo,
            {
                ".eureka/.anchors/specs/media-modules/closure.md": _header_doc(
                    "media-modules.doc.closure",
                    scope="media-modules",
                    claim_type="closure",
                    authority_kind="none",
                )
            },
        )
        sid = "ses_nonok_registered"
        text, injected = hsg.prepare_prompt(sid, "hello", repo_root=str(self.repo))
        self.assertIn(hsg.HEADER_OPEN, text)
        self.assertIn("[HSG 信号卡", text)
        self.assertEqual(len(injected), 1)
        card = injected[0]
        self.assertFalse(card["ok"])
        self.assertGreater(card["total_leaves"], 5)
        closure_items = [
            item for item in card["items"] if "media-modules::closure" == item.get("key")
        ]
        self.assertTrue(closure_items, card["items"])
        self.assertIn(
            closure_items[0]["condition"], ("authority_insufficient", "closure_unsettled")
        )
        for item in card["items"]:
            self.assertNotEqual(item.get("condition"), "unregistered_scope")
            self.assertNotIn("scope:unregistered", str(item.get("meaning") or ""))

    def test_push_fn_without_registry_signature_keeps_legacy_call(self) -> None:
        _healthy_repo(self.repo)
        calls = []

        def _old_push(boundary, leaves, *, at=None):
            calls.append((boundary, tuple(leaves)))
            return {
                "boundary": boundary, "ok": False, "status": "attention",
                "lines": ["line"], "items": [], "total_leaves": len(tuple(leaves)),
                "line_count": 1, "at": at,
            }

        hsg.configure(push_fn=_old_push)
        sid = "ses_old_push"
        hsg._remember_session_repo(sid, str(self.repo.resolve()))
        card = hsg.push_boundary("session_start", sid)
        self.assertEqual(len(calls), 1)
        self.assertEqual(card["total_leaves"], 5)

    def test_push_fn_registry_signature_receives_repo_registry(self) -> None:
        _healthy_repo(self.repo)
        captured = {}

        def _new_push(boundary, leaves, *, at=None, registry=None):
            captured["registry"] = registry
            return {
                "boundary": boundary, "ok": True, "status": "nominal",
                "lines": ["OK"], "items": [], "total_leaves": len(tuple(leaves)),
                "line_count": 1, "at": at,
            }

        hsg.configure(push_fn=_new_push)
        sid = "ses_new_push"
        hsg._remember_session_repo(sid, str(self.repo.resolve()))
        hsg.push_boundary("session_start", sid)
        self.assertEqual(
            captured.get("registry"),
            str(self.repo / ".eureka" / ".anchors" / "scopes.yaml"),
        )


class BridgePromptRepoResolutionTest(unittest.TestCase):
    def test_resolve_prompt_repo_location_wins(self) -> None:
        repo = bridge._resolve_prompt_repo(
            {"directory": "D:/proj/two"},
            {"metadata": {"workspace_root": "D:/proj/one"}},
        )
        self.assertEqual(repo, "D:/proj/two")

    def test_resolve_prompt_repo_metadata_workspace_root(self) -> None:
        self.assertEqual(
            bridge._resolve_prompt_repo(
                None, {"metadata": {"workspace_root": "D:/proj/meta"}}
            ),
            "D:/proj/meta",
        )
        self.assertEqual(
            bridge._resolve_prompt_repo(
                {"directory": ""}, {"data": {"metadata": {"workspace_root": "D:/proj/data"}}}
            ),
            "D:/proj/data",
        )
        self.assertEqual(bridge._resolve_prompt_repo(None, {"id": "ses_x"}), "")
        self.assertEqual(bridge._resolve_prompt_repo("bad", None), "")


class BridgePromptRepoWiringTest(unittest.TestCase):
    def test_bridge_passes_location_directory_and_metadata(self) -> None:
        repo_dir = "D:/proj/location-repo"
        repo_meta = "D:/proj/meta-repo"

        def run_case(body: dict, meta_payload):
            captured: dict = {}
            with mock.patch.object(bridge, "_run_async", side_effect=lambda coro: asyncio.run(coro)):
                with mock.patch.object(bridge, "send_prompt", new=self._send(captured)):
                    with mock.patch.object(bridge._kernel_cfg, "fetch_session_state",
                                           new=self._state()):
                        with mock.patch.object(bridge._kernel_cfg, "_request_json",
                                               new=self._req(captured, meta_payload)):
                            with mock.patch.object(bridge._hsg_signal, "prepare_prompt",
                                                   new=self._prep(captured)):
                                with mock.patch.object(bridge, "_b7_register_prompt_turn",
                                                       new=lambda _sid: 0):
                                    with mock.patch.object(bridge, "_b7_start_prompt_poll",
                                                           new=lambda *a, **k: None):
                                        handler = mock.MagicMock(spec=bridge._BridgeHandler)
                                        handler._read_json_body.return_value = body
                                        handler._send_success.side_effect = lambda result: None
                                        bridge._BridgeHandler._handle_send_prompt(
                                            handler, {"sid": "ses_wire"})
            return captured

        captured = run_case(
            {"prompt": {"text": "hi"}, "location": {"directory": repo_dir}}, None
        )
        self.assertEqual(captured["prepare"].get("repo_root"), repo_dir)

        captured2 = run_case({"prompt": {"text": "hi"}}, {"metadata": {"workspace_root": repo_meta}})
        self.assertEqual(captured2["prepare"].get("repo_root"), repo_meta)
        self.assertTrue(
            any(call[0] == "GET" and call[1] == "/session/ses_wire"
                for call in captured2.get("kernel_calls", [])),
            captured2,
        )

        captured3 = run_case({"prompt": {"text": "hi"}}, {"id": "ses_wire"})
        self.assertNotIn("repo_root", captured3["prepare"])

    @staticmethod
    def _state():
        async def _fake(_sid):
            return {}
        return _fake

    @staticmethod
    def _send(captured):
        async def _fake(session_id, prompt_text, agent=None, location=None):
            captured["prompt"] = prompt_text
            captured["location"] = location
            return {"id": session_id}
        return _fake

    @staticmethod
    def _req(captured, meta_payload):
        async def _fake(method, path, **kwargs):
            captured.setdefault("kernel_calls", []).append((method, path, kwargs))
            return meta_payload
        return _fake

    @staticmethod
    def _prep(captured):
        def _fake(session_id, text, **kwargs):
            captured["prepare"] = {"session_id": session_id, "text": text, **kwargs}
            return text, []
        return _fake


if __name__ == "__main__":
    unittest.main(verbosity=2)
