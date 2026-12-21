# -*- coding: utf-8 -*-
"""Instrument self-check for tsgo typecheck evidence (器械自检 + 红先证).

1) showConfig on tsconfig.web.json / tsconfig.node.json -> prove inputs are real & cover deleted-file dirs.
2) RED: temp project with a deliberate type error -> expect non-zero exit (proves the checker discriminates).
3) GREEN: same temp project fixed -> expect zero exit.
All temp files live under test_reports/f31/deletions_20261116/redproof/.
"""
import io
import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
EV = os.path.join(ROOT, "test_reports", "f31", "deletions_20261116")
RED = os.path.join(EV, "redproof")
CNW = 0x08000000
WALL = 120


def run(cmd, cwd, tag, limit=WALL):
    t0 = time.monotonic()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=limit,
                          creationflags=CNW if os.name == "nt" else 0)
    return {
        "tag": tag, "cmd": cmd, "cwd": cwd, "exit_code": proc.returncode,
        "wall_s": round(time.monotonic() - t0, 3),
        "stdout_tail": (proc.stdout or "")[-1500:],
        "stderr_tail": (proc.stderr or "")[-1500:],
    }


def main():
    os.makedirs(RED, exist_ok=True)
    out = {"kind": "f31_tsgo_instrument_selfcheck", "checks": []}

    for proj in ("tsconfig.web.json", "tsconfig.node.json"):
        r = run(["pnpm.cmd", "exec", "tsgo", "--showConfig", "-p", proj], CHERRY, "showconfig:" + proj)
        nfiles = None
        hits = {}
        try:
            cfg = json.loads(r["stdout_tail"] if r["stdout_tail"].strip().startswith("{") else None)
        except Exception:
            cfg = None
        # showConfig output is large; re-run with full capture for counting
        proc = subprocess.run(["pnpm.cmd", "exec", "tsgo", "--showConfig", "-p", proj], cwd=CHERRY,
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=WALL, creationflags=CNW if os.name == "nt" else 0)
        raw = proc.stdout or ""
        try:
            start = raw.index("{")
            cfg = json.loads(raw[start:])
            files = cfg.get("files") or []
            nfiles = len(files)
            for needle in ("main/services", "renderer/src/components/Eureka",
                           "renderer/src/pages/home", "renderer/src/pages/home/Messages"):
                hits[needle] = sum(1 for f in files if needle.replace("/", os.sep) in f or needle in f)
        except Exception as e:
            hits = {"parse_error": str(e)}
        r["showconfig_exit"] = proc.returncode
        r["files_count"] = nfiles
        r["dir_hits"] = hits
        out["checks"].append(r)
        print("SHOWCONFIG", proj, "exit", proc.returncode, "files", nfiles, "hits", hits)

    # RED proof: deliberate type error
    red_ts = os.path.join(RED, "red.ts")
    with io.open(red_ts, "w", encoding="utf-8") as f:
        f.write("const n: number = 'not-a-number'\nexport default n\n")
    tsconf = os.path.join(RED, "tsconfig.json")
    with io.open(tsconf, "w", encoding="utf-8") as f:
        json.dump({"compilerOptions": {"strict": True, "noEmit": True, "target": "ESNext",
                                       "module": "ESNext", "moduleResolution": "Bundler"},
                   "include": ["red.ts"]}, f, indent=2)
    r_red = run(["pnpm.cmd", "exec", "tsgo", "--noEmit", "-p", tsconf], CHERRY, "red")
    out["checks"].append(r_red)
    print("RED exit", r_red["exit_code"], "stderr_tail:", r_red["stderr_tail"][:300])

    # GREEN proof: fix the error
    with io.open(red_ts, "w", encoding="utf-8") as f:
        f.write("const n: number = 42\nexport default n\n")
    r_green = run(["pnpm.cmd", "exec", "tsgo", "--noEmit", "-p", tsconf], CHERRY, "green")
    out["checks"].append(r_green)
    print("GREEN exit", r_green["exit_code"])

    red_ok = r_red["exit_code"] not in (0, None)
    green_ok = r_green["exit_code"] == 0
    out["verdict"] = {
        "red_captured": red_ok,
        "green_pass": green_ok,
        "discriminates": bool(red_ok and green_ok),
    }
    with io.open(os.path.join(EV, "instrument_selfcheck.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("VERDICT", json.dumps(out["verdict"]))
    return 0 if out["verdict"]["discriminates"] else 1


if __name__ == "__main__":
    sys.exit(main())
