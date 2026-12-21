import glob,sqlite3,json,collections
db=glob.glob(r"D:\eureka_agent\modules\*\data\truth_eureka.db")[0]
c=sqlite3.connect("file:%s?mode=ro"%db.replace("\\","/"),uri=True)
print("types:")
for t,n in c.execute("select type,count(*) from event group by type order by 2 desc"):
    print("  ", t, n)
print("--- recent 4 sessions ---")
for r in c.execute("select event_id,aggregate_id,seq,type,appended_at_ms from event order by appended_at_ms desc limit 1"):
    print("latest:", r)
print("--- sample data shapes per type (first occurrence) ---")
seen=set()
for typ in [x[0] for x in c.execute("select distinct type from event")]:
    row=c.execute("select data from event where type=? order by appended_at_ms desc limit 1",(typ,)).fetchone()
    try: d=json.loads(row[0]); keys=list(d.keys()) if isinstance(d,dict) else type(d).__name__
    except Exception as e: keys="ERR %s"%e
    print("  ",typ,"->",keys)
