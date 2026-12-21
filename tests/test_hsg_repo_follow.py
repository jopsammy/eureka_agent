# -*- coding: utf-8 -*-
"""HSG 星轨跟随当前工程仓（repo 维度隔离 + 多实例端口）测试。"""
from __future__ import annotations

import contextlib
import functools
import io
import json
import os
import pathlib
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE13_UI = ROOT / "modules" / "模块13_Homura-s-gun锚点契约" / "ui"
MODULE0 = ROOT / "modules" / "模块0_核适配层"
for path in (str(MODULE13_UI), str(MODULE0), str(ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import real_snapshot as rs  # noqa: E402
import serve  # noqa: E402
import guardian_config as gc  # noqa: E402


def _header_md(claim_id: str, status: str, *, claim_type: str = "closure") -> str:
    payload = {
        "schema": "anchor-header/v1",
        "scope": "test",
        "claims": [
            {
                "id": claim_id,
                "subject": {"kind": "document", "id": f"{claim_id}.md"},
                "claim_type": claim_type,
                "asserted_status": f"asserted-{status}",
                "status": status,
            }
        ],
    }
    return (
        f"# {claim_id}\n\n```anchor-header\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n```\n\nbody\n"
    )


def _make_repo(tmp_path: pathlib.Path, name: str = "repo") -> pathlib.Path:
    repo = tmp_path / name
    (repo / ".eureka" / ".anchors" / "specs").mkdir(parents=True, exist_ok=True)
    (repo / ".anchors").mkdir(parents=True, exist_ok=True)
    return repo


def test_repo_scan_eureka_md_root_anchors_json_and_draft_excluded(tmp_path):
    repo = _make_repo(tmp_path)
    (repo / ".eureka" / ".anchors" / "specs" / "a.md").write_text(
        _header_md("demo.a", "closed"), encoding="utf-8"
    )
    drafts = repo / ".eureka" / ".anchors" / ".anchor-drafts"
    drafts.mkdir()
    (drafts / "draft.md").write_text(_header_md("demo.draft", "declared"), encoding="utf-8")
    (repo / ".eureka" / ".anchors" / "state").mkdir()
    (repo / ".eureka" / ".anchors" / "state" / "s.json").write_text(
        json.dumps({"id": "state.one", "status": "当前不可判定"}), encoding="utf-8"
    )
    (repo / ".anchors" / "closed.json").write_text(
        json.dumps({"id": "anchor.closed", "status": "已闭合"}), encoding="utf-8"
    )
    (repo / ".anchors" / "open.json").write_text(
        json.dumps(
            {
                "id": "anchor.open",
                "status": "奇怪值",
                "handover_sections": {"handover_status": "未闭合"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (repo / ".anchors" / "unknown.json").write_text(
        json.dumps({"id": "anchor.unknown", "status": "奇怪值"}, ensure_ascii=False),
        encoding="utf-8",
    )
    (repo / ".anchors" / "archived.json").write_text(
        json.dumps({"id": "anchor.archived", "status": "archived"}), encoding="utf-8"
    )
    (repo / ".anchors" / "README.md").write_text("# no header\n", encoding="utf-8")
    (repo / ".anchors" / "fixed_manifest.json").write_text(
        json.dumps({"files": []}), encoding="utf-8"
    )

    snap = rs.build_repo_snapshot(repo)
    by_id = {m["id"]: m for m in snap["members"]}
    assert "demo.draft" not in by_id
    assert by_id["demo.a"]["status"] == "closed"
    assert by_id["demo.a"]["lens"] == "closed"
    assert by_id["demo.a"]["corpus"] == "eureka"
    assert by_id["state.one"]["status"] == "unverified"
    assert by_id["state.one"]["lens"] == "unknown"
    assert by_id["anchor.closed"]["status"] == "closed"
    assert by_id["anchor.closed"]["corpus"] == "anchors"
    assert by_id["anchor.open"]["status"] == "declared"
    assert by_id["anchor.open"]["lens"] == "open"
    assert by_id["anchor.unknown"]["status"] == "unverified"
    assert by_id["anchor.archived"]["status"] == "archived"
    assert by_id["anchor.archived"]["lens"] == "archived"
    assert snap["lens"]["global"] == 6
    assert snap["lens"]["rings"] == {"closed": 2, "open": 1, "unknown": 2}
    assert snap["lens"]["archive_band"] == 1
    assert snap["counts"]["by_corpus"] == {"eureka": 2, "anchors": 4}
    assert snap["document_root"] == "repo"


def test_empty_repo_is_valid_empty_snapshot(tmp_path):
    repo = _make_repo(tmp_path, "empty")
    snap = rs.build_repo_snapshot(repo)
    assert snap["counts"]["claims"] == 0
    assert snap["members"] == []
    assert snap["lens"] == {
        "global": 0,
        "unclosed": 0,
        "archive": 0,
        "rings": {"closed": 0, "open": 0, "unknown": 0},
        "archive_band": 0,
    }
    assert snap["root"].startswith("sha256:")
    assert snap["counts"]["by_corpus"] == {"eureka": 0, "anchors": 0}

    out = tmp_path / "empty.json"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = rs.main(["--repo-root", str(repo), "--out", str(out), "--quiet"])
    assert rc == 0
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["schema"] == "hsg-real-snapshot/v3"
    assert written["counts"]["claims"] == 0


def test_repo_isolation_and_default_path_preserved(tmp_path):
    repo_a = _make_repo(tmp_path, "repo-a")
    repo_b = _make_repo(tmp_path, "repo-b")
    (repo_a / ".eureka" / ".anchors" / "specs" / "a.md").write_text(
        _header_md("only.a", "closed"), encoding="utf-8"
    )
    (repo_b / ".anchors" / "b.json").write_text(
        json.dumps({"id": "only.b", "status": "未闭合"}, ensure_ascii=False),
        encoding="utf-8",
    )
    default_before = serve.SNAPSHOT.read_bytes() if serve.SNAPSHOT.exists() else None
    cache_a = serve.repo_cache_path(repo_a)
    cache_b = serve.repo_cache_path(repo_b)
    try:
        snap_a = serve.ensure_repo_snapshot(repo_a)
        snap_b = serve.ensure_repo_snapshot(repo_b)
        assert [m["id"] for m in snap_a["members"]] == ["only.a"]
        assert [m["id"] for m in snap_b["members"]] == ["only.b"]
        assert serve.build_summary(repo_a)["claims"] == 1
        assert serve.build_summary(repo_b)["claims"] == 1
        assert cache_a != cache_b
        assert cache_a != serve.SNAPSHOT and cache_b != serve.SNAPSHOT
        assert cache_a.exists() and cache_b.exists()
        if default_before is not None:
            assert serve.SNAPSHOT.read_bytes() == default_before
        # default/eureka_agent repo keeps the existing snapshot payload untouched
        default_payload = serve.snapshot_payload_for(serve.REPO_ROOT)
        assert default_payload is not None
        if default_before is not None:
            assert default_payload == json.loads(default_before.decode("utf-8"))
    finally:
        for path in (cache_a, cache_b):
            with contextlib.suppress(OSError):
                path.unlink()


def test_repo_file_safety_and_query_validation(tmp_path):
    repo = _make_repo(tmp_path, "files")
    target = repo / ".anchors" / "note.md"
    target.write_text("# hello\n", encoding="utf-8")
    resolved = serve.resolve_repo_file(repo, ".anchors/note.md")
    assert resolved.name == "note.md"
    for bad in ("", "../outside.md", "a/../../x.md", "/abs.md", "C:/x.md", "a\\b.md"):
        with pytest.raises(serve.RepoFileError):
            serve.resolve_repo_file(repo, bad)
    with pytest.raises(serve.RepoFileError) as missing:
        serve.resolve_repo_file(repo, ".anchors/missing.md")
    assert missing.value.status == 404
    assert serve.resolve_repo_root(None) == serve.REPO_ROOT
    assert serve.resolve_repo_root("") == serve.REPO_ROOT
    with pytest.raises(serve.RepoQueryError) as bad_repo:
        serve.resolve_repo_root(str(tmp_path / "no-such-repo"))
    assert bad_repo.value.status == 400


def test_hsg_port_resolution_matches_guardian_config():
    assert serve.resolve_hsg_port({}) == 8779
    assert serve.resolve_hsg_port({"EUREKA_SPECTRUM_OFFSET": "7"}) == 8786
    assert serve.resolve_hsg_port(
        {"EUREKA_HSG_PORT": "7000", "EUREKA_SPECTRUM_OFFSET": "7"}
    ) == 7000
    assert serve.resolve_hsg_port({"EUREKA_SPECTRUM_OFFSET": "bad"}) == 8779
    assert gc.hsg_port({}) == 8779
    assert gc.hsg_port({"EUREKA_SPECTRUM_OFFSET": "7"}) == 8786
    assert gc.hsg_port({"EUREKA_HSG_PORT": "7000"}) == 7000
    assert gc.hsg_port({"EUREKA_HSG_PORT": "7000", "EUREKA_SPECTRUM_OFFSET": "7"}) == 7000
    assert gc.hsg_port({"EUREKA_SPECTRUM_OFFSET": "7"}) == gc.full_mode_ports(7)["hsg"]


def test_refresh_jobs_and_http_contract_repo_scoped(tmp_path):
    repo = _make_repo(tmp_path, "http")
    (repo / ".eureka" / ".anchors" / "specs" / "a.md").write_text(
        _header_md("http.a", "declared"), encoding="utf-8"
    )
    cache = serve.repo_cache_path(repo)
    with contextlib.suppress(OSError):
        cache.unlink()
    handler = functools.partial(serve.Handler, directory=str(serve.REPO_ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    base = f"http://127.0.0.1:{port}"
    repo_q = urllib.parse.quote(str(repo), safe="")
    try:
        with opener.open(f"{base}/api/summary?repo={repo_q}", timeout=10) as resp:
            summary = json.loads(resp.read().decode("utf-8"))
        assert summary["claims"] == 1
        assert summary["open"] == 1
        with opener.open(f"{base}/api/snapshot?repo={repo_q}", timeout=10) as resp:
            snapshot = json.loads(resp.read().decode("utf-8"))
        assert snapshot["schema"] == "hsg-real-snapshot/v3"
        assert [m["id"] for m in snapshot["members"]] == ["http.a"]
        with opener.open(f"{base}/api/hsg/repo-root?repo={repo_q}", timeout=10) as resp:
            repo_root = json.loads(resp.read().decode("utf-8"))["repo_root"]
        assert pathlib.Path(repo_root).resolve() == repo.resolve()
        with opener.open(
            f"{base}/api/repo-file?repo={repo_q}&path=.eureka%2F.anchors%2Fspecs%2Fa.md",
            timeout=10,
        ) as resp:
            assert "# http.a" in resp.read().decode("utf-8")
        with pytest.raises(urllib.error.HTTPError) as bad:
            opener.open(f"{base}/api/repo-file?repo={repo_q}&path=..%2Fx.md", timeout=10)
        assert bad.value.code in (400, 403)
        with opener.open(f"{base}/api/refresh?repo={repo_q}", timeout=10) as resp:
            assert resp.status == 204

        job = serve.start_job(repo)
        assert job and job["state"] in ("running", "ok")
        key = serve.repo_key_for(repo)
        deadline = time.time() + 20
        final = None
        while time.time() < deadline:
            final = serve.public_job(key=key)
            if final and final.get("state") != "running":
                break
            time.sleep(0.1)
        assert final and final.get("state") == "ok"
        assert cache.exists()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        with contextlib.suppress(OSError):
            cache.unlink()


def test_default_three_corpus_behaviour_unchanged():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = rs.main(["--repo-root", str(ROOT), "--no-write", "--quiet"])
    assert rc == 0
    summary = json.loads(buf.getvalue().strip().splitlines()[-1])
    assert set(summary["by_corpus"]) == {"f701", "legacy", "h14"}
    assert summary["schema"] == "hsg-real-snapshot/v3"
