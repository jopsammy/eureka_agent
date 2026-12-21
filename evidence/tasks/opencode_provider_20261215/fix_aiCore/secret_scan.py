import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
AUTH = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "auth.json")


def main() -> None:
    auth = json.load(open(AUTH, encoding="utf-8"))
    secrets = {}
    for name in ("opencode-go", "opencode"):
        key = auth.get(name, {}).get("key")
        if isinstance(key, str) and len(key) >= 8:
            secrets[name] = key
    hits = []
    scanned = 0
    for dp, _, fns in os.walk(HERE):
        for fn in fns:
            p = os.path.join(dp, fn)
            if p == os.path.abspath(__file__):
                continue
            scanned += 1
            try:
                data = open(p, "rb").read()
            except Exception:
                continue
            for name, key in secrets.items():
                if key.encode("utf-8") in data:
                    hits.append({"file": p, "provider": name})
    result = {"scanned_files": scanned, "checked_providers": sorted(secrets.keys()), "secret_hits": len(hits), "hits": hits}
    out = os.path.join(HERE, "secret_scan_result.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
