import sqlite3
p = r'D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db'
c = sqlite3.connect('file:' + p + '?mode=ro', uri=True)
lines = []
for (n,) in c.execute("select name from sqlite_master where type='table' order by name"):
    cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % n)]
    lines.append(n + ' | ' + ','.join(cols))
open(r'D:/eureka_agent/test_reports/final_reply_drop_20261208/truth_schema.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('ok', len(lines))
