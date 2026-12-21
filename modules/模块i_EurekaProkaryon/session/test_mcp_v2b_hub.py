"""MCP v2 Wave B hub / 核 API 测试（resources / prompts / allowedAgents）。

覆盖：
- 连接后记录 resources/prompts capabilities；
- 按 capability 注入 4 个 meta-tools 并有 spec；capability 缺失不出现；
- meta-tool 调用（list/read/resources、list/get/prompts）归一化结果；
- meta-tool 命名冲突追加 ``__2``；
- ``allowedAgents``：``[]`` 全允许；显式列表仅列表内可见/可调；缓存按 agent 隔离；
- 新 API 端点（hub + 核）：resources/prompts；404/409 typed。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import http_api  # noqa: E402
import execution  # noqa: E402
import mcp_config  # noqa: E402
import mcp_hub  # noqa: E402

_V2_SERVER = os.path.join(_HERE, "mcp_test_servers", "fake_v2_server.py")
_STDIO_SERVER = os.path.join(_HERE, "mcp_test_servers", "fake_stdio_server.py")


def _v2(extra: dict | None = None) -> dict:
    cfg = {"type": "local", "command": [sys.executable, _V2_SERVER],
           "enabled": True, "timeout": 10000, "connectTimeout": 10000}
    if extra:
        cfg.update(extra)
    return cfg


@pytest.fixture(scope="module")
def hub(tmp_path_factory):
    root = tmp_path_factory.mktemp("mcp-v2b-hub")
    config_path = root / "mcp.json"
    mcp_config.write_config(str(config_path), {
        "schema_version": "1.0.0",
        "servers": {
            # 缺省 allowedAgents = [] → 全允许；含 resources/prompts。
            "fake": _v2(),
            # 显式列表：仅 eureka 可见/可调。
            "euro": _v2({"allowedAgents": ["eureka"]}),
            # 仅 tools：fake_v2 关闭 resources/prompts handler → capability 不声明。
            "tools_only": {
                "type": "local", "command": [sys.executable, _V2_SERVER],
                "enabled": True, "timeout": 10000, "connectTimeout": 10000,
                "environment": {"FAKE_V2_NO_RESOURCES": "1",
                                "FAKE_V2_NO_PROMPTS": "1"}},
        },
    })
    instance = mcp_hub.McpHub(repo_root=str(root), config_path=str(config_path))
    instance.start()
    try:
        assert instance.wait_settled(30.0), "fake servers 未在时限内连接"
        yield instance
    finally:
        instance.stop()


@pytest.fixture(scope="module")
def kernel_server(hub):
    previous = os.environ.get("EUREKA_MCP_HUB_URL")
    os.environ["EUREKA_MCP_HUB_URL"] = hub.url
    app = http_api.ExecutionApp(config=None, not_ready_reason="mcp-v2b-not-ready")
    server = http_api.make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)
        if previous is None:
            os.environ.pop("EUREKA_MCP_HUB_URL", None)
        else:
            os.environ["EUREKA_MCP_HUB_URL"] = previous


def _request(method: str, url: str, body=None, timeout: float = 30.0):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8") or "{}")


def _tool_names(hub, agent=None) -> set[str]:
    return {tool["name"] for tool in hub.tools_snapshot(force=True, agent=agent)["tools"]}


def _meta_name(hub, suffix: str, agent=None) -> str:
    for name in sorted(_tool_names(hub, agent)):
        if name.endswith(suffix):
            return name
    raise AssertionError(f"未找到 meta 工具后缀 {suffix}; names={sorted(_tool_names(hub, agent))}")


# --------------------------------------------------------------------- capability / meta tools
def test_capabilities_recorded(hub):
    snap = {item["id"]: item for item in hub.snapshot()["servers"]}
    assert snap["fake"]["status"]["state"] == "connected"
    # capabilities 属内部运行时；通过 meta 工具出现间接确认。
    names = _tool_names(hub)
    for suffix in ("__resources_list", "__resource_read", "__prompts_list",
                   "__prompt_get"):
        assert any(name.endswith(suffix) for name in names), (suffix, names)


def test_capability_missing_has_no_meta_tools(hub):
    names = _tool_names(hub)
    assert not any(name.startswith("mcp__tools_only__resources") for name in names)
    assert not any(name.startswith("mcp__tools_only__prompts") for name in names)
    assert any(name.endswith("__echo") and name.startswith("mcp__tools_only__")
               for name in names), "tools 仍需正常暴露"


def test_meta_tool_specs_present(hub):
    by_name = {tool["name"]: tool for tool in hub.tools_snapshot(force=True)["tools"]}
    read_name = _meta_name(hub, "__resource_read")
    get_name = _meta_name(hub, "__prompt_get")
    assert by_name[read_name]["inputSchema"]["required"] == ["uri"]
    assert by_name[get_name]["inputSchema"]["required"] == ["name"]
    assert by_name[read_name]["kind"] == "meta"


def test_meta_tool_name_collision_suffix():
    used = {mcp_hub._make_tool_name("srv", "resources_list"): ("srv", "echo")}
    name = mcp_hub._meta_tool_name("srv", "resources_list", used)
    assert name.endswith("__resources_list__2")
    used[name] = ("srv", "meta:resources_list")
    name3 = mcp_hub._meta_tool_name("srv", "resources_list", used)
    assert name3.endswith("__resources_list__3")


# --------------------------------------------------------------------- meta tool calls
def test_meta_resources_list(hub):
    result = hub.call_tool(_meta_name(hub, "__resources_list"), {})
    assert result["ok"] is True, result
    assert "sample.txt" in result["content"]
    assert result["mcp"]["tool"] == "resources_list"


def test_meta_resource_read_text(hub):
    result = hub.call_tool(_meta_name(hub, "__resource_read"),
                           {"uri": "file:///tmp/sample.txt"})
    assert result["ok"] is True, result
    assert "resource body" in result["content"]
    assert result["attachments"] == []


def test_meta_resource_read_blob_artifact(hub):
    result = hub.call_tool(_meta_name(hub, "__resource_read"),
                           {"uri": "file:///tmp/sample.bin"})
    assert result["ok"] is True, result
    assert len(result["attachments"]) == 1
    assert result["attachments"][0]["kind"] == "blob"
    assert "[blob: artifact" in result["content"]


def test_meta_resource_read_requires_uri(hub):
    result = hub.call_tool(_meta_name(hub, "__resource_read"), {})
    assert result["ok"] is False
    assert result["error_code"] == "mcp_bad_arguments"


def test_meta_prompts_list_and_get(hub):
    listing = hub.call_tool(_meta_name(hub, "__prompts_list"), {})
    assert listing["ok"] is True and "greet" in listing["content"]
    rendered = hub.call_tool(_meta_name(hub, "__prompt_get"),
                             {"name": "greet", "arguments": {"name": "Ada"}})
    assert rendered["ok"] is True, rendered
    assert "Hello, Ada!" in rendered["content"]


# --------------------------------------------------------------------- allowedAgents
def test_allowed_agents_default_all(hub):
    names = _tool_names(hub, agent="random-agent")
    assert any(name.startswith("mcp__fake__") for name in names)
    # 显式列表服务器在任意 agent 下都不应出现（除非 eureka）。
    assert not any(name.startswith("mcp__euro__") for name in names)


def test_allowed_agents_explicit_list_visible_only_for_listed(hub):
    eureka_names = _tool_names(hub, agent="eureka")
    assert any(name.startswith("mcp__euro__") for name in eureka_names)
    general_names = _tool_names(hub, agent="general")
    assert not any(name.startswith("mcp__euro__") for name in general_names)
    # 无 agent 也视为不在显式列表内。
    anon_names = _tool_names(hub, agent=None)
    assert not any(name.startswith("mcp__euro__") for name in anon_names)


def test_allowed_agents_dispatch_rejects_outside_list(hub):
    name = next(name for name in _tool_names(hub, agent="eureka")
                if name.startswith("mcp__euro__") and name.endswith("__echo"))
    allowed = hub.call_tool(name, {"text": "hi"}, agent="eureka")
    assert allowed["ok"] is True, allowed
    denied = hub.call_tool(name, {"text": "hi"}, agent="general")
    assert denied["ok"] is False
    assert denied["error_code"] == "mcp_not_allowed_for_agent"


def test_tools_cache_isolated_per_agent(hub):
    hub.tools_snapshot(force=True, agent="eureka")
    general = hub.tools_snapshot(agent="general")
    assert not any(tool["name"].startswith("mcp__euro__") for tool in general["tools"])
    eureka = hub.tools_snapshot(agent="eureka")
    assert any(tool["name"].startswith("mcp__euro__") for tool in eureka["tools"])


def test_execution_injection_filters_by_agent(monkeypatch, hub):
    monkeypatch.setenv("EUREKA_MCP_HUB_URL", hub.url)
    with execution._MCP_SPEC_LOCK:
        execution._MCP_SPEC_CACHE.clear()
    eureka = {spec["function"]["name"]
              for spec in execution._mcp_tool_specs_for_turn("eureka")}
    general = {spec["function"]["name"]
               for spec in execution._mcp_tool_specs_for_turn("general")}
    assert any(name.startswith("mcp__euro__") for name in eureka)
    assert not any(name.startswith("mcp__euro__") for name in general)
    # 缓存按 agent 隔离：general 的再次读取不得串到 eureka 结果。
    eureka_again = {spec["function"]["name"]
                    for spec in execution._mcp_tool_specs_for_turn("eureka")}
    assert eureka == eureka_again


# --------------------------------------------------------------------- hub endpoints
def test_hub_resources_endpoint(hub):
    status, payload = hub.server_resources("fake")
    assert status == 200, payload
    assert {item["uri"] for item in payload["resources"]} >= {"file:///tmp/sample.txt"}
    assert payload["templates"]
    assert payload["capabilities"]["resources"] is True


def test_hub_prompts_endpoint(hub):
    status, payload = hub.server_prompts("fake")
    assert status == 200, payload
    assert [item["name"] for item in payload["prompts"]] == ["greet"]
    assert payload["capabilities"]["prompts"] is True


def test_hub_read_and_get_endpoints(hub):
    status, payload = hub.read_resource("fake", "file:///tmp/sample.txt")
    assert status == 200 and "resource body" in payload["content"]
    status, payload = hub.get_prompt("fake", "greet", {"name": "Bob"})
    assert status == 200 and "Hello, Bob!" in payload["content"]


def test_hub_endpoints_404_and_409(hub):
    status, payload = hub.server_resources("missing")
    assert status == 404 and payload["error"]["code"] == "mcp_server_not_connected"
    status, payload = hub.server_resources("tools_only")
    assert status == 409 and payload["error"]["code"] == "mcp_capability_missing"
    status, payload = hub.server_prompts("tools_only")
    assert status == 409 and payload["error"]["code"] == "mcp_capability_missing"


# --------------------------------------------------------------------- kernel API routes
def test_kernel_resources_routes(kernel_server):
    status, payload = _request(
        "GET", kernel_server + "/api/mcp/servers/fake/resources")
    assert status == 200, payload
    assert payload["resources"]

    status, payload = _request(
        "POST", kernel_server + "/api/mcp/servers/fake/resources/read",
        {"uri": "file:///tmp/sample.txt"})
    assert status == 200, payload
    assert "resource body" in payload["content"]


def test_kernel_prompts_routes(kernel_server):
    status, payload = _request(
        "GET", kernel_server + "/api/mcp/servers/fake/prompts")
    assert status == 200, payload
    assert payload["prompts"]

    status, payload = _request(
        "POST", kernel_server + "/api/mcp/servers/fake/prompts/get",
        {"name": "greet", "arguments": {"name": "Cara"}})
    assert status == 200, payload
    assert "Hello, Cara!" in payload["content"]


def test_kernel_server_route_errors(kernel_server):
    status, payload = _request(
        "GET", kernel_server + "/api/mcp/servers/tools_only/resources")
    assert status == 409
    assert payload["error"]["code"] == "mcp_capability_missing"
    status, payload = _request(
        "GET", kernel_server + "/api/mcp/servers/nope/resources")
    assert status == 404


def test_kernel_server_routes_503_when_hub_down(monkeypatch, kernel_server):
    monkeypatch.delenv("EUREKA_MCP_HUB_URL", raising=False)
    status, payload = _request(
        "GET", kernel_server + "/api/mcp/servers/fake/resources")
    assert status == 503
    assert payload["error"]["code"] == "mcp_hub_unavailable"
