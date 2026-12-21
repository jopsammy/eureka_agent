# -*- coding: utf-8 -*-
"""累积超载修复 · 守卫侧回归（盲区=0 / 深探只取 busy 子集）。

先红后绿：
- RED（旧预算 500）：1500 作用域会话 → ingested=500、blindspot=1000；
- GREEN（预算提升到 4096）：ingested=scoped=1500、degraded=False（盲区=0）。
- 深探：kernel_guardian 深探与 F34 client.status 都只请求 `busy_only=1`（KB 级）。
"""

from __future__ import annotations

import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402
import kernel_guardian as kg  # noqa: E402
import f34_eureka_guard_standalone as f34e  # noqa: E402
import test_f34_hang_guard_logic as hg  # noqa: E402


def _inv_row(session_id: str, *, parent=None, state: str = "terminal") -> dict:
    return {
        "id": session_id,
        "parentID": parent,
        "projectID": "proj",
        "agent": "eureka",
        "state": state,
        "location": {"directory": "D:/eureka_agent"},
        "time": {"created": 0, "updated": 0},
        "title": session_id,
    }


def test_red_old_500_limit_blindspot():
    """RED：max_sessions=500 时 1500 作用域会话只能 ingest 500 → blindspot>0。"""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as td:
        guard, clock, client = hg.make_guard(Path(td), max_sessions=500)
        client.sessions_rows = [_inv_row("ses_%04d" % i) for i in range(1500)]
        client.status_map = {}
        guard.refresh_sources(clock.now_ms())
        inv = guard._inventory_status
        blindspot = inv["scopedCount"] - inv["ingestedCount"]
        print("RED blindspot=%d scoped=%d ingested=%d degraded=%s"
              % (blindspot, inv["scopedCount"], inv["ingestedCount"], inv["degraded"]))
        assert inv["degraded"] is True
        assert inv["ingestedCount"] == 500
        assert blindspot == 1000


def test_green_default_budget_covers_scale():
    """GREEN：默认预算 4096 覆盖 1500 作用域会话 → blindspot=0、不降级。"""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as td:
        guard, clock, client = hg.make_guard(Path(td))  # 默认 max_sessions
        client.sessions_rows = [_inv_row("ses_%04d" % i) for i in range(1500)]
        client.status_map = {}
        guard.refresh_sources(clock.now_ms())
        inv = guard._inventory_status
        blindspot = inv["scopedCount"] - inv["ingestedCount"]
        print("GREEN blindspot=%d scoped=%d ingested=%d limit=%d degraded=%s"
              % (blindspot, inv["scopedCount"], inv["ingestedCount"],
                 inv["limit"], inv["degraded"]))
        assert inv["degraded"] is False
        assert inv["ingestedCount"] == inv["scopedCount"] == 1500
        assert blindspot == 0
        assert inv["limit"] >= 4096


def test_forwarded_args_forwards_max_sessions():
    """env EUREKA_F34_MAX_SESSIONS 经 supervisor→make_args→forward 真正到达子守卫。"""
    args = f34e.make_args(max_sessions=1234)
    forwarded = f34e._forwarded_args(args)
    assert "--max-sessions" in forwarded
    idx = forwarded.index("--max-sessions")
    assert forwarded[idx + 1] == "1234"
    # 默认也应转发非 500 的新预算（4096）
    dflt = f34e._forwarded_args(f34e.make_args())
    assert dflt[dflt.index("--max-sessions") + 1] == "4096"


def test_kernel_status_probe_requests_busy_only(monkeypatch):
    """kernel_guardian 深探 URL 带 busy_only=1（深探响应回 KB 级）。"""
    captured = {}

    class _Resp:
        status = 200

        def read(self):
            return b"{}"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    class _Opener:
        def open(self, url, timeout=None):
            captured["url"] = url
            captured["timeout"] = timeout
            return _Resp()

    monkeypatch.setattr(kg, "_get_no_proxy_opener", lambda: _Opener())
    body, error = kg.default_kernel_status_probe(23336, 1.0)
    print("PROBE url=%s" % captured.get("url"))
    assert body == {} and error is None
    assert "/session/status" in captured["url"]
    assert "busy_only=1" in captured["url"]


def test_f34_client_status_requests_busy_only():
    """F34 KernelHTTPClient.status() 只取 busy 子集（缺席=idle 语义不变）。"""
    client = object.__new__(guard_mod.KernelHTTPClient)
    captured = {}

    def fake_request(method, path, *, payload=None, query=None, timeout=None,
                     return_status=False):
        captured.update(method=method, path=path, query=query)
        return {"ses_busy": {"type": "busy"}}

    client.request = fake_request  # type: ignore[assignment]
    out = guard_mod.KernelHTTPClient.status(client)
    print("F34 status query=%s" % captured.get("query"))
    assert captured["path"] == "/session/status"
    assert captured["query"] == {"busy_only": "1"}
    assert out == {"ses_busy": {"type": "busy"}}
