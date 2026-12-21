import sqlite3, os
src=r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\cherrystudio.sqlite'
dst=r'D:\eureka_agent\test_reports\instances\dev-11\userData\Data\cherrystudio.sqlite'
os.makedirs(os.path.dirname(dst), exist_ok=True)
s=sqlite3.connect('file:'+src+'?mode=ro', uri=True)
d=sqlite3.connect(dst)
s.backup(d)
d.close(); s.close()
print('copied', os.path.getsize(dst))
# verify providers
c=sqlite3.connect('file:'+dst+'?mode=ro', uri=True)
print('user_provider', c.execute('select count(*) from user_provider').fetchone()[0])
print('user_model', c.execute('select count(*) from user_model').fetchone()[0])
print('preference', c.execute('select count(*) from preference').fetchone()[0])
