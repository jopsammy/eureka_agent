"""Independent secret scan of a directory against auth.json keys (never prints/prints keys)."""
from __future__ import annotations

import json
import os
import sys


def main() -> None:
    target = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "secret_scan.json")
    auth = json.load(open(os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "auth.json"), encoding="utf-8"))
    secrets = {}
    for name, value in auth.items():
        key = value.get("key") if isinstance(value, dict) else None
        if isinstance(key, str) and len(key) >= 8:
            secrets[name] = key
    hits = []
    scanned = 0
    for dp, _, fns in os.walk(target):
        for fn in fns:
            p = os.path.join(dp, fn)
            scanned += 1
            try:
                data = open(p, "rb").read()
            except Exception:
                continue
            for name, key in secrets.items():
                if key.encode("utf-8") in data:
                    hits.append({"file": p, "provider": name})
    result = {
        "target": target,
        "scanned_files": scanned,
        "checked_providers": sorted(secrets.keys()),
        "secret_hits": len(hits),
        "hits": hits,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
