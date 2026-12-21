"""设置页（ui/）静态断言 + 真实 HTTP 冒烟 + additive 挂载证明。

判据分三层：

1. **静态断言**（无浏览器也可机判）：元素 id、只读字段不可编辑、fetch 端点、
   3s 轮询、无外部 URL / 无浏览器存储 / 无密钥缓存、无框架/CDN。
2. **HTTP 冒烟**：起真实 ``ThreadingHTTPServer``，取 ``/ui/settings`` 与静态资源，
   并对目录穿越 / 缺文件给出 403/404（不泄目录内容）。
3. **additive 挂载**：``install(server)`` 后既有路由（示例 ``/healthz``）仍由原 handler
   响应——证明「不得改动既有路由」。

无浏览器环境（本机无 headless Chromium 依赖）：**未做像素截图**；以静态断言 +
真实 HTTP 冒烟替代，手工步骤见 ``test_reports/.../build_c/REPORT.md``。
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")
for _path in (_REPO_ROOT, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from modules.模块i_EurekaProkaryon.ui.server import (  # noqa: E402
    UI_PREFIX,
    UI_ROOT,
    install,
    make_ui_server,
)

_UI_DIR = Path(__file__).resolve().parent
_HTML = _UI_DIR / "settings" / "index.html"
_JS = _UI_DIR / "settings" / "settings.js"
_CSS = _UI_DIR / "settings" / "settings.css"

_READONLY_IDS = (
    "ro-N",
    "ro-sessions-per-process",
    "ro-rss",
    "ro-shards-current",
    "ro-shards-min",
    "ro-shards-max",
    "ro-shards-target",
    "ro-scale-count",
    "ro-migration-count",
)
_EDITABLE_IDS = (
    "min-shards",
    "max-shards",
    "target-sessions",
    "high-watermark",
    "low-watermark",
    "cooldown-ms",
    "n-shards",
)
_EXTERNAL_URL_RE = re.compile(r"https?://|//cdn\.|unpkg|jsdelivr|cdnjs", re.IGNORECASE)
_STORAGE_RE = re.compile(r"localStorage|sessionStorage|document\.cookie", re.IGNORECASE)
_SECRET_RE = re.compile(r"api[_-]?key|secret|bearer|password", re.IGNORECASE)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _http_get(url: str, *, method: str = "GET", timeout: float = 3.0):
    request = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


@pytest.fixture()
def ui_server():
    server = make_ui_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                              daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield base, server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


# ---------------------------------------------------------------------------
# 1. 静态断言（无浏览器可机判）
# ---------------------------------------------------------------------------


def test_static_files_are_self_contained():
    for path in (_HTML, _JS, _CSS):
        assert path.is_file(), path
        body = _text(path)
        assert body.strip(), f"{path.name} is empty"
        assert _EXTERNAL_URL_RE.search(body) is None, f"{path.name} references external URL"
    # HTML：无框架 / 无 CDN / 只引用同源静态资源
    html = _text(_HTML)
    assert "<script src=\"/ui/settings/settings.js\"></script>" in html
    assert "href=\"/ui/settings/settings.css\"" in html
    assert "react" not in html.lower() and "vue" not in html.lower()
    # 服务端只放行 html/js/css（无框架 bundle）
    assert sorted(p.suffix for p in Path(UI_ROOT).iterdir() if p.is_file()) == [
        ".css", ".html", ".js"
    ]


def test_html_has_required_controls_and_readonly_region():
    html = _text(_HTML)
    for element_id in _EDITABLE_IDS:
        assert f'id="{element_id}"' in html, element_id
        assert re.search(
            rf'<input[^>]*id="{re.escape(element_id)}"', html
        ), f"{element_id} must be an editable <input>"
    assert 'id="mode-adaptive"' in html and 'id="mode-manual"' in html
    assert 'name="mode"' in html and 'type="radio"' in html
    assert 'id="save"' in html and 'id="error"' in html and 'id="status"' in html

    # 只读区：output + data-readonly + aria-readonly，且绝不是 input/textarea
    for element_id in _READONLY_IDS:
        assert f'id="{element_id}"' in html, element_id
        tag = re.search(rf'<(\w+)[^>]*id="{re.escape(element_id)}"', html)
        assert tag is not None and tag.group(1) == "output", element_id
        snippet = re.search(
            rf'<output[^>]*id="{re.escape(element_id)}"[^>]*>', html
        ).group(0)
        assert 'data-readonly="true"' in snippet, element_id
        assert 'aria-readonly="true"' in snippet, element_id
        assert f'<input id="{element_id}"' not in html


def test_js_uses_only_existing_endpoints_and_polls_3s():
    js = _text(_JS)
    assert '"/settings"' in js and '"/telemetry"' in js
    assert 'method: "PUT"' in js
    assert "POLL_MS = 3000" in js and "setInterval" in js
    assert "EUREKA_BAD_CONFIG" in js  # 后端闭集错误码直显
    # 不缓存密钥 / 不用浏览器存储
    assert _STORAGE_RE.search(js) is None
    assert _SECRET_RE.search(js) is None
    # 只读遥测字段全覆盖
    for field in ("ro-N", "ro-sessions-per-process", "ro-rss", "ro-shards-current",
                  "ro-shards-min", "ro-shards-max", "ro-shards-target",
                  "ro-scale-count", "ro-migration-count"):
        assert f'"{field}"' in js, field


def test_css_marks_readonly_fields_greyed():
    css = _text(_CSS)
    assert ".readonly" in css
    assert 'output[data-readonly="true"]' in css
    assert "cursor: not-allowed" in css  # 可编辑输入的禁用态


def test_css_hides_inactive_panels_and_allows_scroll():
    css = _text(_CSS)
    # 非激活面板直接隐藏（避免残留占位把另一模式参数推出视口）
    assert "#adaptive-panel:not(.is-active)" in css
    assert "#manual-panel:not(.is-active)" in css
    assert "display: none" in css
    # 页面可纵向滚动，内容不被裁进视口底部之外
    assert "overflow-y: auto" in css


def test_css_embed_mode_is_transparent():
    css = _text(_CSS)
    # 嵌入态：内页背景透明，让空白与外层设置背景融合（不再出现白块）
    assert "body.embed" in css
    assert "background: transparent" in css


def test_html_embeds_theme_contract_and_collapsible_sections():
    html = _text(_HTML)
    assert '<html lang="zh-CN">' in html
    # 既有锚点仍在
    assert 'id="adaptive-panel"' in html
    assert 'id="readonly-panel"' in html
    # 高级参数与运行状态均收进原生 details，默认不 open
    assert "<details" in html
    assert "<summary>" in html
    assert 'class="advanced"' in html
    assert 'class="readonly-details"' in html
    assert re.search(r"<details[^>]*\bopen\b", html) is None
    # 端点调试 footer 已删除
    assert "数据端点" not in html
    assert "3s 轮询" not in html
    assert "PUT /settings" not in html


def test_js_reads_embed_and_theme_from_query():
    js = _text(_JS)
    assert "location.search" in js
    assert 'params.get("embed") === "1"' in js
    assert 'params.get("theme") === "dark"' in js
    assert 'setAttribute("data-theme"' in js
    assert 'classList.toggle("embed"' in js
    # 既有逻辑不变
    assert "POLL_MS = 3000" in js and "setInterval" in js


# ---------------------------------------------------------------------------
# 2. 真实 HTTP 冒烟（无浏览器）
# ---------------------------------------------------------------------------


def test_http_smoke_serves_page_and_assets(ui_server):
    base, _server = ui_server
    status, headers, body = _http_get(base + UI_PREFIX)
    assert status == 200
    assert headers["Content-Type"].startswith("text/html")
    assert int(headers["Content-Length"]) == len(body)
    assert b'id="settings-root"' in body
    assert b"/ui/settings/settings.js" in body

    for name, expected_type in (("settings.js", "application/javascript"),
                                ("settings.css", "text/css")):
        status, headers, body = _http_get(f"{base}{UI_PREFIX}/{name}")
        assert status == 200, name
        assert headers["Content-Type"].startswith(expected_type), name
        assert len(body) > 100, name

    status, headers, body = _http_get(base + UI_PREFIX, method="HEAD")
    assert status == 200
    assert headers.get("Content-Length", "0") != "0"


def test_http_smoke_blocks_traversal_and_missing(ui_server):
    base, _server = ui_server
    for path, expected in (
        (f"{UI_PREFIX}/settings.js", 200),
        (f"{UI_PREFIX}/../server.py", 403),
        (f"{UI_PREFIX}/%2e%2e/server.py", 403),
        (f"{UI_PREFIX}/..%2fserver.py", 403),
        (f"{UI_PREFIX}/missing.js", 404),
        (f"{UI_PREFIX}/server.py", 404),          # 非白名单扩展
    ):
        status, _headers, body = _http_get(base + path)
        assert status == expected, (path, status, body[:120])
        if status in (403, 404):
            assert b"def " not in body and b"class " not in body  # 不泄源码


# ---------------------------------------------------------------------------
# 3. additive 挂载：既有路由不被改动
# ---------------------------------------------------------------------------


def test_install_is_additive_and_keeps_existing_routes():
    class _BaseHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            raw = json.dumps({"served_by": "base", "path": self.path}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), _BaseHandler)
    server.daemon_threads = True
    handler = install(server)
    assert handler is not _BaseHandler
    assert install(server) is handler  # 幂等
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                              daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        status, headers, body = _http_get(base + UI_PREFIX)
        assert status == 200 and headers["Content-Type"].startswith("text/html")

        status, headers, body = _http_get(base + "/healthz")
        assert status == 200
        assert headers["Content-Type"].startswith("application/json")
        payload = json.loads(body)
        assert payload["served_by"] == "base" and payload["path"] == "/healthz"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
