import sqlite3

p = r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\cherrystudio.sqlite'
c = sqlite3.connect(p)
cols = [r[1] for r in c.execute('pragma table_info(user_provider)')]
print(cols)
for row in c.execute('select * from user_provider'):
    data = dict(zip(cols, row))
    if 'deepseek' in str(data).lower():
        for k, v in data.items():
            if 'key' in k.lower() or 'id' in k.lower() or 'name' in k.lower():
                print(k, repr(v)[:120])
        print('---')
