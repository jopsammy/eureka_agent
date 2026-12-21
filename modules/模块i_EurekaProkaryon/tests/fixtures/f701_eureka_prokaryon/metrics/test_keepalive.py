"""D-T2 红先证：HTTP 连接复用（keep-alive）修复的瞬态端口耗尽。

问题：旧 `HttpClient.request` 每请求 `urllib.request.urlopen` 新建 TCP；N=100 × 45s
下 TIME_WAIT 耗尽本机动态端口（b4_r1 实测 862 次 WinError 10048，容量点被判 UNDECIDABLE）。

三条反事实（全部本地假 server，不依赖任何 dev 实例 / 核 / 产品代码）：
  1. RED  ：`EUREKA_PROBE_NO_REUSE=1`（禁用复用）跑 N=100 请求（8 线程短窗口）
            → 连接数 == 请求数（每请求一条 TCP）→ keep-alive 判据为 False；
            且「连接耗尽类 WinError（10048/10061）」注入重试耗尽时必须带
            `transient_exhausted=true`（证明失败标记能红）。
  2. GREEN：开启复用 → 同参数连接数 <= 线程数 + 2、成功率 100%、0 次 10048。
  3. GREEN：服务端强制断连（本地假 server 主动 RST/close）→ 有界重连成功、
            全部请求成功、`transient_exhausted == 0`（不计产品失败）。

另含：注入瞬时 WinError 10048 → 有界重试后成功（不直接计入失败）。

红先证落盘：`{red_ok, green_ok, counts_before, counts_after}`（默认本目录 JSON）。
代码级墙：整轮 <= 60s；每步骤 <= 10s；超时写 TIMEOUT 部分证据，不伪造绿。
"""

from __future__ import annotations

import argparse
import contextlib
import http.client as httpclient
import http.server
import json
import os
import socket
import sys
import threading
import time
from typing import Any, Callable

import probe_lib as lib

WHOLE_WALL_S = 60.0
STEP_WALL_S = 10.0
DEFAULT_REQUESTS = 100
DEFAULT_THREADS = 8


# ---------------------------------------------------------------------------
# 本地假 server
# ---------------------------------------------------------------------------


class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:  # noqa: N802 - stdlib 接口
        self._respond()

    def do_POST(self) -> None:  # noqa: N802 - stdlib 接口
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        self._respond()

    def _respond(self) -> None:
        mode = getattr(self.server, "mode", "normal")
        body = json.dumps({"ok": True, "path": self.path}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if mode == "advertise_close":
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        with contextlib.suppress(Exception):
            self.wfile.write(body)
            self.wfile.flush()
        if mode == "abrupt":
            # 强制断连：不发 Connection: close，直接关 socket，逼客户端重连。
            self.close_connection = True
            with contextlib.suppress(Exception):
                self.connection.shutdown(socket.SHUT_RDWR)
            with contextlib.suppress(Exception):
                self.connection.close()

    def log_message(self, *args: Any) -> None:  # 静音
        return


class _CountingServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], mode: str = "normal"):
        self.mode = mode
        self.connects = 0
        self._lock = threading.Lock()
        super().__init__(address, _Handler)

    def get_request(self) -> tuple[socket.socket, Any]:
        sock, addr = super().get_request()
        with self._lock:
            self.connects += 1
        return sock, addr

    @property
    def connect_count(self) -> int:
        with self._lock:
            return self.connects


class _Server:
    def __init__(self, mode: str = "normal"):
        self.server = _CountingServer(("127.0.0.1", 0), mode=mode)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
    def __enter__(self) -> "_Server":
        self.thread.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        with contextlib.suppress(Exception):
            self.server.shutdown()
        with contextlib.suppress(Exception):
            self.server.server_close()
        self.thread.join(timeout=5.0)

    @property
    def base_url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{int(port)}"

    @property
    def connect_count(self) -> int:
        return self.server.connect_count


class _SSEHandler(http.server.BaseHTTPRequestHandler):
    """SSE 流：发心跳 + 1 条事件后关闭（验证 SSE 不复用连接、不卡住）。"""

    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:  # noqa: N802 - stdlib 接口
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        with contextlib.suppress(Exception):
            self.wfile.write(b": ping\n\n")
            self.wfile.write(b'id: 1\nevent: probe\ndata: {"ok": true}\n\n')
            self.wfile.flush()
        self.close_connection = True

    def log_message(self, *args: Any) -> None:
        return


class _SSEServer:
    def __init__(self):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SSEHandler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> "_SSEServer":
        self.thread.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        with contextlib.suppress(Exception):
            self.server.shutdown()
        with contextlib.suppress(Exception):
            self.server.server_close()
        self.thread.join(timeout=5.0)

    @property
    def base_url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{int(port)}"


# ---------------------------------------------------------------------------
# 判据
# ---------------------------------------------------------------------------


def keepalive_ok(counts: dict[str, Any]) -> bool:
    """keep-alive 判据：连接数受线程数约束 + 全成功 + 无 10048。"""
    return (
        int(counts.get("connects") or 0) <= int(counts.get("threads") or 0) + 2
        and int(counts.get("ok") or 0) == int(counts.get("requests") or 0)
        and int(counts.get("winerror_10048") or 0) == 0
        and int(counts.get("failed") or 0) == 0
    )


def _run_burst(base_url: str, requests_n: int, threads: int, reuse: bool,
               deadline: float) -> dict[str, Any]:
    """短窗口 burst：requests_n 次 GET /healthz，分散到 threads 条线程。"""
    if not reuse:
        os.environ[lib.REUSE_DISABLE_ENV] = "1"
    else:
        os.environ.pop(lib.REUSE_DISABLE_ENV, None)
    client = lib.HttpClient(base_url, timeout_s=float(STEP_WALL_S), reuse=reuse)
    lock = threading.Lock()
    counters = {"ok": 0, "failed": 0, "winerror_10048": 0, "winerror_10061": 0,
                "other": 0, "transient_exhausted": 0}
    started = time.monotonic()

    def worker(index: int, count: int) -> None:
        for i in range(count):
            if time.monotonic() >= deadline:
                return
            try:
                res = client.get(f"/healthz?w={index}&i={i}")
                ok = res.status == 200
                with lock:
                    counters["ok" if ok else "failed"] += 1
            except lib.ObservationUnavailable as exc:
                text = str(exc)
                with lock:
                    counters["failed"] += 1
                    if "10048" in text:
                        counters["winerror_10048"] += 1
                    elif "10061" in text:
                        counters["winerror_10061"] += 1
                    else:
                        counters["other"] += 1
                    if "transient_exhausted=true" in text or getattr(
                            exc, "transient_exhausted", False):
                        counters["transient_exhausted"] += 1
            except Exception:  # noqa: BLE001 - 计入失败（红侧证据）
                with lock:
                    counters["failed"] += 1
                    counters["other"] += 1

    per_thread = [requests_n // threads + (1 if i < requests_n % threads else 0)
                  for i in range(threads)]
    workers = [threading.Thread(target=worker, args=(i, per_thread[i]), daemon=True)
               for i in range(threads)]
    for thread in workers:
        thread.start()
    for thread in workers:
        thread.join(timeout=max(0.05, deadline - time.monotonic()))
    alive = sum(1 for thread in workers if thread.is_alive())
    elapsed = time.monotonic() - started
    stats = client.stats
    client.close_all()
    return {
        "requests": int(requests_n),
        "threads": int(threads),
        "ok": counters["ok"],
        "failed": counters["failed"],
        "winerror_10048": counters["winerror_10048"],
        "winerror_10061": counters["winerror_10061"],
        "other_errors": counters["other"],
        "transient_exhausted": counters["transient_exhausted"],
        "reuse_enabled": bool(client.reuse),
        "http_connections": int(stats.get("connections") or 0),
        "http_requests": int(stats.get("requests") or 0),
        "http_reuse_hits": int(stats.get("reuse_hits") or 0),
        "transient_retries": int(stats.get("retries") or 0),
        "transient_resource_retries": int(stats.get("transient_retries") or 0),
        "deadline_hit": bool(time.monotonic() >= deadline),
        "worker_stuck": alive,
        "elapsed_s": round(elapsed, 4),
    }


def _with_winerror_10048(real_connect: Callable[..., None], failures: int) -> Callable[..., None]:
    """返回一个 connect 替身：前 failures 次抛 WinError 10048，其余走真实连接。"""
    state = {"remaining": int(failures), "lock": threading.Lock()}

    def connect(self: Any) -> None:
        with state["lock"]:
            if state["remaining"] > 0:
                state["remaining"] -= 1
                fail = True
            else:
                fail = False
        if fail:
            err = OSError(10048, "simulated WSAEADDRINUSE", None, 10048)
            raise err
        real_connect(self)

    return connect


def _transient_injection_case(base_url: str, failures: int, deadline: float) -> dict[str, Any]:
    """注入 WinError 10048：前 failures 次 connect 失败 → 有界重试后应成功。"""
    real_connect = httpclient.HTTPConnection.connect
    httpclient.HTTPConnection.connect = _with_winerror_10048(real_connect, failures)
    os.environ.pop(lib.REUSE_DISABLE_ENV, None)
    client = lib.HttpClient(base_url, timeout_s=float(STEP_WALL_S), reuse=True)
    try:
        started = time.monotonic()
        ok = 0
        failed = 0
        for i in range(3):
            if time.monotonic() >= deadline:
                break
            try:
                res = client.get(f"/healthz?inject={i}")
                if res.status == 200:
                    ok += 1
                else:
                    failed += 1
            except lib.ObservationUnavailable:
                failed += 1
        stats = client.stats
        return {
            "requests": 3,
            "ok": ok,
            "failed": failed,
            "transient_resource_retries": int(stats.get("transient_retries") or 0),
            "transient_exhausted": int(stats.get("transient_exhausted") or 0),
            "elapsed_s": round(time.monotonic() - started, 4),
        }
    finally:
        httpclient.HTTPConnection.connect = real_connect
        client.close_all()


def _exhaustion_case(base_url: str, deadline: float) -> dict[str, Any]:
    """10048 永不恢复：重试耗尽 → 必须抛带 transient_exhausted=true 的 ObservationUnavailable。"""
    real_connect = httpclient.HTTPConnection.connect
    httpclient.HTTPConnection.connect = _with_winerror_10048(real_connect, 10 ** 6)
    os.environ.pop(lib.REUSE_DISABLE_ENV, None)
    client = lib.HttpClient(base_url, timeout_s=float(STEP_WALL_S), reuse=True)
    raised = False
    tagged = False
    attempts = 0
    try:
        if time.monotonic() >= deadline:
            return {"raised": False, "tagged": False, "attempts": 0, "reason": "deadline"}
        try:
            client.get("/healthz")
        except lib.ObservationUnavailable as exc:
            raised = True
            tagged = bool(getattr(exc, "transient_exhausted", False)) or (
                "transient_exhausted=true" in str(exc)
            )
            attempts = int(client.stats.get("attempts") or 0)
        return {"raised": raised, "tagged": tagged, "attempts": attempts}
    finally:
        httpclient.HTTPConnection.connect = real_connect
        client.close_all()


def _abrupt_case(base_url: str, requests_n: int, deadline: float) -> dict[str, Any]:
    """服务端强制断连：复用客户端必须重连成功，且不计产品失败。"""
    os.environ.pop(lib.REUSE_DISABLE_ENV, None)
    client = lib.HttpClient(base_url, timeout_s=float(STEP_WALL_S), reuse=True)
    ok = 0
    failed = 0
    started = time.monotonic()
    try:
        for i in range(requests_n):
            if time.monotonic() >= deadline:
                break
            try:
                if client.get(f"/healthz?abrupt={i}").status == 200:
                    ok += 1
                else:
                    failed += 1
            except lib.ObservationUnavailable:
                failed += 1
        stats = client.stats
        return {
            "requests": int(requests_n),
            "ok": ok,
            "failed": failed,
            "transient_retries": int(stats.get("retries") or 0),
            "transient_exhausted": int(stats.get("transient_exhausted") or 0),
            "reconnects": int(stats.get("reconnects") or 0),
            "elapsed_s": round(time.monotonic() - started, 4),
        }
    finally:
        client.close_all()


def _sse_case(base_url: str, deadline: float) -> dict[str, Any]:
    """SSE 不得复用/不得卡住：收完帧后同客户端普通请求仍须可用。"""
    os.environ.pop(lib.REUSE_DISABLE_ENV, None)
    client = lib.HttpClient(base_url, timeout_s=float(STEP_WALL_S), reuse=True)
    started = time.monotonic()
    try:
        if time.monotonic() >= deadline:
            return {"events": 0, "ok": False, "post_sse_ok": False, "reason": "deadline"}
        sse = lib.SSEClient(client, read_timeout_s=1.0)
        events, stats = sse.collect(max_events=10, max_seconds=2.0)
        post_ok = False
        if time.monotonic() < deadline:
            try:
                post_ok = client.get("/healthz").status == 200
            except lib.ObservationUnavailable:
                post_ok = False
        return {
            "events": len(events),
            "heartbeats": int(stats.heartbeats),
            "sse_ok": len(events) >= 1,
            "post_sse_ok": post_ok,
            "elapsed_s": round(time.monotonic() - started, 4),
        }
    finally:
        client.close_all()


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def run(requests_n: int, threads: int, json_out: str) -> int:
    started = time.monotonic()
    deadline = started + WHOLE_WALL_S
    os.environ.pop(lib.REUSE_DISABLE_ENV, None)

    payload: dict[str, Any] = {
        "case": "D-T2 keepalive red-first",
        "whole_wall_s": WHOLE_WALL_S,
        "step_wall_s": STEP_WALL_S,
        "requests": requests_n,
        "threads": threads,
    }

    # --- 1) 反事实 1/2：复用关闭 vs 开启（同一假 server） ---
    try:
        with _Server("normal") as server:
            before = _run_burst(server.base_url, requests_n, threads, reuse=False,
                                deadline=min(deadline, time.monotonic() + STEP_WALL_S))
            before["connects_observed_by_server"] = server.connect_count
        with _Server("normal") as server:
            after = _run_burst(server.base_url, requests_n, threads, reuse=True,
                               deadline=min(deadline, time.monotonic() + STEP_WALL_S))
            after["connects_observed_by_server"] = server.connect_count
    except Exception as exc:  # noqa: BLE001
        payload.update({"status": "BLOCKED", "reason": f"burst_setup: {type(exc).__name__}: {exc}"})
        _write(payload, json_out)
        return 2

    before["connects"] = int(before.pop("connects_observed_by_server", 0))
    after["connects"] = int(after.pop("connects_observed_by_server", 0))
    payload["counts_before"] = before
    payload["counts_after"] = after

    # RED = 反事实断言（禁用复用 → 判据必须为 False，且抛 AssertionError）
    red_assertion_raised = False
    try:
        assert keepalive_ok(before), "counterfactual (no reuse) should fail the keepalive predicate"
    except AssertionError as exc:
        red_assertion_raised = True
        payload["red_detail"] = str(exc)

    # GREEN = 正向断言
    green_assertion_passed = False
    try:
        assert keepalive_ok(after), "reuse run should satisfy the keepalive predicate"
        green_assertion_passed = True
    except AssertionError as exc:
        payload["green_detail_burst"] = str(exc)

    # --- 2) 注入瞬时 10048 ---
    try:
        with _Server("normal") as server:
            injected = _transient_injection_case(server.base_url, failures=2,
                                                 deadline=min(deadline, time.monotonic() + STEP_WALL_S))
    except Exception as exc:  # noqa: BLE001
        injected = {"ok": 0, "failed": 99, "error": f"{type(exc).__name__}: {exc}"}
    payload["inject_10048"] = injected

    # --- 3) 10048 永不恢复：重试耗尽必须带标记 ---
    try:
        with _Server("normal") as server:
            exhaustion = _exhaustion_case(server.base_url,
                                          deadline=min(deadline, time.monotonic() + STEP_WALL_S))
    except Exception as exc:  # noqa: BLE001
        exhaustion = {"raised": False, "tagged": False, "error": f"{type(exc).__name__}: {exc}"}
    payload["exhaustion"] = exhaustion

    # --- 4) 服务端强制断连 ---
    try:
        with _Server("abrupt") as server:
            abrupt = _abrupt_case(server.base_url, requests_n=40,
                                  deadline=min(deadline, time.monotonic() + STEP_WALL_S))
    except Exception as exc:  # noqa: BLE001
        abrupt = {"ok": 0, "failed": 99, "error": f"{type(exc).__name__}: {exc}"}
    payload["abrupt_close"] = abrupt

    # --- 5) SSE 流式路径（Connection: close，不得复用/卡住） ---
    try:
        with _SSEServer() as server:
            sse_case = _sse_case(server.base_url,
                                 deadline=min(deadline, time.monotonic() + STEP_WALL_S))
    except Exception as exc:  # noqa: BLE001
        sse_case = {"events": 0, "sse_ok": False, "post_sse_ok": False,
                    "error": f"{type(exc).__name__}: {exc}"}
    payload["sse_path"] = sse_case

    # --- 判据汇总 ---
    red_ok = bool(red_assertion_raised) and bool(exhaustion.get("tagged"))
    green_ok = bool(
        green_assertion_passed
        and int(after.get("winerror_10048") or 0) == 0
        and int(after.get("ok") or 0) == requests_n
        # 注入 10048：必须重试过且最终全部成功（未被计入产品失败）
        and int(injected.get("ok") or 0) == int(injected.get("requests") or 0)
        and int(injected.get("transient_resource_retries") or 0) >= 1
        and int(injected.get("transient_exhausted") or 0) == 0
        # 强制断连：重连成功、无产品失败、无瞬态耗尽
        and int(abrupt.get("ok") or 0) == int(abrupt.get("requests") or 0)
        and int(abrupt.get("failed") or 0) == 0
        and int(abrupt.get("transient_exhausted") or 0) == 0
        # SSE：帧可读 + 复用客户端在同一连接池上仍可继续普通请求
        and bool(sse_case.get("sse_ok"))
        and bool(sse_case.get("post_sse_ok"))
    )

    elapsed = time.monotonic() - started
    payload.update({
        "red_ok": red_ok,
        "green_ok": green_ok,
        "red_assertion_raised": red_assertion_raised,
        "green_assertion_passed": green_assertion_passed,
        "elapsed_s": round(elapsed, 3),
        "status": "PASS" if (red_ok and green_ok) else "FAIL",
    })
    if elapsed > WHOLE_WALL_S:
        payload["status"] = "TIMEOUT"
        payload["reason"] = f"whole_wall_exceeded elapsed={elapsed:.3f}s limit={WHOLE_WALL_S}s"
    _write(payload, json_out)
    print(json.dumps({k: payload.get(k) for k in
                      ("status", "red_ok", "green_ok", "elapsed_s")}, ensure_ascii=False))
    return 0 if payload["status"] == "PASS" else 1


def _write(payload: dict[str, Any], json_out: str) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
    if json_out:
        os.makedirs(os.path.dirname(os.path.abspath(json_out)), exist_ok=True)
        with open(json_out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)


def main(argv: list[str] | None = None) -> int:
    lib.configure_stdio()
    parser = argparse.ArgumentParser(description="D-T2 keepalive red-first self-test")
    parser.add_argument("--requests", type=int, default=DEFAULT_REQUESTS)
    parser.add_argument("--threads", type=int, default=DEFAULT_THREADS)
    parser.add_argument("--json-out", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "test_keepalive.json"))
    args = parser.parse_args(argv)
    return run(max(1, int(args.requests)), max(1, min(32, int(args.threads))), args.json_out)


if __name__ == "__main__":
    sys.exit(main())
