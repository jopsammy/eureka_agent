import sqlite3, os, json, datetime
p=os.path.expanduser('~/.local/share/opencode/opencode-dev.db')
c=sqlite3.connect('file:'+p+'?mode=ro',uri=True); c.row_factory=sqlite3.Row
def iso(ms): return datetime.datetime.fromtimestamp(ms/1000).astimezone().isoformat(timespec="milliseconds") if ms else None
for sid in ['ses_e8d86396fffeTgcEACHk07B5ey','ses_e8d853730ffeNe6wRJsx3pqvNs']:
    print('==== session',sid)
    for r in c.execute("SELECT id,time_created,time_updated,data FROM part WHERE session_id=? ORDER BY time_created",(sid,)):
        d=json.loads(r['data'])
        if d.get('type')!='tool': continue
        st=d.get('state',{}) or {}
        cr=(st.get('metadata') or {}).get('cancelReason') if isinstance(st.get('metadata'),dict) else None
        term=(cr or {}).get('terminal') if isinstance(cr,dict) else None
        print(r['id'],'created',iso(r['time_created']),'updated',iso(r['time_updated']),'tool',d.get('tool'),'status',st.get('status'),'state.time',{k:iso(v) for k,v in (st.get('time') or {}).items()})
        if term: print('     terminal=',json.dumps(term,ensure_ascii=False)[:400])
    # message times
    print('  messages:')
    for m in c.execute("SELECT id,time_created,time_updated,data FROM message WHERE session_id=? ORDER BY time_created",(sid,)):
        d=json.loads(m['data']); print('   ',iso(m['time_created']),iso(m['time_updated']),d.get('role'),d.get('time'))
