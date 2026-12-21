# -*- coding: utf-8 -*-
"""f13 T9-P1 预快照：对所有将改文件落 SHA256（无 VCS 改前证据）。"""
import hashlib, json, os, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
OUT = r'd:\eureka_agent\evidence\T9N\p1\presnap_sha256.json'

FILES = [
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\store\migrate.ts',
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\store\index.ts',
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\store\settings.ts',
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\store\__tests__\migrate.test.ts',
    r'd:\eureka_agent\modules\模块8_IDE协同面\src\IdePanel.tsx',
    r'd:\eureka_agent\modules\模块8_IDE协同面\dist\index.js',
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\idepanel\__tests__\IdePanel.test.tsx',
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\AgentChat.tsx',
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\AgentPage.tsx',
    r'd:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\AgentSidePanel.tsx',
]

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

res = {}
for p in FILES:
    if os.path.exists(p):
        res[p] = {'sha256': sha(p), 'size': os.path.getsize(p)}
    else:
        res[p] = {'sha256': None, 'missing': True}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps({os.path.basename(k): v.get('sha256') for k, v in res.items()}, ensure_ascii=False, indent=2))
