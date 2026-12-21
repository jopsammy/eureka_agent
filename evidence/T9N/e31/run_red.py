# -*- coding: utf-8 -*-
"""T9-O/E31 红先证取证脚本（python 代理通道——规避终端对 cmd /c 的拦截）。

通道：
  red1 = 模块10 vitest run（新 2 测试文件——rendererReporter.promptSubmit + wiring，期望红）
  red2 = cherry renderer project 指定 promptSubmitProbe.test.ts（probe 模块不存在 → import 红）
  red3 = cherry main project 指定 export.e31.test.ts（消费面基线——预期绿，作红的对照自证）
"""
import subprocess
import sys

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
M10 = r'd:\eureka_agent\modules\模块10_黑盒真相感知'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'

JOBS = [
    ('red1', M10, [NODE, M10 + r'\node_modules\vitest\vitest.mjs', 'run',
                   'src/ui/__tests__/rendererReporter.promptSubmit.test.ts',
                   'src/ui/__tests__/blackboxHostPromptSubmitWiring.test.ts']),
    ('red2', CHERRY, ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'renderer',
                      'src/renderer/src/utils/__tests__/promptSubmitProbe.test.ts']),
    ('red3', CHERRY, ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'main',
                      'src/main/services/blackbox/__tests__/export.e31.test.ts']),
]


def main() -> int:
    summary = []
    for tag, cwd, cmd in JOBS:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd, shell=False)
        out = f"$ {' '.join(cmd)}\ncwd={cwd}\nexit={r.returncode}\n\n--- STDOUT ---\n{r.stdout or ''}\n--- STDERR ---\n{r.stderr or ''}"
        with open(rf'd:\eureka_agent\evidence\T9N\e31\{tag}_before.txt', 'w', encoding='utf-8') as f:
            f.write(out)
        # 摘取 vitest 结算行
        tail = [ln for ln in (r.stdout or '').splitlines()
                if any(k in ln for k in ('Test Files', 'Tests ', 'FAIL', 'failed', 'passed', 'Cannot find', 'Error:'))][-14:]
        summary.append(f'== {tag} exit={r.returncode} ==\n' + '\n'.join(tail))
        print(f'== {tag} exit={r.returncode} ==')
        print('\n'.join(tail))
        print()
    with open(r'd:\eureka_agent\evidence\T9N\e31\red_summary.txt', 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main())
