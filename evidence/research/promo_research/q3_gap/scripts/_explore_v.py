# -*- coding: utf-8 -*-
"""Explore [V] lines in .trae/specs/*/spec.md (read-only)."""
import glob, os, io, sys

base = r'D:\eureka_agent\.trae\specs'
specs = sorted(glob.glob(base + r'\*\spec.md'))
out = io.StringIO()
for sp in specs:
    name = os.path.basename(os.path.dirname(sp))
    lines = open(sp, encoding='utf-8', errors='replace').read().splitlines()
    hits = [(i + 1, l) for i, l in enumerate(lines) if '[V]' in l or 'V[ ]' in l]
    if not hits:
        continue
    out.write('===== %s (%d hits) =====\n' % (name, len(hits)))
    for ln, l in hits:
        out.write('L%d: %s\n' % (ln, l.strip()[:260]))
    out.write('\n')

open(r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\_v_lines.txt', 'w', encoding='utf-8').write(out.getvalue())
print('written', len(out.getvalue()), 'chars')
