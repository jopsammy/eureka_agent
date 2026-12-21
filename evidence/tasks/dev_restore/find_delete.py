import glob, os, re

base = [d for d in glob.glob('D:/eureka_agent/modules/*') if os.path.isdir(os.path.join(d, 'session'))]
print('dirs:', base)
pats = ['DELETE', 'delete_session', 'do_DELETE', '/session/{', 'def session_routes', 'router']
for d in base:
    for f in glob.glob(d + '/session/*.py'):
        try:
            t = open(f, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        for p in ('DELETE', 'delete_session'):
            for m in re.finditer(re.escape(p), t):
                s = max(0, m.start() - 150)
                seg = t[s:m.end() + 200].replace('\n', ' ')
                print(os.path.basename(f), '|', p, '|', seg[:320])
