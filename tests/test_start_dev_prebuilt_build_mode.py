# -*- coding: utf-8 -*-
"""prebuilt 启动重建决策（EUREKA_PREBUILT_BUILD_MODE）：通道 A 单测（红先证 + GREEN 集）。

隔离声明：**不启动真实进程 / 不执行真实构建 / 不占端口**；全部 monkeypatch / tmp_path。

覆盖：
- `_prebuilt_recovery_decision` 在 stale 且允许构建时默认返回 `build`
  （方案A：启动前同步构建，消除后台重建清空旧 chunk 的竞态；旧返回 `launch_background_build`）。
- build_mode 矩阵：auto / block / off × stale / missing × auto_build on/off。
- `resolve_prebuilt_build_mode` 解析与向后兼容（默认 auto）。
- `_run_prebuilt_background_build`：daemon 后台重建调用真实 build 入口（注入替身）、
  `None` emitter（不污染启动阶段气泡）、成功清中断标记 / 失败留标记（兼容常量保留）。
- `_is_renderer_test_artifact` / `_newest_renderer_source_mtime`：`__tests__` 目录段与
  `*.browser.tsx` 等测试文件必须被排除，不得被当作最新 renderer 源（假 stale 回归）。

运行：`python -m pytest tests/test_start_dev_prebuilt_build_mode.py -q`（项目根）。
"""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES_DIR = os.path.join(ROOT, "modules")
ADAPTER_DIR = os.path.join(MODULES_DIR, "模块0_核适配层")
for _p in (ROOT, MODULES_DIR, ADAPTER_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402


# ---------------------------------------------------------------------------
# 决策函数
# ---------------------------------------------------------------------------
def test_stale_default_builds_synchronously_not_background():
    """方案A 主断言：stale + auto → 'build'（启动前同步构建，消除竞态）。"""
    check = {"ok": False, "status": "stale", "error_code": "prebuilt_stale"}
    decision = start_dev._prebuilt_recovery_decision(check, True)
    assert decision == "build", (
        "RED: stale 且允许构建时必须启动前同步构建（方案A）；实际=%r" % (decision,)
    )


@pytest.mark.parametrize(
    "status,ok,auto,mode,expected",
    [
        # 新鲜/放行：永远直接 launch
        ("fresh", True, True, "auto", "launch"),
        ("fresh", True, False, "block", "launch"),
        # stale
        ("stale", False, True, "auto", "build"),            # 方案A：启动前同步构建
        ("stale", False, False, "auto", "launch"),          # 无法构建 → 仍先启动
        ("stale", False, True, "block", "build"),            # 旧行为
        ("stale", False, False, "block", "error"),
        ("stale", False, True, "off", "launch"),             # 不重建，直接启动
        ("stale", False, False, "off", "launch"),
        # missing
        ("missing", False, True, "auto", "build"),           # 首次成本：阻塞构建
        ("missing", False, False, "auto", "error"),
        ("missing", False, True, "block", "build"),
        ("missing", False, False, "block", "error"),
        ("missing", False, True, "off", "error"),            # 不重建且缺失 → 报错
        # 其他不可用
        ("weird", False, True, "auto", "error"),
    ],
)
def test_decision_mode_matrix(status, ok, auto, mode, expected):
    check = {"ok": ok, "status": status}
    assert start_dev._prebuilt_recovery_decision(check, auto, mode) == expected


def test_warn_policy_ok_stale_launches():
    """EUREKA_PREBUILT_STALENESS=warn 使 check.ok=True/status=stale → 直接 launch（兼容旧语义）。"""
    check = {"ok": True, "status": "stale"}
    assert start_dev._prebuilt_recovery_decision(check, True, "auto") == "launch"


# ---------------------------------------------------------------------------
# env 解析 / 兼容
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "raw,expected",
    [
        (None, "auto"),
        ("", "auto"),
        ("auto", "auto"),
        ("block", "block"),
        (" off ", "off"),
        ("BLOCK", "block"),
        ("bogus", "auto"),
    ],
)
def test_resolve_prebuilt_build_mode(raw, expected):
    env = {} if raw is None else {"EUREKA_PREBUILT_BUILD_MODE": raw}
    assert start_dev.resolve_prebuilt_build_mode(env) == expected


def test_auto_build_env_semantics_unchanged():
    assert start_dev._prebuilt_auto_build_enabled({}) is True
    assert start_dev._prebuilt_auto_build_enabled({"EUREKA_PREBUILT_AUTO_BUILD": "0"}) is False
    assert start_dev._prebuilt_auto_build_enabled({"EUREKA_PREBUILT_AUTO_BUILD": "off"}) is False
    assert start_dev._prebuilt_auto_build_enabled({"EUREKA_PREBUILT_AUTO_BUILD": "1"}) is True


# ---------------------------------------------------------------------------
# 后台重建
# ---------------------------------------------------------------------------
def _bg_builder():
    fn = getattr(start_dev, "_run_prebuilt_background_build", None)
    assert callable(fn), "RED: start_dev._run_prebuilt_background_build 尚未实现/未导出"
    return fn


def _marker_path(tmp_path):
    name = getattr(start_dev, "PREBUILT_BUILD_MARKER_NAME", None)
    assert name, "RED: 缺少 PREBUILT_BUILD_MARKER_NAME"
    return os.path.join(str(tmp_path), name)


def test_background_build_calls_build_with_null_emitter_and_clears_marker(monkeypatch, tmp_path):
    calls = []

    def fake_build(out_dir, tag, emitter, policy="block"):
        calls.append((out_dir, tag, emitter, policy))
        return {"ok": True, "duration_s": 1.2, "error": None, "error_code": None}

    monkeypatch.setattr(start_dev, "_run_prebuilt_build", fake_build)
    builder = _bg_builder()

    out_dir = str(tmp_path)
    result = builder(out_dir, "dev-x")

    assert result.get("ok") is True
    assert calls, "后台重建必须调用 _run_prebuilt_build"
    _out, _tag, _emitter, _policy = calls[0]
    assert _out == out_dir
    assert _tag.endswith("-bg"), "后台构建 tag 应可区分；实际=%r" % (_tag,)
    assert _emitter is None, "后台构建不得向启动阶段 emitter 发阶段事件（防 ready 后气泡）"
    assert _policy == "block"
    assert not os.path.exists(_marker_path(tmp_path)), "成功构建后必须清除中断标记"


def test_background_build_failure_leaves_marker(monkeypatch, tmp_path):
    monkeypatch.setattr(
        start_dev, "_run_prebuilt_build",
        lambda *a, **k: {"ok": False, "error": "boom", "error_code": "prebuilt_build_failed",
                         "duration_s": 0.1})
    builder = _bg_builder()

    result = builder(str(tmp_path), "dev-x")

    assert result.get("ok") is False
    assert os.path.exists(_marker_path(tmp_path)), (
        "构建失败可能留下半成品 → 必须保留中断标记，下次启动强制重建"
    )


def test_background_build_exception_leaves_marker(monkeypatch, tmp_path):
    def boom(*a, **k):
        raise RuntimeError("build exploded")

    monkeypatch.setattr(start_dev, "_run_prebuilt_build", boom)
    builder = _bg_builder()

    result = builder(str(tmp_path), "dev-x")

    assert result.get("ok") is False
    assert result.get("error_code") == "prebuilt_background_build_exception"
    assert os.path.exists(_marker_path(tmp_path)), "异常同样视为中断 → 保留标记"


def test_interrupted_marker_detection_helpers(monkeypatch, tmp_path):
    name = getattr(start_dev, "PREBUILT_BUILD_MARKER_NAME", None)
    assert name, "RED: 缺少 PREBUILT_BUILD_MARKER_NAME"
    marker = os.path.join(str(tmp_path), name)
    with open(marker, "w", encoding="utf-8") as fh:
        fh.write("stale marker")

    assert start_dev.prebuilt_background_build_interrupted(str(tmp_path)) is True
    start_dev._clear_prebuilt_build_marker(str(tmp_path))
    assert start_dev.prebuilt_background_build_interrupted(str(tmp_path)) is False


# ---------------------------------------------------------------------------
# 接线：stale 启动先 ready，后台线程在 ready 之后才重建（不阻塞 chatbox_ready）
# ---------------------------------------------------------------------------
class _FakeState2:
    def __init__(self):
        self.data = {}
        self.warnings = []

    def update(self, **fields):
        self.data.update(fields)

    def warn(self, message):
        self.warnings.append(message)

    def fail(self, message):
        self.data["failed"] = message


class _FakeRuntime2:
    def __init__(self, order):
        self._order = order

    def start_run(self, *a, **k):
        pass

    def chatbox_ready(self, **k):
        self._order.append("ready")

    def finish(self, *a, **k):
        self._order.append("finish")

    def fail(self, *a, **k):
        self._order.append("runtime_fail")


def test_stale_auto_sync_build_before_launch(monkeypatch, tmp_path):
    """stale + auto：启动前同步构建（方案A），构建完成后才进入首屏就绪；不拉后台重建。"""
    import threading
    import types as _types

    order = []
    direct_build_calls = []
    bg_calls = []
    checks = []

    def fake_eval(out_dir, policy="block"):
        checks.append(out_dir)
        if len(checks) == 1:
            return {
                "ok": False, "status": "stale", "error_code": "prebuilt_stale",
                "message": "stale for test", "out_dir": out_dir, "missing": [],
                "renderer_out_mtime": 1.0, "source_mtime": 2.0, "source_path": "x",
                "stale_by_s": 1.0}
        return {"ok": True, "status": "fresh", "error_code": None,
                "message": "fresh", "out_dir": out_dir, "missing": [],
                "renderer_out_mtime": 3.0, "source_mtime": 2.0, "source_path": "x",
                "stale_by_s": None}

    # 决策输入：stale
    monkeypatch.setattr(start_dev, "resolve_prebuilt_out_dir", lambda offset: str(tmp_path))
    monkeypatch.setattr(start_dev, "evaluate_prebuilt_bundle", fake_eval)

    def fake_build(*a, **k):
        direct_build_calls.append(a)
        order.append("build")
        return {"ok": True, "rc": 0, "timed_out": False,
                "duration_s": 1.0, "log_path": "x", "error_code": None, "error": None}

    monkeypatch.setattr(start_dev, "_run_prebuilt_build", fake_build)
    monkeypatch.setattr(start_dev, "_run_chatbox_dev",
                        lambda *a, **k: order.append("dev_fallback") or 1)

    def fake_bg(out_dir, tag, policy="block"):
        bg_calls.append((out_dir, tag, policy))
        return {"ok": True}

    monkeypatch.setattr(start_dev, "_run_prebuilt_background_build", fake_bg)

    # 隔离进程/探针：不起真实 Electron、不探测真实端口
    class _FakeProc:
        pid = 4242
        returncode = 0
        stdout = None

        def poll(self):
            return None

        def wait(self):
            return 0

    monkeypatch.setattr(
        start_dev, "subprocess",
        _types.SimpleNamespace(
            Popen=lambda *a, **k: _FakeProc(),
            STARTUPINFO=lambda: _types.SimpleNamespace(dwFlags=0, wShowWindow=0),
            STARTF_USESHOWWINDOW=1, STDOUT=-2, PIPE=-1, CREATE_NO_WINDOW=0))
    monkeypatch.setattr(start_dev, "_NO_WINDOW", 0)
    monkeypatch.setattr(start_dev, "tee", lambda *a, **k: None)
    monkeypatch.setattr(start_dev, "app_log_dirs", lambda env: [])
    monkeypatch.setattr(start_dev, "snapshot_app_log_offsets", lambda dirs: {})
    monkeypatch.setattr(start_dev, "_watch_first_screen_via_app_log", lambda *a, **k: None)
    monkeypatch.setattr(start_dev, "_watch_first_screen_via_cdp", lambda *a, **k: None)
    ready_ev = threading.Event()
    ready_ev.set()  # 首屏立即就绪
    monkeypatch.setattr(start_dev, "module_top", ready_ev)
    monkeypatch.setattr(start_dev, "renderer_interactive_blocked", threading.Event())
    monkeypatch.setattr(start_dev, "_rp", _types.SimpleNamespace(offset=lambda: 0))

    state = _FakeState2()
    runtime = _FakeRuntime2(order)
    rc = start_dev._run_chatbox_prebuilt(
        _types.SimpleNamespace(target="chatbox", renderer="prebuilt"),
        state, None, {}, {"bridge": 8771, "cdp": 9333, "api": 23333},
        "dev-pbtest", runtime, "present")

    assert rc == 0
    assert len(direct_build_calls) == 1, "auto 模式 stale 必须在主路径同步构建一次"
    assert bg_calls == [], "方案A 下 auto stale 不得再拉后台重建"
    assert order and order[0] == "build", "构建必须先于首屏就绪；order=%r" % (order,)
    assert "ready" in order and "finish" in order
    assert order.index("build") < order.index("ready"), "构建必须在 ready 之前；order=%r" % (order,)
    assert order.count("dev_fallback") == 0
    assert len(checks) >= 2


# ---------------------------------------------------------------------------
# 测试产物判定（假 stale 回归）：__tests__ 目录段 + *.browser.* 必须被排除
# ---------------------------------------------------------------------------
def test_is_renderer_test_artifact_uses_full_path_tests_dir():
    """完整路径含 `__tests__` 段 → 判为测试产物（即使无 .test./.spec. 后缀）。"""
    p = os.path.join(str("root"), "__tests__", "ContextUsageCup.browser.tsx")
    assert start_dev._is_renderer_test_artifact(p) is True


@pytest.mark.parametrize(
    "filename",
    ["Whatever.browser.tsx", "foo.bench.ts", "a.test.ts", "b.spec.ts"],
)
def test_is_renderer_test_artifact_leaf_names(filename):
    """叶子名带 .browser./.bench./.test./.spec. → 即使不在 __tests__ 也判为测试产物。"""
    assert start_dev._is_renderer_test_artifact(os.path.join("src", filename)) is True


def test_newest_renderer_source_mtime_excludes_tests_dir_browser_file(tmp_path):
    """`_newest_renderer_source_mtime` 必须传完整路径，`__tests__/*.browser.tsx` 不得冒充最新源。"""
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    real = src_dir / "RealSource.ts"
    real.write_text("export const x = 1;", encoding="utf-8")

    tests_dir = src_dir / "__tests__"
    tests_dir.mkdir()
    fake = tests_dir / "ContextUsageCup.browser.tsx"
    fake.write_text("export const y = 2;", encoding="utf-8")

    # 让测试文件 mtime 明显更新：若被误判为源即成为最新
    old = 1_600_000_000
    new = old + 10_000
    os.utime(real, (old, old))
    os.utime(fake, (new, new))

    newest_mtime, newest_path = start_dev._newest_renderer_source_mtime([str(src_dir)])
    assert os.path.normcase(os.path.abspath(newest_path)) == os.path.normcase(
        os.path.abspath(str(real))), (
        "RED: __tests__/ContextUsageCup.browser.tsx 被误判为最新源（假 stale）；实际=%r" % (newest_path,)
    )
    assert newest_mtime == pytest.approx(old, abs=1.0)

