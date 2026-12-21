# -*- coding: utf-8 -*-
"""W30-B precision analysis: recompute the 42 per-disaster paired diffs (oracle-random)
exactly as W29 eval does, derive a,b,sigma_d, and required n. READ-ONLY on sources;
writes only into this W30 dir."""
import sys, os, json, glob, math
RUN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RUN)
import consistency_snapshot as CS
BASE = r"D:\eureka_agent\test_reports\f38"
DELTA_OBS = 0.6667 - 0.5952  # oracle - random (from w29_g3_strict)
def _load(paths):
    out=[]
    for p in paths:
        if os.path.isfile(p):
            for l in open(p,encoding="utf-8-sig"):
                if l.strip(): out.append(json.loads(l))
    return out
def _sd(recs):
    safe=[(r["session_id"],int(r["window_index"]),int(r["step.seq"])) for r in recs if r.get("counted") and r.get("verified")]
    dis=[(r["session_id"],int(r["window_index"]),int(r["step.seq"])) for r in recs if r.get("decision_event")=="tool_event"]
    return safe,dis
split=[json.loads(l) for l in open(os.path.join(BASE,"f38b_w22_split_20261125T164049Z","report","split_v8_assignment.jsonl"),encoding="utf-8") if l.strip()]
hod=set()
for r in split:
    if r.get("split")=="holdout" and r.get("arm")=="S3": hod.add(r["window_key"])
s3_paths=[p for p in glob.glob(os.path.join(BASE,"**","step_trace.jsonl"),recursive=True)
          if "/adapter/" not in p.replace(os.sep,"/") and os.path.basename(os.path.dirname(p)).startswith("s3")]
s3recs=_load(s3_paths)
base_h=[r for r in s3recs if ("S3|%s|%s"%(r["session_id"],int(r["window_index"]))) in hod]
w29_paths=glob.glob(os.path.join(BASE,"f38b_w29_arms_20261125T182622Z","s3_*","step_trace.jsonl"))+glob.glob(os.path.join(BASE,"f38b_w30_arms_20261126T041148Z","s3_*","step_trace.jsonl"))
w29recs=_load(w29_paths)
s3h=base_h+w29recs
safe,dis=_sd(s3h)
allsteps={}
for r in s3h:
    allsteps.setdefault((r["session_id"],int(r["window_index"])),set()).add(int(r["step.seq"]))
import random as _r
rng=_r.Random(7)
oracle={(sid,wi,s) for (sid,wi),ss in allsteps.items() for s in ss}
rand=set()
for (sid,wi),ss in allsteps.items():
    sl=sorted(ss)
    for s in rng.sample(sl,min(2,len(sl))): rand.add((sid,wi,s))
o=CS._w16_ind(oracle,dis,1); r_=CS._w16_ind(rand,dis,1)
diffs=[o[i]-r_[i] for i in range(len(dis))]
n=len(diffs); a=sum(1 for d in diffs if d==1); b=sum(1 for d in diffs if d==-1); c0=sum(1 for d in diffs if d==0)
mean=sum(diffs)/n if n else 0.0
var=sum((d-mean)**2 for d in diffs)/n if n else 0.0
sd=math.sqrt(var)
ci=CS._w16_paired_ci(diffs,seed=1)
# required n for delta - 1.96*sd/sqrt(N) > 0
n_req=(1.96*sd/mean)**2 if mean>0 else float("inf")
n_req_ceil=math.ceil(n_req) if mean>0 else None
# threshold sd for n_req>200 at this delta: sd > delta/1.96*sqrt(200)
sd_thr=mean/1.96*math.sqrt(200) if mean>0 else None
res={"n":n,"a(+1:oracle hit,random miss)":a,"b(-1:oracle miss,random hit)":b,"c0":c0,
     "a_minus_b":a-b,"mean_delta":round(mean,6),"delta_obs_check":round(DELTA_OBS,6),
     "sd_ddof0":round(sd,6),"sd_var":round(var,6),"ci_paired":ci,
     "formula":"n_req=(1.96*sd/delta)^2 for delta-1.96*sd/sqrt(N)>0",
     "n_required":round(n_req,3) if mean>0 else None,"n_required_ceil":n_req_ceil,
     "cost_too_high(>200)": (n_req_ceil is not None and n_req_ceil>200),
     "sd_threshold_for_n_gt_200":round(sd_thr,6) if sd_thr is not None else None,
     "note":"若 a,b 由真值复算 = 上；sigma_d 用总体标准差(ddof0)"}
json.dump(res,open(os.path.join(RUN,"precision2.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps(res,ensure_ascii=False,indent=1))
