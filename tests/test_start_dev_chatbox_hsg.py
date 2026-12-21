# -*- coding: utf-8 -*-
"""chatbox 目标托管 HSG 星轨（8779 serve.py）：通道 A 单测（红先证 / GREEN 集）。

隔离声明：**不启动真实进程 / 不占真实端口 / 不探测生产口**；全部 monkeypatch + 假线程记录器。
覆盖：
- helper `_ensure_chatbox_hsg`：disabled / attached(no-proc) → 不 finalize、不建线程；
  spawn → 在 **daemon 后台** finalize（helper 不 join、不阻塞）；ensure 抛异常 → 仅 WARN、不阻断。
- 接线：`_startup_chatbox` 在 dispatch 到 `_run_chatbox_*` **之前**调用 helper 一次，
  `bridge_port` 取 `ports['bridge']`（缺失时回落 `expected_bridge_port()`）。
- f43 J1 保持：chatbox_ready 不等待 HSG（由 helper 非阻塞 + dispatch 继续证明）。

运行：`python -m pytest tests/test_start_dev_chatbox_hsg.py -q`（项目根）。
"""

import os
import sys
import threading
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES_DIR = os.path.join(ROOT, "modules")
ADAPTER_DIR = os.path.join(MODULES_DIR, "模块0_核适配层")
for _p in (ROOT, MODULES_DIR, ADAPTER_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402


# ---------------------------------------------------------------------------
# 测试替身
# ---------------------------------------------------------------------------
class _FakeState:
    def __init__(self):
        self.data = {}
        self.warnings = []

    def update(self, **fields):
        self.data.update(fields)

    def warn(self, message):
        self.warnings.append(message)


class _FakeRuntime:
    def __init__(self):
        self.runs = 0

    def start_run(self, *args, **kwargs):
        self.runs += 1


def _get_helper():
    """未实现/未导出时给 RED 断言（AssertionError），而非 AttributeError。"""
    fn = getattr(start_dev, "_ensure_chatbox_hsg", None)
    assert callable(fn), "RED: start_dev._ensure_chatbox_hsg 尚未实现/未导出"
    return fn


def _install_thread_recorder(monkeypatch):
    """替换 start_dev.threading 为记录器：保留真实线程语义，但记录构造参数。"""
    made = []
    real_thread = threading.Thread

    class _RecThread:
        def __init__(self, *args, **kwargs):
            self._args = args
            self._kwargs = kwargs
            self._inner = None
            made.append(self)

        def start(self):
            target = self._kwargs.get("target")
            targs = self._kwargs.get("args", ())
            tkwargs = self._kwargs.get("kwargs", {})
            self._inner = real_thread(
                target=target, args=targs, kwargs=tkwargs,
                daemon=self._kwargs.get("daemon", False),
                name=self._kwargs.get("name"))
            self._inner.start()

        def join(self, timeout=None):
            return self._inner.join(timeout) if self._inner else None

        def is_alive(self):
            return bool(self._inner and self._inner.is_alive())

    monkeypatch.setattr(
        start_dev, "threading",
        types.SimpleNamespace(Thread=_RecThread, Event=threading.Event))
    return made


def _make_args(renderer):
    return types.SimpleNamespace(target="chatbox", renderer=renderer)


# ---------------------------------------------------------------------------
# 1. helper：disabled → 不 spawn / 不 finalize
# ---------------------------------------------------------------------------
def test_helper_disabled_no_finalize_no_thread(monkeypatch):
    helper = _get_helper()
    state = _FakeState()
    made = _install_thread_recorder(monkeypatch)
    calls = []
    monkeypatch.setattr(
        start_dev, "ensure_hsg_start",
        lambda s, bp, tg: {"status": "disabled", "proc": None, "port": 8779})
    monkeypatch.setattr(
        start_dev, "finalize_hsg",
        lambda s, c: calls.append((s, c)) or "disabled")

    out = helper(state, "dev-x", 8771)

    assert out["status"] == "disabled"
    assert calls == [], "disabled（无自有 proc）不得后台 finalize"
    assert made == [], "disabled 不得创建收口线程"


# ---------------------------------------------------------------------------
# 2. helper：attached / failed / unavailable（proc=None）→ 不 finalize
# ---------------------------------------------------------------------------
def test_helper_attached_no_proc_not_finalized(monkeypatch):
    helper = _get_helper()
    state = _FakeState()
    made = _install_thread_recorder(monkeypatch)
    calls = []
    monkeypatch.setattr(
        start_dev, "ensure_hsg_start",
        lambda s, bp, tg: {"status": "attached", "proc": None, "port": 8779})
    monkeypatch.setattr(
        start_dev, "finalize_hsg",
        lambda s, c: calls.append((s, c)) or "attached")

    out = helper(state, "dev-x", 8771)

    assert out["status"] == "attached"
    assert calls == [] and made == []


# ---------------------------------------------------------------------------
# 3. helper：spawn（有 proc）→ daemon 后台 finalize，helper 不 join / 不阻塞
# ---------------------------------------------------------------------------
def test_helper_spawn_finalizes_in_background(monkeypatch):
    helper = _get_helper()
    state = _FakeState()
    made = _install_thread_recorder(monkeypatch)
    release = threading.Event()
    done = threading.Event()
    seen = []
    proc = object()

    monkeypatch.setattr(
        start_dev, "ensure_hsg_start",
        lambda s, bp, tg: {"status": "starting", "proc": proc, "port": 8779})

    def fake_finalize(s, ctx):
        seen.append((s, ctx))
        release.wait(2.0)
        done.set()
        return "ready"

    monkeypatch.setattr(start_dev, "finalize_hsg", fake_finalize)

    out = helper(state, "dev-x", 8771)

    assert out["status"] == "starting"
    assert out["bridgePort"] == 8771, "ctx 应带上 bridgePort 供 finalize 收口"
    assert len(made) == 1, "spawn 必须创建一个后台收口线程"
    th = made[0]
    assert th._kwargs.get("daemon") is True, "收口线程必须 daemon（不阻塞退出）"
    assert th._kwargs.get("target") is fake_finalize
    assert th._kwargs.get("args") == (state, out), "finalize 应接收 state + ctx"
    assert th.is_alive(), "finalize 仍在等 release → 证明 helper 未 join"
    assert not done.is_set(), "helper 返回时 finalize 尚未完成 → chatbox_ready 不等待 HSG"

    release.set()
    assert done.wait(2.0), "释放后 finalize 必须在后台完成"
    assert len(seen) == 1 and seen[0][0] is state and seen[0][1] is out
    th.join(2.0)


# ---------------------------------------------------------------------------
# 4. helper：ensure 异常 → 仅 WARN，不阻断、不建线程、不抛
# ---------------------------------------------------------------------------
def test_helper_exception_only_warns(monkeypatch):
    helper = _get_helper()
    state = _FakeState()
    made = _install_thread_recorder(monkeypatch)

    def boom(s, bp, tg):
        raise RuntimeError("hsg exploded")

    monkeypatch.setattr(start_dev, "ensure_hsg_start", boom)
    monkeypatch.setattr(
        start_dev, "finalize_hsg",
        lambda s, c: (_ for _ in ()).throw(AssertionError("不应 finalize")))

    out = helper(state, "dev-x", 8771)

    assert out is None, "异常时 helper 返回 None（不冒泡）"
    assert made == [], "异常时不得创建收口线程"
    assert state.warnings, "异常必须落 WARN 可见"


# ---------------------------------------------------------------------------
# 5. 接线：helper 在 dispatch 之前调用一次，bridge_port=ports['bridge']
# ---------------------------------------------------------------------------
def test_startup_chatbox_calls_helper_before_dispatch(monkeypatch):
    order = []
    seen_helper = []

    def fake_helper(state, tag, bridge_port):
        order.append("helper")
        seen_helper.append((tag, bridge_port))

    def fake_run_dev(*a, **k):
        order.append("dispatch_dev")
        return 0

    def fake_run_prebuilt(*a, **k):
        order.append("dispatch_prebuilt")
        return 0

    monkeypatch.setattr(start_dev, "_ensure_chatbox_hsg", fake_helper, raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_dev", fake_run_dev, raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_prebuilt", fake_run_prebuilt, raising=False)
    monkeypatch.setattr(start_dev, "_make_runtime_writer", lambda tag: _FakeRuntime())

    ports = {"bridge": 8771, "vite": 5173, "cdp": 9333}
    start_dev._startup_chatbox(
        _make_args("prebuilt"), _FakeState(), None, {}, ports,
        "dev-test", "rp.json", "present", renderer="prebuilt")

    assert order[0] == "helper", "helper 必须在 dispatch 前调用；实际顺序=%r" % (order,)
    assert seen_helper == [("dev-test", 8771)]
    assert order[1] == "dispatch_prebuilt"


# ---------------------------------------------------------------------------
# 6. 接线：ports 缺失 bridge 时回落 expected_bridge_port()
# ---------------------------------------------------------------------------
def test_startup_chatbox_helper_bridge_port_fallback(monkeypatch):
    captured = []
    monkeypatch.setattr(
        start_dev, "_ensure_chatbox_hsg",
        lambda s, t, bp: captured.append((t, bp)), raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_dev", lambda *a, **k: 0, raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_prebuilt", lambda *a, **k: 0, raising=False)
    monkeypatch.setattr(start_dev, "_make_runtime_writer", lambda tag: _FakeRuntime())
    monkeypatch.setattr(start_dev, "expected_bridge_port",
                        lambda isolation=None: 8777)

    start_dev._startup_chatbox(
        _make_args("dev"), _FakeState(), None, {}, {"vite": 5173, "cdp": 9333},
        "dev-test", "rp.json", "present", renderer="dev")

    assert captured == [("dev-test", 8777)], "ports 无 bridge 时必须回落 expected_bridge_port()"


# ---------------------------------------------------------------------------
# 7. 接线：prebuilt 分支同样先 helper；dev 分支同样先 helper
# ---------------------------------------------------------------------------
def test_startup_chatbox_dev_branch_calls_helper_first(monkeypatch):
    order = []
    monkeypatch.setattr(
        start_dev, "_ensure_chatbox_hsg",
        lambda s, t, bp: order.append("helper"), raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_dev",
                        lambda *a, **k: order.append("dispatch_dev") or 0, raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_prebuilt",
                        lambda *a, **k: order.append("dispatch_prebuilt") or 0, raising=False)
    monkeypatch.setattr(start_dev, "_make_runtime_writer", lambda tag: _FakeRuntime())

    start_dev._startup_chatbox(
        _make_args("dev"), _FakeState(), None, {},
        {"bridge": 8771, "vite": 5173, "cdp": 9333},
        "dev-test", "rp.json", "present", renderer="dev")

    assert order == ["helper", "dispatch_dev"], "dev 分支也必须 helper 先于 dispatch"
