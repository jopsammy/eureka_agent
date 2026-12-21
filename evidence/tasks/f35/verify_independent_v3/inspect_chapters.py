# -*- coding: utf-8 -*-
import re, io, sys
t = open(r"D:\eureka_agent\modules\模块15_音景资产\REVIEW_V3.html", encoding="utf-8").read()
out = []
m = re.search(r'<nav class="toc">.*?</nav>', t, re.S)
out.append("=== NAV TOC ===")
if m:
    # list anchors text
    for a in re.findall(r'<a href="#([^"]+)"[^>]*>(.*?)</a>', m.group(0), re.S):
        out.append("  href=#%s text=%s" % (a[0], re.sub("<[^>]+>", "", a[1]).strip()))
else:
    out.append("  (no nav.toc found)")
out.append("")
out.append("=== ALL <section id> ===")
out.append("  " + repr(re.findall(r'<section id="([^"]+)"', t)))
out.append("=== data-section ===")
out.append("  " + repr(re.findall(r'data-section="([^"]+)"', t)))
out.append("=== all href='#...' anchors ===")
out.append("  " + repr(re.findall(r'href="#([^"]+)"', t)))
out.append("=== all <h2> raw (stripped) ===")
for h in re.findall(r'<h2>(.*?)</h2>', t, re.S):
    out.append("  " + re.sub("<[^>]+>", "", h).strip())
out.append("=== all <article id> in w9/other ===")
out.append("  " + repr(re.findall(r'<article[^>]*id="([^"]+)"', t)))
out.append("=== top-level ids ===")
out.append("  " + repr(re.findall(r'id="([^"]+)"', t)))
txt = "\n".join(out)
sys.stdout.buffer.write(txt.encode("utf-8"))
print()
