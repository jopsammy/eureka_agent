# -*- coding: utf-8 -*-
"""P4 第二阶段（F3 落地）：内核 config canonical 落地。

背景：P4 代码阶段已在 a3_declaration 补 GN-004 `write sandbox/public/** deny`（后置），
但核 runtime 配置（~/.config/opencode/opencode.json）仍是旧键序（sandbox/public deny 在
sandbox/** allow 之前）→ 核 findLast「末条命中者胜」下宽 allow 反压。原 `--production-apply`
的 merge 对既有键位是**不动点**（dict.update 保留键位），直接 apply 静默 no-op。

本脚本做法（F3：整键替换 + 幂等复核）：
  1. 改前备份 + sha256；
  2. 删除核 config 中 agent.GN-004.permission.write/edit 两个工具键（旧键序 + 陈旧小写 d:/ 键）；
  3. 经 madoka_compiler.merge_into_opencode(DEFAULT_DECLARATIONS) 重编译 → 该工具键以 canonical
     键序（sandbox/** allow 在前、sandbox/public/** deny 在后）整键重建；
  4. validate_permission_structure + 幂等复核 merge(remediated)==remediated；
  5. findLast 复算验证（GN-004/eureka/Geass/Homura 关键判据）；
  6. 原子写回。

只写核 config（- - 已获人类批准「按 A 修复」的范围）+ f24 证据目录。
"""
import hashlib
import importlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime

ROOT = r"D:\eureka_agent"
KCFG = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
EVID = os.path.join(ROOT, "test_reports", "f24", "close_gap")
BAK = os.path.join(EVID, "p4p5_presnap")
sys.path.insert(0, os.path.join(ROOT, "modules"))
mc = importlib.import_module("模块3_控制面闸门.madoka_compiler")
a3 = importlib.import_module("模块3_控制面闸门.a3_declaration")
DECL = a3.DEFAULT_DECLARATIONS


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def ev(rules, resource):
    """findLast 复算（同 verify_gn004_current.py 的口径）。"""
    if isinstance(rules, str):
        return rules
    res = None
    for pat, eff in rules.items():
        rx = "^" + re.escape(pat).replace(r"\*\*", ".*").replace(r"\*", ".*") + "$"
        if re.match(rx, resource):
            res = eff
    return res


ts = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = os.path.join(BAK, "opencode.json.stage2_bak_%s" % ts)
os.makedirs(BAK, exist_ok=True)
shutil.copy2(KCFG, backup)
before_sha = sha256(backup)
print("[backup]", backup, before_sha)

cfg = json.load(open(KCFG, encoding="utf-8"))
gn = cfg["agent"]["GN-004"]["permission"]
print("[before] GN-004 write keys:", list(gn.get("write", {}).keys()))
print("[before] findLast(write, sandbox/public/x) =", ev(gn["write"], "sandbox/public/x"))

# 1) 删除 GN-004 write/edit 工具键（旧键序 + 陈旧小写键）
for tool in ("write", "edit"):
    gn.pop(tool, None)

# 2) 重编译合并（该工具键整键重建为 canonical）
remediated = mc.merge_into_opencode(cfg, DECL)
mc.validate_permission_structure(remediated)

# 3) 幂等复核
idem = mc.merge_into_opencode(remediated, DECL)
idem_ok = (idem == remediated)
print("[idempotency] merge(remediated)==remediated :", idem_ok)
if not idem_ok:
    raise SystemExit("IDEMPOTENCY FAILED")

gn2 = remediated["agent"]["GN-004"]["permission"]
print("[after] GN-004 write keys:", list(gn2["write"].keys()))
print("[after] GN-004 edit keys :", list(gn2["edit"].keys()))

# 4) findLast 复算验证
cases = [
    ("GN-004", "write", "sandbox/public/x", "deny"),
    ("GN-004", "edit", "sandbox/public/x", "deny"),
    ("GN-004", "write", "sandbox/verify.py", "allow"),
    ("GN-004", "write", "public/x", "deny"),
    ("GN-004", "write", ".anchors/x", "deny"),
    ("eureka", "write", "sandbox/public/x", "deny"),
    ("Geass", "write", "sandbox/public/x", "allow"),
    ("Geass", "write", "public/x", "allow"),
    ("Homura", "write", ".anchors/x", "allow"),
    ("Homura", "write", "public/x", "deny"),
    ("general", "write", "sandbox/public/x", "deny"),
    ("explore", "write", "sandbox/public/x", "deny"),
]
allok = True
print("[verify] findLast:")
for agent, tool, res, exp in cases:
    rules = remediated["agent"].get(agent, {}).get("permission", {}).get(tool, {})
    got = ev(rules, res)
    ok = (got == exp)
    allok = allok and ok
    print("  %-8s %-5s %-20s -> %-5s (exp %s) %s" % (agent, tool, res, got, exp, "OK" if ok else "MISMATCH"))
if not allok:
    raise SystemExit("VERIFY FAILED — not writing")

# 5) 原子写回
directory = os.path.dirname(os.path.abspath(KCFG))
fd, tmp = tempfile.mkstemp(prefix=".madoka-p4-", suffix=".json", dir=directory)
with os.fdopen(fd, "w", encoding="utf-8") as fh:
    json.dump(remediated, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
    fh.flush()
    os.fsync(fh.fileno())
os.replace(tmp, KCFG)

after_sha = sha256(KCFG)
print("[written]", KCFG, after_sha)
print("[changed]", before_sha != after_sha)
