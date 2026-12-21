# -*- coding: utf-8 -*-
"""Read-only: inspect how electron-builder consumes ELECTRON_BUILDER_COMPRESSION_LEVEL and maps it to 7za -mx level."""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

base = r"D:\eureka_agent\cherry-studio-v1.9\node_modules\.pnpm\app-builder-lib@26.8.1_dmg-_0d3d1be713e47174c93fb8852dafbdd3\node_modules\app-builder-lib\out"
for dp, dn, fn in os.walk(base):
    for f in fn:
        if not f.endswith(".js"):
            continue
        p = os.path.join(dp, f)
        raw = open(p, "rb").read()
        if b"ELECTRON_BUILDER_COMPRESSION_LEVEL" in raw:
            print("=== FILE", os.path.relpath(p, base))
            text = raw.decode("utf-8", errors="replace")
            for m in re.finditer("ELECTRON_BUILDER_COMPRESSION_LEVEL", text):
                s = max(0, m.start() - 400)
                e = min(len(text), m.end() + 300)
                print(text[s:e])
                print("-----")
        if b"-mx=" in raw:
            text = raw.decode("utf-8", errors="replace")
            print("=== MX FILE", os.path.relpath(p, base))
            for m in re.finditer(r"-mx=[^'\"`\s]*", text):
                s = max(0, m.start() - 300)
                e = min(len(text), m.end() + 200)
                print(text[s:e])
                print("-----")
