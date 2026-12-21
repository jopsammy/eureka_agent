"""独立验证叶：prompt 换 provider / 回合内冻结 语义的对抗性验收（不采信实现叶测试）。

人类唯一判据（逐字）：
    「在 agent 运行回合期间是同一 provider，但在再次人类输入并改变 provider 后，
      应该跟着改变」

本文件由独立验证叶**自行构造判据与用例**，直接驱动 ExecutionService + 真实
FakeEventPort 协议（关闭态只接受新 run opener），覆盖 A–I 对抗矩阵 + 红先证 + 源码未改证明。
实现叶的 ``test_prompt_model_follow.py`` 仅作背景，不作为本文件 PASS 依据。

判定口径：四值 PASS/FAIL/UNDECIDABLE/BLOCKED 不压扁；R-1 只评估不美化。

跑法（仓库根）：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_verify_model_follow_adv.py -q
"""

from __future__ import annotations

import hashlib
import os
import sys
import threading
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import (  # noqa: E402
    EVENT_AGENT_BOUND,
    EVENT_MODEL_SELECTED,
    ExecutionService,
)
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCallError, ModelCancelled, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_EXEC_PY = os.path.join(_HERE, "execution.py")
_EXEC_MD5_IMPORT = hashlib.md5(open(_EXEC_PY, "rb").read()).hexdigest()


def _md5(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


# --------------------------------------------------------------------------- runners
class _DoneRunner:
    """立即完成：一次 chat 返回无 tool_calls → completed 终态。"""

    stream = False

    def __init__(self):
        self.calls = []

    def status(self):
        return {"mode": "fake", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, tools=None, cancel=None, options=None, **kwargs):
        if cancel is not None and cancel.is_set():
            raise ModelCancelled()
        self.calls.append({"options": options})
        return ModelResponse(text="ok", tool_calls=[], usage={}, latency_ms=1,
                             http_status=200, model="fake")


class _FailRunner:
    """立即失败（不可重试码）→ failed 终态。"""

    stream = False

    def __init__(self):
        self.calls = []

    def status(self):
        return {"mode": "fake", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, tools=None, cancel=None, options=None, **kwargs):
        self.calls.append({"options": options})
        # model_auth_error 不在 MODEL_RETRYABLE_CODES 内 → 不重试，立即 failed。
        raise ModelCallError("model_auth_error", "forbidden", http_status=401)


class _GatedRunner:
    """阻塞直到 gate 打开；感知 cancel（interrupt）→ ModelCancelled。"""

    stream = False

    def __init__(self, gate: threading.Event):
        self.gate = gate
        self.entered = threading.Event()

    def status(self):
        return {"mode": "fake", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, tools=None, cancel=None, options=None, **kwargs):
        self.entered.set()
        deadline = time.monotonic() + 15.0
        while not self.gate.is_set():
            if cancel is not None and cancel.is_set():
                raise ModelCancelled()
            if time.monotonic() > deadline:
                raise ModelCallError("model_internal_error", "gate timeout")
            time.sleep(0.003)
        if cancel is not None and cancel.is_set():
            raise ModelCancelled()
        return ModelResponse(text="ok", tool_calls=[], usage={}, latency_ms=1,
                             http_status=200, model="fake")


class _ContractEventPort(FakeEventPort):
    """契约一致的事件面双：``FakeEventPort.release`` 缺 ``shard_id`` 形参，
    与 ``EventPort.release(*, session_id, executor_id, shard_id, fencing_token)``
    抽象签名不一致 → 生产 ``_release_lease_on_terminal_locked`` 传 ``shard_id`` 时
    静默 TypeError、终态 lease 释放失败。这是**既有测试双**缺陷（非本修复缺陷）；
    本验证用契约一致子类规避，以便真实驱动终态→重启路径。
    """

    def release(self, *, session_id, executor_id, fencing_token, shard_id=None):
        return super().release(session_id=session_id, executor_id=executor_id,
                               fencing_token=fencing_token)


class _ScriptedPool:
    """按序返回 runner，记录每次 (provider, model_id, variant) 解析。"""

    def __init__(self, runners):
        self._runners = list(runners)
        self._idx = 0
        self.resolved = []

    def resolve(self, provider, model_id, variant):
        self.resolved.append((provider, model_id, variant))
        runner = self._runners[min(self._idx, len(self._runners) - 1)]
        self._idx += 1
        return SimpleNamespace(runner=runner, options=None)


# --------------------------------------------------------------------------- harness
def _service(runners):
    port = _ContractEventPort()
    shard_pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                      manage_processes=False)
    controller = AepController(port, executor_id="exec-verify", pool=shard_pool)
    config = ExecConfig.from_env(env={
        "EUREKA_INSTANCE_ID": "inst-verify",
        "EUREKA_PROVIDER_CONTRACT": "",  # 不读真实契约；注入 fake provider pool
    })
    providers = _ScriptedPool(runners)
    service = ExecutionService(
        port=port, pool=shard_pool, controller=controller, config=config,
        runner=_DoneRunner(),  # 非 None → 走 model 路径（否则 legacy 合成事实）
        provider_pool=providers,
    )
    return SimpleNamespace(service=service, port=port, shard_pool=shard_pool,
                           config=config, providers=providers, controller=controller)


def _restart(rt, runners=None):
    """模拟进程重启：共享 durable port + shard pool，全新内存 ExecutionService。"""
    controller = AepController(rt.port, executor_id="exec-restart", pool=rt.shard_pool)
    providers = _ScriptedPool(runners or [_DoneRunner()])
    service = ExecutionService(
        port=rt.port, pool=rt.shard_pool, controller=controller, config=rt.config,
        runner=_DoneRunner(), provider_pool=providers,
    )
    return SimpleNamespace(service=service, port=rt.port, shard_pool=rt.shard_pool,
                           config=rt.config, providers=providers, controller=controller)


def _create(rt, sid, provider="pa", model_id="ma"):
    status, frame = rt.service.create_session({
        "model": {"provider": provider, "model_id": model_id},
        "session_id": sid,
    })
    assert status == 201, frame
    return frame


def _wait_state(rt, sid, state, timeout=8.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        cur = rt.service._get(sid).state
        if cur == state:
            return cur
        time.sleep(0.005)
    return rt.service._get(sid).state


def _join_worker(rt, sid, timeout=3.0):
    sess = rt.service._get(sid)
    worker = sess.worker
    if worker is not None and worker.is_alive() and worker is not threading.current_thread():
        worker.join(timeout=timeout)


def _await_terminal(rt, sid, timeout=8.0) -> str:
    state = _wait_state(rt, sid, "terminal", timeout)
    _join_worker(rt, sid)
    return state


def _prompt(rt, sid, text, model=None):
    body = {"text": text}
    if model is not None:
        body["model"] = model
    status, payload = rt.service.prompt(sid, body)
    assert status == 202, payload
    return payload


def _events(rt, sid):
    rows = rt.port.fetch_events(session_id=sid, after_seq=-1, limit=100000)
    return sorted(rows, key=lambda r: int(r["seq"]))


def _model_events(rt, sid):
    return [r for r in _events(rt, sid) if r.get("type") == EVENT_MODEL_SELECTED]


# =========================================================================== A
def test_A_terminal_completed_then_new_prompt_switches_provider():
    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")

    _prompt(rt, sid, "turn1")
    assert _await_terminal(rt, sid) == "terminal"
    assert rt.service._get(sid).terminal_reason == "completed"
    assert rt.providers.resolved == [("pa", "ma", None)], "首轮须用 A"

    _prompt(rt, sid, "turn2", {"provider": "pb", "model_id": "mb"})
    assert _await_terminal(rt, sid) == "terminal"
    assert rt.service._get(sid).terminal_reason == "completed"

    sess = rt.service._get(sid)
    assert sess.model == {"provider": "pb", "model_id": "mb"}, "会话绑定须更新为 B"
    assert rt.providers.resolved[-1] == ("pb", "mb", None), (
        "第 2 回合实际解析必须是 B（不得锁死 A）；实际=%r" % (rt.providers.resolved,))
    assert rt.providers.resolved[1] != rt.providers.resolved[0], "provider 必须真的变了"


# =========================================================================== B
def test_B_terminal_interrupted_then_new_prompt_switches_provider():
    gate = threading.Event()
    gated = _GatedRunner(gate)
    rt = _service([gated, _DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")

    _prompt(rt, sid, "turn1")
    assert gated.entered.wait(6.0), "worker 未进入模型调用（busy 未成立）"
    assert _wait_state(rt, sid, "busy", 6.0) == "busy"

    status, payload = rt.service.interrupt(sid, {})
    assert status == 202, payload
    assert payload.get("terminal_reason") == "interrupted"
    gate.set()
    assert _await_terminal(rt, sid) == "terminal"
    sess = rt.service._get(sid)
    assert sess.terminal_reason == "interrupted", "应为 interrupt 终态"

    _prompt(rt, sid, "turn2", {"provider": "pb", "model_id": "mb"})
    assert _await_terminal(rt, sid) == "terminal"
    assert sess.terminal_reason == "completed"
    assert rt.providers.resolved[-1] == ("pb", "mb", None), (
        "interrupt 终态后换 provider 必须跟随；实际=%r" % (rt.providers.resolved,))


# =========================================================================== C
def test_C_terminal_failed_then_new_prompt_switches_provider():
    rt = _service([_FailRunner(), _DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")

    _prompt(rt, sid, "turn1")
    assert _await_terminal(rt, sid) == "terminal"
    sess = rt.service._get(sid)
    assert sess.terminal_reason == "failed", "首轮应失败终态"
    assert sess.terminal_error_code == "model_auth_error"

    _prompt(rt, sid, "turn2", {"provider": "pb", "model_id": "mb"})
    assert _await_terminal(rt, sid) == "terminal"
    assert sess.terminal_reason == "completed"
    assert rt.providers.resolved[-1] == ("pb", "mb", None), (
        "failed 终态后换 provider 必须跟随；实际=%r" % (rt.providers.resolved,))


# =========================================================================== D
def test_D_terminal_bind_then_prompt_without_model_uses_new_binding_and_durable():
    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")
    _prompt(rt, sid, "turn1")
    assert _await_terminal(rt, sid) == "terminal"

    status, frame = rt.service.bind_agent(
        sid, "eureka", model={"provider": "pb", "model_id": "mb"})
    assert status == 200, frame
    assert frame["model"] == {"provider": "pb", "model_id": "mb"}, "内存读面须立即见 B"

    # 终态 bind 此刻应仍为「暂存」，durable 尚无 B（这是 deferred 设计）。
    durable_providers = [(r["data"].get("provider"), r["data"].get("model_id"))
                         for r in _model_events(rt, sid)]
    assert ("pb", "mb") not in durable_providers, (
        "终态 bind 尚未 prompt 前不得已 durable 落账（否则非 deferred 语义）")

    _prompt(rt, sid, "turn2")  # 不带 model
    assert _await_terminal(rt, sid) == "terminal"
    assert rt.providers.resolved[-1] == ("pb", "mb", None), (
        "终态 bind B + 不带 model 的 prompt 必须用 B；实际=%r" % (rt.providers.resolved,))

    # 绑定事件最终 durable 且读面可见 B。
    last_model = _model_events(rt, sid)[-1]
    assert (last_model["data"].get("provider"),
            last_model["data"].get("model_id")) == ("pb", "mb")
    assert rt.service._get(sid).frame()["model"] == {"provider": "pb", "model_id": "mb"}

    # 重建（模拟重启）后读面仍为 B（durable 已落账）。
    rt2 = _restart(rt)
    rt2.service.adopt_session({"session_id": sid})
    assert rt2.service._get(sid).model == {"provider": "pb", "model_id": "mb"}, (
        "重建后读面须为 B（durable 绑定已落账）")


# =========================================================================== E1
def test_E1_rebuild_then_prompt_with_new_provider_follows():
    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")
    _prompt(rt, sid, "turn1")
    assert _await_terminal(rt, sid) == "terminal"

    rt2 = _restart(rt)
    _prompt(rt2, sid, "turn2", {"provider": "pc", "model_id": "mc"})
    assert _await_terminal(rt2, sid) == "terminal"
    assert rt2.providers.resolved[-1] == ("pc", "mc", None), (
        "重建后 prompt 带新 provider 必须跟随；实际=%r" % (rt2.providers.resolved,))
    assert rt2.service._get(sid).model == {"provider": "pc", "model_id": "mc"}


# =========================================================================== E2 (R-1)
def test_E2_R1_terminal_bind_rebuild_then_prompt_without_model_reverts_to_stale():
    """R-1 实测（不美化）：终态 bind 的 durable 落账延到下次 prompt；
    若进程重启，暂存丢失 → 重建后 model 回退旧值 A，不带 model 的 prompt 用旧 A。

    这是 deferred 方案引入的已知残余（修复前终态 bind 会直接 EUREKA_SESSION_TERMINAL）。
    本用例断言「实际行为 = 回退旧值」，使缺口可复核、不可被美化。
    """
    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")
    _prompt(rt, sid, "turn1")
    assert _await_terminal(rt, sid) == "terminal"

    status, _ = rt.service.bind_agent(
        sid, "eureka", model={"provider": "pb", "model_id": "mb"})
    assert status == 200
    assert rt.service._get(sid).model == {"provider": "pb", "model_id": "mb"}

    rt2 = _restart(rt)
    rt2.service.adopt_session({"session_id": sid})
    rebuilt = rt2.service._get(sid)
    # R-1：暂存未 durable → 重建回退到出生模型 A（非 B）
    assert rebuilt.model == {"provider": "pa", "model_id": "ma"}, "R-1：重建后应回退旧值 A"
    assert rebuilt.model != {"provider": "pb", "model_id": "mb"}, "R-1：B 已丢失"

    _prompt(rt2, sid, "turn2")  # 不带 model
    assert _await_terminal(rt2, sid) == "terminal"
    assert rt2.providers.resolved[-1] == ("pa", "ma", None), (
        "R-1：重建后不带 model 的 prompt 实际用旧 A（缺口确认）")


# =========================================================================== F
def test_F_pressure_terminal_to_new_model_prompt_no_terminal_no_seq_break():
    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")

    # 先制造一个真实 completed 终态（此后每次都是 终态→带新 model 的 prompt）。
    _prompt(rt, sid, "warmup")
    assert _await_terminal(rt, sid) == "terminal"

    turns = []  # (message_id, expected_provider)
    for i in range(24):
        prov = "p%d" % (i % 4)
        mid = "m%d" % i
        payload = _prompt(rt, sid, "t%d" % i, {"provider": prov, "model_id": mid})
        assert _await_terminal(rt, sid) == "terminal", "第 %d 次终态未达成" % i
        assert rt.service._get(sid).terminal_reason == "completed"
        turns.append((payload["message_id"], prov))

    events = _events(rt, sid)
    seqs = [int(r["seq"]) for r in events]
    assert seqs[0] == 0
    assert seqs == list(range(seqs[0], seqs[0] + len(seqs))), (
        "事件序号出现断裂/重复：%r" % (seqs,))

    openers = {r["data"]["message_id"]: int(r["seq"])
               for r in events if r.get("type") == "message.user"}
    terminals = [int(r["seq"]) for r in events if r.get("type") == "session.terminal"]
    assert len(terminals) == 25, "终态数应 = warmup + 24 回合（每 run 恰好一次）"

    order_rows = []
    for idx, (mid, prov) in enumerate(turns):
        opener_seq = openers[mid]
        # 本 run 的终态：> opener 且严格早于下一 opener 的第一条 terminal。
        next_openers = [s for s in openers.values() if s > opener_seq]
        upper = min(next_openers) if next_openers else (max(seqs) + 1)
        run_terminals = [s for s in terminals if opener_seq < s < upper]
        assert len(run_terminals) == 1, "run %d terminal 数异常: %r" % (idx, run_terminals)
        term_seq = run_terminals[0]
        model_rows = [r for r in events
                      if r.get("type") == EVENT_MODEL_SELECTED
                      and opener_seq < int(r["seq"]) < term_seq]
        assert len(model_rows) == 1, (
            "run %d 应恰好一条 model.selected（在 opener 之后、terminal 之前），实际=%r"
            % (idx, [(r["data"].get("provider"), r["seq"]) for r in model_rows]))
        assert model_rows[0]["data"]["provider"] == prov, (
            "run %d durable model.selected 必须=本轮 provider；实际=%r"
            % (idx, model_rows[0]["data"]))
        order_rows.append((opener_seq, int(model_rows[0]["seq"]), term_seq))

    # 实际相对顺序：每次均为 opener < model.selected < terminal（终态路径稳定）。
    for o, m, t in order_rows:
        assert o < m < t, "稳定顺序应为 opener<model<terminal，实际=(%d,%d,%d)" % (o, m, t)
    # 记录实际顺序供报告（不依赖实现叶自述）。
    print("F actual ordering (opener, model.selected, terminal) x%d: %r"
          % (len(order_rows), order_rows[:3]))


# =========================================================================== G
def test_G_busy_freeze_409_and_queued_same_provider_prompt_keeps_binding():
    gate = threading.Event()
    gated = _GatedRunner(gate)
    rt = _service([gated, _DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")

    _prompt(rt, sid, "turn1")
    assert gated.entered.wait(6.0)
    assert _wait_state(rt, sid, "busy", 6.0) == "busy"
    sess = rt.service._get(sid)

    # (1) busy 中改 provider → 409 且绑定不半更新。
    with pytest.raises(ExecutionError) as exc:
        rt.service.prompt(sid, {"text": "swap", "model": {"provider": "pb", "model_id": "mb"}})
    assert exc.value.status == 409 and exc.value.details.get("reason") == "busy"
    assert sess.model == {"provider": "pa", "model_id": "ma"}, "busy 拒绝不得半更新绑定"

    # (2) busy 中同 provider prompt → 受理入队（202）。
    status, payload = rt.service.prompt(sid, {"text": "queued"})
    assert status == 202, payload
    assert sess.pending, "同 provider 的 busy prompt 应入队"

    gate.set()  # 释放第一回合；第二回合（Done）接管。
    assert _await_terminal(rt, sid, timeout=10.0) == "terminal"
    # 排队回合仍用当前绑定 A（不被中途换）。
    assert rt.providers.resolved[0] == ("pa", "ma", None)
    assert rt.providers.resolved[1] == ("pa", "ma", None), (
        "排队回合须沿用当前绑定 A；实际=%r" % (rt.providers.resolved,))
    assert sess.model == {"provider": "pa", "model_id": "ma"}


# =========================================================================== H
def test_H_idle_prompt_with_model_change_applies_with_original_event_order():
    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")  # 新建会话 = idle（非终态）

    payload = _prompt(rt, sid, "turn1", {"provider": "pb", "model_id": "mb"})
    sess = rt.service._get(sid)
    assert sess.model == {"provider": "pb", "model_id": "mb"}, "idle 变更须生效"
    assert _await_terminal(rt, sid) == "terminal"
    sess = rt.service._get(sid)
    assert sess.model == {"provider": "pb", "model_id": "mb"}, "idle 变更须生效"
    assert rt.providers.resolved[0] == ("pb", "mb", None), (
        "idle 变更须本轮即生效（实际解析=%r）" % (rt.providers.resolved,))

    opener_seq = next(int(r["seq"]) for r in _events(rt, sid)
                      if r.get("type") == "message.user"
                      and r["data"].get("message_id") == payload["message_id"])
    model_seq = next(int(r["seq"]) for r in _model_events(rt, sid)
                     if r["data"].get("provider") == "pb")
    # idle 路径维持「先绑定事件、后 opener」的原语义。
    assert model_seq < opener_seq, (
        "idle 路径应保持 model.selected 先于 opener（原语义）；实际 model=%d opener=%d"
        % (model_seq, opener_seq))


# =========================================================================== I
class _ListPort:
    def __init__(self, events):
        self._events = [dict(e) for e in events]

    def iter_events(self):
        return iter(list(self._events))

    def max_seq(self, aggregate_id):
        seqs = [int(e["seq"]) for e in self._events if e["aggregate_id"] == aggregate_id]
        return max(seqs) if seqs else -1


def test_I_readmodel_projection_consistent_idempotent_and_model_selected_not_misordered():
    from readmodel.projector import ReadModelProjector

    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")
    _prompt(rt, sid, "turn1", {"provider": "pb", "model_id": "mb"})
    assert _await_terminal(rt, sid) == "terminal"
    _prompt(rt, sid, "turn2", {"provider": "pc", "model_id": "mc"})  # 终态→prompt
    assert _await_terminal(rt, sid) == "terminal"

    events = _events(rt, sid)
    proj = ReadModelProjector(":memory:", event_source=_ListPort(events))
    first = proj.apply_many(events)
    assert first["applied"] == len(events), "首次投影应全部 applied；实际=%r" % (first,)
    snap = proj.snapshot()
    assert any(row["session_id"] == sid for row in snap["rm_terminal"]), \
        "session.terminal 应投影出 rm_terminal（无错序/孤儿）"
    wm = [row for row in snap["rm_watermark"] if row["aggregate_id"] == sid]
    assert wm and int(wm[0]["projected_seq"]) == int(events[-1]["seq"]), \
        "水位应推进到最大 seq"

    # 重放幂等：session.model.selected 等 add-only 事件不产生重复投影。
    second = proj.apply_many(events)
    assert second["applied"] == 0 and second["skipped_out_of_order"] == len(events), (
        "重放应全部 skipped（幂等、无重复投影）；实际=%r" % (second,))
    proj.close()

    # 重放后 model 视图 == 最终绑定（durable 已落账，走 prompt 携带路径）。
    rt2 = _restart(rt)
    rt2.service.adopt_session({"session_id": sid})
    assert rt2.service._get(sid).model == {"provider": "pc", "model_id": "mc"}, (
        "重放后 model 视图须等于最终绑定 C")


# =========================================================================== 红先证
def test_red_first_old_ordering_hits_session_terminal_then_current_path_green():
    """红先证：证明「若非终态路径直接对关闭 run 追加绑定事件（旧顺序）」必红；
    再证明当前修复路径（opener 先行）为绿。不修改源码。

    反事实注入方式：直接以旧顺序调用 ``_durable_append_locked``（绑定事件先于 opener），
    由真实 FakeEventPort 关闭态规则拒绝 → 即旧实现会撞上的 EUREKA_SESSION_TERMINAL。
    运行前后校验 execution.py MD5 不变（无持久改动可还原）。
    """
    rt = _service([_DoneRunner()])
    sid = new_session_id()
    _create(rt, sid, "pa", "ma")
    _prompt(rt, sid, "turn1")
    assert _await_terminal(rt, sid) == "terminal"

    sess = rt.service._get(sid)
    with sess.lock:
        # 旧顺序：关闭 run 上直接 append 绑定事件（opener 尚未落账）→ 结构性拒绝。
        with pytest.raises(ExecutionError) as red:
            rt.service._durable_append_locked(
                sess, EVENT_MODEL_SELECTED,
                rt.service._model_event_data(sess, source="prompt"))
    assert red.value.code == "EUREKA_SESSION_TERMINAL", (
        "红先证失败：旧顺序未被关闭态拒绝，实际=%r" % (red.value.code,))

    # 绿：当前修复路径（先 opener 再绑定事件）→ 受理且跟随新 provider。
    _prompt(rt, sid, "turn2", {"provider": "pb", "model_id": "mb"})
    assert _await_terminal(rt, sid) == "terminal"
    assert rt.providers.resolved[-1] == ("pb", "mb", None)
    assert rt.service._get(sid).terminal_reason == "completed"

    # 还原证明：源码从未被本进程改写。
    assert _md5(_EXEC_PY) == _EXEC_MD5_IMPORT, "execution.py 在验证期间被改动（应还原）"


def test_execution_source_unchanged_by_verification():
    """独立证据：整个验证进程未修改 execution.py（哈希不变）。"""
    assert _md5(_EXEC_PY) == _EXEC_MD5_IMPORT
