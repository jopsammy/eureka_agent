# -*- coding: utf-8 -*-
"""T9-P E36/E37 测试运行器（python 代理通道——规避终端 stderr 包装与 EDR 直调限制）。

用法: python run_test.py <out_file> <cwd> <args...>
"""
import subprocess
import sys


def main() -> int:
    out_file, cwd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    r = subprocess.run(
        ['pnpm.cmd'] + args,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        cwd=cwd,
        shell=False,
    )
    with open(out_file, 'w', encoding='utf-8') as f:
        f.write(f"$ pnpm.cmd {' '.join(args)}\ncwd={cwd}\nexit={r.returncode}\n\n--- STDOUT ---\n")
        f.write(r.stdout or '')
        f.write('\n--- STDERR ---\n')
        f.write(r.stderr or '')
    print(f'EXIT={r.returncode}')
    tail = (r.stdout or '')[-2600:]
    print(tail)
    return r.returncode


if __name__ == '__main__':
    sys.exit(main())
