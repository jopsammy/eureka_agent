"""GN R5 SOFT-R5-1：listen backlog 必须在构造期（server_activate）生效。"""
import os
import socket

import http_api  # type: ignore


class _App:
    def note_sse_drop(self):
        pass


def test_listen_backlog_applied_at_construction(monkeypatch):
    seen = []
    real_listen = socket.socket.listen

    def spy(self, backlog=0):
        seen.append(int(backlog))
        return real_listen(self, backlog)

    monkeypatch.setattr(socket.socket, "listen", spy)
    monkeypatch.setenv("EUREKA_HTTP_LISTEN_BACKLOG", "128")
    server = http_api.make_server(_App(), "127.0.0.1", 0)
    try:
        assert server.request_queue_size == 128
        assert 128 in seen, "listen(128) 未在构造期发生: %r" % (seen,)
    finally:
        server.server_close()


def test_listen_backlog_env_override(monkeypatch):
    seen = []
    real_listen = socket.socket.listen

    def spy(self, backlog=0):
        seen.append(int(backlog))
        return real_listen(self, backlog)

    monkeypatch.setattr(socket.socket, "listen", spy)
    monkeypatch.setenv("EUREKA_HTTP_LISTEN_BACKLOG", "64")
    server = http_api.make_server(_App(), "127.0.0.1", 0)
    try:
        assert 64 in seen
    finally:
        server.server_close()
