import os, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'D:\eureka_agent'

# 1) data-node / DECISION_SHEET anywhere
print('=== DECISION_SHEET ===')
found = False
for r, ds, fs in os.walk(ROOT):
    ds[:] = [d for d in ds if d not in ('node_modules', '.git', '__pycache__', '.venv', 'dist')]
    for f in fs:
        if 'DECISION_SHEET' in f or 'DECISION_SHEET'.lower() in f.lower():
            p = os.path.join(r, f); found = True
            print(time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(p))), os.path.relpath(p, ROOT))
print('none' if not found else '')

# 2) REVIEW files under audio
print('\n=== REVIEW/notices under audio ===')
aud = os.path.join(ROOT, 'modules', '模块15_音景资产', 'assets', 'audio')
for r, ds, fs in os.walk(aud):
    for f in fs:
        if 'REVIEW' in f.upper() or f.endswith('.md'):
            p = os.path.join(r, f)
            print(time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(p))), os.path.relpath(p, aud))

# 3) module0 source/bridge files touched on 11-09 during wiring window (11:55-12:00)
print('\n=== module0 files touched 11-09 between 11:55 and 12:10 ===')
m0 = os.path.join(ROOT, 'modules', '模块0_核适配层')
hits = []
for r, ds, fs in os.walk(m0):
    ds[:] = [d for d in ds if d not in ('node_modules', '__pycache__')]
    for f in fs:
        p = os.path.join(r, f)
        try:
            m = time.localtime(os.path.getmtime(p))
        except OSError:
            continue
        if m.tm_year == 2026 and m.tm_mon == 11 and m.tm_mday == 9:
            hhmmss = m.tm_hour * 3600 + m.tm_min * 60 + m.tm_sec
            if 11*3600+55*60 <= hhmmss <= 12*3600+10*60:
                hits.append((time.strftime('%H:%M:%S', m), os.path.relpath(p, m0)))
for t, rel in sorted(hits):
    print(t, rel)
print('none' if not hits else '')

# 4) assert wiring-touched set (11:55-12:05 on 11-09) within allowed surface
print('\n=== wiring window touched set (11:55-12:05) ===')
CHERRY = os.path.join(ROOT, 'cherry-studio-v1.9', 'src')
allowed_prefixes = [
    'renderer/src/services/soundscape/',
    'renderer/src/store/index.ts',
    'renderer/src/store/migrate.ts',
]
violations = []
window = []
for r, ds, fs in os.walk(CHERRY):
    ds[:] = [d for d in ds if d not in ('node_modules', '__pycache__')]
    for f in fs:
        p = os.path.join(r, f)
        try:
            m = time.localtime(os.path.getmtime(p))
        except OSError:
            continue
        if m.tm_year == 2026 and m.tm_mon == 11 and m.tm_mday == 9:
            hhmmss = m.tm_hour*3600 + m.tm_min*60 + m.tm_sec
            if 11*3600+55*60 <= hhmmss <= 12*3600+5*60:
                rel = os.path.relpath(p, os.path.join(ROOT, 'cherry-studio-v1.9'))
                srcrel = os.path.relpath(p, CHERRY).replace('\\','/')
                window.append((time.strftime('%H:%M:%S', m), rel))
                if not any(srcrel.startswith(pref) for pref in allowed_prefixes):
                    violations.append(rel)
for t, rel in sorted(window):
    print(t, rel)
print('violations outside f35 surface:', violations if violations else 'NONE')
