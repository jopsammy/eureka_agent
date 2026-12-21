# -*- coding: utf-8 -*-
"""Read-only model-binding probe (F41 seed). Prints NO secrets (keys/tokens redacted)."""
import json
import os
import sqlite3
import urllib.request

ROOT = r"D:\eureka_agent"
UD = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "userData-70")
AGENTS_DB = os.path.join(UD, "Data", "agents.db")
SEED = os.path.join(UD, "eureka_config_seed.json")


def redact(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            lk = str(k).lower()
            if any(x in lk for x in ("key", "token", "secret", "authorization", "apikey")):
                out[k] = "<redacted>" if v else None
            else:
                out[k] = redact(v)
        return out
    if isinstance(obj, list):
        return [redact(v) for v in obj]
    return obj


res = {"agents_db": AGENTS_DB, "agents_db_exists": os.path.isfile(AGENTS_DB),
       "seed_path": SEED, "seed_exists": os.path.isfile(SEED)}

if os.path.isfile(SEED):
    try:
        s = json.load(open(SEED, encoding="utf-8"))
        provs = s.get("providers") or []
        res["seed"] = {
            "source": s.get("source"), "provider_id": s.get("provider_id"),
            "models_total": s.get("models_total"), "has_key": s.get("has_key"),
            "target_model": s.get("target_model"),
            "provider_models": [m.get("id") for m in (provs[0].get("models") or [])][:8]
            if provs else [],
        }
    except Exception as exc:  # noqa: BLE001
        res["seed_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])

if os.path.isfile(AGENTS_DB):
    try:
        con = sqlite3.connect("file:%s?mode=ro" % AGENTS_DB.replace("\\", "/"), uri=True)
        cols = [r[1] for r in con.execute("PRAGMA table_info(agents)")]
        res["agents_columns"] = cols
        rows = list(con.execute("SELECT * FROM agents LIMIT 5"))
        agent_rows = []
        for r in rows:
            d = dict(zip(cols, r))
            # only surface identity + model-bearing config (redacted)
            info = {}
            for k in ("id", "name", "type", "agent_type", "model"):
                if k in d:
                    info[k] = d[k]
            for k in ("configuration", "config", "settings", "options"):
                if k in d and d[k]:
                    try:
                        cfg = json.loads(d[k]) if isinstance(d[k], str) else d[k]
                        info[k] = redact(cfg)
                    except Exception:  # noqa: BLE001
                        info[k] = "<unparsed>"
            agent_rows.append(info)
        res["agents"] = agent_rows
        con.close()
    except Exception as exc:  # noqa: BLE001
        res["agents_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])

# kernel /config (runtime provider/agent/model); redacted
try:
    with urllib.request.urlopen("http://127.0.0.1:23342/config", timeout=6) as r:
        body = r.read().decode("utf-8", "replace")
    cfg = json.loads(body)
    # extract only structural model info
    agents = cfg.get("agent") if isinstance(cfg, dict) else None
    res["kernel_config_keys"] = sorted((cfg or {}).keys()) if isinstance(cfg, dict) else None
    res["kernel_config_agent_keys"] = (sorted(agents.keys())
                                       if isinstance(agents, dict) else None)
    eur = (agents or {}).get("eureka") if isinstance(agents, dict) else None
    if isinstance(eur, dict):
        res["kernel_eureka_model"] = eur.get("model")
        res["kernel_eureka_keys"] = sorted(eur.keys())
except Exception as exc:  # noqa: BLE001
    res["kernel_config_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])

print(json.dumps(res, ensure_ascii=True, indent=1))
