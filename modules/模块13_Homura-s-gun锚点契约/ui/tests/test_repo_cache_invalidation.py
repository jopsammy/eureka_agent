"""Pytest coverage for repo snapshot cache invalidation in ``ui/serve.py``.

A repo snapshot cache at ``ui/data/repos/<key>.json`` must only be reused while
the sidecar fingerprint (``<key>.fp.json``) still matches the current anchor
surface of the repo (``.eureka/.anchors/**`` + ``.anchors/**``).  Any anchor
change must force the producer to re-run and return fresher data.

All tests use ``tmp_path`` and a fake ``_run_repo_producer`` so the real
``ui/data/repos`` cache and the real producer are never touched.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import pytest

UI_DIR = Path(__file__).resolve().parents[1]


def _load_serve():
    name = "hsg_serve_cache_invalidation_under_test"
    spec = importlib.util.spec_from_file_location(name, UI_DIR / "serve.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _valid_v3(call_no: int) -> dict:
    return {
        "schema": "hsg-real-snapshot/v3",
        "generated_at": "2026-12-15T00:00:00Z",
        "counts": {"claims": 0},
        "lens": {
            "global": 0,
            "unclosed": 0,
            "archive": 0,
            "archive_band": 0,
            "rings": {"closed": 0, "open": 0, "unknown": 0},
        },
        "members": [],
        "probe_call": call_no,
    }


@pytest.fixture()
def env(tmp_path, monkeypatch):
    serve = _load_serve()
    monkeypatch.setattr(serve, "REPO_CACHE_DIR", tmp_path / "repos")

    repo = tmp_path / "repo"
    anchors = repo / ".eureka" / ".anchors" / "specs"
    anchors.mkdir(parents=True)
    (anchors / "x.md").write_text("# anchor x\n", encoding="utf-8")

    calls: list[Path] = []
    state = {"rc": 0, "error_code": "STATUS_UNSUPPORTED"}

    def fake_producer(repo_root, out_path):
        calls.append(Path(repo_root).resolve())
        if state["rc"] != 0:
            body = json.dumps({"error": {"code": state["error_code"]}})
            return state["rc"], body, ""
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(_valid_v3(len(calls)), ensure_ascii=False), encoding="utf-8"
        )
        return 0, "{}", ""

    monkeypatch.setattr(serve, "_run_repo_producer", fake_producer)
    return serve, repo, calls, state


def test_first_ensure_generates_and_writes_sidecar(env):
    serve, repo, calls, _ = env
    assert not serve.repo_cache_path(repo).exists()
    assert not serve.repo_fingerprint_path(repo).exists()

    data = serve.ensure_repo_snapshot(repo)

    assert data["probe_call"] == 1
    assert len(calls) == 1
    assert serve.repo_cache_path(repo).is_file()
    fp_path = serve.repo_fingerprint_path(repo)
    assert fp_path.is_file()
    meta = json.loads(fp_path.read_text(encoding="utf-8"))
    expected = serve.compute_repo_fingerprint(repo)
    assert meta["schema"] == "hsg-repo-fingerprint/v1"
    assert meta["fingerprint"] == expected["fingerprint"]
    assert meta["truncated"] is False


def test_unchanged_second_ensure_hits_cache(env):
    serve, repo, calls, _ = env
    first = serve.ensure_repo_snapshot(repo)
    second = serve.ensure_repo_snapshot(repo)

    assert first["probe_call"] == 1
    assert second["probe_call"] == 1
    assert len(calls) == 1


def test_anchor_change_invalidates_cache_and_returns_new_data(env):
    serve, repo, calls, _ = env
    first = serve.ensure_repo_snapshot(repo)
    assert first["probe_call"] == 1

    anchor = repo / ".eureka" / ".anchors" / "specs" / "x.md"
    anchor.write_text("# anchor x updated with new claims\n", encoding="utf-8")

    second = serve.ensure_repo_snapshot(repo)
    assert second["probe_call"] == 2
    assert len(calls) == 2
    meta = json.loads(serve.repo_fingerprint_path(repo).read_text(encoding="utf-8"))
    assert meta["fingerprint"] == serve.compute_repo_fingerprint(repo)["fingerprint"]


def test_root_anchors_and_state_json_change_invalidate_cache(env):
    serve, repo, calls, _ = env
    serve.ensure_repo_snapshot(repo)
    assert len(calls) == 1

    root_anchors = repo / ".anchors"
    root_anchors.mkdir()
    (root_anchors / "handover.json").write_text(
        json.dumps({"id": "a1", "status": "open"}), encoding="utf-8"
    )
    assert serve.ensure_repo_snapshot(repo)["probe_call"] == 2
    assert len(calls) == 2

    state_dir = repo / ".eureka" / ".anchors" / "state"
    state_dir.mkdir()
    (state_dir / "cp.json").write_text(
        json.dumps({"id": "a2", "status": "closed"}), encoding="utf-8"
    )
    assert serve.ensure_repo_snapshot(repo)["probe_call"] == 3
    assert len(calls) == 3


def test_producer_failure_preserves_cache_and_fingerprint(env):
    serve, repo, calls, state = env
    serve.ensure_repo_snapshot(repo)
    assert len(calls) == 1
    cache_before = serve.repo_cache_path(repo).read_bytes()
    fp_before = serve.repo_fingerprint_path(repo).read_bytes()

    anchor = repo / ".eureka" / ".anchors" / "specs" / "x.md"
    anchor.write_text("# changed before failing producer\n", encoding="utf-8")
    state["rc"] = 2
    state["error_code"] = "STATUS_UNSUPPORTED"

    with pytest.raises(RuntimeError, match="repo snapshot producer refused: STATUS_UNSUPPORTED"):
        serve.ensure_repo_snapshot(repo)

    assert len(calls) == 2
    assert serve.repo_cache_path(repo).read_bytes() == cache_before
    assert serve.repo_fingerprint_path(repo).read_bytes() == fp_before

    state["rc"] = 0
    recovered = serve.ensure_repo_snapshot(repo)
    assert recovered["probe_call"] == 3
    assert len(calls) == 3
    meta = json.loads(serve.repo_fingerprint_path(repo).read_text(encoding="utf-8"))
    assert meta["fingerprint"] == serve.compute_repo_fingerprint(repo)["fingerprint"]


def test_anchor_drafts_and_cache_dirs_are_skipped(env):
    serve, repo, calls, _ = env
    serve.ensure_repo_snapshot(repo)
    assert len(calls) == 1

    drafts = repo / ".eureka" / ".anchors" / ".anchor-drafts"
    drafts.mkdir()
    (drafts / "draft.md").write_text("# draft\n", encoding="utf-8")
    cache_dir = repo / ".eureka" / ".anchors" / "__pycache__"
    cache_dir.mkdir()
    (cache_dir / "junk.md").write_text("# junk\n", encoding="utf-8")
    hidden = repo / ".eureka" / ".anchors" / ".cache"
    hidden.mkdir()
    (hidden / "junk.md").write_text("# junk\n", encoding="utf-8")

    again = serve.ensure_repo_snapshot(repo)
    assert again["probe_call"] == 1
    assert len(calls) == 1


def test_default_repo_root_path_unchanged(env):
    serve, _, calls, _ = env
    data = serve.ensure_repo_snapshot(serve.REPO_ROOT)
    assert data["schema"] == "hsg-real-snapshot/v3"
    assert calls == []
    assert serve.snapshot_payload_for(None)["schema"] == "hsg-real-snapshot/v3"


def test_refresh_job_writes_fingerprint_sidecar(tmp_path, monkeypatch):
    serve = _load_serve()
    monkeypatch.setattr(serve, "REPO_CACHE_DIR", tmp_path / "repos")
    repo = tmp_path / "repo"
    anchors = repo / ".eureka" / ".anchors" / "specs"
    anchors.mkdir(parents=True)
    (anchors / "x.md").write_text("# anchor x\n", encoding="utf-8")

    script = tmp_path / "producer_stub.py"
    script.write_text(
        "import json, pathlib, sys\n"
        "out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1])\n"
        "out.parent.mkdir(parents=True, exist_ok=True)\n"
        "payload = {\n"
        "  'schema': 'hsg-real-snapshot/v3',\n"
        "  'generated_at': '2026-12-15T00:00:00Z',\n"
        "  'counts': {'claims': 0},\n"
        "  'lens': {'global': 0, 'unclosed': 0, 'archive': 0, 'archive_band': 0,\n"
        "           'rings': {'closed': 0, 'open': 0, 'unknown': 0}},\n"
        "  'members': [],\n"
        "  'probe_call': 99,\n"
        "}\n"
        "out.write_text(json.dumps(payload), encoding='utf-8')\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(serve, "PRODUCER", script)

    calls: list[Path] = []

    def fake_producer(repo_root, out_path):
        calls.append(Path(repo_root))
        return 2, json.dumps({"error": {"code": "UNEXPECTED_REPRODUCE"}}), ""

    monkeypatch.setattr(serve, "_run_repo_producer", fake_producer)

    job = serve.start_job(repo)
    key = serve.repo_key_for(repo)
    deadline = time.monotonic() + 30
    final = None
    while time.monotonic() < deadline:
        current = serve.public_job(key=key)
        if current is not None and current.get("state") not in (None, "running"):
            final = current
            break
        time.sleep(0.05)
    assert job is not None
    assert final is not None and final.get("state") == "ok", final

    fp_path = serve.repo_fingerprint_path(repo)
    assert fp_path.is_file()
    meta = json.loads(fp_path.read_text(encoding="utf-8"))
    assert meta["fingerprint"] == serve.compute_repo_fingerprint(repo)["fingerprint"]

    data = serve.ensure_repo_snapshot(repo)
    assert data["probe_call"] == 99
    assert calls == []
