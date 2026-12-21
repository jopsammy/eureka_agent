import os, re
from datetime import datetime
ROOT = r"D:\eureka_agent"
RT = os.path.join(ROOT, "cherry-studio-v1.9", "resources", "runtime")
cut = datetime(2026, 12, 16, 0, 0, 0)
RUNTIME_MODULES = ['模块0_核适配层','模块1_治理事件日志','模块2_状态投影引擎','模块3_控制面闸门','模块5_独立评测调度','模块5p_Subagent治理域','模块6_人机信号网关','模块7_档位配置器','模块13_Homura-s-gun锚点契约','模块14_崔判官系统','模块17_anyaforger-system','模块i_EurekaProkaryon']
EXCL_DIRS = {'node_modules','tests','test','__tests__','evidence','bench','oracles','snapshots','__pycache__','.pytest_cache','_freeze','target','sandbox'}
EXCL_FILE_RE = [re.compile(p) for p in [r'\.(pyc|pyo|orig|log|tmp)$', r'\.db(-wal|-shm)?$', r'-(wal|shm)$', r'\.bak([.-].*)?$', r'^test_.*\.py$', r'_test\.py$', r'^conftest\.py$', r'^m17_test_helpers\.py$', r'\.(test|spec)\.[^.]+$']]
missing = []
for mod in RUNTIME_MODULES:
    base = os.path.join(ROOT, "modules", mod)
    for root, dirs, files in os.walk(base):
        relroot = os.path.relpath(root, os.path.join(ROOT, "modules")).replace("\\", "/")
        parts = relroot.split("/")
        # parts[0]=module, parts[1]=... ; exclude dirs anywhere below module, and module top-level data/
        dirs[:] = [d for d in dirs if d not in EXCL_DIRS and not d.startswith('.')]
        if len(parts) >= 2 and parts[1] == "data":
            dirs[:] = []
            continue
        for f in files:
            fp = os.path.join(root, f)
            try:
                if datetime.fromtimestamp(os.path.getmtime(fp)) <= cut:
                    continue
            except Exception:
                continue
            rel = os.path.relpath(fp, os.path.join(ROOT, "modules")).replace("\\", "/")
            if rel.startswith("模块13_Homura-s-gun锚点契约/ui/react/"):
                continue
            if any(p.search(f) for p in EXCL_FILE_RE):
                continue
            dst = os.path.join(RT, "modules", *rel.split("/"))
            if not os.path.exists(dst):
                missing.append(rel)
print("non-data changed files since 12-16 missing from staged runtime:", len(missing))
for m in sorted(missing):
    print("  MISSING", m)

# check local-module imports exist in staged runtime
local_names = ['activation','agent_registry','b7_protocol','builtin_tools','comm_health','config','core','errors','event','event_port','execution','extractors','f34_hang_guard','guardian_config','http_keepalive','ids','local_model_sidecar','model_runner','prompt_assembly','provider_dialects','provider_runner_pool','question_runtime','readmodel','search_manifest','settings','tool_intent','u0_capability_semantics_consumer','u0_log_rotation']
all_files = []
for root, dirs, files in os.walk(os.path.join(RT, "modules")):
    for f in files:
        if f.endswith(".py"):
            all_files.append(f[:-3])
missing_mods = [n for n in local_names if n not in all_files]
print("local import names not found as staged .py module:", missing_mods)
