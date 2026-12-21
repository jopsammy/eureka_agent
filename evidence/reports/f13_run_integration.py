# -*- coding: utf-8 -*-
"""f13: pytest tests/integration 基线复跑（subprocess 落盘，规避 PowerShell 管道吞输出）"""
import subprocess
import io
import sys

OUT = r'd:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B0\12_baseline_integration.txt'

r = subprocess.run(
    [sys.executable, '-m', 'pytest', 'tests/integration', '-q', '--no-header', '--tb=short', '-rfE'],
    cwd=r'd:\eureka_agent', capture_output=True, text=True,
    encoding='utf-8', errors='replace', timeout=1800)
text = (r.stdout or '') + '\n[stderr]\n' + (r.stderr or '')
io.open(OUT, 'w', encoding='utf-8').write(text)
print('exit=', r.returncode)
lines = [l for l in text.splitlines() if l.strip()]
print('\n'.join(lines[-30:]))
