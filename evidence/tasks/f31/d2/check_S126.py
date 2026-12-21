# -*- coding: utf-8 -*-
"""D2 静态判据 S1/S2/S6 复核（只读）。输出 test_reports/f31/d2/static_S126.txt。"""
import os
import re
import time

BASE = r'D:/eureka_agent'
SRC = BASE + '/cherry-studio-v1.9/src/renderer/src'
OUT = BASE + '/test_reports/f31/d2'

lines = []


def w(s=''):
    lines.append(s)


w('== D2 静态复核 S1/S2/S6（%s） ==' % time.strftime('%Y-%m-%d %H:%M:%S'))

# S1: Router 不再引用引导（注释 token 已调整后应 0 行）
rt = open(SRC + '/Router.tsx', encoding='utf-8', errors='replace').read()
hits = [(i + 1, l.strip()) for i, l in enumerate(rt.splitlines())
        if re.search(r'OnboardingPage|useOnboardingState|onboardingCompleted|completeOnboarding', l)]
w('S1 Router onboarding refs: %d (expect 0)' % len(hits))
for h in hits[:5]:
    w('   %s' % (h,))

# S2: 引导目录保留
w('S2 onboarding page exists: %s (expect True)' % os.path.isfile(SRC + '/pages/onboarding/OnboardingPage.tsx'))

# S6: 引导目录外零引用 'pages/onboarding'
s6 = []
for r, d, f in os.walk(SRC):
    if 'pages' + os.sep + 'onboarding' in r:
        continue
    for fn in f:
        if not fn.endswith(('.ts', '.tsx')):
            continue
        p = os.path.join(r, fn)
        try:
            txt = open(p, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        for i, l in enumerate(txt.splitlines()):
            if 'pages/onboarding' in l:
                s6.append('%s:%d %s' % (os.path.relpath(p, SRC), i + 1, l.strip()[:90]))
w('S6 external refs to pages/onboarding: %d (expect 0)' % len(s6))
for h in s6[:10]:
    w('   %s' % h)

txt = '\n'.join(lines) + '\n'
open(OUT + '/static_S126.txt', 'w', encoding='utf-8').write(txt)
print(txt)
