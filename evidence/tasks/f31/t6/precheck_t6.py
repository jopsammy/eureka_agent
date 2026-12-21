# -*- coding: utf-8 -*-
"""T6 precheck: cherry-studio/ (non-v1.9) identity probes (READ-ONLY)."""
import os
import re
import time

BASE = r'D:/eureka_agent'
CS = os.path.join(BASE, 'cherry-studio')
V19 = os.path.join(BASE, 'cherry-studio-v1.9')


def gittype(p):
    g = os.path.join(p, '.git')
    if os.path.isdir(g):
        return 'dir'
    if os.path.isfile(g):
        return 'file: ' + open(g, encoding='utf-8', errors='replace').read().strip()[:250]
    return 'NONE'


print('== .git types ==')
print('cherry-studio      :', gittype(CS))
print('cherry-studio-v1.9 :', gittype(V19))

wt = os.path.join(CS, '.git', 'worktrees')
print('== cherry-studio/.git/worktrees ==')
print('exists:', os.path.isdir(wt), sorted(os.listdir(wt)) if os.path.isdir(wt) else '')

print('== package.json name/version ==')
for name, p in [('cherry-studio', CS), ('cherry-studio-v1.9', V19)]:
    pj = os.path.join(p, 'package.json')
    try:
        t = open(pj, encoding='utf-8', errors='replace').read(3000)
        m1 = re.search(r'"name"\s*:\s*"([^"]+)"', t)
        m2 = re.search(r'"version"\s*:\s*"([^"]+)"', t)
        m3 = re.search(r'"description"\s*:\s*"([^"]*)"', t)
        print(name, '=>', (m1.group(1) if m1 else '?'), '/', (m2.group(1) if m2 else '?'),
              '/', (m3.group(1)[:60] if m3 else '?'))
    except Exception as e:
        print(name, 'package.json error:', e)

print('== cherry-studio top-level ==')
try:
    top = sorted(os.listdir(CS))
    print(len(top), 'items')
except Exception as e:
    print('listdir error:', e)
v2 = os.path.join(CS, 'v2-refactor-temp')
print('v2-refactor-temp:', os.path.isdir(v2))
if os.path.isdir(v2):
    print('  entries:', sorted(os.listdir(v2))[:25])
DESIGN = os.path.join(CS, 'DESIGN.md')
if os.path.isfile(DESIGN):
    t = open(DESIGN, encoding='utf-8', errors='replace').read(400).replace('\r', '')
    print('DESIGN.md head:', ' / '.join(t.split('\n')[:8])[:300])

print('== size estimate (excl node_modules/.git) ==')
tot = 0
cnt = 0
for r, d, f in os.walk(CS):
    rel = os.path.relpath(r, CS).replace('\\', '/')
    if any(s in ('node_modules', '.git') for s in rel.split('/')):
        d[:] = []
        continue
    for fn in f:
        try:
            tot += os.path.getsize(os.path.join(r, fn))
            cnt += 1
        except Exception:
            pass
print('files: %d ; bytes: %d (%.1f MB)' % (cnt, tot, tot / 1048576))

print('== recent mtimes (7d, excl node_modules/.git/out/dist/build) ==')
now = time.time()
recent = []
for r, d, f in os.walk(CS):
    rel = os.path.relpath(r, CS).replace('\\', '/')
    if any(s in ('node_modules', '.git', 'out', 'dist', 'build') for s in rel.split('/')):
        d[:] = []
        continue
    for fn in f:
        p = os.path.join(r, fn)
        try:
            m = os.path.getmtime(p)
            if now - m < 7 * 86400:
                recent.append((time.strftime('%m-%d %H:%M', time.localtime(m)), rel + '/' + fn))
        except Exception:
            pass
print('recent count:', len(recent))
for x in sorted(recent)[-25:]:
    print('  ', x)

print('== refs to cherry-studio/ (non-v1.9) in root scripts ==')
for t in ['start_dev.py', 'run_pnpm.py', 'bridge_guardian.py']:
    p = os.path.join(BASE, t)
    if os.path.isfile(p):
        txt = open(p, encoding='utf-8', errors='replace').read()
        hits = [i + 1 for i, l in enumerate(txt.splitlines())
                if re.search(r'cherry-studio(?!-v1\.9)', l)]
        print(t, 'hits lines:', hits[:10])
    else:
        print(t, 'missing')
print('PRECHECK DONE')
