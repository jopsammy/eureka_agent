import json, collections, sys, os
paths = {
 "u1": r"d:/eureka_agent/modules/模块1_治理事件日志/data/events.jsonl",
 "sub": r"d:/eureka_agent/modules/模块3_控制面闸门/data/submission_events.jsonl",
}
KEYS = ("terminat","interrupt","cancel","abort","stop","kill")
for name, p in paths.items():
    if not os.path.exists(p):
        print(name,"MISSING"); continue
    hit=0; total=0; types=collections.Counter(); samples=[]
    with open(p,encoding="utf-8",errors="replace") as f:
        for line in f:
            total+=1
            low=line.lower()
            if any(k in low for k in KEYS):
                hit+=1
                try: d=json.loads(line)
                except: d={}
                t=d.get("event") or d.get("type") or d.get("kind") or d.get("event_type") or "?"
                types[t]+=1
                if len(samples)<6: samples.append(line[:400])
    print("===",name,"total_lines",total,"hits",hit)
    print(" types:",dict(types))
    for s in samples: print("  SAMPLE:",s.replace("\n"," "))
