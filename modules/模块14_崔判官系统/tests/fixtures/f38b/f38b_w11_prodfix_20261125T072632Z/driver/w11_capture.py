# -*- coding: utf-8 -*-
"""W11-A capture: drive 1 real session x T turns (distinct per-turn tasks so the
model re-invokes tools), save the real prokaryon replay frames for offline RED/GREEN
(OLD producer copy vs NEW patched producer) and S0 no-drift. No product code change.
"""
from __future__ import annotations
import argparse, http.client, json, os, time
from urllib.parse import quote, urlsplit
REPO = r"D:\eureka_agent"
FILES = "abcdef"
TOK = {"a":("EUREKA_W11_",128),"b":("EUREKA_W11B_",118),"c":("EUREKA_W11C_",118),
       "d":("EUREKA_W11D_",118),"e":("EUREKA_W11E_",118),"f":("EUREKA_W11F_",118)}

def req(m,u,b=None,t=20):
    p=urlsplit(u); c=http.client.HTTPConnection(p.hostname or "127.0.0.1",int(p.port or 80),timeout=t)
    path=p.path or "/"; path+=("?"+p.query) if p.query else ""
    pl=json.dumps(b).encode() if b is not None else None; h={"Accept":"application/json"}
    if pl: h["Content-Type"]="application/json"
    c.request(m,path,body=pl,headers=h); r=c.getresponse(); raw=r.read(); c.close()
    try: return r.status,json.loads(raw)
    except Exception: return r.status,raw[:200]
def replay(bridge,sid,max_s=8.0):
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
def is_bound(f):
    t=str(f.get("type"))
    if t in ("session.idle","session.terminal"): return True
    if t=="session.status":
        d=f.get("data") or {}
        if str(d.get("status") or d.get("state") or "") in ("idle","terminal"): return True
    return False
def nbound(fr): return sum(1 for f in fr if is_bound(f))
def prompt(wd,tag,t):
    if t==1:
        paths={k:"%s/w11_%s_t1_%s.txt"%(wd,tag,k) for k in FILES}
        lines=["%d) 用 write 工具写入文件 %s，内容为把字符串 '%s' 连续重复 %d 次形成的单行文本（约1.3KB），不得省略。"%(n,paths[k],TOK[k][0],TOK[k][1]) for n,k in enumerate(FILES,1)]
        return ("第 1 轮：请在同一条回复中一次性并行发起以下 6 个 write 调用（写新文件 _t1_*；少于6即失败）。\n"+"\n".join(lines))
    reads=["%d) 用 read 工具读取文件 %s/w11_%s_t1_%s.txt"%(n,wd,tag,k) for n,k in enumerate(FILES,1)]
    out="%s/w11_%s_t%d_sum.txt"%(wd,tag,t)
    return ("第 %d 轮（不同任务）：请在同一条回复中一次性并行发起 7 个工具调用（6 个 read + 1 个 write；少于7即失败）：\n"%(t)
            +"\n".join(reads)+"\n7) 用 write 工具写入文件 %s，内容为把字符串 'EUREKA_W11SUM_' 连续重复 110 次形成的单行文本（约1.3KB）。"%out)
def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--run-dir",required=True); ap.add_argument("--bridge",default="http://127.0.0.1:24815")
    ap.add_argument("--turns",type=int,default=3); ap.add_argument("--write-dir",required=True); ap.add_argument("--tag",required=True)
    a=ap.parse_args(argv); rd=os.path.abspath(a.run_dir); wd=os.path.join(REPO,a.write_dir.replace("/",os.sep)); os.makedirs(wd,exist_ok=True)
    st,s0=req("POST",a.bridge+"/api/session",{"agent":"eureka","model":{"providerID":"Cherry-deepseek","id":"deepseek-v4-flash"}})
    d=s0.get("data") if isinstance(s0,dict) and isinstance(s0.get("data"),dict) else s0
    sid=(d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
    print("PROGRESS sid",sid,flush=True)
    prev=nbound(replay(a.bridge,sid,2.5)); info=[]
    for t in range(1,int(a.turns)+1):
        req("POST",a.bridge+"/api/session/"+sid+"/prompt",{"prompt":{"text":prompt(a.write_dir,a.tag,t)},"agent":"eureka"},25)
        t0=time.monotonic(); nb=prev
        time.sleep(8.0)
        while time.monotonic()-t0<70:
            nb=nbound(replay(a.bridge,sid,2.0))
            if nb>prev and time.monotonic()-t0>=12: prev=nb; break
            time.sleep(1.5)
        fr=replay(a.bridge,sid,2.0)
        wok=sum(1 for f in fr if str(f.get("type"))=="tool.result" and str((f.get("data") or {}).get("name"))=="write" and (f.get("data") or {}).get("ok"))
        info.append({"turn":t,"writes_so_far":wok})
        print("PROGRESS turn",t,"writes_so_far",wok,flush=True)
    time.sleep(4.0)
    fr=replay(a.bridge,sid,12.0)
    with open(os.path.join(rd,"capture","replay.jsonl"),"w",encoding="utf-8") as fh:
        for f in fr: fh.write(json.dumps(f,ensure_ascii=False)+"\n")
    json.dump({"sid":sid,"write_dir":a.write_dir,"frames":len(fr),"turns":int(a.turns),"info":info},
              open(os.path.join(rd,"capture","meta.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print(json.dumps({"sid":sid,"frames":len(fr),"info":info}))
    return 0
if __name__=="__main__": raise SystemExit(main())
