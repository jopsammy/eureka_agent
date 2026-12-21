import io, sys
sys.stdout.reconfigure(encoding='utf-8')
p = r'test_reports/f27/r5/live_after_terminate.txt'
lines = io.open(p, encoding='utf-8').read().splitlines()
for i, l in enumerate(lines):
    if '人类备注' in l or 'reasonCode' in l or 'task' in l.lower() or '终止' in l or '父' in l:
        print(f'{i}: {l[:500]}')
