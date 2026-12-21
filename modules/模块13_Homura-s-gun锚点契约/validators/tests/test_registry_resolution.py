# -*- coding: utf-8 -*-
"""Registry resolution tests for anchor_validate (D1=A: follow project repo).

Modes (env REGISTRY_TEST_MODE):
  green (default) -- normal expectations, all tests must pass.
  red             -- every expectation is inverted; every test must FAIL with
                     AssertionError (red-first counterfactual discrimination).

Run:
  python modules/模块13_Homura-s-gun锚点契约/validators/tests/test_registry_resolution.py
  $env:REGISTRY_TEST_MODE="red"; python modules/.../tests/test_registry_resolution.py
"""

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
VALIDATORS_DIR = TESTS_DIR.parent
MODULE_DIR = VALIDATORS_DIR.parent
REPO_ROOT = MODULE_DIR.parents[1]

if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from validators import anchor_validate as av  # noqa: E402

MODE = os.environ.get("REGISTRY_TEST_MODE", "green").strip().lower() or "green"
WALL_S = 60.0
_START = time.monotonic()


def _write_registry(path, scope_names):
    path.parent.mkdir(parents=True, exist_ok=True)
    entries = "\n".join(
        '  - scope: "' + name + '"\n    aliases: []' for name in scope_names
    )
    path.write_text(
        "version: scope/v1\nscopes:\n" + entries + "\n", encoding="utf-8"
    )
    return path


def _write_doc(repo, scope, doc_name="probe.md"):
    body = "# probe\n\nbody line\n\n"
    body_hash = "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()
    payload = {
        "schema": "anchor/v1",
        "scope": scope,
        "claims": [
            {
                "id": "probe.doc.craft",
                "subject": {"kind": "document", "id": doc_name},
                "claim_type": "craft",
                "asserted_status": "未闭合",
                "asserted_by": {"kind": "agent", "actor": "registry-test"},
                "generation": 1,
                "supersedes": None,
                "status": "declared",
                "body_hash": body_hash,
                "evidence": [],
                "authority": {
                    "kind": "none",
                    "actor": "none",
                    "decided_at": "2026-12-17T00:00:00Z",
                },
                "valid_until": {"seq": 1},
                "provenance": "declared",
                "asserted_at": "2026-12-17T00:00:00Z",
            }
        ],
    }
    block = "```anchor\n" + json.dumps(payload, ensure_ascii=False, indent=2) + "\n```\n"
    doc_path = repo / doc_name
    doc_path.write_text(body + block, encoding="utf-8", newline="\n")
    return doc_path


def _l02_violations(payload):
    out = []
    for res in payload.get("results", []):
        for v in res.get("violations", []):
            if v.get("rule") == "L-02":
                out.append(v)
    return out


class RegistryResolutionTest(unittest.TestCase):
    def setUp(self):
        if time.monotonic() - _START > WALL_S:
            raise TimeoutError("test wall exceeded %.0fs" % WALL_S)

    def _expect(self, cond, msg):
        if MODE == "red":
            self.assertFalse(cond, "RED-NON-DISCRIMINATING: " + msg)
        else:
            self.assertTrue(cond, msg)

    def test_1_non_platform_repo_uses_local_registry(self):
        with tempfile.TemporaryDirectory(prefix="av_reg_local_") as tmp:
            repo = Path(tmp)
            reg = _write_registry(
                repo / ".eureka" / ".anchors" / "scopes.yaml", ["localproj/demo"]
            )
            doc = _write_doc(repo, "localproj/demo")
            ctx = av.build_context(repo_root=repo)
            self._expect(
                ctx.registry.source.resolve() == reg.resolve(),
                "non-platform repo_root must resolve to local registry, got %s"
                % ctx.registry.source,
            )
            self._expect(
                "localproj/demo" in ctx.registry.names,
                "local registry names must be loaded",
            )
            payload = av.validate_paths(
                [str(doc)], ctx, carrier="legacy", hash_scope="none"
            )
            self._expect(
                len(_l02_violations(payload)) == 0,
                "local scope must pass L-02: %r" % _l02_violations(payload),
            )

    def test_2_non_platform_repo_without_local_registry_fails_closed(self):
        with tempfile.TemporaryDirectory(prefix="av_reg_missing_") as tmp:
            repo = Path(tmp)
            doc = _write_doc(repo, "f37/homura-s-gun")
            raised = None
            try:
                av.build_context(repo_root=repo)
            except av.UsageError as exc:
                raised = exc
            self._expect(
                raised is not None,
                "non-platform repo_root without local registry must fail closed",
            )
            if raised is not None:
                text = str(raised)
                self._expect(
                    "scope registry not found in repo:" in text,
                    "error must name missing repo registry, got %r" % text,
                )
                self._expect(
                    str((repo / ".eureka" / ".anchors" / "scopes.yaml")) in text,
                    "error must include expected local path, got %r" % text,
                )
            # Also prove no fallback even when the doc uses a platform scope.
            raised_doc = None
            if raised is None:
                try:
                    ctx = av.build_context(repo_root=repo)
                    dl02 = _l02_violations(
                        av.validate_paths(
                            [str(doc)], ctx, carrier="legacy", hash_scope="none"
                        )
                    )
                except av.UsageError as exc:
                    raised_doc = exc
                else:
                    raised_doc = None if not dl02 else RuntimeError("l02")
            self._expect(
                raised is None or raised_doc is None,
                "fail-closed must raise before any platform fallback",
            )

    def test_3_platform_repo_root_and_default_keep_platform_registry(self):
        expected = av.DEFAULT_REGISTRY.resolve()
        with tempfile.TemporaryDirectory(prefix="av_reg_platform_") as tmp:
            doc = _write_doc(Path(tmp), "f37/homura-s-gun")
            ctx_default = av.build_context()
            self._expect(
                ctx_default.registry.source.resolve() == expected,
                "no repo_root must keep default platform registry, got %s"
                % ctx_default.registry.source,
            )
            ctx_platform = av.build_context(repo_root=av.REPO_ROOT_DEFAULT)
            self._expect(
                ctx_platform.registry.source.resolve() == expected,
                "platform repo_root must keep platform registry, got %s"
                % ctx_platform.registry.source,
            )
            self._expect(
                "f37/homura-s-gun" in ctx_platform.registry.names,
                "platform registry must contain platform scope",
            )

    def test_4_explicit_registry_always_wins(self):
        with tempfile.TemporaryDirectory(prefix="av_reg_explicit_") as tmp:
            repo = Path(tmp) / "project"
            repo.mkdir()
            explicit = _write_registry(
                Path(tmp) / "explicit_scopes.yaml", ["explicit/only"]
            )
            doc = _write_doc(repo, "explicit/only")
            ctx = av.build_context(registry_path=explicit, repo_root=repo)
            self._expect(
                ctx.registry.source.resolve() == explicit.resolve(),
                "explicit registry must win, got %s" % ctx.registry.source,
            )
            payload = av.validate_paths(
                [str(doc)], ctx, carrier="legacy", hash_scope="none"
            )
            self._expect(
                len(_l02_violations(payload)) == 0,
                "explicit registry scope must pass L-02",
            )

    def test_5_cli_local_registry_exit_zero(self):
        with tempfile.TemporaryDirectory(prefix="av_reg_cli_ok_") as tmp:
            repo = Path(tmp)
            _write_registry(
                repo / ".eureka" / ".anchors" / "scopes.yaml", ["localproj/demo"]
            )
            doc = _write_doc(repo, "localproj/demo")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                rc = av.main(
                    [
                        str(doc),
                        "--repo-root",
                        str(repo),
                        "--carrier",
                        "legacy",
                        "--hash-scope",
                        "none",
                        "--quiet",
                    ]
                )
            self._expect(rc == 0, "CLI with local registry must exit 0, got %r" % rc)

    def test_6_cli_missing_local_registry_exit_two(self):
        with tempfile.TemporaryDirectory(prefix="av_reg_cli_miss_") as tmp:
            repo = Path(tmp)
            doc = _write_doc(repo, "f37/homura-s-gun")
            out_json = Path(tmp) / "error.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                rc = av.main(
                    [
                        str(doc),
                        "--repo-root",
                        str(repo),
                        "--carrier",
                        "legacy",
                        "--hash-scope",
                        "none",
                        "--quiet",
                        "--json-out",
                        str(out_json),
                    ]
                )
            self._expect(
                rc == 2,
                "CLI without local registry must fail closed with exit 2, got %r" % rc,
            )
            text = out_json.read_text(encoding="utf-8") if out_json.exists() else buf.getvalue()
            self._expect(
                "scope registry not found in repo" in text,
                "error payload must mention missing repo registry, got %r" % text,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
