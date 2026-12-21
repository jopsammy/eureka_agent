# -*- coding: utf-8 -*-
"""D2 静态复算 runner（S3/S4/S5 经 run_pnpm.py；输出存 test_reports/f31/d2/static_S*.txt）。
用法：python run_static.py S3|S4|S5"""
import subprocess
import sys
import time

BASE = r'D:/eureka_agent'
OUT = BASE + '/test_reports/f31/d2'

STEPS = {
    'S3': ['typecheck:web'],
    'S4': ['test:renderer', '--',
           'src/renderer/src/services/__tests__/ConfigSeedService.f21r4b.test.ts',
           'src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx',
           'src/renderer/src/pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx'],
    'S5': ['i18n:check'],
}

name = sys.argv[1]
cmd = ['python', BASE + '/run_pnpm.py'] + STEPS[name]
t = time.time()
r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                   timeout=330, creationflags=0x08000000)
out = (r.stdout or '') + (r.stderr or '')
fn = '%s/static_%s.txt' % (OUT, name)
open(fn, 'w', encoding='utf-8').write(
    'CMD=%s\nELAPSED=%.1fs\nEXIT=%s\n---tail---\n%s\n' %
    (' '.join(cmd), time.time() - t, r.returncode, '\n'.join(out.splitlines()[-80:])))
print('CMD', ' '.join(cmd))
print('ELAPSED %.1fs EXIT=%s' % (time.time() - t, r.returncode))
print('\n'.join(out.splitlines()[-25:]))
sys.exit(0 if r.returncode == 0 else 1)
