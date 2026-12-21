"""MCP 项目级配置文件读写与校验（内核原生 MCP 能力 K1）。

路径：``<repo_root>/.eureka/config/mcp.json``；环境变量 ``EUREKA_MCP_CONFIG`` 可覆盖（测试用）。
文件不存在 = 空配置。原子写（temp + ``os.replace``）；写前校验；失败不破坏原文件。
未知字段保留（向后兼容），不因未知键拒绝。

本模块为纯同步、无副作用范围外 IO；不做网络连接。
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from typing import Any

SCHEMA_VERSION = "1.0.0"
CONFIG_ENV = "EUREKA_MCP_CONFIG"
DEFAULT_TIMEOUT_MS = 120000
DEFAULT_CONNECT_TIMEOUT_MS = 30000
SERVER_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_CONFIG_REL = (".eureka", "config", "mcp.json")
_TRUTHY = ("1", "true", "yes", "on")
_FALSY = ("0", "false", "no", "off")


class McpConfigError(ValueError):
    """配置读取/校验/写入错误（``field`` 便于上层定位）。"""

    def __init__(self, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.code = "mcp_config_invalid"
        self.message = message
        self.field = field


def _default_repo_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(here)))


def default_config_path(repo_root: str | None = None) -> str:
    root = repo_root or _default_repo_root()
    return os.path.join(root, *_CONFIG_REL)


def resolve_config_path(repo_root: str | None = None,
                        env: dict | None = None) -> str:
    """``EUREKA_MCP_CONFIG`` 优先；否则 ``<repo_root>/.eureka/config/mcp.json``。"""
    source = os.environ if env is None else env
    override = source.get(CONFIG_ENV)
    if isinstance(override, str) and override.strip():
        return override.strip()
    user_data = str(source.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)),
                            "config", "mcp.json")
    return default_config_path(repo_root)


def empty_config() -> dict:
    return {"schema_version": SCHEMA_VERSION, "servers": {}}


def _coerce_bool(raw: Any, default: bool = False) -> bool:
    if isinstance(raw, bool):
        return raw
    if raw is None:
        return default
    if isinstance(raw, (int, float)):
        return bool(raw)
    if isinstance(raw, str):
        text = raw.strip().lower()
        if text in _TRUTHY:
            return True
        if text in _FALSY:
            return False
    return default


def _coerce_timeout(raw: Any, default: int, *, field: str) -> int:
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise McpConfigError(f"{field} 必须为整数毫秒（收到 {raw!r}）", field=field) from exc
    if value <= 0:
        raise McpConfigError(f"{field} 必须 > 0（收到 {value}）", field=field)
    return value


def _validate_str_map(raw: Any, *, field: str) -> dict[str, str]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise McpConfigError(f"{field} 必须是对象", field=field)
    result: dict[str, str] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise McpConfigError(f"{field} 键必须是字符串", field=field)
        result[key] = value if isinstance(value, str) else str(value)
    return result


def _validate_allowed_agents(raw: Any, *, field: str) -> list[str] | None:
    """校验 ``allowedAgents``：字符串数组；缺省 ``None``（= 全允许）。

    ``[]`` 亦视为全允许（保持「启用即全允许」的默认语义）。去重保序。
    """
    if raw is None:
        return None
    if not isinstance(raw, list):
        raise McpConfigError(f"{field} 必须是字符串数组", field=field)
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str) or not item.strip():
            raise McpConfigError(f"{field} 每项必须是非空字符串", field=field)
        value = item.strip()
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def validate_server(server_id: str, raw: Any) -> dict:
    """校验并归一化单个 server 配置；返回保留未知字段的新 dict。"""
    if not SERVER_ID_RE.match(str(server_id or "")):
        raise McpConfigError(
            f"非法 server-id {server_id!r}：需匹配 {SERVER_ID_RE.pattern}", field="servers")
    if not isinstance(raw, dict):
        raise McpConfigError(f"server {server_id!r} 配置必须是对象", field=f"servers.{server_id}")
    kind = raw.get("type")
    if kind not in ("local", "remote"):
        raise McpConfigError(
            f"server {server_id!r} type 必须为 local|remote（收到 {kind!r}）",
            field=f"servers.{server_id}.type")
    server = dict(raw)
    server["type"] = kind
    server["enabled"] = _coerce_bool(raw.get("enabled"), False)
    server["timeout"] = _coerce_timeout(
        raw.get("timeout"), DEFAULT_TIMEOUT_MS, field=f"servers.{server_id}.timeout")
    if raw.get("connectTimeout") is not None:
        server["connectTimeout"] = _coerce_timeout(
            raw.get("connectTimeout"), DEFAULT_CONNECT_TIMEOUT_MS,
            field=f"servers.{server_id}.connectTimeout")
    if kind == "local":
        command = raw.get("command")
        if not isinstance(command, list) or not command \
                or not all(isinstance(item, str) and item != "" for item in command):
            raise McpConfigError(
                f"server {server_id!r}（local）必须提供非空字符串数组 command",
                field=f"servers.{server_id}.command")
        server["command"] = list(command)
        if raw.get("environment") is not None:
            server["environment"] = _validate_str_map(
                raw.get("environment"), field=f"servers.{server_id}.environment")
    else:  # remote
        url = raw.get("url")
        if not isinstance(url, str) or not (url.startswith("http://") or url.startswith("https://")):
            raise McpConfigError(
                f"server {server_id!r}（remote）必须提供 http(s) url",
                field=f"servers.{server_id}.url")
        server["url"] = url
        if raw.get("headers") is not None:
            server["headers"] = _validate_str_map(
                raw.get("headers"), field=f"servers.{server_id}.headers")
    allowed_agents = _validate_allowed_agents(
        raw.get("allowedAgents"), field=f"servers.{server_id}.allowedAgents")
    if allowed_agents is not None:
        server["allowedAgents"] = allowed_agents
    return server


def validate_config(config: Any) -> dict:
    """校验整份配置；返回归一化新 dict（保留顶层与 server 未知字段）。"""
    if not isinstance(config, dict):
        raise McpConfigError("配置必须是 JSON object", field="$")
    normalized = dict(config)
    schema_version = normalized.get("schema_version")
    if schema_version is None:
        normalized["schema_version"] = SCHEMA_VERSION
    elif not isinstance(schema_version, str) or not schema_version.strip():
        raise McpConfigError("schema_version 必须为非空字符串", field="schema_version")
    servers = normalized.get("servers")
    if servers is None:
        servers = {}
    if not isinstance(servers, dict):
        raise McpConfigError("servers 必须是对象", field="servers")
    normalized["servers"] = {
        sid: validate_server(sid, raw) for sid, raw in servers.items()
    }
    return normalized


def load_config(path: str) -> dict:
    """读取并校验配置；文件不存在返回空配置。"""
    if not path or not os.path.exists(path):
        return empty_config()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except json.JSONDecodeError as exc:
        raise McpConfigError(f"配置文件不是合法 JSON: {exc}", field="$") from exc
    except OSError as exc:
        raise McpConfigError(f"配置文件不可读: {exc}", field="$") from exc
    return validate_config(raw)


def dumps_config(config: dict) -> str:
    return json.dumps(config, ensure_ascii=False, indent=2) + "\n"


def write_config(path: str, config: Any) -> dict:
    """校验 + 原子写（temp 同目录 + ``os.replace``）；失败不破坏原文件。

    返回写入的归一化配置。
    """
    normalized = validate_config(config)
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    data = dumps_config(normalized).encode("utf-8")
    fd, tmp_path = tempfile.mkstemp(prefix=".mcp-", suffix=".tmp", dir=directory)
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
    return normalized
