import sqlite3
p = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect("file:%s?mode=ro" % p.replace("\\", "/"), uri=True)
names = [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
print("tables:", names)
for t in names:
    if "session" in t.lower():
        try:
            n = c.execute("select count(*) from %s" % t).fetchone()[0]
            print("count %s = %d" % (t, n))
        except Exception as e:
            print("count %s ERR %r" % (t, e))
