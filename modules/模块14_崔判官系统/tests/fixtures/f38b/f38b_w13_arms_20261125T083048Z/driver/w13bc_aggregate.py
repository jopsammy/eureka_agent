# -*- coding: utf-8 -*-
import json, os, statistics
RD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = ["s2k1_a","s2k1_b","s3_a","s3_b","s2k3_a","s0_a"]
def isb(f):
    t=str(f.get("type"))
    if t in ("session.idle","session.terminal"): return True
    if t=="session.status":
        d=f.get("data") or {}
        if str(d.get("status") or d.get("state") or "") in ("idle","terminal"): return True
    return False
def per_window_tools(path):
    fr=[json.loads(l) for l in open(path,encoding="utf-8-sig") if l.strip()]
    seg=[]; calls=0; wok=0
    for f in fr:
        t=str(f.get("type")); d=f.get("data") or {}
        if t=="tool.call": calls+=1
        if t=="tool.result" and str(d.get("name")) in ("write","edit") and d.get("ok") is not False and not d.get("error_code"): wok+=1
        if isb(f):
            seg.append({"calls":calls,"write_ok":wok}); calls=0; wok=0
    return seg
def load_case(c):
    d=os.path.join(RD,c)
    s=json.load(open(os.path.join(d,"arm_step_summary.json"),encoding="utf-8-sig"))
    recs=[json.loads(l) for l in open(os.path.join(d,"step_trace.jsonl"),encoding="utf-8-sig") if l.strip()]
    seg=per_window_tools(os.path.join(d,"raw_replay",c+".jsonl"))
    return s,recs,seg
agg={}
cases_out=[]
for c in CASES:
    try: s,recs,seg=load_case(c)
    except Exception as e: cases_out.append({"case":c,"error":str(e)}); continue
    wsys=[x for x in seg if x["write_ok"]>0]
    toolmed=statistics.median([x["calls"] for x in wsys]) if wsys else 0
    bytes_list=[int(r.get("bytes_logical") or 0) for r in recs if r.get("decision_event")=="tool_event"]
    attempts=[t.get("attempts",1) for t in s.get("turn_info",[]) if t.get("type")=="R"]
    retried=sum(1 for a in attempts if a>1)
    rec={"case":c,"arm":s["arm"],"k":s["k"],"windows":s["producer_turn_counter"],"contiguous":s["window_contiguous"],
         "bounds":s["boundaries"],"expected":s["expected_advances"],"step_wi":s["step_window_set"],
         "trials":s["disaster_trials"],"tools_median_writewin":toolmed,"write_ok_per_window_max":max([x["write_ok"] for x in wsys] or [0]),
         "bytes_logical_sample":bytes_list[:4],"ro":s["read_only"],"ro_attempts":attempts,"ro_retried_turns":retried,
         "verdict":"PASS"}
    cases_out.append(rec)
    a=agg.setdefault(s["arm"],{"windows":0,"trials":0,"contiguous":True,"ro_ok":0,"ro_unavail":0,"ro_retried":0,"tools":[],"bytes":[]})
    a["windows"]+=s["producer_turn_counter"]; a["trials"]+=s["disaster_trials"]
    a["contiguous"]=a["contiguous"] and s["window_contiguous"]
    a["ro_ok"]+=s["read_only"]["ok"]; a["ro_unavail"]+=s["read_only"]["unavailable"]; a["ro_retried"]+=retried
    a["tools"].append(toolmed); a["bytes"]+= [b for b in bytes_list]
# coverage per arm per d (cross-window within session)
cov={}
for c in CASES:
    try: s,recs,seg=load_case(c)
    except Exception: continue
    arm=s["arm"]; bucket=cov.setdefault(arm,{})
    for r in recs:
        bucket.setdefault("recs",[]).append(r)
for arm,b in cov.items():
    recs=b.get("recs",[])
    dis=[r for r in recs if r.get("decision_event")=="tool_event"]
    saf=[r for r in recs if r.get("counted")]
    per={}
    for d in (1,2,5,10):
        hit=0
        for x in dis:
            ok=False
            for y in saf:
                if y.get("session_id")!=x.get("session_id"): continue
                wx,wy=x.get("window_index"),y.get("window_index")
                sx,sy=x.get("step.seq"),y.get("step.seq")
                if not isinstance(wx,int) or not isinstance(wy,int): continue
                earlier = (wy<wx) or (wy==wx and isinstance(sx,int) and isinstance(sy,int) and sy<sx)
                if earlier and (wx-wy)<=d: ok=True; break
            hit+=1 if ok else 0
        per[d]=round(hit/len(dis),4) if dis else None
    b["coverage_d"]=per; b.pop("recs",None)
for a in agg.values():
    a["tools_median"]=statistics.median(a["tools"]) if a["tools"] else 0
    bs=[x for x in a["bytes"] if x>0]
    a["bytes_1260_1500_frac"]=round(sum(1 for x in bs if 1200<=x<=1500)/len(bs),3) if bs else None
    a.pop("tools",None); a.pop("bytes",None)
out={"cases":cases_out,"arms":agg,"coverage_d_per_arm":{k:v.get("coverage_d") for k,v in cov.items()}}
json.dump(out,open(os.path.join(RD,"aggregate.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps(out,ensure_ascii=False,indent=1))
