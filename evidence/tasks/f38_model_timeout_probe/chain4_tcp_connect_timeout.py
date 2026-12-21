"""链4 辅助：本机 Windows TCP 连接超时实测（到黑洞地址，非路由可达）。

目的：判断「21.06s」是否与 Windows 缺省 SYN 重传退避（3s+6s+12s≈21s）一致。
只做一次 socket connect，代码级 deadline 60s，超时即 hard exit。
"""
from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time

DEADLINE_S = 60.0
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chain4_tcp_connect_output.json")
TARGETS = [("192.0.2.1", 443), ("198.51.100.1", 443)]


def _watchdog():
    print("[deadline] %.0fs exceeded -> hard exit(3)" % DEADLINE_S, flush=True)
    os._exit(3)


def main() -> int:
    timer = threading.Timer(DEADLINE_S, _watchdog)
    timer.daemon = True
    timer.start()
    rows = []
    try:
        for host, port in TARGETS:
            started = time.monotonic()
            row = {"target": "%s:%d" % (host, port)}
            try:
                sock = socket.create_connection((host, port), timeout=40.0)
                row["outcome"] = "CONNECTED (unexpected for TEST-NET)"
                sock.close()
            except BaseException as exc:  # noqa: BLE001
                row["outcome"] = type(exc).__name__
                row["errno"] = getattr(exc, "errno", None)
                row["winerror"] = getattr(exc, "winerror", None)
                row["str"] = str(exc)
            row["elapsed_ms"] = int((time.monotonic() - started) * 1000)
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    finally:
        timer.cancel()
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
