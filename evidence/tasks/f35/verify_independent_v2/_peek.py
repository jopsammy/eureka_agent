# -*- coding: utf-8 -*-
import io
import json
import re

HTML = r"D:\eureka_agent\modules\模块15_音景资产\REVIEW_V2.html"
OUT = r"D:\eureka_agent\test_reports\f35\verify_independent_v2\_peek_newcards.txt"

s = io.open(HTML, encoding="utf-8").read()
arts = re.findall(r'<article[^>]*data-sound-id="([^"]+)"[^>]*>', s)
snippets = {}
for sid in ("question_asked", "root_pacing"):
    i = s.find('data-sound-id="%s"' % sid)
    snippets[sid] = s[max(0, i - 260):i + 3200]
with io.open(OUT, "w", encoding="utf-8") as f:
    f.write(json.dumps({"card_count": len(arts), "arts": arts, "snippets": snippets},
                       ensure_ascii=False, indent=2))
print("cards", len(arts))
