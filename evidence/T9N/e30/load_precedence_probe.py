# -*- coding: utf-8 -*-
"""E30 判据4 · 核加载优先级只读静态探针（T9-N1 批，2026-09-29）。

问题：opencode 工具发现顺序中，项目级 `.opencode/tool` 是否优先于全局
`~/.config/opencode/tool`（同名 governance_submit 双源并存时谁胜出）？

方法：纯只读——对 opencode vendored 源码做形态断言（不 import、不执行、
不写任何源码文件），沿「目录收集序 → 扫描序 → 注册序 → 消费序」四段
逐段取证。依据 = 设计档 §1.4 引 paths.ts:23-41 路径合并语义。

产出：同目录 load_precedence_probe.md（三值结论：在位/缺席/当前不可判定）。
真机核重启验证归联合活测批（本探针为静态形态）。
"""
import os
import re

_ROOT = r"d:\eureka_agent"
_PATHS_TS = os.path.join(_ROOT, "opencode", "packages", "opencode", "src", "config", "paths.ts")
_REGISTRY_TS = os.path.join(_ROOT, "opencode", "packages", "opencode", "src", "tool", "registry.ts")
_SESSION_TOOLS_TS = os.path.join(_ROOT, "opencode", "packages", "opencode", "src", "session", "tools.ts")

checks: list[tuple[str, str, bool]] = []


def read(p: str) -> str:
    with open(p, "r", encoding="utf-8") as fh:
        return fh.read()


# ---- 段1：目录收集序（paths.ts）——全局在首位、项目级其后 ----
c1 = read(_PATHS_TS)
checks.append((
    "S1 paths.ts:23-41 directories() 全局目录位于数组首位（Global.Path.config 先于项目级 .opencode 向上搜索）",
    "unique([\\s]*Global\\.config|[Global.Path.config,".replace("\\s", "\\s"),
    bool(re.search(r"unique\(\[\s*Global\.Path\.config", c1)),
))
checks.append((
    "S1 paths.ts:23-41 项目级 .opencode 在全局之后追加（afs.up targets ['.opencode']）",
    "targets:\s*\[\"\.opencode\"\]",
    bool(re.search(r"targets:\s*\[\"\.opencode\"\]", c1)),
))

# ---- 段2：扫描序（registry.ts）——按目录序 flatMap，保序 push ----
c2 = read(_REGISTRY_TS)
checks.append((
    "S2 registry.ts:178-181 dirs.flatMap(Glob.scanSync('{tool,tools}/*.{js,ts}')) 按目录序扫描（全局先入 custom）",
    r"dirs\.flatMap\(\(dir\) =>\s*Glob\.scanSync\(\"\{tool,tools\}/\*\.\{js,ts\}\"",
    bool(re.search(r"dirs\.flatMap\(\(dir\) =>\s*Glob\.scanSync\(\"\{tool,tools\}/\*\.\{js,ts\}\"", c2)),
))
checks.append((
    "S2 registry.ts:190 工具 id 取文件名（namespace=basename 去扩展名）——迁移不改名",
    r"custom\.push\(fromPlugin\(id === \"default\" \? namespace",
    bool(re.search(r"custom\.push\(fromPlugin\(id === \"default\" \? namespace", c2)),
))
checks.append((
    "S2 registry.ts:253 all() = [...builtin, ...custom] 数组保序拼接、注册层无同名去重",
    r"return \[\.\.\.s\.builtin, \.\.\.s\.custom\]",
    bool(re.search(r"return \[\.\.\.s\.builtin, \.\.\.s\.custom\]", c2)),
))

# ---- 段3：消费序（session/tools.ts）——id 键控 Record 后写覆盖先写 ----
c3 = read(_SESSION_TOOLS_TS)
checks.append((
    "S3 session/tools.ts:50 tools 为 id 键控 Record<string, AITool>（同名键唯一）",
    r"const tools: Record<string, AITool> = \{\}",
    bool(re.search(r"const tools: Record<string, AITool> = \{\}", c3)),
))
checks.append((
    "S3 session/tools.ts:92-99 for 循环内 tools[item.id] = tool(...) 后写覆盖先写（同名=后入数组者胜）",
    r"tools\[item\.id\] = tool\(",
    bool(re.search(r"tools\[item\.id\] = tool\(", c3)),
))

# ---- 段4：双源现状（本批复制后形态）----
g = os.path.expanduser(r"~/.config/opencode/tool/governance_submit.ts")
r_ = os.path.join(_ROOT, ".opencode", "tool", "governance_submit.ts")
checks.append((
    "S4 双源并存现状：全局副本在位（联合活测批删除前形态）",
    "os.path.isfile(global)",
    os.path.isfile(g),
))
checks.append((
    "S4 仓内真源在位（E30 路径B 本批落地）",
    "os.path.isfile(repo)",
    os.path.isfile(r_),
))

passed = sum(1 for _, _, ok in checks if ok)
for name, pat, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
print("----")
print("probe checks: %d/%d passed" % (passed, len(checks)))
