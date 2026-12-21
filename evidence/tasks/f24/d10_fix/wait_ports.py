# -*- coding: utf-8 -*-
"""Wait until offset ports LISTEN (bounded). Read-only."""
import json
import sys
import time

import psutil

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PORTS = [5220, 9380, 23380]


def listening(port):
    try:
        for c in psutil.net_connections(kind="tcp"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port:
                return True
    except Exception:  # noqa: BLE001
        return False
    return False


deadline = time.monotonic() + 200
while time.monotonic() < deadline:
    state = {p: listening(p) for p in PORTS}
    if all(state.values()):
        print(json.dumps({"ok": True, "state": state, "elapsed_s": round(200 - (deadline - time.monotonic()), 1)}))
        sys.exit(0)
    time.sleep(3)
print(json.dumps({"ok": False, "state": {p: listening(p) for p in PORTS}}))
sys.exit(1)
