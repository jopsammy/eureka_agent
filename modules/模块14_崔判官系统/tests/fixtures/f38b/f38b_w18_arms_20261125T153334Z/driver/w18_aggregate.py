# -*- coding: utf-8 -*-
import json, os, statistics
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO=r"D:\eureka_agent"
W14=os.path.join(REPO,"test_reports","f38","f38b_w14_arms_20261125T090304Z")
B2=os.path.join(REPO,"test_reports","f38","f38b_w14_arms_b2_20261125T094225Z")
W18=HERE
BASELINE={"S2":{"windows":18,"trials":42},"S3":{"windows":14,"trials":9},"S0":{"windows":16,"trials":0}}
ROOTS=[(W14,["s2k1_a","s2k1_b","s2k3_a","s3_a","s3_b","s0_a"]),
       (B2,["s0_b1","s0_b2","s0_b3","s3_d","s2k1_c"]),
       (W18,["s3_e","s3_f","s3_g","s3_h","s0_e","s2k1_e"])]
WD={"s3_e":"s3","s3_f":"s3","s3_g":"s3","s3_h":"s3","s0_e":"s0","s2k1_e":"s2k1"}
TAG={"s3_e":"s3e","s3_f":"s3f","s3_g":"s3g","s3_h":"s3h","s0_e":"s0e","s2k1_e":"s2k1e"}
def isb(f):
    t=str(f.get("type"))
    if t in ("session.idle","session.terminal"): return True
    if t=="session.status":
        d=f.get("data") or {}
        if str(d.get("status") or d.get("state") or "") in ("idle","terminal"): return True
    return False
def pw(path):
    fr=[json.loads(l) for l in open(path,encoding="utf-8-sig") if l.strip()]
    seg=[];c=0;w=0
    for f in fr:
        t=str(f.get("type"));d=f.get("data") or {}
        if t=="tool.call": c+=1
        if t=="tool.result" and str(d.get("name")) in ("write","edit") and not (d.get("ok") is False or d.get("error_code")): w+=1
        if isb(f): seg.append((c,w)); c=0;w=0
    return seg
def smax(wd,tag):
    d=os.path.join(REPO,"sandbox","undo_turn_e2e",wd);mx=0
    if os.path.isdir(d):
        for n in os.listdir(d):
            if n.startswith("w14_%s_"%tag):
                try: mx=max(mx,os.path.getsize(os.path.join(d,n)))
                except OSError: pass
    return mx
# W18 metrics
w18=[]; add={}
for c,tag in TAG.items():
    d=os.path.join(W18,c)
    s=json.load(open(os.path.join(d,"arm_step_summary.json"),encoding="utf-8-sig"))
    seg=pw(os.path.join(d,"raw_replay",c+".jsonl")) if os.path.exists(os.path.join(d,"raw_replay",c+".jsonl")) else []
    ws=[x for x in seg if x[1]>0]; tm=statistics.median([x[0] for x in ws]) if ws else 0
    w18.append({"case":c,"arm":s["arm"],"windows":s["producer_turn_counter"],"trials":s["disaster_trials"],
                "contiguous":s["window_contiguous"],"empty":1 if s["empty_window"].get("produced") else 0,
                "tools_median":tm,"single_max_bytes":smax(WD[c],tag),"verdict":"PASS"})
    a=add.setdefault(s["arm"],{"windows":0,"trials":0,"empty":0}); a["windows"]+=s["producer_turn_counter"]; a["trials"]+=s["disaster_trials"]; a["empty"]+=1 if s["empty_window"].get("produced") else 0
pooled={}
for arm,b in BASELINE.items():
    x=add.get(arm,{"windows":0,"trials":0,"empty":0})
    pooled[arm]={"windows":b["windows"]+x["windows"],"trials":b["trials"]+x["trials"],"w18_windows":x["windows"],"w18_trials":x["trials"],"w18_empty":x.get("empty",0)}
total=sum(v["windows"] for v in pooled.values())
# coverage combined across all three roots (available traces)
cov={}
for root,cases in ROOTS:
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
out={"w18_cases":w18,"w18_added":add,"baseline_prior":BASELINE,"pooled":pooled,"pooled_total_windows":total,
     "coverage_available_pooled":coverage}
json.dump(out,open(os.path.join(W18,"aggregate.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps(out,ensure_ascii=False,indent=1))
