"""W1d（DeepSeek 文件输入）：``attach_file`` 工具 + 当前 turn 附件生命周期测试。

覆盖：
1. 成功上传：multipart 中 ``purpose`` 在 ``file`` 之前、显式 Content-Length、返回 file_id；
2. 权限：G-TOOL-1 / D4 读面放开——Geass 可附带 ``modules/**`` 文件；
3. 大小：伪造超大文件 → ``attach_file_too_large``；
4. purpose 冲突：``a.pdf`` + ``user_data`` → ``attach_file_purpose_mismatch``；
5. 桥 503 → ``attach_file_bridge_unavailable``；超时 → ``attach_file_timeout``；
6. 当前 turn 生效：工具登记后，下一次模型请求的最后一条 user 含 ``{"type":"file"}``；
7. 隔离：另一 session 不受影响；turn 终态后 pending 清空。

红先证：实现落地前本文件跑过（``attach_file`` 不在 ``ALLOWED_TOOL_NAMES``，
返回 ``tool_not_allowed``），见 ``test_reports/search_capability/w1d/RED.log``。
"""

from __future__ import annotations

import email
import email.parser
import email.utils
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
from builtin_tools import TOOL_SPECS, dispatch_tool  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, MessageNode, SessionState  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_message_id, new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

REPO_ROOT = builtin_tools.REPO_ROOT


# ------------------------------------------------------------- fake bridge
class _FakeBridge:
    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.status = 200
        self.response: dict | None = None
        self.delay = 0.0
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length)
                bridge.requests.append({
                    "path": self.path,
                    "content_type": self.headers.get("Content-Type") or "",
                    "content_length": self.headers.get("Content-Length"),
                    "body": body,
                })
                if bridge.delay:
                    time.sleep(bridge.delay)
                payload = bridge.response
                if payload is None:
                    payload = {"id": "file-api-test123", "filename": "a.txt",
                               "bytes": len(body), "purpose": "user_data"}
                data = json.dumps(payload).encode("utf-8")
                self.send_response(bridge.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *_args):  # 静音
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = int(self.server.server_address[1])
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


@pytest.fixture
def bridge(monkeypatch):
    fake = _FakeBridge()
    monkeypatch.setenv("EUREKA_BRIDGE_BASE_URL", f"http://127.0.0.1:{fake.port}")
    try:
        yield fake
    finally:
        fake.close()


@pytest.fixture
def repo_files():
    """仓库内临时目录（``_resolve_in_root`` 要求路径在仓库根内）。"""
    root = tempfile.mkdtemp(dir=_HERE, prefix="_attach_tmp_")
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _rel(path: str) -> str:
    return os.path.relpath(path, REPO_ROOT).replace(os.sep, "/")


def _fake_session(agent: str = "eureka") -> SimpleNamespace:
    return SimpleNamespace(agent=agent, pending_attachments=[],
                           lock=threading.RLock(), halt=threading.Event())


def _make_file(directory: str, name: str, content: bytes = b"hello") -> str:
    path = os.path.join(directory, name)
    with open(path, "wb") as handle:
        handle.write(content)
    return path


def _make_service() -> tuple[ExecutionService, FakeEventPort]:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(event_port, executor_id="exec-attach", pool=pool)
    config = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-attach"})
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config)
    return service, event_port


def _new_sess(service: ExecutionService) -> tuple[SessionState, str]:
    status, frame = service.create_session({
        "agent": "eureka", "model": {"provider": "p", "model_id": "m"},
    })
    assert status == 201, frame
    sess = service._get(frame["session_id"])
    return sess, frame["session_id"]


def _append_user(sess: SessionState, text: str = "read this") -> str:
    mid = new_message_id()
    node = MessageNode(message_id=mid, role="user", seq=0, created_at_ms=0,
                       parts=[{"part_id": "p1", "type": "text", "data": {"text": text}}])
    with sess.lock:
        sess.messages.append(node)
        sess.active_message_id = mid
    return mid


# --------------------------------------------------------------- 1. 成功
def test_attach_file_success_multipart_order_and_content_length(bridge, repo_files):
    path = _make_file(repo_files, "note.txt", b"attachment body")
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is True, result
    assert result["content"]["file_id"] == "file-api-test123"
    assert result["content"]["attached"] is True
    assert len(bridge.requests) == 1
    req = bridge.requests[0]
    assert req["path"] == "/api/files"
    body = req["body"]
    assert req["content_length"] == str(len(body))
    assert body.find(b'name="purpose"') != -1
    assert body.find(b'name="file"') != -1
    assert body.find(b'name="purpose"') < body.find(b'name="file"')
    assert body.find(b"user_data") < body.find(b'name="file"')
    assert session.pending_attachments[0]["file_id"] == "file-api-test123"


# --------------------------------------------------------------- 2. 权限
def test_geass_can_attach_outside_public(bridge, repo_files):
    """G-TOOL-1 / D4：读面放开——Geass 可读/附带全仓文件（不再仅 public/）。"""
    path = _make_file(repo_files, "x.py", b"print(1)")
    session = _fake_session("Geass")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is True
    assert result["content"]["file_id"] == "file-api-test123"
    assert len(bridge.requests) == 1


# --------------------------------------------------------------- 3. 大小
def test_attach_file_too_large(bridge, repo_files, monkeypatch):
    path = _make_file(repo_files, "big.pdf", b"%PDF-1.4")
    monkeypatch.setattr(builtin_tools, "_attach_file_size",
                        lambda _p: 200 * 1024 * 1024)
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file",
                           {"path": _rel(path), "purpose": "text_recognition"},
                           context={"session": session})
    assert result["ok"] is False
    assert result["error_code"] == "attach_file_too_large"
    assert not bridge.requests


# --------------------------------------------------------------- 4. purpose
def test_pdf_with_user_data_purpose_mismatch(bridge, repo_files):
    path = _make_file(repo_files, "a.pdf", b"%PDF-1.4")
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is False
    assert result["error_code"] == "attach_file_purpose_mismatch"
    assert not bridge.requests


# ----------------------------------------------------------- 5. 桥 503 / 超时
def test_bridge_503_maps_unavailable(bridge, repo_files):
    bridge.status = 503
    bridge.response = {"error": {
        "code": "files_provider_unavailable",
        "message": "未配置 DeepSeek 文件服务密钥；也可改用 read 读取文本",
    }}
    path = _make_file(repo_files, "note.txt", b"x")
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is False
    assert result["error_code"] == "attach_file_bridge_unavailable"
    detail = result["content"]["detail"]
    assert "503" in detail
    assert "files_provider_unavailable" in detail
    assert "未配置 DeepSeek 文件服务密钥" in detail
    assert "read" in detail


def test_bridge_503_without_detail_keeps_fallback(bridge, repo_files):
    bridge.status = 503
    bridge.response = {"detail": "no error envelope"}
    path = _make_file(repo_files, "note.txt", b"x")
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is False
    assert result["error_code"] == "attach_file_bridge_unavailable"
    assert result["content"]["detail"] == "桥返回 503（files_provider_unavailable）"


def test_bridge_timeout_maps_timeout(bridge, repo_files, monkeypatch):
    bridge.delay = 0.6
    monkeypatch.setenv("EUREKA_FILES_UPLOAD_TIMEOUT_S", "0.15")
    path = _make_file(repo_files, "note.txt", b"x")
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is False
    assert result["error_code"] == "attach_file_timeout"


# --------------------------------------------------- 6. 当前 turn 模型请求生效
def test_attachment_reaches_next_model_request_last_user_message(bridge, repo_files):
    service, _ = _make_service()
    sess, _sid = _new_sess(service)
    mid = _append_user(sess, "summarize the file")
    messages = service._model_messages(sess)
    assert messages[-1] == {"role": "user", "content": "summarize the file"}

    path = _make_file(repo_files, "doc.txt", b"body")
    result = dispatch_tool("attach_file",
                           {"path": _rel(path), "purpose": "user_data"},
                           context={"service": service, "session": sess})
    assert result["ok"] is True, result

    # 模拟工具轮次后、下一次模型请求前同步。
    service._merge_pending_attachments(sess, messages)
    last_user = [m for m in messages if m["role"] == "user"][-1]
    assert last_user["content"] == [
        {"type": "file", "file_id": "file-api-test123"},
        {"type": "text", "text": "summarize the file"},
    ]
    # 直接重建（turn 起点路径）也带附件。
    rebuilt = service._model_messages(sess)
    assert rebuilt[-1]["content"][0] == {"type": "file", "file_id": "file-api-test123"}


# ------------------------------------------------------- 7. 隔离 + 终态清理
def test_attachment_isolated_per_session_and_cleared_on_terminal(bridge, repo_files):
    service, _ = _make_service()
    sess_a, _ = _new_sess(service)
    sess_b, _ = _new_sess(service)
    _append_user(sess_a, "A")
    _append_user(sess_b, "B")

    path = _make_file(repo_files, "doc.txt", b"body")
    result = dispatch_tool("attach_file",
                           {"path": _rel(path), "purpose": "user_data"},
                           context={"service": service, "session": sess_a})
    assert result["ok"] is True, result

    user_a = [m for m in service._model_messages(sess_a) if m["role"] == "user"][-1]
    user_b = [m for m in service._model_messages(sess_b) if m["role"] == "user"][-1]
    assert isinstance(user_a["content"], list)
    assert user_a["content"][0]["type"] == "file"
    assert user_b["content"] == "B"  # 另一 session 不受影响

    with sess_a.lock:
        service._terminate_locked(sess_a, "completed")
    assert sess_a.pending_attachments == []
    after = [m for m in service._model_messages(sess_a) if m["role"] == "user"][-1]
    assert after["content"] == "A"  # 终态后 pending 已清，不再注入


# ------------------------------------------------------------ 工具登记形状
def test_tool_spec_registered():
    names = [spec["function"]["name"] for spec in TOOL_SPECS]
    assert "attach_file" in names
    assert "attach_file" in builtin_tools.ALLOWED_TOOL_NAMES


# ------------------------------------------------ 8. 桥址多级解析（S5 缺陷修复）
_BRIDGE_ENV_KEYS = ("EUREKA_BRIDGE_BASE_URL", "EUREKA_BRIDGE_PORT",
                    "EUREKA_RUNTIME_PORTS_FILE", "EUREKA_TRUTH_DB")


@pytest.fixture
def clean_bridge_env(monkeypatch):
    for key in _BRIDGE_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    return monkeypatch


def test_resolve_bridge_base_url_wins(clean_bridge_env):
    clean_bridge_env.setenv("EUREKA_BRIDGE_BASE_URL", "http://127.0.0.1:1234/")
    clean_bridge_env.setenv("EUREKA_BRIDGE_PORT", "9999")
    assert builtin_tools._resolve_governance_bridge_base() == "http://127.0.0.1:1234"


def test_resolve_bridge_port(clean_bridge_env):
    clean_bridge_env.setenv("EUREKA_BRIDGE_PORT", "8888")
    assert builtin_tools._resolve_governance_bridge_base() == "http://127.0.0.1:8888"


def test_resolve_bridge_runtime_ports_file(clean_bridge_env, tmp_path):
    rp = tmp_path / "runtime_ports_dev-9.json"
    rp.write_text(json.dumps({"ports": {"bridge": 8779}}), encoding="utf-8")
    clean_bridge_env.setenv("EUREKA_RUNTIME_PORTS_FILE", str(rp))
    assert builtin_tools._resolve_governance_bridge_base() == "http://127.0.0.1:8779"


def test_resolve_bridge_from_truth_db_instance_file(clean_bridge_env, tmp_path):
    inst = tmp_path / "instances" / "dev-777"
    inst.mkdir(parents=True)
    (inst / "runtime_ports_dev-777.json").write_text(
        json.dumps({"ports": {"bridge": 8777}}), encoding="utf-8")
    truth = inst / "kernel-data" / "truth_eureka.db"
    truth.parent.mkdir()
    clean_bridge_env.setenv("EUREKA_TRUTH_DB", str(truth))
    assert builtin_tools._resolve_governance_bridge_base() == "http://127.0.0.1:8777"


def test_resolve_bridge_from_truth_db_derives_offset(clean_bridge_env, tmp_path):
    truth = tmp_path / "instances" / "dev-777" / "kernel-data" / "truth_eureka.db"
    truth.parent.mkdir(parents=True)
    clean_bridge_env.setenv("EUREKA_TRUTH_DB", str(truth))
    assert builtin_tools._resolve_governance_bridge_base() == "http://127.0.0.1:9547"


def test_resolve_bridge_defaults_to_8770(clean_bridge_env):
    assert builtin_tools._resolve_governance_bridge_base() == "http://127.0.0.1:8770"


def test_attach_file_404_reports_bridge_missing_files_api(bridge, repo_files):
    bridge.status = 404
    bridge.response = {"error": "not found"}
    path = _make_file(repo_files, "note.txt", b"x")
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is False
    assert result["error_code"] == "attach_file_bridge_unavailable"
    detail = result["content"]["detail"]
    assert f"http://127.0.0.1:{bridge.port}" in detail
    assert "404" in detail


# ============================================================= R3 复核修复用例
# ---- 1. reclaim 路径清 pending_attachments（W1d 泄漏） ----
def test_reclaim_locked_clears_pending_attachments():
    service, _ = _make_service()
    sess, _sid = _new_sess(service)
    with sess.lock:
        sess.state = "busy"
        sess.pending.append({"message_id": new_message_id(), "text": "stale"})
        sess.pending_attachments.append({
            "file_id": "file-api-stale", "filename": "old.txt",
            "purpose": "user_data", "bytes": 1, "mime_type": None})
        result = service._reclaim_locked(sess, None, service.port.now_ms())
    assert result["reclaimed"] is True, result
    assert sess.pending == []
    assert sess.pending_attachments == []


# ---- 2. multipart：非 ASCII 文件名 RFC5987 ----
def test_multipart_non_ascii_filename_rfc5987():
    body, _ct = builtin_tools._build_multipart_body("user_data", "报告 v1.pdf", b"data")
    disp = [ln for ln in body.split(b"\r\n")
            if b"Content-Disposition" in ln and b'"file"' in ln][0]
    disp.decode("ascii")  # ASCII header 行本身不得含原始非 ASCII
    assert b"filename*=UTF-8''" in disp
    encoded = urllib.parse.quote("报告 v1.pdf", safe="").encode("ascii")
    assert encoded in disp
    assert b'filename="__ v1.pdf"' in disp  # 非 ASCII 逐字符回退为 _
    assert b'"' not in disp.split(b"filename*=UTF-8''")[1]  # 无引号注入


def test_multipart_non_ascii_filename_roundtrips_via_email_parser():
    body, ct = builtin_tools._build_multipart_body("user_data", "报告.pdf", b"hello")
    raw = f"Content-Type: {ct}\r\nMIME-Version: 1.0\r\n\r\n".encode("ascii") + body
    msg = email.message_from_bytes(raw)
    parts = msg.get_payload()
    file_parts = [p for p in parts
                  if p.get_param("name", header="content-disposition") == "file"]
    assert file_parts
    params = file_parts[0].get_params(header="content-disposition")
    rfc2231 = [v for k, v in params if k == "filename" and isinstance(v, tuple)]
    assert rfc2231, params
    charset, _lang, value = rfc2231[0]
    assert charset.lower() == "utf-8"
    assert email.utils.collapse_rfc2231_value(rfc2231[0]) == "报告.pdf"


def test_multipart_filename_strips_quotes_and_crlf():
    body, _ct = builtin_tools._build_multipart_body(
        "user_data", 'a"b\r\nc.txt', b"x")
    assert b"\r\n" in body  # 结构换行仍在
    disp = [ln for ln in body.split(b"\r\n")
            if b'name="file"' in ln][0]
    assert disp == b'Content-Disposition: form-data; name="file"; filename="a_b__c.txt"'


def test_multipart_boundary_collision_retries_then_succeeds(monkeypatch):
    colliding = ("----eureka" + "00" * 16).encode("ascii")
    data = b"prefix" + colliding + b"suffix"
    seq = iter([b"\x00" * 16, b"\x11" * 16])
    monkeypatch.setattr(builtin_tools.os, "urandom", lambda _n: next(seq))
    body, content_type = builtin_tools._build_multipart_body("user_data", "a.txt", data)
    boundary = content_type.split("boundary=")[1]
    assert boundary != "----eureka" + "00" * 16
    assert data in body


def test_multipart_boundary_collision_exhausted_is_typed_error(monkeypatch):
    colliding = ("----eureka" + "00" * 16).encode("ascii")
    monkeypatch.setattr(builtin_tools.os, "urandom", lambda _n: b"\x00" * 16)
    with pytest.raises(builtin_tools._MultipartBoundaryError):
        builtin_tools._build_multipart_body("user_data", "a.txt", colliding)


def test_attach_file_boundary_collision_maps_internal_error(repo_files, monkeypatch):
    colliding = ("----eureka" + "00" * 16).encode("ascii")
    path = _make_file(repo_files, "clash.bin", colliding)
    monkeypatch.setattr(builtin_tools.os, "urandom", lambda _n: b"\x00" * 16)
    session = _fake_session("eureka")
    result = dispatch_tool("attach_file", {"path": _rel(path), "purpose": "user_data"},
                           context={"session": session})
    assert result["ok"] is False
    assert result["error_code"] == "attach_file_internal_error"
    assert session.pending_attachments == []


# ---- 3. EUREKA_RUNTIME_PORTS_FILE 归属校验 ----
def test_runtime_ports_file_matching_truth_tag_adopted(clean_bridge_env, tmp_path):
    inst = tmp_path / "instances" / "dev-777"
    inst.mkdir(parents=True)
    rp = inst / "runtime_ports_dev-777.json"
    rp.write_text(json.dumps({"ports": {"bridge": 8777}, "instanceTag": "dev-777"}),
                  encoding="utf-8")
    truth = inst / "kernel-data" / "truth_eureka.db"
    truth.parent.mkdir()
    clean_bridge_env.setenv("EUREKA_TRUTH_DB", str(truth))
    clean_bridge_env.setenv("EUREKA_RUNTIME_PORTS_FILE", str(rp))
    base, source = builtin_tools._resolve_governance_bridge_base_with_source()
    assert base == "http://127.0.0.1:8777"
    assert source == "runtime_ports_file"


def test_runtime_ports_file_mismatch_ignored_falls_back_to_truth(clean_bridge_env, tmp_path):
    truth_inst = tmp_path / "instances" / "dev-777"
    truth_inst.mkdir(parents=True)
    truth = truth_inst / "kernel-data" / "truth_eureka.db"
    truth.parent.mkdir()
    other = tmp_path / "other" / "runtime_ports_dev-888.json"
    other.parent.mkdir()
    other.write_text(json.dumps({"ports": {"bridge": 8888}, "instanceTag": "dev-888"}),
                     encoding="utf-8")
    clean_bridge_env.setenv("EUREKA_TRUTH_DB", str(truth))
    clean_bridge_env.setenv("EUREKA_RUNTIME_PORTS_FILE", str(other))
    base, source = builtin_tools._resolve_governance_bridge_base_with_source()
    assert base == "http://127.0.0.1:9547"  # 回落 8770 + 777
    assert source == "derived"


def test_runtime_ports_file_unverified_when_no_tags(clean_bridge_env, tmp_path):
    rp = tmp_path / "ports.json"
    rp.write_text(json.dumps({"ports": {"bridge": 8877}}), encoding="utf-8")
    clean_bridge_env.setenv("EUREKA_RUNTIME_PORTS_FILE", str(rp))
    base, source = builtin_tools._resolve_governance_bridge_base_with_source()
    assert base == "http://127.0.0.1:8877"
    assert source == "runtime_ports_file_unverified"
