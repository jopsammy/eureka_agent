# -*- coding: utf-8 -*-
"""
E9 / W57 叶2 - 将 HTML 中的 <img src="assets/figN_*.png"> 内嵌为 base64 data URI。
生成单文件自包含报告（可离线打开）。

用法：
    python execution/E9/inline_images.py
幂等：重复运行不会二次内嵌（已内嵌的 src 不再匹配）。
"""
import base64
import re
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
E9 = ROOT / "execution" / "E9"
HTML = E9 / "CUI_RESEARCH_REPORT.html"

src = HTML.read_text(encoding="utf-8")

# 匹配 src="assets/figN_xxx.png"（相对路径形态，尚未内嵌）
pat = re.compile(r'src="(assets/[^"]+\.png)"')


def repl(m):
    rel = m.group(1)
    p = E9 / rel
    if not p.exists():
        raise FileNotFoundError(f"missing image: {p}")
    b = p.read_bytes()
    b64 = base64.b64encode(b).decode("ascii")
    return f'src="data:image/png;base64,{b64}"'


new, n = pat.subn(repl, src)
HTML.write_text(new, encoding="utf-8")

embedded = new.count('src="data:image/png;base64,')
size = HTML.stat().st_size
print(f"[inline_images] replaced={n}")
print(f"[inline_images] embedded_count={embedded}")
print(f"[inline_images] html_bytes={size}")
print(f"[inline_images] html_path={HTML}")
