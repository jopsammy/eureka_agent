# -*- coding: utf-8 -*-
import os, sys
REPO = r"D:\eureka_agent"
SESSION = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session"
AEP = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\aep"
for _p in (SESSION, AEP, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from config import ExecConfig
import server
logger = server.setup_kernel_logging(None)
config = ExecConfig.from_env(env={})
try:
    server.log_startup_hint(logger, config)
finally:
    for _h in list(getattr(logger, "handlers", [])):
        try:
            _h.flush()
        except Exception:
            pass
        try:
            _h.close()
        except Exception:
            pass
print("LIVE_CHILD_OK")
