import os, sys, threading, tempfile, json
_PKG = r"D:\eureka_agent\modules"
if _PKG not in sys.path: sys.path.insert(0, _PKG)
os.environ["EUREKA_B7_DIR"] = tempfile.mkdtemp(prefix="probe_b7_")
os.environ["EUREKA_B7_ENGINE"] = "ldr"
import 模块0_核适配层.u0_http_bridge as bridge
srv = bridge.create_bridge_server("127.0.0.1", 0)
t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
import httpx
for tenv in (True, False):
    try:
        r = httpx.get(base + "/healthz", timeout=5.0, trust_env=tenv)
        print("trust_env=%s status=%s ctype=%r len=%d body=%r" % (tenv, r.status_code, r.headers.get("content-type"), len(r.content), r.text[:160]))
    except Exception as e:
        print("trust_env=%s ERR %r" % (tenv, e))
srv.shutdown(); srv.server_close()
