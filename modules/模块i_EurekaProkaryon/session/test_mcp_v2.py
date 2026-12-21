"""MCP v2 客户端归一化 / artifact / progress 测试（spec-v2 Wave A · 客户端层）。

覆盖：
- ``result_payload`` JSON 模式：``AnyUrl`` 不再抛 ``TypeError``；
- ``normalize_content``：image 落 artifact 且模型 content 不含 base64；resource_link /
  resource / blob / annotations / text 截断；
- ``ArtifactStore``：落盘 + ``lookup`` + 路径穿越拒绝 + 超大拒绝；
- ``structuredContent`` compact JSON（由 hub 追加；此处验证 compact_json 有界）；
- ``call_tool`` progress-aware watchdog：有进度续期不误杀 / 无进度超时。
"""

from __future__ import annotations

import base64
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import mcp_client  # noqa: E402
from mcp import types  # noqa: E402

_V2_SERVER = os.path.join(_HERE, "mcp_test_servers", "fake_v2_server.py")


def _v2_cfg() -> dict:
    return {"type": "local", "command": [sys.executable, _V2_SERVER], "enabled": True,
            "timeout": 10000, "connectTimeout": 10000}


# --------------------------------------------------------------------- 序列化
def test_result_payload_anyurl_json_safe():
    link = types.ResourceLink(type="resource_link", name="r",
                              uri="file:///tmp/x.txt", mimeType="text/plain")
    result = types.CallToolResult(content=[link])
    payload = mcp_client.result_payload(result)
    item = payload["content"][0]
    assert item["type"] == "resource_link"
    assert isinstance(item["uri"], str) and item["uri"] == "file:///tmp/x.txt"
    # 不再抛 TypeError
    assert json.dumps(payload, ensure_ascii=False)


def test_model_dump_unknown_falls_back_to_str():
    class _Weird:
        def __repr__(self) -> str:
            return "weird-repr"

    dumped = mcp_client._model_dump(_Weird())
    assert isinstance(dumped, str)


# --------------------------------------------------------------------- 归一化
def _store(tmp_path) -> mcp_client.ArtifactStore:
    return mcp_client.ArtifactStore(str(tmp_path))


def test_normalize_image_stored_as_artifact(tmp_path):
    store = _store(tmp_path)
    png = base64.b64encode(b"\x89PNG-fake-body").decode("ascii")
    image = types.ImageContent(type="image", data=png, mimeType="image/png")
    normalized = mcp_client.normalize_content([image], "srv", "img", artifact_store=store)

    assert len(normalized["attachments"]) == 1
    att = normalized["attachments"][0]
    assert att["kind"] == "image" and att["mimeType"] == "image/png"
    assert att["bytes"] == len(b"\x89PNG-fake-body")
    # 模型 content 不含 base64
    assert png not in normalized["content"]
    assert "[image: artifact" in normalized["content"]
    # mcp_content 项不含 data
    assert "data" not in normalized["mcp_content"][0]
    assert normalized["mcp_content"][0]["id"] == att["id"]
    # 文件真实落盘
    with open(att["path"], "rb") as handle:
        assert handle.read() == b"\x89PNG-fake-body"


def test_normalize_blob_stored_as_artifact(tmp_path):
    store = _store(tmp_path)
    blob = base64.b64encode(b"BLOBBYTES").decode("ascii")
    resource = types.EmbeddedResource(
        type="resource",
        resource=types.BlobResourceContents(
            uri="file:///tmp/b.bin", mimeType="application/octet-stream", blob=blob))
    normalized = mcp_client.normalize_content([resource], "srv", "blob",
                                              artifact_store=store)
    assert normalized["attachments"][0]["kind"] == "blob"
    assert "[blob: artifact" in normalized["content"]
    assert blob not in normalized["content"]


def test_normalize_resource_link_and_text_resource():
    link = types.ResourceLink(type="resource_link", name="r", uri="file:///tmp/x.txt")
    text_res = types.EmbeddedResource(
        type="resource",
        resource=types.TextResourceContents(uri="file:///tmp/t.txt", text="body"))
    normalized = mcp_client.normalize_content([link, text_res], "srv", "t", artifact_store=None)
    assert "[resource: file:///tmp/x.txt]" in normalized["content"]
    assert "body" in normalized["content"]
    assert normalized["mcp_content"][0]["type"] == "resource_link"


def test_normalize_preserves_annotations():
    annotated = types.TextContent(
        type="text", text="hello",
        annotations=types.Annotations(audience=["user"], priority=0.7))
    normalized = mcp_client.normalize_content([annotated], "srv", "t", artifact_store=None)
    assert normalized["mcp_content"][0]["annotations"]["audience"] == ["user"]
    assert normalized["annotations"]
    assert "hello" in normalized["content"]


def test_normalize_text_truncation_marker():
    huge = "x" * (mcp_client.MAX_TEXT_ITEM_BYTES + 100)
    normalized = mcp_client.normalize_content(
        [types.TextContent(type="text", text=huge)], "srv", "t", artifact_store=None)
    assert mcp_client._TRUNCATE_MARK in normalized["content"]
    assert len(normalized["content"].encode("utf-8")) <= (
        mcp_client.MAX_TEXT_TOTAL_BYTES + len(mcp_client._TRUNCATE_MARK.encode("utf-8")))


def test_normalize_oversize_image_not_stored(tmp_path):
    store = mcp_client.ArtifactStore(str(tmp_path), max_bytes=8)
    png = base64.b64encode(b"0123456789ABCDEF").decode("ascii")
    image = types.ImageContent(type="image", data=png, mimeType="image/png")
    normalized = mcp_client.normalize_content([image], "srv", "img", artifact_store=store)
    assert normalized["attachments"] == []
    assert "not stored" in normalized["content"]
    assert normalized["mcp_content"][0]["stored"] is False


def test_compact_json_bounded():
    text = mcp_client.compact_json({"k": "v" * (mcp_client.MAX_TEXT_TOTAL_BYTES + 100)})
    assert len(text.encode("utf-8")) <= (
        mcp_client.MAX_TEXT_TOTAL_BYTES + len(mcp_client._TRUNCATE_MARK.encode("utf-8")))


# --------------------------------------------------------------------- ArtifactStore
def test_artifact_store_lookup_and_traversal(tmp_path):
    store = _store(tmp_path)
    meta = store.store(b"abc", "image/png", server="srv")
    lookup = store.lookup(meta["id"])
    assert lookup is not None
    path, mime = lookup
    assert mime == "image/png" and os.path.isfile(path)
    # 未知 / 路径穿越 id 一律 None
    assert store.lookup("deadbeefdeadbeef") is None
    assert store.lookup("../etc/passwd") is None
    assert store.lookup("..\\..\\x") is None


def test_artifact_store_rejects_oversize(tmp_path):
    store = mcp_client.ArtifactStore(str(tmp_path), max_bytes=4)
    with pytest.raises(ValueError):
        store.store(b"12345", "image/png", server="srv")


def test_artifact_store_dedup_same_content(tmp_path):
    store = _store(tmp_path)
    a = store.store(b"SAME", "image/png", server="srv")
    b = store.store(b"SAME", "image/png", server="srv")
    assert a["id"] == b["id"]
    assert a["path"] == b["path"]


# --------------------------------------------------------------------- progress watchdog
def _run(coro):
    import asyncio
    return asyncio.run(coro)


def test_progress_renews_watchdog_no_false_timeout():
    seen: list = []

    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            def _cb(progress, total, message):
                seen.append((progress, total, message))
            result = await mcp_client.call_tool(
                session, "progress", {"steps": 4, "delay": 0.2}, 0.6,
                progress_callback=_cb)
            payload = mcp_client.result_payload(result)
            return mcp_client.content_summary(payload["content"])

    summary = _run(scenario())
    assert "progress done" in summary
    assert len(seen) >= 3, "progress 回调应被多次触发（续期证据）"


def test_no_progress_times_out():
    async def scenario():
        async with mcp_client.open_client("fake", _v2_cfg()) as session:
            with pytest.raises(mcp_client.McpClientError) as raised:
                await mcp_client.call_tool(
                    session, "progress", {"steps": 4, "delay": 0.5}, 0.2)
            return raised.value.code

    assert _run(scenario()) == "mcp_timeout"
