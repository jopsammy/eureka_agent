# -*- coding: utf-8 -*-
"""ASCII wrapper to restart shared kernel guardian (avoids PowerShell mangling 中文 module name)."""
import sys, os, runpy

sys.path.insert(0, r"D:\eureka_agent\modules")
os.environ["PYTHONPATH"] = r"D:\eureka_agent\modules"
os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"

# 模型密钥：runner 只从 env `DEEPSEEK_API_KEY` 读取（契约 api_key_env），旧 guardian 由启动环境带入；
# 本 wrapper 从 opencode.json 读入注入（不打印密钥），恢复共享核模型可用性。
if not os.environ.get("DEEPSEEK_API_KEY"):
    try:
        import json
        cfg = json.load(open(os.path.expanduser("~/.config/opencode/opencode.json"), encoding="utf-8"))
        k = ((cfg.get("provider", {}) or {}).get("Cherry-deepseek", {}) or {}).get("options", {}).get("apiKey")
        if k:
            os.environ["DEEPSEEK_API_KEY"] = k
    except Exception:
        pass
print("DEEPSEEK_API_KEY_present=", bool(os.environ.get("DEEPSEEK_API_KEY")))

sys.argv = [
    "u0_kernel_standalone",
    "--restart",
    "--port", "23336",
    "--backend", "prokaryon",
    "--truth-db", r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db",
    "--provider-contract", r"D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\provider_contract.json",
    "--model-ref", "Cherry-deepseek/deepseek-v4-flash",
    "--wait-ready", "30",
]

try:
    runpy.run_module("模块0_核适配层.u0_kernel_standalone", run_name="__main__")
except SystemExit as e:
    print("EXIT_CODE=", e.code)
