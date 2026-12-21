# -*- coding: utf-8 -*-
"""run_gn004fix2.py——G-7a GN-004 修正后复验（第二轮：修正测试文件后）。"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
CHERRY = os.path.join(REPO_ROOT, 'cherry-studio-v1.9')
PNPM = 'pnpm.cmd'
LOG = os.path.join(HERE, 'suites_gn004fix2.log')

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def run(tag, args, cwd, mode='w'):
    t0 = time.time()
    print(f'[FIX2] RUN {tag}: {" ".join(args)}', flush=True)
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    out = (f"# {tag}: {' '.join(args)}\n# cwd={cwd}\n# exit={p.returncode} "
           f"elapsed={round(time.time() - t0, 1)}s\n" + (p.stdout or '') + (p.stderr or ''))
    with open(LOG, mode, encoding='utf-8') as f:
        f.write(out + '\n')
    print(f'[FIX2] DONE {tag} exit={p.returncode} elapsed={round(time.time() - t0, 1)}s', flush=True)
    for l in out.splitlines():
        if 'Test Files' in l or 'Tests ' in l or 'FAIL' in l:
            print(f'    {l.strip()}', flush=True)
    return p.returncode


def main():
    codes = {}
    codes['isolated_lazy'] = run(
        'isolated.lazy',
        [PNPM, 'vitest', 'run', '--project', 'main',
         'src/main/services/idepanel/__tests__/idePanelLazyHost.test.ts'],
        CHERRY, 'w')
    codes['main_full'] = run('main.full', [PNPM, 'vitest', 'run', '--project', 'main'], CHERRY, 'a')
    print(f'[FIX2] SUMMARY {codes}', flush=True)
    import json
    with open(os.path.join(HERE, 'gn004fix2_codes.json'), 'w', encoding='utf-8') as f:
        json.dump(codes, f, ensure_ascii=False, indent=2)
    return 0 if all(c == 0 for c in codes.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
