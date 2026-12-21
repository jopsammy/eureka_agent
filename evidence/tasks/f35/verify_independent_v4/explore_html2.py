# -*- coding: utf-8 -*-
import re
p = r"D:\eureka_agent\modules\模块15_音景资产\REVIEW_V4.html"
t = open(p, "r", encoding="utf-8").read()
for pat in ['<article class="card', 'class="tag frozen"', 'V4=冻结(同V3)', 'tag frozen', 'is-frozen']:
    print(repr(pat), "=", t.count(pat))
print("\n=== contexts of 'V4=冻结(同V3)' ===")
for i, m in enumerate(re.finditer(re.escape('V4=冻结(同V3)'), t)):
    s = max(0, m.start()-160)
    print("---", i, "at", m.start())
    print(t[s:m.end()+40].replace("\n", " "))
    if i >= 20: break
