import io
p = r"D:\eureka_agent\test_reports\f24\close_gap\b02_v02_case18_adapted.py"
t = io.open(p, encoding="utf-8").read()
old = 'target = f"probe-targets/f13_b4_ask_{rand}.schema.json"'
new = 'target = f"public/schema/f24_b4_ask_{rand}.schema.json"'
assert old in t, "anchor missing"
io.open(p, "w", encoding="utf-8").write(t.replace(old, new))
print("patched target")
