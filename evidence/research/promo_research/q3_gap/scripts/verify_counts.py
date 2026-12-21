# -*- coding: utf-8 -*-
"""Independent recount of [V] occurrences / files (read-only) to cross-check baseline."""
import glob, os, json

OUT = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\verify_counts.json'
BASES = {
    'trae_specs': r'D:\eureka_agent\.trae\specs',
    'eureka_specs': r'D:\eureka_agent\.eureka\specs',
}
res = {}
for name, base in BASES.items():
    files = glob.glob(base + r'\**\*.md', recursive=True)
    occ = 0
    hit = 0
    spec_occ = 0
    spec_files = 0
    for f in files:
        t = open(f, encoding='utf-8', errors='replace').read()
        c = t.count('[V]')
        occ += c
        if c:
            hit += 1
        if os.path.basename(f) == 'spec.md':
            spec_files += 1
            spec_occ += c
    res[name] = {'md_files': len(files), 'V_occurrences': occ, 'files_with_V': hit,
                 'spec_md_files': spec_files, 'spec_md_V_occurrences': spec_occ}
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
