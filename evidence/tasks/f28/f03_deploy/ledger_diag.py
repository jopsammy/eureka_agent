import os, json, sys
sys.path.insert(0, r"d:\eureka_agent\modules")
import importlib
led = importlib.import_module("\u6a21\u57570_\u6838\u9002\u914d\u5c42.u0_capability_ledger")
led.reset_cache()
rows = led.active_rows()
compacts = {k:v for k,v in rows.items() if k.startswith("cap.compact")}
p = led.ledger_path()
raw = open(p, encoding="utf-8").read().splitlines() if os.path.isfile(p) else []
legacy_raw = [l for l in raw if '"key": "cap.compact' in l and 'content-v2' not in l]
print("LEDGER_PATH", p)
print("RAW_LINES", len(raw))
print("ACTIVE_TOTAL", len(rows))
print("ACTIVE_COMPACT", len(compacts))
for k,v in compacts.items():
    print("ACTIVE_KEY", k, "legacy=", led.is_legacy_compact_key(k))
print("RAW_LEGACY_COMPACT_LINES", len(legacy_raw))
active_legacy = [k for k in compacts if led.is_legacy_compact_key(k)]
print("ACTIVE_LEGACY_COMPACT", len(active_legacy))
print("EXPECTED_TOMBSTONES", len(active_legacy))
