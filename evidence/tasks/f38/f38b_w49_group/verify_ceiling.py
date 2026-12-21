import sys, itertools, json
sys.path.insert(0, r"D:\eureka_agent")
from modules.模块14_崔判官系统.bench.f38b.v2 import trace_source, crash_model
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import budget_count

def cov(seqs,start,h,S,d):
    n=len(seqs); tot=0.0
    for pos in range(1,n+1):
        prev=0
        for j in S:
            if j<pos and j>prev: prev=j
        sp=seqs[prev-1] if prev>0 else start-1
        if seqs[pos-1]-sp<=d: tot+=h[pos-1]
    return tot

def brute(seqs,start,h,C,d):
    n=len(seqs); C=min(C,n); best=(-1,None)
    for S in itertools.combinations(range(1,n+1),C):
        v=cov(seqs,start,h,set(S),d)
        if v>best[0]: best=(v,S)
    return best

def sess_steps(ds):
    out={}
    for sid,sess in ds.sessions.items():
        feats=sess.features()
        if not feats: continue
        fmap={(f.window_index,f.seq):f for f in feats}
        pts=[p for p in sess.points_in_working_windows() if (p.window_index,p.seq) in fmap]
        out[sid]={'seqs':[p.seq for p in pts],'start':min(p.seq for p in sess.all_points()),'feats':[fmap[(p.window_index,p.seq)] for p in pts]}
    return out

def analyze(dsname,tier,k,d,nmc=400):
    S=sess_steps(trace_source.load_w40b("test_reports/f38",dsname))
    so=sn=sfo=sfn=0.0
    for sid,info in S.items():
        seqs=info['seqs']; start=info['start']; feats=info['feats']; C=budget_count(feats,k)
        h=[crash_model.hazard(f,tier) for f in feats]
        vo,_=brute(seqs,start,h,C,d); so+=vo; sn+=sum(h)
        vf,_=brute(seqs,start,[1.0]*len(seqs),C,d); sfo+=vf; sfn+=len(seqs)
    Po=so/sn; Pfo=sfo/sfn
    ua=ufa=0.0
    for seed in range(nmc):
        c=cf=0.0
        for sid,info in S.items():
            seqs=info['seqs']; start=info['start']; feats=info['feats']
            h=[crash_model.hazard(f,tier) for f in feats]
            chosen=crash_model.place_uniform(feats,k,seed*1000+17)
            Sset={(p.window_index,p.seq) for p in chosen}
            idxS={i+1 for i,f in enumerate(feats) if (f.window_index,f.seq) in Sset}
            c+=cov(seqs,start,h,idxS,d); cf+=cov(seqs,start,[1.0]*len(seqs),idxS,d)
        ua+=c/sn; ufa+=cf/sfn
    Pu=ua/nmc; Pfu=ufa/nmc
    return dict(canvas=dsname,tier=tier,k=k,d=d,P_oracle=round(Po,4),P_uniform=round(Pu,4),delta=round(Po-Pu,4),
        flat_oracle=round(Pfo,4),flat_uniform=round(Pfu,4),flat_delta=round(Pfo-Pfu,4),
        hazinfo_tot=round((Po-Pu)-(Pfo-Pfu),4))

rows=[]
for c in ('S3','S2k3'):
    for t in ('low','medium','high'):
        rows.append(analyze(c,t,1,1))
for r in rows: print(json.dumps(r,ensure_ascii=False))
json.dump(rows,open(r"D:\eureka_agent\test_reports\f38\f38b_w49_group\verify_ceiling.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
