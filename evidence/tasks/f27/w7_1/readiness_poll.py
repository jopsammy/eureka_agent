"""Bounded readiness poll for dev-45 (deadline enforced, no unbounded loop)."""
import json
import os
import socket
import sys
import time

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f27", "w7_1")
PORTS = {"vite": 5218, "cdp": 9378, "api": 23378}
DEADLINE_S = float(sys.argv[1]) if len(sys.argv) > 1 else 150.0


def st(p):
    s = socket.socket()
    s.settimeout(0.5)
    rc = s.connect_ex(("127.0.0.1", p))
    s.close()
    return rc == 0


def main():
    started = time.monotonic()
    timeline = []
    ok = False
    while time.monotonic() - started < DEADLINE_S:
        cur = {n: st(p) for n, p in PORTS.items()}
        rp = os.path.join(ROOT, "test_reports", "runtime_ports_dev-45.json")
        timeline.append({"t": round(time.monotonic() - started, 1), "ports": cur,
                         "runtime_ports": os.path.exists(rp)})
        if all(cur.values()) and os.path.exists(rp):
            ok = True
            break
        time.sleep(3.0)
    rec = {"ok": ok, "elapsed_s": round(time.monotonic() - started, 1),
           "deadline_s": DEADLINE_S, "timeline": timeline[-12:]}
    with open(os.path.join(OUT, "readiness_poll.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=2)
    print(json.dumps(rec, ensure_ascii=False))


if __name__ == "__main__":
    main()
