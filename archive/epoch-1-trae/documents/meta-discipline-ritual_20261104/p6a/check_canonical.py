import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

base = r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\p6a\canonical"
files = {
    "a": os.path.join(base, "rules-7-a.md"),
    "b": os.path.join(base, "rules-7-b.md"),
    "skill": os.path.join(base, "SKILL.md"),
    "main": os.path.join(base, "references", "main-thread.md"),
    "middle": os.path.join(base, "references", "middle-layer.md"),
    "leaf": os.path.join(base, "references", "leaf.md"),
}
meta = ["不是约束", "不新增", "不写死", "不强制", "不替代", "最终依据", "不等同", "逐字对齐", "不是派发机制", "本节不新增", "这是仪式", "意识唤起", "宪法", "仅指"]
for k, p in files.items():
    t = open(p, encoding="utf-8").read()
    print(k, "lines", t.count("\n"), "dash", t.count("\u2014\u2014"), "meta", sum(t.count(x) for x in meta))

a = open(files["a"], encoding="utf-8").read()
b = open(files["b"], encoding="utf-8").read()
sk = open(files["skill"], encoding="utf-8").read()
for k, t in [("a", a), ("b", b)]:
    print(k, "priority", "🚨 【最高优先级规则】" in t, "context", "📌 【上下文保留规则】" in t, "relation", "## 关系" in t)
print("a_contract", "委派契约" in a, "no_contract_judgement", "没有契约" in a)
print("b_k1", "K1" in b, "b_five", "五要点" in b, "b_meta", "元纪律" in b)
print("skill_lines_le55", sk.count("\n") <= 55, "two_gates", "明显过小门" in sk and "叶规模大门" in sk, "role_table", "角色责任（动作）" in sk)
for k in ["main", "middle", "leaf"]:
    t = open(files[k], encoding="utf-8").read()
    print(k, "abstract_words", {w: t.count(w) for w in ["负责", "优化", "最大化"] if t.count(w)})
print("main_3cmds", "3 次命令" in open(files["main"], encoding="utf-8").read(), "main_indep", "独立复核" in open(files["main"], encoding="utf-8").read(), "main_topology", "重选拓扑" in open(files["main"], encoding="utf-8").read())
print("middle_shrink", "收缩为叶" in open(files["middle"], encoding="utf-8").read())
leaf = open(files["leaf"], encoding="utf-8").read()
print("leaf_3cmds", "3 次命令" in leaf, "leaf_large", "规模大" in leaf, "leaf_indep", "请求独立复核" in leaf)
