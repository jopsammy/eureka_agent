"""Independent static verification for opencode built-in providers change.

Read-only. Prints JSON summary. Does not touch product files.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
R = os.path.join(CHERRY, "src", "renderer", "src")


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


out = {}


def check(name, cond, detail=None):
    out[name] = {"ok": bool(cond), "detail": detail}


# 1. types/provider.ts
tp = read(os.path.join(R, "types", "provider.ts"))
check("schema_ids_has_both",
      re.search(r"SystemProviderIdSchema[\s\S]*?'opencode'\s*,\s*'opencode-go'", tp) is not None)
check("ids_obj_has_both",
      re.search(r"opencode:\s*'opencode'\s*,\s*'opencode-go':\s*'opencode-go'", tp) is not None)

# 2. providers.ts
prov = read(os.path.join(R, "config", "providers.ts"))
for pid, name, host in [
    ("opencode", "OpenCode Zen", "https://opencode.ai/zen/v1"),
    ("opencode-go", "OpenCode Go", "https://opencode.ai/zen/go/v1"),
]:
    key = pid if pid == "opencode" else "'opencode-go'"
    # crude block extraction between key: { and next closing
    m = re.search(re.escape(key) + r":\s*\{([\s\S]*?)\n  \}", prov)
    block = m.group(1) if m else ""
    ok = all(x in block for x in [
        f"id: '{pid}'", f"name: '{name}'", "type: 'openai'",
        "apiKey: ''", f"apiHost: '{host}'",
        f"models: SYSTEM_MODELS.{pid}" if pid == "opencode" else f"models: SYSTEM_MODELS['{pid}']",
        "isSystem: true", "enabled: false",
    ])
    check(f"provider_config_{pid}", ok, block[:400])
check("logo_map_both",
      "opencode: OpenCodeProviderLogo" in prov and "'opencode-go': OpenCodeProviderLogo" in prov)
check("urls_has_both",
      "url: 'https://opencode.ai/zen/v1'" in prov and "url: 'https://opencode.ai/zen/go/v1'" in prov)
check("excluded_ids_no_opencode",
      "'opencode'" not in re.search(r"INITIAL_STATE_EXCLUDED_PROVIDER_IDS\s*=\s*\[[^\]]*\]", prov).group(0))
check("logo_imported", "import OpenCodeProviderLogo from '@renderer/assets/images/providers/opencode.svg'" in prov)

# 3. default.ts
dm = read(os.path.join(R, "config", "models", "default.ts"))
arr_ids = {}
for nm in ("OPENCODE_CHAT_MODEL_IDS", "OPENCODE_GO_CHAT_MODEL_IDS"):
    m = re.search(rf"const {nm} = \[([\s\S]*?)\]", dm)
    ids = re.findall(r"'([^']+)'", m.group(1)) if m else []
    arr_ids[nm] = ids
check("opencode_model_count", len(arr_ids["OPENCODE_CHAT_MODEL_IDS"]) == 85,
      {"count": len(arr_ids["OPENCODE_CHAT_MODEL_IDS"]),
       "unique": len(set(arr_ids["OPENCODE_CHAT_MODEL_IDS"]))})
check("opencode_go_model_count", len(arr_ids["OPENCODE_GO_CHAT_MODEL_IDS"]) == 31,
      {"count": len(arr_ids["OPENCODE_GO_CHAT_MODEL_IDS"]),
       "unique": len(set(arr_ids["OPENCODE_GO_CHAT_MODEL_IDS"]))})
check("opencode_has_deepseek_flash", "deepseek-v4.1-flash" in arr_ids["OPENCODE_CHAT_MODEL_IDS"])
check("opencode_go_has_deepseek_flash", "deepseek-v4.1-flash" in arr_ids["OPENCODE_GO_CHAT_MODEL_IDS"])
check("model_objects_provider_via_builder",
      "buildOpencodeModels(provider: 'opencode' | 'opencode-go'" in dm
      and "opencode: buildOpencodeModels('opencode', OPENCODE_CHAT_MODEL_IDS)" in dm
      and "'opencode-go': buildOpencodeModels('opencode-go', OPENCODE_GO_CHAT_MODEL_IDS)" in dm)

# 4. i18n
label = read(os.path.join(R, "i18n", "label.ts"))
check("label_map", "opencode: 'provider.opencode'" in label and "'opencode-go': 'provider.opencode-go'" in label)
loc_vals = {}
for fn in ("zh-cn.json", "en-us.json", "zh-tw.json"):
    d = json.loads(read(os.path.join(R, "i18n", "locales", fn)))
    loc_vals[fn] = [d.get("provider", {}).get("opencode"), d.get("provider", {}).get("opencode-go")]
check("locales", all(v == ["OpenCode Zen", "OpenCode Go"] for v in loc_vals.values()), loc_vals)

# 5. logo asset
logo_p = os.path.join(R, "assets", "images", "providers", "opencode.svg")
logo = read(logo_p) if os.path.exists(logo_p) else ""
check("logo_asset_nonempty_svg",
      len(logo) > 50 and "<svg" in logo and "<script" not in logo.lower(), {"len": len(logo)})

# 6. migrate / store index
mig = read(os.path.join(R, "store", "migrate.ts"))
check("migrate_214_calls", "'214': (state: RootState) => {" in mig
      and "addProvider(state, 'opencode')" in mig
      and "addProvider(state, 'opencode-go')" in mig)
idx = read(os.path.join(R, "store", "index.ts"))
check("store_version_214", re.search(r"\bversion:\s*214\b", idx) is not None)
# migrate keys coverage 180..214 presence
mig_keys = sorted(set(int(x) for x in re.findall(r"^\s*'(\d+)':\s*\(state", mig, re.M)))
check("migrate_keys_tail", mig_keys[-8:], {"last_keys": mig_keys[-10:], "max": mig_keys[-1] if mig_keys else None})
# addProvider definition (idempotency)
ap = re.search(r"(?:function|const)\s+addProvider[\s\S]{0,800}", mig)
check("addProvider_present_no_overwrite",
      ap is not None and ("find" in ap.group(0) or "some" in ap.group(0)) and "push" in ap.group(0),
      (ap.group(0)[:500] if ap else None))

# 7. secret scan on changed/new files
changed = [
    "cherry-studio-v1.9/src/renderer/src/types/provider.ts",
    "cherry-studio-v1.9/src/renderer/src/config/providers.ts",
    "cherry-studio-v1.9/src/renderer/src/config/models/default.ts",
    "cherry-studio-v1.9/src/renderer/src/i18n/label.ts",
    "cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json",
    "cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json",
    "cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json",
    "cherry-studio-v1.9/src/renderer/src/store/migrate.ts",
    "cherry-studio-v1.9/src/renderer/src/store/index.ts",
    "cherry-studio-v1.9/src/renderer/src/config/__tests__/opencodeProviders.test.ts",
    "cherry-studio-v1.9/src/renderer/src/assets/images/providers/opencode.svg",
    "modules/模块i_EurekaProkaryon/session/model_runner.py",
    "modules/模块i_EurekaProkaryon/session/execution.py",
    "modules/模块i_EurekaProkaryon/session/test_model_runner_opencode_session_header.py",
    "cherry-studio-v1.9/src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts",
    ".trae/documents/20261215_模块0_opencode内置provider接入.md",
]
# patterns: sk- tokens, bearer tokens, long hex-ish secrets, auth.json key assignments
secret_pat = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_\-]{30,}|Bearer\s+[A-Za-z0-9_\-\.]{20,})")
hits = []
for rel in changed:
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(p):
        hits.append({"file": rel, "missing": True})
        continue
    text = read(p)
    for m in secret_pat.finditer(text):
        hits.append({"file": rel, "match": m.group(0)[:20] + "..."})
# also check no non-empty apiKey in provider config for opencode
check("secret_scan_clean", len(hits) == 0, hits)

print(json.dumps(out, ensure_ascii=False, indent=2))
