# -*- coding: utf-8 -*-
import json, os, statistics
RD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = r"D:\eureka_agent"
CASES = {"s2k1_a":"s2k1a","s2k1_b":"s2k1b","s3_a":"s3a","s3_b":"s3b","s2k3_a":"s2k3a","s0_a":"s0a"}
WD = {"s2k1_a":"s2k1","s2k1_b":"s2k1","s2k3_a":"s2k3","s3_a":"s3","s3_b":"s3","s0_a":"s0"}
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
        if t=="tool.result" and str(d.get("name")) in ("write","edit") and not (d.get("ok") is False or d.get("error_code")): wok+=1
        if isb(f): seg.append({"calls":calls,"wok":wok}); calls=0; wok=0
    return seg
def single_max_bytes(case):
    wd=os.path.join(REPO,"sandbox","undo_turn_e2e","rd_trace_w14",WD[case]); tag=CASES[case]
    mx=0
    if os.path.isdir(wd):
        for n in os.listdir(wd):
            if n.startswith("w14_%s_"%tag):
                try: mx=max(mx, os.path.getsize(os.path.join(wd,n)))
                except OSError: pass
    return mx
cases_out=[]; agg={}; cov={}
for c in CASES:
    try: s=json.load(open(os.path.join(RD,c,"arm_step_summary.json"),encoding="utf-8-sig"))
    except Exception as e: cases_out.append({"case":c,"error":str(e)}); continue
    recs=[json.loads(l) for l in open(os.path.join(RD,c,"step_trace.jsonl"),encoding="utf-8-sig") if l.strip()]
    seg=per_window_tools(os.path.join(RD,c,"raw_replay",c+".jsonl"))
    wsys=[x for x in seg if x["wok"]>0]
    toolmed=statistics.median([x["calls"] for x in wsys]) if wsys else 0
    smb=single_max_bytes(c)
    rec={"case":c,"arm":s["arm"],"k":s["k"],"windows":s["producer_turn_counter"],"contiguous":s["window_contiguous"],
         "bounds":s["boundaries"],"expected":s["expected_advances"],"step_wi":s["step_window_set"],
         "trials":s["disaster_trials"],"tools_median_writewin":toolmed,"single_write_max_bytes":smb,
         "empty_window":s["empty_window"],"empty_count":1 if s["empty_window"].get("produced") else 0,
         "verdict":s.get("verdict","PASS")}
    cases_out.append(rec)
    a=agg.setdefault(s["arm"],{"windows":0,"trials":0,"contiguous":True,"empty":0,"tools":[],"smb":0})
    a["windows"]+=s["producer_turn_counter"]; a["trials"]+=s["disaster_trials"]
    a["contiguous"]=a["contiguous"] and s["window_contiguous"]; a["empty"]+=rec["empty_count"]
    a["tools"].append(toolmed); a["smb"]=max(a["smb"],smb)
    cov.setdefault(s["arm"],[]).extend(recs)
coverage={}
for arm,recs in cov.items():
    dis=[r for r in recs if r.get("decision_event")=="tool_event"]; saf=[r for r in recs if r.get("counted")]
    per={}
    for d in (1,2,5,10):
        hit=0
        for x in dis:
            ok=False
            for y in saf:
                if y.get("session_id")!=x.get("session_id"): continue
                wx,wy=x.get("window_index"),y.get("window_index"); sx,sy=x.get("step.seq"),y.get("step.seq")
                if not isinstance(wx,int) or not isinstance(wy,int): continue
                earlier=(wy<wx) or (wy==wx and isinstance(sx,int) and isinstance(sy,int) and sy<sx)
                if earlier and (wx-wy)<=d: ok=True; break
            hit+=1 if ok else 0
        per[d]=round(hit/len(dis),4) if dis else None
    coverage[arm]=per
for a in agg.values():
    a["tools_median"]=statistics.median(a["tools"]) if a["tools"] else 0; a.pop("tools",None)
out={"cases":cases_out,"arms":agg,"coverage_d_per_arm":coverage}
json.dump(out,open(os.path.join(RD,"aggregate.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps(out,ensure_ascii=False,indent=1))
