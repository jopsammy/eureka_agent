# -*- coding: utf-8 -*-
"""EP-F20F21-BRIDGE-DELIVERY: read-loop wrapper ablation (perchunk server, async httpx).
Arms: A direct aiter_lines | B +create_task | C +wait_for(task) | D +wait_for(shield(task)) [bridge-exact].
Isolates which wrapper layer introduces per-frame pacing (if any) in vitro."""
import asyncio
import socket
import sys
import threading
import time

import httpx

sys.stdout.reconfigure(encoding="utf-8")

N = 200
FRAME = b'data: {"type":"session.next.reasoning.delta","data":{"delta":"abcdefghij"}}\n\n'
HDR = (b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n"
       b"Transfer-Encoding: chunked\r\nConnection: keep-alive\r\n\r\n")
PORT = 39494


def server(ready, stop):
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
            for _ in range(N):
                conn.sendall(("%x\r\n" % len(FRAME)).encode() + FRAME + b"\r\n")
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
        print("--- %-40s n=%d (insufficient)" % (label, len(ts)))
        return
    g = [(ts[i + 1] - ts[i]) * 1000 for i in range(len(ts) - 1)]
    gs = sorted(g)
    print("--- %-40s n=%3d span=%8.1fms gaps min=%.2f med=%.2f max=%.2f" % (
        label, len(ts), (ts[-1] - ts[0]) * 1000, gs[0], gs[len(gs) // 2], gs[-1]))


async def arm(which):
    ts = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=None)) as c:
        async with c.stream("GET", f"http://127.0.0.1:{PORT}/event") as r:
            if which == "A":
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        ts.append(time.perf_counter())
            else:
                it = r.aiter_lines()
                n = 0
                while n < N:
                    if which == "B":
                        line = await asyncio.create_task(it.__anext__())
                    elif which == "C":
                        line = await asyncio.wait_for(asyncio.create_task(it.__anext__()), 15)
                    else:  # D bridge-exact
                        line = await asyncio.wait_for(
                            asyncio.shield(asyncio.create_task(it.__anext__())), 15)
                    if line.startswith("data:"):
                        ts.append(time.perf_counter())
                        n += 1
    stats(ts, "arm %s" % which)


def run_arm(which):
    ready, stop = threading.Event(), threading.Event()
    th = threading.Thread(target=server, args=(ready, stop), daemon=True)
    th.start()
    ready.wait(5)
    asyncio.run(arm(which))
    stop.set()
    th.join(timeout=5)
    time.sleep(0.4)


if __name__ == "__main__":
    for w in sys.argv[1] or "ABCD":
        run_arm(w)
