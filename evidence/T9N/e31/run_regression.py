# -*- coding: utf-8 -*-
"""T9-O/E31 全量回归 + dist 重建（python 代理通道）。

步骤：
  build = 模块10 pnpm build（改 src 后必须重建 dist——模块10 AGENTS §3.4）
  ch1 = 模块10 vitest run 全套（基线 312 → 本批 +14 = 326）
  ch2 = 模块10 tsc --noEmit
  ch3 = 模块8 vitest run（基线 102——本批零触碰，零劣化验证）
  ch4 = cherry blackbox vitest（基线 64 → 本批 +4 = 68）
  ch5 = cherry typecheck:web
  ch6 = cherry typecheck:node
  ch7 = cherry AgentChat.test.tsx（renderer-browser——本批触碰 AgentSessionInputbar/messageThunk
        所在渲染树，跑一次确认不劣化；环境不就绪则如实登记）
"""
import subprocess
import sys

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
M10 = r'd:\eureka_agent\modules\模块10_黑盒真相感知'
M8 = r'd:\eureka_agent\modules\模块8_IDE协同面'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'

JOBS = [
    ('build', M10, ['pnpm.cmd', 'run', 'build']),
    ('ch1', M10, [NODE, M10 + r'\node_modules\vitest\vitest.mjs', 'run']),
    ('ch2', M10, [NODE, M10 + r'\node_modules\typescript\bin\tsc', '--noEmit']),
    ('ch3', M8, [NODE, M8 + r'\node_modules\vitest\vitest.mjs', 'run']),
    ('ch4', CHERRY, ['pnpm.cmd', 'exec', 'vitest', 'run', 'src/main/services/blackbox',
                     'src/main/services/idepanel/__tests__/watcherHostP1c.test.ts']),
    ('ch5', CHERRY, ['pnpm.cmd', 'run', 'typecheck:web']),
    ('ch6', CHERRY, ['pnpm.cmd', 'run', 'typecheck:node']),
    ('ch7', CHERRY, ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'renderer-browser',
                     'src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx']),
]


def main() -> int:
    rcs = []
    for tag, cwd, cmd in JOBS:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd, shell=False)
        rcs.append((tag, r.returncode))
        out = f"$ {' '.join(cmd)}\ncwd={cwd}\nexit={r.returncode}\n\n--- STDOUT ---\n{r.stdout or ''}\n--- STDERR ---\n{r.stderr or ''}"
        with open(rf'd:\eureka_agent\evidence\T9N\e31\{tag}.txt', 'w', encoding='utf-8') as f:
            f.write(out)
        tail = [ln for ln in (r.stdout or '').splitlines()
                if any(k in ln for k in ('Test Files', 'Tests ', 'error', 'built in', 'dist/', 'Cannot', 'FAIL'))][-10:]
        print(f'== {tag} exit={r.returncode} ==')
        print('\n'.join(tail) if tail else '(no key lines; see evidence file)')
        print()
        sys.stdout.flush()
    print('=== SUMMARY ' + ' '.join(f'{t}:{rc}' for t, rc in rcs) + ' ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
