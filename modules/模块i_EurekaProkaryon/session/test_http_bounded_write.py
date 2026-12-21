"""核 HTTP 有界并发 + 写超时（popper-sword 红先证；真 socket，不用 mock 假装）。

事故（2026-12-12）：`_send_json` 的 `wfile.write` 无写超时 + `ThreadingHTTPServer` 每连接
无界 spawn 线程 ⇒ 大量「大响应 + 慢读/弃连客户端」把 handler 线程堆满，`/session/status`
被拖到 8s 超时 → Cherry TURN_WATCHDOG fail-close 杀全簇。

本套件结构性注入「并发大响应 + 故意慢读客户端」（真 socket + 小 SO_RCVBUF 强制写阻塞）：

- R1（有界池）：开 N 路慢读大响应，观测 handler 线程数。改前无界增长（> MAX_WORKERS）⇒ RED；
  改后 ≤ MAX_WORKERS+余量 ⇒ GREEN。
- R2（写超时）：单路慢读大响应，在 write_timeout+slack 窗口内 handler 线程必须被回收。
  改前无超时 ⇒ 不回收 ⇒ RED；改后超时触发 ⇒ 回收 ⇒ GREEN。
- R3（Connection: close 大响应完整交付）：HTTP/1.1 + `Connection: close` 请求
  `/session/s1/message`（2MB 大 JSON），必须读到完整 `Content-Length` body 且 JSON 可解析。
  改前 `_write_body_bounded` 把协议标志 `close_connection` 当断连探针，分块循环首轮即
  raise 被吞 ⇒ 0 字节 body ⇒ RED；改后完整交付 ⇒ GREEN。
- R4（HTTP/1.0 默认 close 大响应完整交付）：HTTP/1.0 无 `Connection` 头（协议默认 close），
  同样必须读到完整 body 且 JSON 可解析。改前同因 0 字节 ⇒ RED；改后 GREEN。
- 对照（keep-alive 完整交付 green control）：同 URL、HTTP/1.1 keep-alive
  （`Connection: keep-alive` 与无 `Connection` 头两种形态）必须读到完整 body。

器械自检：客户端确已连接、请求确被接受（service.messages 被调用）、payload 确 > socket
缓冲（否则写不阻塞，测试不成立）；R3/R4/对照另断言 `Content-Length > 65536`（确已跨过
`_WIRE_CHUNK_BYTES` 分块阈值）。

时间墙：session/conftest.py（单案 ≤30s / 整轮 ≤120s，代码级）。本文件只用有 deadline 的
有界轮询（无 unbounded sleep 循环）。
"""

from __future__ import annotations

import json
import socket
import threading
import time

import http_api  # type: ignore

# 大响应体：远大于 loopback socket buffer（配合客户端小 SO_RCVBUF 强制写阻塞）。
_PAYLOAD_STRING = "x" * (2 * 1024 * 1024)
_MESSAGES_OK = 0


def _big_payload() -> dict:
    global _MESSAGES_OK
    _MESSAGES_OK += 1
    return {"messages": [{"role": "assistant", "text": _PAYLOAD_STRING}]}


class _FakeService:
    def messages(self, session_id, after_seq, limit):  # 命中 GET /session/:id/message
        return _big_payload()

    def note_rejection(self):  # 错误路径兜底（本套件不走）
        pass


class _FakeApp:
    def __init__(self, service):
        self.service = service
        self.config = None
        self.not_ready_reason = None
        self.role = "executor"


def _start_server():
    global _MESSAGES_OK
    _MESSAGES_OK = 0
    app = _FakeApp(_FakeService())
    server = http_api.make_server(app, "127.0.0.1", 0)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    time.sleep(0.05)  # 让 serve_forever 先进入 accept 循环
    return server, port, thread


def _open_slow_client(port: int, session_id: str = "s1") -> socket.socket:
    """连接 + 发请求 + 绝不读响应体；小 SO_RCVBUF 保证服务端写阻塞。"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
    sock.settimeout(5.0)
    sock.connect(("127.0.0.1", port))
    sock.sendall(
        ("GET /session/%s/message HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n" % session_id).encode()
    )
    return sock


def _new_threads(baseline):
    return [t for t in threading.enumerate() if t.is_alive() and t not in baseline]


def _wait_until(predicate, deadline_s: float, step_s: float = 0.05) -> bool:
    """有界轮询（deadline 兜底；非 unbounded sleep 循环）。"""
    end = time.monotonic() + max(0.0, deadline_s)
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(step_s)
    return predicate()


def _close_all(socks):
    for s in socks:
        try:
            s.close()
        except OSError:
            pass


def _shutdown(server, clients, thread):
    _close_all(clients)
    try:
        server.shutdown()
    except Exception:  # noqa: BLE001 - 关停 best-effort
        pass
    try:
        server.server_close()
    except Exception:  # noqa: BLE001
        pass
    thread.join(timeout=5.0)


# ============================================================ R1：有界并发池
def test_handler_threads_bounded_under_slow_clients(monkeypatch):
    """改前：20 路慢读 ⇒ handler 线程无界堆积。改后：≤ MAX_WORKERS+余量。"""
    max_workers = 4
    monkeypatch.setenv("EUREKA_HTTP_MAX_WORKERS", str(max_workers))
    server, port, thread = _start_server()
    baseline = set(threading.enumerate())
    clients = []
    try:
        n_clients = 20
        for _ in range(n_clients):
            clients.append(_open_slow_client(port))

        # 等待线程堆积到平台期（有界 ≤3s）。
        _wait_until(lambda: len(_new_threads(baseline)) >= min(n_clients, max_workers),
                    deadline_s=3.0)

        # 器械自检：请求确实被接受（大响应进入写路径），payload 确实触发阻塞。
        assert _MESSAGES_OK > 0, "器械自检失败：service.messages 未被调用（请求未进入被测路径）"

        new_threads = _new_threads(baseline)
        bounded = max_workers + 2  # 余量：serve_forever/handler 边界抖动
        assert len(new_threads) <= bounded, (
            "RED/FAIL：慢读大响应下 handler 线程无界堆积——实测 %d 个 > 上限 %d（MAX_WORKERS=%d）。"
            "预期有界池把并发 handler 线程限制在 ≤%d。当前线程=%r"
            % (len(new_threads), bounded, max_workers, bounded,
               [t.name for t in new_threads])
        )
    finally:
        _shutdown(server, clients, thread)


# ============================================================ R2：写超时回收
def test_write_timeout_releases_stuck_writer(monkeypatch):
    """改前：慢读 + 弃连使 handler 线程在写超时窗口内不释放。改后：超时触发即回收。"""
    write_timeout = 5.0  # 规范下限（禁 <5s）
    monkeypatch.setenv("EUREKA_HTTP_WRITE_TIMEOUT_S", str(write_timeout))
    monkeypatch.setenv("EUREKA_HTTP_MAX_WORKERS", "8")
    server, port, thread = _start_server()
    baseline = set(threading.enumerate())
    clients = []
    try:
        clients.append(_open_slow_client(port))
        # 器械自检：写确实进入阻塞态（handler 线程出现）。
        assert _wait_until(lambda: len(_new_threads(baseline)) >= 1, deadline_s=3.0), (
            "器械自检失败：未观测到 handler 线程（请求未进入被测路径）"
        )

        # 期望在写超时 + slack 内线程被回收。
        slack = 3.0
        reclaimed = _wait_until(lambda: len(_new_threads(baseline)) == 0,
                                deadline_s=write_timeout + slack, step_s=0.1)
        remaining = _new_threads(baseline)
        assert reclaimed, (
            "RED/FAIL：慢读/弃连客户端使 handler 线程在 %.1fs 内未释放——写无超时 ⇒ 无界阻塞。"
            "写超时应于 %.1fs 触发并回收线程。仍存活线程=%r"
            % (write_timeout + slack, write_timeout, [t.name for t in remaining])
        )
    finally:
        _shutdown(server, clients, thread)


# ============================================================ R3/R4/对照：大响应完整交付
# 读取超时标定：10s（单案 conftest 硬墙 30s；本机 loopback 2MB 实测 <<1s，10s 为
# 安全余量，仅用于把「对端不读/不关」转成确定失败而非无限等待）。读取按 deadline 轮询。
_READ_DEADLINE_S = 10.0


def _raw_http_get(port: int, request_text: str, timeout_s: float = _READ_DEADLINE_S):
    """真 socket 发原始请求，按 Content-Length 读完整 body，返回 (status_line, headers, body, content_length)。

    对端提前关闭（recv 返回 b""）即停止并返回已读部分，由调用方断言完整性；
    deadline 内未读完同样停止并返回已读部分（不无限阻塞）。
    """
    deadline = time.monotonic() + max(0.1, timeout_s)
    sock = socket.create_connection(("127.0.0.1", port), timeout=timeout_s)
    try:
        sock.settimeout(timeout_s)
        sock.sendall(request_text.encode("latin-1"))
        data = bytearray()
        header_end = -1
        while header_end < 0:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AssertionError("响应头未在 deadline 内读完")
            sock.settimeout(min(remaining, timeout_s))
            try:
                chunk = sock.recv(65536)
            except socket.timeout:
                raise AssertionError("响应头读取超时")
            if not chunk:
                raise AssertionError("连接在响应头完成前关闭")
            data.extend(chunk)
            header_end = data.find(b"\r\n\r\n")
        header_bytes = bytes(data[:header_end])
        body = bytearray(data[header_end + 4:])
        header_lines = header_bytes.decode("latin-1").split("\r\n")
        status_line = header_lines[0]
        headers = {}
        for line in header_lines[1:]:
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().lower()] = value.strip()
        content_length = int(headers.get("content-length", "0"))
        while len(body) < content_length:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            sock.settimeout(min(remaining, timeout_s))
            try:
                chunk = sock.recv(min(65536, content_length - len(body)))
            except socket.timeout:
                break
            if not chunk:
                break
            body.extend(chunk)
        return status_line, headers, bytes(body), content_length
    finally:
        try:
            sock.close()
        except OSError:
            pass


def _assert_large_json_response_complete(status_line, headers, body, content_length, label):
    assert " 200 " in status_line, "%s：状态行非 200：%r" % (label, status_line)
    assert content_length > 65536, (
        "%s：器械自检失败——Content-Length=%d 未跨过 65536 分块阈值，未进入被测路径"
        % (label, content_length)
    )
    assert len(body) == content_length, (
        "RED/FAIL：%s 大响应体截断——Content-Length=%d，实读 %d 字节（差 %d）。"
        "close_connection 协议标志被误当断连探针时 body 为 0；期望完整交付。"
        % (label, content_length, len(body), content_length - len(body))
    )
    payload = json.loads(body.decode("utf-8"))
    assert payload["messages"][0]["text"] == _PAYLOAD_STRING, (
        "%s：JSON 内容不完整/不一致（messages[0].text 长度 %d，期望 %d）"
        % (label, len(payload["messages"][0]["text"]), len(_PAYLOAD_STRING))
    )


def test_close_connection_large_response_complete():
    """R3：HTTP/1.1 + Connection: close（合法请求）必须收到完整大 JSON body。"""
    server, port, thread = _start_server()
    try:
        result = _raw_http_get(
            port,
            "GET /session/s1/message HTTP/1.1\r\nHost: 127.0.0.1\r\n"
            "Connection: close\r\n\r\n",
        )
        _assert_large_json_response_complete(*result, label="R3(Connection: close)")
    finally:
        _shutdown(server, [], thread)


def test_http10_default_close_large_response_complete():
    """R4：HTTP/1.0 无 Connection 头（协议默认 close）必须收到完整大 JSON body。"""
    server, port, thread = _start_server()
    try:
        result = _raw_http_get(
            port,
            "GET /session/s1/message HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n",
        )
        _assert_large_json_response_complete(*result, label="R4(HTTP/1.0 close)")
    finally:
        _shutdown(server, [], thread)


def test_keepalive_large_response_complete():
    """对照：同 URL HTTP/1.1 keep-alive（显式 keep-alive 与无 Connection 头）完整交付。"""
    server, port, thread = _start_server()
    try:
        for extra_header, label in (
            ("Connection: keep-alive\r\n", "control(Connection: keep-alive)"),
            ("", "control(HTTP/1.1 无 Connection 头)"),
        ):
            result = _raw_http_get(
                port,
                "GET /session/s1/message HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                + extra_header + "\r\n",
            )
            _assert_large_json_response_complete(*result, label=label)
    finally:
        _shutdown(server, [], thread)
