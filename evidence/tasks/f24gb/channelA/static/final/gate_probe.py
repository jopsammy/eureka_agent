# -*- coding: utf-8 -*-
"""Final integration leaf: environment fingerprint + contract hash manifest.

Writes:
  final/env_fingerprint_final.json
  final/env_fingerprint_final.txt
  final/contract_hashes.json

Read-only against public/**, cherry, modules. No product writes.
"""
import hashlib
import json
import os
import platform
import re
import subprocess
import sys

ROOT = r"D:\eureka_agent"
FINAL = os.path.join(ROOT, "test_reports", "f24gb", "channelA", "static", "final")
PUBLIC_SCHEMA = os.path.join(ROOT, "public", "schema")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def collect(root):
    out = {}
    for base, _, files in os.walk(root):
        for fn in files:
            p = os.path.join(base, fn)
            rel = os.path.relpath(p, ROOT).replace("\\", "/")
            try:
                st = os.stat(p)
            except OSError:
                continue
            out[rel] = {"sha256": sha256_file(p), "mtime": st.st_mtime, "size": st.st_size}
    return out


def ver_from_pkg(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("version")
    except Exception:
        return None


def mem_mb():
    try:
        import ctypes
        from ctypes import wintypes

        class M(ctypes.Structure):
            _fields_ = [
                ("dwLength", wintypes.DWORD),
                ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        m = M()
        m.dwLength = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.ullAvailPhys / 1048576, 1), round(m.ullTotalPhys / 1048576, 1), m.dwMemoryLoad
    except Exception as e:
        return None, None, str(e)


def py_version():
    return sys.version.split()[0]


def pytest_version():
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "--version"], capture_output=True, text=True)
        m = re.search(r"pytest\s+([\d.]+)", p.stdout or "")
        return m.group(1) if m else None
    except Exception:
        return None


def node_version():
    try:
        p = subprocess.run(["node", "--version"], capture_output=True, text=True)
        return (p.stdout or "").strip() or None
    except Exception:
        return None


def main():
    os.makedirs(FINAL, exist_ok=True)
    avail, total, load = mem_mb()
    env = {
        "captured_at_local": None,
        "os": platform.platform(),
        "python": py_version(),
        "pytest": pytest_version(),
        "node": node_version(),
        "cpu": platform.machine(),
        "mem_avail_mb": avail,
        "mem_total_mb": total,
        "mem_load_pct": load,
        "vitest_cherry": ver_from_pkg(os.path.join(ROOT, "cherry-studio-v1.9", "node_modules", "vitest", "package.json")),
        "vitest_m8": ver_from_pkg(os.path.join(ROOT, "modules", "模块8_IDE协同面", "node_modules", "vitest", "package.json")),
        "vitest_m9": ver_from_pkg(os.path.join(ROOT, "modules", "模块9_IDE监视宿主", "node_modules", "vitest", "package.json")),
        "vitest_m10": ver_from_pkg(os.path.join(ROOT, "modules", "模块10_黑盒真相感知", "node_modules", "vitest", "package.json")),
    }
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK')"],
                           capture_output=True, text=True)
        env["captured_at_local"] = (p.stdout or "").strip()
    except Exception:
        pass

    contracts = collect(PUBLIC_SCHEMA)
    # combined digest over sorted relpath + sha
    h = hashlib.sha256()
    for rel in sorted(contracts):
        h.update(rel.encode("utf-8"))
        h.update(contracts[rel]["sha256"].encode("ascii"))
    contract_manifest = {
        "scope": "public/schema/**",
        "algorithm": "sha256",
        "file_count": len(contracts),
        "combined_digest": h.hexdigest().upper(),
        "max_mtime": max((v["mtime"] for v in contracts.values()), default=None),
        "files": contracts,
    }

    with open(os.path.join(FINAL, "env_fingerprint_final.json"), "w", encoding="utf-8") as f:
        json.dump(env, f, ensure_ascii=False, indent=2)
    with open(os.path.join(FINAL, "contract_hashes.json"), "w", encoding="utf-8") as f:
        json.dump(contract_manifest, f, ensure_ascii=False, indent=2)

    lines = [
        "f24 A1 final integration - environment fingerprint",
        "captured_at_local: %s" % env["captured_at_local"],
        "OS: %s" % env["os"],
        "python: %s | pytest: %s | node: %s" % (env["python"], env["pytest"], env["node"]),
        "mem: avail=%sMB total=%sMB load=%s%%" % (avail, total, load),
        "vitest: cherry=%s m8=%s m9=%s m10=%s" % (env["vitest_cherry"], env["vitest_m8"], env["vitest_m9"], env["vitest_m10"]),
        "contract: files=%d combined_digest=%s" % (len(contracts), contract_manifest["combined_digest"]),
    ]
    with open(os.path.join(FINAL, "env_fingerprint_final.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
