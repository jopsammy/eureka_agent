import sys, itertools
sys.path.insert(0, r"D:\eureka_agent")
from modules.模块14_崔判官系统.bench.f38b.v2 import trace_source, crash_model
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import budget_count
ds=trace_source.load_w40b("test_reports/f38","S3")
for sid,sess in ds.sessions.items():
    feats=sess.features()
    if not feats: continue
    wins=sorted({f.window_index for f in feats})
    sizes={w: sum(1 for f in feats if f.window_index==w) for w in wins}
    print(sid,'N=',len(feats),'wins=',sizes,'C_k1=',budget_count(feats,1),'seqs=',[f.seq for f in feats])
    chosen=crash_model.place_uniform(feats,1,17)
    print('  uniform chosen n=',len(chosen),'seqs=',sorted([p.seq for p in chosen]),'start=',min(p.seq for p in sess.all_points()))
