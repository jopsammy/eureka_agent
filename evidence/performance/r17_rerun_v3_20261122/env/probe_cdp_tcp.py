# -*- coding: utf-8 -*-
"""Discriminator probe: is CDP 9403 TCP-accepting but HTTP-unresponsive?

READ-ONLY. Separates three hypotheses for the /json timeouts:
  H1 port not listening / refused
  H2 TCP accept OK but no HTTP response (renderer/main-thread blocked, or CDP
     handler wedged)
  H3 HTTP responds slowly (> our 5s timeout) - would show partial bytes
"""
from __future__ import annotations

import json
import pathlib
import socket
import time

ENV = pathlib.Path(r"D:\eureka_agent\test_reports\r17_rerun_v3_20261122\env")
PORT = 9403
OUT = ENV / "10b_cdp_tcp_discriminator.json"


def one_round(i):
    r = {"round": i}
    t0 = time.monotonic()
    try:
        s = socket.create_connection(("127.0.0.1", PORT), timeout=2.0)
        r["tcp_connect"] = True
        r["connect_ms"] = round((time.monotonic() - t0) * 1000, 1)
    except Exception as exc:  # noqa: BLE001
        r["tcp_connect"] = False
        r["connect_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:100])
        r["connect_ms"] = round((time.monotonic() - t0) * 1000, 1)
        return r
    try:
        s.settimeout(3.0)
        req = ("GET /json/version HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n"
               "Accept: application/json\r\nConnection: close\r\n\r\n" % PORT)
        t1 = time.monotonic()
        s.sendall(req.encode("ascii"))
        r["request_sent"] = True
        chunks = []
        try:
            while True:
                b = s.recv(4096)
                if not b:
                    break
                chunks.append(b)
                if sum(len(c) for c in chunks) > 8192:
                    break
        except socket.timeout:
            r["read_timeout"] = True
        r["read_ms"] = round((time.monotonic() - t1) * 1000, 1)
        data = b"".join(chunks)
        r["bytes"] = len(data)
        r["status_line"] = data.split(b"\r\n", 1)[0].decode("latin-1", "replace") if data else None
        r["body_preview"] = data.split(b"\r\n\r\n", 1)[1][:160].decode("latin-1", "replace") \
            if b"\r\n\r\n" in data else None
    finally:
        try:
            s.close()
        except Exception:  # noqa: BLE001
            pass
    return r


def main():
    rounds = [one_round(i) for i in range(1, 4)]
    any_tcp = any(x.get("tcp_connect") for x in rounds)
    any_http = any((x.get("status_line") or "").startswith("HTTP/") for x in rounds)
    if not any_tcp:
        verdict = "H1_no_tcp_accept"
    elif any_http:
        verdict = "H3_http_responded"
    else:
        verdict = "H2_tcp_ok_http_unresponsive"
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "port": PORT,
        "rounds": rounds,
        "summary": {"any_tcp_connect": any_tcp, "any_http_status": any_http,
                    "candidate_pattern": verdict},
        "note": "candidate_pattern is a probe label only - the product verdict for this "
                "leaf is the restart/lifecycle four-value, not a root-cause claim",
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(OUT), **payload["summary"],
                      "rounds": [{"r": x["round"], "tcp": x.get("tcp_connect"),
                                  "read_ms": x.get("read_ms"), "bytes": x.get("bytes"),
                                  "status_line": x.get("status_line"),
                                  "read_timeout": x.get("read_timeout")} for x in rounds]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
