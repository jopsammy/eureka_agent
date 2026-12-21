import glob,sqlite3,os,time
db=glob.glob(r"D:\eureka_agent\modules\*\data\truth_eureka.db")[0]
# check journal mode WITHOUT holding a write
c=sqlite3.connect("file:%s?mode=ro"%db.replace("\\","/"),uri=True,timeout=5)
print("journal_mode:", c.execute("PRAGMA journal_mode").fetchone())
c.close()
# wal files
for suf in ["-wal","-shm"]:
    p=db+suf
    print(suf, os.path.exists(p), (os.path.getsize(p) if os.path.exists(p) else None))
print("--- guardian latest ---")
p=r"D:\eureka_agent\test_reports\kernel_guardian_events.log"
with open(p,encoding="utf-8",errors="replace") as f: lines=f.readlines()
for ln in lines[-12:]: print(ln.rstrip()[:200])
