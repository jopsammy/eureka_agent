"""MCP v2 Wave B 客户端层测试（resources / prompts）。

覆盖：
- ``list_resources``：分页无关的列表 + templates（AnyUrl 安全）；
- ``read_resource``：text 内联；blob 落 artifact，模型 content 不含 base64；
- ``list_prompts``：列表；``get_prompt``：带 arguments 的 messages 归一；
- typed 错误：空 uri / 空 name → ``mcp_bad_arguments``。
"""

from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import mcp_client  # noqa: E402

_V2_SERVER = os.path.join(_HERE, "mcp_test_servers", "fake_v2_server.py")


def _v2_cfg() -> dict:
    return {"type": "local", "command": [sys.executable, _V2_SERVER], "enabled": True,
            "timeout": 10000, "connectTimeout": 10000}


def _run(coro):
    import asyncio
    return asyncio.run(coro)


def test_server_capabilities_detected():
    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            caps = session.get_server_capabilities()
            return caps.resources is not None, caps.prompts is not None

    resources, prompts = _run(scenario())
    assert resources is True and prompts is True


def test_list_resources_and_templates():
    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            return await mcp_client.list_resources(session, 10.0)

    data = _run(scenario())
    uris = {item["uri"] for item in data["resources"]}
    assert uris == {"file:///tmp/sample.txt", "file:///tmp/sample.bin"}
    assert data["templates"] and data["templates"][0]["uriTemplate"].startswith("file:///")


def test_read_text_resource():
    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            return await mcp_client.read_resource(session, "file:///tmp/sample.txt", 10.0)

    data = _run(scenario())
    assert "resource body" in data["content"]
    assert data["attachments"] == []
    assert data["raw"]["contents"][0]["text"]


def test_read_blob_resource_stored_as_artifact(tmp_path):
    store = mcp_client.ArtifactStore(str(tmp_path))

    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            return await mcp_client.read_resource(
                session, "file:///tmp/sample.bin", 10.0,
                artifact_store=store, server="fake")

    data = _run(scenario())
    assert len(data["attachments"]) == 1
    att = data["attachments"][0]
    assert att["kind"] == "blob"
    assert "[blob: artifact" in data["content"]
    with open(att["path"], "rb") as handle:
        assert handle.read() == b"BINARY-DATA"


def test_list_prompts_and_get_prompt_with_arguments():
    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            listing = await mcp_client.list_prompts(session, 10.0)
            rendered = await mcp_client.get_prompt(
                session, "greet", {"name": "Ada"}, 10.0)
            return listing, rendered

    listing, rendered = _run(scenario())
    assert [item["name"] for item in listing["prompts"]] == ["greet"]
    assert "Hello, Ada!" in rendered["content"]
    assert rendered["raw"]["messages"][0]["role"] == "user"


def test_empty_uri_and_name_raise_typed():
    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            errors = []
            for coro in (
                mcp_client.read_resource(session, "", 5.0),
                mcp_client.get_prompt(session, "", {}, 5.0),
            ):
                try:
                    await coro
                except mcp_client.McpClientError as exc:  # noqa: PERF203
                    errors.append(exc.code)
            return errors

    assert _run(scenario()) == ["mcp_bad_arguments", "mcp_bad_arguments"]


def test_pagination_helpers_follow_cursor():
    class _FakeSession:
        def __init__(self):
            self.resource_cursors = []
            self.prompt_cursors = []

        async def list_resources(self, cursor=None):
            self.resource_cursors.append(cursor)
            if cursor is None:
                return {"resources": [{"uri": "file:///a", "name": "a"}],
                        "nextCursor": "r2"}
            return {"resources": [{"uri": "file:///b", "name": "b"}],
                    "nextCursor": None}

        async def list_prompts(self, cursor=None):
            self.prompt_cursors.append(cursor)
            if cursor is None:
                return {"prompts": [{"name": "p1"}], "nextCursor": "p2"}
            return {"prompts": [{"name": "p2"}], "nextCursor": None}

    session = _FakeSession()
    resources = _run(mcp_client.list_resources(session, 1.0))
    prompts = _run(mcp_client.list_prompts(session, 1.0))
    assert [item["uri"] for item in resources["resources"]] == ["file:///a", "file:///b"]
    assert session.resource_cursors == [None, "r2"]
    assert [item["name"] for item in prompts["prompts"]] == ["p1", "p2"]
    assert session.prompt_cursors == [None, "p2"]
