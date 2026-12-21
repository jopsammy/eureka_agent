import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

files = [
    r"D:\eureka_agent\AGENTS.md",
    r"D:\eureka_agent\current-note.md",
    r"D:\eureka_agent\test_reports\s5_human_live_registry.md",
    r"D:\eureka_agent\.trae\documents\20261104_模块0_元纪律与仪式落地.md",
    r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\acceptance_package.md",
    r"D:\eureka_agent\.opencode\rules\rules-0.md",
    r"D:\eureka_agent\.eureka\rules\rules-0.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\rules\rules-0.md",
    r"D:\eureka_agent\.opencode\skills\s0203-topology-based-module-splitting\SKILL.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\s0203-topology-based-module-splitting\SKILL.md",
    r"D:\eureka_agent\.eureka\skills\S3-topology-based-module-splitting\SKILL.md",
]

for p in files:
    if not os.path.isfile(p):
        continue
    lines = open(p, encoding="utf-8").read().splitlines(True)
    changed = 0
    out = []
    for line in lines:
        if "rules-7-b" in line and ("§十一" in line or "§十二" in line):
            line = line.replace("§十一", "§三").replace("§十二", "§四")
            changed += 1
        out.append(line)
    open(p, "w", encoding="utf-8", newline="").write("".join(out))
    print("updated", p, "lines", changed)

# specific plain-text stale descriptions
repls = [
    (r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\acceptance_package.md", "b 描述为「§十一 五要点、§十二 元纪律」", "b 描述为「§三 五要点、§四 元纪律」"),
    (r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\acceptance_package.md", "§十一 五要点、§十二 元纪律", "§三 五要点、§四 元纪律"),
]
for p, old, new in repls:
    t = open(p, encoding="utf-8").read()
    n = t.count(old)
    if n:
        open(p, "w", encoding="utf-8", newline="").write(t.replace(old, new))
    print("plain", p, old, "count", n)
