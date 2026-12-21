# -*- coding: utf-8 -*-
"""diag3: SSE 首帧探针（核直连 + 桥两跳）"""
import json, socket, sys, time
sys.stdout.reconfigure(encoding="utf-8")


def probe_sse(host, port, path, label, wait_s=6.0):
    try:
        s = socket.create_connection((host, port), timeout=5)
        s.sendall(f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nAccept: text/event-stream\r\nConnection: close\r\n\r\n".encode())
        s.settimeout(wait_s)
        buf = b""
        t0 = time.time()
        while time.time() - t0 < wait_s:
            try:
                chunk = s.recv(65536)
                if not chunk:
                    break
                buf += chunk
                if b"\r\n\r\n" in buf:
                    # headers received; check for first event data
                    if b"data:" in buf or b":" in buf.split(b"\r\n\r\n", 1)[1][:2000]:
                        break
            except socket.timeout:
                break
        head = buf[:300].decode("utf-8", errors="replace")
        body_head = buf.split(b"\r\n\r\n", 1)[1][:300].decode("utf-8", errors="replace") if b"\r\n\r\n" in buf else ""
        print(f"[{label}] bytes={len(buf)}")
        print(f"  head: {head[:180]!r}")
        print(f"  body: {body_head[:180]!r}")
        s.close()
    except Exception as e:
        print(f"[{label}] ERR {type(e).__name__}: {e}")


probe_sse("127.0.0.1", 4096, "/api/event", "kernel direct SSE")
probe_sse("127.0.0.1", 8770, "/api/event", "bridge SSE")
