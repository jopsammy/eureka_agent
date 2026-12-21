"""prompt-level model 跟随语义回归（人类诉求：新回合换 provider 须跟随）。

判据（a–e，见 `.trae/documents/20261209_模块i_prompt模型跟随语义.md`）：
- a. 会话以 A 创建 → 一回合 terminal → 新 prompt 携带 B（provider 亦变）→ 本轮
  解析/实际调用的 provider/model 必须是 B，不得锁死 A。
- b. 会话以 A 创建 → terminal → bind_agent(model B) → 下一回合必须是 B。
- c. 回合 busy 冻结：busy 下 prompt 携带变更 model → 409 且会话绑定保持原值
  （不半更新）；busy 下同 model prompt → 不因 model 字段被 409。
- d. 同 provider 不同 model / 不同 provider 同 model 两种切换都须识别为变更并生效。
- e. prompt 不带 model → 沿用会话绑定（旧行为不变）。

约束：单测不依赖真实 provider/网络（fake provider pool + fake runner）；单 case ≤30s。

跑法（仓库根）：
    python -m pytest "modules/模块i_EurekaProkaryon/session/test_prompt_model_follow.py" -q
"""

from __future__ import annotations

import os
import sys
import threading
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import EVENT_MODEL_SELECTED, ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_CASE_WALL_S = 30.0


def _hard_abort():
    sys.stderr.write("TIME_WALL_ABORT: whole-run exceeded %ss\n" % _CASE_WALL_S)
    sys.stderr.flush()
    os._exit(3)


@pytest.fixture(autouse=True)
def _case_wall():
    timer = threading.Timer(_CASE_WALL_S, _hard_abort)
    timer.daemon = True
    timer.start()
    started = time.monotonic()
    try:
        yield
    finally:
        timer.cancel()
    elapsed = time.monotonic() - started
    assert elapsed <= _CASE_WALL_S, "单 case 超墙：%.1fs > %.1fs" % (elapsed, _CASE_WALL_S)


class _TurnRunner:
    """terminating runner：一次 chat 返回无 tool_calls → 回合即完成（terminal）。"""

    stream = False

    def __init__(self) -> None:
        self.calls: list = []

    def status(self) -> dict:
        return {"mode": "fake", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, tools=None, cancel=None, options=None, **kwargs):
        self.calls.append({"messages": messages, "options": options})
        return ModelResponse(text="reply", tool_calls=[], usage={},
                             latency_ms=1, http_status=200, model="fake")


class _RecordingProviderPool:
    """记录每次 (provider, model_id, variant) 解析；返回可终止回合的 runner。"""

    def __init__(self) -> None:
        self.resolved: list[tuple] = []
        self.runners: list[_TurnRunner] = []

    def resolve(self, provider, model_id, variant):
        runner = _TurnRunner()
        self.runners.append(runner)
        self.resolved.append((provider, model_id, variant))
        return SimpleNamespace(runner=runner, options=None)


def _service():
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec-follow", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_INSTANCE_ID": "inst-follow",
        "EUREKA_PROVIDER_CONTRACT": "",  # 不读真实契约；注入 fake provider pool
    })
    fake_pool = _RecordingProviderPool()
    service = ExecutionService(
        port=port, pool=pool, controller=controller, config=config,
        runner=_TurnRunner(),  # 非 None 以走 model 路径；实际 runner 由 provider pool 解析
        provider_pool=fake_pool,
    )
    return SimpleNamespace(service=service, port=port, pool=fake_pool)


def _create(rt, sid, *, provider, model_id):
    status, frame = rt.service.create_session({
        "model": {"provider": provider, "model_id": model_id},
        "session_id": sid,
    })
    assert status == 201, frame
    return frame


def _wait_terminal(rt, sid, timeout: float = 5.0) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = rt.service._get(sid).state
        if state == "terminal":
            return state
        time.sleep(0.01)
    return rt.service._get(sid).state


def _model_events(rt, sid):
    return [row for row in rt.port.fetch_events(session_id=sid, after_seq=-1, limit=5000)
            if row.get("type") == EVENT_MODEL_SELECTED]


# ------------------------------------------------------------------------- a
def test_new_prompt_after_terminal_switches_provider_and_model():
    """人类核心场景：回合结束后换 provider/model → 下回合必须跟随，不锁死首轮。"""
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="pa", model_id="ma")

    status, _ = rt.service.prompt(sid, {"text": "turn1"})
    assert status == 202
    assert _wait_terminal(rt, sid) == "terminal"
    assert rt.pool.resolved == [("pa", "ma", None)], "首轮须用会话绑定的 A"

    status, _ = rt.service.prompt(
        sid, {"text": "turn2", "model": {"provider": "pb", "model_id": "mb"}})
    assert status == 202
    assert _wait_terminal(rt, sid) == "terminal"

    sess = rt.service._get(sid)
    assert sess.model == {"provider": "pb", "model_id": "mb"}, "会话绑定须更新为 B"
    assert rt.service._effective_model(sess)[:2] == ("pb", "mb")
    assert rt.pool.resolved[-1] == ("pb", "mb", None), (
        "第 2 回合实际解析到的 provider/model 必须是 B（不得锁死 A）；实际=%r"
        % (rt.pool.resolved,))


# ------------------------------------------------------------------------- b
def test_bind_agent_model_switch_applies_next_turn():
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="pa", model_id="ma")
    rt.service.prompt(sid, {"text": "turn1"})
    assert _wait_terminal(rt, sid) == "terminal"

    status, frame = rt.service.bind_agent(
        sid, "eureka", model={"provider": "pb", "model_id": "mb"})
    assert status == 200, frame
    assert frame["model"] == {"provider": "pb", "model_id": "mb"}

    rt.service.prompt(sid, {"text": "turn2"})
    assert _wait_terminal(rt, sid) == "terminal"
    assert rt.pool.resolved[-1] == ("pb", "mb", None), (
        "bind_agent 换 model 后下一回合须用 B；实际=%r" % (rt.pool.resolved,))


# ------------------------------------------------------------------------- c
def test_busy_model_change_409_and_binding_preserved():
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="pa", model_id="ma")
    sess = rt.service._get(sid)
    with sess.lock:
        sess.state = "busy"

    with pytest.raises(ExecutionError) as exc:
        rt.service.prompt(sid, {"text": "x",
                                "model": {"provider": "pb", "model_id": "mb"}})
    assert exc.value.status == 409
    assert exc.value.details.get("reason") == "busy"
    # 关键：绑定不得被半更新（仍为 A）
    assert sess.model == {"provider": "pa", "model_id": "ma"}, "busy 拒绝不得半更新绑定"


def test_busy_same_model_prompt_not_conflicted():
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="pa", model_id="ma")
    sess = rt.service._get(sid)
    with sess.lock:
        sess.state = "busy"

    # 同 model（显式携带）在 busy 下不得因 model 字段被 409；应被受理入队。
    status, payload = rt.service.prompt(
        sid, {"text": "y", "model": {"provider": "pa", "model_id": "ma"}})
    assert status == 202, payload
    assert sess.model == {"provider": "pa", "model_id": "ma"}


# ------------------------------------------------------------------------- d
def test_same_provider_diff_model_change_applies():
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="p", model_id="m1")
    assert _model_events(rt, sid) == []

    rt.service.prompt(sid, {"text": "t", "model": {"provider": "p", "model_id": "m2"}})
    sess = rt.service._get(sid)
    assert sess.model == {"provider": "p", "model_id": "m2"}
    assert rt.service._effective_model(sess)[:2] == ("p", "m2")
    events = _model_events(rt, sid)
    assert len(events) == 1 and events[0]["data"]["model_id"] == "m2", (
        "同 provider 不同 model 必须被识别为变更并落 selected 事件")


def test_diff_provider_same_model_change_applies():
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="p1", model_id="m")

    rt.service.prompt(sid, {"text": "t", "model": {"provider": "p2", "model_id": "m"}})
    sess = rt.service._get(sid)
    assert sess.model == {"provider": "p2", "model_id": "m"}
    assert rt.service._effective_model(sess)[:2] == ("p2", "m")
    events = _model_events(rt, sid)
    assert len(events) == 1 and events[0]["data"]["provider"] == "p2", (
        "不同 provider 同 model 必须被识别为变更并落 selected 事件")


def test_prompt_accepts_opencode_model_shape():
    """prompt route 不过 _project_model_body；{id, providerID} 必须由 _normalize_model 吃下。"""
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="pa", model_id="ma")

    rt.service.prompt(sid, {"text": "t",
                            "model": {"id": "mb", "providerID": "pb"}})
    sess = rt.service._get(sid)
    assert sess.model == {"provider": "pb", "model_id": "mb"}
    assert rt.service._effective_model(sess)[:2] == ("pb", "mb")


# ------------------------------------------------------------------------- e
def test_prompt_without_model_inherits_binding():
    rt = _service()
    sid = new_session_id()
    _create(rt, sid, provider="pa", model_id="ma")

    rt.service.prompt(sid, {"text": "t1"})
    assert _wait_terminal(rt, sid) == "terminal"
    sess = rt.service._get(sid)
    assert sess.model == {"provider": "pa", "model_id": "ma"}, "不带 model 须沿用会话绑定"
    assert rt.service._effective_model(sess)[:2] == ("pa", "ma")
    assert _model_events(rt, sid) == [], "未给 model 不得发 model.selected 事件"
    assert rt.pool.resolved[-1] == ("pa", "ma", None)
