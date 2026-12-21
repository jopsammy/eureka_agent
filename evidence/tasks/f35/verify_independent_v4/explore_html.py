# -*- coding: utf-8 -*-
import re, os
p = r"D:\eureka_agent\modules\模块15_音景资产\REVIEW_V4.html"
t = open(p, "r", encoding="utf-8").read()
print("len:", len(t))
for pat in ['class="card', '<div class="card', 'class="chapter"', '<h2', '<section', 'data-version=', 'data-frozen=', 'class="tag frozen"', 'V4=冻结(同V3)', '<script', '<link', 'http://', 'https://', '<audio', 'data:audio/wav;base64,']:
    print(repr(pat), "=", t.count(pat))
print("\n=== h2 texts ===")
for m in re.finditer(r'<h2[^>]*>(.*?)</h2>', t, re.S):
    print(repr(re.sub(r'<[^>]+>', '', m.group(1)).strip()[:80]))
print("\n=== first card open tag (up to >) ===")
i = t.find('<div class="card')
print(t[i:i+400])
print("\n=== audio element sample (tags only, base64 elided) ===")
for m in re.finditer(r'<audio[^>]*>', t):
    tag = m.group(0)
    tag = re.sub(r'src="data:audio/wav;base64,[A-Za-z0-9+/=]+"', 'src="data:...BASE64..."', tag)
    print(tag[:240])
    if m.start() > 60000: break
