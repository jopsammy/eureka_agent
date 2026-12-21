import hashlib
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")


def h(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


rules = [
    r"D:\eureka_agent\.opencode\rules",
    r"D:\eureka_agent\.eureka\rules",
    r"D:\机械化内存整理\.opencode\rules",
    r"D:\opencode与deepseek原生输出测试\.opencode\rules",
]
skills = [
    r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual",
    r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual",
    r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual",
]
for f in ["rules-7.md", "rules-7-a.md", "rules-7-b.md"]:
    hs = [h(os.path.join(d, f)) for d in rules]
    print(f, hs, "identical", len(set(hs)) == 1)
hs = [h(os.path.join(d, "SKILL.md")) for d in skills]
print("skill", hs, "identical", len(set(hs)) == 1)
for f in ["main-thread.md", "middle-layer.md", "leaf.md"]:
    hs = [h(os.path.join(d, "references", f)) for d in skills]
    print(f, hs, "identical", len(set(hs)) == 1)

sk = open(os.path.join(skills[0], "SKILL.md"), encoding="utf-8").read()
print("skill_lines", sk.count("\n"), "dash", sk.count("\u2014\u2014"))
if 'description: "' in sk:
    desc = sk.split('description: "', 1)[1].split('"', 1)[0]
else:
    desc = ""
print("desc_len", len(desc))
hooks = ["查询", "讨论", "判断", "写结论", "止血", "安排分工", "简单查询", "闲聊", "紧急止血", "读取", "计算", "验证", "自建产物", "前提"]
print("hooks_all", all(x in desc for x in hooks), "missing", [x for x in hooks if x not in desc])
print("desc_has_judgement_conclusion", ("必须外置" in desc) or ("独立闭合" in desc))

for p in [
    r"D:\eureka_agent\.opencode\rules\rules-0.md",
    r"D:\eureka_agent\.eureka\rules\rules-0.md",
    r"D:\机械化内存整理\.opencode\rules\rules-0.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\rules\rules-0.md",
]:
    t = open(p, encoding="utf-8").read()
    print("rules-0", p, "bare_rules-7_ref", t.count("rules-7 §"), "rules-7-b", t.count("rules-7-b"))

ag = open(r"D:\eureka_agent\AGENTS.md", encoding="utf-8").read()
print("AGENTS_v43", ("v1~v43" in ag) and ("v43" in ag))
