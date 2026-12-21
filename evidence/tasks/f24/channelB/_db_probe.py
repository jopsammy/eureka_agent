import sqlite3
for p in [r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\cherrystudio.sqlite', r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db', r'D:\eureka_agent\test_reports\instances\dev-11\userData\Data\agents.db']:
    print("==",p)
    try:
        c=sqlite3.connect('file:'+p+'?mode=ro', uri=True)
        tables=[r[0] for r in c.execute("select name from sqlite_master where type='table'")]
        print(tables)
        for t in tables:
            try:
                n=c.execute(f'select count(*) from "{t}"').fetchone()[0]
                print(' ',t,n)
            except Exception as e: print(' ',t,'ERR',e)
    except Exception as e: print("ERR",e)
