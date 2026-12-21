# -*- coding: utf-8 -*-
"""Classify drop patterns (fixed) + precise target timeline."""
import json, glob, os, collections, io

LOGDIR = r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs"
files = sorted(glob.glob(os.path.join(LOGDIR, "app.2026-12-09*.log")))
drops = collections.defaultdict(list)
events = collections.defaultdict(list)  # sid -> [(ts, kind)]
for fp in files:
    with open(fp, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            if 'stream chunk dropped' not in line and 'ipc subscribe' not in line and 'renderer subscribed' not in line:
                continue
            try: j = json.loads(line)
            except Exception: continue
            sid = j.get('sessionId'); ts = j.get('timestamp'); msg = j.get('message','')
            if 'stream chunk dropped' in msg:
                drops[sid].append((ts, j.get('dropped'), j.get('seq')))
            elif 'ipc subscribe' in msg:
                events[sid].append((ts, 'ipc_subscribe'))
            elif 'renderer subscribed' in msg:
                events[sid].append((ts, 'renderer_subscribed'))

out = io.StringIO()
def p(*a): print(*a, file=out)

partial=[]; full=[]
for sid, pts in drops.items():
    pts = sorted(pts, key=lambda x: x[0])
    if not pts: continue
    f0 = pts[0]; l0 = pts[-1]
    delivered_any = any((s-d)>0 for (_,d,s) in pts if isinstance(d,int) and isinstance(s,int))
    first_seq = f0[2]
    kind = "PARTIAL(tail-drop)" if (delivered_any or (isinstance(first_seq,int) and first_seq>1)) else "FULL(all-drop)"
    (partial if kind.startswith('PARTIAL') else full).append((sid, kind, pts))

def show(sid,kind,pts):
    p(f"  [{kind}] {sid}")
    p(f"      first={pts[0]} last={pts[-1]}")
    # delivered at each logged point
    dlv = [(ts, s-d, s, d) for (ts,d,s) in pts if isinstance(d,int) and isinstance(s,int)]
    p(f"      delivered@points (ts,delivered,seq,dropped): {dlv[:8]}")
    if events.get(sid): p(f"      events={events[sid][:8]}")
    else: p("      events=[] (none)")

p(f"PARTIAL/tail-drop sessions = {len(partial)} ; FULL/all-drop = {len(full)} ; total={len(drops)}")
p("\n--- PARTIAL / tail-drop ---")
for sid,k,pts in sorted(partial, key=lambda r: r[2][0][0]):
    show(sid,k,pts)
p("\n--- FULL / all-drop (first 8) ---")
for sid,k,pts in full[:8]:
    show(sid,k,pts)

tgt="session_1796816281126_dvdykrh86"
p(f"\n===== TARGET {tgt} FULL TIMELINE =====")
for ts,d,s in sorted(drops.get(tgt,[]), key=lambda x:x[0]):
    p(f"  drop ts={ts} dropped={d} seq={s} delivered={s-d if isinstance(s,int) and isinstance(d,int) else '?'}")
for ts,k in sorted(events.get(tgt,[]), key=lambda x:x[0]):
    p(f"  event ts={ts} {k}")

open(r"D:\eureka_agent\test_reports\final_reply_drop_20261209\run_20261209_2002\drop_classify.txt","w",encoding="utf-8").write(out.getvalue())
print(out.getvalue())
