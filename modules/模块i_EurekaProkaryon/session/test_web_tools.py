"""联网工具（websearch / webfetch）单测：provider 解析 + 协议形状 + 上限 + 取消。

红先证：本文件先于实现运行——彼时 ``websearch`` / ``webfetch`` 不在
``ALLOWED_TOOL_NAMES``，``dispatch_tool`` 一律返回 ``tool_not_allowed``，
``ok is True`` 与 ``content`` 断言全红（输出见
``test_reports/search_capability/w1b/RED_pytest.txt``）。实现后转绿。

网络一律可注入：模块级 ``_http_post_json`` / ``_http_get`` 由测试 monkeypatch，
不向外部发请求、不读取任何真实 key。另有本地 ``http.server`` 用例验证
``urllib`` 协议层（重定向 / 非 2xx / 大小上限），不依赖外网。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402

_ENVS = (
    "EUREKA_SEARCH_PROVIDER",
    "EUREKA_FETCH_PROVIDER",
    "EUREKA_SEARCH_TIMEOUT_S",
    "EUREKA_FETCH_TIMEOUT_S",
    "EUREKA_FETCH_MAX_BYTES",
    "EXA_API_KEY",
    "PARALLEL_API_KEY",
    "DEEPSEEK_API_KEY",
    "EUREKA_DEEPSEEK_API_KEY",
    "EUREKA_DEEPSEEK_BASE_URL",
    "F701_MODEL_BASE",
    "EUREKA_PROVIDER_KEYS_PATH",
    "EUREKA_USER_DATA_DIR",
    "EUREKA_PROVIDER_CONTRACT",
    "EUREKA_INSTANCE_TAG",
    "EUREKA_PROJECT_ROOT",
)


def _ctx(agent="eureka", halt=None, session_id=None):
    session = SimpleNamespace(agent=agent)
    if halt is not None:
        session.halt = halt
    if session_id is not None:
        session.session_id = session_id
    return {"session": session}


def _dot(name, args, agent="eureka", halt=None, session_id=None):
    return builtin_tools.dispatch_tool(
        name, args, context=_ctx(agent, halt, session_id))


def _mcp_envelope(text, *, sse=False):
    frame = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "result": {"content": [{"type": "text", "text": text}]},
    })
    if sse:
        return ("event: message\ndata: " + frame + "\n\n").encode("utf-8")
    return frame.encode("utf-8")


def _mcp_text(items):
    return json.dumps(items)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    for key in _ENVS:
        monkeypatch.delenv(key, raising=False)
    # 默认临时目录候选重定向到空 tmp_path，避免读到真实运行态遗留的 key 文件。
    monkeypatch.setattr(builtin_tools.tempfile, "gettempdir", lambda: str(tmp_path))


@pytest.fixture()
def no_net(monkeypatch):
    calls = []

    def boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("network must not be called")

    monkeypatch.setattr(builtin_tools, "_http_post_json", boom, raising=False)
    monkeypatch.setattr(builtin_tools, "_http_get", boom, raising=False)
    return calls


# ---------------------------------------------------------- provider 解析矩阵
def test_default_free_without_keys_succeeds(monkeypatch):
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    assert builtin_tools._resolve_search_provider() == ("free", None)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "exa"  # 无 session_id → 0 → exa
    assert captured["url"] == "https://mcp.exa.ai/mcp"
    assert "exaApiKey" not in captured["url"]


def test_default_free_ignores_deepseek_and_other_keys(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setenv("EXA_API_KEY", "ek")
    monkeypatch.setenv("PARALLEL_API_KEY", "pk")
    assert builtin_tools._resolve_search_provider() == ("free", None)


def test_default_search_provider_constant_is_free():
    assert builtin_tools.FREE_SEARCH_PROVIDER == "free"
    assert builtin_tools.DEFAULT_SEARCH_PROVIDER == builtin_tools.FREE_SEARCH_PROVIDER


def test_new_install_missing_config_defaults_free_even_with_all_keys(monkeypatch, tmp_path):
    """原始新安装：无 search_and_files.json、无 provider env，即使存在各搜索 key 也默认 free。"""
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setenv("EUREKA_DEEPSEEK_API_KEY", "edk")
    monkeypatch.setenv("EXA_API_KEY", "ek")
    monkeypatch.setenv("PARALLEL_API_KEY", "pk")
    assert builtin_tools._load_search_and_files_config() == {}
    assert builtin_tools._resolve_search_provider() == ("free", None)


@pytest.mark.parametrize("legacy", ["auto", "exa", "parallel", "free", "unknown", ""])
def test_config_search_provider_normalizes_to_free(monkeypatch, tmp_path, legacy):
    _write_search_config(tmp_path, monkeypatch, {"search": {"provider": legacy}})
    assert builtin_tools._resolve_search_provider() == ("free", None)


@pytest.mark.parametrize("legacy", ["auto", "free", "unknown"])
def test_env_legacy_values_normalize_to_free(monkeypatch, legacy):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", legacy)
    assert builtin_tools._resolve_search_provider() == ("free", None)


@pytest.mark.parametrize("explicit", ["exa", "parallel"])
def test_env_explicit_exa_parallel_still_supported(monkeypatch, explicit):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", explicit)
    assert builtin_tools._resolve_search_provider() == (explicit, None)


@pytest.mark.parametrize("env_name", ["DEEPSEEK_API_KEY", "EUREKA_DEEPSEEK_API_KEY"])
def test_deepseek_provider_env_key(monkeypatch, env_name):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv(env_name, "dk")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        captured["headers"] = dict(headers)
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert captured["url"].endswith("/v1/tools/search")
    assert captured["headers"]["Authorization"] == "Bearer dk"


def test_explicit_provider_env_overrides_auto(monkeypatch):
    monkeypatch.setenv("EXA_API_KEY", "ek")
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert captured["url"].endswith("/v1/tools/search")


def test_explicit_deepseek_without_key_falls_back_to_free(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["provider"] == "exa"  # 无 session_id → free 选路 exa
    assert content["fallback"] == {
        "from": "deepseek", "reason": "deepseek_api_key_missing"}
    assert captured["url"] == "https://mcp.exa.ai/mcp"
    assert "Authorization" not in captured["headers"]


def test_explicit_deepseek_without_key_falls_back_to_parallel_by_session(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"}, session_id="ses_abc")
    assert result["ok"] is True, result
    content = result["content"]
    assert content["provider"] == "parallel"
    assert content["fallback"] == {
        "from": "deepseek", "reason": "deepseek_api_key_missing"}
    assert captured["url"] == "https://search.parallel.ai/mcp"
    assert "Authorization" not in captured["headers"]


def test_config_file_provider_used_and_env_wins(monkeypatch, tmp_path):
    _write_search_config(tmp_path, monkeypatch, {"search": {"provider": "deepseek"}})
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    assert builtin_tools._resolve_search_provider() == ("deepseek", None)

    # env 优先于文件（显式 parallel 兼容测试 / 高级 env）
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "parallel")
    assert builtin_tools._resolve_search_provider() == ("parallel", None)


# ------------------------------------- 配置文件 search_and_files.json（revision 1）
def _write_search_config(tmp_path, monkeypatch, doc):
    """写 ``<root>/.eureka/config/search_and_files.json`` 并把 REPO_ROOT 指过去。"""
    cfg_dir = tmp_path / ".eureka" / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "search_and_files.json").write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))


def test_config_invalid_fields_fall_back_to_default(monkeypatch, tmp_path):
    # provider 非法 / max_results 非整数 / enabled 非布尔 → 逐字段回落默认（auto+8+enabled）
    _write_search_config(tmp_path, monkeypatch, {
        "version": 1,
        "search": {"enabled": "yes", "provider": "bogus", "max_results": "many"},
    })
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["args"] = payload["params"]["arguments"]
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result  # enabled 非法 → 默认 True，不误禁
    assert result["content"]["provider"] == "exa"  # 非法 provider → free → 无 session → exa
    assert captured["args"]["numResults"] == 8  # max_results 非法 → 默认 8


def test_config_invalid_json_falls_back_to_full_defaults(monkeypatch, tmp_path):
    # 半写/非法 JSON（如 UI 原子写中断瞬间）→ 解析失败 → 全默认真值，不得字段错位。
    cfg_dir = tmp_path / ".eureka" / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "search_and_files.json").write_text("{bad json", encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    assert builtin_tools._load_search_and_files_config() == {}
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["args"] = payload["params"]["arguments"]
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    # enabled 默认 True（不误禁）+ provider 默认 free（deepseek key 不参与）+ max_results 8。
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "exa"
    assert captured["args"]["numResults"] == 8


def test_file_max_results_and_fetch_provider_used(monkeypatch, tmp_path):
    _write_search_config(tmp_path, monkeypatch, {
        "version": 1,
        "search": {"provider": "deepseek", "max_results": 3},
        "fetch": {"provider": "direct"},
    })
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["payload"] = payload
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    monkeypatch.setattr(builtin_tools, "_http_get",
                        _fake_get_factory(b"plain", "text/plain"), raising=False)
    s = _dot("websearch", {"query": "q"})
    assert s["content"]["provider"] == "deepseek", s
    assert captured["payload"]["count"] == 3  # 文件 max_results 作 numResults 缺省
    f = _dot("webfetch", {"url": "https://x/a"})
    assert f["content"]["provider"] == "direct", f  # 文件 fetch.provider 生效


def test_env_overrides_config_file(monkeypatch, tmp_path):
    _write_search_config(tmp_path, monkeypatch, {
        "search": {"provider": "parallel"},
        "fetch": {"provider": "deepseek"},
    })
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "exa")
    monkeypatch.setenv("EUREKA_FETCH_PROVIDER", "direct")
    monkeypatch.setattr(builtin_tools, "_http_post_json",
                        lambda *a, **k: (200, _mcp_envelope(_mcp_text([])), "application/json"),
                        raising=False)
    monkeypatch.setattr(builtin_tools, "_http_get",
                        _fake_get_factory(b"plain", "text/plain"), raising=False)
    s = _dot("websearch", {"query": "q"})
    assert s["content"]["provider"] == "exa", s
    f = _dot("webfetch", {"url": "https://x/a"})
    assert f["content"]["provider"] == "direct", f


def test_search_disabled_returns_tool_disabled(no_net, monkeypatch, tmp_path):
    _write_search_config(tmp_path, monkeypatch, {"search": {"enabled": False}})
    result = _dot("websearch", {"query": "q"})
    assert result == {"ok": False, "error_code": "tool_disabled", "name": "websearch"}, result
    assert no_net == []


def test_fetch_disabled_returns_tool_disabled(no_net, monkeypatch, tmp_path):
    _write_search_config(tmp_path, monkeypatch, {"fetch": {"enabled": False}})
    result = _dot("webfetch", {"url": "https://x/a"})
    assert result == {"ok": False, "error_code": "tool_disabled", "name": "webfetch"}, result
    assert no_net == []


# ------------------------------------------------------------------ exa 协议
def test_exa_request_shape_and_result_mapping(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "exa")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, payload=payload, headers=headers, timeout=timeout_s)
        items = [{"title": "T1", "url": "https://a.example", "snippet": "S1",
                  "summary": "M1", "date": "2026-01-01", "site_name": "A"}]
        return 200, _mcp_envelope(_mcp_text(items)), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "hello", "numResults": 3, "type": "deep"})
    assert result["ok"] is True, result
    assert captured["url"] == "https://mcp.exa.ai/mcp"
    assert "exaApiKey" not in captured["url"]
    payload = captured["payload"]
    assert payload["jsonrpc"] == "2.0" and payload["id"] == 1
    assert payload["method"] == "tools/call"
    assert payload["params"]["name"] == "web_search_exa"
    args = payload["params"]["arguments"]
    assert args["query"] == "hello" and args["type"] == "deep"
    assert args["numResults"] == 3 and args["livecrawl"] == "fallback"
    assert "application/json" in captured["headers"]["Accept"]
    assert captured["timeout"] == 25.0

    content = result["content"]
    assert content["provider"] == "exa" and content["query"] == "hello"
    assert content["count"] == 1 and content["truncated"] is False
    assert content["results"] == [{
        "title": "T1", "url": "https://a.example", "snippet": "S1",
        "summary": "M1", "date": "2026-01-01", "site_name": "A"}]


def test_exa_key_in_url_and_sse_fallback(monkeypatch):
    monkeypatch.setenv("EXA_API_KEY", "ek/1")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        return 200, _mcp_envelope(
            _mcp_text([{"title": "T", "url": "https://x", "snippet": "S"}]),
            sse=True), "text/event-stream"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert "exaApiKey=ek%2F1" in captured["url"], captured["url"]
    assert result["content"]["count"] == 1


def test_exa_default_num_results(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "exa")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["args"] = payload["params"]["arguments"]
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    _dot("websearch", {"query": "q"})
    assert captured["args"]["numResults"] == 8
    assert captured["args"]["type"] == "auto"


# --------------------------------------------------------------- parallel 协议
def test_parallel_bearer_only_when_key_present(monkeypatch):
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, payload=payload, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "parallel")
    _dot("websearch", {"query": "q"})
    assert captured["url"] == "https://search.parallel.ai/mcp"
    assert "Authorization" not in captured["headers"]

    monkeypatch.setenv("PARALLEL_API_KEY", "pk-9")
    _dot("websearch", {"query": "q"})
    assert captured["headers"]["Authorization"] == "Bearer pk-9"
    payload = captured["payload"]
    assert payload["params"]["name"] == "web_search"
    args = payload["params"]["arguments"]
    assert args["objective"] == "q" and args["search_queries"] == ["q"]


# --------------------------------------------------------------- deepseek 搜索
def _ds_result(**overrides):
    base = {"rerank_score": 0.9, "title": "T", "url": "https://d", "snippet": "S",
            "summary": "M", "content": "LONG", "site_name": "D",
            "site_icon": "i", "date": "2026-02-02", "authority": "a"}
    base.update(overrides)
    return base


def test_deepseek_search_request_and_mapping(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, payload=payload, headers=dict(headers))
        return 200, json.dumps({"results": [
            _ds_result(),
            _ds_result(snippet="s" * 600, summary="m" * 2500),
        ]}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q", "numResults": 5})
    assert result["ok"] is True, result
    assert captured["url"] == "https://api.deepseek.com/v1/tools/search"
    assert captured["headers"]["Authorization"] == "Bearer dk"
    assert captured["payload"] == {"query": "q", "count": 5, "need_content": False}

    content = result["content"]
    assert content["provider"] == "deepseek" and content["count"] == 2
    assert content["truncated"] is True  # snippet / summary 被截断
    first, second = content["results"]
    assert set(first) == {"title", "url", "snippet", "summary", "date", "site_name"}
    assert first == {"title": "T", "url": "https://d", "snippet": "S", "summary": "M",
                     "date": "2026-02-02", "site_name": "D"}
    assert len(second["snippet"]) == 500 and second["snippet"].endswith("…")
    assert len(second["summary"]) == 2000 and second["summary"].endswith("…")


def test_deepseek_search_result_count_capped(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setattr(
        builtin_tools, "_http_post_json",
        lambda *a, **k: (200, json.dumps({"results": [_ds_result() for _ in range(5)]})
                         .encode("utf-8"), "application/json"),
        raising=False)
    result = _dot("websearch", {"query": "q", "numResults": 2})
    assert result["ok"] is True, result
    assert result["content"]["count"] == 2
    assert result["content"]["truncated"] is True


def test_deepseek_base_url_override(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setenv("EUREKA_DEEPSEEK_BASE_URL", "https://proxy.example")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    _dot("websearch", {"query": "q"})
    assert captured["url"] == "https://proxy.example/v1/tools/search"


# ------------------------------------------------------------------ websearch 失败
def test_search_http_error_and_timeout(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setattr(builtin_tools, "_http_post_json",
                        lambda *a, **k: (503, b"", "application/json"), raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is False and result["error_code"] == "search_http_503", result

    def timeout(*args, **kwargs):
        raise TimeoutError("boom")

    monkeypatch.setattr(builtin_tools, "_http_post_json", timeout, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is False and result["error_code"] == "search_timeout", result


def test_search_bad_response(monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setattr(builtin_tools, "_http_post_json",
                        lambda *a, **k: (200, b"not json", "application/json"),
                        raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is False and result["error_code"] == "search_bad_response", result


def test_search_cancelled_before_network(no_net):
    halt = threading.Event()
    halt.set()
    result = _dot("websearch", {"query": "q"}, halt=halt)
    assert result["ok"] is False and result["error_code"] == "search_cancelled", result
    assert no_net == []


def test_search_argument_validation(no_net):
    assert _dot("websearch", {})["error_code"] == "tool_bad_arguments"
    assert _dot("websearch", {"query": ""})["error_code"] == "tool_bad_arguments"
    assert _dot("websearch", {"query": "q", "numResults": "3"})["error_code"] == "tool_bad_arguments"
    assert _dot("websearch", {"query": "q", "numResults": True})["error_code"] == "tool_bad_arguments"
    assert _dot("websearch", {"query": "q", "type": "slow"})["error_code"] == "tool_bad_arguments"


# --------------------------------------------------------------- webfetch direct
_HTML = (b"<html><head><title>Doc Title</title><style>body{color:red}</style>"
         b"<script>alert(1)</script></head><body><h1>Hello</h1><p>World"
         b"&amp;more</p></body></html>")


def _fake_get_factory(body=_HTML, ctype="text/html; charset=utf-8", status=200):
    def fake(url, headers, timeout_s, max_bytes):
        return status, body, ctype, url
    return fake


def test_webfetch_direct_html_to_text_and_markdown(monkeypatch):
    monkeypatch.setattr(builtin_tools, "_http_get", _fake_get_factory(), raising=False)
    text = _dot("webfetch", {"url": "https://x/page", "format": "text"})
    assert text["ok"] is True, text
    content = text["content"]
    assert content["provider"] == "direct"
    assert content["final_url"] == "https://x/page"
    assert content["title"] == "Doc Title"
    assert "Hello" in content["content"] and "World" in content["content"]
    assert "alert(1)" not in content["content"]
    assert "color:red" not in content["content"]
    assert "<h1>" not in content["content"]

    markdown = _dot("webfetch", {"url": "https://x/page"})
    assert markdown["ok"] is True
    assert "# Hello" in markdown["content"]["content"]

    raw = _dot("webfetch", {"url": "https://x/page", "format": "html"})
    assert raw["ok"] is True
    assert raw["content"]["content"] == _HTML.decode("utf-8")


def test_webfetch_direct_non_html_text_passthrough(monkeypatch):
    monkeypatch.setattr(builtin_tools, "_http_get",
                        _fake_get_factory(b"plain text", "text/plain"), raising=False)
    result = _dot("webfetch", {"url": "https://x/robots.txt"})
    assert result["ok"] is True, result
    assert result["content"]["content"] == "plain text"
    assert result["content"]["title"] is None


def test_webfetch_direct_http_error(monkeypatch):
    monkeypatch.setattr(builtin_tools, "_http_get",
                        _fake_get_factory(b"", "text/html", 404), raising=False)
    result = _dot("webfetch", {"url": "https://x/missing"})
    assert result["ok"] is False and result["error_code"] == "fetch_http_404", result


def test_webfetch_direct_too_large(monkeypatch):
    monkeypatch.setenv("EUREKA_FETCH_MAX_BYTES", "10")
    monkeypatch.setattr(builtin_tools, "_http_get",
                        _fake_get_factory(b"x" * 50, "text/plain"), raising=False)
    result = _dot("webfetch", {"url": "https://x/big"})
    assert result["ok"] is False and result["error_code"] == "fetch_too_large", result


def test_webfetch_direct_unsupported_content_type(monkeypatch):
    monkeypatch.setattr(builtin_tools, "_http_get",
                        _fake_get_factory(b"%PDF", "application/pdf"), raising=False)
    result = _dot("webfetch", {"url": "https://x/a.pdf"})
    assert result["ok"] is False
    assert result["error_code"] == "fetch_unsupported_content_type", result


@pytest.mark.parametrize("url", [
    "file:///etc/passwd",
    "javascript:alert(1)",
    "data:text/html,<h1>x</h1>",
    "ftp://example.com/a",
    "https://",
])
def test_webfetch_bad_url(no_net, url):
    result = _dot("webfetch", {"url": url})
    assert result["ok"] is False and result["error_code"] == "fetch_bad_url", result
    assert no_net == []


def test_webfetch_timeout_and_cancel(monkeypatch):
    def timeout(*args, **kwargs):
        raise TimeoutError("boom")

    monkeypatch.setattr(builtin_tools, "_http_get", timeout, raising=False)
    result = _dot("webfetch", {"url": "https://x/slow"})
    assert result["ok"] is False and result["error_code"] == "fetch_timeout", result

    halt = threading.Event()
    halt.set()
    result = _dot("webfetch", {"url": "https://x/slow"}, halt=halt)
    assert result["ok"] is False and result["error_code"] == "fetch_cancelled", result


def test_webfetch_argument_validation(no_net):
    assert _dot("webfetch", {})["error_code"] == "tool_bad_arguments"
    assert _dot("webfetch", {"url": ""})["error_code"] == "tool_bad_arguments"
    assert _dot("webfetch", {"url": "https://x", "format": "pdf"})["error_code"] == "tool_bad_arguments"


# ------------------------------------------------------------- webfetch deepseek
def test_webfetch_deepseek_request_and_mapping(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, payload=payload, headers=dict(headers))
        return 200, json.dumps({"title": "DS T", "content": "# md body"}
                               ).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("webfetch", {"url": "https://x/doc"})
    assert result["ok"] is True, result
    assert captured["url"] == "https://api.deepseek.com/v1/tools/fetch"
    assert captured["headers"]["Authorization"] == "Bearer dk"
    assert captured["payload"] == {"url": "https://x/doc"}
    content = result["content"]
    assert content["provider"] == "deepseek"
    assert content["title"] == "DS T" and content["content"] == "# md body"
    assert content["final_url"] == "https://x/doc"


def test_webfetch_explicit_direct_ignores_deepseek_key(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setenv("EUREKA_FETCH_PROVIDER", "direct")
    monkeypatch.setattr(builtin_tools, "_http_get",
                        _fake_get_factory(b"plain", "text/plain"), raising=False)
    result = _dot("webfetch", {"url": "https://x/a"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "direct"


# ------------------------------------------------------- 真实 urllib 协议层（本地）
class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - http.server 约定
        if self.path == "/start":
            self.send_response(302)
            self.send_header("Location", "/final")
            self.end_headers()
            return
        if self.path == "/missing":
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"nope")
            return
        body = b"<html><head><title>Local</title></head><body><p>hi</p></body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # 静默
        pass


@pytest.fixture()
def local_server():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_http_get_real_protocol_redirect_and_404(local_server):
    status, raw, ctype, final_url = builtin_tools._http_get(
        local_server + "/start", {}, 5.0, 1024)
    assert status == 200 and raw.startswith(b"<html>")
    assert final_url == local_server + "/final"
    assert "text/html" in ctype

    status, raw, _ctype, _final = builtin_tools._http_get(
        local_server + "/missing", {}, 5.0, 1024)
    assert status == 404


def test_webfetch_end_to_end_local_server(local_server):
    result = _dot("webfetch", {"url": local_server + "/final", "format": "text"})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["provider"] == "direct"
    assert content["title"] == "Local"
    assert content["final_url"] == local_server + "/final"
    assert "hi" in content["content"]


# ------------------------------------------------------------ free 免费搜索
def test_free_fnv_provider_selection_vectors():
    assert builtin_tools._free_search_provider(None) == "exa"
    assert builtin_tools._free_search_provider("") == "exa"
    assert builtin_tools._free_search_provider("ses_demo") == "exa"
    assert builtin_tools._free_search_provider("ses_abc") == "parallel"
    assert builtin_tools._free_search_provider("ses_demo") == "exa"  # 确定性
    # UTF-16 code units（代理对）：😀 → 偶数 → exa（按 code point 迭代会得 parallel）
    assert builtin_tools._free_search_provider("😀") == "exa"


def test_free_search_exa_keyless_by_session(monkeypatch):
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, payload=payload, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"}, session_id="ses_demo")
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "exa"
    assert captured["url"] == "https://mcp.exa.ai/mcp"
    assert "exaApiKey" not in captured["url"]
    assert captured["payload"]["params"]["name"] == "web_search_exa"
    args = captured["payload"]["params"]["arguments"]
    assert args == {"query": "q", "type": "auto", "numResults": 8,
                    "livecrawl": "fallback"}


def test_free_search_parallel_keyless_then_keyed(monkeypatch):
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, payload=payload, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"}, session_id="ses_abc")
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "parallel"
    assert captured["url"] == "https://search.parallel.ai/mcp"
    assert "Authorization" not in captured["headers"]
    assert captured["payload"]["params"]["name"] == "web_search"
    args = captured["payload"]["params"]["arguments"]
    assert args == {"objective": "q", "search_queries": ["q"],
                    "session_id": "ses_abc"}

    monkeypatch.setenv("PARALLEL_API_KEY", "pk-1")
    _dot("websearch", {"query": "q"}, session_id="ses_abc")
    assert captured["headers"]["Authorization"] == "Bearer pk-1"


def test_free_search_exa_key_from_provider_keys_overlay(monkeypatch, tmp_path):
    keys = tmp_path / "keys.json"
    keys.write_text(json.dumps({"EXA_API_KEY": "ek/from-file"}), encoding="utf-8")
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(keys))
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"}, session_id="ses_demo")
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "exa"
    assert "exaApiKey=ek%2Ffrom-file" in captured["url"], captured["url"]


# ------------------------------------------------- Exa 纯文本多块 MCP 响应
_EXA_TEXT_RESPONSE = """Title: Web search | OpenCode
URL: https://opencode.ai/docs/websearch/
Published: N/A
Author: N/A
Highlights:
# Web search
First para
---
Still same block markdown rule
Second para
---
Title: docs: mention Exa and Parallel ...
URL: https://github.com/example/docs
Published: 2026-12-01
Author: Docs Team
Highlights:
Summary line
---
Title: Third result
URL: https://example.org/third
Published: N/A
Author: N/A
Highlights:
Third body
"""


def test_exa_text_blocks_parsed_into_structured_results(monkeypatch):
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        return 200, _mcp_envelope(_EXA_TEXT_RESPONSE, sse=True), "text/event-stream"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "opencode websearch"}, session_id="ses_demo")
    assert result["ok"] is True, result
    assert captured["url"] == "https://mcp.exa.ai/mcp"  # 无 key 不加 exaApiKey
    content = result["content"]
    assert content["provider"] == "exa"
    assert content["count"] == 3
    assert content["truncated"] is False
    first, second, third = content["results"]

    assert first["title"] == "Web search | OpenCode"
    assert first["url"] == "https://opencode.ai/docs/websearch/"
    assert first["snippet"] == ("# Web search\nFirst para\n---\n"
                                "Still same block markdown rule\nSecond para")
    assert first["date"] is None
    assert first["site_name"] == "opencode.ai"  # Author N/A → URL hostname

    assert second["title"] == "docs: mention Exa and Parallel ..."
    assert second["url"] == "https://github.com/example/docs"
    assert second["snippet"] == "Summary line"
    assert second["date"] == "2026-12-01"
    assert second["site_name"] == "Docs Team"

    assert third["title"] == "Third result"
    assert third["url"] == "https://example.org/third"
    assert third["snippet"] == "Third body"
    assert third["date"] is None
    assert third["site_name"] == "example.org"


def test_exa_text_block_long_highlights_truncated_by_snippet_only(monkeypatch):
    long_body = "x" * 700
    text = ("Title: Long\nURL: https://example.com/long\nPublished: N/A\n"
            "Author: N/A\nHighlights:\n" + long_body)

    def fake(url, payload, headers, timeout_s):
        return 200, _mcp_envelope(text), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"}, session_id="ses_demo")
    assert result["ok"] is True, result
    content = result["content"]
    assert content["count"] == 1 and content["truncated"] is True
    entry = content["results"][0]
    assert entry["title"] == "Long" and entry["url"] == "https://example.com/long"
    assert len(entry["snippet"]) == 500 and entry["snippet"].endswith("…")


def test_parse_mcp_results_keeps_json_and_fallback_semantics():
    # JSON / 列表 / dict 既有解析不变
    assert builtin_tools._parse_mcp_results('[{"title": "T", "url": "https://x"}]') == [
        {"title": "T", "url": "https://x"}]
    assert builtin_tools._parse_mcp_results('{"results": [{"title": "T"}]}') == [
        {"title": "T"}]
    assert builtin_tools._parse_mcp_results('{"title": "T", "url": "u"}') == [
        {"title": "T", "url": "u"}]
    # 无 Title 块的纯文本保留旧单条 snippet fallback
    assert builtin_tools._parse_mcp_results("plain natural language answer") == [
        {"snippet": "plain natural language answer"}]
    # 空串 / 纯空白维持 None
    assert builtin_tools._parse_mcp_results("") is None
    assert builtin_tools._parse_mcp_results("   \n\t ") is None


# ------------------------------------------------------- DeepSeek key overlay
def test_deepseek_key_from_provider_keys_overlay_reread(monkeypatch, tmp_path):
    keys = tmp_path / "keys.json"
    keys.write_text(json.dumps({"DEEPSEEK_API_KEY": "file-key-1"}), encoding="utf-8")
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(keys))
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    seen = []

    def fake(url, payload, headers, timeout_s):
        seen.append(headers.get("Authorization"))
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert seen[-1] == "Bearer file-key-1"

    # 每次调用重读（无缓存）：改写文件即生效
    keys.write_text(json.dumps({"DEEPSEEK_API_KEY": "file-key-2"}), encoding="utf-8")
    assert _dot("websearch", {"query": "q"})["ok"] is True
    assert seen[-1] == "Bearer file-key-2"

    # env key 优先于 overlay
    monkeypatch.setenv("DEEPSEEK_API_KEY", "env-key")
    assert _dot("websearch", {"query": "q"})["ok"] is True
    assert seen[-1] == "Bearer env-key"


def test_deepseek_key_overlay_bad_json_fail_open(monkeypatch, tmp_path):
    keys = tmp_path / "keys.json"
    keys.write_text("{bad json", encoding="utf-8")
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(keys))
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    assert builtin_tools._resolve_search_provider() == (None, "deepseek_api_key_missing")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["provider"] == "exa"
    assert content["fallback"] == {
        "from": "deepseek", "reason": "deepseek_api_key_missing"}
    assert captured["url"] == "https://mcp.exa.ai/mcp"
    assert "Authorization" not in captured["headers"]
    assert "bad json" not in json.dumps(result, ensure_ascii=False)


def test_deepseek_key_overlay_missing_file_falls_back(monkeypatch, tmp_path):
    keys = tmp_path / "absent.json"
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(keys))
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, _mcp_envelope(_mcp_text([])), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "exa"
    assert result["content"]["fallback"] == {
        "from": "deepseek", "reason": "deepseek_api_key_missing"}
    assert "Authorization" not in captured["headers"]


def test_webfetch_deepseek_uses_provider_keys_overlay(monkeypatch, tmp_path):
    keys = tmp_path / "keys.json"
    keys.write_text(json.dumps({"DEEPSEEK_API_KEY": "file-dk"}), encoding="utf-8")
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(keys))
    monkeypatch.setenv("EUREKA_FETCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, json.dumps({"title": "T", "content": "body"}).encode("utf-8"), \
            "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("webfetch", {"url": "https://x/doc"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert captured["url"] == "https://api.deepseek.com/v1/tools/fetch"
    assert captured["headers"]["Authorization"] == "Bearer file-dk"


# ------------------------------- 搜索 Key 解析（contract / userData overlay / 回退）
def _write_provider_files(root: Path, *, contract: dict | None = None,
                          keys: dict | None = None):
    provider_dir = root / "eureka" / "provider"
    provider_dir.mkdir(parents=True, exist_ok=True)
    if contract is not None:
        (provider_dir / "provider_contract.json").write_text(
            json.dumps(contract), encoding="utf-8")
    if keys is not None:
        (provider_dir / "provider_keys.json").write_text(
            json.dumps(keys), encoding="utf-8")
    return provider_dir


def test_keys_overlay_uses_user_data_dir_when_explicit_env_missing(monkeypatch, tmp_path):
    _write_provider_files(
        tmp_path,
        keys={"DEEPSEEK_API_KEY": "ud-key"},
    )
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    assert builtin_tools._provider_keys_overlay() == {"DEEPSEEK_API_KEY": "ud-key"}

    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert "fallback" not in result["content"]
    assert captured["headers"]["Authorization"] == "Bearer ud-key"
    assert captured["url"] == "https://api.deepseek.com/v1/tools/search"


def test_keys_overlay_explicit_missing_or_bad_falls_through_to_user_data(monkeypatch, tmp_path):
    _write_provider_files(tmp_path, keys={"DEEPSEEK_API_KEY": "fallback-key"})
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))

    # 显式路径不存在 → 继续尝试后续候选（userData）
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(tmp_path / "absent.json"))
    assert builtin_tools._provider_keys_overlay() == {
        "DEEPSEEK_API_KEY": "fallback-key"}

    # 显式路径坏 JSON → 继续尝试后续候选
    bad = tmp_path / "bad.json"
    bad.write_text("{bad json", encoding="utf-8")
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(bad))
    assert builtin_tools._provider_keys_overlay() == {
        "DEEPSEEK_API_KEY": "fallback-key"}

    # 显式路径有效 → 优先且不打印/不返回非法内容
    explicit = tmp_path / "explicit.json"
    explicit.write_text(json.dumps({"DEEPSEEK_API_KEY": "explicit-key"}),
                        encoding="utf-8")
    monkeypatch.setenv("EUREKA_PROVIDER_KEYS_PATH", str(explicit))
    assert builtin_tools._provider_keys_overlay() == {
        "DEEPSEEK_API_KEY": "explicit-key"}


def test_keys_overlay_temp_default_when_user_data_absent(monkeypatch, tmp_path):
    tag = "pytest-tag"
    temp_keys = tmp_path / f"eureka-provider-keys-{tag}.json"
    temp_keys.write_text(json.dumps({"DEEPSEEK_API_KEY": "temp-key"}),
                         encoding="utf-8")
    monkeypatch.setenv("EUREKA_INSTANCE_TAG", tag)
    assert builtin_tools._provider_keys_overlay() == {"DEEPSEEK_API_KEY": "temp-key"}


def test_deepseek_contract_prefers_entry_with_key_over_default(monkeypatch, tmp_path):
    # 默认 deepseek 条目 key 未同步，自定义官方 DeepSeek 条目 overlay 有 key →
    # 运行时必须选中自定义条目（搜索结果与 webfetch 共用同一 key/base，不回退）。
    contract = {"providers": {
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": "DEEPSEEK_API_KEY",
            "models": {"deepseek-flash": "deepseek-flash"},
        },
        "my-ds": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": "EUREKA_PKEY_MY_DS",
            "models": {"my-model": "my-model"},
        },
    }}
    _write_provider_files(
        tmp_path,
        contract=contract,
        keys={"EUREKA_PKEY_MY_DS": "sk-custom"},
    )
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    captured = {}

    def fake_search(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake_search, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["provider"] == "deepseek"
    assert "fallback" not in content
    assert captured["url"] == "https://api.deepseek.com/v1/tools/search"
    assert captured["headers"]["Authorization"] == "Bearer sk-custom"

    # webfetch deepseek 同 key/base
    monkeypatch.setenv("EUREKA_FETCH_PROVIDER", "deepseek")
    captured.clear()

    def fake_fetch(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, json.dumps({"title": "T", "content": "body"}).encode("utf-8"), \
            "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake_fetch, raising=False)
    fetched = _dot("webfetch", {"url": "https://x/doc"})
    assert fetched["ok"] is True, fetched
    assert fetched["content"]["provider"] == "deepseek"
    assert captured["url"] == "https://api.deepseek.com/v1/tools/fetch"
    assert captured["headers"]["Authorization"] == "Bearer sk-custom"


def test_deepseek_contract_custom_id_and_overlay_key(monkeypatch, tmp_path):
    contract = {"providers": {
        "custom-ds": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key_env": "EUREKA_PKEY_CUSTOM",
            "models": {"deepseek-flash": "deepseek-flash"},
        },
        "minimax": {
            "base_url": "https://api.minimax.cn/v1",
            "api_key_env": "EUREKA_PKEY_MINIMAX",
            "models": {"MiniMax-M4": "MiniMax-M4"},
        },
    }}
    _write_provider_files(
        tmp_path,
        contract=contract,
        keys={"EUREKA_PKEY_CUSTOM": "custom-key",
              "DEEPSEEK_API_KEY": "should-not-be-used"},
    )
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert captured["url"] == "https://api.deepseek.com/v1/tools/search"
    assert captured["headers"]["Authorization"] == "Bearer custom-key"


@pytest.mark.parametrize("base", [
    "https://api.deepseek.com",
    "https://api.deepseek.com/",
    "https://api.deepseek.com/v1",
    "https://api.deepseek.com/v1/",
])
def test_deepseek_contract_base_url_v1_not_duplicated(monkeypatch, tmp_path, base):
    contract = {"providers": {"deepseek": {
        "base_url": base,
        "api_key_env": "DEEPSEEK_API_KEY",
        "models": {"deepseek-flash": "deepseek-flash"},
    }}}
    _write_provider_files(
        tmp_path, contract=contract, keys={"DEEPSEEK_API_KEY": "k"})
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert captured["url"] == "https://api.deepseek.com/v1/tools/search"


@pytest.mark.parametrize("override", [
    "https://proxy.example",
    "https://proxy.example/v1",
    "https://proxy.example/v1/",
])
def test_deepseek_env_base_override_normalizes_v1(monkeypatch, override):
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setenv("EUREKA_DEEPSEEK_BASE_URL", override)
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured["url"] = url
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert captured["url"] == "https://proxy.example/v1/tools/search"


def test_deepseek_contract_bad_json_fail_open_to_env_key(monkeypatch, tmp_path):
    provider_dir = _write_provider_files(tmp_path)
    (provider_dir / "provider_contract.json").write_text(
        "{bad json", encoding="utf-8")
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EUREKA_SEARCH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "env-key")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, json.dumps({"results": []}).encode("utf-8"), "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("websearch", {"query": "q"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert captured["url"] == "https://api.deepseek.com/v1/tools/search"
    assert captured["headers"]["Authorization"] == "Bearer env-key"


def test_webfetch_deepseek_uses_contract_and_user_data_overlay(monkeypatch, tmp_path):
    contract = {"providers": {"custom-ds": {
        "base_url": "https://api.deepseek.com/v1",
        "api_key_env": "EUREKA_PKEY_CUSTOM",
        "models": {"deepseek-flash": "deepseek-flash"},
    }}}
    _write_provider_files(
        tmp_path, contract=contract, keys={"EUREKA_PKEY_CUSTOM": "fetch-key"})
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EUREKA_FETCH_PROVIDER", "deepseek")
    captured = {}

    def fake(url, payload, headers, timeout_s):
        captured.update(url=url, headers=dict(headers))
        return 200, json.dumps({"title": "T", "content": "body"}).encode("utf-8"), \
            "application/json"

    monkeypatch.setattr(builtin_tools, "_http_post_json", fake, raising=False)
    result = _dot("webfetch", {"url": "https://x/doc"})
    assert result["ok"] is True, result
    assert result["content"]["provider"] == "deepseek"
    assert captured["url"] == "https://api.deepseek.com/v1/tools/fetch"
    assert captured["headers"]["Authorization"] == "Bearer fetch-key"


# ------------------------------------------------------- 配置根读取优先级
def _write_cfg(root: Path, doc: dict):
    cfg_dir = root / ".eureka" / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "search_and_files.json").write_text(json.dumps(doc), encoding="utf-8")


def test_config_root_priority_and_defaults(monkeypatch, tmp_path):
    current_root = tmp_path / "current"
    repo_root = tmp_path / "repo"
    env_root = tmp_path / "envroot"
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(repo_root))
    monkeypatch.setenv("EUREKA_PROJECT_ROOT", str(env_root))
    _write_cfg(current_root, {"search": {"max_results": 1}})
    _write_cfg(repo_root, {"search": {"max_results": 2}})
    _write_cfg(env_root, {"search": {"max_results": 3}})
    token = builtin_tools.CURRENT_REPO_ROOT.set(str(current_root))
    try:
        assert builtin_tools._load_search_and_files_config() == {
            "search": {"max_results": 1}}
        # CURRENT 无配置 → 回退 REPO_ROOT（若存在）
        (current_root / ".eureka" / "config" / "search_and_files.json").unlink()
        assert builtin_tools._load_search_and_files_config() == {
            "search": {"max_results": 2}}
        # REPO_ROOT 无配置 → 回退 EUREKA_PROJECT_ROOT
        (repo_root / ".eureka" / "config" / "search_and_files.json").unlink()
        assert builtin_tools._load_search_and_files_config() == {
            "search": {"max_results": 3}}
        # 都无 → 默认 {}
        (env_root / ".eureka" / "config" / "search_and_files.json").unlink()
        assert builtin_tools._load_search_and_files_config() == {}
    finally:
        builtin_tools.CURRENT_REPO_ROOT.reset(token)


def test_config_current_root_beats_env_project_root(monkeypatch, tmp_path):
    current_root = tmp_path / "current"
    env_root = tmp_path / "envroot"
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path / "empty_repo"))
    monkeypatch.setenv("EUREKA_PROJECT_ROOT", str(env_root))
    _write_cfg(current_root, {"search": {"enabled": False}})
    _write_cfg(env_root, {"search": {"enabled": True}})
    token = builtin_tools.CURRENT_REPO_ROOT.set(str(current_root))
    try:
        result = _dot("websearch", {"query": "q"})
        assert result == {"ok": False, "error_code": "tool_disabled",
                          "name": "websearch"}, result
    finally:
        builtin_tools.CURRENT_REPO_ROOT.reset(token)


def test_config_reread_each_call_no_cache(monkeypatch, tmp_path):
    _write_search_config(tmp_path, monkeypatch, {"search": {"max_results": 4}})
    assert builtin_tools._load_search_and_files_config()["search"]["max_results"] == 4
    _write_search_config(tmp_path, monkeypatch, {"search": {"max_results": 6}})
    assert builtin_tools._load_search_and_files_config()["search"]["max_results"] == 6


# ------------------------------------------------ webfetch direct 加固（UA / 403）
def test_webfetch_direct_browser_headers_per_format(monkeypatch):
    calls = []

    def fake(url, headers, timeout_s, max_bytes):
        calls.append(dict(headers))
        return 200, b"plain", "text/plain", url

    monkeypatch.setattr(builtin_tools, "_http_get", fake, raising=False)
    expected_accept = {
        "markdown": ("text/markdown;q=1.0, text/x-markdown;q=0.9, "
                     "text/plain;q=0.8, text/html;q=0.7, */*;q=0.1"),
        "text": "text/plain;q=1.0, text/markdown;q=0.9, text/html;q=0.8, */*;q=0.1",
        "html": ("text/html;q=1.0, application/xhtml+xml;q=0.9, "
                 "text/plain;q=0.8, text/markdown;q=0.7, */*;q=0.1"),
    }
    for fmt, accept in expected_accept.items():
        result = _dot("webfetch", {"url": "https://x/page", "format": fmt})
        assert result["ok"] is True, result
        headers = calls[-1]
        assert headers["User-Agent"].startswith("Mozilla/5.0")
        assert "Chrome/" in headers["User-Agent"]
        assert headers["Accept"] == accept
        assert headers["Accept-Language"] == "en-US,en;q=0.9"
    # 默认 format=markdown；非 403 只请求一次
    _dot("webfetch", {"url": "https://x/page"})
    assert calls[-1]["Accept"] == expected_accept["markdown"]
    assert len(calls) == 4


def test_webfetch_direct_403_retries_once_with_opencode_ua(monkeypatch):
    calls = []

    def fake(url, headers, timeout_s, max_bytes):
        calls.append(dict(headers))
        if len(calls) == 1:
            return 403, b"denied", "text/html", url
        return (200, b"<html><body><p>ok</p></body></html>",
                "text/html; charset=utf-8", url)

    monkeypatch.setattr(builtin_tools, "_http_get", fake, raising=False)
    result = _dot("webfetch", {"url": "https://x/blocked", "format": "text"})
    assert result["ok"] is True, result
    assert "ok" in result["content"]["content"]
    assert len(calls) == 2
    assert calls[0]["User-Agent"].startswith("Mozilla/5.0")
    assert calls[1]["User-Agent"] == "opencode"
    assert calls[1]["Accept"] == calls[0]["Accept"]
    assert calls[1]["Accept-Language"] == "en-US,en;q=0.9"


def test_webfetch_direct_403_retries_only_once(monkeypatch):
    calls = []

    def fake(url, headers, timeout_s, max_bytes):
        calls.append(dict(headers))
        return 403, b"denied", "text/html", url

    monkeypatch.setattr(builtin_tools, "_http_get", fake, raising=False)
    result = _dot("webfetch", {"url": "https://x/blocked"})
    assert result["ok"] is False and result["error_code"] == "fetch_http_403", result
    assert len(calls) == 2
    assert calls[1]["User-Agent"] == "opencode"


# ------------------------------------------------------------------ 工具面登记
def test_registry_and_specs():
    for tool in ("websearch", "webfetch"):
        assert tool in builtin_tools.ALLOWED_TOOL_NAMES
    specs = {spec["function"]["name"]: spec for spec in builtin_tools.TOOL_SPECS}
    search = specs["websearch"]["function"]
    assert search["parameters"]["required"] == ["query"]
    assert set(search["parameters"]["properties"]) == {"query", "numResults", "type"}
    assert search["parameters"]["additionalProperties"] is False
    assert "Invoke-WebRequest" in search["description"]
    assert "quota" in search["description"]

    fetch = specs["webfetch"]["function"]
    assert fetch["parameters"]["required"] == ["url"]
    assert set(fetch["parameters"]["properties"]) == {"url", "format"}
    assert fetch["parameters"]["additionalProperties"] is False
    assert "Invoke-WebRequest" in fetch["description"]
    assert "http:// or https://" in fetch["description"]
    assert fetch["parameters"]["properties"]["format"]["enum"] == ["markdown", "text", "html"]
