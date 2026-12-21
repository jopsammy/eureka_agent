# -*- coding: utf-8 -*-
"""模块i 运行时路径重定向（打包态 env -> 用户数据目录）定向测试。"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _p in (_HERE, _AEP_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import agent_registry as agent_registry_mod  # noqa: E402
import builtin_tools  # noqa: E402
import mcp_client  # noqa: E402
import mcp_config  # noqa: E402
import prompt_assembly  # noqa: E402
import router as router_mod  # noqa: E402
import settings as settings_mod  # noqa: E402
from config import ExecConfig  # noqa: E402


def test_settings_default_path_from_truth_db(monkeypatch, tmp_path):
    truth = tmp_path / "kernel" / "truth_eureka.db"
    monkeypatch.setenv("EUREKA_TRUTH_DB", str(truth))
    monkeypatch.delenv("EUREKA_AEP_SETTINGS_PATH", raising=False)
    monkeypatch.delenv("EUREKA_USER_DATA_DIR", raising=False)
    assert settings_mod.default_settings_path() == str(tmp_path / "kernel" / "settings.json")


def test_settings_default_path_from_user_data(monkeypatch, tmp_path):
    monkeypatch.delenv("EUREKA_TRUTH_DB", raising=False)
    monkeypatch.delenv("EUREKA_AEP_SETTINGS_PATH", raising=False)
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    assert settings_mod.default_settings_path() == str(tmp_path / "kernel" / "settings.json")


def test_terminal_txn_db_derives_from_truth_db(monkeypatch, tmp_path):
    truth = tmp_path / "kernel" / "truth_eureka.db"
    monkeypatch.setenv("EUREKA_TRUTH_DB", str(truth))
    monkeypatch.delenv("EUREKA_TERMINAL_TXN_DB", raising=False)
    monkeypatch.delenv("EUREKA_USER_DATA_DIR", raising=False)
    assert router_mod._default_terminal_txn_db() == str(tmp_path / "kernel" / "terminal_txn.db")


def test_terminal_txn_db_derives_from_user_data(monkeypatch, tmp_path):
    monkeypatch.delenv("EUREKA_TRUTH_DB", raising=False)
    monkeypatch.delenv("EUREKA_TERMINAL_TXN_DB", raising=False)
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    assert router_mod._default_terminal_txn_db() == str(
        tmp_path / "kernel" / "terminal_txn.db")


def test_agent_registry_writes_under_user_data(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("EUREKA_AGENTS_DIR", raising=False)
    cfg = ExecConfig.from_env(env={"EUREKA_REPO_ROOT": str(tmp_path / "repo")})
    registry = agent_registry_mod.AgentRegistry(cfg)
    assert Path(registry.write_dir) == tmp_path / "agents"
    assert tmp_path / "agents" in registry.search_dirs


def test_mcp_config_and_artifacts_use_user_data(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("EUREKA_MCP_CONFIG", raising=False)
    monkeypatch.delenv("EUREKA_MCP_ARTIFACTS_DIR", raising=False)
    repo = tmp_path / "repo"
    assert mcp_config.resolve_config_path(repo_root=str(repo)) == str(
        tmp_path / "config" / "mcp.json")
    store = mcp_client.ArtifactStore(str(repo))
    assert Path(store.root) == tmp_path / "mcp_artifacts"


def test_bash_kill_audit_under_user_data(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EUREKA_INSTANCE_TAG", "dev-x")
    monkeypatch.delenv("EUREKA_BASH_KILL_AUDIT_PATH", raising=False)
    assert builtin_tools._bash_kill_audit_path() == str(
        tmp_path / "instances" / "dev-x" / "bash_kills.jsonl")


def test_prompt_segment_uses_user_data(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("EUREKA_PROMPT_SEGMENT_PATH", raising=False)
    cfg = SimpleNamespace(prompt_segment_path="")
    path, raw = prompt_assembly._segment_path(cfg, tmp_path, tmp_path)
    assert path == tmp_path / "prompt_segments" / "active.md"
    assert Path(raw) == tmp_path / "prompt_segments" / "active.md"
