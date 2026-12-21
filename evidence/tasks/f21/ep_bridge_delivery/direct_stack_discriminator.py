# -*- coding: utf-8 -*-
"""EP-F20F21: direct-subscription stack discriminator. Three DIRECT kernel subscribers from one process:
raw / httpx-async(bridge-style) / httpx-sync. One burst. Same kernel, same moment."""
import asyncio
import socket
import sys
import threading
import time

import httpx

sys.stdout.reconfigure(encoding="utf-8")

PROMPT = ("请直接输出 120 行内容：每行形如『行N: 这是第N行测试文本』（N 从 1 到 120），"
          "不要任何解释、不要省略、不要使用代码块。")
K = "http://127.0.0.1:4096/event"


class Raw(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.ts = []
        self.stop = threading.Event()

    def run(self):
        s = socket.create_connection(("127.0.0.1", 4096), timeout=5)
        s.sendall(b"GET /event HTTP/1.1\r\nHost: 127.0.0.1:4096\r\nAccept: text/event-stream\r\nConnection: keep-alive\r\n\r\n")
        s.settimeout(0.4)
        t0 = time.perf_counter()
        buf = b""
        seps = 0
        while not self.stop.is_set():
            try:
                chunk = s.recv(262144)
            except socket.timeout:
                continue
            if not chunk:
                break
            t = time.perf_counter() - t0
            buf += chunk
            n = buf.count(b"\n\n") - seps
            if n > 0:
                for _ in range(n):
                    self.ts.append(t)
                seps += n
            if len(buf) > 2_000_000:
                buf = buf[-64:]
        s.close()


def async_reader():
    ts = []

    async def run():
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=None)) as c:
            async with c.stream("GET", K) as r:
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        ts.append(0)  # placeholder
    asyncio.run(run())
    return ts


def main():
    raw = Raw()
    raw.start()

    # async thread
    a_ts = []
    def a_thread():
        async def run():
            async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=None)) as c:
                async with c.stream("GET", K) as r:
                    async for line in r.aiter_lines():
                        if line.startswith("data:"):
                            a_ts.append(time.perf_counter())
        asyncio.run(run())
    at = threading.Thread(target=a_thread, daemon=True)
    at.start()

    # sync thread
    s_ts = []
    def s_thread():
        with httpx.stream("GET", K, timeout=httpx.Timeout(10.0, read=None)) as r:
            for line in r.iter_lines():
                if line.startswith("data:"):
                    s_ts.append(time.perf_counter())
    st = threading.Thread(target=s_thread, daemon=True)
    st.start()

    time.sleep(8.0)
    with httpx.Client(timeout=30) as client:
        r = client.post("http://127.0.0.1:8770/api/session", json={})
        body = r.json()
        sid = body.get("id") or (body.get("data") or {}).get("id")
        r2 = client.post("http://127.0.0.1:8770/api/session/%s/prompt" % sid,
                         json={"prompt": {"text": PROMPT}})
    print("drive:", sid, r2.status_code, flush=True)
    time.sleep(55.0)
    raw.stop.set()

    def stats(ts, label):
        ts = sorted(ts)
        if len(ts) < 2:
            print("--- %-24s n=%d" % (label, len(ts)))
            return
        g = [(ts[i + 1] - ts[i]) * 1000 for i in range(len(ts) - 1)]
        gs = sorted(g)
        print("--- %-24s n=%3d span=%8.1fs gaps min=%.2f med=%.2f max=%.2f" % (
            label, len(ts), ts[-1] - ts[0], gs[0], gs[len(gs) // 2], gs[-1]))

    stats(raw.ts, "raw direct")
    stats(a_ts, "httpx-async direct")
    stats(s_ts, "httpx-sync direct")


if __name__ == "__main__":
    main()
