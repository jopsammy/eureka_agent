# -*- coding: utf-8 -*-
"""会话工作区目录 catalog 端点 + create 登记 + SI scope（叶 B 桥侧）。

被测：`modules/模块0_核适配层/u0_http_bridge.py`
- `GET /api/session/catalog`（add-only，独立 `_SESSION_CATALOG_ROUTES`）
- `POST /api/session` 成功后幂等登记工作区目录 `root_sessions`
- `_normalize_workspace_key` / `_directory_scope_for_env` / `_workspace_directory_path`

红先证：实现前本文件应全红（路由不存在 -> 404 / helper 缺失）；实现后全绿。
"""

import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from unittest import mock
from urllib.parse import urlsplit

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


_DIRECTORY_DDL = """
CREATE TABLE IF NOT EXISTS root_sessions (
  id TEXT PRIMARY KEY,
  agent_id TEXT,
  agent_type TEXT,
  name TEXT,
  model TEXT,
  source TEXT,
  parent_session_id TEXT,
  accessible_paths TEXT,
  workspace_key TEXT,
  agent_session_id TEXT,
  content_state TEXT,
  deleted INTEGER DEFAULT 0,
  sort_order INTEGER DEFAULT 0,
  created_at TEXT,
  updated_at TEXT
)
"""

_COLS = (
    "id", "agent_id", "agent_type", "name", "model", "source",
    "parent_session_id", "accessible_paths", "workspace_key",
    "agent_session_id", "content_state", "deleted", "sort_order",
    "created_at", "updated_at",
)


def _norm(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    s = s.replace("\\", "/")
    s = re.sub(r"/+$", "", s)
    if re.match(r"^[A-Za-z]:($|/)", s):
        s = s[0].lower() + s[1:]
    if sys.platform.startswith("win"):
        s = s.lower()
    return s


def _db_path(ws: str, scope: str = "") -> str:
    native = _norm(ws).replace("/", os.sep)
    base = os.path.join(native, ".eureka")
    if scope:
        base = os.path.join(base, "instances", scope)
    return os.path.join(base, "sessions.index.db")


def _row_kwargs(rid: str, ws: str, **over: Any) -> dict:
    data = {
        "id": rid,
        "agent_id": "",
        "agent_type": "eureka",
        "name": rid,
        "model": "",
        "source": "user",
        "parent_session_id": None,
        "accessible_paths": json.dumps([ws], ensure_ascii=False),
        "workspace_key": _norm(ws),
        "agent_session_id": "ses_" + rid,
        "content_state": None,
        "deleted": 0,
        "sort_order": 0,
        "created_at": "2026-01-01T00:00:00.000Z",
        "updated_at": "2026-01-01T00:00:00.000Z",
    }
    data.update(over)
    return data


def _init_db(path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute(_DIRECTORY_DDL)
    conn.commit()
    return conn


def _insert(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO root_sessions (%s) VALUES (%s)"
        % (",".join(_COLS), ",".join("?" for _ in _COLS)),
        [row[c] for c in _COLS],
    )


def _seed_db(path: str, rows: list[dict]) -> None:
    conn = _init_db(path)
    try:
        for row in rows:
            _insert(conn, row)
        conn.commit()
    finally:
        conn.close()


def _db_rows(path: str) -> list[dict]:
    conn = sqlite3.connect(path)
    try:
        cur = conn.execute(
            "SELECT %s FROM root_sessions ORDER BY id" % ",".join(_COLS)
        )
        return [dict(zip(_COLS, r)) for r in cur.fetchall()]
    finally:
        conn.close()


def _file_hash(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


@contextmanager
def _temp_env(**updates: Optional[str]):
    saved = {k: os.environ.get(k) for k in updates}
    try:
        for k, v in updates.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        yield
    finally:
        for k, old in saved.items():
            if old is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old


class _MockKernelHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    CREATE_ID = "ses_created_1"
    calls: list[dict] = []

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:  # noqa: BLE001
            return {}

    def do_POST(self) -> None:
        parsed = urlsplit(self.path or "")
        body = self._read_body()
        _MockKernelHandler.calls.append(
            {"method": "POST", "path": parsed.path, "body": body}
        )
        if parsed.path == "/session":
            self._send_json(200, {"id": _MockKernelHandler.CREATE_ID})
            return
        self._send_json(404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "mock 404"})

    def do_GET(self) -> None:
        parsed = urlsplit(self.path or "")
        _MockKernelHandler.calls.append({"method": "GET", "path": parsed.path})
        self._send_json(404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "mock 404"})


def _start_server(handler_cls: type) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class _BridgeCatalogCase(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    client: Optional[httpx.Client] = None
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_transport = kernel.KERNEL_TRANSPORT
        cls.kernel_server = _start_server(_MockKernelHandler)
        kernel_url = "http://127.0.0.1:%d" % cls.kernel_server.server_address[1]
        kernel.KERNEL_BASE_URL = kernel_url
        kernel.KERNEL_TRANSPORT = None
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = "http://127.0.0.1:%d" % cls.bridge_server.server_address[1]
        cls.client = httpx.Client(trust_env=False, timeout=10.0)

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.client is not None:
            cls.client.close()
        if cls.bridge_server is not None:
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()
        if cls.kernel_server is not None:
            cls.kernel_server.shutdown()
            cls.kernel_server.server_close()
        kernel.KERNEL_BASE_URL = cls._old_base_url
        kernel.KERNEL_TRANSPORT = cls._old_transport

    def setUp(self) -> None:
        _MockKernelHandler.CREATE_ID = "ses_created_1"
        _MockKernelHandler.calls.clear()
        self._tmpdirs: list[str] = []

    def tearDown(self) -> None:
        for d in getattr(self, "_tmpdirs", []):
            shutil.rmtree(d, ignore_errors=True)

    def _new_ws(self) -> str:
        d = tempfile.mkdtemp(prefix="eureka_catalog_")
        self._tmpdirs.append(d)
        return d

    def _catalog(self, **params: Any) -> httpx.Response:
        return self.client.get(self.bridge_url + "/api/session/catalog", params=params)


class TestCatalogValidation(_BridgeCatalogCase):
    def test_missing_or_blank_workspace_root_is_400(self) -> None:
        for params in ({}, {"workspace_root": "   "}):
            resp = self._catalog(**params)
            self.assertEqual(resp.status_code, 400, resp.text)
            self.assertEqual(resp.json()["error"]["code"], "EUREKA_BAD_REQUEST")

    def test_relative_workspace_root_is_400(self) -> None:
        resp = self._catalog(workspace_root="relative/ws")
        self.assertEqual(resp.status_code, 400, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "EUREKA_BAD_REQUEST")

    def test_bad_limit_offset_is_400(self) -> None:
        ws = self._new_ws()
        _seed_db(_db_path(ws), [_row_kwargs("s1", ws)])
        for params in (
            {"workspace_root": ws, "limit": "0"},
            {"workspace_root": ws, "limit": "5001"},
            {"workspace_root": ws, "limit": "abc"},
            {"workspace_root": ws, "offset": "-1"},
            {"workspace_root": ws, "offset": "abc"},
        ):
            resp = self._catalog(**params)
            self.assertEqual(resp.status_code, 400, "params=%r" % (params,))
            self.assertEqual(resp.json()["error"]["code"], "EUREKA_BAD_REQUEST")


class TestCatalogRead(_BridgeCatalogCase):
    def _seed(self, ws: str) -> list[dict]:
        rows = [
            # 排序组：sort_order -1 最前；同 sort 0 按 created_at DESC；同时间按 id DESC
            _row_kwargs(
                "id_a", ws, sort_order=-1,
                created_at="2026-01-01T00:00:00.000Z",
                updated_at="2026-01-01T00:00:00.000Z",
                agent_session_id="ses_a",
            ),
            _row_kwargs(
                "id_b", ws, sort_order=0,
                created_at="2026-03-01T00:00:00.000Z",
                updated_at="2026-03-01T00:00:00.000Z",
                agent_session_id="ses_b",
            ),
            _row_kwargs(
                "id_c", ws, sort_order=0,
                created_at="2026-02-01T00:00:00.000Z",
                updated_at="2026-02-01T00:00:00.000Z",
                agent_session_id="ses_c",
            ),
            _row_kwargs(
                "id_d", ws, sort_order=0,
                created_at="2026-02-01T00:00:00.000Z",
                updated_at="2026-02-01T00:00:00.000Z",
                agent_session_id="ses_d",
            ),
            # archived 行（无 kernel、无 content_state -> 派生 archived，openable=false）
            _row_kwargs(
                "id_arch", ws, sort_order=10,
                agent_session_id=None, content_state=None,
                created_at="2025-01-01T00:00:00.000Z",
                updated_at="2025-01-01T00:00:00.000Z",
            ),
            # 显式 archived 但仍有 kernel 映射（GUI hydration 口径：有 kernel -> available）
            _row_kwargs(
                "id_arch2", ws, sort_order=11,
                agent_session_id="ses_f", content_state="archived",
                created_at="2025-02-01T00:00:00.000Z",
                updated_at="2025-02-01T00:00:00.000Z",
            ),
            # 不可见行：deleted=1 / parent 非空 / source 非 user
            _row_kwargs("id_deleted", ws, deleted=1),
            _row_kwargs("id_child", ws, parent_session_id="id_a"),
            _row_kwargs("id_gov", ws, source="governance"),
        ]
        _seed_db(_db_path(ws), rows)
        return rows

    def test_ordering_projection_and_exclusions(self) -> None:
        ws = self._new_ws()
        self._seed(ws)
        resp = self._catalog(workspace_root=ws)
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(data["source"], "workspace-directory")
        self.assertTrue(data["directory_exists"])
        self.assertEqual(data["total"], 6)
        self.assertEqual(data["limit"], 500)
        self.assertEqual(data["offset"], 0)
        self.assertFalse(data["truncated"])
        ids = [r["id"] for r in data["sessions"]]
        self.assertEqual(ids, ["id_a", "id_b", "id_d", "id_c", "id_arch", "id_arch2"])

        by_id = {r["id"]: r for r in data["sessions"]}
        row = by_id["id_b"]
        self.assertEqual(row["agent_session_id"], "ses_b")
        self.assertEqual(row["content_state"], "available")
        self.assertTrue(row["openable"])
        self.assertEqual(row["title"], row["name"])
        self.assertEqual(row["name"], "id_b")
        self.assertEqual(row["source"], "user")
        self.assertIsNone(row["parent_id"])
        self.assertIsNone(row["parentID"])
        self.assertEqual(row["workspace_key"], _norm(ws))
        self.assertEqual(row["workspace_root"], ws.strip())
        self.assertEqual(row["sort_order"], 0)
        self.assertIs(row["deleted"], False)
        self.assertEqual(row["created_at"], "2026-03-01T00:00:00.000Z")
        self.assertEqual(row["updated_at"], "2026-03-01T00:00:00.000Z")
        for field in ("id", "agent_id", "agent_type", "model", "source",
                      "workspace_key", "created_at", "updated_at"):
            self.assertIn(field, row)

        arch = by_id["id_arch"]
        self.assertIsNone(arch["agent_session_id"])
        self.assertEqual(arch["content_state"], "archived")
        self.assertFalse(arch["openable"])
        arch2 = by_id["id_arch2"]
        self.assertEqual(arch2["agent_session_id"], "ses_f")
        self.assertEqual(arch2["content_state"], "available")
        self.assertTrue(arch2["openable"])

    def test_content_state_matches_gui_hydration_semantics(self) -> None:
        ws = self._new_ws()
        _seed_db(_db_path(ws), [
            _row_kwargs(
                "cs_archived_with_kernel", ws,
                agent_session_id="ses_x", content_state="archived",
                created_at="2026-01-03T00:00:00.000Z",
                updated_at="2026-01-03T00:00:00.000Z",
            ),
            _row_kwargs(
                "cs_available_no_kernel", ws,
                agent_session_id=None, content_state="available",
                created_at="2026-01-02T00:00:00.000Z",
                updated_at="2026-01-02T00:00:00.000Z",
            ),
            _row_kwargs(
                "cs_archived_no_kernel", ws,
                agent_session_id=None, content_state=None,
                created_at="2026-01-01T00:00:00.000Z",
                updated_at="2026-01-01T00:00:00.000Z",
            ),
        ])
        data = self._catalog(workspace_root=ws).json()["data"]
        by_id = {r["id"]: r for r in data["sessions"]}
        row_a = by_id["cs_archived_with_kernel"]
        self.assertEqual(row_a["content_state"], "available")
        self.assertTrue(row_a["openable"])
        row_b = by_id["cs_available_no_kernel"]
        self.assertEqual(row_b["content_state"], "available")
        self.assertFalse(row_b["openable"])
        self.assertIsNone(row_b["agent_session_id"])
        row_c = by_id["cs_archived_no_kernel"]
        self.assertEqual(row_c["content_state"], "archived")
        self.assertFalse(row_c["openable"])

    def test_pagination(self) -> None:
        ws = self._new_ws()
        self._seed(ws)
        resp = self._catalog(workspace_root=ws, limit="2", offset="1")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual([r["id"] for r in data["sessions"]], ["id_b", "id_d"])
        self.assertEqual(data["total"], 6)
        self.assertEqual(data["limit"], 2)
        self.assertEqual(data["offset"], 1)
        self.assertTrue(data["truncated"])

        resp2 = self._catalog(workspace_root=ws, limit="2", offset="4")
        data2 = resp2.json()["data"]
        self.assertEqual([r["id"] for r in data2["sessions"]], ["id_arch", "id_arch2"])
        self.assertFalse(data2["truncated"])

    def test_workspace_isolation_and_key_normalization(self) -> None:
        ws1 = self._new_ws()
        ws2 = self._new_ws()
        _seed_db(_db_path(ws1), [
            _row_kwargs("only_ws1", ws1),
            _row_kwargs("foreign_key", ws1, workspace_key="d:/other/workspace"),
        ])
        _seed_db(_db_path(ws2), [_row_kwargs("only_ws2", ws2)])

        d1 = self._catalog(workspace_root=ws1).json()["data"]
        self.assertEqual([r["id"] for r in d1["sessions"]], ["only_ws1"])
        d2 = self._catalog(workspace_root=ws2).json()["data"]
        self.assertEqual([r["id"] for r in d2["sessions"]], ["only_ws2"])

        variant = ws1.replace("\\", "/").rstrip("/") + "/"
        if variant and variant[0].isalpha():
            variant = variant[0].upper() + variant[1:]
        resp = self._catalog(workspace_root=variant)
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual([r["id"] for r in data["sessions"]], ["only_ws1"])
        self.assertEqual(data["sessions"][0]["workspace_root"], variant.strip())

    def test_missing_db_is_empty_not_error_and_read_only(self) -> None:
        ws = self._new_ws()
        resp = self._catalog(workspace_root=ws)
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(data["sessions"], [])
        self.assertEqual(data["total"], 0)
        self.assertFalse(data["directory_exists"])
        self.assertEqual(data["source"], "workspace-directory")
        self.assertFalse(os.path.exists(_db_path(ws)), "catalog 只读，不得创建 DB")

    def test_db_without_table_is_503_typed(self) -> None:
        ws = self._new_ws()
        path = _db_path(ws)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE other (x INTEGER)")
        conn.commit()
        conn.close()
        resp = self._catalog(workspace_root=ws)
        self.assertEqual(resp.status_code, 503, resp.text)
        err = resp.json()["error"]
        self.assertEqual(err["code"], "EUREKA_DIRECTORY_UNAVAILABLE")
        self.assertTrue(err["retryable"])
        self.assertNotIn('"sessions"', resp.text)

    def test_catalog_is_pure_read_only(self) -> None:
        ws = self._new_ws()
        path = _db_path(ws)
        self._seed(ws)
        before_hash = _file_hash(path)
        before_rows = _db_rows(path)
        conn = sqlite3.connect(path)
        try:
            before_tables = sorted(
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            )
        finally:
            conn.close()
        resp = self._catalog(workspace_root=ws)
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(_file_hash(path), before_hash)
        self.assertEqual(_db_rows(path), before_rows)
        conn = sqlite3.connect(path)
        try:
            after_tables = sorted(
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            )
        finally:
            conn.close()
        self.assertEqual(after_tables, before_tables)


class TestCatalogSIScope(_BridgeCatalogCase):
    def _seed_both(self, ws: str) -> None:
        _seed_db(_db_path(ws), [_row_kwargs("default_row", ws)])
        _seed_db(
            _db_path(ws, "self-iteration-20000"),
            [_row_kwargs("si_row", ws)],
        )

    def test_si_env_reads_scoped_directory(self) -> None:
        ws = self._new_ws()
        self._seed_both(ws)
        with _temp_env(
            EUREKA_SELF_ITERATION="1",
            EUREKA_INSTANCE_TAG="self-iteration-20000",
            EUREKA_SPECTRUM_OFFSET="20000",
        ):
            data = self._catalog(workspace_root=ws).json()["data"]
        self.assertEqual([r["id"] for r in data["sessions"]], ["si_row"])
        self.assertTrue(data["directory_exists"])

    def test_si_tag_only_reads_scoped_directory(self) -> None:
        ws = self._new_ws()
        self._seed_both(ws)
        with _temp_env(
            EUREKA_SELF_ITERATION=None,
            EUREKA_INSTANCE_TAG="self-iteration-20000",
            EUREKA_SPECTRUM_OFFSET=None,
        ):
            data = self._catalog(workspace_root=ws).json()["data"]
        self.assertEqual([r["id"] for r in data["sessions"]], ["si_row"])

    def test_si_env_without_tag_uses_offset_scope(self) -> None:
        ws = self._new_ws()
        self._seed_both(ws)
        _seed_db(
            _db_path(ws, "self-iteration-20000"),
            [_row_kwargs("si_row", ws)],
        )
        with _temp_env(
            EUREKA_SELF_ITERATION="1",
            EUREKA_INSTANCE_TAG=None,
            EUREKA_SPECTRUM_OFFSET="20000",
        ):
            data = self._catalog(workspace_root=ws).json()["data"]
        self.assertEqual([r["id"] for r in data["sessions"]], ["si_row"])

    def test_non_si_dev_tag_reads_default_directory(self) -> None:
        ws = self._new_ws()
        self._seed_both(ws)
        with _temp_env(
            EUREKA_SELF_ITERATION=None,
            EUREKA_INSTANCE_TAG="dev-100",
            EUREKA_SPECTRUM_OFFSET="100",
        ):
            data = self._catalog(workspace_root=ws).json()["data"]
        self.assertEqual([r["id"] for r in data["sessions"]], ["default_row"])
        with _temp_env(
            EUREKA_SELF_ITERATION=None,
            EUREKA_INSTANCE_TAG=None,
            EUREKA_SPECTRUM_OFFSET=None,
        ):
            data2 = self._catalog(workspace_root=ws).json()["data"]
        self.assertEqual([r["id"] for r in data2["sessions"]], ["default_row"])
        self.assertEqual(_norm(ws), bridge._normalize_workspace_key(ws))
        self.assertEqual(_db_path(ws), bridge._workspace_directory_path(ws))


class TestCreateSessionRegistration(_BridgeCatalogCase):
    def _post_create(self, body: dict) -> httpx.Response:
        return self.client.post(self.bridge_url + "/api/session", json=body)

    def test_create_registers_deterministic_directory_row(self) -> None:
        ws = self._new_ws()
        resp = self._post_create({
            "agent": "eureka",
            "location": {"directory": ws},
            "title": "Hello Chat",
        })
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(resp.json()["data"]["id"], "ses_created_1")

        path = _db_path(ws)
        self.assertTrue(os.path.exists(path), "create 成功后应写目录 DB")
        rows = _db_rows(path)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], "session_ses_created_1")
        self.assertEqual(row["agent_session_id"], "ses_created_1")
        self.assertEqual(row["source"], "user")
        self.assertIsNone(row["parent_session_id"])
        self.assertEqual(row["content_state"], "available")
        self.assertEqual(row["deleted"], 0)
        self.assertEqual(row["sort_order"], 0)
        self.assertEqual(row["workspace_key"], _norm(ws))
        self.assertEqual(json.loads(row["accessible_paths"]), [ws])
        self.assertEqual(row["agent_type"], "eureka")
        self.assertEqual(row["name"], "Hello Chat")
        self.assertEqual(row["model"], "")

        # catalog 可读到该行
        data = self._catalog(workspace_root=ws).json()["data"]
        self.assertEqual([r["id"] for r in data["sessions"]], ["session_ses_created_1"])
        self.assertEqual(data["sessions"][0]["title"], "Hello Chat")
        self.assertTrue(data["sessions"][0]["openable"])

        # 同 kernel id 再次创建 -> 幂等不新增
        resp2 = self._post_create({"agent": "eureka", "location": {"directory": ws}})
        self.assertEqual(resp2.status_code, 200, resp2.text)
        rows2 = _db_rows(path)
        self.assertEqual(len(rows2), 1)
        self.assertEqual(rows2[0]["id"], "session_ses_created_1")

    def test_create_reuses_existing_row_with_same_kernel_mapping(self) -> None:
        ws = self._new_ws()
        path = _db_path(ws)
        _seed_db(path, [
            _row_kwargs(
                "custom_cherry_id", ws,
                agent_session_id="ses_loaded_9",
                name="Existing Name",
                content_state="available",
            )
        ])
        _MockKernelHandler.CREATE_ID = "ses_loaded_9"
        resp = self._post_create({"agent": "eureka", "location": {"directory": ws}})
        self.assertEqual(resp.status_code, 200, resp.text)
        rows = _db_rows(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "custom_cherry_id")
        self.assertEqual(rows[0]["name"], "Existing Name")
        self.assertEqual(rows[0]["agent_session_id"], "ses_loaded_9")

    def test_create_without_title_uses_neutral_placeholder_name(self) -> None:
        ws = self._new_ws()
        resp = self._post_create({
            "agent": "eureka",
            "location": {"directory": ws},
        })
        self.assertEqual(resp.status_code, 200, resp.text)
        path = _db_path(ws)
        rows = _db_rows(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "未命名")
        self.assertNotEqual(rows[0]["name"], "eureka")
        self.assertEqual(rows[0]["agent_id"], "")
        self.assertEqual(rows[0]["agent_session_id"], "ses_created_1")

    def test_tui_agent_catalog_payloads_keep_agent_id_empty(self) -> None:
        # 2026-12-22 第四轮 P2-5：TUI 静态代理表 = eureka/Geass/Homura/GN-004（均非 agent_ 前缀）；
        # 自定义代理如 my-agent 亦非 agent_ 前缀 —— 目录行 agent_id 恒空，不被 deterministic ghost 误判。
        # 2026-12-22 第五轮 P2-B：TUI 自定义 `agent_*` / `agent_agent_x` 同样不得写入 agent_id。
        for agent in (
            "eureka", "Geass", "Homura", "GN-004", "my-agent",
            "agent_agent_x", "agent_custom_1", "agent_custom_y",
        ):
            ws = self._new_ws()
            resp = self._post_create({
                "agent": agent,
                "location": {"directory": ws},
            })
            self.assertEqual(resp.status_code, 200, resp.text)
            rows = _db_rows(_db_path(ws))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["name"], "未命名")
            self.assertEqual(rows[0]["agent_id"], "")
            self.assertEqual(rows[0]["agent_type"], agent)
            self.assertEqual(rows[0]["agent_session_id"], "ses_created_1")

    def test_tui_agent_star_custom_agents_catalog_listed_and_isolated(self) -> None:
        # 2026-12-22 第五轮 P2-B：多个自定义 `agent_*` 会话（无 title / title 空）
        # 均以 agent_id='' 入目录行、agent_type 保留原 agent，且可被 catalog 列出/隔离。
        ws = self._new_ws()
        cases = [
            ("agent_agent_x", "ses_tui_x", None),
            ("agent_custom_1", "ses_tui_c1", ""),
            ("agent_custom_2", "ses_tui_c2", "   "),
        ]
        for agent, sid, title in cases:
            _MockKernelHandler.CREATE_ID = sid
            body: dict = {"agent": agent, "location": {"directory": ws}}
            if title is not None:
                body["title"] = title
            resp = self._post_create(body)
            self.assertEqual(resp.status_code, 200, resp.text)
        rows = {r["agent_session_id"]: r for r in _db_rows(_db_path(ws))}
        self.assertEqual(set(rows), {"ses_tui_x", "ses_tui_c1", "ses_tui_c2"})
        for agent, sid, _title in cases:
            row = rows[sid]
            self.assertEqual(row["agent_id"], "")
            self.assertEqual(row["agent_type"], agent)
            self.assertEqual(row["name"], "未命名")
            self.assertEqual(row["id"], "session_" + sid)
            self.assertEqual(row["source"], "user")

        data = self._catalog(workspace_root=ws).json()["data"]
        self.assertEqual(data["total"], 3)
        listed = {r["agent_session_id"]: r for r in data["sessions"]}
        self.assertEqual(set(listed), {"ses_tui_x", "ses_tui_c1", "ses_tui_c2"})
        for agent, sid, _title in cases:
            entry = listed[sid]
            self.assertEqual(entry["agent_id"], "")
            self.assertEqual(entry["agent_type"], agent)
            self.assertEqual(entry["name"], "未命名")
            self.assertTrue(entry["openable"])
            self.assertEqual(entry["content_state"], "available")

    def test_bridge_helper_agent_star_keeps_agent_id_empty(self) -> None:
        # 桥 helper 直接调用：agent_agent_x 不写 agent_id；agent_type 保留原值。
        ws = self._new_ws()
        row_id = bridge._directory_register_created_session(
            ws, "ses_helper_agent_x", agent="agent_agent_x", title=None
        )
        self.assertEqual(row_id, "session_ses_helper_agent_x")
        rows = _db_rows(_db_path(ws))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["agent_id"], "")
        self.assertEqual(rows[0]["agent_type"], "agent_agent_x")
        self.assertEqual(rows[0]["name"], "未命名")
        self.assertEqual(rows[0]["agent_session_id"], "ses_helper_agent_x")

    def test_create_without_directory_does_not_write_directory(self) -> None:
        resp = self._post_create({"agent": "eureka"})
        self.assertEqual(resp.status_code, 200, resp.text)
        self.assertEqual(resp.json()["data"]["id"], "ses_created_1")


class TestRouteAddOnly(_BridgeCatalogCase):
    def test_route_lists_frozen_counts_unchanged(self) -> None:
        self.assertEqual(len(bridge._BridgeHandler._ROUTES), 42)
        self.assertEqual(len(bridge._BridgeHandler._BP2_NATIVE_ROUTES), 15)
        catalog = [
            (m, p.pattern, h)
            for p, m, h in bridge._BridgeHandler._SESSION_CATALOG_ROUTES
        ]
        self.assertEqual(
            catalog,
            [("GET", r"^/api/session/catalog$", "_handle_session_catalog")],
        )
        frozen_routes = [
            (m, p.pattern) for p, m, _h in bridge._BridgeHandler._ROUTES
        ]
        self.assertNotIn(("GET", r"^/api/session/catalog$"), frozen_routes)

    def test_normalize_key_and_scope_rules(self) -> None:
        self.assertEqual(bridge._normalize_workspace_key("  D:\\Repo\\A\\  "), _norm("D:\\Repo\\A"))
        with _temp_env(
            EUREKA_SELF_ITERATION="1",
            EUREKA_INSTANCE_TAG="self-iteration-20000",
            EUREKA_SPECTRUM_OFFSET="20000",
        ):
            self.assertEqual(bridge._directory_scope_for_env(), "self-iteration-20000")
        with _temp_env(
            EUREKA_SELF_ITERATION=None,
            EUREKA_INSTANCE_TAG="dev-100",
            EUREKA_SPECTRUM_OFFSET="100",
        ):
            self.assertEqual(bridge._directory_scope_for_env(), "")
        with _temp_env(
            EUREKA_SELF_ITERATION="1",
            EUREKA_INSTANCE_TAG=None,
            EUREKA_SPECTRUM_OFFSET="20001",
        ):
            self.assertEqual(bridge._directory_scope_for_env(), "self-iteration-20001")


if __name__ == "__main__":
    unittest.main(verbosity=2)
