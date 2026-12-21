import re, json, datetime, statistics, collections
p=r'C:/Users/jopsa/.local/share/opencode/log/opencode.log'
def pct(vals,p):
    if not vals: return None
    s=sorted(vals)
    if len(s)==1: return s[0]
    k=(len(s)-1)*p; lo=int(k); hi=min(lo+1,len(s)-1); f=k-lo
    return round(s[lo]+(s[hi]-s[lo])*f,2)
def parse_ts(line):
    m=re.search(r'timestamp=([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z)',line)
    if not m: return None
    return datetime.datetime.strptime(m.group(1),'%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=datetime.timezone.utc)

pending={}   # (run,session) -> list of cancel timestamps
pairs=[]
counts=collections.Counter()
total=0
with open(p,encoding='utf-8',errors='replace') as f:
    for line in f:
        total+=1
        if 'message=cancel session.id=' in line:
            ts=parse_ts(line)
            m=re.search(r'run=([0-9a-f]+)',line); run=m.group(1) if m else '?'
            m2=re.search(r'session\.id=(\S+)',line); sid=m2.group(1) if m2 else '?'
            counts['cancel_lines']+=1
            pending.setdefault((run,sid),[]).append(ts)
        elif 'error=Aborted' in line and 'message=process' in line:
            ts=parse_ts(line)
            m=re.search(r'run=([0-9a-f]+)',line); run=m.group(1) if m else '?'
            m2=re.search(r'session\.id=(\S+)',line); sid=m2.group(1) if m2 else '?'
            counts['aborted_process_lines']+=1
            lst=pending.get((run,sid))
            if lst:
                cts=lst.pop(0)
                if cts and ts:
                    d=(ts-cts).total_seconds()*1000
                    if d>=0:
                        pairs.append({"run":run,"session":sid,"cancel_utc":cts.isoformat(),"aborted_utc":ts.isoformat(),"delta_ms":round(d,2)})
                        counts['paired']+=1
# recent window: local date >= 2026-10-01
recent=[x for x in pairs if x['cancel_utc']>='2026-10-01']
# plausible filter: cancel->abort within 60s (longer = stale pairing artifact)
plausible=[x for x in pairs if x['delta_ms']<=60000]
rplaus=[x for x in recent if x['delta_ms']<=60000]
suspicious=[x for x in pairs if x['delta_ms']>60000]
deltas=[x['delta_ms'] for x in plausible]
rd=[x['delta_ms'] for x in rplaus]
out={
 "log_path":p,"total_lines_scanned":total,
 "selfcheck":dict(counts),
 "all_pairs":len(pairs),
 "excluded_stale_pairing_ms_gt_60000":len(suspicious),
 "all_delta_ms":{"n":len(plausible),"p50":pct(deltas,.5),"p95":pct(deltas,.95),"max":max(deltas) if deltas else None,"min":min(deltas) if deltas else None},
 "recent_since_2026_10_01":{"n":len(rplaus),"total_in_window":len(recent),"p50":pct(rd,.5),"p95":pct(rd,.95),"max":max(rd) if rd else None,"min":min(rd) if rd else None},
 "recent_samples":[x for x in recent[-40:]],
 "all_pairs_data":plausible,
 "suspicious_samples":suspicious[:5],
 "oldest_sample":pairs[0] if pairs else None,
 "newest_sample":pairs[-1] if pairs else None,
}
with open(r"d:/eureka_agent/test_reports/f27/r7/_bg_truncation.json","w",encoding="utf-8") as f: json.dump(out,f,ensure_ascii=False,indent=2)
print(json.dumps({k:out[k] for k in ("total_lines_scanned","selfcheck","all_pairs","excluded_stale_pairing_ms_gt_60000","all_delta_ms","recent_since_2026_10_01","oldest_sample","newest_sample")},ensure_ascii=False,indent=2))
print("--- recent samples ---")
for x in recent[-15:]: print(x['cancel_utc'], x['delta_ms'], x['session'])
