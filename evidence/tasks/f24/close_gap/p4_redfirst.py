# -*- coding: utf-8 -*-
"""P4 红先证（两跑制）：新增 GN-004 write sandbox/public deny 断言的区分力证明。

两跑制：
- RED = 反事实断言（故意断言错的期望）→ 期望 AssertionError；
- GREEN = 正向断言 → 期望通过。

覆盖两层：
1) A3 声明层（a3.evaluate）：反事实 expected=allow → AssertionError；
2) 编译层（madoka_compiler 键序 + 核 findLast 语义复刻）：用「删去 P4 补口声明」
   的旧声明集做反事实（旧键序 sandbox/public deny 在 sandbox/** allow 之前 →
   findLast=allow）→ 断言 deny 期望 AssertionError；新声明集正向断言通过。

只读：安装声明到本进程内存注册表，不写任何文件。
"""
import re
import sys

sys.path.insert(0, r"D:\eureka_agent\modules")

import importlib

a3 = importlib.import_module("模块3_控制面闸门.a3_declaration")
mc = importlib.import_module("模块3_控制面闸门.madoka_compiler")

_FAILS = []


def record(name: str, ok: bool, detail: str) -> None:
    print(("PASS " if ok else "FAIL ") + f"{name} | {detail}")
    if not ok:
        _FAILS.append(name)


def ctx(agent, action, resource):
    return {"agent": agent, "action": action, "resource": resource, "session_id": "ses_p4_redfirst"}


def _kernel_findlast(rules, value):
    """核 Permission.evaluate findLast 语义复刻（标定同 test_madoka_compiler._kernel_findlast）。"""
    result = None
    for pattern, effect in rules.items():
        escaped = re.sub(r"[.+^${}()|[\]\\]", r"\\\g<0>", pattern).replace("*", ".*").replace("?", ".")
        if re.match("^" + escaped + "$", value, re.S):
            result = effect
    return result


# ---- 1) A3 声明层：红（反事实 expected=allow）→ 绿（正向 expected=deny） ----
a3.install_default_declarations()
value = a3.evaluate(ctx("GN-004", "write", "sandbox/public/x"))
try:
    assert value == "allow", "red-side counterfactual expected to raise"
    record("A3_red_counterfactual_expected_allow", False, f"无 AssertionError（判据可能恒真），实际值={value!r}")
except AssertionError as exc:
    record("A3_red_counterfactual_expected_allow", True, f"AssertionError 如期（实际值={value!r}）: {exc}")
try:
    assert value == "deny", f"green-side positive assert failed: {value!r}"
    record("A3_green_positive_expected_deny", True, f"实际值={value!r}")
except AssertionError as exc:
    record("A3_green_positive_expected_deny", False, f"正向断言失败: {exc}")

# ---- 2) 编译层：旧声明集（删 P4 补口）红 / 新声明集绿 ----
new_decl = {"agent": "GN-004", "action": "write", "resource": "sandbox/public/**", "effect": "deny"}
old_decls = [d for d in a3.DEFAULT_DECLARATIONS if d != new_decl]
record(
    "decl_set_derivation",
    len(a3.DEFAULT_DECLARATIONS) - len(old_decls) == 1,
    f"new={len(a3.DEFAULT_DECLARATIONS)} old={len(old_decls)}",
)


def _gn004_write_rules(decls):
    ruleset = mc.compile_ruleset(decls)
    return ruleset["agent"]["GN-004"]["permission"]["write"]


old_rules = _gn004_write_rules(old_decls)
old_keys = list(old_rules.keys())
old_val = _kernel_findlast(old_rules, "sandbox/public/x")
record(
    "compiler_old_key_order_broken",
    old_keys.index("sandbox/public/**") < old_keys.index("sandbox/**"),
    f"旧序：sandbox/public/**@{old_keys.index('sandbox/public/**')} 在 sandbox/**@{old_keys.index('sandbox/**')} 之前（宽 allow 反压）",
)
try:
    assert old_val == "deny", "red-side: old set must NOT satisfy deny"
    record("compiler_red_old_set_deny_assert", False, f"旧集竟然也 deny（无区分力），值={old_val!r}")
except AssertionError as exc:
    record("compiler_red_old_set_deny_assert", True, f"旧集断言 deny 如期 AssertionError（findLast={old_val!r}）: {exc}")

new_rules = _gn004_write_rules(a3.DEFAULT_DECLARATIONS)
new_keys = list(new_rules.keys())
new_val = _kernel_findlast(new_rules, "sandbox/public/x")
verify_val = _kernel_findlast(new_rules, "sandbox/verify.py")
record(
    "compiler_green_key_order",
    new_keys.index("sandbox/**") < new_keys.index("sandbox/public/**"),
    f"新序：sandbox/**@{new_keys.index('sandbox/**')} < sandbox/public/**@{new_keys.index('sandbox/public/**')}",
)
record("compiler_green_sandbox_public_deny", new_val == "deny", f"findLast(sandbox/public/x)={new_val!r}")
record("compiler_green_sandbox_verify_allow", verify_val == "allow", f"findLast(sandbox/verify.py)={verify_val!r}")

print("----")
print("redfirst", "OK" if not _FAILS else f"FAILED: {_FAILS}")
sys.exit(1 if _FAILS else 0)
