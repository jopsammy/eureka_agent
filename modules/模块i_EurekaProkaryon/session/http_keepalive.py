"""进程内 HTTP keep-alive 连接池（exec router → shard 的短请求复用）。

动机（F701-P1 实测）：高频 state 轮询下，每请求新建 TCP 连接会把主机临时端口
池打满（Windows ``WSAEADDRINUSE/WinError 10048``），连接失败被上层误当成
`EUREKA_SHARD_DOWN` / `EUREKA_NOT_READY`。本池只复用连接，不改变请求/响应语义。

边界：只服务本进程到本机 shard 的调用；失败照常上抛，由调用方决定 fail-closed。
"""

from __future__ import annotations

import http.client
import threading
import time


class HttpKeepAlivePool:
    def __init__(self, *, timeout: float = 8.0, max_idle_per_host: int = 64) -> None:
        self.timeout = float(timeout)
        self.max_idle_per_host = max(1, int(max_idle_per_host))
        self._lock = threading.Lock()
        self._idle: dict[tuple[str, int], list[http.client.HTTPConnection]] = {}
        self._closed = False

    def close(self) -> None:
        with self._lock:
            self._closed = True
            buckets = list(self._idle.values())
            self._idle.clear()
        for bucket in buckets:
            for conn in bucket:
                self._discard(conn)

    def request(self, host: str, port: int, method: str, path: str,
                *, body: bytes | None = None, timeout: float | None = None,
                headers: dict | None = None) -> tuple[int, bytes]:
        key = (str(host), int(port))
        wait_s = float(self.timeout if timeout is None else timeout)
        last: Exception | None = None
        # 复用失败（服务端 Connection: close / 连接已被回收）时重试一次新连接。
        for attempt in range(2):
            conn = self._take(key, wait_s)
            try:
                merged = {"Content-Type": "application/json; charset=utf-8",
                          "Accept": "application/json"}
                if headers:
                    merged.update(headers)
                conn.request(method, path, body=body, headers=merged)
                response = conn.getresponse()
                raw = response.read()
                status = int(response.status)
                if getattr(response, "will_close", False) or \
                        str(response.getheader("Connection", "")).lower() == "close":
                    self._discard(conn)
                else:
                    self._give_back(key, conn)
                return status, raw
            except Exception as exc:  # noqa: BLE001 - 连接层失败：丢弃并重试一次
                last = exc
                self._discard(conn)
                if attempt == 0:
                    time.sleep(0.02)
                    continue
                raise
        raise last if last is not None else RuntimeError("http keepalive request failed")

    # ------------------------------------------------------------- internals
    def _take(self, key: tuple[str, int], timeout: float) -> http.client.HTTPConnection:
        with self._lock:
            bucket = self._idle.get(key)
            conn = bucket.pop() if bucket else None
        if conn is not None:
            # 2026-12-16：复用连接必须同步更新**已有 socket** 的超时。只赋
            # ``conn.timeout`` 只影响未来 connect；已建立的 sock 仍按建连时的旧短超时
            # 触发 socket.timeout（如 5s 建连 conn 被 120s 的 fork 复用 → 5s 即计时）。
            try:
                conn.timeout = timeout
                sock = getattr(conn, "sock", None)
                if sock is not None:
                    sock.settimeout(timeout)
                return conn
            except Exception:  # noqa: BLE001 - 更新失败不得沿用旧超时连接
                self._discard(conn)
        return http.client.HTTPConnection(key[0], key[1], timeout=timeout)

    def _give_back(self, key: tuple[str, int], conn: http.client.HTTPConnection) -> None:
        with self._lock:
            if self._closed:
                close_now = True
            else:
                close_now = False
                bucket = self._idle.setdefault(key, [])
                if len(bucket) < self.max_idle_per_host:
                    bucket.append(conn)
                else:
                    close_now = True
        if close_now:
            self._discard(conn)

    @staticmethod
    def _discard(conn: http.client.HTTPConnection) -> None:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass
