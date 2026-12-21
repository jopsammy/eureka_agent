# -*- coding: utf-8 -*-
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
root = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales'
for f in ['zh-cn.json', 'en-us.json', 'zh-tw.json']:
    p = os.path.join(root, f)
    raw = open(p, encoding='utf-8').read()
    d = json.loads(raw)

    def sort(x):
        if isinstance(x, dict):
            return {k: sort(x[k]) for k in sorted(x.keys())}
        if isinstance(x, list):
            return [sort(i) for i in x]
        return x

    canon = json.dumps(sort(d), ensure_ascii=False, indent=2) + '\n'
    print(f, len(raw), len(canon), raw == canon)
    if raw != canon:
        n = min(len(raw), len(canon))
        i = next((i for i in range(n) if raw[i] != canon[i]), n)
        print('first diff at', i)
        print('raw  :', repr(raw[max(0, i - 80):i + 120]))
        print('canon:', repr(canon[max(0, i - 80):i + 120]))
