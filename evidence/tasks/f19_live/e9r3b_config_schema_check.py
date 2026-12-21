import io
import json
import subprocess

BIN = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
LOG = r"D:\eureka_agent\test_reports\f19_live\e9r3b_config_schema_check.log"

r = subprocess.run([BIN, "debug", "config"], cwd=r"D:\eureka_agent", capture_output=True, timeout=120)
out = r.stdout.decode("utf-8", errors="replace")
err = r.stderr.decode("utf-8", errors="replace")
ok = r.returncode == 0
parsed = None
explore_permission = None
try:
    parsed = json.loads(out)
    explore_permission = (((parsed.get("agent") or {}).get("explore") or {}).get("permission"))
except Exception as e:
    pass

buf = []
buf.append("rc=%s" % r.returncode)
buf.append("=== stderr ===")
buf.append(err[:2000])
buf.append("=== stdout parse ===")
if explore_permission is not None:
    buf.append(json.dumps({"explore.permission": explore_permission}, ensure_ascii=False, indent=2))
else:
    buf.append("stdout_len=%d (parse failed or no explore.permission)" % len(out))
    buf.append(out[:2000])
io.open(LOG, "w", encoding="utf-8").write("\n".join(buf))

print("rc=", r.returncode)
print("explore.permission keys:", list(explore_permission.keys()) if explore_permission else None)
if explore_permission:
    for k in ("write", "edit", "bash", "delete"):
        v = explore_permission.get(k)
        print(k, "first_key=", (list(v.keys())[0] if isinstance(v, dict) else v), "star=", (v.get("*") if isinstance(v, dict) else None))
    print("skill=", explore_permission.get("skill"))
print("log saved:", LOG)
