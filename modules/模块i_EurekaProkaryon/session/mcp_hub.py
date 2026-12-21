"""MCP Hub（内核原生 MCP 能力 K1）。

主进程内单例：独立线程 + asyncio event loop 持久运行；持有每个 ``enabled`` server 的
``ClientSession``；状态聚合（disabled/connecting/connected/error）；工具清单缓存
（TTL 30s，可强制刷新）；配置 apply/reload/test；内部 HTTP 服务（127.0.0.1 临时端口，
``ThreadingHTTPServer``）。

内部 HTTP 端点：
- ``GET /snapshot``
- ``GET /tools``（``?force=1`` 强制刷新）
- ``POST /call`` ``{name, arguments}``
- ``PUT /config``（整文件替换：校验 + 原子写 + apply）
- ``POST /reload``（读文件 + apply）
- ``POST /test``（单个 server 配置：临时连接、list_tools、用完即关）

Hub 失败不阻塞内核启动（由 server.py 捕获）；``EUREKA_MCP_DISABLE`` 时整功能关闭。
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import threading
import time
from collections import deque
from contextlib import AsyncExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

import mcp_client
import mcp_config

_SCHEMA_VERSION = mcp_config.SCHEMA_VERSION
_COMPONENT_RE = re.compile(r"[^A-Za-z0-9_-]")
_DISABLE_ENV = "EUREKA_MCP_DISABLE"
_HUB_URL_ENV = "EUREKA_MCP_HUB_URL"
_TRUTHY = ("1", "true", "yes", "on")
_MAX_LOG_ENTRIES = 200


def mcp_disabled(env: dict | None = None) -> bool:
    source = os.environ if env is None else env
    raw = source.get(_DISABLE_ENV)
    return isinstance(raw, str) and raw.strip().lower() in _TRUTHY


def _sanitize_component(value: str) -> str:
    return _COMPONENT_RE.sub("_", str(value or ""))


def _make_tool_name(server_id: str, tool_name: str) -> str:
    base = f"mcp__{_sanitize_component(server_id)}__{_sanitize_component(tool_name)}"
    if len(base) > 64:
        digest = hashlib.sha1(base.encode("utf-8")).hexdigest()[:8]
        base = base[:64 - 9] + "_" + digest
    return base


# Wave B（spec-v2 §2.5）：按 capability 注入的 resources/prompts meta-tools。
_META_SPECS: dict[str, tuple[str, dict]] = {
    "resources_list": (
        "List MCP resources exposed by this server (optionally includes templates).",
        {"type": "object", "properties": {}}),
    "resource_read": (
        "Read a single MCP resource by uri; text is returned inline, binary blobs "
        "are stored as artifacts.",
        {"type": "object",
         "properties": {"uri": {"type": "string", "description": "Resource uri"}},
         "required": ["uri"]}),
    "prompts_list": (
        "List MCP prompts exposed by this server.",
        {"type": "object", "properties": {}}),
    "prompt_get": (
        "Get a rendered MCP prompt by name with string arguments.",
        {"type": "object",
         "properties": {
             "name": {"type": "string", "description": "Prompt name"},
             "arguments": {"type": "object",
                           "additionalProperties": {"type": "string"},
                           "description": "Prompt arguments"},
         },
         "required": ["name"]}),
}
_RESOURCE_META = ("resources_list", "resource_read")
_PROMPT_META = ("prompts_list", "prompt_get")


def _server_capabilities(session: Any) -> dict:
    """从 ``ClientSession.get_server_capabilities()`` 提取 resources/prompts 标志。"""
    caps = None
    getter = getattr(session, "get_server_capabilities", None)
    if callable(getter):
        try:
            caps = getter()
        except Exception:  # noqa: BLE001 - 能力读取失败按无能力处理
            caps = None
    if caps is None:
        return {"resources": False, "prompts": False}
    return {
        "resources": getattr(caps, "resources", None) is not None,
        "prompts": getattr(caps, "prompts", None) is not None,
    }


def _meta_tool_name(server_id: str, logical: str, used: dict) -> str:
    """meta-tool 命名：与真实工具/其它 meta 冲突时追加 ``__2`` / ``__3``。"""
    base = _make_tool_name(server_id, logical)
    suffix = 2
    name = base
    while name in used:
        tail = f"__{suffix}"
        name = base[: max(0, 64 - len(tail))] + tail
        suffix += 1
    return name


def _parse_server_route(path: str) -> tuple[str, str] | None:
    """解析内部端点：``/servers/<id>/resources[/read]`` / ``prompts[/get]``。"""
    if not path.startswith("/servers/"):
        return None
    parts = path[len("/servers/"):].split("/")
    if len(parts) == 2 and parts[1] in ("resources", "prompts"):
        return unquote(parts[0]), parts[1]
    if (len(parts) == 3 and parts[1] in ("resources", "prompts")
            and parts[2] in ("read", "get")):
        return unquote(parts[0]), parts[1] + "/" + parts[2]
    return None


def _agent_allowed(runtime: "_ServerRuntime", agent: str | None) -> bool:
    """``allowedAgents`` 过滤：缺省 ``[]`` = 全允许；显式列表仅放行列表内 agent。"""
    allowed = runtime.config.get("allowedAgents") or []
    if not isinstance(allowed, list) or not allowed:
        return True
    if not isinstance(agent, str) or not agent.strip():
        return False
    return agent.strip() in {str(item) for item in allowed}


class _ServerRuntime:
    """单个 server 的运行时状态（仅在其所属 loop 线程内变更）。"""

    def __init__(self, server_id: str, config: dict) -> None:
        self.id = server_id
        self.config = dict(config)
        self.state = "disabled"
        self.error: str | None = None
        self.session = None
        self.stack: AsyncExitStack | None = None
        self.tools: list[dict] = []
        self.lock: asyncio.Lock | None = None
        # v2：通知 / 进度 / 缓存失效
        self.logs: deque = deque(maxlen=_MAX_LOG_ENTRIES)
        self.last_progress: dict | None = None
        self.tools_dirty = False
        self.refresh_task: asyncio.Future | None = None
        # Wave B 扩展点：服务端 initialize capabilities（resources/prompts）缓存于此，
        # 供按 capability 注入 meta 工具（resources_list/resource_read/prompts_list/prompt_get）。
        self.capabilities: dict = {}


class McpHub:
    def __init__(self, *, repo_root: str, config_path: str | None = None,
                 tool_cache_ttl: float = 30.0) -> None:
        self.repo_root = repo_root
        self.config_path = config_path or mcp_config.resolve_config_path(repo_root)
        self._cache_ttl = max(0.0, float(tool_cache_ttl))
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._servers: dict[str, _ServerRuntime] = {}
        self._tool_index: dict[str, dict] = {}
        self._config: dict = mcp_config.empty_config()
        self._config_error: str | None = None
        self._tools_payload: dict = {"tools": [], "generated_at": 0}
        self._tools_built_at = 0.0
        # Wave B：/tools 按 agent 过滤 → 缓存按 agent 隔离（防跨 agent 串味）。
        self._tools_cache: dict[str, dict] = {}
        self._httpd: ThreadingHTTPServer | None = None
        self._http_thread: threading.Thread | None = None
        self.url: str | None = None
        self._started = False
        self._stopping = False
        # v2：artifact 落盘 + id→路径映射；调用/错误/artifact 计数（诊断只读）。
        self._artifacts = mcp_client.ArtifactStore(repo_root)
        self._counters: dict[str, int] = {"calls": 0, "errors": 0, "artifacts": 0}

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> "McpHub":
        if self._started:
            return self
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._run_loop, name="mcp-hub-loop", daemon=True)
        self._thread.start()
        self._started = True
        try:
            self._submit(self._async_initial_load(), wait=True, timeout=30.0)
        except Exception as exc:  # noqa: BLE001 - 初始加载失败不得阻断内核
            self._config_error = f"初始配置加载失败: {type(exc).__name__}: {exc}"
        self._start_http()
        return self

    def _run_loop(self) -> None:
        assert self._loop is not None
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def stop(self) -> None:
        if self._stopping:
            return
        self._stopping = True
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
            except Exception:  # noqa: BLE001
                pass
            try:
                self._httpd.server_close()
            except Exception:  # noqa: BLE001
                pass
        if self._loop is not None:
            try:
                self._submit(self._async_shutdown(), wait=True, timeout=15.0)
            except Exception:  # noqa: BLE001
                pass
            try:
                self._loop.call_soon_threadsafe(self._loop.stop)
            except Exception:  # noqa: BLE001
                pass
        if self._thread is not None:
            self._thread.join(timeout=5.0)
        try:
            self._artifacts.clear()
        except Exception:  # noqa: BLE001 - 清理映射失败不得上抛
            pass

    def _submit(self, coro, *, wait: bool, timeout: float | None):
        if self._loop is None:
            raise RuntimeError("MCP hub 未启动")
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        if wait:
            return future.result(timeout)
        return future

    # ------------------------------------------------------------------ async core
    async def _async_initial_load(self) -> None:
        try:
            config = mcp_config.load_config(self.config_path)
            self._config_error = None
        except Exception as exc:  # noqa: BLE001 - 配置损坏：空配置 + 记录（不阻断）
            self._config_error = str(exc)
            config = mcp_config.empty_config()
        await self._async_apply(config, wait=False)

    async def _async_apply(self, config: dict, *, wait: bool) -> None:
        config = mcp_config.validate_config(config)
        self._config = config
        desired = config.get("servers", {})
        # 断开被删除的服务器
        for server_id in list(self._servers):
            if server_id not in desired:
                await self._async_close_server(self._servers.pop(server_id))
        tasks: list[asyncio.Future] = []
        for server_id, server_config in desired.items():
            runtime = self._servers.get(server_id)
            if runtime is None:
                runtime = _ServerRuntime(server_id, server_config)
                self._servers[server_id] = runtime
            enabled = bool(server_config.get("enabled"))
            changed = runtime.config != server_config
            if not enabled:
                await self._async_close_server(runtime)
                runtime.config = server_config
                runtime.state = "disabled"
                runtime.error = None
                runtime.tools = []
                runtime.capabilities = {}
                continue
            if not changed and runtime.state in ("connected", "connecting"):
                continue
            await self._async_close_server(runtime)
            runtime.config = server_config
            runtime.state = "connecting"
            runtime.error = None
            runtime.tools = []
            runtime.capabilities = {}
            runtime.lock = asyncio.Lock()
            if wait:
                await self._async_connect(runtime)
            else:
                tasks.append(asyncio.ensure_future(self._async_connect(runtime)))
        if wait and tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._rebuild_tool_index()

    async def _async_connect(self, runtime: _ServerRuntime) -> None:
        stack = AsyncExitStack()
        try:
            session = await stack.enter_async_context(
                mcp_client.open_client(
                    runtime.id, runtime.config,
                    logging_callback=self._make_logging_callback(runtime),
                    message_handler=self._make_message_handler(runtime)))
            timeout_s = mcp_client.connect_timeout_s(runtime.config) + 5.0
            tools = await mcp_client.list_tools(session, timeout_s)
            capabilities = _server_capabilities(session)
        except mcp_client.McpClientError as exc:
            await _close_stack(stack)
            runtime.state = "error"
            runtime.error = f"{exc.code}: {exc.message}"
            runtime.session = None
            runtime.stack = None
            runtime.tools = []
            runtime.capabilities = {}
            self._rebuild_tool_index()
            return
        except Exception as exc:  # noqa: BLE001
            await _close_stack(stack)
            runtime.state = "error"
            runtime.error = f"{type(exc).__name__}: {exc}"
            runtime.session = None
            runtime.stack = None
            runtime.tools = []
            runtime.capabilities = {}
            self._rebuild_tool_index()
            return
        runtime.session = session
        runtime.stack = stack
        runtime.tools = tools
        runtime.capabilities = capabilities
        runtime.state = "connected"
        runtime.error = None
        self._rebuild_tool_index()

    # ------------------------------------------------------------------ notifications
    def _append_log(self, runtime: _ServerRuntime, level: str, message: str,
                    *, source: str | None = None) -> None:
        try:
            entry = {
                "ts": int(time.time() * 1000),
                "level": str(level or "info"),
                "server": runtime.id,
                "message": str(message)[:2000],
            }
            if source:
                entry["source"] = source
            runtime.logs.append(entry)
        except Exception:  # noqa: BLE001 - 日志写入失败不得影响主路径
            pass

    def _make_logging_callback(self, runtime: _ServerRuntime):
        async def _callback(params) -> None:
            try:
                level = getattr(params, "level", "info")
                data = getattr(params, "data", None)
                if isinstance(data, str):
                    message = data
                elif data is None:
                    message = ""
                else:
                    message = mcp_client.compact_json(data, limit=2000)
                self._append_log(runtime, level, message, source="logging")
            except Exception:  # noqa: BLE001 - 回调异常不得影响调用
                pass
        return _callback

    def _make_message_handler(self, runtime: _ServerRuntime):
        try:
            from mcp import types as mcp_types
        except Exception:  # noqa: BLE001 - SDK 缺失时仅记录
            mcp_types = None

        async def _handler(message) -> None:
            try:
                root = getattr(message, "root", message)
                if mcp_types is not None and isinstance(
                        root, mcp_types.ToolListChangedNotification):
                    self._schedule_tool_refresh(runtime)
                    return
                if mcp_types is not None and isinstance(
                        root, mcp_types.ResourceUpdatedNotification):
                    uri = getattr(getattr(root, "params", None), "uri", None)
                    self._append_log(runtime, "info", f"resource updated: {uri}",
                                     source="notification")
                    return
                # Wave B 扩展点：ResourceListChanged / PromptListChanged 通知在此接入
                # （失效 resources/prompts 缓存并重拉）。
                # LoggingMessageNotification 由 logging_callback 处理；progress 由
                # progress_callback 处理；其余通知忽略（不阻塞）。
            except Exception:  # noqa: BLE001 - 回调异常不得影响调用
                pass
        return _handler

    def _make_progress_callback(self, runtime: _ServerRuntime):
        async def _callback(progress, total, message) -> None:
            try:
                runtime.last_progress = {
                    "progress": progress,
                    "total": total,
                    "message": message,
                    "ts": int(time.time() * 1000),
                }
            except Exception:  # noqa: BLE001 - 进度记录失败不得影响结果
                pass
        return _callback

    def _schedule_tool_refresh(self, runtime: _ServerRuntime) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        runtime.tools_dirty = True
        existing = runtime.refresh_task
        if existing is not None and not existing.done():
            return
        runtime.refresh_task = loop.create_task(self._async_refresh_tools(runtime))

    async def _async_refresh_tools(self, runtime: _ServerRuntime) -> None:
        if runtime.state != "connected" or runtime.session is None:
            return
        lock = runtime.lock or asyncio.Lock()
        runtime.lock = lock
        try:
            async with lock:
                if runtime.state != "connected" or runtime.session is None:
                    return
                timeout_s = mcp_client.connect_timeout_s(runtime.config) + 5.0
                tools = await mcp_client.list_tools(runtime.session, timeout_s)
                runtime.tools = tools
                runtime.tools_dirty = False
                self._rebuild_tool_index()
                self._append_log(runtime, "info",
                                 f"tools/list refreshed ({len(tools)} tools)",
                                 source="refresh")
        except Exception as exc:  # noqa: BLE001 - 刷新失败不得上抛
            self._append_log(runtime, "error",
                             f"tools/list refresh failed: {type(exc).__name__}: {exc}",
                             source="refresh")

    async def _async_close_server(self, runtime: _ServerRuntime) -> None:
        stack = runtime.stack
        runtime.stack = None
        runtime.session = None
        runtime.tools = []
        runtime.capabilities = {}
        task = runtime.refresh_task
        runtime.refresh_task = None
        if task is not None and not task.done():
            task.cancel()
        if stack is not None:
            await _close_stack(stack)

    async def _async_shutdown(self) -> None:
        for runtime in list(self._servers.values()):
            await self._async_close_server(runtime)
        self._servers.clear()
        self._tool_index = {}
        self._tools_cache = {}

    async def _async_wait_settled(self, timeout: float) -> bool:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + max(0.0, timeout)
        while True:
            if all(rt.state != "connecting" for rt in self._servers.values()):
                return True
            if loop.time() >= deadline:
                return False
            await asyncio.sleep(0.05)

    # ------------------------------------------------------------------ tool index
    def _rebuild_tool_index(self) -> None:
        index: dict[str, dict] = {}
        used: dict[str, tuple[str, str]] = {}
        for server_id, runtime in self._servers.items():
            for tool in runtime.tools:
                original = str(tool.get("name") or "")
                name = _make_tool_name(server_id, original)
                identity = (server_id, original)
                if name in used and used[name] != identity:
                    digest = hashlib.sha1(
                        f"{server_id}\x00{original}".encode("utf-8")).hexdigest()
                    name = _make_tool_name(server_id, original)[:64 - 9] + "_" + digest[:8]
                    counter = 1
                    while name in used and used[name] != identity:
                        suffix = digest[:7] + str(counter % 10)
                        name = _make_tool_name(server_id, original)[:55] + "_" + suffix
                        counter += 1
                used[name] = identity
                index[name] = {
                    "server": server_id,
                    "tool": original,
                    "kind": "tool",
                    "raw": tool,
                }
        # Wave B：按 capability 注入 resources/prompts meta-tools（命名冲突 __2/__3）。
        for server_id, runtime in self._servers.items():
            if runtime.state != "connected":
                continue
            capabilities = runtime.capabilities or {}
            logicals: list[str] = []
            if capabilities.get("resources"):
                logicals.extend(_RESOURCE_META)
            if capabilities.get("prompts"):
                logicals.extend(_PROMPT_META)
            for logical in logicals:
                description, schema = _META_SPECS[logical]
                name = _meta_tool_name(server_id, logical, used)
                used[name] = (server_id, f"meta:{logical}")
                index[name] = {
                    "server": server_id,
                    "tool": logical,
                    "kind": "meta",
                    "meta": logical,
                    "raw": {"name": name, "description": description,
                            "inputSchema": schema},
                }
        self._tool_index = index
        self._tools_cache = {}

    def _build_tool_specs(self) -> list[dict]:
        specs: list[dict] = []
        for name in sorted(self._tool_index):
            entry = self._tool_index[name]
            raw = entry["raw"]
            description = raw.get("description") or ""
            parameters = raw.get("inputSchema")
            if not isinstance(parameters, dict) or parameters.get("type") != "object":
                parameters = {"type": "object", "properties": {}}
            specs.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": f"[MCP:{entry['server']}] {description}",
                    "parameters": parameters,
                },
            })
        return specs

    def _tools_payload_now(self, agent: str | None = None) -> dict:
        tools = []
        for name in sorted(self._tool_index):
            entry = self._tool_index[name]
            runtime = self._servers.get(entry["server"])
            if runtime is not None and not _agent_allowed(runtime, agent):
                continue
            raw = entry["raw"]
            tools.append({
                "name": name,
                "description": raw.get("description") or "",
                "inputSchema": raw.get("inputSchema") or {"type": "object", "properties": {}},
                "server": entry["server"],
                "originalName": entry["tool"],
                "kind": entry.get("kind", "tool"),
            })
        return {"tools": tools, "generated_at": int(time.time() * 1000)}

    # ------------------------------------------------------------------ snapshots
    async def _async_snapshot(self) -> dict:
        servers = []
        for server_id, runtime in self._servers.items():
            servers.append({
                "id": server_id,
                "type": runtime.config.get("type"),
                "enabled": bool(runtime.config.get("enabled")),
                "config": runtime.config,
                "status": {
                    "state": runtime.state,
                    "error": runtime.error,
                    "tools": [
                        {
                            "name": tool.get("name") or "",
                            "description": tool.get("description") or "",
                            "inputSchema": tool.get("inputSchema")
                            or {"type": "object", "properties": {}},
                        }
                        for tool in runtime.tools
                    ],
                },
            })
        payload = {
            "schema_version": self._config.get("schema_version", _SCHEMA_VERSION),
            "config_path": self.config_path,
            "repo_root": self.repo_root,
            "config": self._config,
            "servers": servers,
        }
        if self._config_error:
            payload["config_error"] = self._config_error
        return payload

    async def _async_diagnostics(self) -> dict:
        """只读诊断快照（不触发新连接；不泄露 headers/env/secret）。"""
        servers = []
        logs: list[dict] = []
        for server_id, runtime in self._servers.items():
            last_progress = runtime.last_progress
            servers.append({
                "id": server_id,
                "state": runtime.state,
                "tools": len(runtime.tools),
                "last_error": runtime.error,
                "last_progress": last_progress,
                "tools_dirty": runtime.tools_dirty,
            })
            logs.extend(list(runtime.logs))
        logs.sort(key=lambda entry: entry.get("ts", 0))
        return {
            "schema_version": self._config.get("schema_version", _SCHEMA_VERSION),
            "enabled": True,
            "config_path": self.config_path,
            "repo_root": self.repo_root,
            "servers": servers,
            "mcp_tools": sorted(self._tool_index),
            "logs": logs[-_MAX_LOG_ENTRIES:],
            "counters": dict(self._counters),
        }

    async def _async_tools_snapshot(self, force: bool, agent: str | None = None) -> dict:
        key = (agent or "").strip()
        now = time.monotonic()
        cached = self._tools_cache.get(key)
        if not force and cached and now - cached["built_at"] < self._cache_ttl:
            return cached["payload"]
        payload = self._tools_payload_now(agent)
        self._tools_cache[key] = {"built_at": now, "payload": payload}
        return payload

    # ------------------------------------------------------------------ calls
    async def _async_call(self, name: str, arguments: dict | None,
                          agent: str | None = None) -> dict:
        entry = self._tool_index.get(name)
        if entry is None:
            self._counters["errors"] = self._counters.get("errors", 0) + 1
            return {"ok": False, "error_code": "mcp_unknown_tool",
                    "error_detail": f"未知 MCP 工具 {name!r}"}
        runtime = self._servers.get(entry["server"])
        if runtime is None or runtime.state != "connected" or runtime.session is None:
            self._counters["errors"] = self._counters.get("errors", 0) + 1
            return {"ok": False, "error_code": "mcp_not_connected",
                    "error_detail": f"服务器 {entry['server']!r} 未连接"}
        if not _agent_allowed(runtime, agent):
            self._counters["errors"] = self._counters.get("errors", 0) + 1
            return {"ok": False, "error_code": "mcp_not_allowed_for_agent",
                    "error_detail": (
                        f"agent {agent!r} 不在服务器 {entry['server']!r} 的 "
                        f"allowedAgents 内")}
        if entry.get("kind") == "meta":
            return await self._async_call_meta(runtime, entry, arguments)
        timeout_s = max(1.0, mcp_client.call_timeout_ms(runtime.config) / 1000.0)
        lock = runtime.lock or asyncio.Lock()
        runtime.lock = lock
        self._counters["calls"] = self._counters.get("calls", 0) + 1
        progress_cb = self._make_progress_callback(runtime)
        async with lock:
            try:
                result = await mcp_client.call_tool(
                    runtime.session, entry["tool"], arguments, timeout_s,
                    progress_callback=progress_cb)
            except mcp_client.McpClientError as exc:
                self._counters["errors"] = self._counters.get("errors", 0) + 1
                code = exc.code if exc.code in (
                    "mcp_timeout", "mcp_not_connected", "mcp_unknown_tool") else "mcp_tool_error"
                return {"ok": False, "error_code": code, "error_detail": exc.message}
        payload = mcp_client.result_payload(result)
        normalized = mcp_client.normalize_content(
            payload["content"], entry["server"], entry["tool"],
            artifact_store=self._artifacts)
        attachments = normalized["attachments"]
        if attachments:
            self._counters["artifacts"] = (
                self._counters.get("artifacts", 0) + len(attachments))
        content_text = normalized["content"]
        structured = payload["structuredContent"]
        if structured is not None:
            structured_text = mcp_client.compact_json(structured)
            if structured_text:
                content_text = (content_text + "\n--- structuredContent ---\n"
                                + structured_text)
                content_text, truncated = mcp_client.truncate_text(
                    content_text, mcp_client.MAX_TEXT_TOTAL_BYTES)
                if truncated:
                    content_text += mcp_client._TRUNCATE_MARK
        mcp_meta = {
            "server": entry["server"],
            "tool": entry["tool"],
            "content": normalized["mcp_content"],
            "annotations": normalized["annotations"],
            "structuredContent": structured,
            "isError": payload["isError"],
        }
        if payload["isError"]:
            self._counters["errors"] = self._counters.get("errors", 0) + 1
            return {"ok": False, "error_code": "mcp_tool_error",
                    "error_detail": "MCP 工具返回 isError",
                    "content": content_text, "attachments": attachments,
                    "mcp": mcp_meta}
        return {"ok": True,
                "content": content_text,
                "attachments": attachments,
                "mcp": mcp_meta}

    async def _async_call_meta(self, runtime: _ServerRuntime, entry: dict,
                               arguments: dict | None) -> dict:
        """meta-tool（resources/prompts）分派：结果归一化为 ``/call`` 同形结构。"""
        logical = entry.get("meta") or ""
        args = arguments if isinstance(arguments, dict) else {}
        timeout_s = max(1.0, mcp_client.call_timeout_ms(runtime.config) / 1000.0)
        lock = runtime.lock or asyncio.Lock()
        runtime.lock = lock
        self._counters["calls"] = self._counters.get("calls", 0) + 1
        async with lock:
            try:
                if runtime.state != "connected" or runtime.session is None:
                    raise mcp_client.McpClientError(
                        "mcp_not_connected", f"服务器 {runtime.id!r} 未连接")
                if logical == "resources_list":
                    data = await mcp_client.list_resources(runtime.session, timeout_s)
                    content = mcp_client.compact_json(
                        {"resources": data["resources"], "templates": data["templates"]})
                    norm = {"attachments": [], "mcp_content": [], "annotations": []}
                elif logical == "resource_read":
                    data = await mcp_client.read_resource(
                        runtime.session, str(args.get("uri") or ""), timeout_s,
                        artifact_store=self._artifacts, server=runtime.id)
                    content = data["content"]
                    norm = data
                elif logical == "prompts_list":
                    data = await mcp_client.list_prompts(runtime.session, timeout_s)
                    content = mcp_client.compact_json({"prompts": data["prompts"]})
                    norm = {"attachments": [], "mcp_content": [], "annotations": []}
                elif logical == "prompt_get":
                    data = await mcp_client.get_prompt(
                        runtime.session, str(args.get("name") or ""),
                        args.get("arguments"), timeout_s,
                        artifact_store=self._artifacts, server=runtime.id)
                    content = data["content"]
                    norm = data
                else:
                    raise mcp_client.McpClientError(
                        "mcp_unknown_tool", f"未知 meta-tool {logical!r}")
            except mcp_client.McpClientError as exc:
                self._counters["errors"] = self._counters.get("errors", 0) + 1
                allowed = (
                    "mcp_timeout", "mcp_not_connected", "mcp_unknown_tool",
                    "mcp_bad_arguments", "mcp_resources_failed",
                    "mcp_resource_read_failed", "mcp_prompts_failed",
                    "mcp_prompt_get_failed")
                code = exc.code if exc.code in allowed else "mcp_tool_error"
                return {"ok": False, "error_code": code, "error_detail": exc.message}
        attachments = norm.get("attachments") or []
        if attachments:
            self._counters["artifacts"] = (
                self._counters.get("artifacts", 0) + len(attachments))
        mcp_meta = {
            "server": runtime.id,
            "tool": logical,
            "content": norm.get("mcp_content") or [],
            "annotations": norm.get("annotations") or [],
            "structuredContent": None,
            "isError": False,
        }
        return {"ok": True, "content": content,
                "attachments": attachments, "mcp": mcp_meta}

    # ------------------------------------------------------------------ resources/prompts endpoints
    async def _async_server_resources(self, server_id: str) -> tuple[int, dict]:
        runtime = self._servers.get(server_id)
        if runtime is None or runtime.state != "connected" or runtime.session is None:
            return 404, {"error": {
                "code": "mcp_server_not_connected",
                "message": f"服务器 {server_id!r} 不存在或未连接"}}
        if not (runtime.capabilities or {}).get("resources"):
            return 409, {"error": {
                "code": "mcp_capability_missing",
                "message": f"服务器 {server_id!r} 未声明 resources capability"}}
        timeout_s = max(1.0, mcp_client.call_timeout_ms(runtime.config) / 1000.0)
        lock = runtime.lock or asyncio.Lock()
        runtime.lock = lock
        try:
            async with lock:
                data = await mcp_client.list_resources(runtime.session, timeout_s)
        except mcp_client.McpClientError as exc:
            return 502, {"error": {"code": exc.code, "message": exc.message}}
        return 200, {"resources": data["resources"], "templates": data["templates"],
                     "capabilities": dict(runtime.capabilities)}

    async def _async_read_resource(self, server_id: str, uri: str) -> tuple[int, dict]:
        runtime = self._servers.get(server_id)
        if runtime is None or runtime.state != "connected" or runtime.session is None:
            return 404, {"error": {
                "code": "mcp_server_not_connected",
                "message": f"服务器 {server_id!r} 不存在或未连接"}}
        if not (runtime.capabilities or {}).get("resources"):
            return 409, {"error": {
                "code": "mcp_capability_missing",
                "message": f"服务器 {server_id!r} 未声明 resources capability"}}
        if not isinstance(uri, str) or not uri.strip():
            return 400, {"error": {
                "code": "mcp_bad_arguments", "message": "uri 不能为空"}}
        timeout_s = max(1.0, mcp_client.call_timeout_ms(runtime.config) / 1000.0)
        lock = runtime.lock or asyncio.Lock()
        runtime.lock = lock
        try:
            async with lock:
                data = await mcp_client.read_resource(
                    runtime.session, uri, timeout_s,
                    artifact_store=self._artifacts, server=runtime.id)
        except mcp_client.McpClientError as exc:
            code = exc.code if exc.code == "mcp_bad_arguments" else "mcp_resource_read_failed"
            status = 400 if code == "mcp_bad_arguments" else 502
            return status, {"error": {"code": code, "message": exc.message}}
        return 200, {
            "ok": True, "content": data["content"],
            "attachments": data["attachments"],
            "mcp": {
                "server": runtime.id,
                "tool": "resource_read",
                "content": data["mcp_content"],
                "annotations": data["annotations"],
                "structuredContent": None,
                "isError": False,
            },
        }

    async def _async_server_prompts(self, server_id: str) -> tuple[int, dict]:
        runtime = self._servers.get(server_id)
        if runtime is None or runtime.state != "connected" or runtime.session is None:
            return 404, {"error": {
                "code": "mcp_server_not_connected",
                "message": f"服务器 {server_id!r} 不存在或未连接"}}
        if not (runtime.capabilities or {}).get("prompts"):
            return 409, {"error": {
                "code": "mcp_capability_missing",
                "message": f"服务器 {server_id!r} 未声明 prompts capability"}}
        timeout_s = max(1.0, mcp_client.call_timeout_ms(runtime.config) / 1000.0)
        lock = runtime.lock or asyncio.Lock()
        runtime.lock = lock
        try:
            async with lock:
                data = await mcp_client.list_prompts(runtime.session, timeout_s)
        except mcp_client.McpClientError as exc:
            return 502, {"error": {"code": exc.code, "message": exc.message}}
        return 200, {"prompts": data["prompts"],
                     "capabilities": dict(runtime.capabilities)}

    async def _async_get_prompt(self, server_id: str, name: str,
                                arguments: dict | None) -> tuple[int, dict]:
        runtime = self._servers.get(server_id)
        if runtime is None or runtime.state != "connected" or runtime.session is None:
            return 404, {"error": {
                "code": "mcp_server_not_connected",
                "message": f"服务器 {server_id!r} 不存在或未连接"}}
        if not (runtime.capabilities or {}).get("prompts"):
            return 409, {"error": {
                "code": "mcp_capability_missing",
                "message": f"服务器 {server_id!r} 未声明 prompts capability"}}
        if not isinstance(name, str) or not name.strip():
            return 400, {"error": {
                "code": "mcp_bad_arguments", "message": "name 不能为空"}}
        timeout_s = max(1.0, mcp_client.call_timeout_ms(runtime.config) / 1000.0)
        lock = runtime.lock or asyncio.Lock()
        runtime.lock = lock
        try:
            async with lock:
                data = await mcp_client.get_prompt(
                    runtime.session, name, arguments, timeout_s,
                    artifact_store=self._artifacts, server=runtime.id)
        except mcp_client.McpClientError as exc:
            code = exc.code if exc.code == "mcp_bad_arguments" else "mcp_prompt_get_failed"
            status = 400 if code == "mcp_bad_arguments" else 502
            return status, {"error": {"code": code, "message": exc.message}}
        return 200, {
            "ok": True, "content": data["content"],
            "attachments": data["attachments"],
            "mcp": {
                "server": runtime.id,
                "tool": "prompt_get",
                "content": data["mcp_content"],
                "annotations": data["annotations"],
                "structuredContent": None,
                "isError": False,
            },
        }

    async def _async_test(self, raw_server: dict) -> dict:
        try:
            server_config = mcp_config.validate_server("test", raw_server)
        except mcp_config.McpConfigError as exc:
            return {"ok": False, "tools": [],
                    "error": {"code": "mcp_config_invalid", "message": exc.message}}
        stack = AsyncExitStack()
        try:
            session = await stack.enter_async_context(
                mcp_client.open_client("test", server_config))
            timeout_s = mcp_client.connect_timeout_s(server_config) + 5.0
            tools = await mcp_client.list_tools(session, timeout_s)
            return {"ok": True, "tools": tools, "error": None}
        except mcp_client.McpClientError as exc:
            return {"ok": False, "tools": [],
                    "error": {"code": exc.code, "message": exc.message}}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "tools": [],
                    "error": {"code": "mcp_error",
                              "message": f"{type(exc).__name__}: {exc}"}}
        finally:
            await _close_stack(stack)

    # ------------------------------------------------------------------ public sync
    def snapshot(self) -> dict:
        return self._submit(self._async_snapshot(), wait=True, timeout=10.0)

    def diagnostics(self) -> dict:
        return self._submit(self._async_diagnostics(), wait=True, timeout=10.0)

    def artifact_lookup(self, art_id: str) -> tuple[str, str] | None:
        """按 id 查 artifact 的 (abs_path, mimeType)；未知/越界返回 None。"""
        return self._artifacts.lookup(art_id)

    def tools_snapshot(self, *, force: bool = False,
                       agent: str | None = None) -> dict:
        return self._submit(self._async_tools_snapshot(force, agent),
                            wait=True, timeout=10.0)

    def call_tool(self, name: str, arguments: dict | None,
                  agent: str | None = None) -> dict:
        timeout_s = 130.0
        return self._submit(self._async_call(name, arguments, agent),
                            wait=True, timeout=timeout_s)

    def server_resources(self, server_id: str) -> tuple[int, dict]:
        return self._submit(self._async_server_resources(server_id),
                            wait=True, timeout=30.0)

    def read_resource(self, server_id: str, uri: str) -> tuple[int, dict]:
        return self._submit(self._async_read_resource(server_id, uri),
                            wait=True, timeout=130.0)

    def server_prompts(self, server_id: str) -> tuple[int, dict]:
        return self._submit(self._async_server_prompts(server_id),
                            wait=True, timeout=30.0)

    def get_prompt(self, server_id: str, name: str,
                   arguments: dict | None = None) -> tuple[int, dict]:
        return self._submit(self._async_get_prompt(server_id, name, arguments),
                            wait=True, timeout=130.0)

    def _server_route(self, method: str, server_id: str, action: str,
                      body: dict) -> tuple[int, dict]:
        if action == "resources" and method == "GET":
            return self.server_resources(server_id)
        if action == "resources/read" and method == "POST":
            return self.read_resource(server_id, str(body.get("uri") or ""))
        if action == "prompts" and method == "GET":
            return self.server_prompts(server_id)
        if action == "prompts/get" and method == "POST":
            return self.get_prompt(server_id, str(body.get("name") or ""),
                                   body.get("arguments"))
        return 404, {"error": {"code": "not_found",
                               "message": f"未知端点: {method} {action}"}}

    def apply_config(self, config: dict, *, wait: bool = False) -> dict:
        async def _run() -> dict:
            await self._async_apply(config, wait=wait)
            return await self._async_snapshot()

        return self._submit(_run(), wait=True, timeout=60.0 if wait else 10.0)

    def update_config(self, config: dict, *, wait: bool = False) -> dict:
        """校验 + 原子写 + apply；返回 snapshot。校验/写失败抛 ``McpConfigError``。"""
        normalized = mcp_config.validate_config(config)
        mcp_config.write_config(self.config_path, normalized)

        async def _run() -> dict:
            await self._async_apply(normalized, wait=wait)
            return await self._async_snapshot()

        return self._submit(_run(), wait=True, timeout=60.0 if wait else 10.0)

    def reload(self, *, wait: bool = False) -> dict:
        async def _run() -> dict:
            config = mcp_config.load_config(self.config_path)
            await self._async_apply(config, wait=wait)
            return await self._async_snapshot()

        return self._submit(_run(), wait=True, timeout=60.0 if wait else 10.0)

    def test_server(self, raw_server: dict) -> dict:
        return self._submit(self._async_test(raw_server), wait=True, timeout=60.0)

    def wait_settled(self, timeout: float = 30.0) -> bool:
        return self._submit(self._async_wait_settled(timeout), wait=True,
                            timeout=timeout + 5.0)

    # ------------------------------------------------------------------ http server
    def _start_http(self) -> None:
        hub = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            server_version = "EurekaMcpHub/0.1"

            def log_message(self, fmt, *args):  # noqa: A003 - 静默
                return

            @property
            def hub(self) -> McpHub:
                return hub

            def _send_json(self, status: int, payload: dict) -> None:
                raw = json.dumps(payload, ensure_ascii=False,
                                 separators=(",", ":")).encode("utf-8")
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    self.close_connection = True

            def _read_json(self) -> dict:
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    length = 0
                raw = self.rfile.read(length) if length > 0 else b""
                if not raw:
                    return {}
                try:
                    parsed = json.loads(raw.decode("utf-8"))
                except Exception:  # noqa: BLE001
                    return {}
                return parsed if isinstance(parsed, dict) else {}

            def _send_bytes(self, status: int, raw: bytes, content_type: str) -> None:
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", content_type or "application/octet-stream")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    self.close_connection = True

            def _send_artifact(self, art_id: str) -> None:
                lookup = self.hub.artifact_lookup(unquote(art_id))
                if lookup is None:
                    self._send_json(404, {"error": {
                        "code": "mcp_artifact_not_found",
                        "message": f"未知 artifact {art_id!r}"}})
                    return
                path, mime = lookup
                try:
                    with open(path, "rb") as handle:
                        raw = handle.read()
                except OSError:
                    self._send_json(404, {"error": {
                        "code": "mcp_artifact_not_found",
                        "message": f"artifact {art_id!r} 不可读"}})
                    return
                self._send_bytes(200, raw, mime)

            def _dispatch(self, method: str) -> None:
                path = urlsplit(self.path).path
                if len(path) > 1 and path.endswith("/"):
                    path = path.rstrip("/")
                try:
                    if method == "GET" and path == "/snapshot":
                        self._send_json(200, self.hub.snapshot())
                        return
                    if method == "GET" and path == "/diagnostics":
                        self._send_json(200, self.hub.diagnostics())
                        return
                    if method == "GET" and path.startswith("/artifact/"):
                        self._send_artifact(path[len("/artifact/"):])
                        return
                    if method == "GET" and path == "/tools":
                        query = (self.path.split("?", 1) + [""])[1]
                        force = "force=1" in query
                        agent = None
                        for part in query.split("&"):
                            if part.startswith("agent="):
                                agent = unquote(part[len("agent="):])
                                break
                        self._send_json(200, self.hub.tools_snapshot(
                            force=force, agent=agent))
                        return
                    if method == "POST" and path == "/call":
                        body = self._read_json()
                        result = self.hub.call_tool(
                            str(body.get("name") or ""), body.get("arguments"),
                            body.get("agent"))
                        self._send_json(200, result)
                        return
                    server_route = _parse_server_route(path)
                    if server_route is not None:
                        server_id, action = server_route
                        body = self._read_json() if method == "POST" else {}
                        status, payload = self.hub._server_route(
                            method, server_id, action, body)
                        self._send_json(status, payload)
                        return
                    if method == "PUT" and path == "/config":
                        try:
                            snapshot = self.hub.update_config(self._read_json())
                        except mcp_config.McpConfigError as exc:
                            self._send_json(400, {"error": {
                                "code": exc.code, "message": exc.message,
                                "field": exc.field}})
                            return
                        self._send_json(200, snapshot)
                        return
                    if method == "POST" and path == "/reload":
                        self._send_json(200, self.hub.reload())
                        return
                    if method == "POST" and path == "/test":
                        body = self._read_json()
                        server = body.get("server") if isinstance(body.get("server"), dict) else body
                        self._send_json(200, self.hub.test_server(server))
                        return
                    self._send_json(404, {"error": {
                        "code": "not_found", "message": f"未知端点: {method} {path}"}})
                except Exception as exc:  # noqa: BLE001 - hub 边界统一 500
                    self._send_json(500, {"error": {
                        "code": "mcp_hub_error",
                        "message": f"{type(exc).__name__}: {exc}"}})

            def do_GET(self) -> None:  # noqa: N802
                self._dispatch("GET")

            def do_POST(self) -> None:  # noqa: N802
                self._dispatch("POST")

            def do_PUT(self) -> None:  # noqa: N802
                self._dispatch("PUT")

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._httpd.daemon_threads = True
        host, port = self._httpd.server_address[0], self._httpd.server_address[1]
        self.url = f"http://{host}:{port}"
        self._http_thread = threading.Thread(
            target=self._httpd.serve_forever, name="mcp-hub-http", daemon=True)
        self._http_thread.start()


async def _close_stack(stack: AsyncExitStack) -> None:
    try:
        await stack.aclose()
    except Exception:  # noqa: BLE001 - 清理失败不得上抛
        pass


def start_hub(repo_root: str, *, config_path: str | None = None) -> McpHub | None:
    """启动 hub；``EUREKA_MCP_DISABLE`` 时返回 None。"""
    if mcp_disabled():
        return None
    hub = McpHub(repo_root=repo_root, config_path=config_path)
    hub.start()
    return hub
