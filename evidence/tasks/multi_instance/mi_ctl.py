"""Control wrapper: start/stop/snapshot a dev instance with explicit env.

The verifier never spawns; this wrapper is the only place that spawns, and it
spawns only `start_dev.py` (never kills by name). Each child has a code-level
wall (default 115s) enforced by this wrapper.
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START_DEV = ROOT / "start_dev.py"
INSTANCES = ROOT / "test_reports" / "instances"

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def instance_env(offset, tag, isolation, inherited=None):
    env = dict(inherited or os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(offset)
    env["EUREKA_INSTANCE_TAG"] = tag
    env["EUREKA_ISOLATION"] = isolation
    env.pop("EUREKA_SELF_ITERATION", None)
    return env


def listen_owners(ports):
    import psutil

    result = {str(p): [] for p in ports}
    for conn in psutil.net_connections(kind="tcp"):
        if conn.status != psutil.CONN_LISTEN or not conn.laddr:
            continue
        port = int(conn.laddr.port)
        if port in ports and conn.pid is not None:
            result[str(port)].append(int(conn.pid))
    return {k: sorted(set(v)) for k, v in result.items()}


def avail_mb():
    import psutil

    return round(psutil.virtual_memory().available / (1024 * 1024), 1)


def run_start_dev(args, wall_s, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.tag
    before = avail_mb()
    if args.action == "start" and before < float(args.avail_floor_mb):
        result = {"action": args.action, "tag": tag, "offset": args.offset,
                  "isolation": args.isolation, "rc": 2, "timed_out": False,
                  "elapsed_s": 0, "blocked": f"resource_avail_low: {before}MB < "
                  f"{args.avail_floor_mb}MB", "avail_mb_before": before}
        (out_dir / f"{args.action}_{tag}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False))
        return 2
    cmd = [sys.executable, str(START_DEV)]
    if args.action == "stop":
        cmd += ["--stop", "--json"]
    elif args.action == "status":
        cmd += ["--status", "--json"]
    else:
        cmd += ["--json"]
    if args.action == "start" and args.allow_no_provider:
        cmd.append("--allow-no-provider")
    env = instance_env(args.offset, tag, args.isolation)
    log = out_dir / f"{args.action}_{tag}.log"
    started = time.monotonic()
    with open(log, "wb") as fh:
        proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                creationflags=NO_WINDOW)
        timed_out = False
        try:
            raw, _ = proc.communicate(timeout=wall_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            raw, _ = proc.communicate()
        fh.write(raw or b"")
    elapsed = round(time.monotonic() - started, 1)
    text = (raw or b"").decode("utf-8", "replace").strip()
    payload = None
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                continue
    result = {
        "action": args.action,
        "tag": tag,
        "offset": args.offset,
        "isolation": args.isolation,
        "rc": proc.returncode,
        "timed_out": timed_out,
        "elapsed_s": elapsed,
        "log": str(log),
        "payload": payload,
        "wall_s": wall_s,
        "avail_mb_before": before,
        "avail_mb_after": avail_mb(),
    }
    (out_dir / f"{args.action}_{tag}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    if timed_out:
        return 5
    if args.action == "status":
        return 0 if payload and payload.get("health", {}).get("core_healthy") else 1
    return 0 if proc.returncode == 0 else 1


def run_snapshot(args, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    ports = [23336, 8770, 8779, 5251, 3908, 23333]
    owners = listen_owners(ports)
    state = {}
    for port in (23336, 8770, 8779):
        for pid in owners.get(str(port), []):
            try:
                state[str(port)] = {"pid": pid,
                                    "cmdline": _cmdline(pid)}
            except Exception as exc:  # noqa: BLE001
                state[str(port)] = {"pid": pid, "error": str(exc)}
    payload = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "owners": owners,
               "process": state,
               "hsg_summary": _get_json("http://127.0.0.1:8779/api/summary"),
               "bridge_health": _get_json("http://127.0.0.1:8770/healthz"),
               "kernel_health": _get_json("http://127.0.0.1:23336/api/health")}
    path = out_dir / (args.out or "prod_snapshot.json")
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"snapshot": str(path), "owners": owners}, ensure_ascii=False))
    return 0


def _cmdline(pid):
    import psutil

    proc = psutil.Process(pid)
    return " ".join(proc.cmdline())


def _get_json(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return {"status": resp.status, "body": json.loads(resp.read().decode("utf-8"))}
    except Exception as exc:  # noqa: BLE001
        return {"error": type(exc).__name__, "detail": str(exc)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=["start", "stop", "status", "snapshot"])
    parser.add_argument("--job", help="action:offset:tag:isolation (single-token spec)")
    parser.add_argument("--offset", type=int)
    parser.add_argument("--tag")
    parser.add_argument("--isolation", choices=["shared", "full"], default="shared")
    parser.add_argument("--wall-s", type=float, default=115.0)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--allow-no-provider", action="store_true")
    parser.add_argument("--avail-floor-mb", type=float, default=6144.0)
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if args.job:
        parts = args.job.split(":")
        if len(parts) != 4:
            parser.error("--job must be action:offset:tag:isolation")
        args.action = parts[0]
        args.offset = int(parts[1])
        args.tag = parts[2]
        args.isolation = parts[3]
    if not args.action:
        parser.error("action or --job required")
    out_dir = Path(args.out_dir)
    if args.action == "snapshot":
        return run_snapshot(args, out_dir)
    if args.offset is None or not args.tag:
        parser.error("--offset and --tag required for start/stop/status")
    out_dir.mkdir(parents=True, exist_ok=True)
    return run_start_dev(args, args.wall_s, out_dir)


if __name__ == "__main__":
    sys.exit(main())
