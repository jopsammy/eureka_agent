# -*- coding: utf-8 -*-
"""T6-A 删后核验（只读）。输出 test_reports/f31/t6/post_delete_records.txt。"""
import os
import subprocess
import time

BASE = r'D:/eureka_agent'
CS = BASE + '/cherry-studio'
V19 = BASE + '/cherry-studio-v1.9'
OUT = BASE + '/test_reports/f31/t6'

lines = []


def w(s=''):
    lines.append(s)


def git(repo, *args):
    try:
        r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=60)
        return (r.stdout or '').strip()
    except Exception as e:
        return 'ERR: %s' % e


w('== T6-A 删后核验（%s） ==' % time.strftime('%Y-%m-%d %H:%M:%S'))
top = sorted(os.listdir(CS))
w('residual top-level (%d): %s' % (len(top), top))
w('')
w('== git（v1.9 完整性） ==')
w('v19 status lines : %s' % len(git(V19, 'status', '--porcelain').splitlines()))
w('v19 HEAD         : %s' % git(V19, 'rev-parse', 'HEAD'))
w('v19 log -1       : %s' % git(V19, 'log', '-1', '--format=%h %ad %s', '--date=short'))
w('worktree list    : %s' % git(CS, 'worktree', 'list').replace('\n', ' || '))
w('cs HEAD via .git : %s' % git(CS, 'rev-parse', 'HEAD'))
cs_del = len(git(CS, 'status', '--porcelain', '-uno').splitlines())
w('cs status lines (仅 tracked 变化，预计=全部已删文件数): %s' % cs_del)
w('')
tot = 0
cnt = 0
for r, d, f in os.walk(CS + '/.git'):
    for fn in f:
        try:
            tot += os.path.getsize(os.path.join(r, fn))
            cnt += 1
        except Exception:
            pass
w('.git size now    : %d B (%.1f MB), files=%d' % (tot, tot / 1048576, cnt))
w('.git exists      : %s' % os.path.isdir(CS + '/.git'))
w('v19 .git pointer : %s' % open(V19 + '/.git', encoding='utf-8', errors='replace').read().strip())

txt = '\n'.join(lines) + '\n'
open(OUT + '/post_delete_records.txt', 'w', encoding='utf-8').write(txt)
print(txt)
