import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

roots = [
    r"D:\eureka_agent\.opencode\rules",
    r"D:\eureka_agent\.opencode\skills",
    r"D:\eureka_agent\.eureka\rules",
    r"D:\eureka_agent\.eureka\skills",
    r"D:\机械化内存整理\.opencode\rules",
    r"D:\机械化内存整理\.opencode\skills",
    r"D:\opencode与deepseek原生输出测试\.opencode\rules",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills",
]
extras = [
    r"D:\eureka_agent\AGENTS.md",
    r"D:\eureka_agent\current-note.md",
    r"D:\eureka_agent\ANCHORSHISTORY.md",
    r"D:\eureka_agent\.trae\specs\s5-finalization\tasks.md",
    r"D:\eureka_agent\test_reports\s5_human_live_registry.md",
    r"D:\eureka_agent\.opencode\opencode.json",
    r"D:\eureka_agent\.eureka\config\opencode.eureka.json",
    r"D:\机械化内存整理\.opencode\opencode.json",
    r"D:\opencode与deepseek原生输出测试\.opencode\opencode.json",
]
skip = {".git", "node_modules", "dist", "build", "out", "__pycache__"}
exts = (".md", ".json", ".jsonl", ".ts", ".tsx", ".py", ".yaml", ".yml")


def walk():
    for r in roots:
        if not os.path.isdir(r):
            continue
        for dp, dn, fn in os.walk(r):
            dn[:] = [d for d in dn if d not in skip and not d.startswith("out-")]
            for f in fn:
                if f.endswith(exts):
                    yield os.path.join(dp, f)
    for p in extras:
        if os.path.isfile(p):
            yield p


for p in walk():
    try:
        t = open(p, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    hits = [(i + 1, l.strip()) for i, l in enumerate(t.splitlines()) if "rules-7" in l]
    if hits:
        print("FILE", p)
        for i, l in hits:
            print(" ", i, l[:220])
