import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
c = CDP(port=9333).connect()
c.send("Runtime.enable")
out = {}
try:
    st = c.evaluate("(async()=>{ try { return JSON.stringify(await window.api.apiServer.getStatus()); } catch(e){ return 'ERR:'+e; } })()", await_promise=True)
    out["getStatus"] = st
except Exception as e:
    out["getStatus_err"] = str(e)
try:
    cfg = c.evaluate("(async()=>{ try { return JSON.stringify(await window.api.apiServer.getConfig()); } catch(e){ return 'ERR:'+e; } })()", await_promise=True)
    out["getConfig"] = cfg
except Exception as e:
    out["getConfig_err"] = str(e)
print(json.dumps(out, ensure_ascii=False, indent=1))
c.close()
