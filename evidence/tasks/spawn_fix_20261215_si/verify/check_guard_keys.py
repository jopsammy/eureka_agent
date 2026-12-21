import importlib.util
import os
import re

GC = r"D:\eureka_agent\modules\模块0_核适配层\guardian_config.py"
TS = r"D:\eureka_agent\cherry-studio-v1.9\src\main\services\EurekaInstanceLauncher.ts"

spec = importlib.util.spec_from_file_location("gc", GC)
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)
guard = gc.instance_guard_env("D:/eureka_agent", "self-iteration-20000")
guard_keys = set(guard.keys())

src = open(TS, encoding="utf-8").read()
m = re.search(r"const INSTANCE_STATE_ENV_KEYS = \[(.*?)\]\s*as const", src, re.S)
state_keys = re.findall(r"'([A-Z0-9_]+)'", m.group(1))
state_set = set(state_keys)

missing = sorted(guard_keys - state_set)
extra_target = [k for k in ("EUREKA_TARGET", "EUREKA_RENDERER", "EUREKA_MADOKA_ENABLED") if k in state_set]

out = {
    "guard_key_count": len(guard_keys),
    "state_key_count": len(state_keys),
    "guard_keys_missing_from_state_table": missing,
    "target_renderer_madoka_in_state_table": extra_target,
    "has_isolation": "EUREKA_ISOLATION" in state_set,
    "has_prokaryon_port": "EUREKA_PROKARYON_PORT" in state_set,
    "has_hsg_port": "EUREKA_HSG_PORT" in state_set,
    "has_truth_db": "EUREKA_TRUTH_DB" in state_set,
    "has_local_model_sidecar": "EUREKA_LOCAL_MODEL_SIDECAR" in state_set,
    "has_provider_keys_path": "EUREKA_PROVIDER_KEYS_PATH" in state_set,
    "all_guard_covered": len(missing) == 0,
}
import json
print(json.dumps(out, indent=2))
open(r"D:\eureka_agent\test_reports\spawn_fix_20261215_si\verify\guard_keys_check.json", "w", encoding="utf-8").write(
    json.dumps(out, indent=2, ensure_ascii=False))
