# -*- coding: utf-8 -*-
"""B3 排查：从 messageThunk.ts 出发做静态 import 图遍历（仅运行期 import，跳过 import type），
找 @ide-panel / pages/ 运行期链。"""
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

SRC = r"D:\eureka_agent\cherry-studio-v1.9\src\renderer\src"
ENTRY = os.path.join(SRC, "store", "thunk", "messageThunk.ts")

IMP = re.compile(r"""^\s*import\s+(?!type\s)(?:[^'"]*?from\s+)?['"]([^'"]+)['"]""", re.M)
DYN = re.compile(r"""import\(\s*['"]([^'"]+)['"]\s*\)""")


def resolve(spec, importer):
    if spec.startswith("."):
        p = os.path.normpath(os.path.join(os.path.dirname(importer), spec))
    elif spec.startswith("@renderer/"):
        p = os.path.join(SRC, spec[len("@renderer/"):])
    else:
        return None
    for cand in (p + ".ts", p + ".tsx", os.path.join(p, "index.ts"), os.path.join(p, "index.tsx"), p):
        if os.path.isfile(cand):
            return os.path.normpath(cand)
    return None


seen = set()
stack = [(ENTRY, [ENTRY])]
found = []
while stack:
    f, path = stack.pop()
    if f in seen:
        continue
    seen.add(f)
    try:
        t = open(f, encoding="utf-8", errors="replace").read()
    except OSError:
        continue
    specs = [m.group(1) for m in IMP.finditer(t)] + [m.group(1) for m in DYN.finditer(t)]
    for spec in specs:
        if "@ide-panel" in spec:
            found.append(path + [spec])
            continue
        nxt = resolve(spec, f)
        if nxt:
            stack.append((nxt, path + [nxt]))

print("files scanned:", len(seen))
print("--- runtime chains to @ide-panel ---")
for ch in found[:12]:
    print(" -> ".join(os.path.relpath(x, SRC) if os.path.isabs(x) else x for x in ch))
if not found:
    print("(none found)")
