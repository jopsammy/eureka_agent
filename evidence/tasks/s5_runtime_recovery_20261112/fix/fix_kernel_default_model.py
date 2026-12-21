import json, os, shutil, sys, datetime

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CFG = os.path.expanduser(r"~/.config/opencode/opencode.json")
OUT = r"D:\eureka_agent\test_reports\s5_runtime_recovery_20261112\fix"
os.makedirs(OUT, exist_ok=True)
ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
bak = os.path.join(OUT, "opencode.config.bak_%s.json" % ts)
shutil.copy2(CFG, bak)

d = json.load(open(CFG, encoding="utf-8"))
before = d.get("model")
prov = (d.get("provider") or {}).get("Cherry-deepseek") or {}
models = list((prov.get("models") or {}).keys())

target = None
if "deepseek-v4-flash" in models:
    target = "Cherry-deepseek/deepseek-v4-flash"
elif models:
    target = "Cherry-deepseek/" + models[0]

d["model"] = target
tmp = CFG + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
os.replace(tmp, CFG)

print(json.dumps({"backup": bak, "model_before": before, "model_after": target, "provider_models": models,
                  "changed": before != target}, ensure_ascii=False))
