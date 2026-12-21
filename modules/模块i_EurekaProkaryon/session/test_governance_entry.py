"""治理入口工具（``governance_submit``）与 task 治理 allowlist 的永久回归资产。

对应变更档：`.trae/documents/20261117_模块i_EurekaProkaryon_治理入口工具.md`。
红先证（改前）：``governance_submit`` 未登记 → ``tool_not_allowed``；``task`` 拒绝
``GN-004``（证据 `test_reports/f46_governance_entry/evidence/red_pre_fix/**`）。

纪律：
- 桥一律用**本机临时 mock HTTP server**，不连真实桥、不触发人类裁决。
- 发起会话 ``session_id`` 必须由执行上下文强制注入（模型参数不可伪造/省略）。
- 时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
import tool_intent  # noqa: E402

_SID = "ses_governance_entry_001"


class _MockBridge:
    """最小 mock 治理桥：记录最后一次请求体，返回固定 JSON。"""

    def __init__(self, response: dict, status: int = 200) -> None:
        self.response = response
        self.status = int(status)
        self.requests: list[dict] = []
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self) -> "_MockBridge":
        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, *_a, **_k):  # 静默
                return

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(length) if length else b""
                try:
                    parsed = json.loads(raw.decode("utf-8")) if raw else {}
                except Exception:
                    parsed = {"_raw": raw.decode("utf-8", "replace")}
                outer.requests.append({"path": self.path, "body": parsed})
                body = json.dumps(outer.response, ensure_ascii=False).encode("utf-8")
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_exc) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)

    @property
    def base_url(self) -> str:
        assert self._server is not None
        host, port = self._server.server_address[:2]
        return f"http://{host}:{int(port)}"

    @property
    def last_body(self) -> dict:
        assert self.requests, "mock bridge 未收到请求"
        return self.requests[-1]["body"]


def _ctx(session_id: str = _SID):
    return {"session": type("S", (), {"session_id": session_id, "agent": "eureka"})()}


def _args(**over):
    base = {
        "submission_type": "GN-004",
        "submission_id": "sub-gov-001",
        "initiator": "eureka",
        "target": "sandbox/probe.txt",
        "what": "observe",
        "why": "unit probe",
        "excluded_alternatives": ["direct-write"],
    }
    base.update(over)
    return base


_OK_BODY = {"data": {"ok": True, "status": "awaiting_human", "submission_id": "sub-gov-001"}}


# ---------------------------------------------------------------- 注册与意图
def test_governance_submit_registered_and_intent_auto():
    names = [spec["function"]["name"] for spec in builtin_tools.TOOL_SPECS]
    assert "governance_submit" in names
    assert "governance_submit" in builtin_tools.ALLOWED_TOOL_NAMES
    # 工具意图从 TOOL_SPECS 提取，无需硬编码
    assert tool_intent.has_tool_intent("call governance_submit") is True
    assert tool_intent.has_tool_intent("请使用 governance_submit 工具上交") is True


def test_governance_submit_spec_wire_fields():
    spec = next(s for s in builtin_tools.TOOL_SPECS
                if s["function"]["name"] == "governance_submit")
    params = spec["function"]["parameters"]
    props = params["properties"]
    for field in ("submission_type", "submission_id", "initiator", "target", "what",
                  "why", "excluded_alternatives", "evidence_refs", "contract", "anchor",
                  "advisory", "exemption", "skip_human_review", "wait"):
        assert field in props, field
    assert props["submission_type"]["enum"] == [
        "contract", "anchor", "GN-004", "advisory", "exemption"]
    exemption = props["exemption"]
    assert exemption["required"] == ["wall", "timeout_s"]
    assert exemption["additionalProperties"] is False
    assert exemption["properties"]["wall"]["enum"] == ["bash", "shell", "hang"]
    assert set(params["required"]) == {
        "submission_type", "submission_id", "initiator", "target", "what", "why",
        "excluded_alternatives",
    }


# ------------------------------------------------------------------- GREEN 通路
def test_green_forwards_session_and_args(monkeypatch):
    with _MockBridge(_OK_BODY) as bridge:
        monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", bridge.base_url)
        result = builtin_tools.dispatch_tool(
            "governance_submit", json.dumps(_args()), context=_ctx())

    assert result["ok"] is True, result
    assert result["content"]["status"] == "awaiting_human"
    assert result["content"]["submission_id"] == "sub-gov-001"

    sent = bridge.last_body
    assert sent["session_id"] == _SID, "session_id 必须来自执行上下文"
    assert sent["what"] == "observe"
    assert sent["excluded_alternatives"] == ["direct-write"]
    assert sent["wait"] is False, "wait 默认必须为 false（不阻塞治理终态）"


def test_session_id_forced_override_forged(monkeypatch):
    """模型参数里伪造 session_id 必须被上下文覆盖。"""
    with _MockBridge(_OK_BODY) as bridge:
        monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", bridge.base_url)
        result = builtin_tools.dispatch_tool(
            "governance_submit",
            json.dumps(_args(session_id="ses_forged_by_model")),
            context=_ctx(),
        )
    assert result["ok"] is True, result
    assert bridge.last_body["session_id"] == _SID


def test_wait_true_preserved(monkeypatch):
    with _MockBridge(_OK_BODY) as bridge:
        monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", bridge.base_url)
        builtin_tools.dispatch_tool(
            "governance_submit", json.dumps(_args(wait=True)), context=_ctx())
    assert bridge.last_body["wait"] is True


# ------------------------------------------------------- exemption（WP-D 工具侧）
def test_exemption_payload_forwarded(monkeypatch):
    with _MockBridge(_OK_BODY) as bridge:
        monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", bridge.base_url)
        exemption = {"wall": "bash", "command": "echo hi", "timeout_s": 900.5,
                     "ttl_ms": 60000, "note": "live demo"}
        result = builtin_tools.dispatch_tool(
            "governance_submit",
            json.dumps(_args(submission_type="exemption", target="bash",
                             exemption=exemption)),
            context=_ctx(),
        )
    assert result["ok"] is True, result
    sent = bridge.last_body
    assert sent["submission_type"] == "exemption"
    assert sent["exemption"] == exemption, "exemption payload 必须原样透传"
    assert sent["session_id"] == _SID


def test_exemption_skip_human_review_hard_rejected(monkeypatch):
    with _MockBridge(_OK_BODY) as bridge:
        monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", bridge.base_url)
        result = builtin_tools.dispatch_tool(
            "governance_submit",
            json.dumps(_args(submission_type="exemption", target="bash",
                             exemption={"wall": "bash", "timeout_s": 900},
                             skip_human_review=True)),
            context=_ctx(),
        )
        assert bridge.requests == [], "硬拒必须在请求桥之前发生"
    assert result["ok"] is False
    assert result["error_code"] == "tool_bad_arguments", result
    assert "skip_human_review" in result["content"]["detail"]


# ------------------------------------------------------------------ 失败 typed error
def test_missing_session_id_is_typed_error():
    result = builtin_tools.dispatch_tool(
        "governance_submit", json.dumps(_args()), context={"session": object()})
    assert result["ok"] is False
    assert result["error_code"] == "tool_context_missing"


@pytest.mark.parametrize("bad_ctx", [None, {}, {"session": None}])
def test_missing_context_is_typed_error(bad_ctx):
    result = builtin_tools.dispatch_tool(
        "governance_submit", json.dumps(_args()), context=bad_ctx)
    assert result["ok"] is False
    assert result["error_code"] == "tool_context_missing"


def test_bad_arguments_are_typed_errors():
    assert builtin_tools.dispatch_tool(
        "governance_submit", json.dumps(_args(submission_type="nope")),
        context=_ctx())["error_code"] == "tool_bad_arguments"
    assert builtin_tools.dispatch_tool(
        "governance_submit", json.dumps(_args(what="")),
        context=_ctx())["error_code"] == "tool_bad_arguments"
    assert builtin_tools.dispatch_tool(
        "governance_submit", json.dumps(_args(excluded_alternatives="x")),
        context=_ctx())["error_code"] == "tool_bad_arguments"


def test_bridge_unreachable_is_typed_error(monkeypatch):
    # 端口 9（discard）本机通常无监听 → 连接拒绝
    monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", "http://127.0.0.1:9")
    result = builtin_tools.dispatch_tool(
        "governance_submit", json.dumps(_args()), context=_ctx())
    assert result["ok"] is False
    assert result["error_code"] == "governance_bridge_unreachable"


def test_bridge_data_ok_false_is_typed_error(monkeypatch):
    with _MockBridge({"data": {"ok": False, "status": "rejected",
                               "message": "deadbeef"}}) as bridge:
        monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", bridge.base_url)
        result = builtin_tools.dispatch_tool(
            "governance_submit", json.dumps(_args()), context=_ctx())
    assert result["ok"] is False
    assert result["error_code"] == "governance_submit_failed"


def test_bridge_non_json_is_typed_error(monkeypatch):
    class _Raw(BaseHTTPRequestHandler):
        def log_message(self, *_a, **_k):
            return

        def do_POST(self):  # noqa: N802
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length:
                self.rfile.read(length)
            payload = b"not-json"
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Raw)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", f"http://{host}:{int(port)}")
        result = builtin_tools.dispatch_tool(
            "governance_submit", json.dumps(_args()), context=_ctx())
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert result["ok"] is False
    assert result["error_code"] == "governance_bad_response"


# ------------------------------------------- 无回归：未授权 agent 仍不得写 public/
def test_unprivileged_agents_still_cannot_write_public(tmp_path, monkeypatch):
    (tmp_path / "public").mkdir()
    (tmp_path / "src").mkdir()
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    for agent in ("GN-004", "eureka", "general"):
        res = builtin_tools.dispatch_tool(
            "write", {"path": "public/x.json", "content": "{}"},
            context={"session": type("S", (), {"agent": agent})()})
        assert res["ok"] is False and res["error_code"] in (
            "tool_not_allowed", "path_not_allowed"), (agent, res)
