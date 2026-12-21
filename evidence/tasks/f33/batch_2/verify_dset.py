# -*- coding: utf-8 -*-
"""f33 batch_2 (v2): verify current D-set == intended 98-file set (BOM-safe)."""
import subprocess
from pathlib import Path

C = r'D:\eureka_agent\cherry-studio-v1.9'
man = Path(r'D:\eureka_agent\test_reports\f33\batch_2\pre_delete_manifest_md5.txt').read_text(encoding='utf-8-sig')
intended = set()
for line in man.split('\n'):
    if '|' in line:
        intended.add(line.split('|')[0].strip().replace('\\', '/'))

out = subprocess.run(['git', '-C', C, 'status', '--porcelain'],
                     capture_output=True, text=True, encoding='utf-8').stdout
cur = set()
for line in out.split('\n'):
    if line.startswith(' D'):
        cur.add(line[3:].strip().strip('"'))

scope = ('.agents/skills/', '.claude/skills/', 'scripts/skills-')
scoped = {p for p in cur if p.startswith(scope)}
other = sorted(p for p in cur if not p.startswith(scope))

print('intended=%d scoped_current=%d equal=%s' % (len(intended), len(scoped), scoped == intended))
print('extra:', sorted(scoped - intended)[:5])
print('missing:', sorted(intended - scoped)[:5])
print('out-of-scope D count=%d' % len(other))
