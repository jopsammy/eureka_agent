import glob, sqlite3, json
base=r"D:\eureka_agent\modules"
ex=glob.glob(base+r"\*\session\execution.py")
print("EXEC", ex)
bt=glob.glob(base+r"\*\session\builtin_tools.py")
print("BT", bt)
rt=glob.glob(base+r"\*\session\router.py")
print("RT", rt)
db=glob.glob(base+r"\*\data\truth_eureka.db")
print("DB", db)
if db:
    c=sqlite3.connect("file:%s?mode=ro"%db[0].replace("\\","/"), uri=True)
    for r in c.execute("select name,sql from sqlite_master where type='table'"):
        print("TBL", r[0])
    print("COLS event:", [x[1] for x in c.execute("PRAGMA table_info(event)")])
    n=c.execute("select count(*) from event").fetchone()
    print("event rows", n)
