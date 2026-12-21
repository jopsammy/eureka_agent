# -*- coding: utf-8 -*-
"""E13 / W71 叶2 —— 把 HTML 中 <img src="assets/figN.png"> 内嵌为 base64，生成单文件自包含报告。幂等。"""
import base64
import re
from pathlib import Path

E13 = Path(__file__).resolve().parent
HTML = E13 / "FULL_RESEARCH_REPORT_W71.html"
src = HTML.read_text(encoding="utf-8")
pat = re.compile(r'src="(assets/[^"]+\.png)"')


def repl(m):
    p = E13 / m.group(1)
    if not p.exists():
        raise FileNotFoundError(f"missing image: {p}")
    return 'src="data:image/png;base64,' + base64.b64encode(p.read_bytes()).decode("ascii") + '"'


new, n = pat.subn(repl, src)
HTML.write_text(new, encoding="utf-8")
print("[inline] replaced=", n)
print("[inline] embedded_count=", new.count('src="data:image/png;base64,'))
print("[inline] html_bytes=", HTML.stat().st_size)
