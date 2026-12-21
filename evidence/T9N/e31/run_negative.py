# -*- coding: utf-8 -*-
"""T9-O/E31 负例反事实取证（修正版）：临时测试放 renderer project include 覆盖路径，
跑完（期望 2 failed = 判据非恒真）即删临时文件（I4：临时注入桩不留生产树）。"""
import os
import subprocess

CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
EV = r'd:\eureka_agent\evidence\T9N\e31'
TMP = os.path.join(CHERRY, 'src', 'renderer', 'src', 'utils', '__tests__', 'counterfactual_negative.tmp.test.ts')

NEG_TEST = r'''import { describe, expect, it } from 'vitest'
import { promptSubmitProbe } from '../promptSubmitProbe'

/**
 * E31 负例反事实断言（I8 红先证·负例侧）——临时证据件（跑完由 run_negative.py 删除，
 * 不属永久回归资产）。本文件整体期望 **2 failed**：
 *   负例A：未提交 → 断言 accepted===true 须 AssertionError（观测面不得报已提交）；
 *   负例B：强制失败 → 断言 accepted===true 须 AssertionError（失败不得报成功）。
 * 若任何用例通过 = 判据恒真/观测面伪造 = 假闭合（FAIL）。
 */
describe('E31 负例反事实（期望 AssertionError×2）', () => {
  it('负例A 反事实：未提交时 accepted===true（须失败）', () => {
    promptSubmitProbe.resetForTest()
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
    with open(TMP, 'w', encoding='utf-8') as f:
        f.write(NEG_TEST)
    try:
        r = subprocess.run(
            ['pnpm.cmd', 'exec', 'vitest', 'run', '--project', 'renderer',
             'src/renderer/src/utils/__tests__/counterfactual_negative.tmp.test.ts'],
            capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=CHERRY, shell=False)
        out = (f"$ pnpm.cmd exec vitest run --project renderer counterfactual_negative.tmp.test.ts\n"
               f"cwd={CHERRY}\nexit={r.returncode}（预期非 0 = 2 反事实用例按期 AssertionError）\n\n"
               f"--- STDOUT ---\n{r.stdout or ''}\n--- STDERR ---\n{r.stderr or ''}")
        with open(os.path.join(EV, 'neg_after.txt'), 'w', encoding='utf-8') as f:
            f.write(out)
        for ln in (r.stdout or '').splitlines():
            if any(k in ln for k in ('Test Files', 'Tests ', '×', 'AssertionError', 'expected')):
                print(ln)
    finally:
        if os.path.exists(TMP):
            os.remove(TMP)
            print(f'[cleanup] 临时反事实文件已删除: {TMP}')
    return 0


if __name__ == '__main__':
    main()
