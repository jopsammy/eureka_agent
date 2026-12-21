# -*- coding: utf-8 -*-
"""EP-F20F21-BRIDGE-DELIVERY: chunk-pacing in-vitro.
Server sends 200 frames as CHUNKED HTTP: mode 'perchunk' (one chunk per frame, like Node SSE per res.write)
vs mode 'coalesced' (10 frames per chunk). Clients: async httpx (bridge style) / sync httpx / raw.
Measures per-frame arrival gaps => reveals per-chunk read cost per client stack. Local only."""
import socket
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8")

N = 200
FRAME = b'data: {"type":"session.next.reasoning.delta","data":{"delta":"abcdefghij"}}\n\n'
HDR = (b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
       b"Transfer-Encoding: chunked\r\nConnection: keep-alive\r\n\r\n")
PORT = 39493


def server(ready, stop, mode):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", PORT))
    srv.listen(8)
    ready.set()
    srv.settimeout(0.5)

    def handle(conn):
        try:
            req = b""
            conn.settimeout(5)
            while b"\r\n\r\n" not in req:
                d = conn.recv(4096)
                if not d:
                    return
                req += d
            conn.sendall(HDR)
            if mode == "perchunk":
                for i in range(N):
                    payload = FRAME
                    conn.sendall(("%x\r\n" % len(payload)).encode() + payload + b"\r\n")
            else:
                batch = FRAME * 10
                for _ in range(N // 10):
                    conn.sendall(("%x\r\n" % len(batch)).encode() + batch + b"\r\n")
            # hold open
            t_end = time.time() + 6
            while time.time() < t_end and not stop.is_set():
                time.sleep(0.2)
            conn.sendall(b"0\r\n\r\n")
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    while not stop.is_set():
        try:
            conn, _ = srv.accept()
        except socket.timeout:
            continue
        except OSError:
            break
        threading.Thread(target=handle, args=(conn,), daemon=True).start()
    srv.close()


def stats(ts, label):
    if len(ts) < 2:
        print("--- %-34s n=%d (insufficient)" % (label, len(ts)))
        return
    g = [(ts[i + 1] - ts[i]) * 1000 for i in range(len(ts) - 1)]
    gs = sorted(g)
    print("--- %-34s n=%3d span=%7.1fms gaps min=%.2f med=%.2f max=%.2f" % (
        label, len(ts), (ts[-1] - ts[0]) * 1000, gs[0], gs[len(gs) // 2], gs[-1]))


def client_sync():
    import httpx
    ts = []
    with httpx.stream("GET", f"http://127.0.0.1:{PORT}/event",
                      timeout=httpx.Timeout(10.0, read=None)) as r:
        for line in r.iter_lines():
            if line.startswith("data:"):
                ts.append(time.perf_counter())
    stats(ts, "sync httpx")


def client_async():
    import asyncio
    import httpx

    async def run():
        ts = []
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=None)) as c:
            async with c.stream("GET", f"http://127.0.0.1:{PORT}/event") as r:
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        ts.append(time.perf_counter())
        stats(ts, "async httpx (bridge style)")

    asyncio.run(run())


def client_raw():
    c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    c.connect(("127.0.0.1", PORT))
    f = c.makefile("rb")
    while True:
        line = f.readline()
        if line in (b"\r\n", b"\n", b""):
            break
    ts = []
    for _ in range(N):
        line = f.readline()
        if not line:
            break
        if line.startswith(b"data:"):
            ts.append(time.perf_counter())
    c.close()
    stats(ts, "raw socket")


def run_arm(mode, which):
    ready, stop = threading.Event(), threading.Event()
    th = threading.Thread(target=server, args=(ready, stop, mode), daemon=True)
    th.start()
    ready.wait(5)
    print("=== mode=%s ===" % mode)
    if which in ("all", "sync"):
        client_sync()
    if which in ("all", "async"):
        client_async()
    if which in ("all", "raw"):
        client_raw()
    stop.set()
    th.join(timeout=5)
    time.sleep(0.5)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    which = sys.argv[2] if len(sys.argv) > 2 else "all"
    if mode in ("all", "perchunk"):
        run_arm("perchunk", which)
    if mode in ("all", "coalesced"):
        run_arm("coalesced", which)
