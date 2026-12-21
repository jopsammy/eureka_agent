# -*- coding: utf-8 -*-
"""W4 调试：复算 verify_gn004_current.py 的 ev 求值，定位 2 个 FAIL 成因。只读。"""
import json, os, re

KCFG = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
kc = json.load(open(KCFG, encoding="utf-8"))
perm_k = kc["agent"]["GN-004"]["permission"]


def ev(rules, resource):
    if isinstance(rules, str):
        return rules
    res = None
    for pat, eff in rules.items():
        rx = "^" + re.escape(pat).replace(r"\*\*", ".*").replace(r"\*", ".*") + "$"
        if re.match(rx, resource):
            res = eff
    return res


wr = perm_k.get("write", {})
er = perm_k.get("edit", {})
print("== write keys order ==")
for k in wr:
    print("  ", repr(k), "->", wr[k])
print("ev write sandbox/public/x =", ev(wr, "sandbox/public/x"))
print("ev write D:/eureka_agent/sandbox/public/x =", ev(wr, "D:/eureka_agent/sandbox/public/x"))
print("ev write d:/eureka_agent/sandbox/public/x =", ev(wr, "d:/eureka_agent/sandbox/public/x"))
print()
print("== bash keys order ==")
for k in perm_k.get("bash", {}):
    print("  ", repr(k), "->", perm_k["bash"][k])
print("ev bash 'echo > public/x' =", ev(perm_k.get("bash", {}), "echo > public/x"))
print("ev bash 'public/x' =", ev(perm_k.get("bash", {}), "public/x"))
print()
print("== edit keys order ==")
for k in er:
    print("  ", repr(k))
print("ev edit sandbox/public/x =", ev(er, "sandbox/public/x"))
