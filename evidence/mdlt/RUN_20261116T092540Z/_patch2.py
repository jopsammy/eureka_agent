import io

p = r"D:\eureka_agent\mdlt\RUN_20261116T092540Z\recon_new_session.py"
s = io.open(p, encoding="utf-8").read()
old = r"|\u002B"
new = "|[+]"
assert old in s, "pattern missing"
io.open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
print("patched")
