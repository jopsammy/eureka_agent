"""f45 P6 / FC5：execution + router 的 agent 绑定 / 模型·variant·锁 / durable 重放。

覆盖：
1. create：缺省 agent=eureka；未知/非法 agent → 400；subagent-only → 400；锁定/工具描述入库；
2. prompt：可选 agent/model/variant 更新会话绑定并落 durable 事件；未给出沿用会话；
3. bind_agent：绑定/解绑、busy → 409、未知 → 400、durable 事件形状；
4. _model_chat：lock_model/lock_variant 覆盖会话；否则继承；variant→options 透传；
5. durable 重放：新服务实例 adopt 从账本恢复 agent/model/variant/锁（不信任 body）；
6. effective_tool_names：eureka=全量 / restrict=精确子集 / 未知=拒绝全部。

时间墙：``session/conftest.py``（单例 ≤30s / 整轮 ≤120s）。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest
import yaml

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from agent_registry import AgentRegistry  # noqa: E402
from builtin_tools import ALLOWED_TOOL_NAMES  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import (EVENT_AGENT_BOUND, EVENT_MODEL_SELECTED,  # noqa: E402
                       ExecutionService)
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_message_id, new_session_id  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


# --------------------------------------------------------------------- helpers
def _write_agent(tmp_path, agent_id: str, **fields) -> None:
    meta = {"description": fields.pop("description", f"{agent_id} agent")}
    meta.update(fields)
    front = yaml.safe_dump(meta, sort_keys=False).strip()
    directory = tmp_path / ".eureka" / "agents"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{agent_id}.md").write_text(
        f"---\n{front}\n---\nYou are {agent_id}.\n", encoding="utf-8")


def _service(tmp_path, *, port=None, runner=None, provider_pool=None):
    port = port or FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2),
                manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "0",
        "EUREKA_TURN_STEP_MS": "0",
        "EUREKA_INSTANCE_ID": "inst-f45-p6",
        "EUREKA_PROVIDER_CONTRACT": "",  # 不读真实契约；测试注入 provider_pool
    })
    registry = AgentRegistry(repo_root=str(tmp_path))
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner,
                               agent_registry=registry, provider_pool=provider_pool)
    return SimpleNamespace(service=service, port=port, pool=pool,
                           controller=controller, config=config, registry=registry)


def _create(rt, *, agent=None, model=None, session_id=None):
    body = {"model": model or {"provider": "p", "model_id": "m"}}
    if agent is not None:
        body["agent"] = agent
    if session_id is not None:
        body["session_id"] = session_id
    return rt.service.create_session(body)


def _events(rt, sid):
    return rt.port.fetch_events(session_id=sid, after_seq=-1, limit=5000)


def _of_type(rt, sid, event_type):
    return [row for row in _events(rt, sid) if row.get("type") == event_type]


class _RecordingRunner:
    stream = False

    def __init__(self):
        self.calls = []

    def chat(self, messages, tools=None, cancel=None, options=None, **kwargs):
        self.calls.append({"messages": messages, "tools": tools, "options": options})
        return "fake-response"


class _FakeProviderPool:
    def __init__(self):
        self.resolved = []
        self.runners = []

    def resolve(self, provider, model_id, variant):
        runner = _RecordingRunner()
        self.runners.append(runner)
        self.resolved.append((provider, model_id, variant))
        return SimpleNamespace(runner=runner, options={"reasoning_effort": "high"})


# ------------------------------------------------------------------- 1. create
def test_create_defaults_to_eureka(tmp_path):
    rt = _service(tmp_path)
    sid = new_session_id()
    status, frame = _create(rt, session_id=sid)
    assert status == 201
    assert frame["agent"] == "eureka"
    sess = rt.service._get(sid)
    assert sess.agent == "eureka"
    assert sess.lock_model is False and sess.restrict_tools is False


def test_create_custom_agent_stores_profile(tmp_path):
    _write_agent(tmp_path, "locked", model="openai/gpt-5", variant="high",
                 eureka={"lock_model": True, "lock_variant": True,
                         "restrict_tools": True, "allowed_tools": ["read", "write"]})
    rt = _service(tmp_path)
    sid = new_session_id()
    status, frame = _create(rt, agent="locked", session_id=sid)
    assert status == 201
    assert frame["agent"] == "locked"
    sess = rt.service._get(sid)
    assert sess.agent_model == "openai/gpt-5"
    assert sess.agent_variant == "high"
    assert sess.lock_model is True and sess.lock_variant is True
    assert sess.restrict_tools is True
    assert sess.allowed_tools == ["read", "write"]


def test_create_unknown_agent_rejected_400(tmp_path):
    rt = _service(tmp_path)
    with pytest.raises(ExecutionError) as exc:
        _create(rt, agent="ghost")
    assert exc.value.status == 400
    assert exc.value.details["field"] == "agent"


def test_create_subagent_only_agent_rejected_400(tmp_path):
    _write_agent(tmp_path, "subby", mode="subagent")
    rt = _service(tmp_path)
    with pytest.raises(ExecutionError) as exc:
        _create(rt, agent="subby")
    assert exc.value.status == 400
    assert exc.value.details.get("mode") == "subagent"


# ------------------------------------------------------------------- 2. prompt
def test_prompt_binding_updates_session_and_writes_events(tmp_path):
    _write_agent(tmp_path, "plain")
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="eureka", session_id=sid)

    status, payload = rt.service.prompt(sid, {
        "text": "hello",
        "agent": "plain",
        "model": {"provider": "p2", "model_id": "m2"},
        "variant": "low",
    })
    assert status == 202, payload
    sess = rt.service._get(sid)
    assert sess.agent == "plain"
    assert sess.model == {"provider": "p2", "model_id": "m2"}
    assert sess.variant == "low"

    agent_events = _of_type(rt, sid, EVENT_AGENT_BOUND)
    assert len(agent_events) == 1
    data = agent_events[0]["data"]
    assert data["agent"] == "plain" and data["source"] == "prompt"
    model_events = _of_type(rt, sid, EVENT_MODEL_SELECTED)
    assert len(model_events) == 1
    assert model_events[0]["data"]["provider"] == "p2"
    assert model_events[0]["data"]["model_id"] == "m2"
    assert model_events[0]["data"]["variant"] == "low"


def test_prompt_without_binding_inherits_session(tmp_path):
    _write_agent(tmp_path, "plain")
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="plain", session_id=sid)
    rt.service.prompt(sid, {"text": "hi"})
    sess = rt.service._get(sid)
    assert sess.agent == "plain"
    assert _of_type(rt, sid, EVENT_AGENT_BOUND) == []


# --------------------------------------------------------------- 3. bind_agent
def test_bind_agent_writes_durable_events(tmp_path):
    _write_agent(tmp_path, "locked", model="openai/gpt-5",
                 eureka={"lock_model": True, "restrict_tools": True,
                         "allowed_tools": ["read"]})
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="eureka", session_id=sid)

    status, frame = rt.service.bind_agent(sid, "locked")
    assert status == 200
    assert frame["agent"] == "locked"
    sess = rt.service._get(sid)
    assert sess.lock_model is True
    assert sess.agent_model == "openai/gpt-5"
    events = _of_type(rt, sid, EVENT_AGENT_BOUND)
    assert events[-1]["data"]["agent"] == "locked"
    assert events[-1]["data"]["lock_model"] is True
    assert events[-1]["data"]["allowed_tools"] == ["read"]


def test_bind_agent_unbind_to_eureka(tmp_path):
    _write_agent(tmp_path, "plain")
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="plain", session_id=sid)
    status, frame = rt.service.bind_agent(sid, "eureka")
    assert status == 200
    assert frame["agent"] == "eureka"
    assert rt.service._get(sid).restrict_tools is False


def test_bind_agent_busy_returns_409(tmp_path):
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="eureka", session_id=sid)
    sess = rt.service._get(sid)
    with sess.lock:
        sess.state = "busy"
    with pytest.raises(ExecutionError) as exc:
        rt.service.bind_agent(sid, "eureka")
    assert exc.value.status == 409
    assert exc.value.details.get("reason") == "busy"


def test_bind_agent_unknown_rejected_400(tmp_path):
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="eureka", session_id=sid)
    with pytest.raises(ExecutionError) as exc:
        rt.service.bind_agent(sid, "ghost")
    assert exc.value.status == 400


def test_prompt_binding_change_busy_returns_409(tmp_path):
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="eureka", session_id=sid)
    sess = rt.service._get(sid)
    with sess.lock:
        sess.state = "busy"
    with pytest.raises(ExecutionError) as exc:
        rt.service.prompt(sid, {"text": "x", "variant": "low"})
    assert exc.value.status == 409


# -------------------------------------------------- 4. lock/variant resolution
def test_model_chat_lock_overrides_session(tmp_path):
    _write_agent(tmp_path, "locked", model="openai/gpt-5", variant="high",
                 eureka={"lock_model": True, "lock_variant": True})
    fake_pool = _FakeProviderPool()
    rt = _service(tmp_path, provider_pool=fake_pool)
    sid = new_session_id()
    _create(rt, agent="locked", model={"provider": "session-p", "model_id": "session-m"},
            session_id=sid)
    sess = rt.service._get(sid)

    response, stream_state = rt.service._model_chat(
        sess, new_message_id(), [{"role": "user", "content": "hi"}], None)
    assert response == "fake-response" and stream_state is None
    assert fake_pool.resolved == [("openai", "gpt-5", "high")]
    assert fake_pool.runners[0].calls[0]["options"] == {"reasoning_effort": "high"}


def test_model_chat_inherits_session_when_unlocked(tmp_path):
    _write_agent(tmp_path, "plain")
    fake_pool = _FakeProviderPool()
    rt = _service(tmp_path, provider_pool=fake_pool)
    sid = new_session_id()
    _create(rt, agent="plain", model={"provider": "p", "model_id": "m"}, session_id=sid)
    rt.service.bind_agent(sid, "plain", variant="low")
    sess = rt.service._get(sid)

    rt.service._model_chat(sess, new_message_id(),
                           [{"role": "user", "content": "hi"}], None)
    assert fake_pool.resolved == [("p", "m", "low")]


def test_model_chat_locked_missing_is_typed_error(tmp_path):
    # 运行期第二道守卫（execution._effective_model）仍 fail-loud：lock_model=true
    # 而 agent_model 缺失 → typed 错误（不回落会话模型）。加载期预检
    # （agent_registry）会先拦非法配置，故此处直接构造运行态，单测 execution 的守卫。
    _write_agent(tmp_path, "plain")
    rt = _service(tmp_path, provider_pool=_FakeProviderPool())
    sid = new_session_id()
    _create(rt, agent="plain", session_id=sid)
    sess = rt.service._get(sid)
    sess.lock_model = True
    sess.agent_model = None
    from model_runner import ModelBlockedError
    with pytest.raises(ModelBlockedError) as exc:
        rt.service._model_chat(sess, new_message_id(),
                               [{"role": "user", "content": "hi"}], None)
    assert exc.value.code == "agent_model_locked_missing"


# ------------------------------------------------------------- 5. durable replay
def test_durable_replay_restores_binding(tmp_path):
    _write_agent(tmp_path, "locked", model="openai/gpt-5", variant="high",
                 eureka={"lock_model": True, "lock_variant": True,
                         "restrict_tools": True, "allowed_tools": ["read"]})
    rt = _service(tmp_path)
    sid = new_session_id()
    _create(rt, agent="eureka", session_id=sid)
    rt.service.bind_agent(sid, "locked")

    # 新实例（不同内存表）重用同一账本：adopt 从 durable 恢复，不信任 body。
    rt2 = _service(tmp_path, port=rt.port)
    status, payload = rt2.service.adopt_session({
        "session_id": sid, "agent": "eureka",
        "model": {"provider": "bogus", "model_id": "bogus"}})
    assert status == 200, payload
    sess = rt2.service._get(sid)
    assert sess.agent == "locked"
    assert sess.lock_model is True and sess.lock_variant is True
    assert sess.agent_model == "openai/gpt-5"
    assert sess.agent_variant == "high"
    assert sess.allowed_tools == ["read"]


# ------------------------------------------------------------ 6. tool subsets
def test_effective_tool_names_subset(tmp_path):
    _write_agent(tmp_path, "restricted",
                 eureka={"restrict_tools": True,
                         "allowed_tools": ["read", "write", "not_a_tool"]})
    rt = _service(tmp_path)

    eureka_sid = new_session_id()
    _create(rt, agent="eureka", session_id=eureka_sid)
    assert rt.service.effective_tool_names(rt.service._get(eureka_sid)) == set(ALLOWED_TOOL_NAMES)

    rid = new_session_id()
    _create(rt, agent="restricted", session_id=rid)
    assert rt.service.effective_tool_names(rt.service._get(rid)) == {"read", "write"}

    ghost = SimpleNamespace(agent="ghost", restrict_tools=False, allowed_tools=[])
    assert rt.service.effective_tool_names(ghost) == set()
