"""Focused: post-disconnect hidden-anchor race (old bridge stream reads gap, advances memory)."""
import json, os, sys, time
TMP = r"C:\Users\jopsa\AppData\Local\Temp\opencode"
REPO = r"D:\eureka_agent"; MODULES = os.path.join(REPO, "modules")
KS = os.path.join(MODULES, "模块i_EurekaProkaryon", "session")
for p in (REPO, MODULES, KS, TMP):
    if p not in sys.path:
        sys.path.insert(0, p)
from leaf_va_verify import Port, RawSse, start_stack, stop_stack, start_bridge, SA

def run(gap_delay_after_close, wait_before_gap):
    port = Port(); st = start_stack(port, [SA])
    srv, bport, restore = start_bridge(st["port"]); srv._native_pump = None
    c1 = c2 = c3 = None
    out = {}
    try:
        c1 = RawSse(bport, "/api/event")
        _ = c1.read_event(timeout=0.3)
        r1 = port.append(SA, "message.user", {"sessionID": SA, "text": "anchor"})
        e = c1.read_event(timeout=1.0)
        anchor = (e or {}).get("id")
        out["anchor"] = anchor
        c1.close(); c1 = None
        time.sleep(wait_before_gap)
        port.append(SA, "message.user", {"sessionID": SA, "text": "gap-race"})
        time.sleep(gap_delay_after_close)
        out["remembered_after_gap"] = getattr(srv, "_global_sse_last_event_id", None)
        out["cursors_after_gap"] = dict(getattr(srv, "_global_sse_cursors", {}))
        # no-header reconnect
        c2 = RawSse(bport, "/api/event")
        got = []
        end = time.monotonic() + 1.0
        while time.monotonic() < end:
            x = c2.read_event(timeout=0.3)
            if x is None:
                if got: break
                continue
            got.append(x)
        out["noheader_texts"] = [(x.get("data") or {}).get("text") for x in got]
        out["noheader_got_gap"] = any((x.get("data") or {}).get("text") == "gap-race" for x in got)
        c2.close(); c2 = None
        # explicit header reconnect
        c3 = RawSse(bport, "/api/event", headers={"Last-Event-ID": anchor or ""}, timeout=8.0)
        got3 = []
        end = time.monotonic() + 1.0
        while time.monotonic() < end:
            x = c3.read_event(timeout=0.3)
            if x is None:
                if got3: break
                continue
            got3.append(x)
        out["header_texts"] = [(x.get("data") or {}).get("text") for x in got3]
        out["header_got_gap"] = any((x.get("data") or {}).get("text") == "gap-race" for x in got3)
    finally:
        for x in (c1, c2, c3):
            if x:
                x.close()
        restore(); stop_stack(st)
    return out

res = {}
res["wait0_after_close_0"] = run(0.0, 0.0)
res["wait0_after_close_0_2"] = run(0.2, 0.0)
res["wait1_after_close_0_2"] = run(0.2, 1.0)
print(json.dumps(res, ensure_ascii=False, indent=2))
