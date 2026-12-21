# -*- coding: utf-8 -*-
"""F37 W1-C6 叶 L2：U0 适配层身份探测 + 拒绝反馈（error_code / http_status）。

契约来源：`test_reports/f37/hsg/full_authorization/w1/GROUP_CONTRACT.md` §6（W1-C6）
+ `02_prokaryon_hsg_wiring_audit.md` §3「拒绝 / 错误反馈链」1-4。

被测语义：
1. `_request_json` 非 2xx：响应体 JSON 含顶层 `code`/`error_code` ⇒ 异常附
   `error_code`（值逐字）+ `http_status`；异常类与 message 主体不变。
2. 非 JSON / 空 body ⇒ 既有行为不变（仍抛原异常，仅 `http_status` optional add-only）。
3. 204 NoContent ⇒ 返回 None（逐字不变）。
4. 模拟 Prokaryon 501 `{code:"EUREKA_CAPABILITY_MISSING"}` 在**非 strict** 模式下
   （不 fail-closed 前置）抛出的 `PermissionReplyError` 带 `error_code` + `http_status=501`。
5. `kernel_backend_info()`：env `EUREKA_KERNEL_BACKEND` 未设时探测 `/healthz` /
   `/api/health`；body `role`/`instance`/`service` 任一含 prokaryon（大小写不敏感）
   ⇒ `backend="prokaryon"`, `strict=False`, `source="canonical_probe"`。
6. 探测失败/超时/非 prokaryon ⇒ 既有语义不变（opencode / canonical|lease|absent）；
   失败附 `probe_error`（有界、不刷屏）。
7. 显式 `EUREKA_KERNEL_BACKEND=prokaryon` ⇒ 既有 strict 行为逐字不变（不探测）；
   探测**不改** `_is_strict_backend()`。

测试工艺：
- 零网络：`_request_json` 用 `httpx.MockTransport`；身份探测用伪造
  `urllib.request.urlopen`（不监听端口、不建真服务）。
- 红先证两跑制：`--mode red` 逐用例断言反事实（每案必须 AssertionError，否则判
  判据恒真 → exit 1）；`--mode green` 正向通过。
- 代码级时间墙：`threading.Timer` 硬 deadline（120s）+ 逐案 beacon；资源断言
  （本进程 RSS < 1024MB）+ finally 精确还原（env / 模块属性 / 缓存 / transport）。
- 器械自检：每条判据都经 `_check()`；被观测动作（MockTransport 请求、urlopen 调用）
  逐次记账并断言确实发生（未发生 ⇒ 该案不可判定，不报绿）。

运行：
    python modules/模块0_核适配层/test_f37_w1_kernel_identity.py --mode green
    python modules/模块0_核适配层/test_f37_w1_kernel_identity.py --mode red
正式执行经 F40：
    python test_reports/_harness/test_entry_adapter.py \
        --script <abs test path> --script-arg --mode --script-arg green
"""

import argparse
import asyncio
import json
import os
import sys
import threading
import traceback
import urllib.error
import urllib.request

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

MODE = "green"
HARD_DEADLINE_S = 120.0
RSS_LIMIT_MB = 1024.0


# ---- 判据（红先证：red 模式断言反事实） ---------------------------------------------


def _check(cond: bool, msg: str) -> None:
    if MODE == "red":
        assert not cond, f"counterfactual unexpectedly true: {msg}"
    else:
        assert cond, msg


# ---- 隔离（env / 模块属性 / 缓存 / transport；finally 精确还原） ----------------------


class _Isolation:
    def __init__(
        self,
        *,
        base: str = "http://mock.invalid",
        env_backend=None,
        env_base=None,
        source: str = "canonical",
        channel_status: str = "unknown",
    ) -> None:
        self.base = base
        self.env_backend = env_backend
        self.env_base = env_base
        self.source = source
        self.channel_status = channel_status

    def __enter__(self):
        self._snap = {
            "KERNEL_BASE_URL": kernel.KERNEL_BASE_URL,
            "KERNEL_TRANSPORT": kernel.KERNEL_TRANSPORT,
            "_KERNEL_BASE_SOURCE": kernel._KERNEL_BASE_SOURCE,
            "channel": dict(kernel.KERNEL_CHANNEL_STATE),
            "env_backend": os.environ.get("EUREKA_KERNEL_BACKEND"),
            "env_base": os.environ.get("EUREKA_KERNEL_BASE_URL"),
        }
        if self.env_backend is None:
            os.environ.pop("EUREKA_KERNEL_BACKEND", None)
        else:
            os.environ["EUREKA_KERNEL_BACKEND"] = self.env_backend
        if self.env_base is None:
            os.environ.pop("EUREKA_KERNEL_BASE_URL", None)
        else:
            os.environ["EUREKA_KERNEL_BASE_URL"] = self.env_base
        kernel.KERNEL_BASE_URL = self.base
        kernel._KERNEL_BASE_SOURCE = self.source
        kernel.KERNEL_CHANNEL_STATE.clear()
        kernel.KERNEL_CHANNEL_STATE.update({"status": self.channel_status})
        kernel._BACKEND_HEALTH.clear()
        kernel._BACKEND_IDENTITY.clear()
        kernel._client_cache.clear()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        snap = self._snap
        kernel.KERNEL_BASE_URL = snap["KERNEL_BASE_URL"]
        kernel.KERNEL_TRANSPORT = snap["KERNEL_TRANSPORT"]
        kernel._KERNEL_BASE_SOURCE = snap["_KERNEL_BASE_SOURCE"]
        kernel.KERNEL_CHANNEL_STATE.clear()
        kernel.KERNEL_CHANNEL_STATE.update(snap["channel"])
        for key, value in (("EUREKA_KERNEL_BACKEND", snap["env_backend"]),
                           ("EUREKA_KERNEL_BASE_URL", snap["env_base"])):
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        kernel._BACKEND_HEALTH.clear()
        kernel._BACKEND_IDENTITY.clear()
        kernel._client_cache.clear()
        return False


def _mock_json(status: int, payload) -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(status, json=payload))


def _mock_text(status: int, text: str) -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(status, text=text))


def _mock_empty(status: int) -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(status, content=b""))


def _mock_204() -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(204))


# ---- 伪造 urlopen（身份探测零网络） -------------------------------------------------


class _FakeResponse:
    def __init__(self, status: int, payload) -> None:
        self.status = status
        self._raw = b"" if payload is None else json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class _FakeUrlopen:
    """按 URL 路由的 urlopen 替身；逐次记账（器械自检：探测确实发生）。"""

    def __init__(self, routes: dict) -> None:
        self.routes = routes
        self.calls: list[tuple[str, object]] = []
        self._orig = urllib.request.urlopen

    def __call__(self, url, timeout=None, **kwargs):
        self.calls.append((str(url), timeout))
        action = self.routes.get(str(url))
        if action is None:
            raise urllib.error.URLError("mock: no route")
        if isinstance(action, BaseException):
            raise action
        status, payload = action
        return _FakeResponse(status, payload)

    def __enter__(self):
        urllib.request.urlopen = self
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        urllib.request.urlopen = self._orig
        return False


# ---- 用例 ---------------------------------------------------------------------------

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


@case
def case_json_code_passthrough():
    with _Isolation():
        seen = []
        transport = httpx.MockTransport(lambda request: (
            seen.append(str(request.url)),
            httpx.Response(501, json={
                "code": "EUREKA_CAPABILITY_MISSING",
                "message": "no reply capability",
                "session_id": None,
                "details": {"route": "/permission/per_x/reply"},
            }),
        )[1])
        kernel.KERNEL_TRANSPORT = transport
        raised = None
        try:
            asyncio.run(kernel._request_json(
                "POST", "/permission/per_x/reply", json_payload={"reply": "once"},
                http_error_factory=kernel.PermissionReplyError))
        except kernel.PermissionReplyError as exc:
            raised = exc
        _check(seen != [], "观测动作未发生：MockTransport 未被请求 ⇒ 当前不可判定")
        _check(raised is not None, "非 2xx 必须抛出 http_error_factory 指定异常")
        _check(isinstance(raised, kernel.PermissionReplyError), "异常类必须逐字不变")
        _check(getattr(raised, "error_code", None) == "EUREKA_CAPABILITY_MISSING",
               "error_code 必须逐字透传响应体顶层 code")
        _check(getattr(raised, "http_status", None) == 501, "http_status 必须附 501")
        _check(str(raised).startswith("核返回错误状态 POST /permission/per_x/reply: HTTP 501"),
               "既有 message 主体不得改写")


@case
def case_error_code_key_variant():
    with _Isolation():
        seen = []
        kernel.KERNEL_TRANSPORT = httpx.MockTransport(lambda request: (
            seen.append(str(request.url)),
            httpx.Response(400, json={"error_code": "E_TOOL_NOT_ALLOWED", "message": "denied"}),
        )[1])
        raised = None
        try:
            asyncio.run(kernel._request_json(
                "POST", "/session/s", json_payload={},
                http_error_factory=kernel.KernelConnectionError))
        except kernel.KernelConnectionError as exc:
            raised = exc
        _check(seen != [], "观测动作未发生：MockTransport 未被请求 ⇒ 当前不可判定")
        _check(raised is not None, "非 2xx 必须抛异常")
        _check(getattr(raised, "error_code", None) == "E_TOOL_NOT_ALLOWED",
               "error_code 键亦须逐字透传")
        _check(getattr(raised, "http_status", None) == 400, "http_status 必须附 400")


@case
def case_non_json_body_unchanged():
    with _Isolation():
        kernel.KERNEL_TRANSPORT = _mock_text(500, "<html>boom</html>")
        raised = None
        try:
            asyncio.run(kernel._request_json(
                "GET", "/config", http_error_factory=kernel.KernelConnectionError))
        except kernel.KernelConnectionError as exc:
            raised = exc
        _check(raised is not None, "非 JSON body 仍须抛既有异常")
        _check(getattr(raised, "error_code", None) is None,
               "非 JSON body 不得伪造 error_code")
        _check("boom" in str(raised), "既有 message 主体须保留响应体片段")


@case
def case_empty_body_unchanged():
    with _Isolation():
        kernel.KERNEL_TRANSPORT = _mock_empty(502)
        raised = None
        try:
            asyncio.run(kernel._request_json(
                "POST", "/session/s/abort", http_error_factory=kernel.KernelConnectionError))
        except kernel.KernelConnectionError as exc:
            raised = exc
        _check(raised is not None, "空 body 仍须抛既有异常")
        _check(getattr(raised, "error_code", None) is None, "空 body 不得伪造 error_code")
        _check("HTTP 502" in str(raised), "空 body message 语义不变")


@case
def case_no_content_204_returns_none():
    with _Isolation():
        kernel.KERNEL_TRANSPORT = _mock_204()
        result = asyncio.run(kernel._request_json("POST", "/session/s/prompt_async",
                                                  json_payload={"parts": []}))
        _check(result is None, "204 NoContent 必须返回 None（逐字不变）")


@case
def case_prokaryon_501_non_strict_reply_error_attrs():
    with _Isolation():
        seen = []
        kernel.KERNEL_TRANSPORT = httpx.MockTransport(lambda request: (
            seen.append(request.url.path),
            httpx.Response(501, json={
                "code": "EUREKA_CAPABILITY_MISSING",
                "message": "permission reply not implemented",
                "session_id": None,
                "details": {},
            }),
        )[1])
        _check(kernel._is_strict_backend() is False,
               "前置：非 strict 模式（不得由探测/测试环境置 strict）")
        raised = None
        try:
            asyncio.run(kernel.reply_permission("ses_stub", "per_1", "once"))
        except kernel.PermissionReplyError as exc:
            raised = exc
        _check(seen == ["/permission/per_1/reply"],
               "非 strict 模式必须真实投递（观测动作：/permission/per_1/reply 命中 1）")
        _check(raised is not None, "501 必须抛 PermissionReplyError")
        _check(getattr(raised, "error_code", None) == "EUREKA_CAPABILITY_MISSING",
               "上游 501 code 必须挂到 error_code")
        _check(getattr(raised, "http_status", None) == 501, "http_status 必须为 501")


@case
def case_probe_identifies_prokaryon():
    with _Isolation(base="http://probe.mock:1234", source="canonical"):
        fake = _FakeUrlopen({
            "http://probe.mock:1234/healthz": (200, {
                "ok": True, "role": "prokaryon", "ready": True,
                "instance": {"pid": 1}, "service": "eureka-prokaryon"},
           ),
        })
        with fake:
            info = kernel.kernel_backend_info()
        _check(fake.calls != [], "观测动作未发生：身份探测未调用 urlopen ⇒ 当前不可判定")
        _check(info["backend"] == "prokaryon", "探测到 prokaryon 标识须报 backend=prokaryon")
        _check(info["strict"] is False, "探测**不得**改变 strict（仅 env 决定）")
        _check(info["source"] == "canonical_probe", "source 须为 canonical_probe")
        _check(kernel._is_strict_backend() is False, "探测不得改变 _is_strict_backend")
        _check(len(fake.calls) == 1, "命中 /healthz 后不得继续探测 /api/health")


@case
def case_probe_api_health_fallback_case_insensitive():
    with _Isolation(base="http://probe.mock:2345", source="canonical"):
        fake = _FakeUrlopen({
            "http://probe.mock:2345/healthz": (200, {"role": "gateway", "service": "eureka"}),
            "http://probe.mock:2345/api/health": (200, {
                "healthy": True, "instance": {"name": "ProKaryon-exec"}}),
        })
        with fake:
            info = kernel.kernel_backend_info()
        _check(len(fake.calls) == 2, "首个端点为非 prokaryon 时须回退 /api/health（观测发生）")
        _check(info["backend"] == "prokaryon", "回退端点命中 prokaryon ⇒ backend=prokaryon")
        _check(info["source"] == "canonical_probe", "source 须为 canonical_probe")
        _check(info["strict"] is False, "探测不得置 strict")


@case
def case_probe_non_prokaryon_keeps_existing():
    with _Isolation(base="http://probe.mock:3456", source="canonical"):
        fake = _FakeUrlopen({
            "http://probe.mock:3456/healthz": (200, {"role": "opencode", "service": "opencode"}),
            "http://probe.mock:3456/api/health": (200, {"healthy": True}),
        })
        with fake:
            info = kernel.kernel_backend_info()
        _check(len(fake.calls) == 2, "两个端点都须探测（观测发生）")
        _check(info["backend"] == "opencode", "非 prokaryon ⇒ 既有 backend=opencode")
        _check(info["source"] == "canonical", "既有 source 语义不变")
        _check(info["strict"] is False, "opencode 路径 strict=False 不变")
        _check("probe_error" not in info, "探测成功（即使非 prokaryon）不得报 probe_error")


@case
def case_probe_failure_sets_probe_error():
    with _Isolation(base="http://probe.mock:4567", source="canonical"):
        fake = _FakeUrlopen({
            "http://probe.mock:4567/healthz": urllib.error.URLError("mock down"),
            "http://probe.mock:4567/api/health": urllib.error.URLError("mock down"),
        })
        with fake:
            info = kernel.kernel_backend_info()
        _check(len(fake.calls) == 2, "探测须有界尝试两个端点（观测发生）")
        _check(info["backend"] == "opencode", "探测失败 ⇒ 回退既有 backend")
        _check(info["source"] == "canonical", "探测失败 ⇒ source 保持既有值")
        _check(bool(info.get("probe_error")), "探测失败须带 probe_error（有界、可读）")
        _check(len(str(info["probe_error"])) <= 200, "probe_error 必须有界（≤200 字符）")


@case
def case_explicit_strict_priority_no_probe():
    with _Isolation(base="http://probe.mock:5678", env_backend="prokaryon",
                    env_base="http://probe.mock:5678"):
        fake = _FakeUrlopen({})
        with fake:
            info = kernel.kernel_backend_info()
        _check(fake.calls == [], "显式 strict 不得触发身份探测（walrus 优先）")
        _check(info["backend"] == "prokaryon", "显式 prokaryon 逐字不变")
        _check(info["strict"] is True, "显式 prokaryon strict=True 逐字不变")
        _check(info["source"] == "explicit", "显式 base ⇒ source=explicit")
        _check(kernel._is_strict_backend() is True, "strict 仍由 env 决定")


@case
def case_explicit_opencode_no_probe():
    with _Isolation(base="http://probe.mock:6789", env_backend="opencode",
                    env_base="http://probe.mock:6789"):
        fake = _FakeUrlopen({})
        with fake:
            info = kernel.kernel_backend_info()
        _check(fake.calls == [], "显式设置 backend 时不得探测")
        _check(info["backend"] == "opencode", "显式 opencode 逐字不变")
        _check(info["source"] == "canonical", "source 保持既有值")
        _check("probe_error" not in info, "未探测不得出现 probe_error")


# ---- 运行器（红先证两跑制 + 代码级墙 + 资源断言） -----------------------------------


def _beacon(path: str, tag: str) -> None:
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS %s\n" % tag)
        sys.stdout.flush()
    except OSError:
        pass


def _assert_resources() -> None:
    try:
        import psutil  # noqa: PLC0415 —— 可选依赖：缺失则不伪造
    except ImportError:
        return
    rss_mb = psutil.Process().memory_info().rss / (1024.0 * 1024.0)
    assert rss_mb < RSS_LIMIT_MB, "本进程 RSS %.1fMB ≥ %.0fMB" % (rss_mb, RSS_LIMIT_MB)


def _arm_watchdog(seconds: float) -> threading.Timer:
    def _kill() -> None:
        sys.stderr.write("STALL: hard deadline %.0fs exceeded\n" % seconds)
        sys.stderr.flush()
        os._exit(3)

    timer = threading.Timer(seconds, _kill)
    timer.daemon = True
    timer.start()
    return timer


def main() -> int:
    global MODE
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("red", "green"), default="green")
    parser.add_argument("--progress-file", default=os.environ.get("TEST_WALL_PROGRESS_FILE", ""))
    args = parser.parse_args()
    MODE = args.mode

    watchdog = _arm_watchdog(HARD_DEADLINE_S)
    _beacon(args.progress_file, "start:%s" % MODE)
    results = []
    try:
        _assert_resources()
        for fn in CASES:
            name = fn.__name__
            _beacon(args.progress_file, "case:%s:start" % name)
            try:
                fn()
            except AssertionError as exc:
                status = "RED_OK" if MODE == "red" else "FAIL"
                results.append({"case": name, "status": status, "error": str(exc)[:400]})
            except Exception as exc:  # noqa: BLE001 —— 非断言异常在红/绿两跑均判失败
                results.append({
                    "case": name, "status": "ERROR",
                    "error": "%s: %s" % (type(exc).__name__, exc),
                    "trace": traceback.format_exc()[-600:],
                })
            else:
                status = "FAIL_NO_ASSERTION" if MODE == "red" else "PASS"
                results.append({"case": name, "status": status, "error": None})
            _beacon(args.progress_file, "case:%s:%s" % (name, results[-1]["status"]))
            print("[%s] %-52s %s" % (MODE, name, results[-1]["status"]), flush=True)
    finally:
        watchdog.cancel()

    ok = all(r["status"] == ("RED_OK" if MODE == "red" else "PASS") for r in results)
    summary = {
        "mode": MODE,
        "ok": ok,
        "total": len(results),
        "cases": results,
        "hard_deadline_s": HARD_DEADLINE_S,
    }
    print("RESULT_JSON %s" % json.dumps(summary, ensure_ascii=False), flush=True)
    _beacon(args.progress_file, "done:%s:%s" % (MODE, "ok" if ok else "fail"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
