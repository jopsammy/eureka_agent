# -*- coding: utf-8 -*-
"""run_g0g5.py——G-6b Task 6b 的 G0-G5 断言集复跑编排器（UTF-8 落盘，免 PowerShell 重定向编码坑）。

职责：
- 模块9：build → typecheck → vitest run（全量 32 files，含依赖 DAG/契约/双形态/打点零侵入断言）
- cherry：vitest run src/main/services/idepanel/__tests__（既有 18 files 零劣化）
- 原文 UTF-8 落盘 + 汇总打印（EXIT 码逐个对账）

用法（任意目录）：python run_g0g5.py
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
MODULE9 = os.path.join(REPO_ROOT, 'modules', '模块9_IDE监视宿主')
CHERRY = os.path.join(REPO_ROOT, 'cherry-studio-v1.9')
PNPM = 'pnpm.cmd'

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def run(tag, args, cwd, log, mode='w'):
    t0 = time.time()
    print(f'[G0G5] RUN {tag}: {" ".join(args)} (cwd={cwd})', flush=True)
    p = subprocess.run([PNPM] + args, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    out = f"# {tag}: {' '.join(args)}\n# exit={p.returncode} elapsed={round(time.time() - t0, 1)}s\n" + (p.stdout or '') + (p.stderr or '')
    with open(log, mode, encoding='utf-8') as f:
        f.write(out + '\n')
    summary = [l for l in out.splitlines() if ('Test Files' in l or 'Tests ' in l or 'error TS' in l or 'built in' in l)]
    print(f'[G0G5] DONE {tag} exit={p.returncode} elapsed={round(time.time() - t0, 1)}s', flush=True)
    for l in summary:
        print(f'    {l.strip()}', flush=True)
    return p.returncode


def main():
    # 用法：python run_g0g5.py [module9|cherry]（缺省两档全跑）
    only = sys.argv[1] if len(sys.argv) > 1 else None
    codes = {}
    if only in (None, 'module9'):
        log = os.path.join(HERE, 'g0g5_module9.log')
        codes['module9.build'] = run('module9.build', ['build'], MODULE9, log, mode='w')
        codes['module9.typecheck'] = run('module9.typecheck', ['typecheck'], MODULE9, log, mode='a')
        codes['module9.vitest'] = run('module9.vitest', ['vitest', 'run'], MODULE9, log, mode='a')
    if only in (None, 'cherry'):
        codes['cherry.idepanel.vitest'] = run(
            'cherry.idepanel.vitest', ['vitest', 'run', 'src/main/services/idepanel/__tests__'],
            CHERRY, os.path.join(HERE, 'g0g5_cherry.log'))
    print(f'[G0G5] SUMMARY {codes}', flush=True)
    return 0 if all(c == 0 for c in codes.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
