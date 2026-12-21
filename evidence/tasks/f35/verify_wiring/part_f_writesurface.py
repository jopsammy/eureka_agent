"""Independent write-surface check: enumerate cherry src files touched on 2026-11-09, diff backups, scan protected mtimes."""
import os, sys, time, difflib
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROOT = r'D:\eureka_agent'
CHERRY = os.path.join(ROOT, 'cherry-studio-v1.9')
BK = os.path.join(ROOT, 'test_reports', 'f35', 'w4p4_debug', 'backup')

pairs = {
    'settings.ts.orig': r'src/renderer/src/store/settings.ts',
    'soundscape-index.ts.orig': r'src/renderer/src/services/soundscape/index.ts',
    'index.ts.orig': r'src/renderer/src/store/index.ts',
    'migrate.ts.orig': r'src/renderer/src/store/migrate.ts',
}
print('=== DIFF backup.orig vs live ===')
for bkn, rel in pairs.items():
    bp = os.path.join(BK, bkn)
    lp = os.path.join(CHERRY, rel)
    a = open(bp, encoding='utf-8', errors='replace').read().splitlines()
    b = open(lp, encoding='utf-8', errors='replace').read().splitlines()
    diff = list(difflib.unified_diff(a, b, fromfile='ORIG', tofile='LIVE', lineterm='', n=0))
    added = [l for l in diff if l.startswith('+') and not l.startswith('+++')]
    removed = [l for l in diff if l.startswith('-') and not l.startswith('---')]
    print('\n--- %-26s -> %-55s +%d/-%d' % (bkn, rel, len(added), len(removed)))
    for l in removed[:25]:
        print('   ', l)
    for l in added[:35]:
        print('   ', l)

# enumerate all cherry src files with mtime on 2026-11-09
print('\n=== cherry src files with mtime on 2026-11-09 (potential touched set) ===')
touched = []
for r, ds, fs in os.walk(os.path.join(CHERRY, 'src')):
    ds[:] = [d for d in ds if d not in ('node_modules', '__pycache__')]
    for f in fs:
        p = os.path.join(r, f)
        try:
            m = time.localtime(os.path.getmtime(p))
        except OSError:
            continue
        if m.tm_year == 2026 and m.tm_mon == 11 and m.tm_mday == 9:
            touched.append((time.strftime('%H:%M:%S', m), os.path.relpath(p, CHERRY)))
for t, rel in sorted(touched):
    print(t, rel)
print('total touched on 11-09:', len(touched))

# protected mtime scan
def newest(root):
    best = (0, None)
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d not in ('node_modules', '.git', '__pycache__')]
        for f in fs:
            p = os.path.join(r, f)
            try:
                m = os.path.getmtime(p)
            except OSError:
                continue
            if m > best[0]:
                best = (m, p)
    return best

print('\n=== PROTECTED PATH newest mtime ===')
for name, p in {
    'public/': os.path.join(ROOT, 'public'),
    'modules/模块0_核适配层': os.path.join(ROOT, 'modules', '模块0_核适配层'),
    'modules/模块15/assets/audio': os.path.join(ROOT, 'modules', '模块15_音景资产', 'assets', 'audio'),
    'opencode/': os.path.join(ROOT, 'opencode'),
}.items():
    m, f = newest(p)
    print('%-38s %s  %s' % (name, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(m)), f))
for name, p in {'current-note.md': os.path.join(ROOT, 'current-note.md')}.items():
    print('%-38s %s' % (name, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(p)))))
