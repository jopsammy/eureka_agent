import sqlite3

p = r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\cherrystudio.sqlite'
c = sqlite3.connect(p)
for (name,) in c.execute("select name from sqlite_master where type='table'"):
    print(name)
