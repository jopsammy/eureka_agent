import sqlite3, os, json, datetime, sys

DB=os.path.expanduser('~/.local/share/opencode/opencode-dev.db')
c=sqlite3.connect('file:'+DB+'?mode=ro',uri=True); c.row_factory=sqlite3.Row
def iso(ms): return datetime.datetime.fromtimestamp(ms/1000).astimezone().isoformat(timespec="milliseconds") if ms else None
def pct(vals,p):
    if not vals: return None
    s=sorted(vals)
    if len(s)==1: return s[0]
    k=(len(s)-1)*p; lo=int(k); hi=min(lo+1,len(s)-1); f=k-lo
    return round(s[lo]+(s[hi]-s[lo])*f,2)

now_ms=int(datetime.datetime.now().timestamp()*1000)
rows=list(c.execute("SELECT * FROM session WHERE time_created>=? ORDER BY time_created DESC",(now_ms-14*24*3600*1000,)))
roots=[r for r in rows if r['agent']=='eureka' and not r['parent_id']]
children={}
for r in rows:
    if r['parent_id']: children.setdefault(r['parent_id'],[]).append(r)

# build task-part index: metadata.sessionId -> part/message times
task_index={}
for p in c.execute("SELECT id,message_id,session_id,time_created,data FROM part WHERE data LIKE '%\"tool\":\"task\"%'"):
    try: d=json.loads(p['data'])
    except: continue
    if d.get('type')!='tool' or d.get('tool')!='task': continue
    st=d.get('state',{}) or {}
    md=st.get('metadata') or {}
    cid=md.get('sessionId') if isinstance(md,dict) else None
    if not cid: continue
    task_index[cid]={"part_id":p['id'],"parent_session":p['session_id'],
        "part_created":p['time_created'],
        "tool_start":(st.get('time') or {}).get('start'),
        "tool_end":(st.get('time') or {}).get('end'),
        "status":st.get('status'),"message_id":p['message_id']}

pairs=[]
for root in roots:
    for kid in children.get(root['id'],[]):
        pairs.append((root,kid))
pairs=pairs[:40]

res=[]
for root,kid in pairs:
    cid=kid['id']
    m=c.execute("SELECT MIN(time_created) mn,COUNT(*) n FROM message WHERE session_id=?",(cid,)).fetchone()
    pa=c.execute("SELECT MIN(time_created) mn,MAX(time_created) mx,COUNT(*) n FROM part WHERE session_id=?",(cid,)).fetchone()
    am=c.execute("SELECT MIN(time_created) mn,COUNT(*) n FROM message WHERE session_id=? AND data LIKE '%\"role\":\"assistant\"%'",(cid,)).fetchone()
    # first assistant message completed
    fc=None
    row=c.execute("SELECT data FROM message WHERE session_id=? AND data LIKE '%\"role\":\"assistant\"%' ORDER BY time_created LIMIT 1",(cid,)).fetchone()
    if row:
        try: fc=json.loads(row['data']).get('time',{}).get('completed')
        except: pass
    ti=task_index.get(cid,{})
    # parent message (that carried the task call)
    pmsg=None
    if ti.get('message_id'):
        r=c.execute("SELECT time_created FROM message WHERE id=?",(ti['message_id'],)).fetchone()
        if r: pmsg=r['time_created']
    first_activity=min([x for x in (m['mn'],pa['mn']) if x]) if (m['mn'] or pa['mn']) else None
    # first assistant text part (first visible response content)
    fat=None
    rr=c.execute("SELECT MIN(p.time_created) mn FROM part p JOIN message ms ON p.message_id=ms.id WHERE p.session_id=? AND ms.data LIKE '%\"role\":\"assistant\"%' AND p.data LIKE '%\"type\":\"text\"%'",(cid,)).fetchone()
    if rr: fat=rr['mn']
    d={"root_id":root['id'],"child_id":cid,"child_agent":kid['agent'],
       "root_created":iso(root['time_created']),"parent_task_msg_at":iso(pmsg),
       "task_part_created":iso(ti.get('part_created')),"task_tool_start":iso(ti.get('tool_start')),
       "child_created":iso(kid['time_created']),"first_msg_at":iso(m['mn']),"first_part_at":iso(pa['mn']),
       "first_assistant_at":iso(am['mn']),"first_assistant_completed_at":iso(fc),
       "first_assistant_text_at":iso(fat),
       "last_part_at":iso(pa['mx']),"msg_count":m['n'],"part_count":pa['n'],
       "d_root_to_child_ms":None,"d_parenttask_to_child_ms":None,"d_taskstart_to_child_ms":None,
       "first_response_firstrow_ms":None,"first_response_assistant_ms":None,"first_assistant_text_ms":None,"assistant_gen_ms":None,
       "exec_span_ms":None}
    if root['time_created'] and kid['time_created']: d["d_root_to_child_ms"]=kid['time_created']-root['time_created']
    if pmsg and kid['time_created']: d["d_parenttask_to_child_ms"]=kid['time_created']-pmsg
    if ti.get('tool_start') and kid['time_created']: d["d_taskstart_to_child_ms"]=kid['time_created']-ti['tool_start']
    if kid['time_created'] and first_activity: d["first_response_firstrow_ms"]=first_activity-kid['time_created']
    if kid['time_created'] and am['mn']: d["first_response_assistant_ms"]=am['mn']-kid['time_created']
    if kid['time_created'] and fat: d["first_assistant_text_ms"]=fat-kid['time_created']
    if am['mn'] and fc: d["assistant_gen_ms"]=fc-am['mn']
    if first_activity and pa['mx']: d["exec_span_ms"]=pa['mx']-first_activity
    res.append(d)

def agg(key):
    v=[r[key] for r in res if r[key] is not None]
    return {"n":len(v),"p50":pct(v,.5),"p95":pct(v,.95),"max":max(v) if v else None,"min":min(v) if v else None}
keys=["d_root_to_child_ms","d_parenttask_to_child_ms","d_taskstart_to_child_ms","first_response_firstrow_ms","first_response_assistant_ms","first_assistant_text_ms","assistant_gen_ms","exec_span_ms"]
out={"db":DB,
 "selfcheck":{"sessions_scanned_14d":len(rows),"eureka_roots":len(roots),"children_with_root":sum(len(v) for v in children.values()),"pairs_analyzed":len(res),
   "message_rows":c.execute("SELECT COUNT(*) FROM message").fetchone()[0],"part_rows":c.execute("SELECT COUNT(*) FROM part").fetchone()[0],
   "task_parts_indexed":len(task_index)},
 "aggregates":{k:agg(k) for k in keys},
 "agreement":{"n_with_parent_task_anchor":sum(1 for r in res if r['d_parenttask_to_child_ms'] is not None),
   "n_taskstart_before_child":sum(1 for r in res if r['d_taskstart_to_child_ms'] is not None and r['d_taskstart_to_child_ms']>0)},
 "details":res}
with open(r"d:/eureka_agent/test_reports/f27/r7/_db_delegation_full.json","w",encoding="utf-8") as f: json.dump(out,f,ensure_ascii=False,indent=2)
print(json.dumps(out["selfcheck"],ensure_ascii=False))
print(json.dumps(out["aggregates"],ensure_ascii=False,indent=1))
print(json.dumps(out["agreement"],ensure_ascii=False))
for r in res[:8]:
    print(r["child_agent"],"root->child",r["d_root_to_child_ms"],"pmsg->child",r["d_parenttask_to_child_ms"],"firstresp(asst)",r["first_response_assistant_ms"],"gen",r["assistant_gen_ms"],"exec",r["exec_span_ms"])
