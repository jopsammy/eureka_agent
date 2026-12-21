# -*- coding: utf-8 -*-
"""T6-A 删前记录（只读）。输出 test_reports/f31/t6/pre_delete_records.txt。"""
import os
import subprocess
import time

BASE = r'D:/eureka_agent'
CS = BASE + '/cherry-studio'
V19 = BASE + '/cherry-studio-v1.9'
OUT = BASE + '/test_reports/f31/t6'
os.makedirs(OUT, exist_ok=True)

lines = []


def w(s=''):
    lines.append(s)


t0 = time.time()
top = sorted(os.listdir(CS))
w('== T6-A 删前记录（%s） ==' % time.strftime('%Y-%m-%d %H:%M:%S'))
w('top-level items: %d' % len(top))


def dirsize(p, cap):
    tot = 0
    cnt = 0
    t = time.time()
    for r, d, f in os.walk(p):
        if time.time() - t > cap:
            return tot, cnt, True
        for fn in f:
            try:
                tot += os.path.getsize(os.path.join(r, fn))
                cnt += 1
            except Exception:
                pass
    return tot, cnt, False


rc = {}
for it in top:
    p = os.path.join(CS, it)
    if os.path.isfile(p):
        rc[it] = (os.path.getsize(p), 1, False)
    else:
        rc[it] = dirsize(p, 30 if it == '.git' else 12)
for it in top:
    tot, cnt, capped = rc[it]
    w('%-28s %12d B  files=%-6d %s' % (it, tot, cnt, 'CAP' if capped else ''))


def git(repo, *args):
    try:
        r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=30)
        return (r.stdout or '').strip()
    except Exception as e:
        return 'ERR: %s' % e


w('')
w('== git ==')
w('cs  status lines : %s' % len(git(CS, 'status', '--porcelain').splitlines()))
w('v19 status lines : %s' % len(git(V19, 'status', '--porcelain').splitlines()))
w('v19 HEAD         : %s' % git(V19, 'rev-parse', 'HEAD'))
w('v19 log -1       : %s' % git(V19, 'log', '-1', '--format=%h %ad %s', '--date=short'))
w('worktree list    : %s' % git(CS, 'worktree', 'list').replace('\n', ' || '))
w('.git dir exists  : %s' % os.path.isdir(CS + '/.git'))
w('v19 .git pointer : %s' % open(V19 + '/.git', encoding='utf-8', errors='replace').read().strip())

txt = '\n'.join(lines) + '\n'
open(OUT + '/pre_delete_records.txt', 'w', encoding='utf-8').write(txt)
print(txt)
print('elapsed %.1fs' % (time.time() - t0))
