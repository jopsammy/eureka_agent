"""MCP 配置读写/校验测试（K5 / A1）。

覆盖：缺省 / 合法 / 非法 / 原子写 / 路径覆盖 / 未知字段保留。
时间墙：session/conftest.py（单案 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import mcp_config  # noqa: E402


def _local_cfg(**overrides) -> dict:
    server = {"type": "local", "command": ["python", "-c", "print(1)"]}
    server.update(overrides)
    return {"schema_version": "1.0.0", "servers": {"srv": server}}


def test_default_path_and_env_override(tmp_path):
    assert mcp_config.default_config_path(str(tmp_path)).endswith(
        os.path.join(".eureka", "config", "mcp.json"))
    assert mcp_config.resolve_config_path(
        str(tmp_path), env={}) == mcp_config.default_config_path(str(tmp_path))
    override = str(tmp_path / "custom.json")
    assert mcp_config.resolve_config_path(
        str(tmp_path), env={"EUREKA_MCP_CONFIG": override}) == override


def test_missing_file_is_empty_config(tmp_path):
    cfg = mcp_config.load_config(str(tmp_path / "missing.json"))
    assert cfg == {"schema_version": mcp_config.SCHEMA_VERSION, "servers": {}}


def test_valid_local_and_remote_normalized():
    cfg = mcp_config.validate_config({
        "servers": {
            "loc": {"type": "local", "command": ["npx", "-y", "pkg"],
                    "environment": {"K": "V"}, "unknown_key": 7},
            "rem": {"type": "remote", "url": "https://example.com/mcp",
                    "headers": {"Authorization": "Bearer x"}},
        },
        "top_unknown": {"keep": True},
    })
    assert cfg["schema_version"] == mcp_config.SCHEMA_VERSION
    local = cfg["servers"]["loc"]
    assert local["enabled"] is False
    assert local["timeout"] == mcp_config.DEFAULT_TIMEOUT_MS
    assert local["environment"] == {"K": "V"}
    assert local["unknown_key"] == 7, "未知 server 字段必须保留"
    remote = cfg["servers"]["rem"]
    assert remote["enabled"] is False and remote["url"].startswith("https://")
    assert cfg["top_unknown"] == {"keep": True}, "未知顶层字段必须保留"


@pytest.mark.parametrize("servers", [
    {"bad id": {"type": "local", "command": ["x"]}},
    {"srv": {"type": "weird", "command": ["x"]}},
    {"srv": {"type": "local", "command": []}},
    {"srv": {"type": "local"}},
    {"srv": {"type": "remote", "url": "ftp://example.com"}},
    {"srv": {"type": "remote"}},
    {"srv": {"type": "local", "command": ["x"], "timeout": 0}},
])
def test_invalid_config_raises(servers):
    with pytest.raises(mcp_config.McpConfigError):
        mcp_config.validate_config({"servers": servers})


def test_load_invalid_json_raises(tmp_path):
    path = tmp_path / "mcp.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(mcp_config.McpConfigError):
        mcp_config.load_config(str(path))


def test_write_and_read_roundtrip(tmp_path):
    path = str(tmp_path / "mcp.json")
    written = mcp_config.write_config(path, _local_cfg(enabled=True, timeout=5000))
    assert written["servers"]["srv"]["enabled"] is True
    loaded = mcp_config.load_config(path)
    assert loaded == written
    with open(path, "r", encoding="utf-8") as handle:
        assert json.load(handle)["servers"]["srv"]["timeout"] == 5000


def test_allowed_agents_valid_dedup_preserved():
    cfg = mcp_config.validate_config({
        "servers": {"srv": {"type": "local", "command": ["x"],
                            "allowedAgents": ["eureka", "eureka", " general "]}}})
    assert cfg["servers"]["srv"]["allowedAgents"] == ["eureka", "general"]


def test_allowed_agents_default_absent():
    cfg = mcp_config.validate_config({
        "servers": {"srv": {"type": "local", "command": ["x"]}}})
    assert "allowedAgents" not in cfg["servers"]["srv"]


@pytest.mark.parametrize("bad", ["eureka", [1], [""], ["ok", None]])
def test_allowed_agents_invalid_raises(bad):
    with pytest.raises(mcp_config.McpConfigError):
        mcp_config.validate_config({
            "servers": {"srv": {"type": "local", "command": ["x"],
                                "allowedAgents": bad}}})


def test_atomic_write_failure_keeps_original(tmp_path, monkeypatch):
    path = str(tmp_path / "mcp.json")
    original = mcp_config.write_config(path, _local_cfg())
    before = open(path, "rb").read()

    def _boom(*_args, **_kwargs):
        raise OSError("simulated replace failure")

    monkeypatch.setattr(mcp_config.os, "replace", _boom)
    with pytest.raises(OSError):
        mcp_config.write_config(path, _local_cfg(enabled=True))

    assert open(path, "rb").read() == before, "写失败不得破坏原文件"
    assert mcp_config.load_config(path) == original
    leftovers = [name for name in os.listdir(tmp_path) if name.endswith(".tmp")]
    assert leftovers == [], "失败后临时文件必须清理"
