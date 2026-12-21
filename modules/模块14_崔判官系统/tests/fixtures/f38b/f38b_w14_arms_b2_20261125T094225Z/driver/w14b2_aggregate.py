# -*- coding: utf-8 -*-
import json, os, statistics
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = r"D:\eureka_agent"
W14 = os.path.join(REPO,"test_reports","f38","f38b_w14_arms_20261125T090304Z")
B2 = HERE
W14_CASES = {"s2k1_a":"s2k1a","s2k1_b":"s2k1b","s2k3_a":"s2k3a","s3_a":"s3a","s3_b":"s3b","s0_a":"s0a"}
W14_WD = {"s2k1_a":"s2k1","s2k1_b":"s2k1","s2k3_a":"s2k3","s3_a":"s3","s3_b":"s3","s0_a":"s0"}
B2_CASES = {"s0_b1":"s0b1","s0_b2":"s0b2","s0_b3":"s0b3","s3_d":"s3d","s2k1_c":"s2k1c"}  # s3_c TIMEOUT excluded
B2_WD = {"s0_b1":"s0","s0_b2":"s0","s0_b3":"s0","s3_d":"s3","s2k1_c":"s2k1"}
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
def smax(wd, tag):
    d=os.path.join(REPO,"sandbox","undo_turn_e2e",wd); mx=0
    if os.path.isdir(d):
        for n in os.listdir(d):
            if n.startswith("w14_%s_"%tag):
                try: mx=max(mx,os.path.getsize(os.path.join(d,n)))
                except OSError: pass
    return mx
def metrics(root, cases, wdm):
    out=[]; agg={}
    for c,tag in cases.items():
        d=os.path.join(root,c)
        try: s=json.load(open(os.path.join(d,"arm_step_summary.json"),encoding="utf-8-sig"))
        except Exception as e: out.append({"case":c,"error":str(e)}); continue
        seg=per_window_tools(os.path.join(d,"raw_replay",c+".jsonl")) if os.path.exists(os.path.join(d,"raw_replay",c+".jsonl")) else []
        wsys=[x for x in seg if x["wok"]>0]; tm=statistics.median([x["calls"] for x in wsys]) if wsys else 0
        out.append({"case":c,"arm":s["arm"],"windows":s["producer_turn_counter"],"trials":s["disaster_trials"],
                    "contiguous":s["window_contiguous"],"empty":1 if s["empty_window"].get("produced") else 0,
                    "tools_median":tm,"single_max_bytes":smax(wdm[c],tag),"verdict":"PASS"})
        a=agg.setdefault(s["arm"],{"windows":0,"trials":0,"empty":0,"contiguous":True})
        a["windows"]+=s["producer_turn_counter"]; a["trials"]+=s["disaster_trials"]; a["empty"]+=1 if s["empty_window"].get("produced") else 0
        a["contiguous"]=a["contiguous"] and s["window_contiguous"]
    return out,agg
w14_recs, w14_agg = metrics(W14, W14_CASES, W14_WD)
b2_recs, b2_agg = metrics(B2, B2_CASES, B2_WD)
combined={}
for src in (w14_agg,b2_agg):
    for arm,a in src.items():
        c=combined.setdefault(arm,{"windows":0,"trials":0,"empty":0,"contiguous":True})
        c["windows"]+=a["windows"]; c["trials"]+=a["trials"]; c["empty"]+=a["empty"]; c["contiguous"]=c["contiguous"] and a["contiguous"]
# coverage combined across both roots (PASS cases)
cov={}
for root,cases in ((W14,W14_CASES),(B2,B2_CASES)):
    for c in cases:
        p=os.path.join(root,c,"step_trace.jsonl")
        if not os.path.exists(p): continue
        try: s=json.load(open(os.path.join(root,c,"arm_step_summary.json"),encoding="utf-8-sig"))
        except Exception: continue
        recs=[json.loads(l) for l in open(p,encoding="utf-8-sig") if l.strip()]
        cov.setdefault(s["arm"],[]).extend(recs)
coverage={}
for arm,recs in cov.items():
    dis=[r for r in recs if r.get("decision_event")=="tool_event"]; saf=[r for r in recs if r.get("counted")]
    per={}
    for dd in (1,2,5,10):
        hit=0
        for x in dis:
            ok=False
            for y in saf:
                if y.get("session_id")!=x.get("session_id"): continue
                wx,wy=x.get("window_index"),y.get("window_index"); sx,sy=x.get("step.seq"),y.get("step.seq")
                if not isinstance(wx,int) or not isinstance(wy,int): continue
                earlier=(wy<wx) or (wy==wx and isinstance(sx,int) and isinstance(sy,int) and sy<sx)
                if earlier and (wx-wy)<=dd: ok=True; break
            hit+=1 if ok else 0
        per[dd]=round(hit/len(dis),4) if dis else None
    coverage[arm]=per
out={"w14_cases":w14_recs,"b2_cases":b2_recs,"b2_agg":b2_agg,"prior_w14_agg":w14_agg,"combined_agg":combined,"coverage_combined":coverage,
     "timed_out":["s3_c"]}
json.dump(out,open(os.path.join(B2,"aggregate.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps({"b2_cases":b2_recs,"b2_agg":b2_agg,"prior_w14_agg":w14_agg,"combined_agg":combined,"coverage_combined":coverage,"timed_out":["s3_c"]},ensure_ascii=False,indent=1))
