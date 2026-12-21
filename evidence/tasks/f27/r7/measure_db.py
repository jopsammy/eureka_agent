import sqlite3, os, json, datetime, statistics, sys

DB = os.path.expanduser('~/.local/share/opencode/opencode-dev.db')
c = sqlite3.connect('file:'+DB+'?mode=ro', uri=True)
c.row_factory = sqlite3.Row

def ms_to_iso(ms):
    if not ms: return None
    return datetime.datetime.fromtimestamp(ms/1000).astimezone().isoformat(timespec="milliseconds")

def pct(vals,p):
    if not vals: return None
    s=sorted(vals)
    if len(s)==1: return s[0]
    k=(len(s)-1)*p; lo=int(k); hi=min(lo+1,len(s)-1); f=k-lo
    return round(s[lo]+(s[hi]-s[lo])*f,2)

# sanity: scale of time_created
row = c.execute("SELECT time_created FROM session ORDER BY time_created DESC LIMIT 1").fetchone()
latest_ms = row[0]
now_ms = int(datetime.datetime.now().timestamp()*1000)
scale_note = {
    "latest_session_time_created_raw": latest_ms,
    "now_ms": now_ms,
    "delta_ms": now_ms - latest_ms,
    "interpreted_as": "epoch milliseconds" if 0 <= now_ms-latest_ms < 10*365*24*3600*1000 else "UNKNOWN_SCALE"
}

# recent eureka sessions whose title/parent info; find root sessions (agent='eureka') in last 7 days
cutoff = now_ms - 7*24*3600*1000
rows = list(c.execute("SELECT id,parent_id,agent,title,time_created,time_updated FROM session WHERE time_created>=? ORDER BY time_created DESC", (cutoff,)))
total_recent = len(rows)
roots = [r for r in rows if r['agent']=='eureka' and not r['parent_id']]
children_by_parent = {}
for r in rows:
    if r['parent_id']:
        children_by_parent.setdefault(r['parent_id'],[]).append(r)

# pick up to 12 most recent root sessions that have children
pairs = []
for root in roots:
    kids = children_by_parent.get(root['id'], [])
    for kid in kids:
        pairs.append((root,kid))
    if len(pairs) >= 30:
        break

deleg_birth=[]; first_resp=[]; exec_span=[]; details=[]
for root,kid in pairs[:20]:
    cid = kid['id']
    mrow = c.execute("SELECT MIN(time_created) m, COUNT(*) n FROM message WHERE session_id=?",(cid,)).fetchone()
    prow = c.execute("SELECT MIN(time_created) m, MAX(time_created) x, COUNT(*) n FROM part WHERE session_id=?",(cid,)).fetchone()
    first_msg = mrow['m']; msg_n = mrow['n']
    first_part = prow['m']; last_part = prow['x']; part_n = prow['n']
    births = [t for t in (first_msg, first_part) if t]
    first_activity = min(births) if births else None
    d = {
        "root_id": root['id'], "child_id": cid,
        "root_title": (root['title'] or '')[:60], "child_title": (kid['title'] or '')[:60],
        "child_agent": kid['agent'],
        "root_created": ms_to_iso(root['time_created']),
        "child_created": ms_to_iso(kid['time_created']),
        "first_msg_at": ms_to_iso(first_msg), "first_part_at": ms_to_iso(first_part), "last_part_at": ms_to_iso(last_part),
        "message_count": msg_n, "part_count": part_n,
        "delegation_birth_ms": None, "first_response_ms": None, "exec_span_ms": None
    }
    if root['time_created'] and kid['time_created']:
        d["delegation_birth_ms"] = kid['time_created']-root['time_created']; deleg_birth.append(d["delegation_birth_ms"])
    if kid['time_created'] and first_activity:
        d["first_response_ms"] = first_activity-kid['time_created']; first_resp.append(d["first_response_ms"])
    if first_activity and last_part:
        d["exec_span_ms"] = last_part-first_activity; exec_span.append(d["exec_span_ms"])
    details.append(d)

out = {
    "db_path": DB,
    "scale_note": scale_note,
    "selfcheck": {
        "recent_sessions_rows_7d": total_recent,
        "recent_eureka_root_sessions": len(roots),
        "root_child_pairs_analyzed": len(details),
        "message_rows_total": c.execute("SELECT COUNT(*) FROM message").fetchone()[0],
        "part_rows_total": c.execute("SELECT COUNT(*) FROM part").fetchone()[0],
    },
    "aggregates": {
        "delegation_birth_ms": {"n":len(deleg_birth),"p50":pct(deleg_birth,0.5),"p95":pct(deleg_birth,0.95),"max":max(deleg_birth) if deleg_birth else None,"min":min(deleg_birth) if deleg_birth else None},
        "first_response_ms": {"n":len(first_resp),"p50":pct(first_resp,0.5),"p95":pct(first_resp,0.95),"max":max(first_resp) if first_resp else None,"min":min(first_resp) if first_resp else None},
        "exec_span_ms": {"n":len(exec_span),"p50":pct(exec_span,0.5),"p95":pct(exec_span,0.95),"max":max(exec_span) if exec_span else None,"min":min(exec_span) if exec_span else None},
    },
    "details": details,
}
with open(r"d:/eureka_agent/test_reports/f27/r7/_db_delegation.json","w",encoding="utf-8") as f:
    json.dump(out,f,ensure_ascii=False,indent=2)
print(json.dumps(out["scale_note"],ensure_ascii=False))
print(json.dumps(out["selfcheck"],ensure_ascii=False))
print(json.dumps(out["aggregates"],ensure_ascii=False))
for d in details[:12]:
    print(d["child_agent"], d["delegation_birth_ms"], d["first_response_ms"], d["exec_span_ms"], d["message_count"], d["part_count"])
sys.stdout.flush()
