# -*- coding: utf-8 -*-
"""run_gate.py——F7 G-7a 的 s0402 三重闸门（适用部分）证据落盘（后置修复态）。

口径（承 T15 先例，本工程 UI 载体 = cherry renderer + 模块8 IDE 面板，非 Streamlit）：
- Test1 定向单测：module9（build/typecheck/vitest 全量，F7 核心）+ cherry main 定向 idepanel
- Test2 渲染层全量回归：vitest project=renderer（jsdom）
- Test3 浏览器/Mock 回归：vitest project=renderer-browser（playwright chromium 真渲染）
顺序 Test1 → Test2 → Test3 不跳关；原文 UTF-8 落盘本目录。

用法：python run_gate.py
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
    print(f'[GATE] RUN {tag}: {" ".join(args)}', flush=True)
    p = subprocess.run([PNPM] + args, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    out = (f"# {tag}: {' '.join(args)}\n# cwd={cwd}\n# exit={p.returncode} "
           f"elapsed={round(time.time() - t0, 1)}s\n" + (p.stdout or '') + (p.stderr or ''))
    with open(log, mode, encoding='utf-8') as f:
        f.write(out + '\n')
    print(f'[GATE] DONE {tag} exit={p.returncode} elapsed={round(time.time() - t0, 1)}s', flush=True)
    for l in out.splitlines():
        if 'Test Files' in l or 'Tests ' in l or 'built in' in l or 'error TS' in l:
            print(f'    {l.strip()}', flush=True)
    return p.returncode


def main():
    codes = {}
    codes['t1_module9.build'] = run('t1.module9.build', ['build'], MODULE9,
                                    os.path.join(HERE, 'test1_module9.log'), 'w')
    codes['t1_module9.typecheck'] = run('t1.module9.typecheck', ['typecheck'], MODULE9,
                                        os.path.join(HERE, 'test1_module9.log'), 'a')
    codes['t1_module9.vitest'] = run('t1.module9.vitest', ['vitest', 'run'], MODULE9,
                                     os.path.join(HERE, 'test1_module9.log'), 'a')
    codes['t1_cherry_targeted'] = run(
        't1.cherry.targeted', ['vitest', 'run', '--project', 'main', 'src/main/services/idepanel'],
        CHERRY, os.path.join(HERE, 'test1_cherry_targeted.log'), 'w')
    codes['t2_renderer'] = run('t2.renderer', ['vitest', 'run', '--project', 'renderer'],
                               CHERRY, os.path.join(HERE, 'test2_playwright.log'), 'w')
    codes['t3_browser'] = run('t3.browser', ['vitest', 'run', '--project', 'renderer-browser'],
                              CHERRY, os.path.join(HERE, 'test3_browser_full.txt'), 'w')
    print(f'[GATE] SUMMARY {codes}', flush=True)
    import json
    with open(os.path.join(HERE, '_codes.json'), 'w', encoding='utf-8') as f:
        json.dump(codes, f, ensure_ascii=False, indent=2)
    return 0 if all(c == 0 for c in codes.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
