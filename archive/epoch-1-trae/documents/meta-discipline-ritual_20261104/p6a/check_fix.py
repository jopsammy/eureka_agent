import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

base = r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\p6a\canonical"
sk = open(os.path.join(base, "SKILL.md"), encoding="utf-8").read()
leaf = open(os.path.join(base, "references", "leaf.md"), encoding="utf-8").read()
main = open(os.path.join(base, "references", "main-thread.md"), encoding="utf-8").read()
mid = open(os.path.join(base, "references", "middle-layer.md"), encoding="utf-8").read()
print("skill_lines", sk.count("\n"), "le55", sk.count("\n") <= 55)
print("two_gates_removed", "## 两条动作门" not in sk and "明显过小门" not in sk and "叶规模大门" not in sk)
print("meta_words", "这是门" in sk, "不是理论" in sk)
print("gate1_small", "任务明显过小（≤3 条命令" in sk)
print("gate5_new_node", "5. 出现新节点/新回合/新信息/新状态" in sk)
print("gate6_unknown", "6. 角色不确定" in sk)
print("role_main_new", "出现新节点/新回合/新信息/新状态 → 先定下一轮串并行/宽度/owner/窗口" in sk)
print("role_middle_new", "出现新节点/新回合/新信息/新状态 → 先定组内下一轮串并行/宽度/是否扩叶或收缩" in sk)
print("role_leaf_new", "完成自己的闭合；规模/升级判断见 `references/leaf.md`" in sk)
print("direct_2to5", "命中 2–5" in sk)
print("leaf_small", "明显过小（≤3 条命令 / 简单查询 / 一步操作）→ 直接做，不派。" in leaf)
print("leaf_large", "明确闭包但规模大且可并行拆 → 转中层" in leaf)
print("main_section", "## 新节点/新回合/新信息/新状态" in main)
print("mid_section", "## 新节点/新回合/新信息/新状态" in mid)
