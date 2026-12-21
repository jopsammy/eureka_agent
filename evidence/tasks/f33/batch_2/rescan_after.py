# -*- coding: utf-8 -*-
"""f33 batch_2 post-delete residual scan (targeted, bounded)."""
import re
from pathlib import Path

C = Path(r'D:\eureka_agent\cherry-studio-v1.9')
PAT = re.compile(r'skills:sync|skills:check|\.agents/skills|\.claude/skills|public-skills')

TARGET_FILES = [
    C / 'package.json', C / 'CLAUDE.md', C / '.gitignore',
    C / '.github/workflows/ci.yml', C / '.github/workflows/prepare-release.yml',
    C / '.github/pull_request_template.md',
]
TARGET_DIRS = [
    C / 'scripts', C / '.github',
]
ROOT_GLOBS = ['*.md', '*.yml', '*.json', '*.yaml']

hits = []
def scan_file(p):
    try:
        t = p.read_text(encoding='utf-8')
    except Exception:
        return
    for i, l in enumerate(t.split('\n'), 1):
        if PAT.search(l):
            hits.append('%s:%d %s' % (p, i, l.strip()[:110]))

for p in TARGET_FILES:
    scan_file(p)
for d in TARGET_DIRS:
    for p in sorted(d.rglob('*')):
        if p.is_file() and p.stat().st_size < 400_000:
            scan_file(p)
for g in ROOT_GLOBS:
    for p in C.glob(g):
        scan_file(p)

print('residual_hits=%d' % len(hits))
for h in hits:
    print('HIT', h)
