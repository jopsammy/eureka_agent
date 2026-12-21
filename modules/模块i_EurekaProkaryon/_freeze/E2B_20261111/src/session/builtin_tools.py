"""A1 内置工具白名单（最小面）。

纪律：
- 只允许白名单工具（当前仅 ``f701_echo``）；**不接 shell / 文件 / 网络**。
- 非白名单调用不抛异常（避免模型行为导致执行面崩溃），返回结构化拒绝
  ``{"ok": False, "error_code": "tool_not_allowed"}``，由执行面写成 ``tool.result``。
- 工具实现是纯函数：同输入同输出，无副作用。
"""

from __future__ import annotations

import json
from typing import Any

ALLOWED_TOOL_NAMES = ("f701_echo",)

TOOL_SPECS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "f701_echo",
            "description": "Echo back the provided text unchanged.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string", "description": "Text to echo."}},
                "required": ["text"],
                "additionalProperties": False,
            },
        },
    }
]


def _parse_arguments(raw: Any) -> tuple[dict | None, str | None]:
    if isinstance(raw, dict):
        return raw, None
    if raw is None:
        return {}, None
    if not isinstance(raw, str):
        return None, "tool_bad_arguments"
    stripped = raw.strip()
    if not stripped:
        return {}, None
    try:
        parsed = json.loads(stripped)
    except Exception:  # noqa: BLE001 - 模型可能给出非 JSON 字符串
        return None, "tool_bad_arguments"
    if not isinstance(parsed, dict):
        return None, "tool_bad_arguments"
    return parsed, None


def dispatch_tool(name: str, arguments: Any) -> dict:
    """执行白名单工具；返回 ``{ok, content|error_code, name}``（永不抛）。"""
    if not isinstance(name, str) or name not in ALLOWED_TOOL_NAMES:
        return {"ok": False, "error_code": "tool_not_allowed", "name": name}
    parsed, error = _parse_arguments(arguments)
    if error is not None:
        return {"ok": False, "error_code": error, "name": name}
    assert parsed is not None
    if name == "f701_echo":
        text = parsed.get("text")
        if not isinstance(text, str):
            return {"ok": False, "error_code": "tool_bad_arguments", "name": name}
        return {"ok": True, "name": name, "content": {"text": text}}
    return {"ok": False, "error_code": "tool_not_allowed", "name": name}
