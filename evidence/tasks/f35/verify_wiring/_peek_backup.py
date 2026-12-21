import os
d = r'D:\eureka_agent\test_reports\f35\w4p4_debug\backup'
for f in os.listdir(d):
    p = os.path.join(d, f)
    lines = open(p, encoding='utf-8', errors='replace').read().splitlines()
    print('===', f, os.path.getsize(p), 'lines', len(lines))
    for l in lines[:8]:
        print('   ', l)
    # show a distinguishing token
    txt = '\n'.join(lines)
    print('    has_soundscape_slice:', 'soundscape' in txt, '| has_createMigrate:', 'createMigrate' in txt)
