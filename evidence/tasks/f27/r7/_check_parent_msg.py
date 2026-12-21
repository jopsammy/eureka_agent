import sqlite3,os,json,datetime
p=os.path.expanduser('~/.local/share/opencode/opencode-dev.db')
c=sqlite3.connect('file:'+p+'?mode=ro',uri=True); c.row_factory=sqlite3.Row
def iso(ms): return datetime.datetime.fromtimestamp(ms/1000).astimezone().isoformat(timespec='milliseconds') if ms else None
for cid in ['ses_e8d1002aeffemZrtFx2S3vlc0X','ses_e8d100139ffeK9VxCpkcKPtd1O','ses_e8d0fffa5ffevf3HVVqL50JGeW','ses_e8d26a555ffeoTmNR7RJ0CtvGI']:
    r=c.execute('SELECT * FROM session WHERE id=?',(cid,)).fetchone()
    if not r: print(cid,'MISSING'); continue
    print('child',cid,'created',iso(r['time_created']))
    rows=c.execute("SELECT message_id,time_created,data FROM part WHERE data LIKE '%\"tool\":\"task\"%'").fetchall()
    for ti in rows:
        if cid in ti['data']:
            m=c.execute('SELECT time_created,data FROM message WHERE id=?',(ti['message_id'],)).fetchone()
            d=json.loads(m['data'])
            print('  parent msg created',iso(m['time_created']),'completed',iso(d.get('time',{}).get('completed')),'part created',iso(ti['time_created']))
            break
