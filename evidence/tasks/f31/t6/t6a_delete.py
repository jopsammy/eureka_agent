# -*- coding: utf-8 -*-
"""T6-A 删除执行（保留 .git）。用法：python t6a_delete.py node_modules|rest|item <name>
「先列后删」：每次运行打印逐项结果；幂等（可重跑）。"""
import os
import shutil
import subprocess
import sys
import time

CS = r'D:/eureka_agent/cherry-studio'
assert os.path.isdir(CS + '/.git'), 'REFUSE: .git missing'


def rm(path):
    t = time.time()
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            subprocess.run(['cmd', '/c', 'rmdir', '/s', '/q', path],
                           capture_output=True, timeout=150)
            if os.path.exists(path):
                shutil.rmtree(path, ignore_errors=True)
        else:
            os.remove(path)
    except Exception as e:
        print('ERR  %s  %s' % (os.path.basename(path), str(e)[:100]), flush=True)
    return (not os.path.exists(path)), time.time() - t


mode = sys.argv[1] if len(sys.argv) > 1 else 'rest'
top = sorted(os.listdir(CS))
if mode == 'item':
    targets = [sys.argv[2]]
elif mode == 'node_modules':
    targets = ['node_modules'] if 'node_modules' in top else []
else:
    targets = [t for t in top if t != '.git']

print('mode=%s targets=%d (of %d top items)' % (mode, len(targets), len(top)), flush=True)
ok = 0
for it in targets:
    if it == '.git':
        print('SKIP .git', flush=True)
        continue
    gone, dt = rm(os.path.join(CS, it))
    print('%s %-30s %.1fs' % ('OK  ' if gone else 'FAIL', it, dt), flush=True)
    ok += 1 if gone else 0
print('done: %d/%d removed' % (ok, len(targets)))
