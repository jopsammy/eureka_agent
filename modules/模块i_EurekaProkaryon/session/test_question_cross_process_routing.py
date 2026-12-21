"""RED/GREEN：question reply/reject 跨进程回传路由（2026-12-08）。

根因：`question_runtime._PENDING` 是进程内 module-level dict，`ask()` 在运行 turn 的
shard 子进程登记；router 主进程直接调用会读到空 registry（恒 question_not_found）。
修复要求：router 必须把 session-scoped 的 question reply/reject 转发到**属主 shard**，
由 shard 进程内执行。

本文件用「结构性转发」作为判据（无需真起两进程）：
- 假 shard HTTP server 记录 router 转发来的请求；
- 假 pool 把 session 归属映射到该 shard 端口；
- 断言 router 的 session-scoped 端点返回 200 且请求确实到达 shard，并且 router 本进程
  **没有**调用 question_runtime.reply（不得读自有空 registry）。

修前（无 session-scoped 路由 / 未接线）→ 404 且 shard 未收到 = RED。
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from urllib.request import Request, urlopen

import pytest

from http_api import ExecutionApp, make_server
from router import RouterService, SessionMeta

SID = "ses_crossproc0000000000000001"
RID = "que_crossproc0000000000000001"


class _FakePool:
    """最小池：只服务 route_question_action 需要的归属/端口/故障接口。"""

    def __init__(self, ports: dict[str, int]) -> None:
        self._ports = dict(ports)
        self._dead: set[str] = set()

    def refresh(self) -> None:
        return

    def dead_shards(self) -> set[str]:
        return set(self._dead)

    def alive_shards(self) -> list[str]:
        return [sid for sid in self._ports if sid not in self._dead]

    def shard_port(self, shard_id: str) -> int:
        return int(self._ports.get(shard_id, 0))

    def shard_serviceable(self, shard_id: str, timeout_s: float = 1.0) -> bool:
        return shard_id not in self._dead

    def mark_dead(self, shard_id: str) -> None:
        self._dead.add(shard_id)

    def bind_session(self, *args, **kwargs) -> None:  # noqa: D401 - 账本同步 no-op
        return

    def mark_state(self, *args, **kwargs) -> None:
        return


class _ShardStub:
    """记录 router 转发请求的假 shard。"""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict | None]] = []
        stub = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args) -> None:  # noqa: D401
                return

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                try:
                    body = json.loads(raw.decode("utf-8")) if raw else None
                except ValueError:
                    body = {"__raw__": raw.decode("utf-8", "replace")}
                stub.calls.append(("POST", self.path, body))
                payload = json.dumps({"ok": True}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                self.wfile.flush()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def port(self) -> int:
        return int(self.server.server_address[1])

    def start(self) -> "_ShardStub":
        self.thread.start()
        return self

    def stop(self) -> None:
        try:
            self.server.shutdown()
        finally:
            self.server.server_close()
            self.thread.join(timeout=5.0)


def _post_json(url: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, method="POST",
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=8.0) as resp:
            raw = resp.read()
            return int(resp.status), (json.loads(raw) if raw else {})
    except Exception as exc:  # noqa: BLE001 - HTTPError 需读 body
        status = getattr(exc, "code", None)
        if isinstance(status, int):
            raw = exc.read()
            return status, (json.loads(raw) if raw else {})  # type: ignore[union-attr]
        raise


@pytest.fixture
def rig():
    shard = _ShardStub().start()
    cfg = SimpleNamespace(drain_deadline_ms=30000)
    router = RouterService(pool=_FakePool({"shard-1": shard.port}), port=None, config=cfg)
    with router._lock:
        router._meta[SID] = SessionMeta(
            session_id=SID, agent="eureka", model={}, created_at_ms=0, shard_id="shard-1")
    app = ExecutionApp(service=router, config=cfg)
    server = make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{int(server.server_address[1])}"
    try:
        yield SimpleNamespace(base=base, router=router, shard=shard)
    finally:
        try:
            server.shutdown()
        finally:
            server.server_close()
            thread.join(timeout=5.0)
            router._http_pool.close() if hasattr(router._http_pool, "close") else None
            shard.stop()


def test_router_forwards_session_scoped_question_reply_to_owner_shard(rig, monkeypatch) -> None:
    """RED：修前 session-scoped 路由不存在 → 404、shard 未收到。GREEN：200 + 转发。"""
    import question_runtime

    local_calls: list[tuple] = []

    def _spy_reply(*args, **kwargs):
        local_calls.append(("reply", args, kwargs))
        raise AssertionError("router 不得在本地 registry 处理 question reply")

    monkeypatch.setattr(question_runtime, "reply", _spy_reply)

    status, body = _post_json(
        f"{rig.base}/session/{SID}/question/{RID}/reply", {"answers": [["是"]]})

    assert status == 200, body
    assert body.get("ok") is True, body
    assert local_calls == [], local_calls
    paths = [call[1] for call in rig.shard.calls]
    assert f"/session/{SID}/question/{RID}/reply" in paths, rig.shard.calls
    forwarded = [call for call in rig.shard.calls
                 if call[1] == f"/session/{SID}/question/{RID}/reply"][0]
    assert forwarded[2] == {"answers": [["是"]]}, forwarded


def test_router_forwards_session_scoped_question_reject_to_owner_shard(rig, monkeypatch) -> None:
    import question_runtime

    local_calls: list[tuple] = []

    def _spy_reject(*args, **kwargs):
        local_calls.append(("reject", args, kwargs))
        raise AssertionError("router 不得在本地 registry 处理 question reject")

    monkeypatch.setattr(question_runtime, "reject", _spy_reject)

    status, body = _post_json(f"{rig.base}/session/{SID}/question/{RID}/reject", {})

    assert status == 200, body
    assert body.get("ok") is True, body
    assert local_calls == [], local_calls
    assert f"/session/{SID}/question/{RID}/reject" in [c[1] for c in rig.shard.calls], rig.shard.calls


def test_router_unknown_session_question_reply_is_404(rig) -> None:
    """失败面：session 不存在 → 闭集 404，不得静默成功。"""
    status, body = _post_json(
        f"{rig.base}/session/ses_doesnotexist000000000/question/{RID}/reply",
        {"answers": [["是"]]})
    assert status == 404, body
    assert body.get("code") == "EUREKA_SESSION_NOT_FOUND", body
