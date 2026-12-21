# -*- coding: utf-8 -*-
"""f13 A/B：pnpm 正道下，vitest.config.ts 的 electron inline 是否仍必要。
临时注释 inline → 跑守卫+configTiming+MigrationService → 恢复 → 报告。
"""
import subprocess
import io

CFG = r'd:\eureka_agent\cherry-studio-v1.9\vitest.config.ts'
PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
INLINE = "server: { deps: { inline: ['electron', '@electron-toolkit/utils'] } },"


def main():
    orig = io.open(CFG, encoding='utf-8').read()
    assert INLINE in orig, 'inline 行未找到'
    patched = orig.replace(INLINE, '// [f13-A/B临时] ' + INLINE)
    try:
        io.open(CFG, 'w', encoding='utf-8').write(patched)
        r = subprocess.run(
            [PNPM, 'vitest', 'run', '--project', 'main',
             'src/main/__tests__/transitiveElectronMockGuard.test.ts',
             'src/main/apiServer/__tests__/configTiming.test.ts',
             'src/main/services/agents/database/__tests__/MigrationService.test.ts'],
            cwd=CHERRY, capture_output=True, text=True,
            encoding='utf-8', errors='replace', timeout=600)
    finally:
        io.open(CFG, 'w', encoding='utf-8').write(orig)
        print('[A/B] inline 已恢复')
    print('exit=', r.returncode)
    lines = [l for l in ((r.stdout or '') + (r.stderr or '')).splitlines() if l.strip()]
    print('\n'.join(lines[-20:]))


if __name__ == '__main__':
    main()
