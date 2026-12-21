import sqlite3, json
for p in [r'D:\eureka_agent\test_reports\instances\dev-11\userData\Data\agents.db']:
    c=sqlite3.connect('file:'+p+'?mode=ro', uri=True); c.row_factory=sqlite3.Row
    print('agents:')
    for r in c.execute('select * from agents'):
        d=dict(r)
        for k,v in d.items():
            if isinstance(v,str) and len(v)>200: d[k]=v[:200]+'...'
        print(json.dumps(d,ensure_ascii=False)[:1500])
p2=r'D:\eureka_agent\test_reports\instances\dev-11\userData\Data\cherrystudio.sqlite'
c2=sqlite3.connect('file:'+p2+'?mode=ro', uri=True); c2.row_factory=sqlite3.Row
print('preferences with model/agent:')
for r in c2.execute("select * from preference where key like '%model%' or key like '%agent%' limit 50"):
    d=dict(r); 
    print(json.dumps(d,ensure_ascii=False)[:600])
