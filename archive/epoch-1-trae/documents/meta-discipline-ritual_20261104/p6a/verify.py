import hashlib
import os
import re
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
print("index_absent", all(not os.path.exists(os.path.join(d, "rules-7.md")) for d in rules))
for f in ["rules-7-a.md", "rules-7-b.md"]:
    hs = [h(os.path.join(d, f)) for d in rules]
    print(f, hs, "identical", len(set(hs)) == 1)
hs = [h(os.path.join(d, "SKILL.md")) for d in skills]
print("skill", hs, "identical", len(set(hs)) == 1)
for f in ["main-thread.md", "middle-layer.md", "leaf.md"]:
    hs = [h(os.path.join(d, "references", f)) for d in skills]
    print(f, hs, "identical", len(set(hs)) == 1)

a = open(os.path.join(rules[0], "rules-7-a.md"), encoding="utf-8").read()
b = open(os.path.join(rules[0], "rules-7-b.md"), encoding="utf-8").read()
sk = open(os.path.join(skills[0], "SKILL.md"), encoding="utf-8").read()
for k, t in [("a", a), ("b", b)]:
    print(k, "priority", "🚨 【最高优先级规则】" in t, "context", "📌 【上下文保留规则】" in t, "relation", ("## 九、关系" in t) or ("## 七、关系" in t))
print("a_contract", "委派契约" in a, "no_contract_judgement", "没有契约" in a)
print("b_k1", "K1" in b, "b_five", "五要点" in b, "b_meta", "元纪律" in b)
print("skill_lines", sk.count("\n"), "le55", sk.count("\n") <= 55, "role_table", "角色责任（动作）" in sk, "two_gates", "明显过小门" in sk and "叶规模大门" in sk)
for k in ["main-thread.md", "middle-layer.md", "leaf.md"]:
    t = open(os.path.join(skills[0], "references", k), encoding="utf-8").read()
    print(k, "abstract_words", {w: t.count(w) for w in ["负责", "优化", "最大化"] if t.count(w)})
leaf = open(os.path.join(skills[0], "references", "leaf.md"), encoding="utf-8").read()
mid = open(os.path.join(skills[0], "references", "middle-layer.md"), encoding="utf-8").read()
main = open(os.path.join(skills[0], "references", "main-thread.md"), encoding="utf-8").read()
print("main_3cmds", "3 次命令" in main, "main_indep", "独立复核" in main, "main_topology", "重选拓扑" in main)
print("middle_shrink", "收缩为叶" in mid, "middle_expand", "扩叶/下级中层" in mid, "middle_width", "并行宽度" in mid)
print("leaf_3cmds", "3 次命令" in leaf, "leaf_large", "规模大" in leaf, "leaf_tomid", "转中层" in leaf, "leaf_indep", "请求独立复核" in leaf)

pat = re.compile(r"rules-7(?![ab-])")
live_files = []
for d in rules:
    for f in os.listdir(d):
        if f.endswith(".md"):
            live_files.append(os.path.join(d, f))
for d in skills:
    live_files.append(os.path.join(d, "SKILL.md"))
    for f in ["main-thread.md", "middle-layer.md", "leaf.md"]:
        live_files.append(os.path.join(d, "references", f))
extra_skills = [
    r"D:\eureka_agent\.opencode\skills\s0102-generating-multiple-schemes\SKILL.md",
    r"D:\eureka_agent\.opencode\skills\s0203-topology-based-module-splitting\SKILL.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\s0102-generating-multiple-schemes\SKILL.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\s0203-topology-based-module-splitting\SKILL.md",
    r"D:\eureka_agent\.eureka\skills\S0-requirement-closure-structuring\references\集群升级层.md",
    r"D:\eureka_agent\.eureka\skills\S1-generating-multiple-schemes\SKILL.md",
    r"D:\eureka_agent\.eureka\skills\S1-generating-multiple-schemes\references\集群升级层.md",
    r"D:\eureka_agent\.eureka\skills\S1-merging-schemes\references\集群升级层.md",
    r"D:\eureka_agent\.eureka\skills\S3-topology-based-module-splitting\SKILL.md",
]
live_files += [p for p in extra_skills if os.path.isfile(p)]
resid = []
for p in live_files:
    t = open(p, encoding="utf-8", errors="ignore").read()
    ms = pat.findall(t)
    if ms:
        resid.append((p, len(ms)))
print("live_old_ref_files", resid)
print("live_old_ref_total", sum(n for _, n in resid))

ag = open(r"D:\eureka_agent\AGENTS.md", encoding="utf-8").read()
print("AGENTS_v44", "v1~v44" in ag and "v44" in ag, "AGENTS_rules7md", ag.count("rules-7.md"))
cn = open(r"D:\eureka_agent\current-note.md", encoding="utf-8").read()
print("current_note_rules7md", cn.count("rules-7.md"))
reg = open(r"D:\eureka_agent\test_reports\s5_human_live_registry.md", encoding="utf-8").read()
print("registry_rules7md", reg.count("rules-7.md"))
