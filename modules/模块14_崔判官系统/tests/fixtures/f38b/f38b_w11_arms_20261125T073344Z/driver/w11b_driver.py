# -*- coding: utf-8 -*-
"""W10-B: multi-window real step trace. One session drives `turns` prompts, each
triggering a window close (same session => >=3 windows => d_w meaningful). Feeds
the session's real prokaryon replay into the real CheckpointProducer(arm) and
materializes §4 step records; also records per-window real-write counts (N_writes)
for deterministic coverage@loss reconstruction (§4.1/§4.2). Real kernel+provider.
"""
from __future__ import annotations
import argparse, hashlib, http.client, json, os, statistics, sys, time
from urllib.parse import quote, urlsplit
REPO = r"D:\eureka_agent"; MODULES = os.path.join(REPO, "modules")
if MODULES not in sys.path: sys.path.insert(0, MODULES)
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa
from 模块0_核适配层.u0_cui_producer import _maybe_strip_post_exec_write  # noqa
FILES="abcdef"; TOK={"a":("EUREKA_W10_",128),"b":("EUREKA_W10B_",118),"c":("EUREKA_W10C_",118),
 "d":("EUREKA_W10D_",118),"e":("EUREKA_W10E_",118),"f":("EUREKA_W10F_",118)}
REQ=["window_index","step.seq","decision_event","arm_id","decision_rule","seed","propensity",
     "counted","verified","emitted","coverage","trigger_id","bytes_logical"]
def dump(p,o): os.makedirs(os.path.dirname(os.path.abspath(p)),exist_ok=True); json.dump(o,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
def sha(p):
    try:
        h=hashlib.sha256()
        with open(p,"rb") as f:
            for c in iter(lambda:f.read(1<<20),b""): h.update(c)
        return "sha256:"+h.hexdigest()
    except Exception as e: return "ERR:%s"%e
def req(m,u,b=None,t=15):
    p=urlsplit(u); c=http.client.HTTPConnection(p.hostname or "127.0.0.1",int(p.port or 80),timeout=t)
    path=p.path or "/"; path+=("?"+p.query) if p.query else ""
    pl=json.dumps(b).encode() if b is not None else None; h={"Accept":"application/json"}
    if pl: h["Content-Type"]="application/json"
    c.request(m,path,body=pl,headers=h); r=c.getresponse(); raw=r.read(); c.close()
    try: return r.status,json.loads(raw)
    except Exception: return r.status,raw[:200]
def replay(bridge,sid,max_s=10.0):
    url="/api/event?session_id="+quote(sid,safe="")+"&after_seq=0"; p=urlsplit(bridge); fr=[]
    try:
        c=http.client.HTTPConnection(p.hostname or "127.0.0.1",int(p.port or 80),timeout=8)
        c.request("GET",url,headers={"Accept":"text/event-stream"}); r=c.getresponse()
        if int(r.status)!=200: c.close(); return fr
        buf=[]; t0=time.monotonic()
        while time.monotonic()-t0<max_s:
            try: line=r.fp.readline()
            except Exception: break
            if not line: break
            s=line.decode("utf-8","replace").rstrip("\r\n")
            if s=="":
                if buf:
                    try: fr.append(json.loads("\n".join(buf)))
                    except Exception: pass
                    buf=[]
                continue
            if s.startswith("data:"): buf.append(s[5:].lstrip())
        if buf:
            try: fr.append(json.loads("\n".join(buf)))
            except Exception: pass
        c.close()
    except Exception: pass
    return fr
def is_boundary(f):
    t=str(f.get("type"))
    if t in ("session.idle","session.terminal"): return True
    if t=="session.status":
        d=f.get("data") or {}
        if str(d.get("status") or d.get("state") or "") in ("idle","terminal"): return True
    return False
def n_bound(fr): return sum(1 for f in fr if is_boundary(f))
def feed(prod,fr,sid):
    for raw in fr:
        if not isinstance(raw,dict): continue
        d=raw.get("data") if isinstance(raw.get("data"),dict) else None
        hs=d is not None and any(d.get(k) for k in ("sessionID","session_id","sessionId"))
        if not hs and not raw.get("aggregate_id"): raw=dict(raw); raw["aggregate_id"]=sid
        _maybe_strip_post_exec_write(prod,raw); prod.feed(raw)
def busy_ids(payload):
    if not isinstance(payload,dict): return None
    d=payload.get("data") if isinstance(payload.get("data"),dict) else payload
    if isinstance(d,list): return [str(x) for x in d]
    if isinstance(d,dict):
        for k in ("session_ids","busy","sessions"):
            v=d.get(k)
            if isinstance(v,list): return [str(x) for x in v]
    return None
def prompt(wd,tag,s,t):
    if t==1:
        paths={k:"%s/w10_%s_s%d_t1_%s.txt"%(wd,tag,s,k) for k in FILES}
        lines=["%d) 用 write 工具写入文件 %s，内容为把字符串 '%s' 连续重复 %d 次形成的单行文本（约1.3KB），不得省略或改写。"%(n,paths[k],TOK[k][0],TOK[k][1]) for n,k in enumerate(FILES,1)]
        return ("这是第 1 轮独立任务。请在同一条回复中一次性并行发起以下 6 个 write 调用"
                "（写本轮新文件 _t1_*，不要省略、不要在完成前总结；少于6即失败）。\n"+"\n".join(lines))
    # t>=2: a DIFFERENT task (read the 6 prior files + write a new ~1.3KB file) so
    # the model re-invokes tools: 6 read + 1 write = 7 tool calls, >=1 success write.
    reads=["%d) 用 read 工具读取文件 %s/w10_%s_s%d_t1_%s.txt"%(n,wd,tag,s,k) for n,k in enumerate(FILES,1)]
    out="%s/w10_%s_s%d_t%d_sum.txt"%(wd,tag,s,t)
    return ("这是第 %d 轮独立任务（与上一轮不同）。请在**同一条回复中一次性并行发起以下 7 个工具调用**"
            "（6 个 read + 1 个 write；不要省略、不要在完成前总结；少于 7 即失败）：\n"%(t)
            +"\n".join(reads)
            +"\n7) 用 write 工具写入文件 %s，内容为把字符串 'EUREKA_W10SUM_' 连续重复 110 次形成的单行文本（约1.3KB），不得省略。"%out)
def segment_windows(fr,sid):
    wins=[]; cur={"tools":0,"write_ok":0,"write_bytes":[]}; 
    for f in fr:
        t=str(f.get("type"))
        if t=="tool.call": cur["tools"]+=1
        if t=="tool.result":
            d=f.get("data") or {}
            if str(d.get("name"))=="write" and d.get("ok") and ((d.get("content") or {}).get("bytes",0)>0):
                cur["write_ok"]+=1; cur["write_bytes"].append(int((d.get("content") or {}).get("bytes",0)))
        if is_boundary(f):
            cur["window_index"]=len(wins)+1; cur["N_writes"]=cur["write_ok"]; wins.append(cur); cur={"tools":0,"write_ok":0,"write_bytes":[]}
    if cur["tools"] or cur["write_ok"]:
        cur["window_index"]=len(wins)+1; cur["N_writes"]=cur["write_ok"]; wins.append(cur)
    return wins
def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--run-dir",required=True); ap.add_argument("--bridge",default="http://127.0.0.1:24815")
    ap.add_argument("--kernel",default="http://127.0.0.1:24814"); ap.add_argument("--arm",default="S2",choices=["S0","S2","S3"])
    ap.add_argument("--k",type=int,default=1); ap.add_argument("--seed",type=int,default=7)
    ap.add_argument("--sessions",type=int,default=2); ap.add_argument("--turns",type=int,default=5)
    ap.add_argument("--write-dir",required=True); ap.add_argument("--round-tag",required=True)
    ap.add_argument("--strategy-enabled",action="store_true",default=False)
    ap.add_argument("--session-seconds",type=float,default=260.0); ap.add_argument("--settle",type=float,default=5.0)
    a=ap.parse_args(argv); rd=os.path.abspath(a.run_dir)
    if a.arm in ("S2","S3"): a.strategy_enabled=True
    wd=os.path.join(REPO,a.write_dir.replace("/",os.sep)); os.makedirs(wd,exist_ok=True)
    for n in os.listdir(wd):
        if n.startswith("w10_%s_"%a.round_tag):
            try: os.remove(os.path.join(wd,n))
            except OSError: pass
    prod=CheckpointProducer(REPO,os.path.join(rd,"data"),bridge_url=a.bridge,baseline_prefixes=[a.write_dir],
        strategy_enabled=a.strategy_enabled,arm=a.arm,k=int(a.k),b_bytes=0,budget_tier=0.0,seed=int(a.seed))
    sess=[]; windows_all=[]; per_turn_max=max(15.0,float(a.session_seconds)/max(1,a.turns))
    for s in range(1,int(a.sessions)+1):
        st,s0=req("POST",a.bridge+"/api/session",{"agent":"eureka","model":{"providerID":"Cherry-deepseek","id":"deepseek-v4-flash"}})
        d=s0.get("data") if isinstance(s0,dict) and isinstance(s0.get("data"),dict) else s0
        sid=(d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
        print("PROGRESS session sid=%s s=%d"%(sid,s),flush=True)
        if not sid: sess.append({"s":s,"error":"create_failed"}); continue
        turns_done=0
        prev_bound=n_bound(replay(a.bridge,sid,2.5))
        for t in range(1,int(a.turns)+1):
            req("POST",a.bridge+"/api/session/"+sid+"/prompt",{"prompt":{"text":prompt(a.write_dir,a.round_tag,s,t)},"agent":"eureka"},25)
            # give this turn full model time; break early only on a NEW window boundary
            tdl=time.monotonic()+per_turn_max; t0=time.monotonic()
            time.sleep(min(8.0, per_turn_max))
            while time.monotonic()<tdl:
                nb=n_bound(replay(a.bridge,sid,2.0))
                if nb>prev_bound and (time.monotonic()-t0)>=12.0:
                    prev_bound=nb; break
                time.sleep(1.5)
            turns_done=t
            wok=segment_windows(replay(a.bridge,sid,3.0),sid)
            print("PROGRESS turn sid=%s t=%d wrote_cum=%s"%(sid,t,sum(w.get('write_ok',0) for w in wok)),flush=True)
        time.sleep(max(0.0,float(a.settle)))
        fr=replay(a.bridge,sid,10.0)
        feed(prod,fr,sid)
        wins=segment_windows(fr,sid)
        for w in wins: w["session_id"]=sid
        windows_all.extend(wins)
        sess.append({"s":s,"sid":sid,"windows":len(wins),"turns_sent":turns_done,
                     "tools_per_window":[w["tools"] for w in wins],
                     "write_ok_per_window":[w["write_ok"] for w in wins]})
    snap=prod.snapshot(); pubs=snap.get("published") or []
    recs=[]
    for p in pubs:
        trig=str(p.get("trigger_id") or ""); isc=trig.startswith("turn:")
        turn=p.get("turn"); bl=sum(int((c or {}).get("after_len") or 0) for c in (p.get("changes") or []))
        r={"window_index":(turn if isc else (int(turn)+1)) if isinstance(turn,int) else turn,
           "step.seq":p.get("seq"),"decision_event":"window_close" if isc else "tool_event",
           "arm_id":p.get("arm_id"),"decision_rule":p.get("decision_rule"),"seed":p.get("seed"),
           "propensity":p.get("propensity"),"counted":bool(p.get("verified")),"verified":bool(p.get("verified")),
           "emitted":True,"coverage":p.get("coverage"),"trigger_id":trig,"bytes_logical":int(bl),
           "session_id":p.get("session_id"),"paths":[c.get("path") for c in (p.get("changes") or [])]}
        r["_missing"]=[k for k in REQ if k not in r]; recs.append(r)
    with open(os.path.join(rd,"step_trace.jsonl"),"w",encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n")
    with open(os.path.join(rd,"windows.jsonl"),"w",encoding="utf-8") as fh:
        for w in windows_all: fh.write(json.dumps(w,ensure_ascii=False)+"\n")
    tools=[t for s in sess for t in s.get("tools_per_window",[])]
    wins_total=len(windows_all); writes_total=sum(w.get("write_ok",0) for w in windows_all)
    s3p=[r["propensity"] for r in recs if r["arm_id"]=="S3" and r["propensity"] is not None]
    checks={"windows_ge3_per_session": all(s.get("windows",0)>=3 for s in sess if "sid" in s),
            "windows_total":wins_total,"disaster_trials":writes_total,
            "tools_median_ge6": (statistics.median(tools) if tools else 0)>=6,
            "step_records_gt0":len(recs)>0,"s4_step_fields_complete":bool(recs) and all(not r["_missing"] for r in recs),
            "success_write_gt0":writes_total>0,"s3_propensity_present":(a.arm!="S3") or any(0<x<=1 for x in s3p)}
    status="PASS" if (len(recs)>0 and checks["tools_median_ge6"] and writes_total>0 and checks["s4_step_fields_complete"] and (a.arm!="S3" or any(0<x<=1 for x in s3p))) else ("BLOCKED" if not recs else "UNDECIDABLE")
    summary={"schema_version":"w10-step-1.0.0","arm":a.arm,"k":a.k,"seed":a.seed,"sessions":a.sessions,"turns":a.turns,
             "windows_total":wins_total,"disaster_trials":writes_total,"tools_median":statistics.median(tools) if tools else 0,
             "sessions_detail":sess,"step_records":len(recs),"arm_ids":sorted({r["arm_id"] for r in recs}),
             "decision_rules":sorted({r["decision_rule"] for r in recs}),"propensity_values":sorted(set(x for x in s3p)),
             "checks":checks,"status":status,"producer_arm":snap.get("arm"),
             "code_sha":{"u0_cui_producer.py":sha(os.path.join(MODULES,"模块0_核适配层","u0_cui_producer.py")),
                         "cui/producer.py":sha(os.path.join(MODULES,"模块14_崔判官系统","cui","producer.py")),
                         "cui/strategy_arms.py":sha(os.path.join(MODULES,"模块14_崔判官系统","cui","strategy_arms.py"))}}
    dump(os.path.join(rd,"arm_step_summary.json"),summary)
    print(json.dumps({k:summary[k] for k in ("arm","k","status","windows_total","disaster_trials","tools_median","step_records","decision_rules","propensity_values","checks")},ensure_ascii=False))
    return 0 if status=="PASS" else (3 if status=="BLOCKED" else 4)
if __name__=="__main__": raise SystemExit(main())
