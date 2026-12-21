"""f43 P5b rebuild prebuilt (electron-vite build) via Python -> node."""
from __future__ import annotations
import json, os, subprocess, sys, time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"


def main(argv):
    log = argv[1] if len(argv) > 1 else os.path.join("test_reports", "f43", "p5b", "build_p5b.log")
    ev = os.path.join(CHERRY, "node_modules", "electron-vite", "bin", "electron-vite.js")
    env = dict(os.environ)
    env.setdefault("NODE_OPTIONS", "--max-old-space-size=2048")
    started = time.time()
    p = subprocess.run(["node", ev, "build"], cwd=CHERRY, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, encoding="utf-8", errors="replace", timeout=600,
                       creationflags=0x08000000)
    el = round(time.time() - started, 2)
    os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
    with open(log, "w", encoding="utf-8") as fh:
        fh.write(p.stdout)
    out_index = os.path.join(CHERRY, "out", "renderer", "index.html")
    out_main = os.path.join(CHERRY, "out", "main", "index.js")
    print(json.dumps({"rc": p.returncode, "elapsed_s": el, "log": log,
                      "out_index": os.path.exists(out_index), "out_main": os.path.exists(out_main),
                      "out_index_mtime": os.path.getmtime(out_index) if os.path.exists(out_index) else None,
                      "build_end": time.time()}, ensure_ascii=False))
    tail = "\n".join(p.stdout.splitlines()[-8:])
    print(tail)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))
