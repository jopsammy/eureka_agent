"""敏感性（红先证等价）探针：不改产品码，用运行时变异验证 test_summarize_failure.py 的断言能咬住缺陷。

M1「失败未收口」缺陷：opener 之后失败不写 terminal(failed) → C1-b 断言必须变红。
M2「失败残留 busy」缺陷：失败后会话留在 busy → C3 断言必须变红。
M3 差分对照：同一路径只改摘要文本（非空 vs 仅空白）→ 成功/失败必须分叉（证明空摘要判据生效，
   而非「这条路径本来就不写事件」）。
每个变异都要求「断言确实变红」，否则说明测试无鉴别力。
"""

from __future__ import annotations

import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
_SESSION = os.path.join(_REPO, "modules", "模块i_EurekaProkaryon", "session")
_MODULE = os.path.dirname(_SESSION)
for _p in (_SESSION, _MODULE, os.path.join(_MODULE, "aep"), os.path.join(_MODULE, "arms")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from errors import ExecutionError  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCallError, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}
_RESULTS: list[tuple[str, str, str]] = []


class _Runner:
    def __init__(self, steps):
        self._steps = list(steps)
        self.calls = 0

    def chat(self, messages, tools=None, cancel=None, options=None):
        self.calls += 1
        item = self._steps[min(self.calls - 1, len(self._steps) - 1)]
        if isinstance(item, Exception):
            raise item
        return ModelResponse(text=item)


def _service(runner):
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    cfg = ExecConfig.from_env(env={"EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "5",
                                   "EUREKA_INSTANCE_ID": "inst-mut", "EUREKA_AEP_CONTROL": "1"})
    os.environ.pop("EUREKA_PROVIDER_CONTRACT", None)
    return ExecutionService(port=port, pool=pool, controller=controller, config=cfg,
                            runner=runner), port


def _seed(service, sid):
    service.create_session({"agent": "eureka", "model": dict(_MODEL), "session_id": sid})
    service.prompt(sid, {"text": "hello"})
    for _ in range(500):
        if service.state(sid).get("state") == "terminal":
            return sid
        time.sleep(0.01)
    raise AssertionError("prompt 未到终态")


def _expect_red(name, defect, check):
    """跑 check()（内容 = 测试里的断言）。缺陷存在时断言应抛错 → 记为可检出（红）。"""
    try:
        check()
    except Exception as exc:  # noqa: BLE001
        _RESULTS.append((name, defect, f"DETECTED(red): {type(exc).__name__}: {exc}"))
        return
    _RESULTS.append((name, defect, "NOT-DETECTED(green) → 该测试无鉴别力"))


# ---- M1：opener 后失败不收口（把失败补写 terminal 的 __terminate_locked 变空操作）
def m1():
    svc, _ = _service(_Runner(["assistant-answer", "S"]))
    sid = _seed(svc, "ses_" + "m" * 20)
    real_append = svc._durable_append_locked

    def boom(sess, event_type, data):
        if event_type == "session.compaction":
            raise OSError("注入故障")
        return real_append(sess, event_type, data)

    svc._durable_append_locked = boom
    svc._terminate_locked = lambda sess, reason, **kw: None  # 缺陷：失败收口被吞
    try:
        svc.summarize(sid, {})
    except Exception:  # noqa: BLE001
        pass

    def check():
        events = svc.port.events_for(sid)
        assert events[-1]["type"] == "session.terminal", f"末事件={events[-1]['type']}"
        assert events[-1]["data"]["reason"] == "failed"

    _expect_red("C1-b", "opener 后失败不写 terminal(failed)", check)
    svc._durable_append_locked = real_append


# ---- M2：失败后残留 busy
def m2():
    svc, _ = _service(_Runner(["assistant-answer", ModelCallError("model_x", "失败"), "RETRY"]))
    sid = _seed(svc, "ses_" + "n" * 20)
    try:
        svc.summarize(sid, {})
    except ExecutionError:
        pass
    sess = svc._get_for_write(sid)
    sess.state = "busy"      # 缺陷注入：失败后残留 busy
    svc.pool.mark_state(sid, "busy")

    def check():
        assert svc.state(sid).get("state") != "busy", "残留 busy"
        assert svc.summarize(sid, {}) == (200, True)

    _expect_red("C3", "失败后残留 busy", check)


# ---- M3：差分对照（同路径只改摘要文本）
def m3():
    svc, _ = _service(_Runner(["assistant-answer", "OK-SUMMARY", "   \n\t "]))
    sid = _seed(svc, "ses_" + "o" * 20)
    status, payload = svc.summarize(sid, {})
    comp_before = len([e for e in svc.port.events_for(sid) if e["type"] == "session.compaction"])
    threw = False
    detail = code_status = None
    try:
        svc.summarize(sid, {})
    except ExecutionError as exc:
        threw = True
        detail = exc.details
        code_status = (exc.code, exc.status)
    comp_after = len([e for e in svc.port.events_for(sid) if e["type"] == "session.compaction"])
    print(f"[M3 差分] 非空摘要 → HTTP {status}/{payload}; 仅空白 → 抛错={threw} {code_status} "
          f"{detail}; compaction {comp_before}->{comp_after}")

    def check():
        assert status == 200 and payload is True
        assert comp_before == 1
        assert threw, "仅空白摘要未拒绝"
        assert code_status == ("EUREKA_NOT_READY", 503), code_status
        assert (detail or {}).get("reason") == "empty_summary", detail
        assert comp_after == 1, f"空摘要写了 compaction: {comp_before}->{comp_after}"

    try:
        check()
        _RESULTS.append(("C2", "同一路径仅改摘要文本（差分对照）", "CONTROL-OK: 两路分叉"))
    except Exception as exc:  # noqa: BLE001
        _RESULTS.append(("C2", "对照组自检", f"CONTROL-FAIL: {exc}"))


m1()
m2()
m3()
print("\n=== 敏感性结果 ===")
for name, defect, verdict in _RESULTS:
    print(f"{name} | {defect} -> {verdict}")
