# -*- coding: utf-8 -*-
import re, sys
t = open(r"D:\eureka_agent\modules\模块15_音景资产\REVIEW_V3.html", encoding="utf-8").read()
for pat in ['<footer', 'id="footer"', 'data-section="footer"']:
    print(pat, "->", t.count(pat))
m = re.search(r'<footer[^>]*>.*?</footer>', t, re.S)
print("footer block len:", len(m.group(0)) if m else "NONE")
if m:
    print("footer tag:", re.match(r'<footer[^>]*>', m.group(0)).group(0))
    inner = re.sub("<[^>]+>", " ", m.group(0))
    print("footer text:", " ".join(inner.split())[:300])
ids = set(re.findall(r'id="([^"]+)"', t))
anchors = re.findall(r'href="#([^"]+)"', t)
print("anchors:", anchors)
print("all anchors resolve:", all(a in ids for a in anchors))
sections = re.findall(r'<section id="([^"]+)"', t)
data_sections = re.findall(r'data-section="([^"]+)"', t)
print("sections(%d):" % len(sections), sections)
print("data-sections(%d):" % len(data_sections), data_sections)
print("CHAPTERS_7 =", len(anchors) == 7 and all(a in ids for a in anchors) and len(data_sections) == 7)
