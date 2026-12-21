"""Probe immediate-close race after live delivery (round3)."""
import json, os, sys, time
TMP = r"C:\Users\jopsa\AppData\Local\Temp\opencode"
REPO = r"D:\eureka_agent"; MODULES = os.path.join(REPO, "modules")
KS = os.path.join(MODULES, "模块i_EurekaProkaryon", "session")
for p in (REPO, MODULES, KS, TMP):
    if p not in sys.path:
        sys.path.insert(0, p)
from leaf_va_verify import Port, RawSse, start_stack, stop_stack, start_bridge, SA

def run(wait_after_gap, close_then_gap_delay, use_mapped):
    port = Port(); st = start_stack(port, [SA]); srv,bport,restore=start_bridge(st["port"]); srv._native_pump=None
    c1=c2=None; out={}
    try:
        c1=RawSse(bport,"/api/event"); c1.read_event(timeout=0.3)
        port.append(SA,"message.user",{"sessionID":SA,"text":"anchor"})
        e0=c1.read_event(timeout=1.0)
        out["anchor"]=(e0 or {}).get("id")
        # register text part, get started frame
        port.append(SA,"message.part.updated",{"sessionID":SA,"part":{"id":"p1","type":"text","time":{}}})
        e1=c1.read_event(timeout=1.0)
        port.append(SA,"message.part.delta",{"sessionID":SA,"partID":"p1","field":"text","delta":"a","messageID":"m1"})
        e2=c1.read_event(timeout=1.0)
        out["last_delivered"]=(e2 or {}).get("id")
        out["cursors_before"]=dict(getattr(srv,"_global_sse_cursors",{}))
        out["remembered_before"]=getattr(srv,"_global_sse_last_event_id",None)
        c1.close(); c1=None
        if close_then_gap_delay: time.sleep(close_then_gap_delay)
        if use_mapped:
            port.append(SA,"message.part.delta",{"sessionID":SA,"partID":"p1","field":"text","delta":"GAP","messageID":"m1"})
        else:
            port.append(SA,"message.user",{"sessionID":SA,"text":"GAP"})
        if wait_after_gap: time.sleep(wait_after_gap)
        out["remembered_after_gap"]=getattr(srv,"_global_sse_last_event_id",None)
        out["cursors_after_gap"]=dict(getattr(srv,"_global_sse_cursors",{}))
        c2=RawSse(bport,"/api/event",timeout=8.0)
        got=[]; end=time.monotonic()+1.2
        while time.monotonic()<end:
            x=c2.read_event(timeout=0.3)
            if x is None: continue
            got.append(x)
        out["c2_types"]=[x.get("type") for x in got]
        out["c2_texts"]=[(x.get("data") or {}).get("text") for x in got]
        out["c2_deltas"]=[(x.get("data") or {}).get("delta") for x in got if x.get("type")=="session.next.text.delta"]
        out["got_gap"]=("GAP" in out["c2_texts"]) or ("GAP" in out["c2_deltas"])
    finally:
        for c in (c1,c2):
            if c: c.close()
        restore(); stop_stack(st)
    return out

res={}
for mapped in (False, True):
    for wait in (0.0, 0.05, 0.2):
        key=f"mapped={mapped}_wait={wait}"
        res[key]=run(wait, 0.0, mapped)
print(json.dumps(res,ensure_ascii=False,indent=2))
