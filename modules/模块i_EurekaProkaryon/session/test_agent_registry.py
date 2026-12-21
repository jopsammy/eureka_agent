"""f45 P1 / FC1：``AgentRegistry`` 单测（通道 A）。

覆盖：发现（app-root first + ``agents_dir`` 追加）、frontmatter 解析、
fail-loud 校验（``errors[]`` 结构）、CRUD 码、保留名、路径穿越、
原子写（temp+fsync+replace / 失败清 temp 且原文件不动）、并发写。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s）。
正式证据（含红先证两跑 / adapter）由 P14 归档，本文件是 P1 的执行面单测。
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import yaml

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import agent_registry as agent_registry_module  # noqa: E402
from agent_registry import AgentRegistry  # noqa: E402
from config import ExecConfig  # noqa: E402
from errors import AGENT_ERROR_CODES, AgentRegistryError  # noqa: E402


# --------------------------------------------------------------------- helpers
def _md(description: str = "A test agent", body: str = "You are a test agent.",
        **fields) -> str:
    meta = {"description": description}
    meta.update(fields)
    front = yaml.safe_dump(meta, sort_keys=False).strip()
    return f"---\n{front}\n---\n{body}"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _agents_dir(tmp_path: Path) -> Path:
    return tmp_path / ".eureka" / "agents"


def _registry(tmp_path: Path, **kwargs) -> AgentRegistry:
    return AgentRegistry(repo_root=str(tmp_path), **kwargs)


def _codes(errors: list[dict]) -> set[str]:
    return {item["code"] for item in errors}


# ------------------------------------------------------------------ discovery
def test_list_parses_valid_and_defaults(tmp_path):
    body = "You are alpha.\nSecond line."
    path = _write(_agents_dir(tmp_path) / "alpha.md",
                  _md("Alpha agent", body, model="openai/gpt-5",
                      eureka={"lock_model": True,
                              "allowed_tools": ["read", "write"]}))
    reg = _registry(tmp_path)

    agents = reg.list_agents()
    assert [item["id"] for item in agents] == ["alpha"]
    record = agents[0]
    assert Path(record["file"]) == path
    assert record["description"] == "Alpha agent"
    assert record["mode"] == "all"
    assert record["model"] == "openai/gpt-5"
    assert record["hidden"] is False
    assert record["permission"] == {}
    assert record["eureka"]["lock_model"] is True
    assert record["eureka"]["lock_variant"] is False
    assert record["eureka"]["restrict_tools"] is False
    assert record["eureka"]["allowed_tools"] == ["read", "write"]
    assert reg.read_prompt("alpha") == body
    assert reg.errors() == []


def test_app_root_first_then_agents_dir(tmp_path):
    extra = tmp_path / "extra-agents"
    _write(_agents_dir(tmp_path) / "alpha.md", _md("from app"))
    _write(extra / "alpha.md", _md("from extra"))
    _write(extra / "beta.md", _md("beta from extra"))

    reg = _registry(tmp_path, agents_dir=str(extra))
    assert reg.get_agent("alpha")["description"] == "from app"
    assert reg.get_agent("beta")["description"] == "beta from extra"


def test_subdirectories_and_non_md_are_skipped(tmp_path):
    root = _agents_dir(tmp_path)
    _write(root / "good.md", _md("good"))
    _write(root / "Geass" / "prompt.md", _md("governance"))
    _write(root / "Homura" / "prompt.md", _md("governance"))
    _write(root / "GN-004" / "prompt.md", _md("governance"))
    _write(root / "notes.txt", "not an agent")

    reg = _registry(tmp_path)
    assert [item["id"] for item in reg.list_agents()] == ["good"]
    assert reg.errors() == []


def test_missing_dir_is_empty_not_error(tmp_path):
    reg = _registry(tmp_path)
    assert reg.list_agents() == []
    assert reg.errors() == []


def test_bom_frontmatter_is_accepted(tmp_path):
    _write(_agents_dir(tmp_path) / "bom.md",
           "\ufeff---\ndescription: bom agent\n---\nBody")
    record = _registry(tmp_path).get_agent("bom")
    assert record["description"] == "bom agent"
    assert record["prompt"] == "Body"


# ----------------------------------------------------------------- validation
def test_invalid_entries_fail_loud_and_are_excluded(tmp_path):
    root = _agents_dir(tmp_path)
    _write(root / "good.md", _md("good"))
    _write(root / "no_desc.md", "---\nmode: all\n---\nbody")
    _write(root / "bad_mode.md", _md("bad mode", mode="primary-ish"))
    _write(root / "Bad_ID.md", _md("bad id"))
    _write(root / "broken.md", "---\ndescription: broken\nbody-without-close")

    reg = _registry(tmp_path)
    assert [item["id"] for item in reg.list_agents()] == ["good"]
    errors = reg.errors()
    assert {item["id"] for item in errors} == {
        "no_desc", "bad_mode", "Bad_ID", "broken"}
    assert all(set(item) == {"id", "file", "code", "message", "field"}
               for item in errors)
    assert _codes(errors) == {"agent_invalid"}
    fields = {(item["id"], item["field"]) for item in errors}
    assert ("no_desc", "description") in fields
    assert ("bad_mode", "mode") in fields
    assert ("Bad_ID", "id") in fields
    assert ("broken", "frontmatter") in fields


@pytest.mark.parametrize("field,value", [
    ("temperature", "hot"),
    ("temperature", -1),
    ("top_p", 1.5),
    ("steps", -2),
    ("steps", 1.5),
    ("hidden", "yes"),
    ("permission", ["read"]),
    ("eureka", "locked"),
    ("eureka", {"lock_model": "true"}),
    ("eureka", {"allowed_tools": "read"}),
    ("eureka", {"allowed_tools": [1]}),
])
def test_invalid_field_values_fail_loud(tmp_path, field, value):
    _write(_agents_dir(tmp_path) / "bad.md", _md("bad", **{field: value}))
    reg = _registry(tmp_path)
    assert reg.list_agents() == []
    errors = reg.errors()
    assert len(errors) == 1
    assert errors[0]["code"] == "agent_invalid"
    assert errors[0]["id"] == "bad"
    with pytest.raises(AgentRegistryError) as excinfo:
        reg.get_agent("bad")
    assert excinfo.value.code == "agent_invalid"


def test_valid_boundary_values_are_accepted(tmp_path):
    _write(_agents_dir(tmp_path) / "edge.md", _md(
        "edge", temperature=0, top_p=1, steps=0, hidden=True,
        variant="max",
        permission={"bash": "deny"},
        eureka={"lock_variant": True, "restrict_tools": True,
                "allowed_tools": []}))
    record = _registry(tmp_path).get_agent("edge")
    assert record["temperature"] == 0.0
    assert record["top_p"] == 1.0
    assert record["steps"] == 0
    assert record["hidden"] is True
    assert record["permission"] == {"bash": "deny"}
    assert record["eureka"]["restrict_tools"] is True


# ------------------------------------------------------------- lock consistency
def test_lock_variant_without_variant_fails_loud(tmp_path):
    _write(_agents_dir(tmp_path) / "lockv.md",
           _md("lockv", eureka={"lock_variant": True}))
    reg = _registry(tmp_path)
    assert reg.list_agents() == []
    errors = reg.errors()
    assert len(errors) == 1
    assert errors[0]["code"] == "agent_invalid"
    assert errors[0]["id"] == "lockv"
    assert errors[0]["field"] == "variant"
    with pytest.raises(AgentRegistryError) as excinfo:
        reg.get_agent("lockv")
    assert excinfo.value.code == "agent_invalid"


def test_lock_variant_with_variant_is_accepted(tmp_path):
    _write(_agents_dir(tmp_path) / "lockv.md", _md(
        "lockv", variant="max", eureka={"lock_variant": True}))
    reg = _registry(tmp_path)
    assert reg.errors() == []
    record = reg.get_agent("lockv")
    assert record["variant"] == "max"
    assert record["eureka"]["lock_variant"] is True


def test_lock_model_without_model_fails_loud(tmp_path):
    _write(_agents_dir(tmp_path) / "lockm.md",
           _md("lockm", eureka={"lock_model": True}))
    reg = _registry(tmp_path)
    assert reg.list_agents() == []
    errors = reg.errors()
    assert len(errors) == 1
    assert errors[0]["code"] == "agent_invalid"
    assert errors[0]["id"] == "lockm"
    assert errors[0]["field"] == "model"
    with pytest.raises(AgentRegistryError) as excinfo:
        reg.get_agent("lockm")
    assert excinfo.value.code == "agent_invalid"


# -------------------------------------------------------------------- reserved
@pytest.mark.parametrize("reserved", [
    "eureka", "general", "geass", "Geass", "homura", "GN-004"])
def test_reserved_names_reject_create_update_delete(tmp_path, reserved):
    reg = _registry(tmp_path)
    with pytest.raises(AgentRegistryError) as create_exc:
        reg.create(reserved, _md("nope"))
    assert create_exc.value.code == "agent_reserved"
    with pytest.raises(AgentRegistryError) as update_exc:
        reg.update(reserved, _md("nope"))
    assert update_exc.value.code == "agent_reserved"
    with pytest.raises(AgentRegistryError) as delete_exc:
        reg.delete(reserved)
    assert delete_exc.value.code == "agent_reserved"
    assert not (_agents_dir(tmp_path) / f"{reserved}.md").exists()


# ------------------------------------------------------------------------ CRUD
def test_crud_roundtrip(tmp_path):
    reg = _registry(tmp_path)
    created = reg.create("f45t-alpha", _md("v1", "prompt v1"))
    path = Path(created["file"])
    assert path == _agents_dir(tmp_path) / "f45t-alpha.md"
    assert path.is_file()
    assert reg.get_agent("f45t-alpha")["description"] == "v1"
    assert reg.read_prompt("f45t-alpha") == "prompt v1"

    updated = reg.update("f45t-alpha", _md("v2", "prompt v2"))
    assert updated["description"] == "v2"
    assert path.read_text(encoding="utf-8").find("v2") >= 0
    assert reg.read_prompt("f45t-alpha") == "prompt v2"

    reg.delete("f45t-alpha")
    assert not path.exists()
    assert reg.list_agents() == []
    with pytest.raises(AgentRegistryError) as excinfo:
        reg.get_agent("f45t-alpha")
    assert excinfo.value.code == "agent_not_found"


def test_create_existing_agent_is_rejected(tmp_path):
    reg = _registry(tmp_path)
    reg.create("f45t-alpha", _md("v1"))
    with pytest.raises(AgentRegistryError) as excinfo:
        reg.create("f45t-alpha", _md("v2"))
    assert excinfo.value.code == "agent_exists"
    assert reg.get_agent("f45t-alpha")["description"] == "v1"


def test_update_and_delete_missing_agent(tmp_path):
    reg = _registry(tmp_path)
    with pytest.raises(AgentRegistryError) as update_exc:
        reg.update("f45t-missing", _md("x"))
    assert update_exc.value.code == "agent_not_found"
    with pytest.raises(AgentRegistryError) as delete_exc:
        reg.delete("f45t-missing")
    assert delete_exc.value.code == "agent_not_found"


def test_create_writes_to_agents_dir_override_and_update_targets_it(tmp_path):
    extra = tmp_path / "override"
    reg = _registry(tmp_path, agents_dir=str(extra))
    created = reg.create("f45t-override", _md("v1"))
    assert Path(created["file"]) == extra / "f45t-override.md"
    reg.update("f45t-override", _md("v2"))
    assert (extra / "f45t-override.md").read_text(encoding="utf-8").find("v2") >= 0
    assert not (_agents_dir(tmp_path) / "f45t-override.md").exists()


# ------------------------------------------------------------- path traversal
@pytest.mark.parametrize("bad_id", [
    "", " ", "../evil", "a/b", "a\\b", ".hidden", "-lead", "UPPER",
    "has space", "a" * 65,
])
def test_path_traversal_and_bad_ids_rejected(tmp_path, bad_id):
    reg = _registry(tmp_path)
    with pytest.raises(AgentRegistryError) as excinfo:
        reg.create(bad_id, _md("x"))
    assert excinfo.value.code in ("agent_invalid", "agent_reserved")
    agents_dir = _agents_dir(tmp_path)
    if agents_dir.exists():
        assert not any(agents_dir.iterdir())


# --------------------------------------------------------------- atomic write
def test_invalid_update_does_not_touch_disk_or_leave_temp(tmp_path):
    reg = _registry(tmp_path)
    created = reg.create("f45t-alpha", _md("v1", "body v1"))
    path = Path(created["file"])
    before = path.read_bytes()

    with pytest.raises(AgentRegistryError) as excinfo:
        reg.update("f45t-alpha", "---\nmode: all\n---\nbody")
    assert excinfo.value.code == "agent_invalid"
    assert path.read_bytes() == before
    assert not [item for item in path.parent.iterdir()
                if item.name.endswith(".tmp")]


def test_create_invalid_does_not_write_or_leave_temp(tmp_path):
    reg = _registry(tmp_path)
    with pytest.raises(AgentRegistryError):
        reg.create("f45t-bad", _md("bad", top_p=9))
    assert not (_agents_dir(tmp_path) / "f45t-bad.md").exists()
    leftovers = []
    if _agents_dir(tmp_path).exists():
        leftovers = [item for item in _agents_dir(tmp_path).iterdir()
                     if item.name.endswith(".tmp")]
    assert leftovers == []


def test_atomic_write_failure_cleans_temp_and_keeps_original(tmp_path, monkeypatch):
    reg = _registry(tmp_path)
    created = reg.create("f45t-alpha", _md("v1", "body v1"))
    path = Path(created["file"])
    before = path.read_bytes()

    def _boom(_src, _dst):
        raise OSError("simulated replace failure")

    monkeypatch.setattr(agent_registry_module.os, "replace", _boom)
    with pytest.raises(AgentRegistryError) as excinfo:
        reg.update("f45t-alpha", _md("v2", "body v2"))
    assert excinfo.value.code == "agent_write_failed"
    assert path.read_bytes() == before
    assert not [item for item in path.parent.iterdir()
                if item.name.endswith(".tmp")]


# ----------------------------------------------------------------- concurrency
def test_concurrent_distinct_creates_all_succeed(tmp_path):
    reg = _registry(tmp_path)

    def _create(index: int) -> str:
        return reg.create(f"f45t-c{index}", _md(f"agent {index}"))["id"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = list(pool.map(_create, range(8)))

    assert sorted(ids) == [f"f45t-c{index}" for index in range(8)]
    assert len(reg.list_agents()) == 8
    assert reg.errors() == []


def test_concurrent_same_id_has_single_winner(tmp_path):
    reg = _registry(tmp_path)
    payload = _md("same")

    def _create(_index: int) -> str:
        try:
            reg.create("f45t-same", payload)
            return "ok"
        except AgentRegistryError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(_create, range(8)))

    assert results.count("ok") == 1
    assert results.count("agent_exists") == 7
    assert len(reg.list_agents()) == 1


# --------------------------------------------------------------------- config
def test_config_env_and_defaults(tmp_path):
    cfg = ExecConfig.from_env(env={
        "EUREKA_REPO_ROOT": str(tmp_path),
        "EUREKA_AGENTS_DIR": str(tmp_path / "custom-agents"),
    })
    assert cfg.repo_root == str(tmp_path)
    assert cfg.agents_dir == str(tmp_path / "custom-agents")

    default_cfg = ExecConfig.from_env(env={})
    assert default_cfg.agents_dir == ""
    assert default_cfg.repo_root


def test_registry_from_config_derives_defaults_and_override(tmp_path):
    default_reg = AgentRegistry(ExecConfig.from_env(env={
        "EUREKA_REPO_ROOT": str(tmp_path)}))
    assert default_reg.write_dir == _agents_dir(tmp_path)
    assert default_reg.search_dirs[0] == _agents_dir(tmp_path)

    extra = tmp_path / "custom-agents"
    override_reg = AgentRegistry(ExecConfig.from_env(env={
        "EUREKA_REPO_ROOT": str(tmp_path),
        "EUREKA_AGENTS_DIR": str(extra)}))
    assert override_reg.write_dir == extra
    assert extra in override_reg.search_dirs


def test_error_codes_closed_set_exported():
    assert set(AGENT_ERROR_CODES) == {
        "agent_not_found", "agent_invalid", "agent_reserved",
        "agent_exists", "agent_write_failed"}
