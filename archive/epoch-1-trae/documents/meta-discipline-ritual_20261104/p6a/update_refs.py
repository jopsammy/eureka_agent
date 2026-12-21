import sys

sys.stdout.reconfigure(encoding="utf-8")

edits = []


def add(path, old, new):
    edits.append((path, old, new))


# eureka .eureka rules-1
add(r"D:\eureka_agent\.eureka\rules\rules-1.md", "[rules-7](rules-7.md) 集群调度", "[rules-7-b](rules-7-b.md) 集群调度")

# rules-8 ranges (four locations)
r8 = [
    r"D:\eureka_agent\.opencode\rules\rules-8.md",
    r"D:\eureka_agent\.eureka\rules\rules-8.md",
    r"D:\机械化内存整理\.opencode\rules\rules-8.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\rules\rules-8.md",
]
for p in r8:
    add(p, "`rules-0` ~ `rules-7`", "`rules-0` ~ `rules-6` 与 `rules-7-a` / `rules-7-b`")

# live skills: s0102 / s0203 in eureka .opencode and native
for p in [
    r"D:\eureka_agent\.opencode\skills\s0102-generating-multiple-schemes\SKILL.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\s0102-generating-multiple-schemes\SKILL.md",
]:
    add(p, "`rules-7 §七-2`", "`rules-7-b §五`")
for p in [
    r"D:\eureka_agent\.opencode\skills\s0203-topology-based-module-splitting\SKILL.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\s0203-topology-based-module-splitting\SKILL.md",
]:
    add(p, "`rules-7` §十一", "`rules-7-b` §十一")

# eureka .eureka live skills
add(r"D:\eureka_agent\.eureka\skills\S0-requirement-closure-structuring\references\集群升级层.md", "`rules-7` §十", "`rules-7-a` §七")
add(r"D:\eureka_agent\.eureka\skills\S1-generating-multiple-schemes\SKILL.md", "`rules-7 §七-2`", "`rules-7-b §五`")
add(r"D:\eureka_agent\.eureka\skills\S1-generating-multiple-schemes\references\集群升级层.md", "（对齐 `rules-7` 集群调度）", "（对齐 `rules-7-b` 集群调度）")
add(
    r"D:\eureka_agent\.eureka\skills\S1-generating-multiple-schemes\references\集群升级层.md",
    "- `rules-7`：§七 集群调度委派逻辑（最优宽度与深度）、§八 治理与协同接口、§十 嵌套委派与续接语义（K1–K10）。",
    "- `rules-7-b`：§五 调度抽象（最优宽度与深度）、§六 治理与协同接口；`rules-7-a`：§七 嵌套委派与续接语义（K2–K10）。",
)
add(
    r"D:\eureka_agent\.eureka\skills\S1-merging-schemes\references\集群升级层.md",
    "- 集群调度与嵌套委派：`rules-7` §七（最优宽度与深度）/ §十（K1–K10 嵌套委派与续接语义）。",
    "- 集群调度与嵌套委派：`rules-7-b` §五（最优宽度与深度）/ `rules-7-a` §七（K2–K10 嵌套委派与续接语义）。",
)
add(
    r"D:\eureka_agent\.eureka\skills\S1-merging-schemes\references\集群升级层.md",
    "- 治理接入与协同：`rules-7` §八（GN-004 接入 / 跨支线协同 / 可观测性要求）。",
    "- 治理接入与协同：`rules-7-b` §六（GN-004 接入 / 跨支线协同 / 可观测性要求）。",
)
add(r"D:\eureka_agent\.eureka\skills\S3-topology-based-module-splitting\SKILL.md", "`rules-7` §十一", "`rules-7-b` §十一")

for p, old, new in edits:
    t = open(p, encoding="utf-8").read()
    n = t.count(old)
    if n == 0:
        print("MISS", p, old)
        continue
    open(p, "w", encoding="utf-8", newline="").write(t.replace(old, new))
    print("OK", p, "count", n)
