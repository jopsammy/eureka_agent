# -*- coding: utf-8 -*-
"""EP-F20F21-BRIDGE-DELIVERY in-vitro: same-format server (HTTP/1.0 until-EOF SSE-like),
burst 100 frames; compare client read stacks: sync httpx / async httpx / raw socket.
Local only; ports 39485..39487."""
import socket
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8")

N = 100
FRAME = b'data: {"type":"session.next.reasoning.delta","data":{"delta":"abcdefghij"}}\n\n'
PORT = 39485
HDR = (b"HTTP/1.0 200 OK\r\nContent-Type: text/event-stream; charset=utf-8\r\n"
       b"Cache-Control: no-cache\r\n\r\n")


def server(ready, bursts, stop_event):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", PORT))
    s.listen(5)
    ready.set()
    s.settimeout(1.0)

    def responder(conn, n):
        try:
            conn.sendall(HDR)
            for _ in range(n):
                conn.sendall(FRAME)
            time.sleep(1.5)
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    while not stop_event.is_set():
        try:
            conn, _ = s.accept()
        except socket.timeout:
            continue
        except OSError:
            break
        threading.Thread(target=responder, args=(conn, N), daemon=True).start()
    s.close()


def gaps(ts, label):
    if len(ts) < 2:
        print(f"--- {label}: received {len(ts)}/{N} (insufficient)")
        return
    g = [round((ts[i+1]-ts[i]) * 1000, 2) for i in range(len(ts)-1)]
    gs = sorted(g)
    span = round((ts[-1]-ts[0])*1000, 1)
    print(f"--- {label}: n={len(ts)} span={span}ms gaps min={gs[0]} med={gs[len(gs)//2]} max={gs[-1]}")
    print(f"    first 15 gaps: {g[:15]}")


def client_sync():
    import httpx
    ts = []
    with httpx.stream("GET", f"http://127.0.0.1:{PORT}/api/event",
                      timeout=httpx.Timeout(10.0, read=None)) as r:
        for line in r.iter_lines():
            if line.startswith("data:"):
                ts.append(time.perf_counter())
    gaps(ts, "sync httpx  (census style)")


def client_async():
    import asyncio
    import httpx

    async def run():
        ts = []
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=None)) as c:
            async with c.stream("GET", f"http://127.0.0.1:{PORT}/api/event") as r:
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        ts.append(time.perf_counter())
        gaps(ts, "async httpx (bridge style)")

    asyncio.run(run())


def client_raw():
    c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    c.connect(("127.0.0.1", PORT))
    f = c.makefile("rb")
    # skip headers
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
    gaps(ts, "raw socket  (control)")


def main():
    ready = threading.Event()
    stop_event = threading.Event()
    th = threading.Thread(target=server, args=(ready, [1, 2, 3], stop_event), daemon=True)
    th.start()
    ready.wait(5)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "sync"):
        client_sync()
    if which in ("all", "async"):
        client_async()
    if which in ("all", "raw"):
        client_raw()
    stop_event.set()
    th.join(timeout=5)


if __name__ == "__main__":
    main()
