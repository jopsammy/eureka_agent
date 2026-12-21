# -*- coding: utf-8 -*-
import json, io, os, sqlite3, urllib.request

p = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales\zh-cn.json'
prompt = json.load(io.open(p, encoding='utf-8'))['eureka']['f25']['alignEntry']['prompt']
print('PROMPT repr=', repr(prompt))

db = os.path.expanduser('~/.local/share/opencode/opencode-dev.db')
c = sqlite3.connect(db)
since = 1793783814177 - 120000
rows = list(c.execute(
    "SELECT p.session_id, p.time_created, p.data FROM part p WHERE p.time_created>=? ORDER BY p.time_created DESC LIMIT 40",
    (since,)))
print('parts since', since, '->', len(rows))
for sid, t, d in rows[:20]:
    try:
        pd = json.loads(d)
    except Exception:
        pd = {}
    txt = str(pd.get('text') or '')
    role = pd.get('type')
    print(sid, t, role, repr(txt[:100]))

print('--- sessions updated since ---')
for sid, agent, title, created, updated in c.execute(
        "SELECT id,agent,title,time_created,time_updated FROM session WHERE time_updated>=? ORDER BY time_updated DESC LIMIT 20",
        (since,)):
    print(sid, agent, created, updated, repr((title or '')[:60]))
c.close()

print('--- HTTP /session count ---')
try:
    sess = json.load(urllib.request.urlopen('http://127.0.0.1:4096/session', timeout=15))
    print('count', len(sess))
    print('newest', [(s.get('id'), (s.get('time') or {}).get('created')) for s in sess[-5:]])
except Exception as e:
    print('err', e)
