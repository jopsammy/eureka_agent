"""f45 P8/P9 / FC7：内置工具面的 agent 化（动态 task / 工具子集 / dispatch 防御 / child 自配置）。

覆盖：
1. 动态 task 清单：``task_allowed_subagents`` 与 ``build_tool_specs`` / ``TOOL_SPECS`` 的
   ``task.subagent_type.enum`` 同源；仅 ``mode ∈ {subagent, all}`` 的自定义 agent 进清单；
2. 工具子集精确：``dispatch_tool`` 二次校验，伪造 / 未允许工具返回 typed
   ``tool_not_allowed`` + 可行动理由（非 unknown error）；无 service 上下文不误杀；
3. P9 child 自配置：自定义 subagent child ``agent=该 id``；model/variant =
   ``lock ? agent.model/variant : 父``；治理三族 / general 行为不变；
4. 裁决 V5：自定义 agent 仅当 ``allowed_tools`` 含 ``write`` 时可写，且禁 public/、.anchors/；
5. 治理回归：Geass 写 public 语义不变。

时间墙：``session/conftest.py``。
"""

from __future__ import annotations

import os
import sys
import threading
from types import SimpleNamespace

import pytest
import yaml

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
from builtin_tools import dispatch_tool  # noqa: E402


# --------------------------------------------------------------------- helpers
def _write_agent(tmp_path, agent_id: str, **fields) -> None:
    meta = {"description": fields.pop("description", f"{agent_id} agent")}
    meta.update(fields)
    front = yaml.safe_dump(meta, sort_keys=False).strip()
    directory = tmp_path / ".eureka" / "agents"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{agent_id}.md").write_text(
        f"---\n{front}\n---\nYou are {agent_id}.\n", encoding="utf-8")


@pytest.fixture()
def root(tmp_path, monkeypatch):
    (tmp_path / "public").mkdir()
    (tmp_path / ".anchors").mkdir()
    (tmp_path / ".eureka" / ".anchors").mkdir(parents=True)
    (tmp_path / ".eureka" / "agents").mkdir(parents=True)
    (tmp_path / "src").mkdir()
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    return tmp_path


def _task_enum(specs) -> list[str]:
    spec = next(s for s in specs if (s.get("function") or {}).get("name") == "task")
    return list(spec["function"]["parameters"]["properties"]["subagent_type"]["enum"])


class _FakeTaskService:
    """只记录 create/prompt 的 task 执行面替身（不启线程 / 不跑模型）。"""

    def __init__(self) -> None:
        self.created: list[dict] = []
        self.prompts: list[tuple[str, dict]] = []

    def create_session(self, body):
        self.created.append(dict(body))
        return 201, {"session_id": "ses_child_fake"}

    def prompt(self, session_id, payload):
        self.prompts.append((session_id, dict(payload)))

    def interrupt(self, session_id, payload):
        return None


def _parent(tmp_path):
    return SimpleNamespace(
        session_id="ses_parent_fake",
        model={"provider": "p", "model_id": "m"},
        variant="parent-var",
        metadata={},
        halt=threading.Event(),
        repo_root=str(tmp_path),
    )


@pytest.fixture()
def no_inflight(monkeypatch):
    # 避免 async 臂拉起 halt 守护线程（隔离测试）。
    monkeypatch.setattr(builtin_tools, "_register_inflight_child", lambda *a, **k: None)
    return monkeypatch


# --------------------------------------------------- 1. 动态 task 清单（单一来源）
def test_dynamic_task_enum_single_source(root):
    _write_agent(root, "foo", mode="subagent")
    _write_agent(root, "barbar", mode="all")
    _write_agent(root, "onlyprimary", mode="primary")

    allowed = builtin_tools.task_allowed_subagents()
    assert "general" in allowed and "GN-004" in allowed
    assert "foo" in allowed and "barbar" in allowed
    assert "onlyprimary" not in allowed
    # 内置固定在前，顺序稳定
    assert allowed[:4] == list(builtin_tools.BUILTIN_TASK_SUBAGENTS)

    # 同一函数生成 tool spec enum
    assert _task_enum(builtin_tools.build_tool_specs()) == allowed
    # 全局 TOOL_SPECS 视图同样动态（registry 变化即时反映）
    assert _task_enum(builtin_tools.TOOL_SPECS) == allowed


def test_registry_missing_falls_back_to_builtin(root):
    # root 下没有自定义 agent → 仅内置四族
    assert builtin_tools.task_allowed_subagents() == list(
        builtin_tools.BUILTIN_TASK_SUBAGENTS)


def test_task_rejects_primary_and_unknown(root, no_inflight):
    _write_agent(root, "onlyprimary", mode="primary")
    service = _FakeTaskService()
    context = {"service": service, "session": _parent(root)}

    res = dispatch_tool("task", {"prompt": "hi", "subagent_type": "onlyprimary"},
                        context=context)
    assert res["ok"] is False and res["error_code"] == "task_subagent_not_allowed"
    assert "onlyprimary" in (res.get("content") or {}).get("detail", "") or \
        "subagent" in (res.get("content") or {}).get("detail", "")
    assert service.created == []

    res = dispatch_tool("task", {"prompt": "hi", "subagent_type": "ghost"},
                        context=context)
    assert res["ok"] is False and res["error_code"] == "task_subagent_not_allowed"


# --------------------------------------------------- 2. 工具子集精确 + dispatch 防御
class _SubsetService:
    def __init__(self, allowed):
        self._allowed = set(allowed)

    def effective_tool_names(self, _session):
        return set(self._allowed)


def test_dispatch_rejects_tool_outside_subset(root):
    context = {"service": _SubsetService({"read"}),
               "session": SimpleNamespace(agent="restricted")}
    res = dispatch_tool("bash", {"command": "echo hi"}, context=context)
    assert res["ok"] is False and res["error_code"] == "tool_not_allowed"
    detail = (res.get("content") or {}).get("detail", "")
    assert "bash" in detail and "allowed" in detail

    # 允许的工具继续走各自逻辑（不是被 dispatch 防御误杀）
    res = dispatch_tool("read", {"path": "missing.txt"}, context=context)
    assert res["error_code"] == "file_not_found"


def test_dispatch_unknown_tool_has_actionable_reason(root):
    res = dispatch_tool("definitely_not_a_tool", {}, context=None)
    assert res["ok"] is False and res["error_code"] == "tool_not_allowed"
    assert "未知工具" in (res.get("content") or {}).get("detail", "")


def test_dispatch_without_service_keeps_whitelist_behavior(root, monkeypatch):
    # f701_echo 是测试专用工具，需测试开关；生产面不含它（见 test_governance_file_tools）。
    monkeypatch.setenv("EUREKA_TEST_TOOL_F701", "1")
    res = dispatch_tool("f701_echo", {"text": "ping"}, context=None)
    assert res["ok"] is True and res["content"]["text"] == "ping"


def test_f701_echo_requires_test_switch(root, monkeypatch):
    monkeypatch.delenv("EUREKA_TEST_TOOL_F701", raising=False)
    res = dispatch_tool("f701_echo", {"text": "ping"}, context=None)
    assert res["ok"] is False and res["error_code"] == "tool_not_allowed"


# --------------------------------------------------- 3. P9 child 自配置
def test_custom_subagent_child_uses_own_locked_config(root, no_inflight):
    _write_agent(
        root, "locked", mode="subagent", model="openai/gpt-x", variant="high-x",
        eureka={"lock_model": True, "lock_variant": True,
                "restrict_tools": True, "allowed_tools": ["read", "task"]})
    service = _FakeTaskService()
    context = {"service": service, "session": _parent(root)}

    res = dispatch_tool("task", {"prompt": "do it", "subagent_type": "locked"},
                        context=context)
    assert res["ok"] is True and res["content"]["arm"] == "async"
    body = service.created[0]
    assert body["agent"] == "locked"
    assert body["model"] == {"provider": "openai", "model_id": "gpt-x",
                             "variant": "high-x"}
    assert body["title"].endswith("(@locked subagent)")
    assert service.prompts and service.prompts[0][0] == "ses_child_fake"


def test_custom_subagent_unlocked_inherits_parent(root, no_inflight):
    _write_agent(root, "unlocked", mode="subagent",
                 model="openai/other", variant="ignored",
                 eureka={"lock_model": False, "lock_variant": False})
    service = _FakeTaskService()
    context = {"service": service, "session": _parent(root)}

    res = dispatch_tool("task", {"prompt": "do it", "subagent_type": "unlocked"},
                        context=context)
    assert res["ok"] is True
    assert service.created[0]["model"] == {
        "provider": "p", "model_id": "m", "variant": "parent-var"}


def test_locked_model_without_prefix_keeps_parent_provider(root, no_inflight):
    _write_agent(root, "noprefix", mode="subagent", model="gpt-no-prefix",
                 eureka={"lock_model": True})
    service = _FakeTaskService()
    context = {"service": service, "session": _parent(root)}

    dispatch_tool("task", {"prompt": "do it", "subagent_type": "noprefix"},
                  context=context)
    # 锁模型但未锁 variant → model 取 agent、variant 继承父
    assert service.created[0]["model"] == {"provider": "p",
                                           "model_id": "gpt-no-prefix",
                                           "variant": "parent-var"}


def test_governance_and_general_child_unchanged(root, no_inflight):
    service = _FakeTaskService()
    context = {"service": service, "session": _parent(root)}

    for subagent, expected_agent in (("GN-004", "GN-004"),
                                     ("Geass", "Geass"),
                                     ("Homura", "Homura"),
                                     ("general", "eureka")):
        service.created.clear()
        res = dispatch_tool("task", {"prompt": "do it", "subagent_type": subagent},
                            context=context)
        assert res["ok"] is True
        body = service.created[0]
        assert body["agent"] == expected_agent
        # 治理三族 / general 行为不变：沿用父模型，不注入 variant
        assert body["model"] == {"provider": "p", "model_id": "m"}


# --------------------------------------------------- 4. 写面（G-TOOL-1 / D4）
def test_custom_agent_with_write_tool_can_write_non_public(root):
    ctx = {"session": SimpleNamespace(agent="myagent", allowed_tools=["write"])}
    res = dispatch_tool("write", {"path": "src/out.txt", "content": "x"}, context=ctx)
    assert res["ok"] is True and (root / "src" / "out.txt").read_text(
        encoding="utf-8") == "x"

    # 路径矩阵已简化为「仅 public/ 保护」：.anchors 不再有工具级路径限制。
    anchors = dispatch_tool("write", {"path": ".anchors/x.json", "content": "{}"},
                            context=ctx)
    assert anchors["ok"] is True

    public = dispatch_tool("write", {"path": "public/x.json", "content": "{}"},
                           context=ctx)
    assert public["error_code"] == "path_not_allowed"
    assert "Geass" in (public.get("content") or {}).get("detail", "")


def test_custom_agent_without_write_denied_by_tool_subset(root):
    ctx = {"service": _SubsetService({"read"}),
           "session": SimpleNamespace(agent="myagent", allowed_tools=["read"])}
    res = dispatch_tool("write", {"path": "src/out.txt", "content": "x"}, context=ctx)
    assert res["ok"] is False and res["error_code"] == "tool_not_allowed"
    assert not (root / "src" / "out.txt").exists()


# --------------------------------------------------- 5. 治理回归
def test_geass_public_write_regression(root):
    ctx = {"session": SimpleNamespace(agent="Geass")}
    res = dispatch_tool("write", {"path": "public/new.json", "content": '{"k":1}'},
                        context=ctx)
    assert res["ok"] is True
    assert (root / "public" / "new.json").read_text(encoding="utf-8") == '{"k":1}'

    # G-TOOL-1：Geass 全仓可写（public/ 之外也允许）。
    outside = dispatch_tool("write", {"path": "src/x.txt", "content": "x"}, context=ctx)
    assert outside["ok"] is True
