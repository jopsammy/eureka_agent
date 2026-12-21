# -*- coding: utf-8 -*-
"""F18 B2 续跑前置：守候共享 dev 实例稳定（5173+9333+page target）。"""
import urllib.request
import time
import sys
import json

sys.stdout.reconfigure(encoding="utf-8")


def probe(port, path=""):
    try:
        r = urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=3)
        return r.status
    except Exception as e:
        return type(e).__name__


def main():
    deadline = time.time() + 10 * 60
    while time.time() < deadline:
        p5173 = probe(5173)
        p9333 = probe(9333, "/json/list")
        p4096 = probe(4096, "/session")
        targets = []
        if p9333 == 200:
            try:
                raw = urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=3).read()
                targets = [t.get("url", "")[:70] for t in json.loads(raw)]
            except Exception:
                pass
        print("[%s] 5173=%s 9333=%s 4096=%s targets=%d" % (time.strftime("%H:%M:%S"), p5173, p9333, p4096, len(targets)), flush=True)
        if p5173 == 200 and p9333 == 200 and len(targets) > 0:
            print("STABLE:", targets[:4])
            return 0
        time.sleep(30)
    print("TIMEOUT: instance never stabilized within 10min")
    return 1


if __name__ == "__main__":
    sys.exit(main())
