# -*- coding: utf-8 -*-
import io, json
for f in ['zh-cn', 'en-us', 'zh-tw']:
    p = rf'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales\{f}.json'
    t = io.open(p, encoding='utf-8').read()
    json.loads(t)
    lines = t.splitlines()
    print(f, 'valid json; lines', len(lines),
          '| indent2:', lines[1].startswith('  "'),
          '| endsNL:', t.endswith('\n'),
          '| restoredUnknown:', 'restoredUnknown' in t)
