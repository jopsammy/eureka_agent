# -*- coding: utf-8 -*-
import sys, os
ROOT = r"D:\eureka_agent"
MODS = os.path.join(ROOT, "modules")
sys.path.insert(0, MODS)
pkg = "\u6a21\u57570_\u6838\u9002\u914d\u5c42"
bridge = __import__(pkg + ".u0_http_bridge", fromlist=["_BridgeHandler"])
routes = bridge._BridgeHandler._ROUTES
bp2 = bridge._BridgeHandler._BP2_NATIVE_ROUTES
print("ROUTES len =", len(routes))
print("BP2 len =", len(bp2))
print("BP2 patterns:")
for p, m, h in bp2:
    print("  %-6s %s" % (m, getattr(p, "pattern", p)))
