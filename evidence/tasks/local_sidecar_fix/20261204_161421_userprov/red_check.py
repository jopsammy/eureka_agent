# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session")
import model_runner as mr

base = r"D:\eureka_agent\test_reports\local_sidecar_fix\20261204_161421_userprov"
nc = os.path.join(base, "contract_without_localtest.json")
wc = os.path.join(base, "contract_with_localtest.json")
env = {"EUREKA_LOCAL_API_KEY": "dummy", "DEEPSEEK_API_KEY": "k"}

try:
    mr.ModelRunner.from_provider_contract(nc, "Cherry-localtest:qwen2.5-0.5b-instruct-q3_k_m", env)
    print("RED: UNEXPECTED OK")
except mr.ProviderContractError as e:
    print("RED contract_without_localtest ->", e.code)

r = mr.ModelRunner.from_provider_contract(wc, "Cherry-localtest:qwen2.5-0.5b-instruct-q3_k_m", env)
print("GREEN contract_with_localtest -> base_url=", r.base_url, "key_present=", bool(r._api_key))
