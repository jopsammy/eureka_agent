"""Focused test: bridge prelude resume duplicates already-delivered mapped-seq events."""
import json, os, sys, time
TMP = r"C:\Users\jopsa\AppData\Local\Temp\opencode"
REPO = r"D:\eureka_agent"; MODULES = os.path.join(REPO, "modules")
KS = os.path.join(MODULES, "模块i_EurekaProkaryon", "session")
for p in (REPO, MODULES, KS, TMP):
    if p not in sys.path:
        sys.path.insert(0, p)
import leaf_va_verify as base
from leaf_va_verify import Port, RawSse, start_stack, stop_stack, start_bridge, SA
import 模块0_核适配层.u0_http_bridge as bridge  # noqa

def put(port, sid, seq, etype, data, ms=None):
    return port.append(sid, etype, data, seq=seq, appended_at_ms=ms)

out = {}
port = Port()
st = start_stack(port, [SA])
srv, bport, restore = start_bridge(st["port"])
srv._native_pump = None
c1 = c2 = None
try:
    c1 = RawSse(bport, "/api/event")
    out["cold"] = c1.read_event(timeout=0.4)
    r0 = put(port, SA, 0, "message.user", {"sessionID": SA, "text": "u0"})
    e0 = c1.read_event(timeout=1.0)
    r1 = put(port, SA, 1, "session.status", {"sessionID": SA, "status": {"type": "busy"}})
    e1 = c1.read_event(timeout=1.0)
    r2 = put(port, SA, 2, "session.status", {"sessionID": SA, "status": {"type": "idle"}})
    e2 = c1.read_event(timeout=1.0)
    out["c1_ids"] = [e.get("id") for e in (e0, e1, e2)]
    out["c1_types"] = [e.get("type") for e in (e0, e1, e2)]
    out["cursors"] = dict(getattr(srv, "_global_sse_cursors", {}))
    out["remembered"] = getattr(srv, "_global_sse_last_event_id", None)
    anchor = e2.get("id")
    # New global connection (same process) with explicit header == remembered, while c1 alive.
    c2 = RawSse(bport, "/api/event", headers={"Last-Event-ID": anchor}, timeout=8.0)
    out["c2_status"] = c2.status
    got = []
    end = time.monotonic() + 1.2
    while time.monotonic() < end:
        e = c2.read_event(timeout=0.3)
        if e is None:
            if got:
                break
            continue
        got.append(e)
    out["c2_ids"] = [e.get("id") for e in got]
    out["c2_types"] = [e.get("type") for e in got]
    out["duplicate_prior_ids"] = [i for i in out["c2_ids"] if i in out["c1_ids"]]
finally:
    for c in (c1, c2):
        if c:
            c.close()
    restore()
    stop_stack(st)
print(json.dumps(out, ensure_ascii=False, indent=2))
