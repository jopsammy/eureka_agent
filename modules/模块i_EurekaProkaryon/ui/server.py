"""ui.server · 设置页静态服务 + 对执行面 HTTP 的 **additive** 挂载（FULL-BUILD · 组 C）。

边界：

* 只服务 ``GET/HEAD /ui/settings`` 前缀下的**静态文件**（``ui/settings/*.html|js|css``）；
* **不改**既有路由：:func:`install` 只包一层 handler，命中 ``/ui/settings*`` 时自行响应，
  其余请求原样交回原 handler（``session/http_api.py`` 的 ``_Handler``）；
* **目录穿越防护**：``unquote`` → ``resolve`` → 必须在 ``ui/settings`` 根内；拒绝 ``..``
  逃逸、绝对路径、非白名单扩展名与不存在文件（404/403，不泄目录内容）；
* 零外部依赖：不引模板引擎、不读 CDN、不代理任何外部 URL。

挂载点（由主线程接线，本模块不自行改 ``session/server.py`` 之外的任何文件）::

    from ui.server import install, mount
    install(server)   # server = session.http_api.make_server(...)
    mount(app)        # 记录 additive 描述（供 MANIFEST / 取证）
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import unquote, urlsplit

__all__ = [
    "CONTENT_TYPES",
    "UI_PREFIX",
    "UI_ROOT",
    "UiStaticError",
    "install",
    "make_ui_server",
    "mount",
    "read_static",
    "serve_ui",
]

UI_PREFIX = "/ui/settings"
UI_ROOT = Path(__file__).resolve().parent / "settings"

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
}
_ALLOWED_SUFFIXES = frozenset(CONTENT_TYPES)
_MAX_STATIC_BYTES = 2 * 1024 * 1024


class UiStaticError(Exception):
    """静态服务拒绝（``status`` 为 HTTP 状态码；``message`` 不回显目录内容）。"""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = int(status)
        self.message = message


def _root() -> Path:
    return UI_ROOT.resolve()


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve_static(relative: str) -> Path:
    """把 ``UI_PREFIX`` 之后的相对片段解析为磁盘文件（越界即拒绝）。"""
    raw = unquote(str(relative or ""))
    raw = raw.split("?", 1)[0].split("#", 1)[0]
    if "\x00" in raw or "\\" in raw:
        raise UiStaticError(400, "bad request")
    name = raw.lstrip("/")
    if name in ("", "."):
        name = "index.html"
    if raw.endswith("/"):
        name = (name + "index.html") if name else "index.html"

    root = _root()
    candidate = (root / name).resolve()
    if not _is_within(candidate, root):
        raise UiStaticError(403, "forbidden")
    if candidate.suffix.lower() not in _ALLOWED_SUFFIXES:
        raise UiStaticError(404, "not found")
    if not candidate.is_file():
        raise UiStaticError(404, "not found")
    size = candidate.stat().st_size
    if size > _MAX_STATIC_BYTES:
        raise UiStaticError(413, "too large")
    return candidate


def read_static(relative: str) -> tuple[int, str, bytes]:
    """返回 ``(status, content_type, body)``；拒绝情形抛 :class:`UiStaticError`。"""
    path = resolve_static(relative)
    body = path.read_bytes()
    return 200, CONTENT_TYPES.get(path.suffix.lower(), "application/octet-stream"), body


def _send(handler: BaseHTTPRequestHandler, status: int, content_type: str, body: bytes,
          *, head_only: bool = False) -> None:
    handler.send_response(int(status))
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.end_headers()
    if not head_only:
        handler.wfile.write(body)
        handler.wfile.flush()


def _serve_error(handler: BaseHTTPRequestHandler, exc: UiStaticError, *,
                 head_only: bool = False) -> None:
    _send(handler, exc.status, "text/plain; charset=utf-8",
          exc.message.encode("utf-8"), head_only=head_only)


def serve_ui(handler: BaseHTTPRequestHandler, *, head_only: bool = False) -> bool:
    """若请求命中 ``/ui/settings*`` 则响应并返回 ``True``；否则返回 ``False``（交回原 handler）。"""
    parsed = urlsplit(getattr(handler, "path", ""))
    path = parsed.path or "/"
    if path != UI_PREFIX and not path.startswith(UI_PREFIX + "/"):
        return False
    relative = path[len(UI_PREFIX):] if path != UI_PREFIX else ""
    try:
        status, content_type, body = read_static(relative)
    except UiStaticError as exc:
        _serve_error(handler, exc, head_only=head_only)
        return True
    except OSError:
        _serve_error(handler, UiStaticError(404, "not found"), head_only=head_only)
        return True
    _send(handler, status, content_type, body, head_only=head_only)
    return True


def install(server: Any) -> Any:
    """给 ``http.server`` 实例**追加** ``GET/HEAD /ui/settings``（不改既有路由实现）。

    返回新的 handler 类；重复调用幂等（已挂载则原样返回）。
    """
    base = getattr(server, "RequestHandlerClass", None)
    if base is None:
        raise TypeError("server must expose RequestHandlerClass (http.server 实例)")
    if getattr(base, "_ui_settings_mounted", False):
        return base

    base_get = getattr(base, "do_GET")
    base_head = getattr(base, "do_HEAD", None)

    def do_GET(self) -> None:  # type: ignore[no-untyped-def]
        if serve_ui(self):
            return
        base_get(self)

    def do_HEAD(self) -> None:  # type: ignore[no-untyped-def]
        if serve_ui(self, head_only=True):
            return
        if base_head is not None:
            base_head(self)
        else:  # pragma: no cover - 基类通常无 do_HEAD
            _send(self, 501, "text/plain; charset=utf-8", b"not implemented", head_only=True)

    handler = type(
        "UiBoundExecutionHandler",
        (base,),
        {"do_GET": do_GET, "do_HEAD": do_HEAD, "_ui_settings_mounted": True},
    )
    server.RequestHandlerClass = handler  # type: ignore[attr-defined]
    return handler


def mount(app: Any, *, root: Optional[str] = None) -> dict[str, Any]:
    """记录 additive 挂载描述（不改既有路由；供 MANIFEST / 取证消费）。"""
    descriptor = {
        "prefix": UI_PREFIX,
        "root": str(Path(root).resolve() if root else _root()),
        "methods": ["GET", "HEAD"],
        "additive": True,
        "static": True,
        "traversal_guard": "resolve+relative_to+extension-whitelist",
    }
    try:
        setattr(app, "ui_settings", descriptor)
    except Exception:  # noqa: BLE001 - app 可能是只读代理；挂载描述不改变服务语义
        pass
    return descriptor


class _UiOnlyHandler(BaseHTTPRequestHandler):
    """仅静态页的 handler（测试 / 独立预览用；生产由 :func:`install` 复用既有 handler）。"""

    protocol_version = "HTTP/1.1"
    server_version = "EurekaProkaryonUi/0.1"

    def log_message(self, fmt, *args):  # noqa: D401 - 静默：测试不依赖日志
        return

    def do_GET(self) -> None:
        if not serve_ui(self):
            _send(self, 404, "text/plain; charset=utf-8", b"not found")

    def do_HEAD(self) -> None:
        if not serve_ui(self, head_only=True):
            _send(self, 404, "text/plain; charset=utf-8", b"not found", head_only=True)


def make_ui_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    """独立静态服务器（真实 HTTP 冒烟 / 预览；不代理 /settings 数据面）。"""
    server = ThreadingHTTPServer((host, int(port)), _UiOnlyHandler)
    server.daemon_threads = True
    return server
