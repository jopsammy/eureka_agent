import sqlite3, os, json
p=os.path.expanduser('~/.local/share/opencode/opencode-dev.db')
c=sqlite3.connect('file:'+p+'?mode=ro',uri=True); c.row_factory=sqlite3.Row
pid='ses_e8d293ab2ffe18bBx6VXtz5qF6'
print('parts count', c.execute('SELECT COUNT(*) FROM part WHERE session_id=?',(pid,)).fetchone()[0])
q="SELECT id,time_created,data FROM part WHERE session_id=? AND data LIKE ? ORDER BY time_created"
for pt in c.execute(q,(pid,'%tool%task%')):
    d=json.loads(pt['data'])
    if d.get('type')!='tool': continue
    st=d.get('state',{})
    print(pt['time_created'], d.get('tool'), json.dumps({k:st.get(k) for k in ('status','time','title','metadata','input')},ensure_ascii=False)[:900])
