import sys
sys.path.insert(0, r"D:\eureka_agent")
from modules.模块14_崔判官系统.bench.f38b.v2 import trace_source, crash_model
ds=trace_source.load_w40b("test_reports/f38","S3")
sid=list(ds.sessions)[1]; sess=ds.sessions[sid]
feats=sess.features(); seqs=[f.seq for f in feats]; start=min(p.seq for p in sess.all_points())
h=[crash_model.hazard(f,'high') for f in feats]
print('sid',sid,'seqs',seqs,'start',start,'h',[round(x,4) for x in h])
def cov(S,d=1):
    rows=[]
    for i in range(len(seqs)):
        prev=0
        for j in S:
            if j<i and j>prev: prev=j
        sp=seqs[prev-1] if prev>0 else start-1
        d_=seqs[i]-sp
        rows.append((i+1,seqs[i],prev,sp,d_,h[i], d_<=d))
    return rows
for S in [{1,2,3},{2,4,5}]:
    rows=cov(S)
    tot=sum(r[5] for r in rows if r[6])
    print('S',sorted(S),'cov',round(tot,4))
    for r in rows: print('  pos',r[0],'seq',r[1],'prev',r[2],'sp',r[3],'dist',r[4],'h',round(r[5],4),'cov?',r[6])
