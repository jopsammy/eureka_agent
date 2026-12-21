import re
t = open(r'D:\eureka_agent\cherry-studio-v1.9\out\renderer\index.html', encoding='utf-8', errors='replace').read()
refs = re.findall(r'(?:src|href)=["\']([^"\']+)["\']', t)
print('REFS_COUNT', len(refs))
for r in refs[:20]:
    print('REF', r)
print('ABS_ASSETS', bool(re.search(r'(?:src|href)=["\']/assets', t)))
print('DOT_ASSETS', './assets/' in t)
