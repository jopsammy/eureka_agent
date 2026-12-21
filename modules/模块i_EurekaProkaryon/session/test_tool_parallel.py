"""工具批内并行化（只读发现工具）——红先证 + 边界测试。

目标：同一 assistant 消息内多个**只读发现工具**（``glob``/``grep``/``list``/``read``）
在安全集合内并行执行，缩短工具墙钟；其余工具（含 ``bash`` 等）逐字保持顺序路径。

红先证口径：``EUREKA_TOOL_PARALLEL=0`` 复现改动前的顺序行为（工具 span≈Σ sleep，
max_active=1）；默认（并行）下 span<0.5、max_active≥2。故并行断言在改动前即 RED。

驱动方式：自建 fake EventPort + fake OpenAI runner（``ModelResponse`` 脚本化返回），
真实走 ``_run_turn_model_inner`` 的 while turn 循环；``execution.dispatch_tool`` 被替换为
可观测（sleep / 失败 / 记录上下文 root / 记录并发）的替身。全程进程内 127.0.0.1:0，
不触碰共享栈。

时间墙：session/conftest.py（单例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import builtin_tools  # noqa: E402
import execution  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_MODEL = {"provider": "deepseek", "model_id": "deepseek-v4-pro"}


# --------------------------------------------------------------- harness
class _ScriptedRunner:
    """按脚本返回 ModelResponse：每轮一个 tool 批，脚本耗尽后返回最终文本。"""

    def __init__(self, batches):
        self._batches = [list(batch) for batch in batches]
        self._calls = 0
        self._lock = threading.Lock()

    def status(self):
        return {}

    def chat(self, messages, *, tools=None, cancel=None, **kwargs):
        with self._lock:
            index = self._calls
            self._calls += 1
        if index < len(self._batches):
            return ModelResponse(text="", tool_calls=list(self._batches[index]),
                                 usage={}, latency_ms=1, model="deepseek-v4-pro",
                                 http_status=200)
        return ModelResponse(text="DONE", tool_calls=[], usage={}, latency_ms=1,
                             model="deepseek-v4-pro", http_status=200)


class _FakeDispatch:
    """可观测的 dispatch_tool 替身：记录并发/时序/上下文 root，可注入失败。"""

    def __init__(self, *, sleep: float = 0.0, fail_names=(), record_root: bool = False):
        self.sleep = float(sleep)
        self.fail_names = set(fail_names)
        self.record_root = record_root
        self.calls: list[dict] = []
        self.roots: list[tuple[str, object]] = []
        self.active = 0
        self.max_active = 0
        self._lock = threading.Lock()

    def __call__(self, name, arguments, context=None):
        call_id = (context or {}).get("tool_call_id")
        start = time.monotonic()
        with self._lock:
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            self.calls.append({"name": name, "call_id": call_id, "start": start,
                               "thread": threading.current_thread().name})
            if self.record_root:
                self.roots.append((call_id, builtin_tools.CURRENT_REPO_ROOT.get()))
        try:
            if self.sleep:
                time.sleep(self.sleep)
            if name in self.fail_names:
                raise RuntimeError(f"injected boom: {name}")
            return {"ok": True, "name": name,
                    "content": {"echo": arguments, "call": call_id}}
        finally:
            end = time.monotonic()
            with self._lock:
                self.active -= 1
                for record in self.calls:
                    if record["call_id"] == call_id and "end" not in record:
                        record["end"] = end
                        break

    def span(self) -> float:
        ends = [c["end"] for c in self.calls if "end" in c]
        starts = [c["start"] for c in self.calls]
        if not ends or not starts:
            return 0.0
        return max(ends) - min(starts)


def _make_runtime(*, runner) -> dict:
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "inst-toolpar",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                              config=config, runner=runner)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    return {"host": "127.0.0.1", "port": config.port, "app": app, "service": service,
            "event_port": event_port, "pool": pool, "controller": controller,
            "config": config, "server": server, "thread": thread}


def _stop_runtime(rt: dict) -> None:
    rt["app"].stop()
    rt["server"].shutdown()
    rt["server"].server_close()
    rt["thread"].join(timeout=5)


def _request(rt, method: str, path: str, body=None, timeout: float = 8.0):
    import urllib.error
    import urllib.request

    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(f"http://{rt['host']}:{rt['port']}{path}", data=data,
                                 method=method,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8") or "{}")


def _wait(predicate, timeout: float = 10.0, interval: float = 0.01):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def _create(rt, sid, directory=None):
    body = {"agent": "eureka", "model": dict(_MODEL), "session_id": sid}
    if directory is not None:
        body["location"] = {"directory": directory}
    return _request(rt, "POST", "/session", body)


def _prompt(rt, sid, text):
    return _request(rt, "POST", f"/session/{sid}/prompt", {"text": text})


def _events(rt, sid):
    return rt["event_port"].events_for(sid)


def _wait_terminal(rt, sid, timeout: float = 10.0):
    return _wait(
        lambda: _request(rt, "GET", f"/session/{sid}/state")[1].get("state") == "terminal",
        timeout=timeout)


def _tool_call(call_id, name, arguments="{}"):
    return {"tool_call_id": call_id, "name": name, "arguments": arguments}


def _run(monkeypatch, *, batches, dispatch, directory=None, env=None):
    """建栈 + 创建会话 + 注入替身 + 跑一轮；返回 (rt, rows)。"""
    for key, value in (env or {}).items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(execution, "dispatch_tool", dispatch)
    rt = _make_runtime(runner=_ScriptedRunner(batches))
    try:
        sid = new_session_id()
        status, _ = _create(rt, sid, directory=directory)
        assert status in (200, 201)
        status, _ = _prompt(rt, sid, "run the read-only discovery tools")
        assert status == 202
        assert _wait_terminal(rt, sid), "turn never reached terminal"
        return rt, _events(rt, sid)
    except Exception:
        _stop_runtime(rt)
        raise


# --------------------------------------------------------------- tests
def test_parallel_safe_tools_overlap(monkeypatch):
    """两个安全工具各 0.3s：并行 span<0.5、max_active≥2；顺序/内容/ok 保持。"""
    dispatch = _FakeDispatch(sleep=0.3)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "grep", '{"pattern":"a"}'),
                              _tool_call("c2", "read", '{"path":"x"}')]],
                    dispatch=dispatch)
    try:
        assert dispatch.max_active >= 2, "安全工具未并行执行（max_active<2）"
        assert dispatch.span() < 0.5, f"并行 span 应 <0.5，实际 {dispatch.span():.3f}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c2"]
        assert all(r["data"]["ok"] is True for r in results), results
        assert [r["data"]["content"]["call"] for r in results] == ["c1", "c2"]
        calls = [r for r in rows if r["type"] == "tool.call"]
        assert [r["data"]["tool_call_id"] for r in calls] == ["c1", "c2"]
    finally:
        _stop_runtime(rt)


def test_sequential_arm_reproduces_old_wall(monkeypatch):
    """EUREKA_TOOL_PARALLEL=0 复现改动前顺序：span≈Σ sleep(≈0.6)、max_active=1。"""
    dispatch = _FakeDispatch(sleep=0.3)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "grep"), _tool_call("c2", "read")]],
                    dispatch=dispatch,
                    env={"EUREKA_TOOL_PARALLEL": "0"})
    try:
        assert dispatch.max_active == 1, "关闭并行后仍出现并发"
        assert dispatch.span() >= 0.55, f"顺序 span 应≈0.6，实际 {dispatch.span():.3f}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c2"]
    finally:
        _stop_runtime(rt)


def test_max_one_serializes(monkeypatch):
    """EUREKA_TOOL_PARALLEL_MAX=1 → 顺序（max_active=1、span≈Σ）。"""
    dispatch = _FakeDispatch(sleep=0.3)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "grep"), _tool_call("c2", "read")]],
                    dispatch=dispatch,
                    env={"EUREKA_TOOL_PARALLEL_MAX": "1"})
    try:
        assert dispatch.max_active == 1, "MAX=1 时应顺序，不得并发"
        assert dispatch.span() >= 0.55, f"MAX=1 span 应≈0.6，实际 {dispatch.span():.3f}"
    finally:
        _stop_runtime(rt)


def test_batch_with_bash_stays_sequential(monkeypatch):
    """批内含 bash → 走顺序路径（max_active=1、span≈Σ）。"""
    dispatch = _FakeDispatch(sleep=0.3)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "grep"),
                              _tool_call("c2", "bash", '{"command":"echo hi"}')]],
                    dispatch=dispatch)
    try:
        assert dispatch.max_active == 1, "含 bash 的批不得并行"
        assert dispatch.span() >= 0.55, f"顺序 span 应≈0.6，实际 {dispatch.span():.3f}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c2"]
    finally:
        _stop_runtime(rt)


def test_one_tool_failure_preserves_others_and_order(monkeypatch):
    """一个安全工具抛异常 → 该调用兜底 tool_dispatch_exception，另一个保留、顺序不变。"""
    dispatch = _FakeDispatch(sleep=0.05, fail_names={"grep"})
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "grep"),
                              _tool_call("c2", "read")]],
                    dispatch=dispatch)
    try:
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c2"]
        assert results[0]["data"]["ok"] is False
        assert results[0]["data"]["error_code"] == "tool_dispatch_exception"
        assert "injected boom: grep" in results[0]["data"]["content"]["error"]
        assert results[1]["data"]["ok"] is True
        assert results[1]["data"]["content"]["call"] == "c2"
    finally:
        _stop_runtime(rt)


def test_tool_cache_hit_not_reexecuted(monkeypatch):
    """同一 turn 内相同 tool_call_id 跨轮：命中缓存不重复执行（dispatch 仅 1 次）。"""
    dispatch = _FakeDispatch(sleep=0.0)
    same = _tool_call("c1", "read", '{"path":"x"}')
    rt, rows = _run(monkeypatch,
                    batches=[[dict(same)], [dict(same)]],
                    dispatch=dispatch)
    try:
        assert len(dispatch.calls) == 1, f"缓存命中被重复执行：{dispatch.calls}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert len(results) == 2, results
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c1"]
        assert all(r["data"]["ok"] is True for r in results)
    finally:
        _stop_runtime(rt)


def test_current_repo_root_propagates_to_workers(monkeypatch, tmp_path):
    """CURRENT_REPO_ROOT 经 copy_context 传入 worker（否则 worker 见 None）。"""
    dispatch = _FakeDispatch(sleep=0.15, record_root=True)
    rt, _rows = _run(monkeypatch,
                     batches=[[_tool_call("c1", "grep"), _tool_call("c2", "read")]],
                     dispatch=dispatch,
                     directory=str(tmp_path))
    try:
        # 线程名证明确实在 worker 池线程执行（非主线程），root 证明上下文被复制。
        worker_threads = {c["thread"] for c in dispatch.calls}
        assert worker_threads and all(t.startswith("tool-par") for t in worker_threads), \
            f"未在 worker 池线程执行：{worker_threads}"
        roots = dict(dispatch.roots)
        assert roots, "未记录到 worker 上下文 root"
        for call_id, root in roots.items():
            assert root == str(tmp_path), f"worker 内 CURRENT_REPO_ROOT={root!r}，应={str(tmp_path)!r}"
    finally:
        _stop_runtime(rt)


def test_parallel_safe_tool_set_frozen():
    """只读集合冻结：文件发现四工具 + 外部只读（websearch/webfetch）+ skill。"""
    expected = frozenset(
        {"glob", "grep", "list", "read", "websearch", "webfetch", "skill"})
    assert execution.PARALLEL_SAFE_TOOLS == expected
    assert execution.READ_ONLY_TOOLS == expected
    # 兼容名：PARALLEL_SAFE_TOOLS 即 READ_ONLY_TOOLS（既有导入/测试名不变）。
    assert execution.PARALLEL_SAFE_TOOLS is execution.READ_ONLY_TOOLS
    assert execution.EXTERNAL_READ_TOOLS == frozenset({"websearch", "webfetch"})


# ------------------------------------------------- 批⑤ 分段只读并行 + 屏障
def test_external_read_tools_overlap(monkeypatch):
    """websearch+webfetch 连续只读段 → 并发（改前串行 max_active==1 必红）。"""
    dispatch = _FakeDispatch(sleep=0.3)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "websearch", '{"query":"a"}'),
                              _tool_call("c2", "webfetch", '{"url":"http://x"}')]],
                    dispatch=dispatch)
    try:
        assert dispatch.max_active >= 2, \
            f"外部只读未并行：max_active={dispatch.max_active}"
        assert dispatch.span() < 0.5, f"并行 span 应 <0.5，实际 {dispatch.span():.3f}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c2"]
        assert all(r["data"]["ok"] is True for r in results), results
    finally:
        _stop_runtime(rt)


def test_skill_read_overlap(monkeypatch):
    """skill+read 连续只读段 → 并发（改前串行 max_active==1 必红）。"""
    dispatch = _FakeDispatch(sleep=0.3)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "skill", '{"name":"x"}'),
                              _tool_call("c2", "read", '{"path":"y"}')]],
                    dispatch=dispatch)
    try:
        assert dispatch.max_active >= 2, \
            f"skill+read 未并行：max_active={dispatch.max_active}"
        assert dispatch.span() < 0.5, f"并行 span 应 <0.5，实际 {dispatch.span():.3f}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c2"]
    finally:
        _stop_runtime(rt)


def test_external_segment_respects_cap(monkeypatch):
    """4 websearch 段内受 EUREKA_EXTERNAL_IO_PARALLEL_MAX=2 约束（改前串行==1 必红）。"""
    dispatch = _FakeDispatch(sleep=0.15)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c1", "websearch", '{"query":"a"}'),
                              _tool_call("c2", "websearch", '{"query":"b"}'),
                              _tool_call("c3", "websearch", '{"query":"c"}'),
                              _tool_call("c4", "websearch", '{"query":"d"}')]],
                    dispatch=dispatch,
                    env={"EUREKA_EXTERNAL_IO_PARALLEL_MAX": "2"})
    try:
        assert dispatch.max_active == 2, \
            f"外部 IO 段应被 cap 到 2：max_active={dispatch.max_active}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c1", "c2", "c3", "c4"]
        assert all(r["data"]["ok"] is True for r in results), results
    finally:
        _stop_runtime(rt)


def test_mixed_segments_parallel_and_barrier(monkeypatch):
    """read+grep ∥ bash ∥ skill+websearch：段内并发、屏障前后不交叉、回填原序。

    改前 all-or-nothing（含 bash 即整批串行，max_active==1）必红。
    """
    dispatch = _FakeDispatch(sleep=0.2)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c_read", "read", '{"path":"x"}'),
                              _tool_call("c_grep", "grep", '{"pattern":"a"}'),
                              _tool_call("c_bash", "bash", '{"command":"echo hi"}'),
                              _tool_call("c_skill", "skill", '{"name":"s"}'),
                              _tool_call("c_web", "websearch", '{"query":"q"}')]],
                    dispatch=dispatch)
    try:
        by_id = {c["call_id"]: c for c in dispatch.calls}
        assert dispatch.max_active >= 2, f"段内未并发：max_active={dispatch.max_active}"
        first_end = max(by_id["c_read"]["end"], by_id["c_grep"]["end"])
        assert by_id["c_bash"]["start"] >= first_end - 1e-6, \
            "bash 屏障未在首个只读段之后"
        second_start = min(by_id["c_skill"]["start"], by_id["c_web"]["start"])
        assert second_start >= by_id["c_bash"]["end"] - 1e-6, \
            "尾部只读段未在 bash 屏障之后"
        assert second_start >= first_end - 1e-6, "屏障前后只读段发生交叉"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == \
            ["c_read", "c_grep", "c_bash", "c_skill", "c_web"], \
            "回填顺序应为原调用序"
    finally:
        _stop_runtime(rt)


def test_side_effecting_stays_serial(monkeypatch):
    """write+bash 均为副作用：全程串行（max_active==1，改前改后均绿，防回归）。"""
    dispatch = _FakeDispatch(sleep=0.2)
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c_w", "write", '{"path":"p","content":"x"}'),
                              _tool_call("c_b", "bash", '{"command":"echo hi"}')]],
                    dispatch=dispatch)
    try:
        assert dispatch.max_active == 1, f"副作用工具不得并发：{dispatch.max_active}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c_w", "c_b"]
    finally:
        _stop_runtime(rt)


# ------------------------------------------------- C2/C3（批④ 委派并行语义）
def _calls(*names):
    return [({"tool_call_id": f"c{i}", "name": n, "arguments": "{}"}, f"ev{i}")
            for i, n in enumerate(names)]


def test_dispatch_order_for_batch_pure():
    """C2 纯函数：只读+task 提前；含副作用保原序；task 相对序保持；空集真空成立。"""
    assert execution._dispatch_order_for_batch(_calls("read", "task")) == [1, 0]
    assert execution._dispatch_order_for_batch(_calls("bash", "task")) == [0, 1]
    assert execution._dispatch_order_for_batch(_calls("task", "grep")) == [0, 1]
    # 两个 task 相对序保持：[read, task, glob, task] → [task(1), task(3), read(0), glob(2)]
    assert execution._dispatch_order_for_batch(
        _calls("read", "task", "glob", "task")) == [1, 3, 0, 2]
    # 纯 task 批：非 task 为空集，真空成立 → 原序（不触发重排）
    assert execution._dispatch_order_for_batch(_calls("task", "task")) == [0, 1]


def test_mixed_read_task_spawns_task_first(monkeypatch):
    """C2 顺序：批 [read, task] → task 先 dispatch；回填仍按原序（改前 calls[0]==read 必红）。"""
    dispatch = _FakeDispatch()
    rt, rows = _run(monkeypatch,
                    batches=[[_tool_call("c_read", "read", '{"path":"x"}'),
                              _tool_call("c_task", "task", '{"prompt":"p"}')]],
                    dispatch=dispatch)
    try:
        assert dispatch.calls[0]["name"] == "task", \
            f"read+task 批应先 spawn task：{[c['name'] for c in dispatch.calls]}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c_read", "c_task"], \
            f"回填顺序不因 dispatch 提前而变：{[r['data']['tool_call_id'] for r in results]}"
    finally:
        _stop_runtime(rt)


def test_mixed_bash_task_keeps_order(monkeypatch):
    """C2 保序 guard：批 [bash, task] 含副作用 → 原序 dispatch（改前改后都如此）。"""
    dispatch = _FakeDispatch()
    rt, _rows = _run(monkeypatch,
                     batches=[[_tool_call("c_bash", "bash", '{"command":"echo hi"}'),
                               _tool_call("c_task", "task", '{"prompt":"p"}')]],
                     dispatch=dispatch)
    try:
        assert dispatch.calls[0]["name"] == "bash", \
            f"含 bash 的批应保持原序：{[c['name'] for c in dispatch.calls]}"
    finally:
        _stop_runtime(rt)


def test_mixed_read_task_question_keeps_order(monkeypatch):
    """C2 保序 guard：批含 question（非安全集）→ 原序 dispatch。"""
    dispatch = _FakeDispatch()
    rt, _rows = _run(monkeypatch,
                     batches=[[_tool_call("c_read", "read", '{"path":"x"}'),
                               _tool_call("c_task", "task", '{"prompt":"p"}'),
                               _tool_call("c_q", "question", '{"prompt":"?"}')]],
                     dispatch=dispatch)
    try:
        assert dispatch.calls[0]["name"] == "read", \
            f"含 question 的批应保持原序：{[c['name'] for c in dispatch.calls]}"
    finally:
        _stop_runtime(rt)


def test_concurrent_await_two_tasks(monkeypatch):
    """C3 并发 await：两个 async task 并发等待（max_active≥2），回填仍按原序。

    改前第二遍顺序 await → max_active==1 必红。
    """
    gate = threading.Lock()
    state = {"active": 0, "max": 0}

    def fake_await(sess, result):
        with gate:
            state["active"] += 1
            state["max"] = max(state["max"], state["active"])
        try:
            time.sleep(0.2)
            return {"ok": True, "name": "task", "content": {"text": "done"}}
        finally:
            with gate:
                state["active"] -= 1

    def dispatch(name, arguments, context=None):
        call_id = (context or {}).get("tool_call_id")
        if name == "task":
            return {"ok": True, "name": "task",
                    "content": {"child_session_id": f"c_{call_id}",
                                "arm": "async", "status": "running"}}
        return {"ok": True, "name": name, "content": {"call": call_id}}

    # 先替换 dispatch，再造栈；随后对 service 实例注入并发可观测的 await 替身。
    monkeypatch.setattr(execution, "dispatch_tool", dispatch)
    rt = _make_runtime(runner=_ScriptedRunner([[
        _tool_call("c_task1", "task", '{"prompt":"a"}'),
        _tool_call("c_task2", "task", '{"prompt":"b"}'),
    ]]))
    monkeypatch.setattr(rt["service"], "_await_async_task", fake_await)
    try:
        sid = new_session_id()
        status, _ = _create(rt, sid)
        assert status in (200, 201)
        status, _ = _prompt(rt, sid, "run two tasks concurrently")
        assert status == 202
        assert _wait_terminal(rt, sid), "turn never reached terminal"
        rows = _events(rt, sid)
        assert state["max"] >= 2, f"await 未并发：max_active={state['max']}"
        results = [r for r in rows if r["type"] == "tool.result"]
        assert [r["data"]["tool_call_id"] for r in results] == ["c_task1", "c_task2"], \
            f"回填顺序应与调用原序一致：{[r['data']['tool_call_id'] for r in results]}"
    finally:
        _stop_runtime(rt)
