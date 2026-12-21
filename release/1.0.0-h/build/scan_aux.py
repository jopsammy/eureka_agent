import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
p = r"D:\eureka_agent\cherry-studio-v1.9\out\main\index.js"
raw = open(p, "rb").read()
pats = [
    rb"[\"']aux[\"']",
    rb"eureka/aux(?![i])",
    rb"PACKAGED_AUX_CWD_SUBDIR",
    rb"\"aux\"|'aux'|`aux`",
]
for pat in pats:
    ms = list(re.finditer(pat, raw))
    print("PAT", pat, "COUNT", len(ms))
    for m in ms[:15]:
        s = max(0, m.start() - 160)
        e = min(len(raw), m.end() + 160)
        ctx = raw[s:e].decode("utf-8", errors="replace").replace("\n", " ")
        print("  @", m.start(), ctx[:340])
