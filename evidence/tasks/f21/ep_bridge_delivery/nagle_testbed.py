# -*- coding: utf-8 -*-
"""EP-F20F21-BRIDGE-DELIVERY 本机最小复现：小帧背靠背写 + TCP_NODELAY 开/关对照。

目的：检验「桥 SSE 转发 ~50ms/帧匀速节流」的机制假设（Nagle + delayed-ACK 型小包节流）。
设计：sender 以与桥 _drain 相同的模式（每帧一次 sendall、80B 小帧、背靠背）；
      receiver 逐行读取并记录每帧到达时刻；两臂仅差 TCP_NODELAY。
判据：若 arm(NO NODELAY) 呈 ~40-60ms/帧节奏且 arm(NODELAY) 呈突发（<5ms/帧），
      则机制假设在本机栈成立（红先证：两臂可分辨，非恒真）。
零外部影响：全部 127.0.0.1 本地临时端口，无共享面。
"""
import socket
import threading
import time
import sys

sys.stdout.reconfigure(encoding="utf-8")

N = 120
FRAME = b'data: {"type":"session.next.reasoning.delta","data":{"delta":"abcdefghij"}}\n\n'
PORT_A = 39471  # no nodelay
PORT_B = 39472  # nodelay


def sender(port, nodelay, ready):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", port))
    s.listen(1)
    ready.set()
    conn, _ = s.accept()
    if nodelay:
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    t0 = time.perf_counter()
    for _ in range(N):
        conn.sendall(FRAME)
    t_sent = time.perf_counter() - t0
    time.sleep(0.3)
    try:
        conn.close()
    except OSError:
        pass
    s.close()
    return t_sent


def receiver(port, ready):
    ready.wait()
    c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    c.connect(("127.0.0.1", port))
    c.settimeout(6.0)
    f = c.makefile("rb")
    times = []
    try:
        for _ in range(N):
            line = f.readline()
            if not line:
                break
            if line.startswith(b"data:"):
                times.append(time.perf_counter())
    except socket.timeout:
        pass
    c.close()
    return times


def arm(port, nodelay, label):
    ready = threading.Event()
    sent_holder = {}
    th = threading.Thread(target=lambda: sent_holder.update(send=sender(port, nodelay, ready)), daemon=True)
    th.start()
    times = receiver(port, ready)
    th.join(timeout=3)
    print(f"--- arm {label}: frames received {len(times)}/{N} ---")
    if len(times) >= 2:
        rel = [round((t - times[0]) * 1000, 1) for t in times]
        gaps = [round((times[i + 1] - times[i]) * 1000, 2) for i in range(len(times) - 1)]
        gaps_sorted = sorted(gaps)
        med = gaps_sorted[len(gaps_sorted) // 2]
        print(f"  total span: {rel[-1]:.1f} ms")
        print(f"  gap ms: min={gaps_sorted[0]} med={med} max={gaps_sorted[-1]}")
        print(f"  first 20 gaps: {gaps[:20]}")
        print(f"  last 5 arrival rel: {rel[-5:]}")
    return times


def main():
    print("== arm A: NO TCP_NODELAY (bridge default) ==")
    ta = arm(PORT_A, False, "A-no-nodelay")
    print()
    print("== arm B: TCP_NODELAY=1 ==")
    tb = arm(PORT_B, True, "B-nodelay")
    print()
    if len(ta) >= 2 and len(tb) >= 2:
        span_a = (ta[-1] - ta[0]) * 1000
        span_b = (tb[-1] - tb[0]) * 1000
        print(f"== summary: span A={span_a:.1f}ms  span B={span_b:.1f}ms  ratio={span_a/max(span_b,0.001):.1f}x ==")


if __name__ == "__main__":
    main()
