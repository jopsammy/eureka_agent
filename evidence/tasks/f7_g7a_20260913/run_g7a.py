# -*- coding: utf-8 -*-
"""run_g7a.py——F7 G-7a 机械回归编排器（2026-09-13 启动，人类批准恢复）。

职责（串行，避免并发致已知 60ms 窗口 flake，保「零劣化」可比性）：
- 四套件：modules(pytest) / integration(pytest) / main(vitest) / renderer(vitest)
- s0402 适用层：renderer-browser(playwright chromium)
- 模块8：vitest 全量
- 模块9：build → typecheck → vitest 全量

原文 UTF-8 落盘 test_reports/f7_g7a_20260913/，逐个 EXIT 码对账。

用法：python run_g7a.py [suite ...]  缺省=全跑
suite ∈ modules integration main renderer browser module8 module9
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
MODULES_DIR = os.path.join(REPO_ROOT, 'modules')
MODULE8 = os.path.join(MODULES_DIR, '模块8_IDE协同面')
MODULE9 = os.path.join(MODULES_DIR, '模块9_IDE监视宿主')
CHERRY = os.path.join(REPO_ROOT, 'cherry-studio-v1.9')
PNPM = 'pnpm.cmd'

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def _env():
    e = dict(os.environ)
    e['PYTHONPATH'] = MODULES_DIR
    e['PYTHONIOENCODING'] = 'utf-8'
    return e


def run(tag, args, cwd, log, mode='w', env=None):
    t0 = time.time()
    print(f'[G7A] RUN {tag}: {" ".join(args)} (cwd={cwd})', flush=True)
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=env, shell=False)
    out = (f"# {tag}: {' '.join(args)}\n# cwd={cwd}\n# exit={p.returncode} "
           f"elapsed={round(time.time() - t0, 1)}s\n" + (p.stdout or '') + (p.stderr or ''))
    with open(log, mode, encoding='utf-8') as f:
        f.write(out + '\n')
    summary = [l for l in out.splitlines()
               if ('Test Files' in l or 'Tests ' in l or 'error TS' in l
                   or 'built in' in l or 'passed' in l and 'failed' in l
                   or 'failed' in l and 'passed' in l)]
    print(f'[G7A] DONE {tag} exit={p.returncode} elapsed={round(time.time() - t0, 1)}s', flush=True)
    for l in summary[-12:]:
        print(f'    {l.strip()}', flush=True)
    return p.returncode


def main():
    suites = sys.argv[1:] or ['modules', 'integration', 'main', 'renderer',
                              'browser', 'module8', 'module9']
    codes = {}
    py = sys.executable
    log4 = os.path.join(HERE, os.environ.get('G7A_LOG', 'suites.log'))

    if 'modules' in suites:
        codes['modules'] = run('four.modules', [py, '-m', 'pytest', 'modules', '-q'],
                               REPO_ROOT, log4, mode='w', env=_env())
    if 'integration' in suites:
        codes['integration'] = run('four.integration', [py, '-m', 'pytest', 'tests/integration', '-q'],
                                   REPO_ROOT, log4, mode='a', env=_env())
    if 'main' in suites:
        codes['main'] = run('four.main', [PNPM, 'vitest', 'run', '--project', 'main'],
                            CHERRY, log4, mode='a', env=_env())
    if 'renderer' in suites:
        codes['renderer'] = run('four.renderer', [PNPM, 'vitest', 'run', '--project', 'renderer'],
                                CHERRY, log4, mode='a', env=_env())
    if 'browser' in suites:
        codes['browser'] = run('s0402.browser', [PNPM, 'vitest', 'run', '--project', 'renderer-browser'],
                               CHERRY, log4, mode='a', env=_env())
    if 'module8' in suites:
        codes['module8'] = run('module8.vitest', [PNPM, 'vitest', 'run'],
                               MODULE8, log4, mode='a', env=_env())
    if 'module9' in suites:
        codes['module9.build'] = run('module9.build', [PNPM, 'build'], MODULE9, log4, mode='a', env=_env())
        codes['module9.typecheck'] = run('module9.typecheck', [PNPM, 'typecheck'], MODULE9, log4, mode='a', env=_env())
        codes['module9.vitest'] = run('module9.vitest', [PNPM, 'vitest', 'run'], MODULE9, log4, mode='a', env=_env())

    print(f'[G7A] SUMMARY {codes}', flush=True)
    with open(os.path.join(HERE, 'summary_codes.json'), 'w', encoding='utf-8') as f:
        import json
        json.dump(codes, f, ensure_ascii=False, indent=2)
    return 0 if all(c == 0 for c in codes.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
