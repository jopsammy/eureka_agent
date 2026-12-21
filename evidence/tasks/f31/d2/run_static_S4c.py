# -*- coding: utf-8 -*-
"""S4c：3 seed 文件 vitest 全量输出留档（绕开 run_pnpm 的 tail 截断）。"""
import subprocess
import time

BASE = r'D:/eureka_agent'
OUT = BASE + '/test_reports/f31/d2'
CH = BASE + '/cherry-studio-v1.9'

files = [
    'src/renderer/src/services/__tests__/ConfigSeedService.f21r4b.test.ts',
    'src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx',
    'src/renderer/src/pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx',
]
cmd = ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'renderer'] + files
t = time.time()
r = subprocess.run(cmd, cwd=CH, capture_output=True, text=True, encoding='utf-8', errors='replace',
                   timeout=300, creationflags=0x08000000)
out = (r.stdout or '') + (r.stderr or '')
open(OUT + '/static_S4c_full.txt', 'w', encoding='utf-8').write(out)
print('ELAPSED %.1fs EXIT=%s' % (time.time() - t, r.returncode))
for line in out.splitlines():
    s = line.rstrip()
    st = s.strip()
    if ('Test Files' in st) or st.startswith('Tests ') or ('FAIL' in st and 'test' in st.lower()) or st.startswith('Duration'):
        print(st[:220])
