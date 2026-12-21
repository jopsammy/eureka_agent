import shutil
import subprocess

svc = r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\EurekaLocalModelService.ts'
bak = r'D:\eureka_agent\test_reports\f44\a\logs\_red_backup.ts'
shutil.copyfile(svc, bak)
src = open(svc, encoding='utf-8').read()
needle = "          child,\n          backend,\n          port,"
buggy = "          child,\n          backend: 'cuda' as LocalModelBackend,\n          port,"
assert needle in src, 'snippet not found'
open(svc, 'w', encoding='utf-8').write(src.replace(needle, buggy, 1))
print('INJECTED bug: always backend=cuda')
try:
    rc = subprocess.call([
        r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe',
        r'node_modules/vitest/vitest.mjs', 'run', '--project', 'main',
        'EurekaLocalModelService', '-t', '反事实'
    ], cwd=r'D:\eureka_agent\cherry-studio-v1.9')
    print('RED_RUN_RC=', rc)
finally:
    shutil.copyfile(bak, svc)
    print('RESTORED source')
