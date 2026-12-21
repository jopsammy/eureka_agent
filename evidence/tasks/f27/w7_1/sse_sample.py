"""Bounded SSE-client sampler for shared bridge 8770 (deadline enforced)."""
import json
import os
import subprocess
import sys
import time
import urllib.request

OUT = r"D:\eureka_agent\test_reports\f27\w7_1"
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0
STEP = 2.0


def probe():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8770/healthz", timeout=4.0) as r:
            d = json.loads(r.read().decode("utf-8"))
        d = d.get("data") or d
        c = d.get("bridgeCounters") or {}
        return {"sseClientBusy": c.get("sseClientBusy"), "sseHandoffs": c.get("sseHandoffs"),
                "connectionsBusy": c.get("connectionsBusy"), "workerBusy": c.get("workerBusy"),
                "queueDepth": c.get("queueDepth")}
    except Exception as exc:
        return {"error": repr(exc)}


def established():
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=15).stdout
    except Exception as exc:
        return {"error": repr(exc)}
    peers = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) < 5 or p[0].upper() != "TCP" or p[3].upper() != "ESTABLISHED":
            continue
        if p[2].endswith(":8770"):
            peers.setdefault(int(p[4]), set()).add(p[1])
    return {str(k): sorted(v) for k, v in peers.items()}


def main():
    started = time.monotonic()
    rows = []
    while time.monotonic() - started < DUR:
        rows.append({"t": round(time.monotonic() - started, 1), "bridge": probe()})
        time.sleep(STEP)
    rec = {"duration_s": DUR, "deadline_s": DUR, "rows": rows,
           "established_peers": established()}
    with open(os.path.join(OUT, "sse_sample.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=2)
    print(json.dumps(rec, ensure_ascii=False))


if __name__ == "__main__":
    main()
