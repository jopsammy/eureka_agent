#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lead restart driver: restart shared kernel guardian (23336) so edited prepare_env
(SSE_POLL_MS=20 / ROUTER_* / DISCOVERY_INTERVAL_S=0.15 / DELTA_FLUSH_MS=20) loads.
Preserves DEEPSEEK_API_KEY by reading it from opencode.json into this process env
(the launcher inherits os.environ). Key value is NEVER printed.
"""
import os, sys, json, time

KEY_CFG = os.path.expanduser(r"~\.config\opencode\opencode.json")
KERNEL_DIR = r"D:\eureka_agent\modules"
TRUTH_DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
CONTRACT = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\provider_contract.json"
MODEL_REF = "Cherry-deepseek/deepseek-v4-flash"


def _load_key():
    cfg = json.load(open(KEY_CFG, encoding="utf-8"))
    prov = cfg.get("provider") or {}
    for name, c in prov.items():
        opts = (c or {}).get("options") or {}
        k = opts.get("apiKey")
        if isinstance(k, str) and k.strip():
            return k.strip()
    raise SystemExit("no apiKey in config providers")


def main():
    key = _load_key()
    os.environ["DEEPSEEK_API_KEY"] = key
    os.environ["PYTHONUTF8"] = "1"
    os.environ["PYTHONIOENCODING"] = "utf-8"
    if KERNEL_DIR not in sys.path:
        sys.path.insert(0, KERNEL_DIR)
    import importlib
    u = importlib.import_module("模块0_核适配层.u0_kernel_standalone")
    argvd = ["--restart", "--port", "23336", "--backend", "prokaryon",
             "--truth-db", TRUTH_DB, "--provider-contract", CONTRACT,
             "--model-ref", MODEL_REF, "--wait-ready", "50"]
    print("[driver] DEEPSEEK_API_KEY set (len=%d, not printed)" % len(key))
    rc = u.main(argvd)
    print("[driver] main rc=", rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
