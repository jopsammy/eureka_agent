import sys, itertools
sys.path.insert(0, r"D:\eureka_agent")
from modules.模块14_崔判官系统.bench.f38b.v2 import trace_source, crash_model
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import budget_count
def cov(seqs,start,h,S,d):
    tot=0.0
    for i in range(len(seqs)):
        prev=0
        for j in S:
            if j<i and j>prev: prev=j
        sp=seqs[prev-1] if prev>0 else start-1
        if seqs[i]-sp<=d: tot+=h[i]
    return tot
ds=trace_source.load_w40b("test_reports/f38","S3")
for sid,sess in ds.sessions.items():
    feats=sess.features()
    if not feats: continue
    seqs=[f.seq for f in feats]; start=min(p.seq for p in sess.all_points())
    h=[crash_model.hazard(f,'high') for f in feats]; C=budget_count(feats,1); d=1
    best=(-1,None)
    for S in itertools.combinations(range(1,len(seqs)+1),min(C,len(seqs))):
        v=cov(seqs,start,h,set(S),d)
        if v>best[0]: best=(v,S)
    # uniform deterministic sample seed17
    chosen=crash_model.place_uniform(feats,1,17); Sset={(p.window_index,p.seq) for p in chosen}
    idxS={i+1 for i,f in enumerate(feats) if (f.window_index,f.seq) in Sset}
    print(sid,'C',C,'N',len(seqs),'oracle',round(best[0],4),best[1],'uni_cov',round(cov(seqs,start,h,idxS,d),4),'idxS',sorted(idxS),'sumh',round(sum(h),4))
