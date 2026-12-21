# -*- coding: utf-8 -*-
"""S4b：仅跑 3 个 seed 回归测试文件（vitest 直接过滤；全量输出留档）。"""
import subprocess
import sys
import time

BASE = r'D:/eureka_agent'
OUT = BASE + '/test_reports/f31/d2'

files = [
    'src/renderer/src/services/__tests__/ConfigSeedService.f21r4b.test.ts',
    'src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx',
    'src/renderer/src/pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx',
]
cmd = ['python', BASE + '/run_pnpm.py', 'exec', 'vitest', 'run', '--project', 'renderer'] + files
t = time.time()
r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                   timeout=300, creationflags=0x08000000)
out = (r.stdout or '') + (r.stderr or '')
fn = OUT + '/static_S4b.txt'
open(fn, 'w', encoding='utf-8').write(
    'CMD=%s\nELAPSED=%.1fs\nEXIT=%s\n===FULL===\n%s\n' % (' '.join(cmd), time.time() - t, r.returncode, out))
print('CMD', ' '.join(cmd))
print('ELAPSED %.1fs EXIT=%s' % (time.time() - t, r.returncode))
# 只打印结果摘要行（避免编码问题）
for line in out.splitlines():
    s = line.strip()
    if any(k in s for k in ('Test Files', 'Tests ', 'FAIL', 'PASS', 'Duration')):
        try:
            print(s[:200])
        except Exception:
            pass
sys.exit(0 if r.returncode == 0 else 1)
