import sys, os, json, time, urllib.request

ROOT = r"D:\eureka_agent"
MODULES = os.path.join(ROOT, "modules")
sys.path.insert(0, MODULES)
pp = os.environ.get("PYTHONPATH", "")
os.environ["PYTHONPATH"] = MODULES + ((os.pathsep + pp) if pp else "")

from 模块0_核适配层 import u0_bridge_standalone as ubridge

guard = r"D:\eureka_agent\test_reports\bridge_standalone_guard.json"
sidecar = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
log_dir = r"D:\eureka_agent\modules\模块0_核适配层\data\logs"
stderr = r"D:\eureka_agent\test_reports\bridge_stderr.log"
events = r"D:\eureka_agent\test_reports\bridge_standalone_events.log"

env_extra = {"EUREKA_KERNEL_BACKEND": "prokaryon",
             "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:23336"}
try:
    env_extra.update(ubridge.resolve_ledger_env({}))
except Exception as e:
    env_extra["_ledger_env_err"] = repr(e)

try:
    res = ubridge.launch_detached(port=8770, guard_path=guard, sidecar_path=sidecar,
                                  log_dir=log_dir, stderr_path=stderr, events_path=events,
                                  env_extra=env_extra, wait_ready_s=8.0)
except Exception as e:
    res = {"launched": False, "reason": "exception:%r" % e}

out = {"launch": res}

def health(port=8770):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/healthz" % port, timeout=3) as r:
            return r.status, r.read(160).decode("utf-8", "replace")
    except Exception as e:
        return None, repr(e)

ok = False
for i in range(45):
    st, body = health()
    if st == 200:
        out["healthz"] = {"status": st, "body": body, "waited_s": i}
        ok = True
        break
    time.sleep(1)

if not ok:
    out["healthz"] = {"status": None, "body": body if 'body' in dir() else None}

# guard record now
try:
    out["guard_record"] = json.load(open(guard, encoding="utf-8"))
except Exception as e:
    out["guard_record"] = {"err": repr(e)}
try:
    out["sidecar"] = json.load(open(sidecar, encoding="utf-8"))
except Exception as e:
    out["sidecar"] = {"err": repr(e)}

out["ok"] = ok
print(json.dumps(out, ensure_ascii=True, indent=2, default=str))
sys.exit(0 if ok else 1)
