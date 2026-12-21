"""f43 P5b tsgo typecheck runner (Python subprocess -> node tsgo.js)."""
from __future__ import annotations
import json, os, subprocess, sys, time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"


def main(argv):
    config = argv[1] if len(argv) > 1 else "tsconfig.node.json"
    log = argv[2] if len(argv) > 2 else os.path.join("test_reports", "f43", "p5b", "tsgo.log")
    tsgo = os.path.join(CHERRY, "node_modules", "@typescript", "native-preview", "bin", "tsgo.js")
    cmd = ["node", tsgo, "--noEmit", "-p", config, "--composite", "false"]
    started = time.time()
    p = subprocess.run(cmd, cwd=CHERRY, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, encoding="utf-8", errors="replace", timeout=290,
                       creationflags=0x08000000)
    el = round(time.time() - started, 2)
    os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
    with open(log, "w", encoding="utf-8") as fh:
        fh.write(p.stdout)
    # count error lines
    errs = [ln for ln in p.stdout.splitlines() if ": error TS" in ln]
    print(json.dumps({"config": config, "rc": p.returncode, "errors": len(errs), "elapsed_s": el, "log": log}, ensure_ascii=False))
    for e in errs[:20]:
        print(e)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))
