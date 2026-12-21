# -*- coding: utf-8 -*-
"""f13 诊断：dump 探针文件的 SSR transform 产物——判定相对导入被改写成
__vite_ssr_import__（经 runner，可被 mocker 拦截）还是原生 import（绕过拦截）。
最小侵入：只读 transform，不改任何工程文件。
"""
import subprocess
import sys
import io

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
SCRIPT = r"""
const { createServer } = require('vite');
(async () => {
  const server = await createServer({
    configFile: false,
    root: %r,
    logLevel: 'error',
    resolve: {},
  });
  const target = 'src/main/__tests__/f13_probe_bare_vs_rel.test.ts';
  const r = await server.transformRequest('/' + target, { ssr: true });
  const code = r.code;
  // 只打印与两个导入相关的行 + mock 注册相关行
  const lines = code.split('\\n');
  const keep = [];
  lines.forEach((l, i) => {
    if (/probe_dep|node:os|vi_mock|__vite_ssr_import|import |mocked/.test(l)) {
      keep.push(String(i + 1).padStart(4) + ': ' + l.trim().slice(0, 160));
    }
  });
  console.log('=== transform 产物相关行 ===');
  console.log(keep.join('\\n'));
  await server.close();
})().catch(e => { console.error('ERR', e && e.message); process.exit(1); });
""" % CHERRY

import tempfile, os
fd, path = tempfile.mkstemp(suffix='.cjs')
os.close(fd)
io.open(path, 'w', encoding='utf-8').write(SCRIPT)
try:
    p = subprocess.run([NODE, path], cwd=CHERRY, capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=120)
    print(p.stdout)
    if p.stderr.strip():
        print('[stderr]', p.stderr[-2000:])
    print('exit=', p.returncode)
finally:
    os.remove(path)
