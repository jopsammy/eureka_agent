"""MCP 客户端封装（内核原生 MCP 能力 K1）。

懒加载官方 ``mcp`` Python SDK（缺失时显式 ``mcp_sdk_missing``，不静默假绿）。
- local：``from mcp.client.stdio import stdio_client``（SDK 在 Windows 用 Job Object
  回收进程树，必须走它；不按名 kill）。
- remote：先 Streamable HTTP（``streamablehttp_client``），失败回退 SSE（``sse_client``）。
- ``ClientSession.initialize``；``tools/list`` 处理 ``nextCursor`` 分页；``tools/call``。
- 连接超时 30s（``connectTimeout`` 可覆盖）；调用超时取 server.timeout。

v2（2026-12-10 全面增强）：
- ``model_dump(mode="json")`` 归一（AnyUrl/Uri 不再抛 ``TypeError``）；unknown 值 ``default=str`` 兜底。
- ``normalize_content``：text/image/audio/resource/resource_link/embedded_resource/
  structuredContent/annotations 归一；image/audio/blob 落 ``ArtifactStore``，模型 content
  只放安全摘要（不含 base64）。
- ``call_tool`` 支持 ``progress_callback``：代码级 watchdog（progress 续期，不误杀长调用）。
- 通知回调（``logging_callback`` / ``message_handler``）由 hub 传入，本模块只透传。
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import mimetypes
import os
import re
import tempfile
import threading
import time
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Any
from urllib.parse import urlsplit

DEFAULT_CONNECT_TIMEOUT_MS = 30000
DEFAULT_CALL_TIMEOUT_MS = 120000
_MAX_TOOL_PAGES = 1000

# 内容归一化上限（spec-v2 §2.1）
MAX_TEXT_ITEM_BYTES = 64 * 1024
MAX_TEXT_TOTAL_BYTES = 64 * 1024
MAX_ARTIFACT_BYTES = 16 * 1024 * 1024
_ARTIFACT_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")
_SAFE_COMPONENT_RE = re.compile(r"[^A-Za-z0-9_.-]")
_TRUNCATE_MARK = "\n[truncated]"
_EXT_OVERRIDES = {"image/jpeg": ".jpg", "image/jpg": ".jpg", "image/png": ".png",
                  "image/gif": ".gif", "image/webp": ".webp", "application/pdf": ".pdf"}


class McpClientError(Exception):
    """客户端 typed 错误（``code`` 供 hub / dispatch 映射）。"""

    def __init__(self, code: str, message: str, *,
                 server: str | None = None, detail: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.server = server
        self.detail = detail


def connect_timeout_s(config: dict) -> float:
    raw = config.get("connectTimeout")
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = DEFAULT_CONNECT_TIMEOUT_MS
    if value <= 0:
        value = DEFAULT_CONNECT_TIMEOUT_MS
    return value / 1000.0


def call_timeout_ms(config: dict) -> int:
    try:
        value = int(config.get("timeout"))
    except (TypeError, ValueError):
        value = DEFAULT_CALL_TIMEOUT_MS
    return value if value > 0 else DEFAULT_CALL_TIMEOUT_MS


def _require_sdk():
    try:
        from mcp import ClientSession  # noqa: F401
        return ClientSession
    except Exception as exc:  # noqa: BLE001 - SDK 缺失必须显式
        raise McpClientError(
            "mcp_sdk_missing",
            f"官方 mcp Python SDK 不可用: {type(exc).__name__}: {exc}") from exc


async def _initialize(session: Any, timeout_s: float, server_id: str) -> None:
    try:
        await asyncio.wait_for(session.initialize(), timeout_s)
    except asyncio.TimeoutError as exc:
        raise McpClientError(
            "mcp_connect_timeout",
            f"连接服务器 {server_id!r} 初始化超时（{timeout_s:.1f}s）",
            server=server_id) from exc
    except McpClientError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise McpClientError(
            "mcp_connect_failed",
            f"连接服务器 {server_id!r} 失败: {type(exc).__name__}: {exc}",
            server=server_id) from exc


async def _open_local(stack: AsyncExitStack, server_id: str, config: dict,
                      timeout_s: float, *, logging_callback: Any = None,
                      message_handler: Any = None):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    command = list(config.get("command") or [])
    if not command:
        raise McpClientError("mcp_bad_config", "local 服务器缺少 command", server=server_id)
    environment = config.get("environment")
    params = StdioServerParameters(
        command=command[0],
        args=command[1:],
        env=dict(environment) if isinstance(environment, dict) and environment else None,
    )
    # 丢弃服务端 stderr（保密卫生；SDK 仍管理子进程生命周期）。
    # 注意：Windows 下 SDK 会把 errlog 作为子进程 stderr 句柄，必须是有 fileno() 的真实文件；
    # os.devnull 句柄随 stack 生命周期关闭。
    errlog = stack.enter_context(open(os.devnull, "w", encoding="utf-8", errors="replace"))
    read, write = await stack.enter_async_context(stdio_client(params, errlog=errlog))
    kwargs: dict = {}
    if logging_callback is not None:
        kwargs["logging_callback"] = logging_callback
    if message_handler is not None:
        kwargs["message_handler"] = message_handler
    session = await stack.enter_async_context(ClientSession(read, write, **kwargs))
    await _initialize(session, timeout_s, server_id)
    return session


def _loopback_host(url: str) -> bool:
    try:
        host = (urlsplit(url).hostname or "").lower()
    except Exception:  # noqa: BLE001
        return False
    return host in ("127.0.0.1", "localhost", "::1") or host.startswith("127.")


def _http_client_factory(url: str):
    """为 remote 传输构造 httpx 客户端工厂。

    loopback 地址**不读取系统/环境代理**（本机安全代理会把 127.0.0.1 转出 502）；
    真正的远端地址保留 ``trust_env``，以便沿用既有出网代理配置。
    """
    loopback = _loopback_host(url)

    def factory(headers=None, timeout=None, auth=None):
        import httpx
        kwargs: dict = {"follow_redirects": True, "trust_env": not loopback}
        if timeout is not None:
            kwargs["timeout"] = timeout
        if headers is not None:
            kwargs["headers"] = headers
        if auth is not None:
            kwargs["auth"] = auth
        return httpx.AsyncClient(**kwargs)

    return factory


async def _open_remote_once(stack: AsyncExitStack, server_id: str, config: dict,
                            timeout_s: float, mode: str, *, logging_callback: Any = None,
                            message_handler: Any = None):
    from mcp import ClientSession

    url = config.get("url")
    headers = config.get("headers")
    headers = dict(headers) if isinstance(headers, dict) and headers else None
    factory = _http_client_factory(str(url or ""))
    if mode == "streamable":
        from mcp.client.streamable_http import streamablehttp_client
        streams = await stack.enter_async_context(
            streamablehttp_client(url, headers=headers, timeout=timeout_s,
                                  httpx_client_factory=factory))
        read, write = streams[0], streams[1]
    else:
        from mcp.client.sse import sse_client
        streams = await stack.enter_async_context(
            sse_client(url, headers=headers, timeout=timeout_s,
                       httpx_client_factory=factory))
        read, write = streams[0], streams[1]
    kwargs: dict = {}
    if logging_callback is not None:
        kwargs["logging_callback"] = logging_callback
    if message_handler is not None:
        kwargs["message_handler"] = message_handler
    session = await stack.enter_async_context(ClientSession(read, write, **kwargs))
    await _initialize(session, timeout_s, server_id)
    return session


async def _close_quietly(stack: AsyncExitStack) -> None:
    try:
        await stack.aclose()
    except Exception:  # noqa: BLE001 - 清理失败不得上抛
        pass


async def _open_remote(stack: AsyncExitStack, server_id: str, config: dict,
                       timeout_s: float, *, logging_callback: Any = None,
                       message_handler: Any = None):
    last: McpClientError | None = None
    for mode in ("streamable", "sse"):
        attempt = AsyncExitStack()
        try:
            session = await _open_remote_once(
                attempt, server_id, config, timeout_s, mode,
                logging_callback=logging_callback, message_handler=message_handler)
        except McpClientError as exc:
            last = exc
            await _close_quietly(attempt)
            continue
        except Exception as exc:  # noqa: BLE001
            last = McpClientError(
                "mcp_connect_failed",
                f"{mode} 连接失败: {type(exc).__name__}: {exc}", server=server_id)
            await _close_quietly(attempt)
            continue
        # 成功：把 attempt stack 的关闭挂到外层 stack 上。
        stack.push_async_callback(_close_quietly, attempt)
        return session
    raise last or McpClientError("mcp_connect_failed", "remote 连接失败", server=server_id)


@asynccontextmanager
async def open_client(server_id: str, config: dict, *, logging_callback: Any = None,
                      message_handler: Any = None):
    """打开并初始化一个 MCP 客户端会话（上下文退出时回收传输/进程）。

    ``logging_callback`` / ``message_handler`` 由 hub 注入，用于接收服务端通知
    （logging / tools_list_changed / resources_updated 等）。
    """
    _require_sdk()
    timeout_s = connect_timeout_s(config)
    outer = AsyncExitStack()
    try:
        kind = config.get("type")
        if kind == "local":
            session = await _open_local(
                outer, server_id, config, timeout_s,
                logging_callback=logging_callback, message_handler=message_handler)
        elif kind == "remote":
            session = await _open_remote(
                outer, server_id, config, timeout_s,
                logging_callback=logging_callback, message_handler=message_handler)
        else:
            raise McpClientError(
                "mcp_bad_config", f"未知服务器类型 {kind!r}", server=server_id)
        yield session
    finally:
        await _close_quietly(outer)


def _tool_dict(tool: Any) -> dict:
    schema = getattr(tool, "inputSchema", None)
    if not isinstance(schema, dict) or not schema:
        schema = {"type": "object", "properties": {}}
    elif schema.get("type") != "object":
        schema = {"type": "object", "properties": schema.get("properties") or {}}
    return {
        "name": getattr(tool, "name", ""),
        "description": getattr(tool, "description", None) or "",
        "inputSchema": schema,
    }


async def list_tools(session: Any, timeout_s: float) -> list[dict]:
    """``tools/list``（处理 ``nextCursor`` 分页），返回归一化工具清单。"""
    tools: list[dict] = []
    cursor: str | None = None
    for _ in range(_MAX_TOOL_PAGES):
        try:
            result = await asyncio.wait_for(session.list_tools(cursor=cursor), timeout_s)
        except asyncio.TimeoutError as exc:
            raise McpClientError(
                "mcp_timeout", f"tools/list 超时（{timeout_s:.1f}s）") from exc
        except McpClientError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise McpClientError(
                "mcp_list_failed", f"tools/list 失败: {type(exc).__name__}: {exc}") from exc
        for tool in getattr(result, "tools", None) or []:
            tools.append(_tool_dict(tool))
        cursor = getattr(result, "nextCursor", None)
        if not cursor:
            break
    return tools


async def call_tool(session: Any, name: str, arguments: dict | None,
                    timeout_s: float, *, progress_callback: Any = None) -> Any:
    """``tools/call``，带代码级 progress 感知 watchdog（AGENTS §4.16）。

    - ``progress_callback(progress, total, message)`` 每收到一次进度即续期 deadline；
      progress 回调异常被吞掉，不影响主调用（进度不得把结果搞乱）。
    - 自上次活动（起始或最近一次 progress）超过 ``timeout_s`` 即取消并抛 ``mcp_timeout``；
      这使长调用只要持续产生进度就不会被误杀，同时保证无进展时一定收敛。
    - 底层 ``session.call_tool`` 不再叠加固定 read_timeout（会误杀带进度的长调用），
      由本 watchdog 统一兜底。
    """
    loop = asyncio.get_running_loop()
    last_activity = {"t": loop.time()}

    async def _progress(progress: Any, total: Any, message: Any) -> None:
        last_activity["t"] = loop.time()
        if progress_callback is None:
            return
        try:
            result = progress_callback(progress, total, message)
            if asyncio.iscoroutine(result):
                await result
        except Exception:  # noqa: BLE001 - 进度回调异常不得影响主调用
            pass

    async def _run() -> Any:
        return await session.call_tool(name, arguments or {},
                                       progress_callback=_progress)

    task = asyncio.ensure_future(_run())
    try:
        while True:
            remaining_budget = timeout_s - (loop.time() - last_activity["t"])
            wait_for = 0.1 if remaining_budget > 0.1 else max(0.0, remaining_budget)
            done, _ = await asyncio.wait({task}, timeout=wait_for)
            if task in done:
                break
            if loop.time() - last_activity["t"] > timeout_s:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                raise McpClientError(
                    "mcp_timeout",
                    f"tools/call {name!r} 超时（{timeout_s:.1f}s 无进展）")
        return task.result()
    except McpClientError:
        raise
    except asyncio.CancelledError:
        # 外部取消（父会话 halt 等）：清理子任务后原样上抛，不伪装成 mcp_timeout。
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        raise
    except Exception as exc:  # noqa: BLE001
        if _is_timeout_exc(exc):
            raise McpClientError(
                "mcp_timeout", f"tools/call {name!r} 超时（{timeout_s:.1f}s）") from exc
        raise McpClientError(
            "mcp_tool_error",
            f"tools/call {name!r} 失败: {type(exc).__name__}: {exc}") from exc


def _is_timeout_exc(exc: BaseException) -> bool:
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return True
    name = type(exc).__name__.lower()
    if "timeout" in name:
        return True
    err = getattr(exc, "error", None)
    return getattr(err, "code", None) == 408


def _model_dump(item: Any) -> Any:
    """JSON 模式序列化（AnyUrl/Uri 安全）；失败退回 ``default=str`` 兜底。"""
    if isinstance(item, (dict, list, str, int, float, bool)) or item is None:
        return item
    dump = getattr(item, "model_dump", None)
    if callable(dump):
        try:
            return dump(mode="json", by_alias=True, exclude_none=True)
        except Exception:  # noqa: BLE001 - 非标准 pydantic 值：退回 str
            try:
                return _json_safe(dump(by_alias=True, exclude_none=True))
            except Exception:  # noqa: BLE001
                return str(item)
    return _json_safe(item)


def _json_safe(value: Any) -> Any:
    """把任意值投影为可 JSON 序列化结构（unknown → ``str`` 兜底）。"""
    try:
        return json.loads(json.dumps(value, ensure_ascii=False, default=str))
    except Exception:  # noqa: BLE001
        return str(value)


def result_payload(result: Any) -> dict:
    """把 ``CallToolResult`` 归一化为 ``{content, structuredContent, isError}``。

    content 项为 JSON 安全 dict（AnyUrl 已转 str）；structuredContent 亦 JSON 安全。
    """
    content = [_model_dump(item) for item in (getattr(result, "content", None) or [])]
    structured = getattr(result, "structuredContent", None)
    if structured is not None:
        structured = _json_safe(structured)
    return {
        "content": content,
        "structuredContent": structured,
        "isError": bool(getattr(result, "isError", False)),
    }


def content_summary(content: list) -> str:
    """从 content 列表提取可读文本（优先 text 项），否则返回 JSON 序列化。"""
    texts: list[str] = []
    for item in content or []:
        if isinstance(item, dict) and isinstance(item.get("text"), str):
            texts.append(item["text"])
    if texts:
        return "\n".join(texts)
    try:
        return json.dumps(content, ensure_ascii=False, default=str)
    except Exception:  # noqa: BLE001
        return str(content)


# ---------------------------------------------------------------------------
# 内容归一化 + artifact store（spec-v2 §2.1 / §2.2）
# ---------------------------------------------------------------------------

def truncate_text(text: str, limit: int) -> tuple[str, bool]:
    """按 UTF-8 字节上限截断；返回 (text, truncated)。"""
    if not isinstance(text, str):
        text = str(text)
    raw = text.encode("utf-8", errors="replace")
    if len(raw) <= limit:
        return text, False
    cut = raw[: max(0, limit)]
    while cut:
        try:
            decoded = cut.decode("utf-8")
            break
        except UnicodeDecodeError:
            cut = cut[:-1]
    else:
        decoded = ""
    return decoded, True


def compact_json(value: Any, limit: int = MAX_TEXT_TOTAL_BYTES) -> str:
    """紧凑 JSON 文本；JSON 化后按字节上限截断（附截断标记）。"""
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)
    except Exception:  # noqa: BLE001
        text = str(value)
    text, truncated = truncate_text(text, limit)
    if truncated:
        text += _TRUNCATE_MARK
    return text


def _ext_for_mime(mime: str) -> str:
    mime = (mime or "").split(";", 1)[0].strip().lower()
    override = _EXT_OVERRIDES.get(mime)
    if override:
        return override
    ext = mimetypes.guess_extension(mime) if mime else None
    if not ext:
        return ".bin"
    # mimetypes 可能返回 '.jpe' 等冷门扩展；统一清洗为安全字符集。
    ext = re.sub(r"[^A-Za-z0-9.]", "", ext) or ".bin"
    if not ext.startswith("."):
        ext = "." + ext
    return ext


class ArtifactStore:
    """MCP artifact 落盘 + id→路径映射（hub 持有；线程安全）。

    目录：``<repo_root>/.eureka/mcp_artifacts/<server>/<sha256[:16]>.<ext>``；
    原子写（temp + ``os.replace``）；单文件 ≤ ``max_bytes``；``get`` 只按 id 查，
    不列目录、拒绝路径穿越。``clear`` 仅清映射，不删文件（``hub.stop()`` 语义）。
    """

    def __init__(self, repo_root: str, *, max_bytes: int = MAX_ARTIFACT_BYTES) -> None:
        self.repo_root = repo_root
        explicit = str(os.environ.get("EUREKA_MCP_ARTIFACTS_DIR") or "").strip()
        user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
        if explicit:
            self.root = os.path.abspath(os.path.expanduser(explicit))
        elif user_data:
            self.root = os.path.join(
                os.path.abspath(os.path.expanduser(user_data)), "mcp_artifacts")
        else:
            self.root = os.path.join(repo_root, ".eureka", "mcp_artifacts")
        self.max_bytes = int(max_bytes)
        self._index: dict[str, dict] = {}
        self._lock = threading.Lock()

    def _server_dir(self, server: str) -> str:
        safe = _SAFE_COMPONENT_RE.sub("_", str(server or "unknown")) or "unknown"
        return os.path.join(self.root, safe)

    def store(self, data: bytes, mime_type: str, *, server: str) -> dict:
        """落盘并返回 ``{id, path, mimeType, bytes, sha256}``；超限抛 ``ValueError``。"""
        if not isinstance(data, (bytes, bytearray)):
            data = bytes(data or b"")
        size = len(data)
        if size > self.max_bytes:
            raise ValueError(f"artifact_too_large: {size}B > {self.max_bytes}B")
        sha = hashlib.sha256(data).hexdigest()
        base_id = sha[:16]
        ext = _ext_for_mime(mime_type)
        server_dir = self._server_dir(server)
        os.makedirs(server_dir, exist_ok=True)
        with self._lock:
            art_id = base_id
            existing = self._index.get(art_id)
            if existing is not None and existing["sha256"] != sha:
                art_id = f"{_SAFE_COMPONENT_RE.sub('_', str(server or 's'))}_{base_id}"
            path = os.path.join(server_dir, art_id + ext)
            if not os.path.exists(path):
                self._atomic_write(path, data)
            meta = {
                "id": art_id,
                "path": path,
                "mimeType": mime_type or "application/octet-stream",
                "bytes": size,
                "sha256": sha,
            }
            self._index[art_id] = meta
            return dict(meta)

    def _atomic_write(self, path: str, data: bytes) -> None:
        directory = os.path.dirname(path)
        fd, tmp_path = tempfile.mkstemp(prefix=".art-", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                try:
                    os.fsync(handle.fileno())
                except OSError:
                    pass
            os.replace(tmp_path, path)
        except BaseException:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except OSError:
                pass
            raise

    def get(self, art_id: str) -> dict | None:
        if not isinstance(art_id, str) or not _ARTIFACT_ID_RE.match(art_id):
            return None
        with self._lock:
            meta = self._index.get(art_id)
            return dict(meta) if meta else None

    def lookup(self, art_id: str) -> tuple[str, str] | None:
        """返回 (abs_path, mimeType)；路径必须位于 artifact 根内（防穿越）。"""
        meta = self.get(art_id)
        if not meta:
            return None
        path = meta.get("path") or ""
        try:
            root_real = os.path.realpath(self.root)
            path_real = os.path.realpath(path)
        except OSError:
            return None
        if not (path_real == root_real
                or path_real.startswith(root_real + os.sep)):
            return None
        if not os.path.isfile(path_real):
            return None
        return path_real, meta.get("mimeType") or "application/octet-stream"

    def count(self) -> int:
        with self._lock:
            return len(self._index)

    def clear(self) -> None:
        """清空 id→路径映射（不删除已落盘文件；``hub.stop()`` 用）。"""
        with self._lock:
            self._index.clear()


def _norm_resource_uri(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def normalize_content(content: Any, server: str, tool: str, *,
                      artifact_store: "ArtifactStore | None" = None) -> dict:
    """把 ``CallToolResult.content`` 归一化为模型安全文本 + attachments + mcp items。

    返回 ``{content, attachments, mcp_content, annotations}``：
    - ``content``：模型可见摘要（text 保留；image/audio/blob 仅 artifact 标记；resource 摘要）；
      单条 / 总长 ≤ 64KB，超限截断标记。
    - ``attachments``：``{kind, id, path, mimeType, bytes, sha256}``（供 UI 预览）。
    - ``mcp_content``：归一化 content 项（image/audio/blob 不含 base64）。
    - ``annotations``：content 项 annotations 汇总（不阻塞 text）。
    """
    items = content or []
    norm_items: list[dict] = []
    attachments: list[dict] = []
    text_parts: list[str] = []
    annotations: list[Any] = []

    def _store_blob(raw: bytes, mime: str, kind: str) -> dict | None:
        if artifact_store is None:
            return None
        try:
            meta = artifact_store.store(raw, mime, server=server)
        except ValueError:
            return None
        attachments.append({
            "kind": kind,
            "id": meta["id"],
            "path": meta["path"],
            "mimeType": meta["mimeType"],
            "bytes": meta["bytes"],
            "sha256": meta["sha256"],
        })
        return meta

    for raw_item in items:
        item = _model_dump(raw_item)
        if not isinstance(item, dict):
            text_parts.append(compact_json(item))
            norm_items.append(item)
            continue
        typ = item.get("type")
        ann = item.get("annotations")
        if ann:
            annotations.append(ann)
        if typ == "text":
            text, truncated = truncate_text(item.get("text") or "", MAX_TEXT_ITEM_BYTES)
            if truncated:
                text += _TRUNCATE_MARK
            text_parts.append(text)
            norm_item = {"type": "text", "text": text}
            if ann:
                norm_item["annotations"] = ann
            norm_items.append(norm_item)
        elif typ in ("image", "audio"):
            mime = item.get("mimeType") or ("image/png" if typ == "image" else "audio/wav")
            data_b64 = item.get("data") or ""
            try:
                raw = base64.b64decode(data_b64, validate=False)
                decoded = True
            except Exception:  # noqa: BLE001
                raw, decoded = b"", False
            label = "image" if typ == "image" else "audio"
            meta = _store_blob(raw, mime, typ) if decoded else None
            if meta is not None:
                norm_item = {"type": typ, "mimeType": meta["mimeType"],
                             "id": meta["id"], "bytes": meta["bytes"],
                             "sha256": meta["sha256"]}
                text_parts.append(
                    f"[{label}: artifact {meta['id']} {meta['mimeType']} {meta['bytes']}B]")
            else:
                size = len(raw) if decoded else len(data_b64)
                norm_item = {"type": typ, "mimeType": mime, "bytes": size, "stored": False}
                reason = "too large" if decoded else "decode failed"
                text_parts.append(f"[{label}: {mime} {size}B not stored ({reason})]")
            if ann:
                norm_item["annotations"] = ann
            norm_items.append(norm_item)
        elif typ == "resource_link":
            uri = _norm_resource_uri(item.get("uri"))
            norm_item = {"type": "resource_link", "uri": uri,
                         "name": item.get("name"),
                         "description": item.get("description"),
                         "mimeType": item.get("mimeType")}
            norm_item = {k: v for k, v in norm_item.items() if v is not None or k == "type"}
            if ann:
                norm_item["annotations"] = ann
            norm_items.append(norm_item)
            text_parts.append(f"[resource: {uri}]")
        elif typ == "resource":
            res = item.get("resource") or {}
            if not isinstance(res, dict):
                res = _model_dump(res) if isinstance(_model_dump(res), dict) else {}
            uri = _norm_resource_uri(res.get("uri"))
            mime = res.get("mimeType") or "application/octet-stream"
            blob = res.get("blob")
            if blob is not None:
                try:
                    raw = base64.b64decode(blob, validate=False)
                    decoded = True
                except Exception:  # noqa: BLE001
                    raw, decoded = b"", False
                meta = _store_blob(raw, mime, "blob") if decoded else None
                if meta is not None:
                    norm_item = {"type": "resource", "uri": uri, "mimeType": meta["mimeType"],
                                 "id": meta["id"], "bytes": meta["bytes"],
                                 "sha256": meta["sha256"]}
                    text_parts.append(f"[blob: artifact {meta['id']}]")
                else:
                    size = len(raw) if decoded else len(str(blob))
                    norm_item = {"type": "resource", "uri": uri, "mimeType": mime,
                                 "bytes": size, "stored": False}
                    text_parts.append(f"[blob: {mime} {size}B not stored]")
            else:
                text, truncated = truncate_text(res.get("text") or "", MAX_TEXT_ITEM_BYTES)
                if truncated:
                    text += _TRUNCATE_MARK
                text_parts.append(text)
                norm_item = {"type": "resource", "uri": uri,
                             "mimeType": res.get("mimeType"), "text": text}
                norm_item = {k: v for k, v in norm_item.items()
                             if v is not None or k in ("type", "text")}
            if ann:
                norm_item["annotations"] = ann
            norm_items.append(norm_item)
        else:
            # 未知项：保留 JSON 安全投影，文本侧追加紧凑 JSON（有界）。
            norm_items.append(item)
            text_parts.append(compact_json(item))

    summary = "\n".join(part for part in text_parts if part)
    summary, truncated = truncate_text(summary, MAX_TEXT_TOTAL_BYTES)
    if truncated:
        summary += _TRUNCATE_MARK
    return {
        "content": summary,
        "attachments": attachments,
        "mcp_content": norm_items,
        "annotations": annotations,
    }


# ---------------------------------------------------------------------------
# resources / prompts（spec-v2 §2.5 · Wave B）
# ---------------------------------------------------------------------------

_META_BAD_ARGUMENTS = "mcp_bad_arguments"


async def _await_typed(coro: Any, timeout_s: float, *, timeout_msg: str,
                       fail_msg: str, fail_code: str) -> Any:
    """统一的超时 / typed 错误包装（语义与 tools 一致）。"""
    try:
        return await asyncio.wait_for(coro, timeout_s)
    except asyncio.TimeoutError as exc:
        raise McpClientError("mcp_timeout", timeout_msg) from exc
    except McpClientError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise McpClientError(
            fail_code, f"{fail_msg}: {type(exc).__name__}: {exc}") from exc


def _field(obj: Any, name: str, default: Any = None) -> Any:
    """兼容 SDK 结果对象与测试用 dict 的字段读取。"""
    if isinstance(obj, dict):
        value = obj.get(name)
        return default if value is None else value
    return getattr(obj, name, default)


def _as_anyurl(uri: str) -> Any:
    """把字符串投影为 ``AnyUrl``（失败退回原字符串，由 SDK 侧再校验）。"""
    try:
        from pydantic import AnyUrl
        return AnyUrl(uri)
    except Exception:  # noqa: BLE001 - pydantic 不可用/非法：退回原串
        return uri


async def list_resources(session: Any, timeout_s: float) -> dict:
    """``resources/list``（``nextCursor`` 分页）+ 尽力 ``resourceTemplates/list``。

    返回 ``{"resources": [...], "templates": [...]}``（项为 JSON 安全 dict）。
    模板拉取失败不阻断主列表（只返回空 templates）。
    """
    resources: list[dict] = []
    cursor: str | None = None
    for _ in range(_MAX_TOOL_PAGES):
        result = await _await_typed(
            session.list_resources(cursor=cursor), timeout_s,
            timeout_msg=f"resources/list 超时（{timeout_s:.1f}s）",
            fail_msg="resources/list 失败", fail_code="mcp_resources_failed")
        for resource in _field(result, "resources") or []:
            resources.append(_model_dump(resource))
        cursor = _field(result, "nextCursor")
        if not cursor:
            break
    templates: list[dict] = []
    lister = getattr(session, "list_resource_templates", None)
    if callable(lister):
        cursor = None
        for _ in range(_MAX_TOOL_PAGES):
            try:
                result = await asyncio.wait_for(lister(cursor=cursor), timeout_s)
            except Exception:  # noqa: BLE001 - 模板非必需，失败即止
                break
            for template in _field(result, "resourceTemplates") or []:
                templates.append(_model_dump(template))
            cursor = _field(result, "nextCursor")
            if not cursor:
                break
    return {"resources": resources, "templates": templates}


async def read_resource(session: Any, uri: str, timeout_s: float, *,
                        artifact_store: "ArtifactStore | None" = None,
                        server: str = "") -> dict:
    """``resources/read``：``text/blob/resource_link`` 归一（blob 落 artifact）。"""
    if not isinstance(uri, str) or not uri.strip():
        raise McpClientError(_META_BAD_ARGUMENTS, "resource uri 不能为空")
    result = await _await_typed(
        session.read_resource(_as_anyurl(uri)), timeout_s,
        timeout_msg=f"resources/read 超时（{timeout_s:.1f}s）",
        fail_msg=f"resources/read {uri!r} 失败", fail_code="mcp_resource_read_failed")
    contents = _field(result, "contents") or []
    # 每个 contents 项包成 EmbeddedResource，复用 K1 归一化（text 保留 / blob 落 artifact）。
    items = [{"type": "resource", "resource": _model_dump(item)} for item in contents]
    normalized = normalize_content(items, server or "mcp", "resource_read",
                                   artifact_store=artifact_store)
    return {
        "content": normalized["content"],
        "attachments": normalized["attachments"],
        "mcp_content": normalized["mcp_content"],
        "annotations": normalized["annotations"],
        "structuredContent": None,
        "isError": False,
        "raw": _json_safe({"contents": [_model_dump(item) for item in contents]}),
    }


async def list_prompts(session: Any, timeout_s: float) -> dict:
    """``prompts/list``（``nextCursor`` 分页），返回 ``{"prompts": [...]}``。"""
    prompts: list[dict] = []
    cursor: str | None = None
    for _ in range(_MAX_TOOL_PAGES):
        result = await _await_typed(
            session.list_prompts(cursor=cursor), timeout_s,
            timeout_msg=f"prompts/list 超时（{timeout_s:.1f}s）",
            fail_msg="prompts/list 失败", fail_code="mcp_prompts_failed")
        for prompt in _field(result, "prompts") or []:
            prompts.append(_model_dump(prompt))
        cursor = _field(result, "nextCursor")
        if not cursor:
            break
    return {"prompts": prompts}


def _normalize_prompt_messages(messages: Any, server: str, prompt: str,
                               artifact_store: "ArtifactStore | None") -> dict:
    """把 ``GetPromptResult.messages`` 归一为模型安全摘要 + attachments。"""
    norm_items: list[dict] = []
    attachments: list[dict] = []
    annotations: list[Any] = []
    text_parts: list[str] = []
    for message in messages or []:
        dump = _model_dump(message)
        if not isinstance(dump, dict):
            text_parts.append(compact_json(dump))
            continue
        role = dump.get("role") or "user"
        content = dump.get("content")
        content_items = content if isinstance(content, list) else [content]
        normalized = normalize_content(content_items, server, prompt,
                                       artifact_store=artifact_store)
        if normalized["content"]:
            text_parts.append(f"[{role}] {normalized['content']}")
        for item in normalized["mcp_content"]:
            if isinstance(item, dict):
                item = dict(item)
                item.setdefault("role", role)
            norm_items.append(item)
        attachments.extend(normalized["attachments"])
        annotations.extend(normalized["annotations"])
    summary, truncated = truncate_text("\n".join(text_parts), MAX_TEXT_TOTAL_BYTES)
    if truncated:
        summary += _TRUNCATE_MARK
    return {
        "content": summary,
        "attachments": attachments,
        "mcp_content": norm_items,
        "annotations": annotations,
    }


async def get_prompt(session: Any, name: str, arguments: dict | None,
                     timeout_s: float, *,
                     artifact_store: "ArtifactStore | None" = None,
                     server: str = "") -> dict:
    """``prompts/get``：``messages`` 归一（text/image/resource 安全化）。"""
    if not isinstance(name, str) or not name.strip():
        raise McpClientError(_META_BAD_ARGUMENTS, "prompt name 不能为空")
    args: dict[str, str] = {}
    if isinstance(arguments, dict):
        for key, value in arguments.items():
            args[str(key)] = value if isinstance(value, str) else str(value)
    result = await _await_typed(
        session.get_prompt(name, args or None), timeout_s,
        timeout_msg=f"prompts/get 超时（{timeout_s:.1f}s）",
        fail_msg=f"prompts/get {name!r} 失败", fail_code="mcp_prompt_get_failed")
    messages = _field(result, "messages") or []
    normalized = _normalize_prompt_messages(messages, server or "mcp", name,
                                            artifact_store)
    description = _field(result, "description")
    if description and normalized["content"]:
        normalized["content"] = f"[{description}]\n{normalized['content']}"
    return {
        "content": normalized["content"],
        "attachments": normalized["attachments"],
        "mcp_content": normalized["mcp_content"],
        "annotations": normalized["annotations"],
        "structuredContent": None,
        "isError": False,
        "description": description,
        "raw": _json_safe({
            "description": description,
            "messages": [_model_dump(message) for message in messages],
        }),
    }
