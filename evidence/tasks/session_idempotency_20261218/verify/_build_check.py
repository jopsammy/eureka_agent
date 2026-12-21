import os
import sys
import datetime
import hashlib

sys.stdout.reconfigure(encoding='utf-8')

# Cherry out
p = r'D:\eureka_agent\cherry-studio-v1.9\out\main\index.js'
st = os.stat(p)
b = open(p, 'rb').read()
print('CHERRY_OUT', p)
print(' size', st.st_size)
print(' mtime', datetime.datetime.fromtimestamp(st.st_mtime).isoformat(), 'ns', st.st_mtime_ns)
print(' sha256', hashlib.sha256(b).hexdigest())
for m in [b'kernelMirrorCherryId', b'findLiveRootSessionByKernelId', b'self-iteration-', b'listKnownRootSessionIds', b'preserveDirectoryDisplayName', b'workspaceRoot']:
    print(' marker', m.decode(), b.count(m))

base = r'D:\eureka_agent\cherry-studio-v1.9\src'
latest = None
for root, ds, fs in os.walk(base):
    if os.sep + '__tests__' + os.sep in root + os.sep:
        continue
    for f in fs:
        if f.endswith(('.ts', '.tsx')):
            fp = os.path.join(root, f)
            s = os.stat(fp)
            if latest is None or s.st_mtime_ns > latest[1]:
                latest = (fp, s.st_mtime_ns)
print('CHERRY_SRC_LATEST_NON_TEST', latest[0], datetime.datetime.fromtimestamp(latest[1] / 1e9).isoformat())
print(' CHERRY_OUT_NEWER_THAN_SRC', st.st_mtime_ns > latest[1])

bk = r'D:\eureka_agent\test_reports\session_idempotency_20261218\evidence\out_backup_pre_unify'
print('BACKUP_EXISTS', os.path.isdir(bk), 'main_index', os.path.exists(os.path.join(bk, 'main', 'index.js')))
tot = 0
n = 0
for root, ds, fs in os.walk(bk):
    for f in fs:
        tot += os.stat(os.path.join(root, f)).st_size
        n += 1
print(' BACKUP_FILES', n, 'BACKUP_BYTES', tot)

# TUI exe
exe = r'D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe'
st2 = os.stat(exe)
print('TUI_EXE', exe)
print(' size', st2.st_size)
print(' mtime', datetime.datetime.fromtimestamp(st2.st_mtime).isoformat(), 'ns', st2.st_mtime_ns)
src = r'D:\eureka_agent\modules\模块16_TUI终端面\src'
latest2 = None
for root, ds, fs in os.walk(src):
    for f in fs:
        if f.endswith('.rs'):
            fp = os.path.join(root, f)
            s = os.stat(fp)
            if latest2 is None or s.st_mtime_ns > latest2[1]:
                latest2 = (fp, s.st_mtime_ns)
print('TUI_SRC_LATEST_RS', latest2[0], datetime.datetime.fromtimestamp(latest2[1] / 1e9).isoformat(), 'ns', latest2[1])
print(' TUI_EXE_NEWER_THAN_SRC', st2.st_mtime_ns > latest2[1])

tlog = r'D:\eureka_agent\test_reports\session_idempotency_20261218\evidence\tui_build.log'
t = open(tlog, encoding='utf-8', errors='replace').read()
print('TUI_BUILD_LOG finished_release', 'Finished `release` profile' in t, 'error_token_count', t.lower().count('error['), t.lower().count('error:'))
