# -*- coding: utf-8 -*-
"""
E11: W61 报告组 · 叶 2 — 把 CONVERGENCE_REPORT_W58.html 中的
<img src="assets/figN_*.png"> 内嵌为 base64 data URI，产出单文件自包含报告。

用法：
    python execution/E11/inline_images.py

特性：
  - 幂等：已内嵌（src 以 data:image/png;base64, 开头）的位置不再被匹配，重复运行安全。
  - 容错：某张图尚未生成（叶 1 未出图）时不抛异常、不卡死；该图保留相对引用，
    并在结束时打印「缺失清单」，由中层补内嵌。
  - 无循环等待、无外部依赖，单次扫描即退出。
"""
import base64
import re
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
E11 = ROOT / ".trae" / "specs" / "f38-b-cui-strategy-search" / "execution" / "E11"
HTML = E11 / "CONVERGENCE_REPORT_W58.html"

# 仅匹配尚未内嵌的相对路径形态（assets/xxx.png）；已内嵌的 data URI 不匹配
PAT = re.compile(r'src="(assets/[^"]+\.png)"')

src = HTML.read_text(encoding="utf-8")

embedded_files = []
missing_files = []


def repl(m):
    rel = m.group(1)
    p = E11 / rel
    if not p.exists():
        missing_files.append(rel)
        return m.group(0)  # 原样保留相对引用，不抛异常
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    embedded_files.append((rel, len(b64)))
    return f'src="data:image/png;base64,{b64}"'


new, n = PAT.subn(repl, src)

if n > 0:
    HTML.write_text(new, encoding="utf-8")

final = HTML.read_text(encoding="utf-8")
embedded = final.count('src="data:image/png;base64,')
size = HTML.stat().st_size

print(f"[inline_images/E11] candidates_replaced={len(embedded_files)}")
print(f"[inline_images/E11] embedded_count={embedded}")
print(f"[inline_images/E11] html_bytes={size}")
print(f"[inline_images/E11] html_path={HTML}")
if missing_files:
    print(f"[inline_images/E11] MISSING={len(missing_files)}")
    for rel in missing_files:
        print(f"  - missing: {rel}")
else:
    print("[inline_images/E11] MISSING=0")
