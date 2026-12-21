# -*- coding: utf-8 -*-
"""L-KM RED/GREEN：sess.prompts 幂等热缓存有界化。

判据（绑定执行面内核，不依赖真实网关）：
  1. prompt_cache_max=8 时，20 回合后 len(sess.prompts) <= 8（有界）。
  2. prompt_cache_max=0 时保持旧行为（无界）。
  3. 幂等窗口内同 message_id 重放：返回既有受理结果，不新增消息节点。
  4. 消息历史读取语义不变（messages() 仍返回全量 user+assistant）。
  5. ExecConfig env 解析：EUREKA_PROMPT_CACHE_MAX 生效 / 缺省 512 / 0 合法。
"""
from __future__ import annotations

import os
import sys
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
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


def _make_service(cap: int | None = None) -> SimpleNamespace:
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1,
                           target_sessions_per_shard=10_000_000),
                manage_processes=False)
    controller = AepController(port, executor_id="lkm-test", pool=pool)
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "0",
        "EUREKA_INSTANCE_ID": "lkm-test",
        "EUREKA_AEP_CONTROL": "0",
    })
    if cap is not None:
        cfg.prompt_cache_max = int(cap)
    svc = ExecutionService(port=port, pool=pool, controller=controller,
                           config=cfg, runner=None)
    return SimpleNamespace(svc=svc, port=port, pool=pool, controller=controller, config=cfg)


def _create(svc: ExecutionService, sid: str = "ses_lkm00000000000000000001") -> str:
    status, frame = svc.create_session({
        "session_id": sid, "agent": "eureka",
        "model": {"provider": "stub", "model_id": "stub-1"}})
    assert status in (200, 201), frame
    return frame["session_id"]


def _wait_terminal(svc: ExecutionService, sid: str, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if svc._get(sid).state == "terminal":
            return
        time.sleep(0.002)
    raise AssertionError("session %s did not reach terminal" % sid)


def _turn(svc: ExecutionService, sid: str, text: str, message_id: str | None = None):
    body = {"text": text}
    if message_id is not None:
        body["message_id"] = message_id
    status, result = svc.prompt(sid, body)
    _wait_terminal(svc, sid)
    return status, result


def test_prompts_bounded_by_config_cap():
    rt = _make_service(cap=8)
    sid = _create(rt.svc)
    for i in range(20):
        _turn(rt.svc, sid, "turn-%02d" % i)
    sess = rt.svc._get(sid)
    assert len(sess.messages) == 40, "messages must keep full history (2/turn)"
    assert len(sess.prompts) <= 8, "prompts cache exceeded cap: %d" % len(sess.prompts)
    assert len(sess.prompts) == 8, "FIFO should fill to cap: %d" % len(sess.prompts)


def test_prompts_unbounded_when_cap_zero():
    rt = _make_service(cap=0)
    sid = _create(rt.svc)
    for i in range(12):
        _turn(rt.svc, sid, "z-%02d" % i)
    assert len(rt.svc._get(sid).prompts) == 12


def test_idempotent_replay_within_window():
    rt = _make_service(cap=8)
    sid = _create(rt.svc)
    status, first = _turn(rt.svc, sid, "hello-idem")
    assert status == 202
    mid = first["message_id"]
    msgs_before = len(rt.svc._get(sid).messages)
    status2, replay = _turn(rt.svc, sid, "hello-idem", message_id=mid)
    assert status2 == 200, "replay must return existing admission (200)"
    assert replay["message_id"] == mid
    assert replay["admitted_seq"] == first["admitted_seq"]
    assert len(rt.svc._get(sid).messages) == msgs_before, "replay must not append message"


def test_history_read_semantics_preserved():
    rt = _make_service(cap=8)
    sid = _create(rt.svc)
    for i in range(5):
        _turn(rt.svc, sid, "hist-%02d" % i)
    view = rt.svc.messages(sid, -1, 200)
    assert len(view["messages"]) == 10, "history read must return all user+assistant"


def test_config_env_parsing():
    assert ExecConfig.from_env(env={}).prompt_cache_max == 512
    assert ExecConfig.from_env(env={"EUREKA_PROMPT_CACHE_MAX": "7"}).prompt_cache_max == 7
    assert ExecConfig.from_env(env={"EUREKA_PROMPT_CACHE_MAX": "0"}).prompt_cache_max == 0
    assert ExecConfig.from_env(env={"EUREKA_PROMPT_CACHE_MAX": "-5"}).prompt_cache_max == 0
