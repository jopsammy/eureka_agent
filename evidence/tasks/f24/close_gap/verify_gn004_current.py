# -*- coding: utf-8 -*-
"""f24 close_gap: GN-004 现状验证器 v2（假阳性证明 + 声明/runtime 分叉登记）
- 权威 runtime（~/.config/opencode/opencode.json）+ A3 声明（a3_declaration.py）应为 E3 平齐态。
- module5 GN-004_config.json 仍是 S3b 旧声明（write * deny）→ 真实分叉登记（gate）。
只读。
"""
import json, os, re, sys
ROOT = r"D:\eureka_agent"
CFG = os.path.join(ROOT, "modules", "模块5_独立评测调度", "agent_config", "GN-004", "GN-004_config.json")
KCFG = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
A3 = os.path.join(ROOT, "modules", "模块3_控制面闸门", "a3_declaration.py")
cfg = json.load(open(CFG, encoding="utf-8"))
kc = json.load(open(KCFG, encoding="utf-8"))
perm_k = kc["agent"]["GN-004"]["permission"]
entries = {(e["action"], e["resource"]): e["effect"] for e in cfg["permissions"]}
def ev(rules, action, resource):
    if isinstance(rules, str): return rules
    res = None
    for pat, eff in rules.items():
        rx = "^" + re.escape(pat).replace(r"\*\*", ".*").replace(r"\*", ".*") + "$"
        if re.match(rx, resource): res = eff
    return res
checks = []
def ck(n, c, d=""): checks.append((n, bool(c), d))
wr = perm_k.get("write", {}); er = perm_k.get("edit", {})
# runtime（权威）
ck("runtime_no_blanket_write_star_deny", "**" not in wr and "*" not in wr)
ck("runtime_write_sandbox_allow", ev(wr, "write", "sandbox/verify.py") == "allow")
ck("runtime_write_sandbox_public_deny", ev(wr, "write", "sandbox/public/x") == "deny")
ck("runtime_write_public_deny", ev(wr, "write", "public/x") == "deny")
ck("runtime_write_anchors_deny", ev(wr, "write", ".anchors/x") == "deny")
ck("runtime_edit_sandbox_allow", ev(er, "edit", "sandbox/verify.py") == "allow")
ck("runtime_edit_public_deny", ev(er, "edit", "public/x") == "deny")
ck("runtime_read_all_allow", ev(perm_k.get("read", {}), "read", "modules/x") == "allow")
ck("runtime_bash_all_allow", ev(perm_k.get("bash", {}), "bash", "pytest -q") == "allow")
ck("runtime_bash_public_deny", ev(perm_k.get("bash", {}), "bash", "echo > public/x") == "deny")
ck("runtime_delete_public_deny", ev(perm_k.get("delete", {}), "delete", "public/x") == "deny")
ck("runtime_task_allow", ev(perm_k.get("task", {}), "task", "eureka") == "allow")
# A3 声明（权威声明层）
a3 = open(A3, encoding="utf-8").read()
ck("a3_no_gn004_write_star_deny", '{"agent": "GN-004", "action": "write", "resource": "*", "effect": "deny"}' not in a3)
ck("a3_gn004_write_sandbox_allow", '{"agent": "GN-004", "action": "write", "resource": "sandbox/**", "effect": "allow"}' in a3)
ck("a3_gn004_run_public_deny", '{"agent": "GN-004", "action": "run", "resource": "public/**", "effect": "deny"}' in a3)
# module5 旧声明分叉登记（非判绿项，登记）
ck("finding_module_config_still_stale_write_star_deny", ("write", "*") in entries and entries[("write", "*")] == "deny",
   "module5 GN-004_config.json 仍为 write * deny（S3b 旧声明）")
ck("finding_module_config_has_sandbox_allow", entries.get(("write", "sandbox/**")) == "allow")
# 旧测试断言的反事实（证明它们与 E3 后 runtime/A3 不符）
old = {
  "read ** allow": perm_k.get("read", {}).get("**") == "allow",
  "bash ** allow": perm_k.get("bash", {}).get("**") == "allow",
  "write ** deny": wr.get("**") == "deny",
  "edit ** deny": er.get("**") == "deny",
  "delete == 'deny'": perm_k.get("delete") == "deny",
  "decl write * deny": '{"agent": "GN-004", "action": "write", "resource": "*", "effect": "deny"}' in a3,
}
for k, v in old.items():
    ck("old_expectation_false::" + k, not v, "old assertion holds" if v else "false as expected")
bad = [c for c in checks if not c[1]]
print("checks", len(checks), "failed", len(bad))
for n, ok, d in checks:
    print(("PASS " if ok else "FAIL ") + n + (" | " + d if d else ""))
sys.exit(1 if bad else 0)
