"""第二批③：会话工作区根一确定即后台预热 manifest（P2）。

红先证：``search_manifest.warm_manifest`` / ``execution._warm_search_manifest`` /
``execution._maybe_warm_workspace`` 在实现前不存在（AttributeError，整份 collect 红）；实现后转绿。
"""

from __future__ import annotations

import os
import sys
import threading
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools as bt  # noqa: E402
import execution as ex  # noqa: E402
import search_manifest as sm  # noqa: E402


def _exclude():
    return tuple(bt._search_exclude_names())


def _idx(tmp_path, monkeypatch):
    d = tmp_path / "idx"
    monkeypatch.setenv("EUREKA_INDEX_DIR", str(d))
    monkeypatch.delenv("EUREKA_SEARCH_MANIFEST", raising=False)
    monkeypatch.delenv("EUREKA_SEARCH_PREWARM", raising=False)
    sm._reset_failure_state()
    return d


def _mkws(tmp_path, n=5):
    root = tmp_path / "ws"
    root.mkdir()
    for i in range(n):
        (root / f"f{i}.txt").write_text("needle\n", encoding="utf-8")
    return root


def _wait_ready(root, deadline_s=5.0):
    deadline = time.monotonic() + deadline_s
    while time.monotonic() < deadline:
        if sm.query_paths_nonblocking(str(root), exclude=_exclude())["available"]:
            return True
        time.sleep(0.05)
    return False


# ------------------------------------------------------------- warm_manifest
def test_warm_manifest_nonblocking_schedules(tmp_path, monkeypatch):
    _idx(tmp_path, monkeypatch)
    root = _mkws(tmp_path)
    started = threading.Event()

    def _slow_build(*a, **k):
        started.set()
        time.sleep(2.0)
        return {"complete": False, "entries": None}

    monkeypatch.setattr(sm, "_build_manifest", _slow_build)
    t0 = time.perf_counter()
    ret = sm.warm_manifest(root, exclude=_exclude())
    dt = time.perf_counter() - t0
    assert ret is True
    assert dt < 1.0, dt  # 非阻塞：不等待（慢构建跑在后台线程）
    assert started.wait(3.0), "后台线程未启动构建"


def test_warm_manifest_becomes_ready(tmp_path, monkeypatch):
    idx = _idx(tmp_path, monkeypatch)
    root = _mkws(tmp_path)
    assert sm.warm_manifest(root, exclude=_exclude()) is True
    assert _wait_ready(root), "后台构建未在 5s 内就绪"
    db = os.path.join(sm.index_root_dir(str(root)), "manifest.db")
    assert os.path.isfile(db)


def test_warm_manifest_fresh_is_noop(tmp_path, monkeypatch):
    _idx(tmp_path, monkeypatch)
    root = _mkws(tmp_path)
    built = sm.query_paths(root, exclude=_exclude())
    assert built["available"] is True
    calls = {"n": 0}
    monkeypatch.setattr(sm, "_schedule_build",
                        lambda *a, **k: calls.__setitem__("n", calls["n"] + 1))
    assert sm.warm_manifest(root, exclude=_exclude()) is False
    assert calls["n"] == 0


def test_warm_manifest_env_off(tmp_path, monkeypatch):
    _idx(tmp_path, monkeypatch)
    root = _mkws(tmp_path)
    monkeypatch.setenv("EUREKA_SEARCH_PREWARM", "0")
    calls = {"n": 0}
    monkeypatch.setattr(sm, "_schedule_build",
                        lambda *a, **k: calls.__setitem__("n", calls["n"] + 1))
    assert sm.warm_manifest(root, exclude=_exclude()) is False
    assert calls["n"] == 0


def test_warm_manifest_manifest_disabled(tmp_path, monkeypatch):
    _idx(tmp_path, monkeypatch)
    root = _mkws(tmp_path)
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    assert sm.warm_manifest(root, exclude=_exclude()) is False


def test_warm_manifest_invalid_root(tmp_path, monkeypatch):
    _idx(tmp_path, monkeypatch)
    assert sm.warm_manifest(tmp_path / "nope", exclude=_exclude()) is False


# ------------------------------------------------------- execution wiring
def test_execution_warm_helper_uses_excludes(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(sm, "warm_manifest",
                        lambda root, exclude=None: seen.update(root=root, exclude=exclude) or True)
    ex._warm_search_manifest(str(tmp_path))
    assert seen["root"] == str(tmp_path)
    assert seen["exclude"] == tuple(bt._search_exclude_names())


def test_execution_warm_helper_silent_on_error(monkeypatch, tmp_path):
    def _boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(sm, "warm_manifest", _boom)
    ex._warm_search_manifest(str(tmp_path))  # 不抛
    ex._warm_search_manifest("")  # 空 root 直接返回


def test_maybe_warm_workspace_only_on_switch(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(ex, "_warm_search_manifest", lambda r: calls.append(r))
    ex._maybe_warm_workspace(SimpleNamespace(repo_root=""), "/a")
    assert calls == ["/a"]
    ex._maybe_warm_workspace(SimpleNamespace(repo_root="/a"), "/a")  # 同根 → 不重复
    assert calls == ["/a"]
    ex._maybe_warm_workspace(SimpleNamespace(repo_root="/a"), "/b")  # 切换 → 触发
    assert calls == ["/a", "/b"]


def _make_service():
    from config import ExecConfig
    from controller import AepController
    from fake_event_port import FakeEventPort
    from pool import Pool, PoolConfig

    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2),
                manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "10",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-prewarm",
        "EUREKA_AEP_CONTROL": "1",
    })
    return ex.ExecutionService(port=port, pool=pool, controller=controller, config=config)


def test_create_session_triggers_prewarm(monkeypatch, tmp_path):
    _idx(tmp_path, monkeypatch)
    calls: list[str] = []
    monkeypatch.setattr(ex, "_warm_search_manifest", lambda r: calls.append(r))
    service = _make_service()
    root = _mkws(tmp_path)
    status, _frame = service.create_session({
        "agent": "eureka",
        "model": {"provider": "p", "model_id": "m"},
        "location": {"directory": str(root)},
    })
    assert status in (200, 201)
    assert calls == [str(root)], calls


# ------------------------------------------------- first-query-after-warm
def test_first_glob_hits_manifest_after_warm(tmp_path, monkeypatch):
    _idx(tmp_path, monkeypatch)
    root = _mkws(tmp_path, n=8)
    monkeypatch.setattr(bt, "REPO_ROOT", str(root))
    assert sm.warm_manifest(root, exclude=_exclude()) is True
    assert _wait_ready(root)
    r = bt.dispatch_tool("glob", {"pattern": "**/*.txt", "path": "."},
                         context={"session": SimpleNamespace(agent="eureka")})
    c = r["content"]
    assert c["source"] == "manifest", c
    assert c["state"] == "FOUND", c
    assert c["coverage"]["scanned"] == 0, c["coverage"]


def test_first_glob_falls_back_to_walk_when_manifest_disabled(tmp_path, monkeypatch):
    _idx(tmp_path, monkeypatch)
    root = _mkws(tmp_path, n=4)
    monkeypatch.setattr(bt, "REPO_ROOT", str(root))
    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    r = bt.dispatch_tool("glob", {"pattern": "**/*.txt", "path": "."},
                         context={"session": SimpleNamespace(agent="eureka")})
    c = r["content"]
    assert c["source"] == "walk", c
    assert c["state"] == "FOUND", c
