import io

p = r"D:\eureka_agent\mdlt\RUN_20261116T080226Z\recon_model_picker.py"
s = io.open(p, encoding="utf-8").read()
old = 'pick = next((c for c in cands if c["w"] > 0'
new = 'pick = next((c for c in cands if c["tag"] == "BUTTON" and c["w"] > 0'
assert old in s, "missing"
io.open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
print("patched")
