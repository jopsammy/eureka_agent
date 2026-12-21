# -*- coding: utf-8 -*-
"""EP-F20F21: real adapter client (u0_kernel_adapter.connect_event_stream) vs raw — both from THIS
process, direct to kernel, one burst. Discriminates 'adapter client stack' vs 'bridge process context'."""
import asyncio
import os
import socket
import sys
import threading
import time

os.environ.setdefault("EUREKA_KERNEL_BASE_URL", "http://127.0.0.1:4096")
sys.path.insert(0, r"D:\eureka_agent\modules")

import httpx  # noqa: E402

from 模块0_核适配层 import u0_kernel_adapter as A  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

PROMPT = ("请直接输出 120 行内容：每行形如『行N: 这是第N行测试文本』（N 从 1 到 120），"
          "不要任何解释、不要省略、不要使用代码块。")


class Raw(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.ts = []
        self.stop = threading.Event()
        self.error = None

    def run(self):
        try:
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
        except Exception as e:  # noqa: BLE001
            self.error = "%s: %s" % (type(e).__name__, str(e)[:100])


def main():
    raw = Raw()
    raw.start()

    a_ts = []
    a_err = []

    def a_thread():
        async def run():
            try:
                handle = await A.connect_event_stream()
                it = handle.aiter()
                n = 0
                while n < 3000:
                    ev = await it.__anext__()
                    t = time.perf_counter()
                    if isinstance(ev, dict) and "delta" in str(ev.get("type", "")):
                        a_ts.append(t)
                        n += 1
            except Exception as e:  # noqa: BLE001
                a_err.append("%s: %s" % (type(e).__name__, str(e)[:120]))
        asyncio.run(run())

    at = threading.Thread(target=a_thread, daemon=True)
    at.start()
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
    time.sleep(0.5)

    def stats(ts, label):
        if len(ts) < 2:
            print("--- %-24s n=%d err=%s" % (label, len(ts), a_err))
            return
        g = [(ts[i + 1] - ts[i]) * 1000 for i in range(len(ts) - 1)]
        gs = sorted(g)
        print("--- %-24s n=%3d span=%8.1fs gaps min=%.2f med=%.2f max=%.2f" % (
            label, len(ts), ts[-1] - ts[0], gs[0], gs[len(gs) // 2], gs[-1]))

    stats(raw.ts, "raw direct")
    stats(a_ts, "adapter client direct")
    if a_err:
        print("adapter err:", a_err)


if __name__ == "__main__":
    main()
