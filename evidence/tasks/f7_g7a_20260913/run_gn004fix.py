# -*- coding: utf-8 -*-
"""run_gn004fix.py——G-7a 首轮 GN-004 阻断后的修正复跑（2026-09-13）。

覆盖：
1. GN-004 复现用例隔离复跑：idePanelIpc.test.ts -t "reveal opened"（修正前红 / 修正后须绿）
2. 新增惰性首访问回归：idePanelLazyHost.test.ts
3. cherry main 全量（含新增用例；零劣化核验）
4. integration（缺陷修复后仍 12 passed）

用法：python run_gn004fix.py
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
CHERRY = os.path.join(REPO_ROOT, 'cherry-studio-v1.9')
PNPM = 'pnpm.cmd'
LOG = os.path.join(HERE, 'suites_gn004fix.log')

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def run(tag, args, cwd, mode='w'):
    t0 = time.time()
    print(f'[GN004FIX] RUN {tag}: {" ".join(args)}', flush=True)
    env = dict(os.environ)
    env['PYTHONPATH'] = os.path.join(REPO_ROOT, 'modules')
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=env)
    out = (f"# {tag}: {' '.join(args)}\n# cwd={cwd}\n# exit={p.returncode} "
           f"elapsed={round(time.time() - t0, 1)}s\n" + (p.stdout or '') + (p.stderr or ''))
    with open(LOG, mode, encoding='utf-8') as f:
        f.write(out + '\n')
    print(f'[GN004FIX] DONE {tag} exit={p.returncode} elapsed={round(time.time() - t0, 1)}s', flush=True)
    for l in out.splitlines():
        if 'Test Files' in l or 'Tests ' in l or 'passed' in l and 'failed' in l:
            print(f'    {l.strip()}', flush=True)
    return p.returncode


def main():
    codes = {}
    codes['isolated_reveal'] = run(
        'isolated.reveal',
        [PNPM, 'vitest', 'run', '--project', 'main',
         'src/main/services/idepanel/__tests__/idePanelIpc.test.ts', '-t', 'reveal opened'],
        CHERRY, 'w')
    codes['isolated_lazy'] = run(
        'isolated.lazy',
        [PNPM, 'vitest', 'run', '--project', 'main',
         'src/main/services/idepanel/__tests__/idePanelLazyHost.test.ts'],
        CHERRY, 'a')
    codes['main_full'] = run('main.full', [PNPM, 'vitest', 'run', '--project', 'main'], CHERRY, 'a')
    codes['integration'] = run('integration', [sys.executable, '-m', 'pytest', 'tests/integration', '-q'],
                               REPO_ROOT, 'a')
    print(f'[GN004FIX] SUMMARY {codes}', flush=True)
    import json
    with open(os.path.join(HERE, 'gn004fix_codes.json'), 'w', encoding='utf-8') as f:
        json.dump(codes, f, ensure_ascii=False, indent=2)
    return 0 if all(c == 0 for c in codes.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
