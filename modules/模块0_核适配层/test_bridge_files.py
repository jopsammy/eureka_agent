# -*- coding: utf-8 -*-
"""W2B · DeepSeek Files API 桥面透传单测（本地 fake 上游 + 进程内桥接实例）。

被测：`modules/模块0_核适配层/u0_http_bridge.py`
- `_handle_files_upload` / `_handle_files_list` / `_handle_files_delete`（add-only 路由）
- `_handle_send_prompt` 的 `attachments` 透传（add-only）
- healthz `bridgeCounters.files` 计数

覆盖：
1. multipart 原始 body 直转：字段顺序（purpose 在 file 前）、Authorization 头、上游 JSON 原样回传；
2. 缺 key -> 503 files_provider_unavailable；
3. 上游 413 / 429 / 504 原样透传 status + body；
4. Content-Length 超 100MiB -> 413 且不读 body（原始 socket 不发 body 验证不阻塞）；
5. GET /api/files 查询参数透传；
6. DELETE /api/files/:id 路径透传；
7. `_handle_send_prompt` attachments 原样透传到核 prompt_async body + 浅校验 400；
8. healthz files 计数递增。

红先证：本文件先对未含新路由的桥跑一次（应 404 / 上游零调用），实现后全绿。
运行：`python -m pytest "modules/模块0_核适配层/test_bridge_files.py" -q`
"""

import json
import logging
import os
import socket
import sys
import tempfile
import threading
import unittest
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

_BOUNDARY = "----eurekaW2BTestBoundary"


def _multipart_body() -> bytes:
    """构造真实 multipart：`purpose` 在前、`file` 在后（上游契约要求）。"""
    parts = [
        (
            f"--{_BOUNDARY}\r\n"
            'Content-Disposition: form-data; name="purpose"\r\n\r\n'
            "user_data\r\n"
        ).encode("utf-8"),
        (
            f"--{_BOUNDARY}\r\n"
            'Content-Disposition: form-data; name="file"; filename="x.txt"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "hello-w2b\r\n"
        ).encode("utf-8"),
        f"--{_BOUNDARY}--\r\n".encode("utf-8"),
    ]
    return b"".join(parts)


class _FakeFilesUpstream(BaseHTTPRequestHandler):
    """fake DeepSeek Files API：记录请求并返回可配置状态。"""

    protocol_version = "HTTP/1.1"
    calls: list = []
    status_override: Optional[int] = None
    payload_override: Any = None

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _record(self, method: str) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        body = self.rfile.read(length) if length > 0 else b""
        _FakeFilesUpstream.calls.append(
            {
                "method": method,
                "path": urlsplit(self.path or "").path,
                "query": {k: v[0] for k, v in parse_qs(urlsplit(self.path or "").query).items() if v},
                "raw_path": self.path,
                "authorization": self.headers.get("Authorization"),
                "content_type": self.headers.get("Content-Type"),
                "body": body,
            }
        )
        return body

    def _respond(self) -> None:
        status = _FakeFilesUpstream.status_override or 200
        if _FakeFilesUpstream.payload_override is not None:
            payload = _FakeFilesUpstream.payload_override
        elif self.command == "DELETE":
            payload = {"id": "file-api-x", "object": "file", "deleted": True}
        elif self.command == "GET":
            payload = {"object": "list", "data": [{"id": "file-api-x"}], "has_more": False}
        else:
            payload = {
                "id": "file-api-abc",
                "object": "file",
                "bytes": 9,
                "created_at": 1699999999,
                "filename": "x.txt",
                "purpose": "user_data",
            }
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        self._record("POST")
        self._respond()

    def do_GET(self) -> None:  # noqa: N802
        self._record("GET")
        self._respond()

    def do_DELETE(self) -> None:  # noqa: N802
        self._record("DELETE")
        self._respond()


class _FilesBridgeTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.upstream = ThreadingHTTPServer(("127.0.0.1", 0), _FakeFilesUpstream)
        threading.Thread(target=cls.upstream.serve_forever, daemon=True).start()
        cls.upstream_url = f"http://127.0.0.1:{cls.upstream.server_address[1]}"
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        cls.client = httpx.Client(trust_env=False, timeout=20.0)

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "client", None):
            cls.client.close()
        if getattr(cls, "bridge_server", None):
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()
        if getattr(cls, "upstream", None):
            cls.upstream.shutdown()
            cls.upstream.server_close()

    def setUp(self) -> None:
        _FakeFilesUpstream.calls.clear()
        _FakeFilesUpstream.status_override = None
        _FakeFilesUpstream.payload_override = None
        self._env = mock.patch.dict(
            os.environ,
            {
                "EUREKA_DEEPSEEK_BASE_URL": self.upstream_url,
                "EUREKA_DEEPSEEK_API_KEY": "test-key-w2b",
                "DEEPSEEK_API_KEY": "fallback-key-should-not-win",
                "EUREKA_FILES_UPLOAD_TIMEOUT_S": "10",
            },
        )
        self._env.start()

    def tearDown(self) -> None:
        self._env.stop()

    # ---- 1. multipart 直转 + 顺序 + 鉴权 + 原样回传 ----------------------------

    def test_upload_forwards_multipart_order_auth_and_response(self) -> None:
        body = _multipart_body()
        resp = self.client.post(
            f"{self.bridge_url}/api/files",
            content=body,
            headers={"Content-Type": f"multipart/form-data; boundary={_BOUNDARY}"},
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(resp.json()["id"], "file-api-abc")

        self.assertEqual(len(_FakeFilesUpstream.calls), 1)
        call = _FakeFilesUpstream.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["path"], "/files")
        self.assertEqual(call["authorization"], "Bearer test-key-w2b")
        self.assertIn("multipart/form-data", call["content_type"])
        self.assertEqual(call["body"], body, "桥必须逐字节透传原始 multipart body")
        self.assertLess(
            call["body"].find(b'name="purpose"'),
            call["body"].find(b'name="file"'),
            "上游契约要求 purpose 字段出现在 file 之前",
        )

    # ---- 2. 缺 key -> 503 files_provider_unavailable ---------------------------

    def _isolated_key_env(self, **extra: str):
        """隔离掉主机上可能存在的 key overlay / 环境 key（只留测试显式给定的）。"""
        return mock.patch.dict(
            os.environ,
            {
                "EUREKA_DEEPSEEK_API_KEY": "",
                "DEEPSEEK_API_KEY": "",
                "EUREKA_PROVIDER_KEYS_PATH": os.path.join(
                    tempfile.gettempdir(),
                    f"eureka-missing-{uuid.uuid4().hex}.json",
                ),
                "EUREKA_USER_DATA_DIR": os.path.join(
                    tempfile.gettempdir(), f"eureka-missing-ud-{uuid.uuid4().hex}"
                ),
                "EUREKA_INSTANCE_TAG": f"test-w2b-{uuid.uuid4().hex}",
                **extra,
            },
        )

    def test_files_api_key_env_priority_and_overlay_reread(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            keys_path = os.path.join(tmp, "provider_keys.json")
            with open(keys_path, "w", encoding="utf-8") as handle:
                json.dump({"DEEPSEEK_API_KEY": "overlay-secret-1"}, handle)
            with mock.patch.dict(
                os.environ,
                {
                    "EUREKA_PROVIDER_KEYS_PATH": keys_path,
                    "EUREKA_DEEPSEEK_API_KEY": "eureka-env-secret",
                    "DEEPSEEK_API_KEY": "deepseek-env-secret",
                },
            ):
                self.assertEqual(bridge._files_api_key(), "eureka-env-secret")
            with mock.patch.dict(
                os.environ,
                {
                    "EUREKA_PROVIDER_KEYS_PATH": keys_path,
                    "EUREKA_DEEPSEEK_API_KEY": "",
                    "DEEPSEEK_API_KEY": "deepseek-env-secret",
                },
            ):
                self.assertEqual(bridge._files_api_key(), "deepseek-env-secret")
            with mock.patch.dict(
                os.environ,
                {
                    "EUREKA_PROVIDER_KEYS_PATH": keys_path,
                    "EUREKA_DEEPSEEK_API_KEY": "",
                    "DEEPSEEK_API_KEY": "",
                },
            ):
                self.assertEqual(bridge._files_api_key(), "overlay-secret-1")
                with open(keys_path, "w", encoding="utf-8") as handle:
                    json.dump({"DEEPSEEK_API_KEY": "overlay-secret-2"}, handle)
                self.assertEqual(bridge._files_api_key(), "overlay-secret-2")

    def test_files_api_key_overlay_bad_json_missing_and_user_data_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w", encoding="utf-8") as handle:
                handle.write("{bad json")
            missing = os.path.join(tmp, "missing.json")
            with self._isolated_key_env(EUREKA_PROVIDER_KEYS_PATH=bad):
                self.assertEqual(bridge._files_api_key(), "")
            with self._isolated_key_env(EUREKA_PROVIDER_KEYS_PATH=missing):
                self.assertEqual(bridge._files_api_key(), "")
            provider_dir = os.path.join(tmp, "eureka", "provider")
            os.makedirs(provider_dir)
            with open(os.path.join(provider_dir, "provider_keys.json"), "w", encoding="utf-8") as handle:
                json.dump({"DEEPSEEK_API_KEY": "userdata-overlay-key"}, handle)
            with self._isolated_key_env(
                EUREKA_PROVIDER_KEYS_PATH=missing,
                EUREKA_USER_DATA_DIR=tmp,
            ):
                self.assertEqual(bridge._files_api_key(), "userdata-overlay-key")

    def test_upload_without_key_returns_503(self) -> None:
        with self._isolated_key_env():
            resp = self.client.post(
                f"{self.bridge_url}/api/files",
                content=_multipart_body(),
                headers={"Content-Type": f"multipart/form-data; boundary={_BOUNDARY}"},
            )
        self.assertEqual(resp.status_code, 503, resp.text)
        error = resp.json()["error"]
        self.assertEqual(error["code"], "files_provider_unavailable")
        detail = error["message"]
        self.assertIn("DeepSeek", detail)
        self.assertIn("设置页", detail)
        self.assertIn("read", detail)
        self.assertEqual(_FakeFilesUpstream.calls, [], "缺 key 不得触达上游")

    def test_upload_uses_overlay_key_and_does_not_leak(self) -> None:
        secret = "sk-overlay-secret-w2b-do-not-leak"
        records: list = []

        class _Capture(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                records.append(self.format(record))

        handler = _Capture()
        root = logging.getLogger()
        root.addHandler(handler)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                keys_path = os.path.join(tmp, "provider_keys.json")
                with open(keys_path, "w", encoding="utf-8") as handle:
                    json.dump({"DEEPSEEK_API_KEY": secret}, handle)
                with self._isolated_key_env(EUREKA_PROVIDER_KEYS_PATH=keys_path):
                    resp = self.client.post(
                        f"{self.bridge_url}/api/files",
                        content=_multipart_body(),
                        headers={
                            "Content-Type": f"multipart/form-data; boundary={_BOUNDARY}"
                        },
                    )
        finally:
            root.removeHandler(handler)
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(len(_FakeFilesUpstream.calls), 1)
        self.assertEqual(
            _FakeFilesUpstream.calls[0]["authorization"], "Bearer " + secret
        )
        self.assertNotIn(secret, resp.text)
        self.assertNotIn(secret, resp.headers.get("Authorization", ""))
        self.assertNotIn(secret, "".join(records))

    # ---- 3. 上游 413 / 429 / 504 透传 ----------------------------------------

    def test_upload_upstream_error_statuses_passthrough(self) -> None:
        for status in (413, 429, 504):
            _FakeFilesUpstream.calls.clear()
            _FakeFilesUpstream.status_override = status
            _FakeFilesUpstream.payload_override = {"error": {"code": f"up_{status}"}}
            resp = self.client.post(
                f"{self.bridge_url}/api/files",
                content=_multipart_body(),
                headers={"Content-Type": f"multipart/form-data; boundary={_BOUNDARY}"},
            )
            self.assertEqual(resp.status_code, status, resp.text)
            self.assertEqual(resp.json()["error"]["code"], f"up_{status}")

    # ---- 4. 超限 Content-Length -> 413 且不读 body（不阻塞） -------------------

    def test_upload_content_length_over_limit_413_without_body(self) -> None:
        host, port = "127.0.0.1", self.bridge_server.server_address[1]
        sock = socket.create_connection((host, port), timeout=8.0)
        try:
            head = (
                "POST /api/files HTTP/1.1\r\n"
                f"Host: {host}:{port}\r\n"
                "Content-Type: multipart/form-data; boundary=b\r\n"
                f"Content-Length: {200 * 1024 * 1024}\r\n"
                "\r\n"
            ).encode("ascii")
            sock.sendall(head)  # 故意不发送 body
            sock.settimeout(8.0)
            raw = b""
            while b"\r\n\r\n" not in raw:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                raw += chunk
        finally:
            sock.close()
        self.assertIn(b" 413 ", raw.split(b"\r\n", 1)[0], raw[:200])
        self.assertEqual(_FakeFilesUpstream.calls, [], "超限必须在上游之前拒绝")

    # ---- 5. GET 查询参数透传 --------------------------------------------------

    def test_list_query_passthrough(self) -> None:
        resp = self.client.get(
            f"{self.bridge_url}/api/files",
            params={"after": "file-api-a", "limit": "2", "order": "desc", "purpose": "user_data"},
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(resp.json()["object"], "list")
        self.assertEqual(len(_FakeFilesUpstream.calls), 1)
        call = _FakeFilesUpstream.calls[0]
        self.assertEqual(call["method"], "GET")
        self.assertEqual(call["path"], "/files")
        self.assertEqual(
            call["query"],
            {"after": "file-api-a", "limit": "2", "order": "desc", "purpose": "user_data"},
        )

    # ---- 6. DELETE 路径透传 ---------------------------------------------------

    def test_delete_path_passthrough(self) -> None:
        resp = self.client.delete(f"{self.bridge_url}/api/files/file-api-x")
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertTrue(resp.json()["deleted"])
        self.assertEqual(len(_FakeFilesUpstream.calls), 1)
        call = _FakeFilesUpstream.calls[0]
        self.assertEqual(call["method"], "DELETE")
        self.assertEqual(call["path"], "/files/file-api-x")
        self.assertEqual(call["authorization"], "Bearer test-key-w2b")

    # ---- 7. prompt attachments 透传 + 浅校验 ----------------------------------

    def test_send_prompt_attachments_forwarded(self) -> None:
        captured: dict = {}

        async def _fake_request_json(method, path, json_payload=None, **_kwargs):
            captured["method"] = method
            captured["path"] = path
            captured["payload"] = json_payload
            return None

        async def _fake_fetch_state(_sid):
            return {}

        attachments = [
            {"type": "file", "file_id": "file-api-1", "filename": "x.txt"},
            {"type": "file", "file_id": "file-api-2"},
        ]
        with mock.patch.object(bridge._kernel_cfg, "_request_json", _fake_request_json), \
                mock.patch.object(bridge._kernel_cfg, "fetch_session_state", _fake_fetch_state), \
                mock.patch.object(bridge, "_b7_register_prompt_turn", lambda _sid: 0), \
                mock.patch.object(bridge, "_b7_start_prompt_poll", lambda *a, **k: None):
            resp = self.client.post(
                f"{self.bridge_url}/api/session/ses_w2b/prompt",
                json={"prompt": {"text": "hello"}, "attachments": attachments},
            )
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["path"], "/session/ses_w2b/prompt_async")
        payload = captured["payload"]
        self.assertEqual(payload["parts"], [{"type": "text", "text": "hello"}])
        self.assertEqual(payload["attachments"], attachments, "attachments 必须原样透传、不改名")

    def test_send_prompt_attachments_shape_rejected(self) -> None:
        bad = [{"file_id": f"f{i}"} for i in range(21)]
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_w2b/prompt",
            json={"prompt": {"text": "hello"}, "attachments": bad},
        )
        self.assertEqual(resp.status_code, 400, resp.text)

    # ---- 8. healthz files 计数递增 -------------------------------------------

    def test_healthz_files_counters_increment(self) -> None:
        def counters() -> dict:
            resp = self.client.get(f"{self.bridge_url}/healthz")
            self.assertEqual(resp.status_code, 200)
            return resp.json()["data"]["bridgeCounters"]["files"]

        before = counters()
        self.client.post(
            f"{self.bridge_url}/api/files",
            content=_multipart_body(),
            headers={"Content-Type": f"multipart/form-data; boundary={_BOUNDARY}"},
        )
        self.client.get(f"{self.bridge_url}/api/files", params={"limit": "1"})
        self.client.delete(f"{self.bridge_url}/api/files/file-api-x")
        after = counters()
        self.assertEqual(after["uploads"], before["uploads"] + 1)
        self.assertEqual(after["lists"], before["lists"] + 1)
        self.assertEqual(after["deletes"], before["deletes"] + 1)

        _FakeFilesUpstream.status_override = 500
        self.client.post(
            f"{self.bridge_url}/api/files",
            content=_multipart_body(),
            headers={"Content-Type": f"multipart/form-data; boundary={_BOUNDARY}"},
        )
        final = counters()
        self.assertEqual(final["upload_failures"], after["upload_failures"] + 1)
        self.assertEqual(final["upstream_errors"], after["upstream_errors"] + 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
