"""C7 network guard: installed via PYTHONPATH so it also loads in every child
process the test suite spawns. Any attempt to open a TCP connection or to resolve
a hostname raises RuntimeError immediately.

If test_offline.py still reports 30/30 OK under this guard, the suite provably
performs zero network I/O (in-process AND in its subprocesses).
"""
import socket

_orig_getaddrinfo = socket.getaddrinfo


def _blocked(*a, **k):
    raise RuntimeError("C7_NETGUARD: network access attempted: %r %r"
                       % (a[:2], sorted(k)))


def _connect(self, address, *a, **k):
    _blocked(self, address)


socket.socket.connect = _connect
socket.socket.connect_ex = lambda self, addr, *a, **k: _blocked(self, addr)
socket.getaddrinfo = _blocked
socket.create_connection = _blocked
