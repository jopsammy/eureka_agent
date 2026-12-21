# -*- coding: utf-8 -*-
"""F05-D10 pre/post snapshot: port LISTEN owners + avail RAM. Read-only."""
import ctypes
import json
import sys

import psutil

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PORTS = [4096, 8770, 23333, 5220, 9380, 23380]


def owners(port):
    pids = set()
    try:
        for c in psutil.net_connections(kind="tcp"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port:
                if c.pid:
                    pids.add(c.pid)
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, exc)}
    return sorted(pids)


class MS(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


m = MS()
m.dwLength = ctypes.sizeof(MS)
ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))

print(json.dumps({"ports": {str(p): owners(p) for p in PORTS},
                  "avail_mb": round(m.ullAvailPhys / 1048576, 1)}, ensure_ascii=False, indent=1))
