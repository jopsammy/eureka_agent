"""Round-3 extra independent checks: mapped delta/part prelude no-dup + cross-session."""
import json, os, sys, time
TMP = r"C:\Users\jopsa\AppData\Local\Temp\opencode"
REPO = r"D:\eureka_agent"; MODULES = os.path.join(REPO, "modules")
KS = os.path.join(MODULES, "模块i_EurekaProkaryon", "session")
for p in (REPO, MODULES, KS, TMP):
    if p not in sys.path:
        sys.path.insert(0, p)
from leaf_va_verify import Port, RawSse, start_stack, stop_stack, start_bridge, add_meta, SA, SB, SC

def put(port, sid, seq, etype, data, ms=None):
    return port.append(sid, etype, data, seq=seq, appended_at_ms=ms)

def collect(c, timeout=1.0, maxn=20):
    out=[]; end=time.monotonic()+timeout
    while len(out)<maxn and time.monotonic()<end:
        e=c.read_event(timeout=max(0.05,end-time.monotonic()))
        if e is None: break
        out.append(e)
    return out

port=Port(); st=start_stack(port,[SA]); srv,bport,restore=start_bridge(st["port"]); srv._native_pump=None
c1=c2=c3=None; out={}
try:
    c1=RawSse(bport,"/api/event"); out["cold"]=c1.read_event(timeout=0.4)
    r0=put(port,SA,0,"message.user",{"sessionID":SA,"text":"u0"})
    e0=c1.read_event(timeout=1.0)
    r1=put(port,SA,1,"message.part.updated",{"sessionID":SA,"part":{"id":"p1","type":"text","time":{}}})
    e1=c1.read_event(timeout=1.0)
    r2=put(port,SA,2,"message.part.delta",{"sessionID":SA,"partID":"p1","field":"text","delta":"hel","messageID":"m1"})
    e2=c1.read_event(timeout=1.0)
    r3=put(port,SA,3,"message.part.updated",{"sessionID":SA,"part":{"id":"p1","type":"text","time":{"end":1}}})
    e3=c1.read_event(timeout=1.0)
    out["c1_types"]=[x.get("type") if x else None for x in (e0,e1,e2,e3)]
    out["c1_ids"]=[x.get("id") if x else None for x in (e0,e1,e2,e3)]
    out["c1_delta_seq_top"]=e2.get("seq") if e2 else None
    out["c1_cursors"]=dict(getattr(srv,"_global_sse_cursors",{}))
    out["c1_remembered"]=getattr(srv,"_global_sse_last_event_id",None)
    # another session event delivered before disconnect (cross-session prelude)
    add_meta(st, SB)
    port.append(SB,"message.user",{"sessionID":SB,"text":"B-prev"})
    eB=c1.read_event(timeout=1.0)
    out["c1_B"]= (eB.get("data") or {}).get("text") if eB else None
    out["cursors_after_B"]=dict(getattr(srv,"_global_sse_cursors",{}))
    c1.close(); c1=None
    # gap: mapped delta for A, new aggregate SC session.created, plus B gap
    add_meta(st, SC)
    put(port,SA,4,"message.part.delta",{"sessionID":SA,"partID":"p1","field":"text","delta":"gap-delta","messageID":"m1"})
    port.append(SC,"session.created",{"sessionID":SC,"info":{"id":SC}},seq=0)
    port.append(SB,"message.user",{"sessionID":SB,"text":"B-gap"})
    anchor=(e3 or {}).get("id") or (eB or {}).get("id")
    out["anchor"]=anchor
    c2=RawSse(bport,"/api/event",headers={"Last-Event-ID":anchor or ""},timeout=8.0)
    out["c2_status"]=c2.status
    got=collect(c2,timeout=1.2,maxn=10)
    out["c2_types"]=[x.get("type") for x in got]
    out["c2_ids"]=[x.get("id") for x in got]
    out["c2_texts"]=[(x.get("data") or {}).get("text") for x in got]
    out["c2_deltas"]=[(x.get("data") or {}).get("delta") for x in got if x.get("type")=="session.next.text.delta"]
    out["c2_sids"]=[(x.get("data") or {}).get("sessionID") for x in got]
    out["c2_dup_prior"]=[x.get("id") for x in got if x.get("id") in out["c1_ids"]]
    out["c2_history"]=any(str((x.get("data") or {}).get("text") or "").startswith("hist-") for x in got)
    # live
    t0=time.monotonic(); port.append(SA,"message.user",{"sessionID":SA,"text":"live"})
    ev=c2.read_event(timeout=1.2); out["c2_live"]= ((ev or {}).get("data") or {}).get("text")
    out["c2_live_s"]=round(time.monotonic()-t0,3)
    c2.close(); c2=None
    # no-header hidden reconnect after another mapped gap (no prior processing race check not needed)
    put(port,SA,6,"message.part.delta",{"sessionID":SA,"partID":"p1","field":"text","delta":"gap2","messageID":"m1"})
    c3=RawSse(bport,"/api/event",timeout=8.0)
    got3=collect(c3,timeout=1.0,maxn=8)
    out["c3_types"]=[x.get("type") for x in got3]
    out["c3_deltas"]=[(x.get("data") or {}).get("delta") for x in got3 if x.get("type")=="session.next.text.delta"]
    out["c3_dup_prior"]=[x.get("id") for x in got3 if x.get("id") in out["c2_ids"]+out["c1_ids"]]
    out["c3_history"]=any(str((x.get("data") or {}).get("text") or "").startswith("hist-") for x in got3)
finally:
    for c in (c1,c2,c3):
        if c: c.close()
    restore(); stop_stack(st)
print(json.dumps(out,ensure_ascii=False,indent=2))
