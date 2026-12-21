# -*- coding: utf-8 -*-
"""Read-only provider binding presence probe (booleans only; never prints the key)."""
import json
import os
import sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, ROOT)
import start_dev as SD  # noqa: E402

p = os.environ.get("EUREKA_PROVIDER_CONFIG_PATH") or SD.OPENCODE_PROVIDER_CONFIG
out = {"provider_config_default": SD.OPENCODE_PROVIDER_CONFIG,
       "resolved_path": p, "exists": os.path.isfile(p)}
if os.path.isfile(p):
    try:
        obj = json.load(open(p, encoding="utf-8"))
        prov = obj.get("provider") or {}
        entry = prov.get("Cherry-deepseek") if isinstance(prov, dict) else None
        opts = (entry or {}).get("options") or {}
        key = opts.get("apiKey")
        models = list((entry or {}).get("models") or {})
        out.update({
            "cherry_deepseek_present": isinstance(entry, dict),
            "api_key_present_nonempty": bool(isinstance(key, str) and key.strip()),
            "base_url_present": bool(opts.get("baseURL")),
            "models_keys": models[:8],
            "has_deepseek_model": any("deepseek" in str(m).lower() for m in models),
        })
    except Exception as exc:  # noqa: BLE001
        out["read_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
# also try the harness reader (does not print key)
try:
    cred = SD.read_provider_config()
    out["read_provider_config_ok"] = True
    out["read_provider_config_has_key"] = bool(cred.get("api_key"))
    out["read_provider_config_base_url_present"] = bool(cred.get("base_url"))
except Exception as exc:  # noqa: BLE001
    out["read_provider_config_ok"] = False
    out["read_provider_config_error"] = type(exc).__name__
print(json.dumps(out, ensure_ascii=True, indent=1))
