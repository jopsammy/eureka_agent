# -*- coding: utf-8 -*-
import os, sys, time, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sid = sys.argv[1]
base = r'D:\eureka_agent\test_reports\instances\dev-96\userData\ide_panel\baselines'
mp = os.path.join(base, sid + '.json')
snap = os.path.join(base, sid + '.snap')
roundp = os.path.join(base, sid + '.round.snap')
t0 = time.time()
for i in range(90):
    ok = os.path.exists(mp)
    nac = sum(len(f) for _,_,f in os.walk(snap)) if os.path.isdir(snap) else 0
    print(i, 'manifest=', ok, 'snapfiles=', nac, 'round=', os.path.isdir(roundp), 'elapsed=%.0fs' % (time.time()-t0))
    if ok:
        try:
            m = json.load(open(mp, encoding='utf-8'))
            print('manifest files=', len(m.get('files',[])), 'truncated=', m.get('truncated'),
                  'root=', m.get('root'), 'baselineId=', m.get('baselineId'))
            probe = 'modules/模块8_IDE协同面/gui116_probe.txt'
            hit = [f for f in m.get('files',[]) if f.get('path','').endswith(probe)]
            print('probe in manifest=', len(hit), hit[:1])
            mods = sum(1 for f in m.get('files',[]) if '/modules/' in f.get('path',''))
            print('modules entries=', mods)
        except Exception as e:
            print('manifest read error', e)
        break
    time.sleep(2)
