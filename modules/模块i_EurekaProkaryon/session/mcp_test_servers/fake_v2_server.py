"""Fake MCP v2 stdio server（内核 MCP 客户端 v2 全面增强测试用）。

覆盖 spec-v2 Wave A 的内容面：
- ``resource_link``：content 含 ``ResourceLink``（uri 为 ``AnyUrl``，验证 JSON 序列化）；
- ``image``：content 含 base64 ``ImageContent``（应落 artifact，模型 content 不含 base64）；
- ``resource``：``EmbeddedResource``(text)；
- ``blob``：``EmbeddedResource``(blob base64，应落 artifact)；
- ``structured``：``structuredContent``（应在 content 追加 compact JSON）；
- ``annotated``：content item ``annotations`` 保留；
- ``list_changed``：发送 ``notifications/tools/list_changed`` 并新增 ``dynamic_echo`` 工具
  （验证 hub 缓存失效 + 重拉）；
- ``progress``：调用期间发送 ``notifications/progress``（验证 watchdog 续期不误超时）。

使用官方低层 ``mcp.server.lowlevel.Server``，以便精确构造 content 项 / 通知 / 进度。
"""

from __future__ import annotations

import asyncio
import base64
import os

from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents
from mcp.server.stdio import stdio_server

_PNG_1x1 = base64.b64encode(
    base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    )
).decode("ascii")

server = Server("eureka-fake-v2")

_DYNAMIC_TOOLS: list[types.Tool] = []


def _empty_schema() -> dict:
    return {"type": "object", "properties": {}, "additionalProperties": False}


_STATIC_TOOLS: list[types.Tool] = [
    types.Tool(name="echo", description="Echo text",
               inputSchema={"type": "object",
                            "properties": {"text": {"type": "string"}},
                            "required": ["text"]}),
    types.Tool(name="resource_link", description="Return an MCP resource_link (AnyUrl uri)",
               inputSchema=_empty_schema()),
    types.Tool(name="image", description="Return an inline base64 image/png",
               inputSchema=_empty_schema()),
    types.Tool(name="resource", description="Return an embedded text resource",
               inputSchema=_empty_schema()),
    types.Tool(name="blob", description="Return an embedded binary resource (blob)",
               inputSchema=_empty_schema()),
    types.Tool(name="structured", description="Return structuredContent plus text",
               inputSchema=_empty_schema()),
    types.Tool(name="annotated", description="Return text content with annotations",
               inputSchema=_empty_schema()),
    types.Tool(name="list_changed", description="Send tools/list_changed and add dynamic_echo",
               inputSchema=_empty_schema()),
    types.Tool(name="progress", description="Emit progress notifications while running",
               inputSchema={"type": "object",
                            "properties": {"steps": {"type": "integer"},
                                           "delay": {"type": "number"}},
                            "additionalProperties": False}),
    types.Tool(name="fail", description="Always raise (isError mapping)",
               inputSchema={"type": "object",
                            "properties": {"message": {"type": "string"}},
                            "additionalProperties": False}),
]


@server.list_tools()
async def _list_tools() -> list[types.Tool]:
    return list(_STATIC_TOOLS) + list(_DYNAMIC_TOOLS)


@server.call_tool()
async def _call_tool(name: str, arguments: dict) -> types.CallToolResult:
    args = arguments or {}
    if name == "echo":
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=str(args.get("text", "")))])
    if name == "resource_link":
        link = types.ResourceLink(
            type="resource_link", name="sample", uri="file:///tmp/sample.txt",
            description="sample resource", mimeType="text/plain")
        return types.CallToolResult(content=[link])
    if name == "image":
        image = types.ImageContent(type="image", data=_PNG_1x1, mimeType="image/png")
        return types.CallToolResult(content=[image])
    if name == "resource":
        resource = types.EmbeddedResource(
            type="resource",
            resource=types.TextResourceContents(
                uri="file:///tmp/res.txt", mimeType="text/plain", text="resource body"))
        return types.CallToolResult(content=[resource])
    if name == "blob":
        blob = base64.b64encode(b"BLOB-DATA").decode("ascii")
        resource = types.EmbeddedResource(
            type="resource",
            resource=types.BlobResourceContents(
                uri="file:///tmp/blob.bin", mimeType="application/octet-stream", blob=blob))
        return types.CallToolResult(content=[resource])
    if name == "structured":
        return types.CallToolResult(
            content=[types.TextContent(type="text", text="structured ok")],
            structuredContent={"answer": 42, "items": ["a", "b"],
                               "nested": {"k": 1}})
    if name == "annotated":
        return types.CallToolResult(
            content=[types.TextContent(
                type="text", text="annotated text",
                annotations=types.Annotations(audience=["user"], priority=0.5))])
    if name == "list_changed":
        ctx = _request_context()
        if ctx is not None and "dynamic_echo" not in {t.name for t in _DYNAMIC_TOOLS}:
            _DYNAMIC_TOOLS.append(types.Tool(
                name="dynamic_echo", description="Dynamically added after list_changed",
                inputSchema={"type": "object",
                             "properties": {"text": {"type": "string"}},
                             "required": ["text"]}))
        if ctx is not None:
            await ctx.session.send_tool_list_changed()
        return types.CallToolResult(
            content=[types.TextContent(type="text", text="list changed")])
    if name == "dynamic_echo":
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=str(args.get("text", "")))])
    if name == "progress":
        steps = int(args.get("steps", 4) or 4)
        delay = float(args.get("delay", 0.15) or 0.15)
        ctx = _request_context()
        token = None
        if ctx is not None and ctx.meta is not None:
            token = getattr(ctx.meta, "progressToken", None)
        for index in range(steps):
            await asyncio.sleep(delay)
            if ctx is not None and token is not None:
                await ctx.session.send_progress_notification(
                    token, float(index + 1), float(steps), f"step {index + 1}/{steps}")
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=f"progress done {steps}")])
    if name == "fail":
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=str(args.get("message", "boom")))],
            isError=True)
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=f"unknown tool {name}")],
        isError=True)


def _request_context():
    try:
        from mcp.server.lowlevel.server import request_ctx
        return request_ctx.get()
    except Exception:  # noqa: BLE001
        return None


# --------------------------------------------------------------------- resources
_RESOURCES: list[types.Resource] = [
    types.Resource(uri="file:///tmp/sample.txt", name="sample",
                   description="A small text resource", mimeType="text/plain"),
    types.Resource(uri="file:///tmp/sample.bin", name="sample-bin",
                   description="A small binary resource",
                   mimeType="application/octet-stream"),
]


async def _list_resources_impl() -> list[types.Resource]:
    return list(_RESOURCES)


async def _list_resource_templates_impl() -> list[types.ResourceTemplate]:
    return [types.ResourceTemplate(
        uriTemplate="file:///tmp/{name}.txt", name="tmp-file",
        description="Files under /tmp", mimeType="text/plain")]


async def _read_resource_impl(uri) -> list[ReadResourceContents]:
    text = str(uri)
    if text.endswith(".bin"):
        return [ReadResourceContents(content=b"BINARY-DATA",
                                     mime_type="application/octet-stream")]
    return [ReadResourceContents(content=f"resource body for {text}",
                                 mime_type="text/plain")]


# --------------------------------------------------------------------- prompts
_PROMPTS: list[types.Prompt] = [
    types.Prompt(name="greet", description="Greeting prompt",
                 arguments=[types.PromptArgument(name="name",
                                                 description="Who to greet",
                                                 required=True)]),
]


async def _list_prompts_impl() -> list[types.Prompt]:
    return list(_PROMPTS)


async def _get_prompt_impl(name: str,
                           arguments: dict[str, str] | None) -> types.GetPromptResult:
    if name != "greet":
        raise ValueError(f"unknown prompt {name!r}")
    who = (arguments or {}).get("name", "world")
    return types.GetPromptResult(
        description="Greeting prompt",
        messages=[types.PromptMessage(
            role="user", content=types.TextContent(type="text",
                                                   text=f"Hello, {who}!"))])


# 能力开关（测试用）：置 1 时**不注册**对应 handler → initialize 不声明该 capability。
def _truthy_env(name: str) -> bool:
    return (os.environ.get(name) or "").strip().lower() in ("1", "true", "yes", "on")


if not _truthy_env("FAKE_V2_NO_RESOURCES"):
    server.list_resources()(_list_resources_impl)
    server.list_resource_templates()(_list_resource_templates_impl)
    server.read_resource()(_read_resource_impl)
if not _truthy_env("FAKE_V2_NO_PROMPTS"):
    server.list_prompts()(_list_prompts_impl)
    server.get_prompt()(_get_prompt_impl)


async def _main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream,
                         server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(_main())
