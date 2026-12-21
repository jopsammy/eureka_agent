# -*- coding: utf-8 -*-
"""f33 batch_2: peek exact lines + encoding/EOL census for edit targets."""
import json
from pathlib import Path

C = Path(r'D:\eureka_agent\cherry-studio-v1.9')
targets = {
    'package.json': [46, 47, 48, 49, 50, 51, 78, 79, 80, 81, 82],
    'ci.yml': list(range(136, 152)),
    'CLAUDE.md': [17, 18, 19, 20, 21, 32, 33, 34, 35, 36, 37],
    'prepare-release.yml': list(range(33, 45)),
    'pull_request_template.md': [53, 54, 55, 56, 57, 58, 59],
    '.gitignore': [51, 52, 53, 54, 55, 56, 57],
}

for rel, nums in targets.items():
    p = C / (rel if rel != 'ci.yml' and rel != 'prepare-release.yml' else
             ('.github/workflows/' + rel if rel == 'ci.yml' else '.github/workflows/prepare-release.yml'))
    if rel == 'pull_request_template.md':
        p = C / '.github' / rel
    raw = p.read_bytes()
    try:
        t = raw.decode('utf-8')
        dec = 'utf8-ok(%d repl)' % t.count('\ufffd')
    except Exception as e:
        t = None
        dec = 'DECODE-FAIL %s' % e
    crlf = raw.count(b'\r\n')
    lf = raw.count(b'\n')
    print('==== %s | %s | CRLF=%d LF=%d bytes=%d ====' % (rel, dec, crlf, lf, len(raw)))
    if t is not None:
        lines = t.split('\n')
        for n in nums:
            if 1 <= n <= len(lines):
                print(n, json.dumps(lines[n - 1], ensure_ascii=True))
