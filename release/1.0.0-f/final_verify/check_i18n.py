import json
import os

base = r"D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales"
res = {}
keys = ["eurekaHintTitle", "eurekaHintBody", "eurekaHintFallback", "eurekaHintJump"]
for name in ["zh-cn.json", "en-us.json", "zh-tw.json"]:
    p = os.path.join(base, name)
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    web = d.get("settings", {}).get("tool", {}).get("websearch", {})
    eur = d.get("settings", {}).get("eureka", {}).get("search", {})
    res[name] = {
        "valid_json": True,
        "eurekaHint": {k: (isinstance(web.get(k), str), web.get(k)) for k in keys},
        "all_hint_nonempty": all(isinstance(web.get(k), str) and len(web.get(k)) > 0 for k in keys),
        "deepseekHint_ok": isinstance(eur.get("deepseekHint"), str) and len(eur.get("deepseekHint", "")) > 20,
        "deepseekHint": eur.get("deepseekHint"),
    }
out = r"D:\eureka_agent\test_reports\release_1_0_0_f\final_verify\i18n_check.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
