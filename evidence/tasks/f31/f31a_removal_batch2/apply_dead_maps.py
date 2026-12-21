# -*- coding: utf-8 -*-
"""f31-A batch2: remove emoji/unicode-bearing dead route/icon entries safely (UTF-8 read/write)."""
import io
import os

ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")


def read(p):
    with io.open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(p, s):
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)


def remove_route_lines():
    p = os.path.join(CHERRY, "src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/NavigateTool.tsx")
    text = read(p)
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    removed = []
    kept = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("'/code': {") or s.startswith("'/openclaw': {"):
            removed.append(ln)
            continue
        kept.append(ln)
    write(p, nl.join(kept))
    print("NavigateTool removed:", len(removed))
    for r in removed:
        print("  -", r.strip())


def remove_svg_functions():
    p = os.path.join(CHERRY, "src/renderer/src/components/Icons/SVGIcon.tsx")
    text = read(p)
    start = text.index("export function OpenClawIcon")
    end = text.index("export function PoeLogo")
    removed_len = end - start
    text = text[:start] + text[end:]
    write(p, text)
    print("SVGIcon removed chars:", removed_len)


if __name__ == "__main__":
    remove_route_lines()
    remove_svg_functions()
