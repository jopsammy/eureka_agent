# 兼容性校验：madoka_compiler 编译合并（纯函数、不落盘）后 explore allow 键位与压序保持
import io
import json
import os
import sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "modules"))
CFG = r"C:\Users\jopsa\.config\opencode\opencode.json"
OUT = r"D:\eureka_agent\test_reports\f19_live\e9r3b_config_durability_check.out.txt"

buf = []
def log(s):
    print(s)
    buf.append(s)

from 模块3_控制面闸门.madoka_compiler import merge_into_opencode, validate_permission_structure
from 模块3_控制面闸门.a3_declaration import DEFAULT_DECLARATIONS

config = json.load(open(CFG, encoding="utf-8"))
merged = merge_into_opencode(config, DEFAULT_DECLARATIONS)

log("=== explore permission BEFORE merge ===")
before = config["agent"]["explore"]["permission"]
log(json.dumps(before, ensure_ascii=False))

log("")
log("=== explore permission AFTER merge ===")
after = merged["agent"]["explore"]["permission"]
log(json.dumps(after, ensure_ascii=False))

log("")
log("=== assertions ===")
ok = True
for tool in ("write", "edit", "bash", "delete"):
    keys = list(after[tool].keys())
    first_ok = keys[0] == "*" and after[tool]["*"] == "allow"
    # deny 键均在 allow 之后（findLast 语义：deny 压 allow）
    deny_after = all(after[tool][k] == "deny" for k in keys[1:])
    log("%s: first=%r allow=%r deny_keys_after=%s" % (tool, keys[0], after[tool]["*"], deny_after))
    ok = ok and first_ok and deny_after

# 既有 deny 值一字不变（对 before/after 做逐键对比，允许新增键）
for tool in ("write", "edit", "bash", "delete"):
    for k, v in before[tool].items():
        if after[tool].get(k) != v:
            log("MISMATCH %s.%s: before=%r after=%r" % (tool, k, v, after[tool].get(k)))
            ok = False

try:
    validate_permission_structure(merged)
    log("validate_permission_structure(merged) = PASS")
except Exception as e:
    log("validate_permission_structure(merged) = FAIL: %s" % e)
    ok = False

log("")
log("DURABILITY_CHECK = %s" % ("PASS" if ok else "FAIL"))

io.open(OUT, "w", encoding="utf-8").write("\n".join(buf))
print("saved", OUT)
