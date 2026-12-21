import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

roots = [
    r"D:\eureka_agent\.opencode",
    r"D:\eureka_agent\.eureka",
    r"D:\eureka_agent\.trae\specs",
    r"D:\eureka_agent\.trae\skills",
    r"D:\机械化内存整理\.opencode",
    r"D:\机械化内存整理\.trae\specs",
    r"D:\机械化内存整理\.trae\skills",
    r"D:\opencode与deepseek原生输出测试\.opencode",
    r"D:\opencode与deepseek原生输出测试\.trae\specs",
    r"D:\opencode与deepseek原生输出测试\.trae\skills",
]
extra = [
    r"D:\eureka_agent\AGENTS.md",
    r"D:\eureka_agent\current-note.md",
    r"D:\eureka_agent\ANCHORSHISTORY.md",
]
skip_dirs = {".git", "node_modules", "dist", "build", "out", "out-offset-24", "__pycache__", ".trae\\documents"}
exts = (".md", ".json", ".jsonl", ".ts", ".tsx", ".py", ".yaml", ".yml")


def files():
    for r in roots:
        if not os.path.isdir(r):
            continue
        for dp, dn, fn in os.walk(r):
            dn[:] = [d for d in dn if d not in skip_dirs and not d.startswith("out-")]
            if "\\documents" in dp and r.endswith(".trae\\specs"):
                pass
            for f in fn:
                if f.endswith(exts):
                    yield os.path.join(dp, f)
    for p in extra:
        if os.path.isfile(p):
            yield p


pat = re.compile(r"rules-7(?:\.md)?(?:\s*§[^\s，。；]*)?")
count = 0
for p in files():
    try:
        t = open(p, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    hits = [(i + 1, l.strip()) for i, l in enumerate(t.splitlines()) if "rules-7" in l]
    if hits:
        print("FILE", p)
        for i, l in hits[:12]:
            print(" ", i, l[:200])
            count += 1
print("TOTAL_HITS", count)
