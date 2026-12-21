# -*- coding: utf-8 -*-
"""T9-O/E31 GREEN + 负例反事实取证。

通道：
  green1 = 模块10 vitest run 全套（含新 2 文件——期望全绿）
  green2 = cherry renderer project 指定 promptSubmitProbe.test.ts（期望绿）
  green3 = cherry main project 指定 export.e31.test.ts（期望绿）
  neg    = 负例反事实（I8）：counterfactual_negative.test.ts 期望 2 failed
           （负例A：未提交不得报已提交；负例B：强制失败不得报成功——判据非恒真自证）
"""
import os
import subprocess
import sys

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
M10 = r'd:\eureka_agent\modules\模块10_黑盒真相感知'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
EV = r'd:\eureka_agent\evidence\T9N\e31'

JOBS = [
    ('green1', M10, [NODE, M10 + r'\node_modules\vitest\vitest.mjs', 'run']),
    ('green2', CHERRY, ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'renderer',
                        'src/renderer/src/utils/__tests__/promptSubmitProbe.test.ts']),
    ('green3', CHERRY, ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'main',
                        'src/main/services/blackbox/__tests__/export.e31.test.ts',
                        'src/main/services/blackbox/__tests__/export.test.ts']),
    ('neg', CHERRY, ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'renderer',
                     'evidence/__neg__/counterfactual_negative.test.ts']),
]

NEG_TEST = r'''import { describe, expect, it } from 'vitest'
import { promptSubmitProbe } from '../../../src/renderer/src/utils/promptSubmitProbe'

/**
 * E31 负例反事实断言（I8 红先证·负例侧）——本文件整体期望 **2 failed**：
 *   负例A：未提交 → 断言 accepted===true 须 AssertionError（观测面不得报已提交）；
 *   负例B：强制失败 → 断言 accepted===true 须 AssertionError（失败不得报成功）。
 * 若本文件任何用例通过 = 判据恒真/观测面伪造 = 假闭合（FAIL）。
 */
describe('E31 负例反事实（期望 AssertionError×2）', () => {
  it('负例A 反事实：未提交时 accepted===true（须失败）', () => {
    promptSubmitProbe.resetForTest()
    // 无任何 note* 调用（强制不提交）
    expect(promptSubmitProbe.snapshot()?.accepted).toBe(true) // 反事实——须红
  })
  it('负例B 反事实：强制失败后 accepted===true（须失败）', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteIntent(1_000)
    promptSubmitProbe.noteFailed('http_500', 1_010) // 强制失败注入
    expect(promptSubmitProbe.snapshot()?.accepted).toBe(true) // 反事实——须红
  })
})
'''


def main() -> int:
    # 负例反事实临时测试（cherry 根下 evidence/__neg__/，跑完保留为证据、不进 src）
    neg_dir = os.path.join(CHERRY, 'evidence', '__neg__')
    os.makedirs(neg_dir, exist_ok=True)
    with open(os.path.join(neg_dir, 'counterfactual_negative.test.ts'), 'w', encoding='utf-8') as f:
        f.write(NEG_TEST)
    summary = []
    for tag, cwd, cmd in JOBS:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd, shell=False)
        out = f"$ {' '.join(cmd)}\ncwd={cwd}\nexit={r.returncode}\n\n--- STDOUT ---\n{r.stdout or ''}\n--- STDERR ---\n{r.stderr or ''}"
        with open(os.path.join(EV, f'{tag}_after.txt'), 'w', encoding='utf-8') as f:
            f.write(out)
        tail = [ln for ln in (r.stdout or '').splitlines()
                if any(k in ln for k in ('Test Files', 'Tests ', 'FAIL', 'failed', 'passed', 'AssertionError'))][-14:]
        summary.append(f'== {tag} exit={r.returncode} ==\n' + '\n'.join(tail))
        print(f'== {tag} exit={r.returncode} ==')
        print('\n'.join(tail))
        print()
    with open(os.path.join(EV, 'green_negative_summary.txt'), 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main())
