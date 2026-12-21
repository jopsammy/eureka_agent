import sqlite3, json
p=r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\cherrystudio.sqlite'
c=sqlite3.connect('file:'+p+'?mode=ro', uri=True)
c.row_factory=sqlite3.Row
for t in ['user_provider','user_model','agent']:
    print('====',t)
    rows=c.execute(f'select * from "{t}"').fetchall()
    for r in rows[:8]:
        d=dict(r)
        for k,v in d.items():
            if isinstance(v,str) and len(v)>120: d[k]=v[:120]+'...'
        print(json.dumps(d,ensure_ascii=False)[:1200])
