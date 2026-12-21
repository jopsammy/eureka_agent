# -*- coding: utf-8 -*-
import sys, os
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "modules", "\u6a21\u57570_\u6838\u9002\u914d\u5c42"))
try:
    import u0_http_bridge as bridge
    routes = bridge._BridgeHandler._ROUTES
    bp2 = bridge._BridgeHandler._BP2_NATIVE_ROUTES
    print("ROUTES len =", len(routes))
    print("BP2 len =", len(bp2))
    print("BP2 patterns:")
    for p, m, h in bp2:
        print("   ", getattr(p, "pattern", p))
except Exception:
    import traceback; traceback.print_exc()

print("=== execution agent default check ===")
try:
    sys.path.insert(0, os.path.join(ROOT, "modules", "\u6a21\u5757i_EurekaProkaryon"))
    import session.execution as ex
    src = open(ex.__file__, encoding="utf-8").read()
    for i, line in enumerate(src.splitlines(), 1):
        if 'agent' in line and ('eureka' in line or 'default' in line.lower()) and ('get(' in line or 'or ' in line or '=' in line):
            print(i, line.strip()[:160])
except Exception:
    import traceback; traceback.print_exc()
